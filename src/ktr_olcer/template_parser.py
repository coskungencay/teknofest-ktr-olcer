"""Resmi şablonu (DOCX/PDF) okuyup manifest ile karşılaştırır (Senaryo C).

Şablondan çıkarır: bölüm başlıkları, CEVAP (X Puan) satırları, puansız maddeler,
X cevap sayacı satırları, eleme/diskalifiye risk ifadeleri. Manifestle farkları
uyarı olarak raporlar.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ktr_olcer.document_loader import load_document
from ktr_olcer.models import NormalizedDocument, Rubric, RubricSection
from ktr_olcer.utils import fold

_CEVAP_POINTS_RE = re.compile(r"cevap\s*\(\s*([\d.,]+)\s*puan", re.IGNORECASE)
_CEVAP_RE = re.compile(r"\bcevap\b", re.IGNORECASE)
_COUNTER_RE = re.compile(r"toplam\s+(\d+)\s+adet", re.IGNORECASE)
_RISK_PHRASES = ["elenecektir", "diskalifiye", "değerlendirmeye alınmayacaktır", "degerlendirmeye alinmayacaktir"]


@dataclass
class TemplateParseResult:
    source_path: str
    sections_found: list[str] = field(default_factory=list)
    sections_missing: list[str] = field(default_factory=list)
    cevap_total: int = 0
    points_found: list[float] = field(default_factory=list)
    points_total: float = 0.0
    counters: list[int] = field(default_factory=list)
    risk_phrase_count: int = 0
    section_cevap_counts: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def _clean(text: str) -> str:
    return fold(text).replace("#", "").strip(" .)-\t")


def _is_header(text: str, section: RubricSection) -> bool:
    if len(text) > 90:
        return False
    cleaned = _clean(text)
    sid_f = fold(section.id)
    title_f = fold(section.title)
    if cleaned.startswith(sid_f + ".") or cleaned.startswith(sid_f + " ") or cleaned == sid_f:
        return True
    if title_f and title_f in cleaned:
        return True
    if section.id == "COVER" and ("kapak" in cleaned or "ozet" in cleaned):
        return True
    return False


def parse_template(template_path: str, rubric: Rubric) -> TemplateParseResult:
    doc: NormalizedDocument = load_document(template_path)
    result = TemplateParseResult(source_path=template_path)

    full_f = fold(doc.full_text)
    result.risk_phrase_count = sum(full_f.count(fold(p)) for p in _RISK_PHRASES)
    result.points_found = [float(x.replace(",", ".")) for x in _CEVAP_POINTS_RE.findall(doc.full_text)]
    result.points_total = round(sum(result.points_found), 1)
    result.counters = [int(c) for c in _COUNTER_RE.findall(doc.full_text)]
    result.cevap_total = len(_CEVAP_RE.findall(doc.full_text))

    # Bölüm başlıklarını blok bazlı tara ve aralık sayacı çıkar.
    blocks = doc.blocks
    header_positions: list[tuple[str, int]] = []
    search_from = 0
    for section in rubric.sections:
        for i in range(search_from, len(blocks)):
            b = blocks[i]
            if b.type == "paragraph" and _is_header(b.text, section):
                header_positions.append((section.id, i))
                search_from = i + 1
                result.sections_found.append(section.id)
                break

    found_ids = {sid for sid, _ in header_positions}
    for section in rubric.sections:
        if section.id not in found_ids:
            result.sections_missing.append(section.id)

    # Bölüm başına CEVAP sayısı.
    for idx, (sid, start) in enumerate(header_positions):
        end = header_positions[idx + 1][1] if idx + 1 < len(header_positions) else len(blocks)
        count = sum(1 for j in range(start, end) if blocks[j].type == "paragraph" and _CEVAP_RE.search(blocks[j].text))
        result.section_cevap_counts[sid] = count

    # --- Manifest ile karşılaştırma uyarıları ---
    for sid in result.sections_missing:
        result.warnings.append(f"Manifestte olan bölüm şablonda bulunamadı: {sid}.")

    for section in rubric.sections:
        manifest_count = len(section.requirements)
        cc = section.counter_check
        found_cevap = result.section_cevap_counts.get(section.id)
        if found_cevap is not None and manifest_count and found_cevap not in (manifest_count, 0):
            result.warnings.append(
                f"Bölüm {section.id}: şablonda {found_cevap} CEVAP, manifestte {manifest_count} madde."
            )
        if cc and result.counters and cc.expected_total not in result.counters:
            # Sayaç satırı şablonda farklı olabilir; yalnızca bilgi amaçlı.
            pass

    if result.points_total and abs(result.points_total - rubric.max_points) > 0.5:
        result.warnings.append(
            f"Şablondan çıkarılan toplam puan {result.points_total:g}, manifest toplamı "
            f"{rubric.max_points:g}. Bazı puan ifadeleri yorumlanamamış olabilir."
        )

    if not result.sections_found:
        result.warnings.append(
            "Hiç bölüm başlığı tespit edilemedi. Dosya beklenen KTR şablonu olmayabilir "
            "veya metin çıkarımı başarısız."
        )

    return result
