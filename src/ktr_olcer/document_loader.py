"""DOCX / PDF okuma -> NormalizedDocument.

Paragraf, tablo ve görsel blokları belge sırasını koruyacak şekilde çıkarılır.
PDF kütüphaneleri (PyMuPDF) tembel yüklenir; kurulu değilse DOCX yolu çalışmaya
devam eder ve PDF için kullanıcı dostu Türkçe hata verilir.
"""

from __future__ import annotations

from pathlib import Path

from ktr_olcer.models import NormalizedBlock, NormalizedDocument
from ktr_olcer.utils import normalize_ws


class DocumentLoadError(Exception):
    """Belge okunamadı."""


def load_document(path: str | Path) -> NormalizedDocument:
    """Uzantıya göre uygun loader'ı seçer."""
    p = Path(path)
    if not p.exists():
        raise DocumentLoadError(f"Dosya bulunamadı: {p}")
    suffix = p.suffix.lower()
    if suffix == ".docx":
        return _load_docx(p)
    if suffix == ".pdf":
        return _load_pdf(p)
    if suffix in {".doc"}:
        raise DocumentLoadError(
            f"Eski .doc formatı desteklenmiyor: {p.name}. Lütfen .docx veya .pdf verin."
        )
    raise DocumentLoadError(
        f"Desteklenmeyen dosya tipi: {p.suffix}. Yalnızca .docx ve .pdf desteklenir."
    )


# --------------------------------------------------------------------------- #
# DOCX
# --------------------------------------------------------------------------- #

def _table_to_text(table) -> str:
    rows = []
    for row in table.rows:
        cells = [normalize_ws(cell.text) for cell in row.cells]
        rows.append(" | ".join(cells))
    return "\n".join(rows)


def _paragraph_has_drawing(paragraph) -> bool:
    """Paragraf içinde gömülü çizim/görsel var mı?"""
    xml = paragraph._p.xml
    return ("w:drawing" in xml) or ("pic:pic" in xml) or ("v:imagedata" in xml)


def _load_docx(path: Path) -> NormalizedDocument:
    try:
        import docx  # python-docx
        from docx.oxml.table import CT_Tbl
        from docx.oxml.text.paragraph import CT_P
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except Exception as exc:  # pragma: no cover
        raise DocumentLoadError(
            "DOCX okumak için 'python-docx' gerekli. Kurmak için: pip install python-docx"
        ) from exc

    try:
        document = docx.Document(str(path))
    except Exception as exc:
        raise DocumentLoadError(
            f"DOCX açılamadı ({path.name}). Dosya bozuk veya korumalı olabilir: {exc}"
        ) from exc

    blocks: list[NormalizedBlock] = []
    full_parts: list[str] = []
    image_count = 0
    table_count = 0
    last_text = ""
    index = 0

    body = document.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            paragraph = Paragraph(child, document)
            text = normalize_ws(paragraph.text)
            has_img = _paragraph_has_drawing(paragraph)
            if text:
                blocks.append(NormalizedBlock(type="paragraph", text=text, index=index))
                full_parts.append(text)
                last_text = text
                index += 1
            if has_img:
                image_count += 1
                blocks.append(
                    NormalizedBlock(type="image", alt="", near_text=last_text, index=index)
                )
                index += 1
        elif isinstance(child, CT_Tbl):
            table = Table(child, document)
            text = _table_to_text(table)
            table_count += 1
            blocks.append(NormalizedBlock(type="table", text=text, index=index))
            full_parts.append(text)
            last_text = text
            index += 1

    # python-docx inline_shapes ile gömülü görselleri de say (paragraf taraması
    # kaçırırsa yedek). En yüksek değeri kullan.
    try:
        inline_count = len(document.inline_shapes)
        image_count = max(image_count, inline_count)
    except Exception:  # pragma: no cover
        pass

    return NormalizedDocument(
        source_path=str(path),
        file_type="docx",
        blocks=blocks,
        full_text="\n".join(full_parts),
        image_count=image_count,
        table_count=table_count,
        page_count=None,
    )


# --------------------------------------------------------------------------- #
# PDF
# --------------------------------------------------------------------------- #

def _load_pdf(path: Path) -> NormalizedDocument:
    try:
        import fitz  # PyMuPDF
    except Exception as exc:
        raise DocumentLoadError(
            "PDF okumak için 'pymupdf' gerekli. Kurmak için: pip install 'ktr-olcer[pdf]' "
            "veya: pip install pymupdf"
        ) from exc

    try:
        doc = fitz.open(str(path))
    except Exception as exc:
        raise DocumentLoadError(
            f"PDF açılamadı ({path.name}). Dosya bozuk veya şifreli olabilir: {exc}"
        ) from exc

    blocks: list[NormalizedBlock] = []
    full_parts: list[str] = []
    image_count = 0
    index = 0
    warnings: list[str] = []

    try:
        for page_no in range(doc.page_count):
            page = doc.load_page(page_no)
            text = normalize_ws(page.get_text("text"))
            last_line = ""
            # Sayfa metnini SATIR bazlı bloklara böl: bölüm başlıkları ve CEVAP
            # işaretleri kendi bloklarında olur (sectionizer DOCX gibi çalışır).
            if text:
                for line in text.split("\n"):
                    line = line.strip()
                    if not line:
                        continue
                    blocks.append(
                        NormalizedBlock(type="paragraph", text=line, page=page_no + 1, index=index)
                    )
                    full_parts.append(line)
                    last_line = line
                    index += 1
            # Görsel blokları (sayfanın son satırına yakın).
            try:
                imgs = page.get_images(full=True)
            except Exception:  # pragma: no cover
                imgs = []
            for _ in imgs:
                image_count += 1
                blocks.append(
                    NormalizedBlock(
                        type="image",
                        near_text=last_line[:200],
                        page=page_no + 1,
                        index=index,
                    )
                )
                index += 1
        page_count = doc.page_count
    finally:
        doc.close()

    if not full_parts:
        warnings.append(
            "PDF'ten metin çıkarılamadı; dosya taranmış (görüntü) olabilir. "
            "OCR varsayılan olarak kapalıdır."
        )

    return NormalizedDocument(
        source_path=str(path),
        file_type="pdf",
        blocks=blocks,
        full_text="\n".join(full_parts),
        image_count=image_count,
        table_count=0,  # PDF tablo tespiti ilk sürümde metin içine gömülü kabul edilir
        page_count=page_count,
        warnings=warnings,
    )
