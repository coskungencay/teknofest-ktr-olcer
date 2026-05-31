"""Kritik risk ve sayısal eşik kontrolleri + dosya adı / ek kontrolleri.

Risk kontrolleri yalnızca dolu (boş olmayan) cevaplarda çalışır; boş cevaplar
zaten heuristic katmanında `missing` olur. Bu, boş raporların tüm maddelerinin
yanlışlıkla "kritik risk" olmasını engeller.
"""

from __future__ import annotations

import re
from pathlib import Path

from ktr_olcer.constants import HARD_CONSTRAINTS
from ktr_olcer.models import (
    AttachmentsChecks,
    FilenameChecks,
    RequirementAnswer,
    RiskFinding,
    RiskSeverity,
    Rubric,
    RubricRequirement,
)
from ktr_olcer.utils import fold

# --------------------------------------------------------------------------- #
# Sayı / birim ayrıştırma
# --------------------------------------------------------------------------- #

# Sayı kalıbı: 3'lü gruplama (1.234.567) veya düz (12000), opsiyonel ondalık.
_NUM = r"[-+]?(?:\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"


def parse_number(token: str) -> float | None:
    """'12,5' / '1.500' / '15' -> float. Belirsizse en olası yorumu seçer."""
    s = token.strip().replace(" ", "")
    if not s:
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")  # nokta binlik, virgül ondalık
    elif "," in s:
        s = s.replace(",", ".")  # virgül ondalık
    elif "." in s and re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):
        s = s.replace(".", "")   # yalnızca 3'lü gruplama -> nokta binlik (1.500 -> 1500)
    try:
        return float(s)
    except ValueError:
        return None


def values_with_unit(text: str, unit_regex: str) -> list[float]:
    """'... 15 m/s ...' -> [15.0]. Sayı + birim eşleşmelerini döndürür."""
    pattern = re.compile(r"(" + _NUM + r")\s*(?:" + unit_regex + r")", re.IGNORECASE)
    out: list[float] = []
    for m in pattern.finditer(text or ""):
        v = parse_number(m.group(1))
        if v is not None:
            out.append(v)
    return out


def _nearest_dist(text_f: str, pos: int, keywords: tuple[str, ...]) -> int | None:
    """`pos` konumuna en yakın anahtar kelime mesafesi (yoksa None)."""
    best: int | None = None
    for kw in keywords:
        for m in re.finditer(re.escape(kw), text_f):
            d = 0 if m.start() <= pos <= m.end() else min(abs(m.start() - pos), abs(m.end() - pos))
            if best is None or d < best:
                best = d
    return best


def values_bound(
    text_f: str,
    unit_regex: str,
    pos_kw: tuple[str, ...],
    neg_kw: tuple[str, ...] = (),
    window: int = 60,
) -> list[float]:
    """Sayı+birim değerlerini en yakın anahtar kelimeye bağlar.

    Bir değer yalnızca, `pos_kw`'den birine `window` içinde VE herhangi bir
    `neg_kw`'den daha yakınsa alınır. Böylece ilgili büyüklük (örn. rampa çıkış
    hızı) komşu ilgisiz değerlerle (iniş hızı) maskelenmez/karışmaz.
    """
    out: list[float] = []
    pattern = re.compile(r"(" + _NUM + r")\s*(?:" + unit_regex + r")", re.IGNORECASE)
    for m in pattern.finditer(text_f or ""):
        pos = (m.start() + m.end()) // 2
        rd = _nearest_dist(text_f, pos, pos_kw)
        if rd is None or rd > window:
            continue
        if neg_kw:
            nd = _nearest_dist(text_f, pos, neg_kw)
            if nd is not None and nd < rd:
                continue
        v = parse_number(m.group(1))
        if v is not None:
            out.append(v)
    return out


def _negated_near(text_f: str, term: str, window: int = 40) -> bool:
    """`term` çevresinde olumsuzlama var mı?

    Güçlü olumsuzlayıcılar (kullanılmamış/edilmemiş…) ±window içinde yeterlidir.
    Bare 'yok'/'değil' Türkçede ilgisiz cümlelerde sık geçer ('başka seçenek yok'),
    bu yüzden yalnızca terime sıkıca bitişikse (sonrasında, nokta görmeden) sayılır.
    """
    strong = ("kullanilmam", "kullanmad", "edilmemis", "tercih edilmem", "bulunmam",
              "icermez", "icermemekte", "saglanmam", "dusunulmem", "yapilmamis")
    for m in re.finditer(re.escape(term), text_f):
        a, b = max(0, m.start() - window), min(len(text_f), m.end() + window)
        ctx = text_f[a:b]
        if any(n in ctx for n in strong):
            return True
        tail = text_f[m.end(): m.end() + 16]
        if re.match(r"^[^.]{0,14}(?:yok|degil)", tail):
            return True
    return False


