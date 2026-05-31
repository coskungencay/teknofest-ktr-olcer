# KTR Ölçer — Report Output Specification

## 1. Markdown rapor yapısı
`reports/<analysis_name>/score_report.md`

```markdown
# KTR Ölçer Ön Değerlendirme Raporu

> Bu rapor resmi TEKNOFEST jüri değerlendirmesi değildir. Şablona dayalı otomatik ön kontroldür.

## 1. Genel Özet
- Dosya: ...
- Tarih: ...
- Kategori tespiti: A1
- Tahmini toplam puan: ... / ...
- Güven seviyesi: ...
- Kritik risk sayısı: ...
- Boş/placeholder cevap sayısı: ...

## 2. En Kritik Riskler
| Öncelik | Madde | Risk | Aksiyon |
|---|---|---|---|

## 3. Bölüm Bazlı Puan
| Bölüm | Tahmini | Maks | Oran | Durum |
|---|---:|---:|---:|---|

## 4. Hızlı Puan Artıracak Aksiyonlar
1. ...

## 5. Madde Bazlı Detay
### I. Terimler
...

## 6. Dosya Adı ve Ek Kontrolleri
...

## 7. JSON Eki
`score_report.json` dosyasına bakınız.
```

## 2. JSON şeması
`reports/<analysis_name>/score_report.json`

```json
{
  "metadata": {
    "source_file": "...",
    "analyzed_at": "...",
    "rubric_version": "a1_ktr_2026",
    "official_score_disclaimer": true
  },
  "summary": {
    "estimated_points": 0,
    "max_points": 0,
    "percentage": 0,
    "confidence": 0,
    "critical_risk_count": 0,
    "missing_answer_count": 0,
    "placeholder_count": 0
  },
  "sections": [
    {
      "section_id": "V",
      "title": "Kurtarma Sistemi",
      "estimated_points": 0,
      "max_points": 0,
      "requirements": [
        {
          "id": "V.xi",
          "max_points": 20,
          "estimated_points": 0,
          "status": "partial",
          "confidence": 0.78,
          "reasons": [],
          "missing_items": [],
          "improvement_suggestions": [],
          "critical_risks": [],
          "evidence_snippets": []
        }
      ]
    }
  ],
  "filename_checks": {
    "ktr_filename_valid": true,
    "issues": []
  },
  "attachments_checks": {
    "mass_budget_found": false,
    "openrocket_output_found": false,
    "checklist_found": false,
    "issues": []
  }
}
```

## 3. HTML rapor
Basit ama premium ve okunabilir:
- Üstte skor kartları.
- Kırmızı: critical risk.
- Sarı: partial/weak.
- Yeşil: full.
- Her bölüm accordion gibi açılabilir.
- Madde detayında kanıt snippet’leri ve iyileştirme önerileri.

## 4. Console çıktısı
CLI çalışınca kısa özet:

```text
KTR Ölçer tamamlandı.
Dosya: samples/aspan_ktr.docx
Tahmini Puan: 312 / 449 (%69.5)
Kritik Risk: 7
Boş Cevap: 3
Rapor: reports/aspan_ktr/score_report.md
```

Not: Maksimum puan manifestten hesaplanmalı. Şablondaki bazı puan ifadeleri farklı yorumlanabileceği için `max_points` yanında `rubric_notes` alanı bulunmalı.
