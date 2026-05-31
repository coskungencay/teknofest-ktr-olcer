# A1 KTR Rubric Manifest — Şablondan Çıkarılmış Gereksinim Haritası

Bu dosya `rubrics/a1_ktr_2026.yaml` için insan-okunur referanstır. Claude Code bunu YAML/JSON manifestine dönüştürmeli.

## Global şablon kuralları
- Rapor bilimsel makale formatında olmalı.
- Bölüm başlıkları korunmalı.
- Şablondaki maddeler silinmemeli.
- Cevaplar ilgili `CEVAP` alanının altında verilmelidir.
- Placeholder metinler gerçek cevap sayılmamalı.
- Puanlı maddeler numerik puana dahil edilir.
- Puansız maddeler numerik puana dahil edilmez ama “zorunlu/bonus/diskalifiye riski” olarak takip edilir.
- “Aksi halde elenecektir / diskalifiye edilecektir / değerlendirmeye alınmayacaktır” ifadeleri kritik risk etiketi almalıdır.

## Kapak ve Özet
- Yarışma kategorisi ve takım kimliği bulunmalı.
- Yazar/takım bilgileri doldurulmalı.
- Özet tek paragraf olmalı.
- Özet 1500 karakteri geçmemeli.
- Özet referans numarası içermemeli.
- Özet sistem mimarisi, analiz ve temel sonuçları kapsamalı.

## I. Terimler — 10 puan
Beklenen: Makalede kullanılan tüm sembol ve kısaltmalar birimleriyle tanımlanmalı. Yaygın olmayan terimler ilk geçtiği yerde tanımlanmalı.

Kontroller:
- Bölüm var mı?
- En az 10 terim/sembol var mı?
- Birim veya açıklama var mı?
- Roket raporunda kullanılan temel semboller kapsanıyor mu? Örn. h, v, m, Cd, Cp, CG, CP, Mach, t, F, g.

## II. Giriş — 10 puan
Beklenen ters üçgen yapı:
1. Genel konu: roket tasarımı/görev
2. Özel araştırma konuları: alt sistemler, getiri-götürü, tasarım kararları
3. Karşılaşılan problemler
4. Çözüm yaklaşımları
5. Hipotez/yöntemler

Kısıt: 5000 karakteri geçmemeli.

## III. Genel Hususlar — 7 madde, her biri 1 puan
1. ÖTR-KTR genel husus farkları, değişen parametreler, gerekçeler, uçuş performansına etkiler.
2. Takım 6-15 kişi arası; sayı yazılı teyit.
3. A1 için tüm üyeler lise öğrencisi; TC vatandaşlık numaraları belirtilmiş olmalı.
4. ÖTR ve KTR hedef irtifa değerleri; fark %5’ten düşük kanıtlanmalı; metre ve feet cinsinden verilmelidir.
5. Takım üyelerinin A Grup içindeki başka bir takımda yer almadığı yazılı teyit.
6. Önceki derece kurallarına uyum; varsa dereceler listelenmeli ve uygunluk teyidi.
7. Danışmanın uygun niteliği; öğretmen/akademisyen/eğitmen/roket deneyimli 18+; yazılı teyit.

Ek kontrol: “Bu kısımdaki toplam 7 adet gereksinimden X kadarı...” satırındaki X doğru mu?

## IV. Operasyonel Konsept — yaklaşık 13 puan + kritik gereksinimler
### IV.i — Operasyon konsepti ve uçuş grafiği/tablosu
Şablonda x1-x5 ve t1 değerlerinin takım roketi için ayrı ayrı hesaplanması istenir. Standart cümle yapısı korunmalı.

Kontroller:
- x1, x2, x3, x4, x5 değerleri var mı?
- t0 ve t1 tanımlı mı?
- Zaman/irtifa/hız tablosu doldurulmuş mu?
- İrtifa m ve ft cinsinden verilmiş mi?
- Uçuş grafiği var mı?
- Görev yükü ve roket farklı paraşütlerle kurtarılıyor mu?
- Birincil paraşüt yere x5 metre kala açılıyor mu?

