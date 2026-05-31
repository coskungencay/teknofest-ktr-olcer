"""Dosya adı kuralları testleri (Acceptance Test 6)."""

from __future__ import annotations

from ktr_olcer.risk_engine import check_ktr_filename


def test_valid_pdf_filename(rubric):
    res = check_ktr_filename("12345_A1_ASPAN_123456_KTR.pdf", rubric)
    assert res.ktr_filename_valid, res.issues


def test_altitude_not_integer_feet(rubric):
    res = check_ktr_filename("1500m_A1_ASPAN_123456_KTR.pdf", rubric)
    assert not res.ktr_filename_valid
    assert any("feet" in i.lower() or "tam sayı" in i for i in res.issues)


def test_space_in_team_name(rubric):
    # 'ASPAN Roket' boşluk içerir -> bileşen ayrımı bozulur / boşluk hatası.
    res = check_ktr_filename("12345_A1_ASPAN Roket_123456_KTR.pdf", rubric)
    assert not res.ktr_filename_valid


def test_docx_not_pdf_warns(rubric):
    res = check_ktr_filename("12345_A1_ASPANRoket_123456_KTR.docx", rubric)
    assert not res.ktr_filename_valid
    assert any("pdf" in i.lower() for i in res.issues)


def test_turkish_char_in_team_name(rubric):
    res = check_ktr_filename("12345_A1_AŞPAN_123456_KTR.pdf", rubric)
    assert not res.ktr_filename_valid
    assert any("türkçe" in i.lower() for i in res.issues)
