"""Rapor bloklarını rubric bölüm/madde yapısına eşler.

Birincil sinyal: bölüm başlıkları + `CEVAP` işaretleri. Şablon bozulmuşsa
anahtar kelime tabanlı fuzzy eşleme yapılır ve `match_confidence` düşürülür.
"""

from __future__ import annotations

import re

from ktr_olcer.models import (
    NormalizedBlock,
    NormalizedDocument,
    RequirementAnswer,
    Rubric,
    RubricSection,
)
from ktr_olcer.utils import clean_answer, fold, has_placeholder, is_placeholder, normalize_ws

# Gerçek cevap işareti: "CEVAP (10 Puan)" / "CEVAP (Puansız)".
_CEVAP_MARKER_RE = re.compile(
    r"\bcevap\b\s*\(\s*(?:\d+\s*puan|puans[ıi]z|puansiz)[^)]*\)", re.IGNORECASE
)
# Sade "CEVAP" satırı (sentetik şablon / DOCX). Tüm satır yalnızca CEVAP olmalı.
_CEVAP_BARE_RE = re.compile(r"^\s*cevap\s*[:\-–—]?\s*$", re.IGNORECASE)


def _cevap_end(text: str) -> int | None:
    """Blok bir cevap işareti ise işaretin bittiği indeks, değilse None.

    'CEVAP yazan yere' gibi yönerge metinleri işaret SAYILMAZ.
    """
    m = _CEVAP_MARKER_RE.search(text)
    if m:
        return m.end()
    if _CEVAP_BARE_RE.match(text):
        return len(text)
    return None


def _clean_heading(text: str) -> str:
    """Başlık karşılaştırması için markdown/numara süslerini temizler."""
    f = fold(text)
    return f.replace("#", "").replace("*", "").strip(" .)-\t")


def _title_core(section: RubricSection) -> str:
    """Başlığın parantezsiz çekirdeği (örn. 'Uçuş Kontrol Bilgisayarı (UKB)' -> '...bilgisayari')."""
    return re.sub(r"\(.*?\)", "", fold(section.title)).strip()


def _is_section_header(block: NormalizedBlock, section: RubricSection) -> bool:
    """Blok, verilen bölümün başlığı mı?

    Başlık METNİ aranır; böylece tek başına 'v.' gibi roma liste işaretleri
    yanlışlıkla bölüm başlığı sanılmaz. En güvenilir sinyal şablondaki
    'Bölüm Başlangıcı – <başlık>' satırıdır.
    """
    if block.type != "paragraph" or not block.text:
        return False
    if len(block.text) > 90:  # başlıklar kısadır
        return False
    cleaned = _clean_heading(block.text)
    sid_f = fold(section.id)
    core = _title_core(section)

    # COVER özel (roma yok): kapak/özet.
    if section.id == "COVER":
        return "kapak" in cleaned or "ozet" in cleaned

    if not core:
        return False
    title_present = core in cleaned
    if not title_present:
        return False
    # Başlık metni + (roma ön eki VEYA 'bölüm başlangıcı' işareti) birlikte olmalı.
    starts_roman = cleaned.startswith(sid_f + ".") or cleaned.startswith(sid_f + " ")
    is_bolum_marker = "bolum baslangici" in cleaned
    return starts_roman or is_bolum_marker or cleaned == core


def _find_section_ranges(
    blocks: list[NormalizedBlock], rubric: Rubric
) -> dict[str, tuple[int, int]]:
    """Her bölüm için [başlangıç_blok_index, bitiş_blok_index) aralığı.

    Bölümler rubric sırasına göre, ileri doğru taranarak bulunur.
    """
    header_index: dict[str, int] = {}
    search_from = 0
    for section in rubric.sections:
        found = None
        for i in range(search_from, len(blocks)):
            if _is_section_header(blocks[i], section):
                found = i
                break
        if found is not None:
            header_index[section.id] = found
            search_from = found + 1

    # Aralıkları kur: bir bölüm, bir sonraki bulunan bölüm başlığına kadar sürer.
    ordered_found = sorted(header_index.items(), key=lambda kv: kv[1])
    ranges: dict[str, tuple[int, int]] = {}
    for idx, (sid, start) in enumerate(ordered_found):
        end = ordered_found[idx + 1][1] if idx + 1 < len(ordered_found) else len(blocks)
        ranges[sid] = (start, end)
    return ranges


def _split_into_answers(
    blocks: list[NormalizedBlock], start: int, end: int
) -> list[dict]:
    """Bölüm aralığını CEVAP işaretlerine göre cevap parçalarına böler.

    Şablon yapısı: [madde yönergesi][CEVAP][cevap][sonraki madde yönergesi][CEVAP]...
    Bir CEVAP'tan sonraki metnin sonunda, bir sonraki maddenin yönerge paragrafı
    yer alır. Bu yüzden son CEVAP hariç her parçanın son paragrafı (yönerge) atılır;
    aksi halde placeholder cevaplar bir sonraki maddenin etiketiyle "dolu" görünür.

    Dönen her parça: {text, figures, tables}.
    """
    chunks: list[dict] = []
    current: dict | None = None

    for i in range(start, end):
        block = blocks[i]
        if block.type == "paragraph":
            cevap_end = _cevap_end(block.text)
            if cevap_end is not None:
                current = {"items": [], "figures": 0, "tables": 0}
                chunks.append(current)
                after = block.text[cevap_end:].strip()
                if after:
                    current["items"].append(("para", after))
            elif current is not None:
                current["items"].append(("para", block.text))
        elif block.type == "table":
            if current is not None:
                current["tables"] += 1
                current["items"].append(("table", block.text))
        elif block.type == "image":
            if current is not None:
                current["figures"] += 1

    for idx, ch in enumerate(chunks):
        items = ch["items"]
        # Son parça hariç, sondaki paragraf bir sonraki maddenin yönergesidir.
        if idx < len(chunks) - 1 and items and items[-1][0] == "para":
            items.pop()
        ch["text"] = "\n".join(t for _, t in items).strip()
    return chunks


