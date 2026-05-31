"""Tüm katmanları birleştiren ana puanlama motoru.

Akış: DocumentLoader -> Sectionizer -> EvidenceExtractor -> HeuristicScoring
-> RiskEngine -> (opsiyonel) LLMScoring -> ScoreReport.

Kritik kurallar her zaman kazanır: placeholder/boş cevap LLM puan verse bile 0
kalır; kritik sayısal eşik ihlali critical_risk olur.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from ktr_olcer import __version__
from ktr_olcer.config import Settings
from ktr_olcer.document_loader import load_document
from ktr_olcer.evidence_extractor import enrich_answer
from ktr_olcer.heuristic_scoring import EVIDENCE_LABEL_TR, score_requirement
from ktr_olcer.models import (
    NormalizedDocument,
    ReportMetadata,
    ReportSummary,
    RequirementScore,
    RequirementStatus,
    RiskFinding,
    RiskSeverity,
    Rubric,
    ScoreReport,
    SectionScore,
)
from ktr_olcer.risk_engine import (
    check_attachments,
    check_ktr_filename,
    evaluate_requirement_risks,
)
from ktr_olcer.sectionizer import sectionize


def _detect_category(source_path: str, full_text: str, default: str = "A1") -> str:
    name = Path(source_path).stem
    parts = name.split("_")
    if len(parts) >= 2 and parts[1].upper().startswith("A"):
        cat = parts[1].upper()
        if cat in {"A1", "A2", "A3", "A5", "A6", "A7"}:
            return cat
    return default


def _evidence_summary(answer) -> str:
    types = ", ".join(EVIDENCE_LABEL_TR.get(t, t.value) for t in answer.present_evidence_types) or "yok"
    return (
        f"Kanıt türleri: {types}. Sayılar: {len(answer.detected_numbers)}, "
        f"birimler: {', '.join(answer.detected_units) or 'yok'}, "
        f"yakın görsel: {answer.detected_figures_nearby}, tablo: {answer.detected_tables_nearby}."
    )


def _reconcile_llm(score: RequirementScore, llm: dict, max_pts: float) -> None:
    """LLM çıktısını deterministik kurallara saygı göstererek birleştirir."""
    # Kritik kurallar zaten uygulandıysa LLM bunları geçemez.
    if score.status in (RequirementStatus.MISSING, RequirementStatus.CRITICAL_RISK):
        # Yine de LLM önerilerini ekle.
        for s in llm.get("improvement_suggestions", []) or []:
            if s and s not in score.improvement_suggestions:
                score.improvement_suggestions.append(s)
        return

    pts = llm.get("estimated_points")
    if isinstance(pts, (int, float)):
        # Heuristic ve LLM ortalaması; LLM'e biraz ağırlık.
        merged = 0.4 * score.estimated_points + 0.6 * float(pts)
        score.estimated_points = round(max(0.0, min(max_pts, merged)), 1)

    status = llm.get("status")
    valid = {s.value for s in RequirementStatus}
    if status in valid and status not in ("missing", "not_applicable"):
        score.status = RequirementStatus(status)

    conf = llm.get("confidence")
    if isinstance(conf, (int, float)):
        score.confidence = round(min(1.0, max(0.0, (score.confidence + float(conf)) / 2)), 2)

    for key, attr in [
        ("reasons", "reasons"),
        ("missing_items", "missing_items"),
        ("improvement_suggestions", "improvement_suggestions"),
        ("critical_risks", "critical_risks"),
    ]:
        for item in llm.get(key, []) or []:
            target = getattr(score, attr)
            if item and item not in target:
                target.append(item)
    score.scored_by = "heuristic+llm"


def analyze_document(
    source_path: str,
    rubric: Rubric,
    settings: Settings | None = None,
    only_section: str | None = None,
) -> ScoreReport:
    """Tek bir KTR dosyasını analiz eder ve ScoreReport döner."""
    settings = settings or Settings()
    doc: NormalizedDocument = load_document(source_path)
    answers = sectionize(doc, rubric)

    # Opsiyonel LLM hakemi.
    judge = None
    if settings.llm_active():
        try:
            from ktr_olcer.llm_scoring import build_judge
            judge = build_judge(settings)
        except Exception:
            judge = None

    sections_out: list[SectionScore] = []
    all_critical: list[RiskFinding] = []
    missing_count = 0
    placeholder_count = 0
    conf_weight_sum = 0.0
    conf_value_sum = 0.0
    quick_win_candidates: list[tuple[float, str]] = []

    target_sections = rubric.sections
    if only_section:
        target_sections = [s for s in rubric.sections if s.id.upper() == only_section.upper()]

    for section in target_sections:
        sec_score = SectionScore(section_id=section.id, title=section.title)
        for req in section.requirements:
            answer = answers.get(req.id)
            if answer is None:
                continue
            enrich_answer(answer, req)
            if answer.has_placeholder:
                placeholder_count += 1

            score = score_requirement(req, answer)

            # Risk motoru (yalnızca dolu cevaplarda anlamlı).
            findings, cap = evaluate_requirement_risks(req, answer)
            has_critical = any(f.severity == RiskSeverity.CRITICAL for f in findings)
            for f in findings:
                if f.severity == RiskSeverity.CRITICAL:
                    score.critical_risks.append(f.message)
                    all_critical.append(f)
                else:
                    if f.message not in score.missing_items:
                        score.missing_items.append(f.message)
                    if f.action and f.action not in score.improvement_suggestions:
                        score.improvement_suggestions.append(f.action)
            if cap is not None and not answer.is_empty:
                score.estimated_points = round(min(score.estimated_points, cap * req.max_points), 1)
            if has_critical:
                score.status = RequirementStatus.CRITICAL_RISK
                score.estimated_points = 0.0

            # Zorunlu (puansız) madde boşsa uyarı.
            if req.is_required and req.is_unscored and score.status == RequirementStatus.MISSING:
                rf = RiskFinding(
                    requirement_id=req.id,
                    severity=RiskSeverity.WARNING,
                    message=f"Zorunlu (puansız) madde boş: {req.label}.",
                    action="Bu zorunlu maddeyi doldurun; aksi halde diskalifiye riski olabilir.",
                )
                # Puansız ama zorunlu boşluğu kritik listede göstermek için WARNING tutulur.
                if rf.message not in [c.message for c in all_critical]:
                    score.missing_items.append(rf.message)

            # Elenme riski taşıyan madde tatmin edilmemişse kritikleştir.
            if req.elimination_risk and score.status in (
                RequirementStatus.MISSING, RequirementStatus.WEAK
            ) and not has_critical:
                msg = f"Eleme riski taşıyan madde yetersiz: {req.label}."
                if msg not in score.critical_risks:
                    score.critical_risks.append(msg)
                    all_critical.append(RiskFinding(
                        requirement_id=req.id, severity=RiskSeverity.CRITICAL,
                        message=msg, action="Bu maddeyi kanıtla güçlendirin; eleme riski vardır.",
                    ))
                score.status = RequirementStatus.CRITICAL_RISK

            # LLM hakemi (madde bazlı).
            if judge is not None:
                try:
                    llm = judge.score(req, answer, _evidence_summary(answer))
                    if llm:
                        _reconcile_llm(score, llm, req.max_points)
                except Exception:
                    pass  # bozuk LLM -> heuristic kalır

            # Sayımlar.
            if score.status == RequirementStatus.MISSING:
                missing_count += 1
            if not req.is_unscored:
                sec_score.estimated_points += score.estimated_points
                sec_score.max_points += req.max_points
                conf_weight_sum += req.max_points
                conf_value_sum += score.confidence * req.max_points
                # Hızlı kazanç adayı: puanlı, kayıp büyük, kritik değil.
                gain = req.max_points - score.estimated_points
                if gain >= 2 and score.status not in (RequirementStatus.FULL, RequirementStatus.CRITICAL_RISK):
                    tip = (score.improvement_suggestions or ["Kanıt ekleyin."])[0]
                    quick_win_candidates.append((gain, f"{req.id} ({req.label}) için +{gain:.0f} puan: {tip}"))

            sec_score.estimated_points = round(sec_score.estimated_points, 1)
            sec_score.requirements.append(score)
        sections_out.append(sec_score)

    total_est = round(sum(s.estimated_points for s in sections_out), 1)
    total_max = round(sum(s.max_points for s in sections_out), 1)
    overall_conf = round(conf_value_sum / conf_weight_sum, 2) if conf_weight_sum else 0.0

    quick_win_candidates.sort(reverse=True)
    quick_wins = [t for _, t in quick_win_candidates[:5]]

    filename_checks = check_ktr_filename(source_path, rubric)
    if not filename_checks.ktr_filename_valid:
        all_critical.append(RiskFinding(
            requirement_id="X.filename",
            severity=RiskSeverity.CRITICAL,
            message="KTR dosya adı şablona uymuyor (değerlendirmeye alınmama riski).",
            action="; ".join(filename_checks.issues),
        ))
    attachments_checks = check_attachments(source_path, doc.full_text, rubric)

    category = _detect_category(source_path, doc.full_text)

    summary = ReportSummary(
        estimated_points=total_est,
        max_points=total_max,
        percentage=round(100.0 * total_est / total_max, 1) if total_max else 0.0,
        confidence=overall_conf,
        critical_risk_count=len(all_critical),
        missing_answer_count=missing_count,
        placeholder_count=placeholder_count,
        category_detected=category,
    )
    metadata = ReportMetadata(
        source_file=source_path,
        analyzed_at=datetime.now().isoformat(timespec="seconds"),
        rubric_version=rubric.version,
        official_score_disclaimer=True,
        llm_used=judge is not None,
        tool_version=__version__,
    )

    report = ScoreReport(
        metadata=metadata,
        summary=summary,
        sections=sections_out,
        critical_risks=all_critical,
        quick_wins=quick_wins,
        filename_checks=filename_checks,
        attachments_checks=attachments_checks,
    )
    report.executive_summary = _build_executive_summary(report)
    return report


def _build_executive_summary(report: ScoreReport) -> str:
    s = report.summary
    lines = [
        f"Tahmini puan **{s.estimated_points:g} / {s.max_points:g}** (%{s.percentage:g}), "
        f"güven {s.confidence:.0%}. Bu resmi jüri puanı değildir.",
    ]
    if s.critical_risk_count:
        lines.append(f"**{s.critical_risk_count} kritik risk** tespit edildi; bunlar puandan önce çözülmelidir.")
    if s.missing_answer_count:
        lines.append(f"{s.missing_answer_count} madde boş/eksik.")
    if report.quick_wins:
        lines.append("En hızlı puan kazançları için aşağıdaki 'Hızlı Aksiyonlar' bölümüne bakın.")
    return " ".join(lines)