### IV.ii — 3 puan
Roket ve görev yükü için ayrı ayrı konum belirleyici sistemler; GPS/radyo/verici; yer istasyonu veri mimarisi.

Ek kontrol: “Bu kısımdaki toplam 2 adet gereksinimden X kadarı...” satırındaki X doğru mu?

## V. Kurtarma Sistemi — 11 madde
1. 10p — ÖTR-KTR kurtarma sistemi farkları, değişiklik gerekçeleri, uçuş performansı etkisi.
2. 10p — Nihai kurtarma mimarisi; görev yükü, roket ve bileşenler; bağlantı yapısı; açılma sıralaması; görev yükünün bağımsız farklı paraşütle kurtarılması.
3. 5p — Her paraşüt ve alt bileşen için geometri, malzeme, renk, tasarım parametreleri.
4. 15p — Paraşüt ve alt bileşen seçim optimizasyonu; metodoloji, girdiler, kısıtlar, alternatifler, nihai seçim.
5. 10p — Her kurtarılacak bileşen için nihai iniş hızı hesapları; denklemler ve şartname uyumu.
6. 10p — Açılma anındaki yükler; paraşüt/bileşen etkileri; denklemler; güvenlik katsayısı; malzeme/boyut doğrulama.
7. 5p — Mekanik/elektrik/elektronik bağlantılar; yerleşim; paketleme; kütle merkezi; kablolama; UKB tetikleme; montaj.
8. 15p — ÖTR ayırma sistemi getiri-götürü özeti ve KTR eniyilemesi.
9. 5p — Görev yükü ve roket bileşenleri konum bilgisinin yer istasyonuna kesintisiz iletilmesi; veri mimarisi.
10. 15p — Sıkı geçmeli parça kullanılmaması; shear pin kullanımı; ÖTR getiri-götürü özeti; KTR optimizasyon.
11. 20p — Ayırma sistemi hesapları; shear-pin planı; kapalı hacimde prototip yer testi; en fazla 30 sn video kanıtı.

Ek kontrol: X sayacı 11 maddeye göre doğrulanmalı.

## VI. Görev Yükü — 8 madde, bazıları puansız ama zorunlu olabilir
1. 10p — ÖTR-KTR görev yükü tasarım farkları.
2. 10p — Nihai kütle bütçesi; toplam kütle minimum 4.0 kg; alt bileşenler; optimizasyon.
3. Puansız — Bilimsel görev varsa fonksiyonlar ve optimizasyon.
4. Puansız — Bilimsel görev yükü apogee’de ayrılmalı; veri en az 5 Hz yer istasyonuna indirilmeli.
5. Puansız — Canlı organizma, aşındırıcı kimyasal, radyoaktif materyal yok; çevre/saha riski kontrol edilebilir.
6. 10p — Görev yükü turuncu; buzzer 100 m duyulabilir; flaşlı ışık; Takım ID/Takım Adı/Telefon siyah büyük yazı; teknik çizim.
7. 15p — Görev yükünün gövdede aşağı hareketini/sıkışmasını önleyen tasarım ve optimizasyon.
8. 10p — 3B teknik resim; exploded CAD; bileşen kullanımları.

Ek kontrol: Bilimsel görev yükü geliştiriliyorsa puansız maddeler zorunlu/diskalifiye riski olarak ele alınmalı.

## VII. Aerodinamik — 6 madde
1. 10p — ÖTR OpenRocket tasarımı ile KTR güncel tasarım farkları; parametreler, gerekçeler, uçuş performansı.
2. 15p — OpenRocket component finish/yüzey pürüzlülüğü µm; gövde/burun/kanatçık malzeme işlemleri; gerekirse Regular Paint 60 µm güncellemesi. İspat yoksa eleme riski.
3. 3p — Uçuş ekseni boyunca dış çap değişmemeli; kapak-gövde boşluğu ≤0.1 mm; teknik çizim.
4. 15p — 0.3 Mach stabilite 1.5-2.5 arasında; denklemler, OpenRocket ekran görüntüsü, optimizasyon.
5. 3p — Sensör/anten/kamera dışında gereksiz çıkıntı yok; teknik çizim ve teyit.
6. 10p — Rampadan çıkış hızı: A1/Lise için en az 15 m/s; denklemler, hesaplar, yazılı teyit.