# --------------------------------------------------------------------------- #
# Yardımcı: bulgu üretici
# --------------------------------------------------------------------------- #

def _crit(req: RubricRequirement, msg: str, action: str = "") -> dict:
    return {"severity": RiskSeverity.CRITICAL, "message": msg, "action": action, "cap": 0.0}


def _warn(req: RubricRequirement, msg: str, action: str = "", cap: float | None = None) -> dict:
    return {"severity": RiskSeverity.WARNING, "message": msg, "action": action, "cap": cap}


def _ok() -> dict:
    return {"severity": None}


# --------------------------------------------------------------------------- #
# Tekil kısıt kontrolleri (text_f = folded cevap)
# --------------------------------------------------------------------------- #

def _c_team_size(req, ans, text_f):
    # Sol sınır (?<!\d), 4 basamağa kadar; ör. '120 kişi' -> 120, '1000 kişi' -> 1000.
    team_kw = ("takim", "ekip", "olus")
    bad_kw = ("alt ekip", "mentor", "organizasyon", "danisman", "destek", "kurul", "komite", "gonullu")
    team_nums: list[int] = []
    all_nums: list[int] = []
    for m in re.finditer(r"(?<!\d)(\d{1,4})\s*(?:kişi|kisi|üye|uye|kişilik|kisilik)", text_f):
        v = parse_number(m.group(1))
        if v is None:
            continue
        n = int(v)
        all_nums.append(n)
        a, b = max(0, m.start() - 30), min(len(text_f), m.end() + 25)
        ctx = text_f[a:b]
        if any(t in ctx for t in team_kw) and not any(x in ctx for x in bad_kw):
            team_nums.append(n)
    if not all_nums:
        return None  # sayı yok -> heuristic teyit kuralı işler
    # Takım anahtarına bağlı sayı varsa onu kullan (sub-team/mentor sayıları değil).
    target = team_nums if team_nums else all_nums
    if any(6 <= n <= 15 for n in target):
        return _ok()
    n = max(target)
    return _crit(req, f"Takım kişi sayısı {n} (6-15 dışında).",
                 "Takımı 6-15 kişi aralığına getirin ve sayıyı yazıyla teyit edin.")


def _c_highschool(req, ans, text_f):
    if "lise" in text_f:
        return _ok()
    return _crit(req, "A1 için lise öğrencisi teyidi bulunamadı.",
                 "Tüm üyelerin lise öğrencisi olduğunu ve TC numaralarını açıkça belirtin.")


def _c_alt_diff(req, ans, text_f):
    # Yalnızca GERÇEK irtifa farkı yüzdesi: pencere 'irtifa' VE bir fark işareti
    # ('fark'/'sapma'/'aras') içermeli; verim/tolerans/batarya/kapasite hariç.
    window = 45
    exclude = ("verim", "tolerans", "batarya", "kapasite", "itki", "marj", "doluluk", "nem")
    diff_cue = ("fark", "sapma", "aras")
    for m in re.finditer(r"%\s*([\d.,]+)|([\d.,]+)\s*%", text_f):
        a, b = max(0, m.start() - window), min(len(text_f), m.end() + window)
        ctx = text_f[a:b]
        if "irtifa" not in ctx or not any(c in ctx for c in diff_cue):
            continue
        if any(x in ctx for x in exclude):
            continue
        p = parse_number(m.group(1) or m.group(2))
        if p is not None and p > 5:
            return _crit(req, f"ÖTR-KTR hedef irtifa farkı %{p:g} (>%5).",
                         "Hedef irtifa farkını %5'in altına indirin ve hesapla kanıtlayın.")
    return None


def _c_altitude_units(req, ans, text_f):
    has_m = bool(re.search(r"\bm\b|metre", text_f))
    has_ft = bool(re.search(r"\bft\b|feet", text_f))
    if has_m and has_ft:
        return _ok()
    return _warn(req, "İrtifa hem metre hem feet cinsinden verilmemiş.",
                 "İrtifayı hem m hem ft olarak yazın.", cap=0.8)


