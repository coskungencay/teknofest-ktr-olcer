"""Deterministik (heuristic) puanlama katmanı — Katman 1.

Kanıt yoksa puan kırar. Tüm tavanlar `constants.Caps` içinde tanımlıdır.
"""

from __future__ import annotations

from ktr_olcer.constants import (
    Caps,
    OPTIMIZATION_KEYWORDS,
    OTR_KEYWORDS,
    SHORT_ANSWER_CHARS,
)
from ktr_olcer.models import (
    EvidenceType,
    RequirementAnswer,
    RequirementScore,
    RequirementStatus,
    RubricRequirement,
    ScoringWeights,
)
from ktr_olcer.utils import fold

# Kanıt türü -> Türkçe etiket (rapor mesajları için).
EVIDENCE_LABEL_TR = {
    EvidenceType.TABLE: "tablo",
    EvidenceType.EQUATION: "denklem",
    EvidenceType.CALCULATION: "hesap/sayısal değerlendirme",
    EvidenceType.FIGURE: "teknik çizim/görsel",
    EvidenceType.CAD: "CAD görseli",
    EvidenceType.SCREENSHOT: "OpenRocket ekran görüntüsü",
    EvidenceType.VIDEO: "test videosu/linki",
    EvidenceType.FILE_ATTACHMENT: "dosya eki",
    EvidenceType.WRITTEN_CONFIRMATION: "yazılı teyit cümlesi",
    EvidenceType.REFERENCE: "kaynak/atıf",
    EvidenceType.TEXT: "açıklama metni",
}


def _coverage(req: RubricRequirement, answer: RequirementAnswer) -> float:
    kws = [fold(k) for k in req.keywords if fold(k)]
    text_f = fold(answer.clean_answer_text)
    kw_ratio = (sum(1 for k in kws if k in text_f) / len(kws)) if kws else 0.6
    target = 80 if (req.points or 0) <= 1 else 250
    length_factor = min(1.0, answer.char_count / target)
    return max(0.0, min(1.0, 0.55 * kw_ratio + 0.45 * length_factor))


def _evidence_fraction(req: RubricRequirement, answer: RequirementAnswer) -> float:
    required = set(req.required_evidence_types)
    if not required:
        return 1.0
    present = set(answer.present_evidence_types)
    return len(required & present) / len(required)


def _technical(req: RubricRequirement, answer: RequirementAnswer) -> float:
    required = set(req.required_evidence_types)
    present = set(answer.present_evidence_types)
    needs_calc = bool(required & {EvidenceType.EQUATION, EvidenceType.CALCULATION})
    if needs_calc:
        if {EvidenceType.EQUATION, EvidenceType.CALCULATION} & present:
            return 1.0 if answer.detected_units else 0.7
        return 0.35
    base = 0.7
    if answer.detected_numbers:
        base += 0.15
    if answer.detected_units:
        base += 0.15
    return min(1.0, base)


def _template(answer: RequirementAnswer) -> float:
    score = min(1.0, max(0.0, answer.match_confidence))
    if answer.has_placeholder:
        score -= 0.3
    return max(0.0, score)


def _writing(answer: RequirementAnswer) -> float:
    n = answer.char_count
    if n < 40:
        return 0.4
    if n < 120:
        return 0.7
    if n > 8000:
        return 0.8
    return 1.0