## VIII. Yapısal — 20 madde
1. 10p — ÖTR-KTR yapısal tasarım farkları ve uçuş performansı etkisi.
2. 3p — Basınç dengeleme için 3.0-4.5 mm çapında en az 3 delik; ön/orta/arka bölgeler; teknik çizim.
3. 15p — Uçuş, taşıma ve rampaya yerleştirme yüklerine dayanım; optimizasyon.
4. 3p — Aerodinamik yüzeylerde PVC, kraft/sıkıştırılmış kâğıt veya PLA kullanılmamalı.
5. 10p — Gövde/kanatçık/burun ve yapısal bağlantı yükleri; denklemler ve dayanım ispatı.
6. 10p — Kanatçık flutter dayanımı; denklemler ve hesaplar.
7. 15p — Kanatçık montaj stratejisi; CAD; kuvvet/moment dayanımı; optimizasyon.
8. 3p — Burun omuzluğu ve entegrasyon gövdesi giriş kısmı / gövde dış çapı ≥ 1.5; teknik çizim.
9. 5p — En az iki fırlatma kılavuz ray butonu; güçlendirilmiş bölgelere montaj; sökülme önlemleri; çizim.
10. 1p — Ağırlık merkezi iki ray butonu arasında; teknik çizim.
11. 1p — UKB ve görev yükü anahtarları nozuldan en fazla 2.5 m mesafede; teknik çizim.
12. 1p — Anahtar aktifleştirmek için vida/kapak işlemi gerekmemeli; görsel ve çizim.
13. 10p — Gövde ve burun et kalınlığı mm; dayanım ispatı; teknik resim.
14. 10p — Ayırma sistemi entegrasyonu; hangi aşama/kimler/güvenlik; motor öncesi son entegrasyon; maksimum iki kişi.
15. 10p — Burun/gövde üretim metotları; teknik resimler; hazır alım üretim yöntemi.
16. 10p — İç yapısalların üretim metotları; teknik resimler/hazır alım bilgisi.
17. 15p — Roket montaj stratejisi; CAD; minimum efor/zaman; optimizasyon.
18. 10p — Motor montajı tüm montaj tamamlandıktan sonra en son; tedbirler ve sorumlular.
19. 3p — Entegrasyon cıvataları; boyut ve malzeme bilgisi; görsel teyit.
20. 3p — Motor montaj yapısalları motor ölçü/toleranslarına uygun; ölçü ve toleranslar yazı/çizimle teyit.

