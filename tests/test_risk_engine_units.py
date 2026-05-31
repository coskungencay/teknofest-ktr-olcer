"""Risk motoru birim testleri — adversarial review bulgularının regresyonu."""

from __future__ import annotations

import pytest

from ktr_olcer.models import RequirementAnswer, RequirementStatus
from ktr_olcer.risk_engine import (
    _c_alt_diff,
    _c_dual_ukb,
    _c_no_pvc,
    _c_payload_mass,
    _c_rail_speed,
    _c_skylogic,
    _c_stability,
    _c_surface_finish,
    _c_team_size,
    parse_number,
    values_with_unit,
)
from ktr_olcer.utils import fold


def _f(text: str) -> str:
    return fold(text)


def _sev(r) -> str:
    if r is None:
        return "none"
    s = r.get("severity")
    return "none" if s is None else s.value


# 2. tur adversarial doğrulamadan gelen edge case'ler (false pos/neg regresyonu).
_EDGE_CASES = [
    (_c_team_size, "Takımımız 1000 kişiden oluşmaktadır.", "critical"),
    (_c_team_size, "Takımımız 18 kişidir; yazılım için 8 kişilik bir alt ekip ayrılmıştır.", "critical"),
    (_c_team_size, "Takım 40 kişiden oluşur ve 12 kişilik mentör desteği alır.", "critical"),
    (_c_team_size, "116 kişilik organizasyon, 8 kişilik takım kuruldu.", "none"),
    (_c_alt_diff, "Bu KTR raporunda batarya kapasitesi %85 olarak belgelenmistir.", "none"),
    (_c_alt_diff, "OTR raporuna gore itki verimi %88 olarak guncellenmistir.", "none"),
    (_c_alt_diff, "Olculen deger ile beklenen arasindaki fark toleransi %12 dir.", "none"),
    (_c_alt_diff, "Hedef irtifaya ulasmak icin motor verimi %92 gereklidir.", "none"),
    (_c_alt_diff, "ÖTR-KTR hedef irtifa farkı %8 olarak bulundu.", "critical"),
    (_c_payload_mass, "Roketin toplam kutlesi 18 kg hesaplandi. Gorev yuku kutlesi ise 2 kg'dir.", "critical"),
    (_c_payload_mass, "Görev yükü toplam kütlesi 4.3 kg'dır.", "none"),
    (_c_rail_speed, "Rampa çıkış hızı 25 m/s; iniş hızı ana paraşütle 6 m/s.", "none"),
    (_c_rail_speed, "İniş hızı 7 m/s olarak paraşütle sağlanır.", "none"),
    (_c_rail_speed, "Rampadan çıkış hızı 12 m/s bulundu.", "critical"),
    (_c_rail_speed, "yerçekimi ivmesi 9.81 m/s^2 alındı.", "none"),
    (_c_stability, "Stabilite marjı 0.3 olarak verilen Mach hızında 2.0 cal değerindedir.", "none"),
    (_c_stability, "Roket boyu 7 cal uzunluğundadır. Stabilite marjı 2.1 cal hesaplanmıştır.", "none"),
    (_c_stability, "Stabilite 3.0 cal, ayrıca 2.0 cal ölçüldü.", "critical"),
    (_c_surface_finish, "Yüzey pürüzlülüğü OpenRocket üzerinden ayarlanmıştır ve uygundur.", "none"),
    (_c_surface_finish, "Yarışmaya 100 umumi katılımcı geldi.", "critical"),
    (_c_surface_finish, "Yüzey 50 µm seviyesinde işlenmiştir.", "none"),
    (_c_no_pvc, "Aerodinamik kanatçıklar kraft malzeme ile üretildi; PLA kullanılmamıştır.", "critical"),
    (_c_no_pvc, "Gövde PVC borudan üretildi; PLA kullanılmamıştır.", "critical"),
    (_c_no_pvc, "Aerodinamik yüzeylerde PVC, kraft veya PLA kullanılmamıştır; karbon tercih edildi.", "none"),
    (_c_dual_ukb, "UKB sisteminde herhangi bir yedeklilik dusunulmemistir.", "critical"),
    (_c_dual_ukb, "UKB tarafinda yedeklilik saglanmamis, tek kart ile ucus yapilacaktir.", "critical"),
    (_c_dual_ukb, "Ana ve yedek UKB kullanılır.", "none"),
]


@pytest.mark.parametrize("fn,text,expected", _EDGE_CASES)
def test_risk_edge_cases(fn, text, expected):
    assert _sev(fn(None, None, _f(text))) == expected


# --- parse_number / values_with_unit ---

