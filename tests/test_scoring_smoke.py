"""Uçtan uca puanlama, risk, LLM ve maskeleme testleri."""

from __future__ import annotations

import json

from ktr_olcer.config import Settings
from ktr_olcer.llm_scoring import BaseLLMJudge, MockJudge, build_judge
from ktr_olcer.models import RequirementStatus, ScoreReport
from ktr_olcer.report_writer import write_reports
from ktr_olcer.rubric_loader import load_rubric, validate_rubric
from ktr_olcer.scoring_engine import analyze_document
from ktr_olcer.utils import mask_tckn


# --- Acceptance Test 4 & 5: iyi madde + kritik sayısal koşul ---

def test_good_doc_scores_and_critical(good_docx, rubric):
    report = analyze_document(str(good_docx), rubric, Settings())
    assert report.summary.estimated_points > 0

    by_id = {r.requirement_id: r for s in report.sections for r in s.requirements}

    # V.xi: kanıtlı -> en az partial, puan > 0.
    assert by_id["V.xi"].status in (RequirementStatus.PARTIAL, RequirementStatus.FULL)
    assert by_id["V.xi"].estimated_points > 0

    # VII.vi: 12 m/s -> critical risk, A1 min 15 m/s uyarısı.
    assert by_id["VII.vi"].status == RequirementStatus.CRITICAL_RISK
    assert any("15 m/s" in c for c in by_id["VII.vi"].critical_risks)
    assert report.summary.critical_risk_count >= 1


# --- Acceptance Test 3: boş şablon ---

def test_empty_doc_no_crash_high_missing(empty_docx, rubric):
    report = analyze_document(str(empty_docx), rubric, Settings())
    assert report.summary.missing_answer_count > 0
    # Placeholder cevaplar 0 puan.
    by_id = {r.requirement_id: r for s in report.sections for r in s.requirements}
    assert by_id["V.i"].estimated_points == 0


# --- Acceptance Test 8: JSON Pydantic'ten geçmeli ---

def test_json_roundtrip(good_docx, rubric, tmp_path):
    report = analyze_document(str(good_docx), rubric, Settings())
    paths = write_reports(report, tmp_path / "out")
    data = json.loads(paths["json"].read_text(encoding="utf-8"))
    # Yeniden modele yüklenebilmeli.
    ScoreReport.model_validate(data)
    assert paths["md"].exists() and paths["html"].exists()


# --- Acceptance Test 11: TC maskeleme ---

def test_tckn_masking_unit():
    assert mask_tckn("TC: 12345678901 son.") == "TC: 123******01 son."


def test_report_masks_tckn(good_docx, rubric, tmp_path):
    report = analyze_document(str(good_docx), rubric, Settings())
    paths = write_reports(report, tmp_path / "out")
    md = paths["md"].read_text(encoding="utf-8")
    js = paths["json"].read_text(encoding="utf-8")
    assert "12345678901" not in md
    assert "12345678901" not in js


# --- Acceptance Test 9 & 10: LLM kapalı / mock açık / bozuk JSON fallback ---

def test_llm_disabled_by_default():
    assert build_judge(Settings()) is None


def test_mock_llm_runs(good_docx, rubric):
    settings = Settings(llm_enabled=True, llm_provider="mock")
    assert settings.llm_active()
    report = analyze_document(str(good_docx), rubric, settings)
    assert report.metadata.llm_used
    # En az bir madde LLM ile harmanlanmış olmalı.
    scored_by = [r.scored_by for s in report.sections for r in s.requirements]
    assert any("llm" in sb for sb in scored_by)


class _BrokenJudge(BaseLLMJudge):
    provider = "mock"

    def _call(self, system: str, prompt: str) -> str:
        return "Bu geçerli JSON değildir, sadece düz metin."


def test_broken_json_falls_back(rubric):
    from ktr_olcer.models import RequirementAnswer

    judge = _BrokenJudge(Settings(llm_max_retries=1))
    req = rubric.requirement_by_id("V.xi")
    ans = RequirementAnswer(requirement_id="V.xi", clean_answer_text="dolu cevap", is_empty=False)
    assert judge.score(req, ans, "özet") is None  # fallback -> None


def test_mock_judge_valid_json(rubric):
    from ktr_olcer.models import RequirementAnswer

    judge = MockJudge(Settings())
    req = rubric.requirement_by_id("V.xi")
    ans = RequirementAnswer(requirement_id="V.xi", clean_answer_text="dolu cevap " * 30, is_empty=False)
    out = judge.score(req, ans, "özet")
    assert isinstance(out, dict) and "estimated_points" in out


# --- HTML çıktı: enum repr değil, value renderlenmeli ---

def test_html_uses_status_value(good_docx, rubric, tmp_path):
    from ktr_olcer.report_writer import render_html
    report = analyze_document(str(good_docx), rubric, Settings())
    html = render_html(report)
    assert "RequirementStatus." not in html       # enum repr sızmamalı
    assert 'class="pill critical_risk"' in html or 'class="pill weak"' in html or 'class="pill full"' in html


# --- Determinizm: eksik/öneri sıralaması manifest sırasına sabit ---

def test_missing_items_order_deterministic(rubric):
    from ktr_olcer.evidence_extractor import enrich_answer
    from ktr_olcer.heuristic_scoring import score_requirement
    from ktr_olcer.models import RequirementAnswer

    req = rubric.requirement_by_id("V.xi")  # birçok kanıt türü ister
    # Sadece düz metin: tüm metinsel-olmayan kanıt türleri eksik.
    ans = RequirementAnswer(
        requirement_id="V.xi", clean_answer_text="Ayırma sistemi kısaca anlatıldı.",
        raw_answer_text="Ayırma sistemi kısaca anlatıldı.", char_count=31, word_count=5,
        is_empty=False, match_confidence=0.9,
    )
    enrich_answer(ans, req)
    runs = [score_requirement(req, ans).missing_items for _ in range(3)]
    assert runs[0] == runs[1] == runs[2]


# --- Rubric tutarlılık ---

def test_rubric_consistency():
    r = load_rubric()
    assert validate_rubric(r) == []
    counts = {s.id: len(s.requirements) for s in r.sections}
    assert counts["III"] == 7 and counts["V"] == 11 and counts["VI"] == 8
    assert counts["VII"] == 6 and counts["VIII"] == 20 and counts["IX"] == 32
