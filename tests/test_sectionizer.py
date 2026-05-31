"""Sectionizer testleri."""

from __future__ import annotations

from ktr_olcer.document_loader import load_document
from ktr_olcer.sectionizer import sectionize


def test_sectionize_captures_vxi_evidence(good_docx, rubric):
    doc = load_document(str(good_docx))
    answers = sectionize(doc, rubric)
    vxi = answers["V.xi"]
    assert not vxi.is_empty
    text = vxi.clean_answer_text.lower()
    assert "shear pin" in text
    assert "video" in text or "drive.google" in text


def test_sectionize_empty_answers(empty_docx, rubric):
    doc = load_document(str(empty_docx))
    answers = sectionize(doc, rubric)
    # Placeholder cevaplar boş/placeholder olarak işaretlenmeli.
    vi = answers["V.i"]
    assert vi.is_empty or vi.has_placeholder


def test_sectionize_assigns_all_requirements(good_docx, rubric):
    doc = load_document(str(good_docx))
    answers = sectionize(doc, rubric)
    # Her gereksinim için bir cevap nesnesi olmalı (bulunamayan bölümler dahil).
    for req in rubric.all_requirements():
        assert req.id in answers


# --- PDF benzeri başlık/CEVAP tespiti regresyonu (gerçek şablon hatası) ---

def test_section_header_requires_title_not_bare_roman(rubric):
    from ktr_olcer.models import NormalizedBlock
    from ktr_olcer.sectionizer import _is_section_header

    sec_v = next(s for s in rubric.sections if s.id == "V")
    bare = NormalizedBlock(type="paragraph", text="v.")
    heading = NormalizedBlock(type="paragraph", text="V. Kurtarma Sistemi")
    bolum = NormalizedBlock(type="paragraph", text="Bölüm Başlangıcı – V.Kurtarma Sistemi")
    zw = NormalizedBlock(type="paragraph", text="V.​ Kurtarma Sistemi")
    assert not _is_section_header(bare, sec_v)      # çıplak roma -> başlık değil
    assert _is_section_header(heading, sec_v)
    assert _is_section_header(bolum, sec_v)
    assert _is_section_header(zw, sec_v)            # sıfır genişlikli boşluk toleransı

    sec_ix = next(s for s in rubric.sections if s.id == "IX")
    # Başlıkta '(UKB)' olmasa da çekirdek eşleşmeli.
    assert _is_section_header(NormalizedBlock(type="paragraph", text="IX. Uçuş Kontrol Bilgisayarı"), sec_ix)


def test_cevap_marker_detection():
    from ktr_olcer.sectionizer import _cevap_end

    assert _cevap_end("CEVAP (10 Puan)") is not None
    assert _cevap_end("CEVAP (Puansız)") is not None
    assert _cevap_end("CEVAP") is not None                       # sade işaret (DOCX)
    # Yönerge metni işaret SAYILMAZ:
    assert _cevap_end("takım cevaplarının ilgili maddenin altında (CEVAP yazan yere) sunacaktır") is None
    assert _cevap_end("BU KISIMDAKİ TOPLAM 6 ADET GEREKSİNİMDEN 6 KADARI İÇİN CEVAP VERİLMİŞTİR") is None
