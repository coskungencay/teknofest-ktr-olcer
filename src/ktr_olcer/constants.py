"""Sistem genelinde paylaşılan sabitler ve sözleşmeler.

`HARD_CONSTRAINTS` rubric manifesti ile `risk_engine` arasındaki ortak sözlüktür.
Manifestte bir maddeye eklenen her `hard_constraints` anahtarı burada tanımlı
olmalı; aksi halde `rubric_loader` uyarı verir.
"""

from __future__ import annotations

# Anahtar -> (kısa açıklama, kritik mi?)
# Kritik olanlar ihlal edildiğinde madde `critical_risk` durumuna düşer.
HARD_CONSTRAINTS: dict[str, dict] = {
    # --- III. Genel Hususlar ---
    "team_size_6_15": {"desc": "Takım 6-15 kişi arasında olmalı.", "critical": True},
    "a1_all_highschool": {"desc": "A1 için tüm üyeler lise öğrencisi; TC numaraları belirtilmeli.", "critical": True},
    "otr_ktr_alt_diff_max_5pct": {"desc": "ÖTR-KTR hedef irtifa farkı %5'ten küçük olmalı.", "critical": True},
    "altitude_m_and_ft": {"desc": "İrtifa metre ve feet cinsinden verilmeli.", "critical": False},
    "advisor_qualified_18plus": {"desc": "Danışman uygun nitelikte ve 18+ olmalı; yazılı teyit.", "critical": False},
    # --- IV. Operasyonel Konsept ---
    "x1_x5_t1_values": {"desc": "x1..x5 ve t0,t1 değerleri takım roketine göre hesaplanmalı.", "critical": False},
    "flight_table_or_graph": {"desc": "Zaman/irtifa/hız tablosu veya uçuş grafiği bulunmalı.", "critical": False},
    "payload_separate_parachute": {"desc": "Görev yükü ve roket farklı paraşütlerle kurtarılmalı.", "critical": True},
    "primary_parachute_x5_open": {"desc": "Birincil paraşüt yere x5 metre kala açılmalı.", "critical": False},
    # --- V. Kurtarma ---
    "independent_payload_recovery": {"desc": "Görev yükü bağımsız, farklı bir paraşütle kurtarılmalı.", "critical": True},
    "descent_velocity_calc": {"desc": "Her bileşen için nihai iniş hızı hesabı denklemlerle verilmeli.", "critical": False},
    "opening_loads_calc": {"desc": "Açılma yükleri, güvenlik katsayısı ve malzeme doğrulaması verilmeli.", "critical": False},
    "no_tight_fit_shear_pin": {"desc": "Sıkı geçme parça kullanılmamalı; shear pin kullanılmalı.", "critical": True},
    "shear_pin_separation_test": {"desc": "Ayırma hesabı + kapalı hacim yer testi + ≤30 sn video kanıtı.", "critical": False},
    # --- VI. Görev Yükü ---
    "payload_mass_min_4kg": {"desc": "Görev yükü toplam kütlesi en az 4.0 kg olmalı.", "critical": True},
    "payload_sep_apogee_5hz": {"desc": "Bilimsel görev yükü apogee'de ayrılmalı; veri ≥5 Hz indirilmeli.", "critical": False},
    "no_bio_corrosive_radioactive": {"desc": "Canlı organizma / aşındırıcı kimyasal / radyoaktif materyal olmamalı.", "critical": True},
    "payload_orange_buzzer_flash_id": {"desc": "Turuncu renk, 100 m duyulur buzzer, flaşlı ışık, Takım ID/Ad/Telefon.", "critical": False},
    # --- VII. Aerodinamik ---
    "surface_finish_proof": {"desc": "Yüzey pürüzlülüğü (µm) ispatı veya Regular Paint 60 µm güncellemesi.", "critical": True},
    "constant_outer_diameter": {"desc": "Uçuş ekseni boyunca dış çap sabit; kapak-gövde boşluğu ≤0.1 mm.", "critical": False},
    "stability_0p3mach_1p5_2p5": {"desc": "0.3 Mach'ta stabilite 1.5-2.5 aralığında olmalı.", "critical": True},
    "no_extra_protrusion": {"desc": "Sensör/anten/kamera dışında gereksiz çıkıntı olmamalı.", "critical": False},
    "rail_exit_speed_min_15ms": {"desc": "Rampadan çıkış hızı A1/Lise için en az 15 m/s olmalı.", "critical": True},
    # --- VIII. Yapısal ---
    "no_pvc_kraft_pla": {"desc": "Aerodinamik yüzeylerde PVC, kraft/sıkıştırılmış kâğıt veya PLA kullanılmamalı.", "critical": True},
    "min_3_pressure_holes": {"desc": "3.0-4.5 mm çapında en az 3 basınç dengeleme deliği.", "critical": False},
    "nose_shoulder_ratio_min_1_5": {"desc": "Burun omuzluğu giriş / gövde dış çapı oranı ≥ 1.5.", "critical": False},
    "two_rail_buttons": {"desc": "En az iki fırlatma kılavuz ray butonu.", "critical": False},
    "cg_between_rail_buttons": {"desc": "Ağırlık merkezi iki ray butonu arasında olmalı.", "critical": False},
    "switches_within_2_5m_nozzle": {"desc": "UKB ve görev yükü anahtarları nozuldan en fazla 2.5 m mesafede.", "critical": False},
    "switch_no_tool": {"desc": "Anahtar aktifleştirmek için vida/kapak işlemi gerekmemeli.", "critical": False},
    "motor_last_assembly": {"desc": "Motor montajı tüm montaj tamamlandıktan sonra en son yapılmalı.", "critical": False},
    # --- IX. UKB ---
    "dual_different_ukb": {"desc": "Ana ve yedek olmak üzere iki farklı UKB kullanılmalı.", "critical": True},
    "main_ukb_skylogic_v2": {"desc": "Ana UKB zorunlu ticari Sky Logic V2 olmalı.", "critical": True},
    "backup_ukb_optional": {"desc": "A1 yedek UKB opsiyonel ticari veya özgün olabilir; getiri-götürü.", "critical": False},
    "ukb_independent_operation": {"desc": "Özgün/opsiyonel UKB ile zorunlu UKB bağımsız çalışmalı.", "critical": False},
    "no_ukb_interconnect": {"desc": "UKB'ler arasında elektriksel/kablosuz bağlantı olmamalı.", "critical": True},
    "two_independent_recovery_criteria": {"desc": "Kurtarma tetiklemesi için ≥2 bağımsız kriter; GPS/sayaç olmamalı.", "critical": False},
    "ground_station_continuous": {"desc": "Roket ve görev yükünden sürekli veri alan yer istasyonu olmalı.", "critical": False},
    "sensor_vibration_tolerance_20pct": {"desc": "Aviyonik/sensör seçiminde en az %20 tolerans.", "critical": False},
    "key_switch_required": {"desc": "Güç devrelerinde mekanik key switch kullanılmalı.", "critical": True},
    "switch_off_no_power": {"desc": "Anahtar kapalıyken güç elemanı hiçbir sisteme güç aktarmamalı.", "critical": False},
    "arming_light_buzzer": {"desc": "Anahtar üzerinde ışık/sesli uyarı; gövdeye gömülü tasarım.", "critical": False},
    "no_external_arming": {"desc": "İp/şönt/tornavida ile UKB'ye enerji verilmemeli.", "critical": False},
    "lipo_safe_bag": {"desc": "Li-Po kullanılıyorsa Li-Po Safe Bag kullanılmalı.", "critical": True},
}