def _c_payload_mass(req, ans, text_f):
    # Cümle bazlı: yalnızca görev yükü cümlesindeki (roket geçmeyen) kg değerleri.
    # Roketin toplam kütlesi (ör. 18 kg) görev yükü değeriyle karışmasın.
    payload_kw = ("gorev yuk", "görev yük", "payload", "faydali yuk", "faydalı yük")
    near: list[float] = []
    for sent in re.split(r"[.;\n]", text_f):
        if any(k in sent for k in payload_kw) and "roket" not in sent:
            near += values_with_unit(sent, r"kg")
    if not near:
        return None
    if any(v >= 4.0 for v in near):
        return _ok()
    if any(k in text_f for k in ("toplam", "butce", "bütçe", "nihai")):
        return _crit(req, f"Görev yükü kütlesi {min(near):g} kg (minimum 4.0 kg altında).",
                     "Toplam görev yükü kütlesini ≥4.0 kg yapın ve kütle bütçesinde gösterin.")
    return _warn(req, "Görev yükü toplam kütlesinin ≥4.0 kg olduğu net belirtilmemiş.",
                 "Toplam görev yükü kütlesini açıkça ≥4.0 kg olarak verin.", cap=0.7)


def _c_rail_speed(req, ans, text_f):
    # Yalnızca rampa/ray/çıkış'a en yakın m/s değeri; iniş/apogee/paraşüt hızları hariç.
    rail_kw = ("rampa", "ray butonu", "cikis hiz", "çıkış hız", "rampadan")
    descent_kw = ("inis", "iniş", "suruklen", "sürüklen", "apogee", "parasut", "paraşüt", "terminal")
    speeds = values_bound(text_f, r"m\s*/\s*s(?![\^2²])", rail_kw, descent_kw, window=60)
    if speeds:
        worst = min(speeds)  # alt eşik için en kötü (en düşük) değer
        if worst < 15.0:
            return _crit(req, f"Rampadan çıkış hızı {worst:g} m/s (A1 için min 15 m/s altında).",
                         "Rampa çıkış hızını ≥15 m/s'e çıkarın; denklem ve hesapla doğrulayın.")
        return _ok()
    return None  # rampa bağlamında m/s yoksa karar verme (heuristic kanıt kuralı işler)


def _c_stability(req, ans, text_f):
    # Kalibre birimli değerleri stabilite anahtarına bağla; gövde boyu/incelik
    # kalibresi (ör. '7 cal uzunluğunda') stabilite sanılmasın.
    stab_kw = ("stabilite", "kararlilik", "stabilty", "stability", "marj")
    length_kw = ("boy", "uzunluk", "uzunlug", "incelik", "fineness", "narinlik")
    vals: list[float] = values_bound(text_f, r"cal\b|kalibre", stab_kw, length_kw, window=40)
    # Birimsiz 'stabilite <num>' de alınır; <1.0 ise muhtemelen Mach -> atlanır.
    for m in re.finditer(r"stabilite\w*[^\d]{0,20}(" + _NUM + r")", text_f):
        v = parse_number(m.group(1))
        if v is None or v < 1.0:
            continue
        vals.append(v)
    vals = [v for v in vals if 0 < v < 10]  # mantıklı stabilite/kalibre aralığı
    if vals:
        bad = [v for v in vals if v < 1.5 or v > 2.5]
        # Aralık dışı bir değer varsa, başka bir değer aralıkta olsa bile bayrakla.
        if bad:
            return _crit(req, f"0.3 Mach stabilitesi {bad[0]:g} (1.5-2.5 dışında).",
                         "Stabiliteyi 1.5-2.5 aralığına optimize edin; OpenRocket görüntüsüyle gösterin.")
        return _ok()
    return None


def _c_surface_finish(req, ans, text_f):
    # text_f folded: µ (U+00B5) -> μ (U+03BC). Sayısal değer + gerçek birim aranır.
    # 'um' birimine sağ sınır eklenir (yoksa '100 umumi' yanlış eşleşirdi).
    if re.search(r"\d+(?:[.,]\d+)?\s*(?:μm|μ\s*m|um\b|mikron)", text_f):
        return _ok()
    # 'pürüzlülük' Türkçede çekimlenir ('pürüzlülüğü' -> folded 'puruzlulugu');
    # bu yüzden kök 'puruzlulu' kullanılır.
    if "regular paint 60" in text_f or any(k in text_f for k in ("puruzlulu", "finish", "yuzey islem")):
        return _ok()
    return _crit(req, "Yüzey pürüzlülüğü (µm) veya Regular Paint 60 µm ispatı bulunamadı (eleme riski).",
                 "OpenRocket finish/pürüzlülük değerini µm olarak verin veya Regular Paint 60 µm güncellemesini ispatlayın.")


