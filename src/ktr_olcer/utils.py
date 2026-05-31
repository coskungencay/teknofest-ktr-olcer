"""Metin işleme yardımcıları.

Tüm regex ve normalizasyon kuralları burada toplanır (implementation plan:
"Tüm regex ve scoring kuralları ayrı dosyada olmalı").
"""

from __future__ import annotations

import re
import unicodedata

# --------------------------------------------------------------------------- #
# Placeholder tespiti
# --------------------------------------------------------------------------- #

# Şablonda bırakılan tıklama/yer-tutucu metinleri. Bunlar gerçek cevap sayılmaz.
PLACEHOLDER_PATTERNS = [
    r"metin girmek için buraya tıklayın veya dokunun",
    r"metin girmek için buraya tıklayın",
    r"buraya tıklayın veya dokunun",
    r"click or tap here to enter text",
    r"choose an item",
    r"bir öğe seçin",
    r"\[.*?buraya.*?\]",
    r"lorem ipsum",
    r"xxx+",
]

_PLACEHOLDER_RE = re.compile("|".join(PLACEHOLDER_PATTERNS), re.IGNORECASE)

# --------------------------------------------------------------------------- #
# Sayısal / birim tespiti
# --------------------------------------------------------------------------- #

# 1.234,56 / 1234.56 / 12 / -3.4e2 gibi sayıları yakalar.
NUMBER_RE = re.compile(r"[-+]?\d{1,3}(?:[.\s]\d{3})*(?:[.,]\d+)?(?:[eE][-+]?\d+)?")

# Roket raporlarında sık geçen birimler.
UNIT_PATTERNS = [
    r"m/s", r"km/h", r"m/s\^?2", r"m/s²",
    r"\bm\b", r"\bcm\b", r"\bmm\b", r"\bkm\b", r"\bµm\b", r"\bum\b",
    r"\bkg\b", r"\bg\b", r"\bN\b", r"\bkN\b", r"\bPa\b", r"\bkPa\b", r"\bbar\b",
    r"\bft\b", r"\bfeet\b", r"\bs\b", r"\bsn\b", r"\bsaniye\b",
    r"\bHz\b", r"\bMach\b", r"\bAh\b", r"\bmAh\b", r"\bV\b", r"\bW\b",
    r"\b°\b", r"\bderece\b",
]
_UNIT_RE = re.compile("|".join(UNIT_PATTERNS), re.IGNORECASE)

# Denklem / hesap işaretleri.
EQUATION_RE = re.compile(
    r"(=|≈|≤|≥|±|×|·|\\frac|\\sqrt|√|\^|\bsqrt\b|\bCd\b|\bCp\b|\bF\s*=\s*m|\bρ\b|\bπ\b)",
    re.IGNORECASE,
)

# Köşeli atıf: [1], [4,5], [6-8]
CITATION_RE = re.compile(r"\[\s*\d+(?:\s*[-,]\s*\d+)*\s*\]")

# Video kanıtı: URL veya "30 sn / saniye / video"
VIDEO_HINT_RE = re.compile(
    r"(https?://\S+|youtu\.?be|drive\.google|vimeo|\b\d{1,3}\s*(?:sn|saniye|s)\b|\bvideo\b|\.mp4\b|\.mov\b)",
    re.IGNORECASE,
)

# Yazılı teyit kalıpları.
CONFIRMATION_RE = re.compile(
    r"(teyit\s+ed|gereksinim\s+karşılan|karşılanmaktadır|sağlanmaktadır|"
    r"taahhüt\s+ed|beyan\s+ed|uygundur|uyulmaktadır|garanti\s+ed)",
    re.IGNORECASE,
)

# TC kimlik numarası (11 hane).
TCKN_RE = re.compile(r"(?<!\d)(\d{11})(?!\d)")

# --------------------------------------------------------------------------- #
# Normalizasyon
# --------------------------------------------------------------------------- #

_TR_MAP = str.maketrans(
    {
        "ı": "i", "İ": "i", "I": "i",
        "ş": "s", "Ş": "s",
        "ğ": "g", "Ğ": "g",
        "ü": "u", "Ü": "u",
        "ö": "o", "Ö": "o",
        "ç": "c", "Ç": "c",
    }
)


def fold(text: str) -> str:
    """Eşleştirme için Türkçe-duyarlı sadeleştirme: küçük harf + aksan giderme."""
    if not text:
        return ""
    text = text.translate(_TR_MAP)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.lower().strip()