## IX. Uçuş Kontrol Bilgisayarı — 32 madde
1. 10p — ÖTR-KTR UKB mimarisi farkları.
2. 3p — Ana ve yedek iki farklı UKB kullanılmalı.
3. 1p — Ana UKB zorunlu ticari Sky Logic V2 olmalı.
4. 1p — A1 yedek UKB opsiyonel ticari veya özgün UKB olmalı; getiri-götürü özeti.
5. 5p — Rampadan uçuş sonuna kadar telemetriyle kesintisiz haberleşme; mimari/şema.
6. Puansız — Özgün UKB optimizasyon.
7. Puansız — Özgün UKB algoritması özgün olmalı; ekip/yetkinlik/süreç.
8. Puansız — Özgün UKB algoritmasının nihai hali.
9. 3p — Özgün/opsiyonel UKB ile zorunlu ticari UKB bağımsız çalışmalı.
10. 3p — Her UKB kendi işlemci/sensör/güç/kablolama yapısına sahip olmalı.
11. 5p — UKB’ler ayrılma eyleyicisine ortak iletişim/enerji hatlarıyla bağlanmalı; UKB’ler arası enerji aktarımı engellenmeli.
12. 5p — UKB’lerden biri bozulsa diğeri kurtarma işlevlerini eksiksiz yerine getirmeli; risk/yedekleme analizi.
13. Puansız — Özgün UKB algoritmasında en az 2 farklı sensör tipi.
14. Puansız — Özgün UKB algoritmasında en az 3 farklı sensör verisi.
15. 1p — Farklı UKB’lere bağlanan sensörler aynı olabilir; bağlantı/ortaklama anlatılmalı.
16. Puansız — Kurtarma tetiklemesi için en az 2 bağımsız kriter; GPS/sayaç olmamalı.
17. Puansız — Sensör verileri filtrelenerek kullanılmalı.
18. Puansız — Özgün UKB haberleşme özelliği veya ayrı haberleşme sistemi.
19. 1p — Dijital sinyal kullanmayan sistemler için ara elektronik bileşen; sadece UKB sinyallerini değerlendirir.
20. 3p — UKB’ler arasında elektriksel veya kablosuz bağlantı olmamalı.
21. 5p — Kurtarma sistemi istemsiz/kontrolsüz aktifleşmemeli; risk analizi.
22. 5p — Roket ve görev yükünden sürekli veri alan yer istasyonu olmalı.
23. 10p — Alıcı-verici anten seçimi için optimizasyon; ÖTR getiri-götürü özeti.
24. 5p — RF modül gücü ve link bant genişliği bütçesi; ÖTR/KTR değişim gerekçeleri.
25. 5p — Aviyonik/sensör titreşim, basınç, şok etkilerine göre seçilmeli; en az %20 tolerans.
26. 1p — Güç devrelerinde mekanik key switch kullanılmalı.
27. 1p — Anahtar kapalıyken güç elemanı hiçbir sisteme güç aktarmamalı.
28. 1p — UKB enerjilendiğinde başka sistem istemsiz aktifleşmemeli.
29. 1p — Anahtar üzerinde ışık/sesli uyarı; gövdeye gömülü tasarım.
30. 1p — İp, şönt, tornavida vb. ile UKB’ye enerji verilmemeli.
31. 1p — Li-Po kullanılıyorsa Li-Po Safe Bag kullanılmalı.
32. Puansız — Özgün UKB prototip mimari ve test videoları: algoritma testi, haberleşme testi, sensör/filtreleme testi.

## X. Ekler — 45 puan + dosya adı kritik kuralları
- Kontrol Listesi: 15p, EK-12 şablonuna uygun.
- Kütle Bütçesi: 20p, yayınlanan şablon formatında, OpenRocket ile eşleşmeli. Dosya adı: `hedefirtifa_kategori_takımadı_takımID_kutlebutcesi.xlsx`.
- OpenRocket Tasarım Bilgi Çıktısı: 10p, File > Print Design Info, tüm seçenekler işaretli, PDF formatı. Dosya adı: `hedefirtifa_kategori_takımadı_takımID_tasarimciktisi.pdf`.

KTR dosya adı: `Hedefirtifa_kategori_takımadı_takımID_KTR.pdf`
- Hedef irtifa feet cinsinden tam sayı olmalı.
- Kategori sadece A1/A2/A3/A5/A6/A7.
- Takım adında Türkçe karakter, boşluk, simge/noktalama olmamalı.
- Takım ID T3KYS ile uyumlu olmalı.

## XI. Teşekkür — puansız
Sponsorlar/finansman ve yardım eden kişiler/kuruluşlar kısa ve öz belirtilmeli.

## XII. Referanslar — 10 puan
- Referanslar rapor sonunda numaralandırılmalı.
- Metin içi atıflar köşeli numara ile olmalı: [1], [4,5], [6-8].
- Atıflar numara sırasıyla ilerlemeli.
- Standart yayın referans stili kullanılmalı.
- Web kaynakları uygun biçimde verilmeli.
- Kişisel web/özel bilgiler dipnot olarak verilmelidir.
