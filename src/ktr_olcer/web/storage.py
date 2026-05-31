"""Analiz çıktıları ve yüklenen dosyalar için dosya tabanlı depolama.

Her analiz `reports/web/<analysis_id>/` altında saklanır:
  - score_report.json / .md / .html  (rapor çıktıları)
  - normalized.json                  (frontend için sabit shape, önbellek)
  - web_meta.json                    (liste/özet bilgisi)
"""

from __future__ import annotations

import json
import re
import secrets
import shutil
from datetime import datetime
from pathlib import Path

SUPPORTED_SUFFIXES = {".docx", ".pdf"}
_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_filename(name: str) -> str:
    """Yol bileşenlerini at, güvenli bir dosya adı üret."""
    base = Path(name).name
    base = _SAFE_RE.sub("_", base).strip("._") or "rapor"
    return base[:120]


class Storage:
    """reports/web ve uploads/web dizinlerini yönetir."""

    def __init__(self, reports_dir: Path, uploads_dir: Path):
        self.reports_dir = Path(reports_dir)
        self.uploads_dir = Path(uploads_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls) -> "Storage":
        import os

        # Vercel (ve benzeri serverless) yalnızca /tmp'ye yazılabilir; orası
        # geçici/instance-bazlıdır (geçmiş kalıcı olmaz).
        serverless = bool(os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
        default_reports = "/tmp/ktr/reports" if serverless else "reports/web"
        default_uploads = "/tmp/ktr/uploads" if serverless else "uploads/web"
        reports = Path(os.getenv("KTR_WEB_REPORTS_DIR") or default_reports)
        uploads = Path(os.getenv("KTR_WEB_UPLOADS_DIR") or default_uploads)
        return cls(reports, uploads)

    # --- kimlik / yollar ---
    def new_analysis_id(self) -> str:
        return datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + secrets.token_hex(3)

    def analysis_dir(self, analysis_id: str) -> Path:
        return self.reports_dir / _safe_id(analysis_id)

    def report_file(self, analysis_id: str, fmt: str) -> Path:
        ext = {"json": "json", "md": "md", "html": "html"}.get(fmt)
        if ext is None:
            raise ValueError(f"Geçersiz format: {fmt}")
        return self.analysis_dir(analysis_id) / f"score_report.{ext}"

    # --- yükleme ---
    def save_upload(self, analysis_id: str, filename: str, data: bytes) -> Path:
        safe = safe_filename(filename)
        dest = self.uploads_dir / f"{_safe_id(analysis_id)}__{safe}"
        dest.write_bytes(data)
        return dest

    # --- meta ---
    def write_meta(self, analysis_id: str, meta: dict) -> None:
        d = self.analysis_dir(analysis_id)
        d.mkdir(parents=True, exist_ok=True)
        (d / "web_meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def read_meta(self, analysis_id: str) -> dict | None:
        f = self.analysis_dir(analysis_id) / "web_meta.json"
        if not f.exists():
            return None
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            return None

    def write_normalized(self, analysis_id: str, normalized: dict) -> None:
        d = self.analysis_dir(analysis_id)
        d.mkdir(parents=True, exist_ok=True)
        (d / "normalized.json").write_text(
            json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def read_normalized(self, analysis_id: str) -> dict | None:
        f = self.analysis_dir(analysis_id) / "normalized.json"
        if not f.exists():
            return None
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            return None

    # --- listeleme / silme ---
    def list_analyses(self) -> list[dict]:
        out: list[dict] = []
        if not self.reports_dir.exists():
            return out
        for d in self.reports_dir.iterdir():
            if not d.is_dir():
                continue
            try:
                meta = self.read_meta(d.name)
            except ValueError:
                continue  # disk üzerindeki ayrıştırılamayan dizin adını atla
            if meta:
                out.append(meta)
        # created_at + analysis_id ile deterministik, yeniden-eskiye sıralama
        # (aynı saniyedeki analizlerde sıra kaymasın).
        out.sort(key=lambda m: (m.get("created_at", ""), m.get("analysis_id", "")), reverse=True)
        return out

    def exists(self, analysis_id: str) -> bool:
        return self.analysis_dir(analysis_id).is_dir()

    def delete_analysis(self, analysis_id: str) -> bool:
        d = self.analysis_dir(analysis_id)
        if not d.is_dir():
            return False
        shutil.rmtree(d, ignore_errors=True)
        # İlgili yükleme(ler)i de sil.
        for up in self.uploads_dir.glob(f"{_safe_id(analysis_id)}__*"):
            try:
                up.unlink()
            except OSError:
                pass
        return True


def _safe_id(analysis_id: str) -> str:
    """analysis_id yol kaçışına karşı sertleştirilir."""
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "", analysis_id or "")
    if not cleaned:
        raise ValueError("Geçersiz analiz kimliği.")
    return cleaned
