# KTR Ölçer — Acceptance Tests

## 1. Kurulum testi
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
python -m ktr_olcer --help
```
Beklenen: CLI yardım metni gelir.

## 2. Şablon parse testi
```bash
python -m ktr_olcer validate-template templates/TEKNOFEST-2026_Roket_Yarismasi_A1_KTR_Sablonu.docx
```
Beklenen:
- Bölümler I-XII bulunur.
- III için 7, V için 11, VI için 8, VII için 6, VIII için 20, IX için 32 madde bulunur.
- CEVAP alanları tespit edilir.
- Puansız maddeler ayrılır.

## 3. Boş şablon analizi
Boş/placeholder dolu resmi şablon analiz edilir.

Beklenen:
- Placeholder cevapların çoğu 0 puan alır.
- `missing`/`placeholder` sayısı yüksek çıkar.
- Sistem crash etmez.

## 4. İyi doldurulmuş örnek madde testi
Test fixture içinde V.xi cevabı hesap, denklem, test açıklaması ve video linkiyle doldurulur.

Beklenen:
- V.xi status `partial` veya `full` olur.
- Puan 0’dan büyük çıkar.
- Evidence snippet içinde shear pin/test/video ifadeleri yakalanır.

## 5. Kritik sayısal koşul testi
Aerodinamik rampadan çıkış hızı cevabına `12 m/s` yazılır.

Beklenen:
- VII.vi critical risk alır.
- A1 minimum 15 m/s uyarısı verilir.

## 6. Dosya adı testi
Girdi dosyaları:
- `12345_A1_ASPAN_123456_KTR.pdf` → takım adı büyük harf konusu normalize edilmeli; Türkçe karakter yoksa geçebilir.
- `1500m_A1_ASPAN_123456_KTR.pdf` → hedef irtifa feet tam sayı değil, fail.
- `12345_A1_ASPAN Roket_123456_KTR.pdf` → boşluk var, fail.
- `12345_A1_ASPANRoket_123456_KTR.docx` → KTR final adı PDF değilse uyarı.

## 7. Batch testi
```bash
python -m ktr_olcer batch samples/ --out reports/batch
```
Beklenen:
- Her dosya için ayrı klasör.
- `batch_summary.csv` oluşur.

## 8. JSON validasyon testi
`score_report.json` Pydantic modelinden geçmeli.

## 9. LLM kapalı testi
`.env` içinde API key yokken analiz çalışmalı.

## 10. LLM açık testi
Mock LLM provider ile JSON scoring çalışmalı; bozuk JSON gelince fallback devreye girmeli.

## 11. Kişisel veri maskeleme testi
TC kimlik gibi 11 haneli değerler rapor özetinde maskelenmeli.

Beklenen:
- Ham kaynak dosya değişmez.
- Çıktı raporda `123******90` gibi maskelenir.