def test_parse_number_turkish_thousands():
    assert parse_number("1.500") == 1500.0
    assert parse_number("2.000") == 2000.0
    assert parse_number("1.234.567") == 1234567.0
    assert parse_number("4,5") == 4.5
    assert parse_number("0.3") == 0.3
    assert parse_number("1,8") == 1.8
    assert parse_number("15") == 15.0


def test_values_with_unit_no_truncation():
    assert values_with_unit("hiz 12000 m/s", r"m\s*/\s*s") == [12000.0]
    assert values_with_unit("10003 kg", r"kg") == [10003.0]
    assert values_with_unit("12,5 m/s", r"m\s*/\s*s") == [12.5]


# --- rail speed: m/s vs m/s^2 ---

def test_rail_speed_ignores_acceleration():
    # Yalnızca yerçekimi ivmesi -> rampa hızı bulgusu YOK.
    assert _c_rail_speed(None, None, _f("yerçekimi ivmesi 9.81 m/s^2 alındı.")) is None


def test_rail_speed_low_is_critical():
    r = _c_rail_speed(None, None, _f("Rampadan çıkış hızı 12 m/s bulundu."))
    assert r and r["severity"].value == "critical"


def test_rail_speed_ok():
    r = _c_rail_speed(None, None, _f("Rampadan çıkış hızı 22 m/s olarak hesaplandı."))
    assert r and r["severity"] is None


def test_rail_speed_context_ignores_apogee():
    # Apogee hızı yüksek; rampa çıkış hızı düşük -> kritik (max() maskelemesi yok).
    r = _c_rail_speed(None, None, _f("Rampadan çıkış hızı 9 m/s, apogee hızı 80 m/s."))
    assert r and r["severity"].value == "critical"


# --- no PVC/PLA: substring false positives ---

def test_no_pvc_no_false_positive_on_planlama():
    assert _c_no_pvc(None, None, _f("Planlama toplantısı yapıldı, plaka montajı tamam."))["severity"] is None
    assert _c_no_pvc(None, None, _f("Gövde alüminyum plastik değil kompozittir."))["severity"] is None


def test_no_pvc_real_violation():
    r = _c_no_pvc(None, None, _f("Burun konisi PVC borudan üretildi."))
    assert r["severity"].value == "critical"


# --- altitude diff scoping ---

def test_alt_diff_ignores_unrelated_percent():
    assert _c_alt_diff(None, None, _f("Paraşüt verimi %95, batarya %80.")) is None


def test_alt_diff_flags_real():
    r = _c_alt_diff(None, None, _f("ÖTR-KTR hedef irtifa farkı %8 olarak bulundu."))
    assert r and r["severity"].value == "critical"


# --- team size 3-digit ---

def test_team_size_three_digit_not_truncated():
    r = _c_team_size(None, None, _f("Takımımız 120 kişiden oluşmaktadır."))
    assert r and r["severity"].value == "critical" and "120" in r["message"]


def test_team_size_valid():
    assert _c_team_size(None, None, _f("Takım 9 kişidir."))["severity"] is None


# --- stability: out-of-range among mixed values ---

def test_stability_flags_out_of_range_even_if_one_in_range():
    r = _c_stability(None, None, _f("Stabilite 3.0 cal, ayrıca 2.0 cal ölçüldü."))
    assert r and r["severity"].value == "critical"


def test_stability_ok():
    assert _c_stability(None, None, _f("0.3 Mach'ta stabilite 1.9 cal."))["severity"] is None


# --- surface finish ---

def test_surface_finish_micro_sign_matches():
    # µ (U+00B5) fold sonrası μ (U+03BC) olur; sayısal değerle eşleşmeli.
    assert _c_surface_finish(None, None, _f("Yüzey 50 µm seviyesinde."))["severity"] is None


def test_surface_finish_incidental_60_not_accepted():
    r = _c_surface_finish(None, None, _f("Burun açısı 60 derece."))
    assert r["severity"].value == "critical"


# --- UKB negation guards ---

def test_skylogic_negation_not_ok():
    r = _c_skylogic(None, None, _f("Sky Logic V2 kullanmadık, kendi kartımızı yaptık."))
    assert r["severity"].value == "critical"


def test_dual_ukb_spare_part_not_ok():
    r = _c_dual_ukb(None, None, _f("Yedek parça listesi hazırlandı. UKB tek karttır."))
    assert r["severity"].value == "critical"


def test_dual_ukb_ok():
    assert _c_dual_ukb(None, None, _f("Ana ve yedek UKB kullanılır."))["severity"] is None
