"""FastAPI uygulaması — KTR Ölçer web dashboard.

API routes /api/* altındadır. Üretim build'i (frontend/dist) varsa statik olarak
köke (/) servis edilir; yoksa basit bir açılış sayfası gösterilir.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ktr_olcer import __version__
from ktr_olcer.config import Settings
from ktr_olcer.web.analysis_service import AnalysisError, run_analysis
from ktr_olcer.web.schemas import HealthResponse
from ktr_olcer.web.storage import Storage

MAX_UPLOAD_BYTES = 30 * 1024 * 1024  # 30 MB
_REPO_ROOT = Path(__file__).resolve().parents[3]
_FRONTEND_DIST = _REPO_ROOT / "frontend" / "dist"

_DISCLAIMER = (
    "Bu araç, TEKNOFEST KTR şablonuna göre otomatik ön değerlendirme ve iyileştirme "
    "önerisi üretir. Resmi jüri değerlendirmesinin yerine geçmez."
)


def get_storage(request: Request) -> Storage:
    return request.app.state.storage


def create_app(storage: Storage | None = None) -> FastAPI:
    app = FastAPI(
        title="KTR Ölçer Web",
        version=__version__,
        description="TEKNOFEST A1 Lise KTR raporu ön değerlendirme dashboard'u. " + _DISCLAIMER,
    )
    app.state.storage = storage or Storage.from_env()

    # CORS: frontend ayrı bir origin'de (örn. Vercel) olabilir. KTR_WEB_CORS_ORIGINS
    # virgülle ayrılmış origin listesi alır; verilmezse public API için "*".
    import os
    _origins_env = os.getenv("KTR_WEB_CORS_ORIGINS", "").strip()
    if _origins_env:
        allow_origins = [o.strip() for o in _origins_env.split(",") if o.strip()]
    else:
        allow_origins = ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=False,  # kimlik bilgisi/cookie kullanılmıyor; "*" ile uyumlu
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ----------------------------- API -----------------------------
    @app.get("/api/health", response_model=HealthResponse)
    def health():
        return HealthResponse(
            ok=True, app="KTR Ölçer", version=__version__,
            llm_configured=Settings.load().llm_active(),
        )

    @app.post("/api/analyze")
    async def analyze(
        file: UploadFile = File(...),
        enable_llm: bool = Form(False),
        strict_mode: bool = Form(True),
        store: Storage = Depends(get_storage),
    ):
        # Boyutu materyalize ederken sınırla (belleği şişiren büyük yüklemeleri
        # erkenden reddet).
        total = 0
        chunks: list[bytes] = []
        while chunk := await file.read(1 << 20):  # 1 MB
            total += len(chunk)
            if total > MAX_UPLOAD_BYTES:
                raise HTTPException(413, "Dosya çok büyük (en fazla 30 MB).")
            chunks.append(chunk)
        data = b"".join(chunks)
        try:
            normalized = run_analysis(
                store, file_bytes=data, filename=file.filename or "rapor",
                enable_llm=enable_llm, strict_mode=strict_mode,
            )
        except AnalysisError as exc:
            raise HTTPException(exc.status_code, exc.message) from exc
        return JSONResponse({
            "analysis_id": normalized["meta"]["analysis_id"],
            "status": "completed",
            "result": normalized,
            "download_urls": normalized["downloads"],
        })

    @app.get("/api/analyses")
    def list_analyses(store: Storage = Depends(get_storage)):
        return store.list_analyses()

    @app.get("/api/analyses/{analysis_id}")
    def get_analysis(analysis_id: str, store: Storage = Depends(get_storage)):
        try:
            normalized = store.read_normalized(analysis_id)
        except ValueError:
            raise HTTPException(404, "Analiz bulunamadı.")
        if normalized is None:
            raise HTTPException(404, "Analiz bulunamadı.")
        return normalized

    @app.get("/api/analyses/{analysis_id}/download/{fmt}")
    def download(analysis_id: str, fmt: str, store: Storage = Depends(get_storage)):
        if fmt not in {"json", "md", "html"}:
            raise HTTPException(400, "Geçersiz format. json/md/html olmalı.")
        try:
            if not store.exists(analysis_id):
                raise HTTPException(404, "Analiz bulunamadı.")
            path = store.report_file(analysis_id, fmt)
        except ValueError:
            raise HTTPException(404, "Analiz bulunamadı.")
        if not path.exists():
            raise HTTPException(404, f"Rapor dosyası yok: {fmt}")
        media = {"json": "application/json", "md": "text/markdown", "html": "text/html"}[fmt]
        return FileResponse(path, media_type=media, filename=f"score_report.{fmt}")

    @app.delete("/api/analyses/{analysis_id}")
    def delete_analysis(analysis_id: str, store: Storage = Depends(get_storage)):
        try:
            deleted = store.delete_analysis(analysis_id)
        except ValueError:
            raise HTTPException(404, "Analiz bulunamadı.")
        if not deleted:
            raise HTTPException(404, "Analiz bulunamadı.")
        return {"deleted": True, "analysis_id": analysis_id}

    # --------------------- Statik frontend / landing ---------------------
    if _FRONTEND_DIST.is_dir():
        app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")
    else:
        @app.get("/", response_class=HTMLResponse)
        def landing():
            return _LANDING_HTML

    return app


_LANDING_HTML = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<title>KTR Ölçer</title><style>body{{background:#070b14;color:#e2e8f0;
font-family:system-ui,sans-serif;max-width:760px;margin:60px auto;padding:0 20px;line-height:1.6}}
code{{background:#111827;padding:2px 6px;border-radius:6px;color:#7dd3fc}}
a{{color:#38bdf8}}</style></head><body>
<h1>KTR Ölçer — Web API çalışıyor</h1>
<p>{_DISCLAIMER}</p>
<p>Frontend henüz derlenmemiş. React arayüzünü çalıştırmak için:</p>
<pre><code>cd frontend
npm install
npm run dev</code></pre>
<p>Geliştirme arayüzü <a href="http://localhost:5173">http://localhost:5173</a> adresinde,
API <code>/api/*</code> altında çalışır. API dokümanı: <a href="/docs">/docs</a></p>
<p>Üretim için <code>npm run build</code> sonrası bu sunucu <code>frontend/dist</code>'i otomatik servis eder.</p>
</body></html>"""


# uvicorn ktr_olcer.web.app:app
app = create_app()