def normalize_ws(text: str) -> str:
    """Fazla boşlukları teke indir, satır sonlarını koru-sadeleştir."""
    if not text:
        return ""
    text = text.replace("\xa0", " ")
    # Sıfır genişlikli karakterleri at (PDF başlıklarında 'I.​ Terimler' gibi).
    text = re.sub(r"[​‌‍﻿]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# --------------------------------------------------------------------------- #
# Placeholder / temizleme
# --------------------------------------------------------------------------- #

def is_placeholder(text: str) -> bool:
    """Metin yalnızca placeholder içeriyorsa True."""
    if not text or not text.strip():
        return False  # boşluk "missing" olarak ayrı ele alınır
    stripped = _PLACEHOLDER_RE.sub("", text).strip()
    # Placeholder çıkarıldığında geriye anlamlı içerik kalmıyorsa placeholder'dır.
    return len(re.sub(r"[\s.,;:_\-–—]", "", stripped)) == 0


def has_placeholder(text: str) -> bool:
    """Metin içinde herhangi bir placeholder kalıbı geçiyor mu?"""
    return bool(text) and bool(_PLACEHOLDER_RE.search(text))


def clean_answer(text: str) -> str:
    """Placeholder kalıplarını temizleyip boşlukları normalize eder."""
    if not text:
        return ""
    cleaned = _PLACEHOLDER_RE.sub(" ", text)
    return normalize_ws(cleaned)


# --------------------------------------------------------------------------- #
# Tespit yardımcıları
# --------------------------------------------------------------------------- #

def find_numbers(text: str) -> list[str]:
    return [m.group(0).strip() for m in NUMBER_RE.finditer(text or "")]


def find_units(text: str) -> list[str]:
    return sorted({m.group(0).strip() for m in _UNIT_RE.finditer(text or "")})


def has_equation(text: str) -> bool:
    return bool(EQUATION_RE.search(text or ""))


def find_citations(text: str) -> list[str]:
    return [m.group(0) for m in CITATION_RE.finditer(text or "")]


def has_video_hint(text: str) -> bool:
    return bool(VIDEO_HINT_RE.search(text or ""))


def has_confirmation(text: str) -> bool:
    return bool(CONFIRMATION_RE.search(text or ""))


# --------------------------------------------------------------------------- #
# Kişisel veri maskeleme
# --------------------------------------------------------------------------- #

def mask_tckn(text: str) -> str:
    """11 haneli TC kimlik numaralarını maskeler: 12345678901 -> 123******01."""
    def _mask(m: re.Match[str]) -> str:
        s = m.group(1)
        return s[:3] + "*" * (len(s) - 5) + s[-2:]

    return TCKN_RE.sub(_mask, text or "")


# --------------------------------------------------------------------------- #
# Roma rakamları
# --------------------------------------------------------------------------- #

_ROMAN_TO_INT = [
    ("M", 1000), ("CM", 900), ("D", 500), ("CD", 400),
    ("C", 100), ("XC", 90), ("L", 50), ("XL", 40),
    ("X", 10), ("IX", 9), ("V", 5), ("IV", 4), ("I", 1),
]


def roman_to_int(roman: str) -> int | None:
    """'IX' -> 9. Geçersizse None."""
    if not roman:
        return None
    s = roman.strip().upper()
    if not re.fullmatch(r"[MDCLXVI]+", s):
        return None
    i = 0
    result = 0
    for symbol, value in _ROMAN_TO_INT:
        while s[i : i + len(symbol)] == symbol:
            result += value
            i += len(symbol)
            if i >= len(s):
                return result
    return result if i == len(s) else None


def int_to_roman(num: int) -> str:
    """9 -> 'IX' (küçük madde numaraları için küçük harf kullanılabilir)."""
    if num <= 0:
        return ""
    result = []
    for symbol, value in _ROMAN_TO_INT:
        while num >= value:
            result.append(symbol)
            num -= value
    return "".join(result)


# --------------------------------------------------------------------------- #
# Çeşitli
# --------------------------------------------------------------------------- #

def slugify(name: str) -> str:
    """Dosya/dizin adı için güvenli slug üretir."""
    base = fold(name)
    base = re.sub(r"[^a-z0-9]+", "_", base).strip("_")
    return base or "rapor"


def snippet(text: str, max_len: int = 240) -> str:
    """Kanıt snippet'i için kısaltılmış, tek satıra indirgenmiş metin."""
    if not text:
        return ""
    one_line = normalize_ws(text).replace("\n", " ")
    if len(one_line) <= max_len:
        return one_line
    return one_line[: max_len - 1].rstrip() + "…"