def _section_text(blocks: list[NormalizedBlock], start: int, end: int) -> dict:
    """CEVAP bulunamazsa bölümün tüm gövde metni (başlık hariç) tek blob."""
    parts: list[str] = []
    figures = tables = 0
    for i in range(start + 1, end):  # +1: başlığı atla
        b = blocks[i]
        if b.type == "image":
            figures += 1
        elif b.type == "table":
            tables += 1
            parts.append(b.text)
        else:
            parts.append(b.text)
    return {"text": "\n".join(parts), "figures": figures, "tables": tables}


def _keyword_overlap(text_f: str, req) -> int:
    score = 0
    for kw in req.keywords:
        if fold(kw) and fold(kw) in text_f:
            score += 1
    for word in fold(req.label).split():
        if len(word) > 3 and word in text_f:
            score += 1
    return score


def _build_answer(req, chunk: dict | None, confidence: float) -> RequirementAnswer:
    raw = (chunk or {}).get("text", "") or ""
    clean = clean_answer(raw)
    placeholder = has_placeholder(raw) or is_placeholder(raw)
    # Anlamlı içerik = harf/rakam. Yalnızca noktalama veya tamamen placeholder
    # olan cevaplar boş kabul edilir.
    has_meaningful = bool(re.search(r"[0-9A-Za-zÇĞİÖŞÜçğıöşü]", clean))
    is_empty = (not has_meaningful) or is_placeholder(raw)
    return RequirementAnswer(
        requirement_id=req.id,
        raw_answer_text=normalize_ws(raw),
        clean_answer_text=clean,
        char_count=len(clean),
        word_count=len(clean.split()),
        has_placeholder=placeholder,
        is_empty=is_empty,
        detected_figures_nearby=(chunk or {}).get("figures", 0),
        detected_tables_nearby=(chunk or {}).get("tables", 0),
        match_confidence=confidence if not is_empty else min(confidence, 0.5),
    )


def _assign(reqs, chunks, section_blob, base_conf, answers):
    """Cevap parçalarını maddelere eşle."""
    if not reqs:  # maddesiz bölüm (örn. elle düzenlenmiş manifest) -> çakılma
        return
    n_req = len(reqs)
    if not chunks:
        # CEVAP yok: bölüm gövdesini anahtar kelimeyle en uygun maddeye ata,
        # diğerlerini boş bırak (düşük güven).
        blob_text = section_blob.get("text", "")
        blob_f = fold(blob_text)
        if blob_text.strip():
            best = max(reqs, key=lambda r: _keyword_overlap(blob_f, r))
            for r in reqs:
                if r.id == best.id:
                    answers[r.id] = _build_answer(r, section_blob, base_conf * 0.55)
                else:
                    answers[r.id] = _build_answer(r, None, base_conf * 0.5)
        else:
            for r in reqs:
                answers[r.id] = _build_answer(r, None, base_conf * 0.5)
        return

    if len(chunks) == n_req:
        # En güçlü durum: birebir sıralı eşleme.
        for r, ch in zip(reqs, chunks):
            answers[r.id] = _build_answer(r, ch, base_conf)
        return

    # Sayı uyuşmuyor: greedy anahtar kelime eşlemesi, kalanlar sırayla.
    remaining = list(range(len(chunks)))
    chunk_f = [fold(c["text"]) for c in chunks]
    conf = base_conf * 0.8
    for r in reqs:
        if not remaining:
            answers[r.id] = _build_answer(r, None, base_conf * 0.5)
            continue
        scored = [(_keyword_overlap(chunk_f[j], r), j) for j in remaining]
        scored.sort(reverse=True)
        best_score, best_j = scored[0]
        if best_score == 0:
            best_j = remaining[0]  # pozisyonel düş
        answers[r.id] = _build_answer(r, chunks[best_j], conf)
        remaining.remove(best_j)


def sectionize(doc: NormalizedDocument, rubric: Rubric) -> dict[str, RequirementAnswer]:
    """Rapor -> {requirement_id: RequirementAnswer}."""
    blocks = doc.blocks
    ranges = _find_section_ranges(blocks, rubric)
    # DOCX daha yapısaldır; PDF metni daha gürültülü olduğundan güven biraz düşer.
    base_conf = 0.9 if doc.file_type == "docx" else 0.75

    answers: dict[str, RequirementAnswer] = {}
    for section in rubric.sections:
        if section.id not in ranges:
            # Bölüm bulunamadı: tüm maddeler boş (eksik).
            for r in section.requirements:
                answers[r.id] = _build_answer(r, None, 0.4)
            continue
        start, end = ranges[section.id]
        chunks = _split_into_answers(blocks, start, end)
        blob = _section_text(blocks, start, end)
        _assign(section.requirements, chunks, blob, base_conf, answers)
    return answers
