# KTR Ölçer — Product Requirements Document

## 1. Problem
ASPAN Roket Takımı KTR aşamasında raporunu TEKNOFEST A1 Lise KTR şablonuna uygun ve yüksek puan alacak şekilde hazırlamak istiyor. KTR şablonu çok sayıda gereksinim, puanlı madde, puansız ama zorunlu madde, diskalifiye riski ve dosya adı/ek formatı şartı içeriyor. İnsan eliyle kontrol etmek zaman alıyor ve eksik maddeler kaçabiliyor.

## 2. Hedef
“KTR Ölçer” adlı yazılım, KTR raporunu şablona göre otomatik ön değerlendirmeden geçirerek:

- Tahmini puan verir.
- Eksik/boş/zayıf cevapları bulur.
- Diskalifiye riski taşıyan maddeleri kırmızı alarm olarak gösterir.
- Her madde için teknik iyileştirme önerisi üretir.
- Raporu bölüm/madde bazında kanıtlarla inceler.

## 3. Kullanıcılar
- ASPAN Roket Takımı üyeleri
- Rapor koordinatörü
- Alt sistem sorumluları: kurtarma, yapısal, aerodinamik, UKB/aviyonik, görev yükü
- Danışman öğretmen

## 4. Ana senaryolar
### Senaryo A — Tek rapor analizi
Kullanıcı bir KTR DOCX/PDF dosyası verir. Sistem raporu analiz eder ve puan raporu üretir.

### Senaryo B — Birden fazla örnek rapor analizi
Kullanıcı `samples/` klasörüne farklı KTR dosyaları koyar. Sistem hepsini analiz eder, karşılaştırmalı tablo üretir.

### Senaryo C — Şablon doğrulama
Kullanıcı resmi şablonu verir. Sistem şablondaki bölüm başlangıç/sonu, CEVAP alanları ve puan etiketlerini çıkarır; rubric manifest ile farkları raporlar.

### Senaryo D — Bölüm bazlı iyileştirme
Kullanıcı sadece “V. Kurtarma Sistemi” gibi bir bölümü kontrol ettirir. Sistem o bölüm için detaylı eksik listesi ve örnek geliştirme önerileri verir.

## 5. Başarı kriterleri
- Rapor bölümleri doğru ayrıştırılmalı.
- Şablonda yer alan zorunlu maddelerin en az %95’i rubric manifestte temsil edilmeli.
- Boş placeholder cevapları yakalanmalı: “Metin girmek için buraya tıklayın veya dokunun.”
- “CEVAP” altında gerçek içerik var mı kontrol edilmeli.
- Puanlı ve puansız maddeler ayrılmalı.
- Diskalifiye/eleme riski ayrı gösterilmeli.
- Tahmini puan yanında güven seviyesi verilmeli.
- Her puan için kanıt snippet’i gösterilmeli.
- Çıktılar tekrar üretilebilir olmalı.

## 6. Kapsam dışı
- Resmi jüri puanını garanti etmek.
- CAD/OpenRocket dosyalarını fiziksel olarak doğrulamak.
- Gerçek motor/paraşüt/yapısal güvenlik onayı vermek.
- Video dosyalarının içeriğini otomatik doğrulamak. İlk sürümde video linki/dosyası var mı kontrol edilir.

## 7. Kritik notlar
- Sistem “yüksek puan almak için yanıltıcı bilgi üretme” aracı değildir; eksik kanıtları dürüstçe işaretler.
- Teknik güvenlik hesapları yanlışsa “hesap var” diye tam puan verilmemeli; birim, denklem, varsayım ve sonuç tutarlılığı aranmalı.
- Jüri gibi davran: kanıt yoksa puan kır.
