# KTR Ölçer

TEKNOFEST Roket Yarışması A1 Lise KTR raporlarını resmi KTR şablonuna göre otomatik ön kontrolden geçiren yerel analiz aracı.

> Bu araç resmi TEKNOFEST jüri değerlendirmesi değildir. Şablona dayalı tahmini puan ve iyileştirme önerisi üretir.

## Özellikler
- DOCX/PDF KTR raporu analizi
- A1 KTR şablonuna göre madde bazlı puan tahmini
- Eksik/placeholder cevap tespiti
- Kritik eleme/diskalifiye riski tespiti
- Hesap, tablo, görsel, CAD, video, referans kanıt kontrolü
- Markdown/JSON/HTML rapor çıktısı
- Batch analiz
- Opsiyonel LLM destekli detaylı hakem değerlendirmesi

## Kurulum
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

## Kullanım
```bash
python -m ktr_olcer analyze samples/aspan_ktr.docx --out reports/aspan_ktr
python -m ktr_olcer batch samples/ --out reports/batch
python -m ktr_olcer validate-template templates/TEKNOFEST-2026_Roket_Yarismasi_A1_KTR_Sablonu.docx
```

## LLM kullanımı
LLM opsiyoneldir. Kullanmak için `.env` dosyasına API bilgisi eklenir:

```env
KTR_LLM_ENABLED=true
KTR_LLM_PROVIDER=openai
OPENAI_API_KEY=...
```

API key yoksa heuristic engine çalışır.

## Çıktılar
```text
reports/aspan_ktr/
  score_report.md
  score_report.json
  score_report.html
```

## Önerilen workflow
1. Resmi şablonu `templates/` altına koy.
2. KTR raporunu `samples/` altına koy.
3. Analiz çalıştır.
4. `score_report.md` içindeki kritik riskleri düzelt.
5. Raporu tekrar analiz et.
6. Puanı ve riskleri iyileştirene kadar döngüyü sürdür.
