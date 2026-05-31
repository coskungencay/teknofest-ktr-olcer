"""Şablon parser testleri (Senaryo C)."""

from __future__ import annotations

from ktr_olcer.template_parser import parse_template


def test_parse_detects_sections_and_cevap(good_docx, rubric):
    result = parse_template(str(good_docx), rubric)
    # good_docx içinde III, V, VII bölümleri var.
    assert "III" in result.sections_found
    assert "V" in result.sections_found
    assert "VII" in result.sections_found
    # CEVAP işaretleri sayılmalı.
    assert result.cevap_total > 0
    # Manifestte olup şablonda olmayan bölümler eksik listesinde.
    assert "IX" in result.sections_missing


def test_parse_section_cevap_counts(good_docx, rubric):
    result = parse_template(str(good_docx), rubric)
    # V bölümünde 11 CEVAP üretildi.
    assert result.section_cevap_counts.get("V") == 11
    assert result.section_cevap_counts.get("III") == 7
