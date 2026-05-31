# KTR Ölçer — Implementation Plan for Claude Code

## Faz 0 — Repo iskeleti
- `pyproject.toml` oluştur.
- CLI entrypoint: `ktr-olcer` ve `python -m ktr_olcer`.
- README ve `.env.example` ekle.
- `rubrics/a1_ktr_2026.yaml` başlangıç manifesti oluştur.

## Faz 1 — Doküman okuma
- DOCX loader.
- PDF loader.
- NormalizedDocument modeli.
- Görsel/tablo/paragraf bloklarını sırayla koru.
- Placeholder temizleme fonksiyonu.

## Faz 2 — Şablon parser + manifest doğrulama
- Bölüm başlangıç/sonu tespiti.
- CEVAP ve puan tespiti.
- Roma madde numarası tespiti.
- Manifest ile karşılaştırma raporu.

## Faz 3 — Rapor sectionizer
- Girdi KTR dosyasını manifestteki section/requirement yapısına eşle.
- CEVAP altındaki metni çıkar.
- Şablon bozulmuşsa fuzzy matching.

## Faz 4 — Evidence extractor
- Anahtar kelime, birim, denklem, tablo, görsel, video, referans tespiti.
- Her madde için evidence summary üret.

## Faz 5 — Heuristic scoring
- Genel puan kırma kuralları.
- Özel kritik sayısal kontroller.
- X cevap sayacı kontrolü.
- Dosya adı ve ek kontrolü.

## Faz 6 — Rapor üretimi
- Markdown writer.
- JSON writer.
- HTML writer.
- Batch summary CSV.

## Faz 7 — LLM judge opsiyonel
- Provider abstraction: `BaseLLMJudge`, `OpenAIJudge`, `AnthropicJudge`, `MockJudge`.
- Promptlar `prompts/` klasöründe.
- JSON validation ve fallback.
- Cache.

## Faz 8 — Testler ve hardening
- Acceptance tests.
- Hatalı dosya, bozuk PDF, şablon dışı rapor gibi durumlarda düzgün hata.
- Türkçe karakter normalize.
- Büyük dosya performansı.

## Faz 9 — Opsiyonel UI
- Streamlit web arayüzü:
  - Şablon yükle
  - Rapor yükle
  - Analiz et
  - HTML/MD/JSON indir

## Kod kalitesi notları
- Tüm regex ve scoring kuralları ayrı dosyada olmalı.
- Magic string azalt.
- Manifest versiyonlanmalı.
- Her requirement için `id` değişmemeli.
- Rapor üretimi deterministik olmalı.
- Hatalar kullanıcı dostu Türkçe mesaj vermeli.