# Heuristic puanlama tavanları (oranlar). scoring doc bölüm 3.
class Caps:
    EMPTY = 0.0
    PLACEHOLDER = 0.0
    SHORT_NO_EVIDENCE = 0.20          # <100 karakter ve teknik kanıt yok
    MISSING_NO_EVIDENCE_TYPE = 0.40   # gerekli kanıt türlerinden hiçbiri yok
    MISSING_CONFIRMATION = 0.80       # yazılı teyit isteniyor ama yok
    MISSING_EQUATION = 0.50           # hesap/denklem isteniyor ama yok
    MISSING_FIGURE = 0.60             # teknik çizim/CAD isteniyor ama görsel yok
    MISSING_SCREENSHOT = 0.60         # OpenRocket ekran görüntüsü isteniyor ama yok
    MISSING_VIDEO = 0.50              # test/video isteniyor ama yok
    MISSING_OPTIMIZATION = 0.45       # eniyileme isteniyor ama metodoloji/alternatif yok
    MISSING_OTR_REF = 0.60            # ÖTR-KTR farkı isteniyor ama ÖTR referansı yok
    CRITICAL_NUMERIC_FAIL = 0.0       # kritik sayısal eşik yanlış

SHORT_ANSWER_CHARS = 100             # "çok kısa" eşiği


# Eniyileme / ÖTR referansı anahtar kelimeleri (heuristik tespit için).
OPTIMIZATION_KEYWORDS = [
    "eniyileme", "optimizasyon", "optimize", "metodoloji", "alternatif",
    "kısıt", "girdi", "trade", "getiri-götürü", "getiri götürü",
]
OTR_KEYWORDS = ["ötr", "ön tasarım", "ön tasarim", "ontasarim"]
