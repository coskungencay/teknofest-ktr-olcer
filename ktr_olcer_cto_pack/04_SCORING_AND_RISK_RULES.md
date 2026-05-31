# KTR Ölçer — Scoring & Risk Rules

## 1. Puanlama felsefesi
Bu sistem “jüriyi kandıracak şekilde olumlu yorumlama” yapmayacak. Kanıt yoksa puan kıracak. Özellikle KTR şablonunda birçok madde “yazılı teyit”, “hesap”, “denklem”, “teknik çizim”, “CAD görüntüsü”, “OpenRocket ekran görüntüsü”, “test videosu” ister. Cevap metninde iddia var ama kanıt yoksa tam puan verilmez.

## 2. Temel durumlar
- `missing`: Cevap yok veya placeholder kalmış.
- `weak`: Cevap var ama çok kısa/genel/kanıtsız.
- `partial`: Bazı alt şartlar karşılanmış.
- `full`: Madde gereksinimleri büyük ölçüde karşılanmış.
- `critical_risk`: Eleme/diskalifiye/değerlendirmeye alınmama riski var.
- `not_applicable`: Sadece gerçekten uygulanamaz maddelerde; gerekçeli olmalı.

## 3. Genel puan kırma kuralları
| Koşul | Maksimum puan tavanı |
|---|---:|
| Cevap yok | 0% |
| Placeholder kaldı | 0% |
| Cevap 100 karakterden kısa ve teknik kanıt yok | 20% |
| Yazılı teyit isteniyor ama teyit cümlesi yok | 80% |
| Hesap/denklem isteniyor ama yok | 50% |
| Teknik çizim/CAD isteniyor ama görsel yok | 60% |
| OpenRocket ekran görüntüsü isteniyor ama yok | 60% |
| Test/video isteniyor ama video/link yok | 50% |
| Eniyileme isteniyor ama alternatif/kısıt/metodoloji yok | 45% |
| ÖTR-KTR farkı isteniyor ama ÖTR referansı yok | 60% |
| Kritik sayısal eşik yanlış | 0-30% + risk |

## 4. Özel kritik kurallar
### Genel Hususlar
- Takım kişi sayısı 6’dan az veya 15’ten fazla ise kritik risk.
- A1 kategorisi için lise öğrencisi teyidi yoksa kritik risk.
- ÖTR-KTR hedef irtifa farkı %5’ten büyükse kritik risk.

### Operasyonel Konsept
- Görev yükü roketten farklı paraşütle kurtarılmıyorsa kritik risk.
- x1-x5/t1 değerleri yoksa yüksek puan verilmez.
- Uçuş tablosu veya grafik yoksa puan ciddi kırılır.

### Kurtarma
- Bağımsız görev yükü paraşütü anlatılmamışsa kritik risk.
- Sıkı geçme kullanıldığı belirtilmişse kritik risk.
- Shear pin/ayırma hesapları ve yer testi yoksa V.xi ciddi puan kaybı.

### Görev Yükü
- Görev yükü kütlesi 4.0 kg altında ise kritik risk.
- Turuncu renk, buzzer 100 m, flaşlı ışık, ID/ad/tel yoksa VI.vi puanı kırılır.

### Aerodinamik
- Yüzey pürüzlülüğü ispatlanmadıysa veya Regular Paint 60 µm güncellemesi yapılmadıysa eleme riski.
- Stabilite 0.3 Mach’ta 1.5-2.5 dışında ise kritik risk.
- Rampadan çıkış hızı A1 için 15 m/s altında ise kritik risk.

### Yapısal
- Aerodinamik yüzeylerde PVC/kraft/PLA kullanıldıysa kritik risk.
- En az 3 basınç dengeleme deliği yoksa risk.
- Burun omuzluğu oranı <1.5 ise risk.
- CG iki ray butonu arasında değilse risk.
- Motor montajı en son değilse risk.

### UKB
- Ana + yedek iki farklı UKB yoksa kritik risk.
- Ana UKB Sky Logic V2 değilse kritik risk.
- UKB’ler arası elektriksel/kablosuz bağlantı varsa kritik risk.
- Key switch yoksa risk.
- Li-Po kullanılıp Safe Bag teyidi yoksa risk.

### Ekler ve dosya adları
- KTR dosya adı şablona uymuyorsa “değerlendirmeye alınmama” riski.
- Kütle bütçesi dosya adı/formatı yanlışsa ilgili ek değerlendirmeye alınmama riski.
- OpenRocket tasarım çıktısı PDF değilse veya dosya adı yanlışsa risk.

## 5. Alt puanlama mantığı
Her madde için puan 5 bileşenden oluşabilir:

1. **Kapsam**: Gereksinim alt maddeleri cevaplanmış mı? %30
2. **Kanıt**: Hesap/tablo/çizim/görsel/video var mı? %25
3. **Teknik doğruluk**: Sayısal eşikler, birimler, mantık doğru mu? %25
4. **Şablon uyumu**: CEVAP altında, madde korunmuş, X sayacı doğru mu? %10
5. **Yazım/ikna**: Net, kritik tasarım seviyesinde, gereksiz uzun değil mi? %10

Bu oranlar her maddeye göre manifestte override edilebilir.

## 6. Güven skoru
- `0.90-1.00`: Cevap doğrudan parse edildi, kanıt açık, kural deterministik.
- `0.70-0.89`: Cevap parse edildi ama teknik doğruluk kısmen yoruma açık.
- `0.50-0.69`: Şablon bozulmuş veya kanıtlar belirsiz.
- `<0.50`: OCR/fuzzy match/eksik bağlam; insan incelemesi şart.

## 7. Rapor dili
Her madde raporunda şu format kullanılmalı:

```markdown
### V.xi — Ayırma sistemi hesapları ve yer testi — 20 puan
Tahmini: 12 / 20  | Durum: partial | Güven: 0.78

Kanıt:
- “... shear pin ... 3 adet M2 naylon ...”
- “... kapalı hacim test videosu ...”

Eksikler:
- Basınç/kuvvet hesabında birim dönüşümü açık değil.
- 30 saniyelik video linki verilmiş ama test düzeneği görseli yok.

Daha iyi nasıl yazılır:
- Shear pin kesme kuvveti, gerekli basınç, SGG hacmi ve güvenlik katsayısı aynı tabloda verilmeli.
- Test düzeneği fotoğrafı, test tarihi, sorumlu kişi ve başarı kriteri eklenmeli.
```
