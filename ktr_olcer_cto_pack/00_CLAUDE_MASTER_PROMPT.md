# KTR Ölçer — Claude Code Master Prompt

Sen bu projede **Senior Software Engineer** rolündesin. Amaç: TEKNOFEST Roket Yarışması **A1 Lise Kritik Tasarım Raporu (KTR)** şablonuna göre rapor dosyalarını otomatik inceleyen, puan tahmini yapan ve eksik/hatalı kısımlar için iyileştirme önerisi üreten bir yazılım geliştirmek.

## Kaynak dosya
Ana şablon dosyası proje kökünde `templates/TEKNOFEST-2026_Roket_Yarismasi_A1_KTR_Sablonu.docx` olarak tutulacak. Yazılım bu şablonu okuyup gereksinimleri, bölüm sınırlarını, CEVAP alanlarını, puanları, dosya adı kurallarını ve ek şartlarını çıkarabilmeli. İlk sürümde bu repo içinde ayrıca `rubrics/a1_ktr_2026.yaml` adlı elle doğrulanmış rubric manifesti de bulunacak. Parser şablondan çıkarır; manifest resmi kontrol listesidir.

## Beklenen çıktı
Kullanıcı örnek bir KTR dosyası verdiğinde yazılım:

1. Dosyayı DOCX/PDF olarak okuyacak.
2. Şablondaki bölüm yapısına göre raporu parçalara ayıracak.
3. Her gereksinim için cevap var mı, yeterli mi, kanıt/hesap/çizim/tablo/görsel/referans var mı kontrol edecek.
4. Puansız ama zorunlu/diskalifiye riski taşıyan maddeleri ayrıca işaretleyecek.
5. Tahmini puan, bölüm bazlı puan, güven skoru ve kritik risk listesi çıkaracak.
6. Her madde için “neden bu puan”, “eksik/hatalı ne”, “daha iyi nasıl yazılır” önerisi verecek.
7. Sonuçları `reports/<dosya_adi>/score_report.md`, `score_report.json`, `score_report.html` olarak üretecek.

## Önemli yaklaşım
Bu yazılım resmi jüri yerine geçmez. Çıktı adı her yerde **“tahmini puan / ön kontrol sonucu”** olmalı. Ama sistem mümkün olduğunca sert, jüri gibi ve kanıta dayalı değerlendirme yapmalı.

## Uygulama tipi
Öncelik CLI script:

```bash
python -m ktr_olcer analyze samples/ornek_ktr.docx --template templates/TEKNOFEST-2026_Roket_Yarismasi_A1_KTR_Sablonu.docx --out reports/ornek_ktr
python -m ktr_olcer batch samples/ --out reports/batch
python -m ktr_olcer validate-template templates/TEKNOFEST-2026_Roket_Yarismasi_A1_KTR_Sablonu.docx
```

Opsiyonel ikinci faz: Streamlit veya FastAPI web arayüzü.

## Teknoloji tercihi
- Python 3.11+
- `python-docx` veya `docx2python` ile DOCX metin/tablo çıkarımı
- PDF desteği için `pymupdf` (`fitz`) ve gerekirse `pdfplumber`
- Görsel var/yok tespiti için DOCX ilişkileri + PDF image block analizi
- YAML manifest için `pydantic` + `pyyaml`
- HTML rapor için `jinja2`
- Test için `pytest`
- LLM judge opsiyonel olmalı: API key yoksa heuristic engine çalışmalı; API key varsa madde bazlı derin değerlendirme yapılmalı.

## Teslim kriteri
Proje Claude Code tarafından tek başına kurulup çalıştırılabilir olacak. README, örnek komutlar, sample input yapısı, testler ve net hata mesajları şart.
