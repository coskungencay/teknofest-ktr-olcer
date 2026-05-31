# KTR Ölçer

TEKNOFEST Roket Yarışması **A1 Lise Kritik Tasarım Raporu (KTR)** dosyalarını resmi
KTR şablonu/rubric'ine göre otomatik ön kontrolden geçiren **yerel** analiz aracı.

> ⚠️ Bu araç resmi TEKNOFEST jüri değerlendirmesi **değildir**. Şablona dayalı
> **tahmini puan** ve iyileştirme önerisi üretir. Amaç, eksik kanıtları dürüstçe
> işaretlemek ve raporu jüri öncesi güçlendirmektir.

## Özellikler
- DOCX / PDF KTR raporu analizi (PDF için opsiyonel `[pdf]` eklentisi)
- A1 KTR rubric manifestine göre **madde bazlı** puan tahmini (95 gereksinim, I–XII)
- Boş / placeholder cevap tespiti (örn. *“Metin girmek için buraya tıklayın…”*)
- Kritik **eleme / diskalifiye** riski tespiti ve sayısal eşik kontrolleri
  (rampa çıkış hızı ≥15 m/s, stabilite 1.5–2.5, görev yükü ≥4 kg, Sky Logic V2, …)
- Hesap / tablo / görsel / CAD / OpenRocket görüntüsü / video / referans kanıt kontrolü
- Dosya adı ve ek (kütle bütçesi, OpenRocket çıktısı, kontrol listesi) kontrolü
- `score_report.md` / `.json` / `.html` çıktısı + toplu (batch) analiz + CSV özet
- Opsiyonel LLM destekli derin madde değerlendirmesi (API key yoksa tamamen yerel)
- TC kimlik gibi kişisel verilerin raporda maskelenmesi (`123******01`)

## Kurulum
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"          # çekirdek + test
pip install -e ".[pdf]"          # (opsiyonel) PDF desteği: PyMuPDF + pdfplumber
```
> Python 3.11+ gerekir (3.14 ile test edilmiştir).

## Hızlı başlangıç
Resmi şablon/örnek rapor elinizde yoksa, aracı denemek için sentetik örnek üretin:
```bash
python scripts/generate_sample.py        # samples/ altına 2 örnek DOCX üretir
python -m ktr_olcer analyze samples/12000_A1_ASPAN_T3K0001_KTR.docx --out reports/ornek
```
Konsol özeti:
```text
KTR Ölçer tamamlandı.
Dosya: samples/12000_A1_ASPAN_T3K0001_KTR.docx
Tahmini Puan: 290.5 / 551 (%52.7)
Kritik Risk: 2
Boş Cevap: 5
Rapor: reports/ornek/score_report.md
```

## Kullanım
```bash
# Tek rapor  (--rubric vermezsen paket içindeki varsayılan manifest kullanılır)
python -m ktr_olcer analyze <rapor.docx|pdf> --out reports/<ad> [--section V] [--rubric src/ktr_olcer/rubrics/a1_ktr_2026.yaml]

# Toplu analiz (klasördeki tüm .docx/.pdf)
python -m ktr_olcer batch samples/ --out reports/batch

# Resmi şablonu manifest ile karşılaştır
python -m ktr_olcer validate-template templates/TEKNOFEST-2026_Roket_Yarismasi_A1_KTR_Sablonu.docx
```

## LLM (opsiyonel)
LLM kapalıyken sistem yalnızca yerel heuristic motoruyla çalışır; **dışarı veri gitmez**.
Açmak için `.env` oluşturun (`.env.example`'a bakın):
```env
KTR_LLM_ENABLED=true
KTR_LLM_PROVIDER=openai        # openai | anthropic | mock
KTR_LLM_MODEL=gpt-4o-mini
OPENAI_API_KEY=...
```
LLM yalnızca **madde bazında** çağrılır; bozuk JSON gelirse heuristic skora döner.
Deterministik kritik kurallar her zaman kazanır (placeholder cevap LLM puan verse bile 0 kalır).

## Çıktılar
```text
reports/<ad>/
  score_report.md      # insan okuması için ana çıktı
  score_report.json    # makine okunur (Pydantic şemasına uygun)
  score_report.html    # renkli, accordion bölümlü premium özet
reports/batch/batch_summary.csv
```

## Manifest hakkında
`src/ktr_olcer/rubrics/a1_ktr_2026.yaml` resmi kontrol listesidir (insan-doğrulanmış; pakete
gömülüdür, böylece kurulu wheel'de de varsayılan olarak bulunur). `validate-template`
resmi şablonu bu manifestle karşılaştırır. Maksimum puan **manifestten** hesaplanır
(toplam 551; raporlardaki örnek sayılar yalnızca örnektir). Yeni bir sürüm için
`version` artırılmalı ve `id` değerleri korunmalıdır.

## Mimari
```text
Input KTR -> DocumentLoader -> NormalizedDocument -> Sectionizer
          -> EvidenceExtractor -> HeuristicScoring + RiskEngine (+ opsiyonel LLM)
          -> ScoreReport -> Markdown / JSON / HTML