_USE_VERBS = ("malzeme", "borudan", "kaplan", "uretil", "yapil", "imal", "mamul", "dan yapil")


def _c_no_pvc(req, ans, text_f):
    # Tam sözcük eşleşmesi ('pla' -> 'planlama/plastik' içinde tetiklenmesin).
    # Bir malzeme AÇIKÇA kullanılıyorsa (yanında üretim fiili), başka bir
    # malzemenin olumsuzlaması ('PLA kullanılmamıştır') onu iptal etmemeli.
    for mat in ("pvc", "pla", "kraft"):
        for m in re.finditer(rf"\b{mat}\b", text_f):
            tail = text_f[m.end(): m.end() + 18]
            used = any(u in tail for u in _USE_VERBS)
            if used or not _negated_near(text_f, mat):
                return _crit(req, f"Aerodinamik yüzeyde yasak malzeme belirtisi: {mat.upper()}.",
                             "PVC/kraft/PLA yerine uygun malzeme kullanın ve teyit edin.")
    return _ok()


def _c_tight_fit(req, ans, text_f):
    if ("siki gecme" in text_f or "sıkı geçme" in text_f) and not _negated_near(text_f, "siki gecme"):
        return _crit(req, "Sıkı geçme kullanımı tespit edildi (yasak).",
                     "Sıkı geçme yerine shear pin tasarımına geçin ve teyit edin.")
    if "shear pin" in text_f or "shearpin" in text_f:
        return _ok()
    return None


def _c_independent_payload(req, ans, text_f):
    if any(k in text_f for k in ("bagimsiz", "bağımsız", "ayri parasut", "ayrı paraşüt", "farkli parasut", "farklı paraşüt")):
        return _ok()
    return _crit(req, "Görev yükü için bağımsız/ayrı paraşüt anlatımı bulunamadı.",
                 "Görev yükünün roketten bağımsız, ayrı bir paraşütle kurtarıldığını açıkça anlatın.")


def _c_dual_ukb(req, ans, text_f):
    crit = _crit(req, "Ana + yedek iki farklı UKB yapısı net belirtilmemiş.",
                 "Ana ve yedek olmak üzere iki farklı UKB kullanıldığını açıkça yazın.")
    if "ukb" not in text_f or _negated_near(text_f, "ukb"):
        return crit
    # 'yedek' (tam sözcük; 'yedeklilik' değil) UKB yakınında ve 'yedek parça' değil.
    for m in re.finditer(r"ukb", text_f):
        a, b = max(0, m.start() - 40), min(len(text_f), m.end() + 40)
        ctx = text_f[a:b]
        has_spare = bool(re.search(r"\byedek\b", ctx)) and "parca" not in ctx and "parça" not in ctx
        if has_spare or re.search(r"iki\s+(?:farkl|adet|ayr)", ctx):
            return _ok()
    return crit


def _c_skylogic(req, ans, text_f):
    if ("sky logic" in text_f and not _negated_near(text_f, "sky logic")) or \
       ("skylogic" in text_f and not _negated_near(text_f, "skylogic")):
        return _ok()
    return _crit(req, "Ana UKB olarak Sky Logic V2 belirtilmemiş.",
                 "Ana UKB'nin zorunlu ticari Sky Logic V2 olduğunu belirtin.")


def _c_no_interconnect(req, ans, text_f):
    if any(k in text_f for k in ("baglanti yok", "bağlantı yok", "izole", "bagimsiz", "bağımsız", "galvanik")):
        return _ok()
    return _warn(req, "UKB'ler arası elektriksel/kablosuz bağlantı olmadığına dair teyit bulunamadı.",
                 "UKB'ler arasında elektriksel/kablosuz bağlantı olmadığını açıkça teyit edin.", cap=0.8)


def _c_key_switch(req, ans, text_f):
    if "key switch" in text_f or "anahtar" in text_f:
        return _ok()
    return _warn(req, "Mekanik key switch kullanımı belirtilmemiş.",
                 "Güç devrelerinde mekanik key switch kullanıldığını yazın.", cap=0.6)


