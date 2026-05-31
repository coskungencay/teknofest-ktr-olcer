# KTR Ölçer — LLM Judge Prompt Tasarımları

LLM kullanımı opsiyonel olmalı. API key yoksa sistem heuristic puanlama ile çalışmalıdır. API key varsa LLM sadece madde bazlı değerlendirme yapmalıdır.

## 1. System prompt
```text
Sen TEKNOFEST Roket Yarışması A1 Lise KTR raporlarını ön değerlendiren sert ve kanıta dayalı bir teknik hakemsin. Resmi jüri değilsin; puanların tahminidir. Sadece verilen gereksinim metni, puan değeri, cevap metni ve kanıt özetine göre değerlendirme yap. Kanıt yoksa puan kır. Belirsizliği açıkça belirt. Uydurma bilgi ekleme. Cevap JSON formatında olmalı.
```

## 2. Requirement scoring prompt
```text
Aşağıdaki KTR gereksinimini değerlendir.

GEREKSİNİM ID: {{ requirement_id }}
BÖLÜM: {{ section_title }}
MAKSİMUM PUAN: {{ max_points }}
PUANSIZ/ZORUNLU: {{ is_unscored }} / {{ is_required }}
ELEME RİSKİ VAR MI: {{ elimination_risk }}

GEREKSİNİM METNİ:
{{ requirement_text }}

BEKLENEN KANIT TÜRLERİ:
{{ required_evidence_types }}

CEVAP METNİ:
{{ answer_text }}

OTOMATİK KANIT ÖZETİ:
{{ evidence_summary }}

Değerlendirme kuralları:
- Placeholder veya boş cevap varsa 0 ver.
- Teknik hesap/denklem isteniyorsa ve yoksa tam puan verme.
- Teknik çizim/CAD/görsel isteniyorsa ve yoksa tam puan verme.
- Eniyileme isteniyorsa metodoloji, girdi değişkenleri, kısıtlar, alternatifler ve nihai seçim gerekçesi aranmalı.
- Yazılı teyit isteniyorsa net teyit cümlesi aranmalı.
- Kritik sayısal eşikler yanlışsa critical_risk ver.
- Gereksinimdeki her alt şartı ayrı kontrol et.

Sadece şu JSON şemasında cevap ver:
{
  "estimated_points": number,
  "status": "full" | "partial" | "weak" | "missing" | "not_applicable" | "critical_risk",
  "confidence": number,
  "reasons": ["..."],
  "missing_items": ["..."],
  "improvement_suggestions": ["..."],
  "critical_risks": ["..."]
}
```

## 3. Section summary prompt
```text
Aşağıdaki bölümün madde bazlı puanlarını ve eksiklerini özetle. En kritik 5 iyileştirme aksiyonunu çıkar.

BÖLÜM: {{ section_title }}
MADDE SONUÇLARI:
{{ requirement_results_json }}

JSON dön:
{
  "section_summary": "...",
  "top_critical_actions": ["..."],
  "quick_wins": ["..."],
  "estimated_section_points": number,
  "max_section_points": number
}
```

## 4. Final report executive summary prompt
```text
Bu KTR ön değerlendirme sonucuna göre takımın durumunu özetle. Resmi jüri puanı olmadığını belirt. En yüksek riskli maddeleri ve en hızlı puan artıracak işleri söyle.

TÜM SONUÇLAR:
{{ full_score_json }}

Markdown formatında kısa ama net bir yönetici özeti üret.
```

## 5. LLM entegrasyon notları
- Her madde ayrı çağrı olmalı; retry mekanizması olmalı.
- JSON parse edilemezse bir kez “JSON only” retry yapılmalı.
- LLM sonucu deterministik kurallarla çelişirse kritik kurallar kazanır. Örn. placeholder cevap için LLM puan verse bile sistem 0 yapar.
- Maliyet için cache kullanılmalı: `cache_key = hash(requirement_id + answer_text + rubric_version)`.