```
Kaynak: `src/ktr_olcer/`. Tüm regex ve puanlama kuralları `utils.py` / `constants.py`
içinde toplanmıştır. Kısıt sözlüğü (`HARD_CONSTRAINTS`) rubric ile risk motoru arasındaki
ortak sözleşmedir.

## Web Dashboard (opsiyonel)
CLI'ye dokunmadan eklenen, modern (Grafana benzeri) yerel web arayüzü: dosya yükle →
analiz et → interaktif dashboard. Backend FastAPI, frontend Vite + React + TypeScript + Tailwind.

### Backend (FastAPI)
```bash
pip install -e ".[web]"            # fastapi + uvicorn + python-multipart
python -m ktr_olcer.web            # http://127.0.0.1:8000  (API: /api, docs: /docs)
# veya: uvicorn ktr_olcer.web.app:app --reload
```
Ortam değişkenleri: `KTR_WEB_HOST`, `KTR_WEB_PORT`, `KTR_WEB_RELOAD`,
`KTR_WEB_REPORTS_DIR` (varsayılan `reports/web`), `KTR_WEB_UPLOADS_DIR` (`uploads/web`).

### Frontend (geliştirme)
```bash
cd frontend
npm install
npm run dev                        # http://localhost:5173  (/api isteklerini 8000'e proxy'ler)
```
İki terminal: biri `python -m ktr_olcer.web` (API), biri `npm run dev` (UI).

### Frontend (üretim / tek sunucu)
```bash
cd frontend && npm run build       # frontend/dist üretir
python -m ktr_olcer.web            # dist varsa otomatik servis edilir -> http://127.0.0.1:8000
```

### Web API uç noktaları
- `GET  /api/health`
- `POST /api/analyze` (multipart: `file`, `enable_llm`, `strict_mode`)
- `GET  /api/analyses` · `GET /api/analyses/{id}` · `DELETE /api/analyses/{id}`
- `GET  /api/analyses/{id}/download/{json|md|html}`

`result_normalizer.py` CLI çıktısını sabit bir API shape'ine çevirir; frontend yalnızca
bu kararlı yapıya bağlıdır.

> Web arayüzü de resmi jüri değildir; aynı yasal uyarı dashboard'da gösterilir.

## Yayına Alma (Deploy) — Vercel (frontend) + Render (backend)
Frontend statik olarak Vercel'de, FastAPI backend Render'da çalışır. (Vercel serverless
PyMuPDF + dosya sistemi + ~4.5MB gövde limiti nedeniyle tek başına bu backend'e uygun değil.)

**1) Backend → Render**
- Render → **New + → Blueprint** → bu repoyu seç (`render.yaml` otomatik algılanır).
- Servis kalkınca URL'i not al: `https://teknofest-ktr-olcer-api.onrender.com`
- (İstersen `KTR_WEB_CORS_ORIGINS` env'ini Vercel URL'inle sınırla; varsayılan `*`.)
- Doğrula: `https://<render-url>/api/health` → `{"ok": true}`

**2) Frontend → Vercel**
- Vercel → **Add New → Project** → bu repoyu import et.
- Ayarlar `vercel.json`'dan gelir (build: `frontend`, output: `frontend/dist`).
- **Environment Variables** → `VITE_API_BASE = https://<render-url>` ekle (build zamanında gömülür).
- Deploy et → `https://teknofest-ktr-olcer.vercel.app` herkese açık.

Notlar:
- Render ücretsiz planında ilk istekte cold start (~30 sn) olabilir; disk geçicidir
  (analiz geçmişi instance yeniden başlayınca sıfırlanır). Kalıcı geçmiş için Render disk
  eklentisi veya bir DB gerekir.
- Büyük PDF'ler (ör. 20MB+) Render'da sorunsuz; tek-servis (Render) deploy de mümkün:
  `pip install '.[web,pdf]'` + `uvicorn ktr_olcer.web.app:app` aynı serviste frontend'i de sunar
  (önce `cd frontend && npm run build`).

## Testler
```bash
pytest -q                          # CLI + web backend
cd frontend && npm run build       # frontend tip kontrolü + derleme
cd frontend && npm run test        # frontend bileşen testleri (vitest)
```

## Önerilen iş akışı
1. Resmi şablonu `templates/` altına koyun (varsa `validate-template` ile doğrulayın).
2. KTR raporunu `samples/` altına koyun ve `analyze` çalıştırın.
3. `score_report.md` içindeki **kritik riskleri** ve **hızlı aksiyonları** giderin.
4. Raporu tekrar analiz edin; puan ve riskler iyileşene kadar döngüyü sürdürün.