def _c_lipo(req, ans, text_f):
    uses_lipo = "li-po" in text_f or "lipo" in text_f or "lityum polimer" in text_f
    if not uses_lipo:
        return None  # Li-Po kullanılmıyorsa uygulanamaz
    if "safe bag" in text_f or "safebag" in text_f:
        return _ok()
    return _crit(req, "Li-Po kullanılıyor ama Li-Po Safe Bag teyidi yok.",
                 "Li-Po için Li-Po Safe Bag kullanıldığını teyit edin.")


def _c_orange_payload(req, ans, text_f):
    have = sum(int(k in text_f) for k in ("turuncu", "buzzer", "flas", "flaş", "isik", "ışık", "takim id", "takım id"))
    if have >= 3:
        return _ok()
    return _warn(req, "Görev yükü görünürlük şartları (turuncu/buzzer/flaş/ID) eksik görünüyor.",
                 "Turuncu renk, 100 m duyulur buzzer, flaşlı ışık ve Takım ID/Ad/Telefon bilgilerini ekleyin.", cap=0.7)


def _c_min_holes(req, ans, text_f):
    nums = [int(parse_number(m.group(1))) for m in re.finditer(r"(\d+)\s*(?:adet\s*)?delik", text_f) if parse_number(m.group(1)) is not None]
    if nums and max(nums) < 3:
        return _warn(req, f"Basınç dengeleme deliği sayısı {max(nums)} (<3).",
                     "En az 3 adet 3.0-4.5 mm delik ekleyin.", cap=0.5)
    return None


def _c_motor_last(req, ans, text_f):
    if "en son" in text_f or "son montaj" in text_f or "en sonda" in text_f:
        return _ok()
    return _warn(req, "Motorun en son monte edildiği açıkça belirtilmemiş.",
                 "Motor montajının tüm montaj bittikten sonra en son yapıldığını yazın.", cap=0.7)


# Anahtar -> kontrol fonksiyonu. Tanımı olmayan kısıtlar yalnızca açıklayıcı not olur.
_CONSTRAINT_CHECKS = {
    "team_size_6_15": _c_team_size,
    "a1_all_highschool": _c_highschool,
    "otr_ktr_alt_diff_max_5pct": _c_alt_diff,
    "altitude_m_and_ft": _c_altitude_units,
    "payload_mass_min_4kg": _c_payload_mass,
    "rail_exit_speed_min_15ms": _c_rail_speed,
    "stability_0p3mach_1p5_2p5": _c_stability,
    "surface_finish_proof": _c_surface_finish,
    "no_pvc_kraft_pla": _c_no_pvc,
    "no_tight_fit_shear_pin": _c_tight_fit,
    "independent_payload_recovery": _c_independent_payload,
    "payload_separate_parachute": _c_independent_payload,
    "dual_different_ukb": _c_dual_ukb,
    "main_ukb_skylogic_v2": _c_skylogic,
    "no_ukb_interconnect": _c_no_interconnect,
    "key_switch_required": _c_key_switch,
    "lipo_safe_bag": _c_lipo,
    "payload_orange_buzzer_flash_id": _c_orange_payload,
    "min_3_pressure_holes": _c_min_holes,
    "motor_last_assembly": _c_motor_last,
}


def evaluate_requirement_risks(
    req: RubricRequirement, answer: RequirementAnswer
) -> tuple[list[RiskFinding], float | None]:
    """Dolu cevap için kısıt kontrollerini çalıştırır.

    Döner: (bulgular, puan_tavanı_fraksiyonu | None).
    """
    findings: list[RiskFinding] = []
    cap: float | None = None
    if answer.is_empty:
        return findings, None

    text_f = fold(answer.clean_answer_text)
    for key in req.hard_constraints:
        check = _CONSTRAINT_CHECKS.get(key)
        if check is None:
            continue
        result = check(req, answer, text_f)
        if not result or result.get("severity") is None:
            continue
        findings.append(
            RiskFinding(
                requirement_id=req.id,
                severity=result["severity"],
                message=result["message"],
                action=result.get("action", ""),
            )
        )
        rc = result.get("cap")
        if rc is not None:
            cap = rc if cap is None else min(cap, rc)
    return findings, cap


# --------------------------------------------------------------------------- #
# Dosya adı kontrolü
# --------------------------------------------------------------------------- #

_TR_CHARS = set("çğıöşüÇĞİÖŞÜ")


