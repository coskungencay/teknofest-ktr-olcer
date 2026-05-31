"""Test fixtures: sentetik DOCX raporları geçici dizinde üretir."""

from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document

from ktr_olcer.rubric_loader import load_rubric

PLACEHOLDER = "Metin girmek için buraya tıklayın veya dokunun."


def _add_req(doc, label: str, answer: str | None) -> None:
    doc.add_paragraph(label)
    doc.add_paragraph("CEVAP")
    doc.add_paragraph(answer if answer is not None else PLACEHOLDER)


@pytest.fixture(scope="session")
def rubric():
    return load_rubric()


@pytest.fixture()
def good_docx(tmp_path) -> Path:
    """Birkaç maddesi iyi doldurulmuş örnek (V.xi kanıtlı, VII.vi kritik)."""
    doc = Document()
    doc.add_heading("A1 KTR", level=0)

    doc.add_heading("III. Genel Hususlar", level=1)
    _add_req(doc, "Genel husus", "ÖTR-KTR farkları açıklanmıştır.")
    _add_req(doc, "Takım sayısı", "Takım 9 kişidir; teyit edilir.")
    _add_req(doc, "Lise", "Tüm üyeler lise öğrencisidir, TC: 12345678901. Teyit edilir.")
    _add_req(doc, "İrtifa", "ÖTR 10000 ft, KTR 10000 ft, fark %0. 10000 ft (3048 m).")
    _add_req(doc, "Başka takım", "Başka takımda yer almadığı teyit edilir.")
    _add_req(doc, "Derece", "Önceki derece yoktur; uygunluk teyit edilir.")
    _add_req(doc, "Danışman", "Danışman öğretmendir, 18+ ve roket deneyimlidir. Teyit edilir.")

    doc.add_heading("V. Kurtarma Sistemi", level=1)
    for i in range(10):
        _add_req(doc, f"Kurtarma maddesi {i+1}", "Kurtarma sistemi anlatılmıştır. Bağımsız ayrı paraşüt kullanılır.")
    _add_req(
        doc, "Ayırma hesabı ve test",
        "Shear pin kesme kuvveti F = 240 N, gerekli basınç P = F/A = 0.12 MPa, SGG hacmi 0.8 L. "
        "Kapalı hacimde prototip yer testi yapılmış, 28 saniyelik test videosu: "
        "https://drive.google.com/test. Güvenlik katsayısı 1.5.",
    )

    doc.add_heading("VII. Aerodinamik", level=1)
    _add_req(doc, "OpenRocket farkları", "OpenRocket ekran görüntüsü ile farklar verilmiştir.")
    _add_req(doc, "Yüzey pürüzlülüğü", "OpenRocket finish 60 µm Regular Paint olarak güncellenmiştir.")
    _add_req(doc, "Dış çap", "Dış çap sabittir, boşluk 0.08 mm. Teknik çizim.")
    _add_req(doc, "Stabilite", "0.3 Mach'ta stabilite 1.9 cal. Denklem ve OpenRocket görüntüsü; optimizasyon.")
    _add_req(doc, "Çıkıntı", "Gereksiz çıkıntı yoktur; teknik çizim ve teyit.")
    _add_req(doc, "Rampa hızı", "Rampadan çıkış hızı denklemle hesaplanmış ve 12 m/s bulunmuştur. Teyit edilir.")

    out = tmp_path / "10000_A1_ASPAN_T3K0001_KTR.docx"
    doc.save(str(out))
    return out


@pytest.fixture()
def empty_docx(tmp_path) -> Path:
    """Tüm cevapları placeholder olan boş şablon."""
    doc = Document()
    doc.add_heading("A1 KTR", level=0)
    doc.add_heading("I. Terimler", level=1)
    _add_req(doc, "Terimler", None)
    doc.add_heading("V. Kurtarma Sistemi", level=1)
    for i in range(11):
        _add_req(doc, f"Kurtarma {i+1}", None)
    out = tmp_path / "bos_KTR.docx"
    doc.save(str(out))
    return out