def _applicable_caps(req: RubricRequirement, answer: RequirementAnswer) -> list[tuple[float, str]]:
    """Uygulanan puan tavanları (oran, gerekçe)."""
    caps: list[tuple[float, str]] = []
    required = set(req.required_evidence_types)
    present = set(answer.present_evidence_types)
    non_text_required = required - {EvidenceType.TEXT}
    text_f = fold(answer.clean_answer_text)

    # Çok kısa ve teknik kanıt yok.
    has_tech = bool(present & {
        EvidenceType.EQUATION, EvidenceType.CALCULATION, EvidenceType.TABLE,
        EvidenceType.FIGURE, EvidenceType.CAD, EvidenceType.SCREENSHOT, EvidenceType.VIDEO,
    })
    if answer.char_count < SHORT_ANSWER_CHARS and not has_tech:
        caps.append((Caps.SHORT_NO_EVIDENCE, "Cevap çok kısa ve teknik kanıt yok"))

    # Gerekli "güçlü" kanıt türlerinden hiçbiri yok. Tablo/referans tek başına
    # eksikse sert %40 tavanı uygulanmaz (yalnızca kanıt bileşeni düşer); aksi
    # halde örn. düz metin terim listesi haksız yere %40'a çakılırdı.
    strong_required = non_text_required - {EvidenceType.TABLE, EvidenceType.REFERENCE}
    if strong_required and not (strong_required & present):
        caps.append((Caps.MISSING_NO_EVIDENCE_TYPE, "Gerekli kanıt türlerinden hiçbiri bulunamadı"))

    if EvidenceType.WRITTEN_CONFIRMATION in required and EvidenceType.WRITTEN_CONFIRMATION not in present:
        caps.append((Caps.MISSING_CONFIRMATION, "Yazılı teyit cümlesi bulunamadı"))
    if (required & {EvidenceType.EQUATION, EvidenceType.CALCULATION}) and not (present & {EvidenceType.EQUATION, EvidenceType.CALCULATION}):
        caps.append((Caps.MISSING_EQUATION, "Hesap/denklem isteniyor ama bulunamadı"))
    if (required & {EvidenceType.FIGURE, EvidenceType.CAD}) and not (present & {EvidenceType.FIGURE, EvidenceType.CAD}):
        caps.append((Caps.MISSING_FIGURE, "Teknik çizim/CAD isteniyor ama görsel yok"))
    if EvidenceType.SCREENSHOT in required and EvidenceType.SCREENSHOT not in present:
        caps.append((Caps.MISSING_SCREENSHOT, "OpenRocket ekran görüntüsü isteniyor ama yok"))
    if EvidenceType.VIDEO in required and EvidenceType.VIDEO not in present:
        caps.append((Caps.MISSING_VIDEO, "Test/video isteniyor ama video/link yok"))

    # Eniyileme isteniyor ama yok.
    full_f = fold(req.label + " " + req.full_text)
    wants_opt = any(k in full_f for k in OPTIMIZATION_KEYWORDS)
    if wants_opt and not any(k in text_f for k in OPTIMIZATION_KEYWORDS):
        caps.append((Caps.MISSING_OPTIMIZATION, "Eniyileme/metodoloji/alternatif belirtilmemiş"))

    # ÖTR-KTR farkı isteniyor ama ÖTR referansı yok.
    wants_otr = any(k in full_f for k in OTR_KEYWORDS)
    if wants_otr and not any(k in text_f for k in OTR_KEYWORDS):
        caps.append((Caps.MISSING_OTR_REF, "ÖTR-KTR farkı isteniyor ama ÖTR referansı bulunamadı"))

    return caps


def _missing_and_suggestions(
    req: RubricRequirement, answer: RequirementAnswer, caps: list[tuple[float, str]]
) -> tuple[list[str], list[str]]:
    missing: list[str] = []
    suggestions: list[str] = []
    present = set(answer.present_evidence_types)

    # Manifest sırasını koru (deterministik çıktı; set farkı iterasyonu PYTHONHASHSEED'e bağlıdır).
    seen: set = set()
    for et in req.required_evidence_types:
        if et == EvidenceType.TEXT or et in present or et in seen:
            continue
        seen.add(et)
        label = EVIDENCE_LABEL_TR.get(et, et.value)
        missing.append(f"Beklenen {label} bulunamadı.")
        suggestions.append(f"{label.capitalize()} ekleyin ve cevapta açıkça referans verin.")

    for _, reason in caps:
        if reason not in missing:
            missing.append(reason + ".")

    if req.rubric_notes:
        suggestions.append(f"Şablon notu: {req.rubric_notes}")

    if not suggestions:
        suggestions.append(
            "Madde gereksinimlerinin her alt şartını ayrı paragrafta, sayısal kanıt ve "
            "referansla destekleyin."
        )
    return missing, suggestions