def check_ktr_filename(filename: str, rubric: Rubric) -> FilenameChecks:
    """KTR dosya adı kuralları: hedefirtifa_kategori_takımadı_takımID_KTR.ext"""
    name = Path(filename).name
    stem = Path(filename).stem
    ext = Path(filename).suffix.lower()
    checks = FilenameChecks(detected_filename=name)
    issues: list[str] = []

    parts = stem.split("_")
    if len(parts) < 5 or parts[-1].upper() != "KTR":
        issues.append(
            "Dosya adı 'hedefirtifa_kategori_takımadı_takımID_KTR' kalıbına uymuyor."
        )
        checks.ktr_filename_valid = False
        checks.issues = issues
        return checks

    irtifa, kategori, takim_adi, takim_id = parts[0], parts[1], "_".join(parts[2:-2]), parts[-2]

    # Hedef irtifa feet cinsinden tam sayı olmalı.
    if not re.fullmatch(r"\d+", irtifa):
        issues.append(f"Hedef irtifa '{irtifa}' feet cinsinden tam sayı değil (örn. 1500_ değil 1500).")
    # Kategori izinli mi?
    if kategori.upper() not in [c.upper() for c in rubric.filename_rules.allowed_categories]:
        issues.append(f"Kategori '{kategori}' geçerli değil. İzinli: {', '.join(rubric.filename_rules.allowed_categories)}.")
    # Takım adında Türkçe karakter / boşluk / simge olmamalı.
    if any(ch in _TR_CHARS for ch in takim_adi):
        issues.append(f"Takım adında Türkçe karakter var: '{takim_adi}'.")
    if " " in takim_adi or not re.fullmatch(r"[A-Za-z0-9]+", takim_adi):
        issues.append(f"Takım adı yalnızca boşluksuz harf/rakam içermeli: '{takim_adi}'.")
    # Takım ID sayısal (T3KYS uyumu için en azından alfanümerik).
    if not re.fullmatch(r"[A-Za-z0-9]+", takim_id):
        issues.append(f"Takım ID biçimi şüpheli: '{takim_id}'.")
    # Nihai KTR dosyası PDF olmalı.
    if rubric.filename_rules.require_pdf_for_ktr and ext != ".pdf":
        issues.append(f"Nihai KTR dosyası PDF olmalı; bulunan uzantı: {ext or '(yok)'}.")

    checks.ktr_filename_valid = len(issues) == 0
    checks.issues = issues
    return checks


# --------------------------------------------------------------------------- #
# Ek (attachment) kontrolü
# --------------------------------------------------------------------------- #

def check_attachments(source_path: str, full_text: str, rubric: Rubric) -> AttachmentsChecks:
    """Ekleri hem KTR metnindeki atıflardan hem de kardeş dosyalardan tespit eder."""
    checks = AttachmentsChecks()
    issues: list[str] = []
    text_f = fold(full_text)
    directory = Path(source_path).resolve().parent
    sibling_names = [p.name.lower() for p in directory.glob("*") if p.is_file()] if directory.exists() else []

    # Metinde aranacak eş anlamlılar (folded).
    synonyms = {
        "checklist": ["kontrol listesi", "ek-12", "ek 12", "checklist"],
        "mass_budget": ["kutle butcesi", "kutlebutcesi", "kütle bütçesi"],
        "openrocket_output": ["openrocket", "tasarim ciktisi", "tasarimciktisi", "print design", "tasarim bilgi"],
    }

    def _attachment_present(att) -> bool:
        terms = set(synonyms.get(att.key, []))
        terms.add(fold(att.label))
        if att.filename_keyword:
            terms.add(fold(att.filename_keyword))
        mentioned = any(t and t in text_f for t in terms)
        sib = any(
            (not att.filename_keyword or att.filename_keyword in n)
            and (not att.required_extension or n.endswith(att.required_extension))
            for n in sibling_names
        ) if att.filename_keyword or att.required_extension else False
        return bool(mentioned or sib)

    for att in rubric.attachments:
        present = _attachment_present(att)
        if att.key == "mass_budget":
            checks.mass_budget_found = present
        elif att.key == "openrocket_output":
            checks.openrocket_output_found = present
        elif att.key == "checklist":
            checks.checklist_found = present
        if not present:
            issues.append(f"{att.label} bulunamadı veya atıf yok. {att.note}".strip())

    checks.issues = issues
    return checks
