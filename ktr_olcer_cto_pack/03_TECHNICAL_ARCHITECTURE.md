# KTR Ölçer — Technical Architecture

## 1. Proje yapısı

```text
ktr-olcer/
  README.md
  pyproject.toml
  .env.example
  templates/
    TEKNOFEST-2026_Roket_Yarismasi_A1_KTR_Sablonu.docx
  rubrics/
    a1_ktr_2026.yaml
  samples/
  reports/
  src/ktr_olcer/
    __init__.py
    cli.py
    config.py
    models.py
    document_loader.py
    template_parser.py
    rubric_loader.py
    sectionizer.py
    evidence_extractor.py
    heuristic_scoring.py
    llm_scoring.py
    scoring_engine.py
    risk_engine.py
    report_writer.py
    utils.py
  tests/
    test_template_parser.py
    test_sectionizer.py
    test_filename_rules.py
    test_scoring_smoke.py
```

## 2. Veri akışı

```text
Input KTR file
  -> DocumentLoader
  -> NormalizedDocument
  -> Sectionizer
  -> Section/RequirementAnswer objects
  -> EvidenceExtractor
  -> ScoringEngine
       -> HeuristicScoring
       -> optional LLMScoring
       -> RiskEngine
  -> ScoreReport model
  -> Markdown/JSON/HTML writers
```

## 3. Temel modeller

### RubricRequirement
Alanlar:
- `id`: örn. `V.xi`
- `section_id`: örn. `V`
- `section_title`: örn. `Kurtarma Sistemi`
- `label`: madde metni kısa başlık
- `full_text`: şablondaki tam gereksinim metni
- `points`: `float | null`
- `is_unscored`: boolean
- `is_required`: boolean
- `elimination_risk`: boolean
- `keywords`: beklenen anahtar kelimeler
- `required_evidence_types`: `text`, `table`, `equation`, `figure`, `cad`, `screenshot`, `video`, `file_attachment`, `calculation`, `written_confirmation`
- `hard_constraints`: örn. `stability_between_1_5_2_5`, `rail_exit_speed_min_15_ms`, `payload_mass_min_4kg`

### RequirementAnswer
- `requirement_id`
- `raw_answer_text`
- `clean_answer_text`
- `char_count`
- `word_count`
- `has_placeholder`
- `detected_numbers`
- `detected_units`
- `detected_figures_nearby`
- `detected_tables_nearby`
- `detected_references`
- `evidence_snippets`

### RequirementScore
- `requirement_id`
- `max_points`
- `estimated_points`
- `confidence`: 0-1
- `status`: `full`, `partial`, `weak`, `missing`, `not_applicable`, `critical_risk`
- `reasons`
- `missing_items`
- `improvement_suggestions`
- `evidence_used`

## 4. DocumentLoader
DOCX:
- Paragrafları sırayla oku.
- Tabloları sırayla düz metne dönüştür.
- Görsel sayısını ve görselin geçtiği yakın paragrafı çıkar.
- Header/footer dahil edilebiliyorsa ekle.

PDF:
- PyMuPDF ile sayfa metni çıkar.
- Görsel blokları tespit et.
- Sayfa numarası bilgisi ekle.
- OCR opsiyonel, default kapalı.

NormalizedDocument formatı:

```json
{
  "source_path": "...",
  "file_type": "docx",
  "blocks": [
    {"type":"paragraph", "text":"...", "page": null, "index": 0},
    {"type":"table", "text":"...", "page": null, "index": 1},
    {"type":"image", "alt":"", "near_text":"...", "page": 5, "index": 2}
  ],
  "full_text": "..."
}
```

## 5. TemplateParser
Şablon içinde şunları çıkar:
- `Bölüm Başlangıcı – ...` ve `Bölüm Sonu – ...` aralıkları
- Roma rakamlı bölüm başlıkları
- `CEVAP (... Puan)` satırları
- Puansız maddeler
- `aksi halde elenecektir`, `diskalifiye`, `değerlendirmeye alınmayacaktır` risk ifadeleri
- X cevap sayacı satırları

TemplateParser çıktılarını manifest ile karşılaştır:
- Şablonda olup manifestte olmayan madde varsa uyarı.
- Manifestte olup şablonda bulunamayan madde varsa uyarı.
- Puan uyuşmazlığı varsa uyarı.

## 6. Sectionizer
Amaç: Örnek KTR dosyasını şablondaki maddelere göre bölmek.

Yöntem:
1. Bölüm başlıklarını normalize et: `V. Kurtarma Sistemi`, `V.Kurtarma Sistemi`, `Kurtarma Sistemi` varyasyonları eşleşsin.
2. Madde numaralarını eşle: `i.`, `ii.`, `iii.` veya `1.` kullanılmış olabilir.
3. `CEVAP` sonrasındaki metni bir sonraki maddeye kadar answer olarak al.
4. Placeholder metinlerini temizle.
5. Eğer ekip şablon metnini silmişse fuzzy matching ile section/answer tahmini yap ama düşük güven ver.

## 7. EvidenceExtractor
Her cevap için:
- Denklem var mı? Regex: `=`, `\frac`, `sqrt`, `Cd`, `m/s`, `N`, `kg`, `Pa`, `Mach`.
- Sayısal değer/birim var mı?
- Tablo var mı?
- Şekil/görsel/CAD/OpenRocket ekran görüntüsü yakın mı?
- Referans atfı var mı?
- Yazılı teyit var mı? Örn. “gereksinim karşılanmaktadır”, “teyit edilir”.
- Video kanıtı var mı? Örn. URL, dosya adı, “30 saniye”.

## 8. ScoringEngine
Skor iki katmanlı olmalı:

### Katman 1 — Deterministik/heuristic
- Boş cevap = 0.
- Placeholder = 0.
- Çok kısa cevap = max puanın en fazla %20’si.
- Gerekli kanıt türlerinden hiçbiri yoksa max puanın en fazla %40’ı.
- Denklem/hesap istenip denklem yoksa max puanın en fazla %50’si.
- Teknik çizim/CAD istenip görsel yoksa max puanın en fazla %60’ı.
- Yazılı teyit istenip yoksa max puanın en fazla %80’i.
- Kritik sayısal koşul yanlışsa 0 veya kritik risk.

### Katman 2 — LLM Judge opsiyonel
LLM sadece madde özelinde çalışmalı. Tüm raporu tek prompta atma. Her gereksinim için:
- Gereksinim metni
- Puan
- Cevap metni
- Kanıt özeti
- Beklenen kanıt türleri
- Sert puanlama talimatı

LLM çıktısı JSON olmalı. Geçersiz JSON gelirse fallback heuristic kullan.

## 9. Rapor formatları
### Markdown
İnsan okuması için ana çıktı.

### JSON
Makine okunur çıktı; ileride dashboard için kullanılacak.

### HTML
Renkli özet ve bölüm tabloları.

## 10. Güvenlik ve gizlilik
- Dosyalar lokal işlenmeli.
- LLM kullanımı kapalıysa dışarı veri gitmemeli.
- LLM açık ise `.env` ile açıkça etkinleştirilmeli.
- TC kimlik numaraları gibi kişisel veriler raporda maskelenmeli: `123******90`.
