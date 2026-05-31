"""Sentetik örnek KTR DOCX dosyaları üretir.

Resmi şablon/rapor elde olmadığından, aracı uçtan uca denemek için gerçekçi
ama yapay örnek raporlar üretir. Bölüm başlıkları + CEVAP işaretleri içerir.

Kullanım:
    python scripts/generate_sample.py
Çıktı:
    samples/12000_A1_ASPAN_T3K0001_KTR.docx   (karışık doluluk)
    samples/bos_ornek_KTR.docx                 (placeholder/boş)
"""

from __future__ import annotations

from pathlib import Path

from docx import Document

PLACEHOLDER = "Metin girmek için buraya tıklayın veya dokunun."

# (section_heading, [(madde_başlığı, cevap_metni_or_None)])
# cevap None => placeholder bırakılır.
GOOD_CONTENT: list[tuple[str, list[tuple[str, str | None]]]] = [
    ("Kapak ve Özet", [
        ("Takım Kimliği", "Kategori: A1 Lise. Takım: ASPAN Roket Takımı, Takım ID: T3K0001."),
        ("Özet", "Bu çalışmada A1 kategorisi için hedef irtifa 12000 ft (3658 m) olan bir roket "
                 "tasarlanmıştır. Sistem mimarisi, kurtarma, aviyonik ve yapısal analizler özetlenmiştir. "
                 "Temel sonuçlar stabilite ve iniş hızı hedeflerinin sağlandığını göstermektedir."),
    ]),
    ("I. Terimler", [
        ("Sembol ve kısaltmalar", "h: irtifa (m), v: hız (m/s), m: kütle (kg), Cd: sürükleme katsayısı, "
                                   "Cp: basınç merkezi, CG: ağırlık merkezi, Mach: Mach sayısı, t: zaman (s), "
                                   "F: kuvvet (N), g: yerçekimi ivmesi (m/s^2)."),
    ]),
    ("II. Giriş", [
        ("Giriş", "Roket tasarımı kapsamında görev tanımı, alt sistemler ve karşılaşılan problemler ele "
                  "alınmıştır. Çözüm yaklaşımı olarak çift paraşütlü kurtarma ve yedekli aviyonik seçilmiştir. "
                  "Hipotez: optimize edilmiş kanatçık geometrisi ile stabilite 1.5-2.5 aralığında tutulabilir."),
    ]),
    ("III. Genel Hususlar", [
        ("ÖTR-KTR farkları", "ÖTR'ye göre KTR'de kanatçık kalınlığı artırılmış, gerekçesi flutter dayanımıdır; "
                              "uçuş performansına etkisi minimumdur."),
        ("Takım sayısı", "Takımımız 9 kişiden oluşmaktadır. Bu sayı yazılı olarak teyit edilir."),
        ("Lise öğrencisi", "Tüm üyelerimiz lise öğrencisidir. TC numaraları: 12345678901, 10987654321. "
                           "Bu durum teyit edilir."),
        ("Hedef irtifa", "ÖTR hedef irtifa 12000 ft, KTR hedef irtifa 12000 ft; fark %0 olup %5'in altındadır. "
                         "İrtifa 12000 ft (3658 m)."),
        ("Başka takım", "Üyelerimizin A Grubu içinde başka takımda yer almadığı teyit edilir."),
        ("Önceki derece", "Önceki derece bulunmamaktadır; kurallara uygunluk teyit edilir."),
        ("Danışman", "Danışmanımız fizik öğretmenidir, 18 yaş üstüdür ve roket deneyimi vardır. Teyit edilir."),
    ]),
    ("IV. Operasyonel Konsept", [
        ("Operasyon konsepti", "Uçuş profili: t0=0 s kalkış, t1=18 s apogee. x1=3658 m apogee, x2=3000 m, "
                               "x3=1500 m sürükleme paraşütü, x4=300 m ana paraşüt, x5=150 m. İrtifa hem m hem ft "
                               "verilmiştir. Zaman/irtifa/hız tablosu ve uçuş grafiği eklenmiştir (Şekil 1, Tablo 1). "
                               "Görev yükü ve roket farklı paraşütlerle kurtarılır."),
        ("Konum sistemleri", "Roket ve görev yükü için ayrı GPS vericileri kullanılır; yer istasyonuna 433 MHz "
                             "radyo ile veri iletilir. Veri mimarisi şemada gösterilmiştir."),
    ]),
    ("V. Kurtarma Sistemi", [
        ("ÖTR-KTR kurtarma farkları", "Kurtarma sisteminde sürükleme paraşütü çapı 0.6 m'den 0.7 m'ye çıkarılmıştır."),
        ("Nihai kurtarma mimarisi", "Görev yükü bağımsız ve ayrı bir paraşütle kurtarılır. Açılma sıralaması: "
                                    "apogee'de sürükleme, 300 m'de ana paraşüt. Bağlantılar çelik halka iledir."),
        ("Paraşüt parametreleri", "Ana paraşüt: yarımküre, ripstop naylon, turuncu, çap 1.8 m. Tablo 2'de verilmiştir."),
        ("Paraşüt optimizasyonu", "Optimizasyon metodolojisi: girdi olarak kütle ve hedef iniş hızı, kısıt olarak "
                                  "maksimum açılma yükü alınmış; alternatif çaplar değerlendirilmiş ve nihai seçim "
                                  "1.8 m olmuştur."),
        ("İniş hızı hesabı", "Terminal hız v = sqrt(2mg / (rho * Cd * A)) = 6.2 m/s olarak hesaplanmıştır. "
                             "Şartname ≤ 8 m/s şartı sağlanır."),
        ("Açılma yükleri", "Açılma kuvveti F = 1/2 * rho * v^2 * Cd * A = 480 N. Güvenlik katsayısı 1.5 ile "
                           "malzeme doğrulanmıştır."),
        ("Bağlantı ve montaj", "Mekanik bağlantılar, kablolama ve UKB tetikleme paketlemesi anlatılmıştır."),
        ("ÖTR getiri-götürü", "ÖTR ayırma sistemi getiri-götürü özeti verilmiş, KTR'de eniyileme yapılmıştır."),
        ("Konum iletimi", "Konum bilgisi yer istasyonuna kesintisiz iletilir."),
        ("Sıkı geçme/shear pin", "Sıkı geçme parça kullanılmamıştır; shear pin (3 adet M2 naylon) kullanılır. "
                                 "ÖTR getiri-götürü özeti ve KTR optimizasyonu verilmiştir."),
        ("Ayırma hesabı ve test", "Shear pin kesme kuvveti hesabı: gerekli basınç P = F/A = 0.12 MPa, SGG hacmi "
                                  "0.8 L. Kapalı hacimde prototip yer testi yapılmış, 28 saniyelik video kanıtı: "
                                  "https://drive.google.com/file/test30sn. Güvenlik katsayısı 1.4."),
    ]),
    ("VI. Görev Yükü", [
        ("ÖTR-KTR görev yükü farkları", "Görev yükü gövdesi hafifletilmiştir."),
        ("Kütle bütçesi", "Görev yükü toplam kütlesi 4.3 kg'dır (minimum 4.0 kg sağlanır). Alt bileşenler Tablo 3."),
        ("Bilimsel görev", None),
        ("Apogee ayrılma", "Bilimsel görev yükü apogee'de ayrılır; veri 10 Hz ile yer istasyonuna indirilir."),
        ("Tehlikeli madde yok", "Canlı organizma, aşındırıcı kimyasal veya radyoaktif materyal kullanılmamaktadır. "
                                "Saha riski kontrol edilebilir; teyit edilir."),
        ("Görünürlük", "Görev yükü turuncu renktedir; 100 m'den duyulabilen buzzer, flaşlı ışık ve Takım ID/Takım "
                       "Adı/Telefon siyah büyük yazı ile yazılmıştır. Teknik çizim Şekil 5."),
        ("Sıkışma önleme", "Görev yükünün gövdede aşağı hareketini önleyen kademeli durdurucu tasarlanmış ve "
                           "optimize edilmiştir."),
        ("3B teknik resim", "Exploded CAD görseli ve bileşen kullanımları Şekil 6'da verilmiştir."),
    ]),
    ("VII. Aerodinamik", [
        ("ÖTR-KTR OpenRocket farkları", "OpenRocket tasarımında burun konisi uzunluğu güncellenmiştir; ekran "
                                        "görüntüsü Şekil 7."),
        ("Yüzey pürüzlülüğü", "OpenRocket component finish değeri 60 µm (Regular Paint) olarak güncellenmiştir; "
                              "gövde ve kanatçık yüzey işlemleri yapılmıştır."),
        ("Dış çap sabit", "Uçuş ekseni boyunca dış çap sabittir; kapak-gövde boşluğu 0.08 mm. Teknik çizim Şekil 8."),
        ("Stabilite", "0.3 Mach'ta stabilite 1.9 cal olarak hesaplanmıştır (1.5-2.5 aralığında). Denklemler ve "
                      "OpenRocket ekran görüntüsü verilmiştir; optimizasyon yapılmıştır."),
        ("Gereksiz çıkıntı yok", "Sensör/anten dışında gereksiz çıkıntı yoktur; teknik çizim ve teyit verilmiştir."),
        ("Rampa çıkış hızı", "Rampadan çıkış hızı denklemle hesaplanmış ve 12 m/s bulunmuştur. Teyit edilir."),
    ]),
    ("VIII. Yapısal", [
        ("ÖTR-KTR yapısal farklar", "Gövde et kalınlığı artırılmıştır."),
        ("Basınç delikleri", "Ön/orta/arka bölgelerde 4.0 mm çapında 3 adet basınç dengeleme deliği vardır. Şekil 9."),
        ("Yük dayanımı", "Uçuş, taşıma ve rampa yüklerine dayanım analizi yapılmış ve optimize edilmiştir."),
        ("Malzeme", "Aerodinamik yüzeylerde PVC, kraft veya PLA kullanılmamıştır; karbon fiber tercih edilmiştir."),
        ("Yapısal yükler", "Gövde/kanatçık/burun yükleri denklemlerle hesaplanmış, dayanım ispatlanmıştır."),
        ("Flutter", "Kanatçık flutter hızı V_f = 250 m/s olarak hesaplanmıştır; uçuş hızının üzerindedir."),
        ("Kanatçık montaj", "Kanatçık montaj stratejisi CAD ile gösterilmiş, kuvvet/moment dayanımı optimize edilmiştir."),
        ("Burun omuzluğu", "Burun omuzluğu giriş / gövde dış çap oranı 1.8'dir. Teknik çizim Şekil 10."),
        ("Ray butonları", "En az iki ray butonu güçlendirilmiş bölgeye monte edilmiştir; sökülme önlemi vardır."),
        ("CG", "Ağırlık merkezi iki ray butonu arasındadır. Teknik çizim."),
        ("Anahtar mesafesi", "UKB ve görev yükü anahtarları nozuldan 1.8 m mesafededir."),
        ("Anahtar erişimi", "Anahtar için vida/kapak gerekmez; görsel verilmiştir."),
        ("Et kalınlığı", "Gövde et kalınlığı 2.5 mm, burun 3 mm; dayanım ispatı ve teknik resim vardır."),
        ("Ayırma entegrasyonu", "Ayırma sistemi son aşamada, en fazla iki kişi ile entegre edilir."),
        ("Üretim metotları", "Burun/gövde üretim metotları ve teknik resimler verilmiştir."),
        ("İç yapısal üretim", "İç yapısalların üretim metotları teknik resimlerle açıklanmıştır."),
        ("Montaj stratejisi", "Roket montaj stratejisi CAD ile minimum efor/zaman için optimize edilmiştir."),
        ("Motor montajı", "Motor montajı tüm montaj tamamlandıktan sonra en son yapılır; tedbirler ve sorumlular belirtilmiştir."),
        ("Cıvatalar", "Entegrasyon cıvatalarının boyut ve malzemesi belirtilmiş, görsel teyit verilmiştir."),
        ("Motor toleransları", "Motor montaj yapısalları motor ölçü/toleranslarına uygundur; çizimle teyit."),
    ]),
    ("IX. Uçuş Kontrol Bilgisayarı", [
        ("ÖTR-KTR UKB farkları", "UKB mimarisinde yedek kart eklenmiştir."),
        ("İki UKB", "Ana ve yedek olmak üzere iki farklı UKB kullanılır."),
        ("Sky Logic V2", "Ana UKB zorunlu ticari Sky Logic V2'dir."),
        ("Yedek UKB", "Yedek UKB özgün tasarımdır; getiri-götürü özeti verilmiştir."),
        ("Telemetri", "Rampadan uçuş sonuna kadar kesintisiz telemetri sağlanır; şema verilmiştir."),
        ("Özgün UKB optimizasyon", None),
        ("Özgün algoritma", "Algoritma özgündür; ekip ve süreç anlatılmıştır."),
        ("Algoritma nihai", "Algoritmanın nihai hali verilmiştir."),
        ("Bağımsız çalışma", "Özgün UKB ile ticari UKB bağımsız çalışır."),
        ("Bağımsız yapı", "Her UKB kendi işlemci/sensör/güç/kablolama yapısına sahiptir."),
        ("Ortak hat", "UKB'ler ayrılma eyleyicisine ortak hatla bağlanır; enerji aktarımı engellenmiştir."),
        ("Yedeklilik", "Bir UKB bozulsa diğeri kurtarmayı tamamlar; risk/yedekleme analizi yapılmıştır."),
        ("İki sensör tipi", None),
        ("Üç sensör verisi", None),
        ("Ortak sensör", "Farklı UKB'lere bağlı sensörlerin ortaklaması anlatılmıştır."),
        ("İki kriter", "Kurtarma tetiklemesi için apogee ve irtifa eşiği olmak üzere iki bağımsız kriter; GPS/sayaç kullanılmaz."),
        ("Filtreleme", "Sensör verileri Kalman filtresi ile filtrelenir."),
        ("Haberleşme", "Özgün UKB'nin ayrı haberleşme sistemi vardır."),
        ("Ara elektronik", "Dijital olmayan sistemler için ara elektronik bileşen kullanılır."),
        ("UKB izolasyon", "UKB'ler arasında elektriksel veya kablosuz bağlantı yoktur; izole edilmiştir."),
        ("İstemsiz aktifleşme", "Kurtarma sistemi istemsiz aktifleşmez; risk analizi yapılmıştır."),
        ("Yer istasyonu", "Roket ve görev yükünden sürekli veri alan yer istasyonu vardır."),
        ("Anten optimizasyonu", "Alıcı-verici anten seçimi optimize edilmiş; ÖTR getiri-götürü özeti verilmiştir."),
        ("RF bütçesi", "RF modül gücü 100 mW, link bütçesi tablosu verilmiştir; ÖTR/KTR değişimi açıklanmıştır."),
        ("Tolerans", "Aviyonik titreşim/basınç/şok için en az %20 tolerans ile seçilmiştir."),
        ("Key switch", "Güç devrelerinde mekanik key switch kullanılır."),
        ("Kapalı güç", "Anahtar kapalıyken hiçbir sisteme güç gitmez."),
        ("İstemsiz sistem", "UKB enerjilendiğinde başka sistem istemsiz aktifleşmez."),
        ("Işık/ses uyarı", "Anahtar üzerinde ışık/sesli uyarı vardır; gövdeye gömülüdür."),
        ("Harici enerji yok", "İp/şönt/tornavida ile UKB'ye enerji verilmez."),
        ("Li-Po Safe Bag", "Li-Po kullanılmakta olup Li-Po Safe Bag kullanılır."),
        ("Prototip test", None),
    ]),
    ("X. Ekler", [
        ("Kontrol Listesi", "EK-12 kontrol listesi doldurulmuştur."),
        ("Kütle Bütçesi", "Kütle bütçesi 12000_A1_ASPAN_T3K0001_kutlebutcesi.xlsx olarak eklenmiş, OpenRocket ile eşleşmektedir."),
        ("OpenRocket Çıktısı", "OpenRocket tasarım çıktısı 12000_A1_ASPAN_T3K0001_tasarimciktisi.pdf olarak eklenmiştir."),
    ]),
    ("XI. Teşekkür", [
        ("Teşekkür", "Sponsorlarımıza ve danışmanımıza teşekkür ederiz."),
    ]),
    ("XII. Referanslar", [
        ("Referanslar", "Metin içinde [1] ve [2,3] atıfları kullanılmıştır. [1] Sutton, Rocket Propulsion Elements. "
                        "[2] OpenRocket Documentation. [3] NAR Technical Reports."),
    ]),
]


def _build(doc_path: Path, populate: bool) -> None:
    doc = Document()
    doc.add_heading("TEKNOFEST 2026 Roket Yarışması A1 Lise KTR", level=0)
    for heading, items in GOOD_CONTENT:
        doc.add_heading(heading, level=1)
        for label, answer in items:
            doc.add_paragraph(label, style=None)
            doc.add_paragraph("CEVAP")
            if populate and answer is not None:
                doc.add_paragraph(answer)
            else:
                doc.add_paragraph(PLACEHOLDER)
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(doc_path))
    print(f"Üretildi: {doc_path}")


def main() -> None:
    samples = Path(__file__).resolve().parents[1] / "samples"
    _build(samples / "12000_A1_ASPAN_T3K0001_KTR.docx", populate=True)
    _build(samples / "bos_ornek_KTR.docx", populate=False)


if __name__ == "__main__":
    main()
