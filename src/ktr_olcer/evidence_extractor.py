"""Her cevap için kanıt türlerini ve snippet'leri çıkarır."""

from __future__ import annotations

import re

from ktr_olcer.models import EvidenceType, RequirementAnswer, RubricRequirement
from ktr_olcer.utils import (
    find_citations,
    find_numbers,
    find_units,
    fold,
    has_confirmation,
    has_equation,
    has_video_hint,
    snippet,
)

# Metinden kanıt türü ipuçları.
_FIGURE_HINTS = ["şekil", "sekil", "figür", "figur", "grafik", "çizim", "cizim", "resim", "görsel", "gorsel"]
_TABLE_HINTS = ["tablo", "çizelge", "cizelge"]
_CAD_HINTS = ["cad", "exploded", "patlatılmış", "patlatilmis", "solidworks", "fusion", "katia", "3b", "3 boyut", "katı model", "kati model"]
_SCREENSHOT_HINTS = ["openrocket", "ekran görüntü", "ekran goruntu", "screenshot", "ss "]
_FILE_HINTS = ["ek-", "ek ", "dosya adı", "dosya adi", ".xlsx", ".pdf", ".zip", ".csv"]
_FILE_EXT_RE = re.compile(r"\b[\w\-]+\.(xlsx|pdf|zip|csv|docx|png|jpg|step|stl)\b", re.IGNORECASE)


def _has_any(text_f: str, hints: list[str]) -> bool:
    return any(h in text_f for h in hints)


def detect_evidence_types(
    answer: RequirementAnswer, text_f: str
) -> list[EvidenceType]:
    present: list[EvidenceType] = []
    text = answer.clean_answer_text

    if text.strip():
        present.append(EvidenceType.TEXT)

    if answer.detected_tables_nearby > 0 or " | " in answer.raw_answer_text or _has_any(text_f, _TABLE_HINTS):
        present.append(EvidenceType.TABLE)

    eq = has_equation(text)
    if eq:
        present.append(EvidenceType.EQUATION)

    # Hesap: denklem ya da en az iki sayı + birim birlikteliği.
    if eq or (len(answer.detected_numbers) >= 2 and answer.detected_units):
        present.append(EvidenceType.CALCULATION)

    if answer.detected_figures_nearby > 0 or _has_any(text_f, _FIGURE_HINTS):
        present.append(EvidenceType.FIGURE)

    if _has_any(text_f, _CAD_HINTS):
        present.append(EvidenceType.CAD)

    if _has_any(text_f, _SCREENSHOT_HINTS):
        present.append(EvidenceType.SCREENSHOT)

    if has_video_hint(text):
        present.append(EvidenceType.VIDEO)

    if _has_any(text_f, _FILE_HINTS) or _FILE_EXT_RE.search(text):
        present.append(EvidenceType.FILE_ATTACHMENT)

    if has_confirmation(text):
        present.append(EvidenceType.WRITTEN_CONFIRMATION)

    if answer.detected_references:
        present.append(EvidenceType.REFERENCE)

    # Sırayı koru, tekrarı kaldır.
    seen = set()
    ordered = []
    for et in present:
        if et not in seen:
            seen.add(et)
            ordered.append(et)
    return ordered


def _build_snippets(answer: RequirementAnswer, req: RubricRequirement, text_f: str) -> list[str]:
    text = answer.clean_answer_text
    if not text.strip():
        return []
    # Cümlelere böl.
    sentences = re.split(r"(?<=[.!?\n])\s+", text)
    scored: list[tuple[int, str]] = []
    for s in sentences:
        sf = fold(s)
        score = 0
        if has_equation(s):
            score += 3
        if find_units(s):
            score += 2
        if has_video_hint(s):
            score += 2
        if has_confirmation(s):
            score += 1
        score += sum(1 for kw in req.keywords if fold(kw) and fold(kw) in sf)
        if score > 0 and len(s.strip()) > 8:
            scored.append((score, s.strip()))
    scored.sort(key=lambda x: x[0], reverse=True)
    snippets = [snippet(s) for _, s in scored[:3]]
    if not snippets:  # hiç skorlu cümle yoksa ilk cümleyi göster
        snippets = [snippet(sentences[0])]
    return snippets


def enrich_answer(answer: RequirementAnswer, req: RubricRequirement) -> RequirementAnswer:
    """RequirementAnswer'ı kanıt bilgileriyle doldurur (yerinde günceller)."""
    text = answer.clean_answer_text
    text_f = fold(text)

    answer.detected_numbers = find_numbers(text)
    answer.detected_units = find_units(text)
    answer.detected_references = find_citations(text)
    answer.present_evidence_types = detect_evidence_types(answer, text_f)
    answer.evidence_snippets = _build_snippets(answer, req, text_f)
    return answer