def _status_from_fraction(fraction: float) -> RequirementStatus:
    if fraction >= 0.8:
        return RequirementStatus.FULL
    if fraction >= 0.5:
        return RequirementStatus.PARTIAL
    if fraction >= 0.2:
        return RequirementStatus.WEAK
    return RequirementStatus.MISSING


def _confidence(answer: RequirementAnswer, caps: list[tuple[float, str]]) -> float:
    conf = min(1.0, max(0.0, answer.match_confidence))
    # Kanıt belirsizse / şablon bozuksa güveni düşür.
    if answer.match_confidence < 0.7:
        conf = min(conf, 0.65)
    # Sert puan tavanları uygulandıysa güven de düşmeli (yorum payı arttı).
    if caps:
        severest = min(c[0] for c in caps)          # en sert tavan (en düşük oran)
        conf = min(conf, 0.5 + 0.5 * severest)
        if len(caps) >= 2:
            conf = min(conf, 0.6)
    if answer.has_placeholder:
        conf = min(conf, 0.7)
    return round(conf, 2)


def score_requirement(req: RubricRequirement, answer: RequirementAnswer) -> RequirementScore:
    """Tek bir madde için heuristic skor üretir."""
    max_pts = req.max_points
    base = RequirementScore(
        requirement_id=req.id,
        section_id=req.section_id,
        label=req.label,
        max_points=max_pts,
        estimated_points=0.0,
        is_unscored=req.is_unscored,
        scored_by="heuristic",
        evidence_snippets=list(answer.evidence_snippets),
    )

    # Boş veya placeholder.
    if answer.is_empty:
        base.status = RequirementStatus.MISSING
        base.confidence = round(min(0.9, max(0.5, answer.match_confidence)), 2)
        base.reasons = ["Cevap bulunamadı veya CEVAP alanı boş."]
        base.missing_items = ["Bu madde için içerik girilmemiş."]
        base.improvement_suggestions = [
            f"'{req.label}' maddesini CEVAP alanının altında, gereksinim metnindeki "
            "tüm alt şartları karşılayacak şekilde doldurun."
        ]
        return base
    if answer.has_placeholder and not answer.clean_answer_text.strip():
        base.status = RequirementStatus.MISSING
        base.confidence = 0.9
        base.reasons = ["Placeholder metin (örn. 'buraya tıklayın') kaldırılmamış."]
        base.missing_items = ["Placeholder gerçek cevapla değiştirilmemiş."]
        base.improvement_suggestions = ["Yer tutucu metni silip gerçek teknik içerik girin."]
        return base

    weights = req.weights or ScoringWeights()
    coverage = _coverage(req, answer)
    evidence = _evidence_fraction(req, answer)
    technical = _technical(req, answer)
    template = _template(answer)
    writing = _writing(answer)

    raw = (
        weights.coverage * coverage
        + weights.evidence * evidence
        + weights.technical * technical
        + weights.template * template
        + weights.writing * writing
    )
    total_w = (
        weights.coverage + weights.evidence + weights.technical
        + weights.template + weights.writing
    )
    raw = raw / total_w if total_w else raw

    caps = _applicable_caps(req, answer)
    capped = raw
    for cap_value, _ in caps:
        capped = min(capped, cap_value)

    fraction = max(0.0, min(1.0, capped))
    base.estimated_points = round(max_pts * fraction, 1)
    base.status = _status_from_fraction(fraction)
    base.confidence = _confidence(answer, caps)

    reasons = [
        f"Kapsam {coverage:.0%}, kanıt {evidence:.0%}, teknik {technical:.0%}, "
        f"şablon {template:.0%}, yazım {writing:.0%}.",
    ]
    if caps:
        applied = min(caps, key=lambda c: c[0])
        reasons.append(f"Puan tavanı uygulandı (%{int(applied[0]*100)}): {applied[1]}.")
    base.reasons = reasons

    missing, suggestions = _missing_and_suggestions(req, answer, caps)
    base.missing_items = missing
    base.improvement_suggestions = suggestions
    return base
