"""Web analiz servisi — mevcut analiz motorunu DOĞRUDAN (subprocess'siz) çağırır."""

from __future__ import annotations

import logging
from pathlib import Path

from ktr_olcer.config import Settings
from ktr_olcer.document_loader import DocumentLoadError
from ktr_olcer.report_writer import mask_obj, write_reports
from ktr_olcer.rubric_loader import RubricError, load_rubric
from ktr_olcer.scoring_engine import analyze_document
from ktr_olcer.utils import mask_tckn
from ktr_olcer.web.result_normalizer import normalize
from ktr_olcer.web.storage import SUPPORTED_SUFFIXES, Storage, safe_filename

_log = logging.getLogger(__name__)


class AnalysisError(Exception):
    """Kullanıcı dostu (Türkçe) analiz hatası."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


# Rubric'i bir kez yükle (süreç boyunca yeniden kullan).
_RUBRIC = None


def _get_rubric():
    global _RUBRIC
    if _RUBRIC is None:
        try:
            _RUBRIC = load_rubric()
        except RubricError as exc:
            raise AnalysisError(f"Rubric yüklenemedi: {exc}", 500) from exc
    return _RUBRIC


def _build_settings(enable_llm: bool) -> Settings:
    settings = Settings.load()
    if not enable_llm:
        settings.llm_enabled = False
    # enable_llm True ise: yalnızca .env'de geçerli sağlayıcı/anahtar varsa etkinleşir
    # (settings.llm_active() kontrol eder). Anahtar yoksa heuristic'e düşer.
    return settings


def run_analysis(
    storage: Storage,
    *,
    file_bytes: bytes,
    filename: str,
    enable_llm: bool = False,
    strict_mode: bool = True,
) -> dict:
    """Yükleneni analiz eder, raporları yazar, normalized sonucu döner."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise AnalysisError(
            f"Desteklenmeyen dosya tipi: '{suffix or filename}'. Yalnızca .docx ve .pdf kabul edilir.",
            422,
        )
    if not file_bytes:
        raise AnalysisError("Boş dosya yüklendi.", 422)

    analysis_id = storage.new_analysis_id()
    upload_path = storage.save_upload(analysis_id, filename, file_bytes)
    settings = _build_settings(enable_llm)
    rubric = _get_rubric()

    completed = False
    try:
        try:
            report = analyze_document(str(upload_path), rubric, settings)
        except DocumentLoadError as exc:
            _log.warning("Belge okunamadı (analysis_id=%s): %s", analysis_id, exc)
            raise AnalysisError(
                "Dosya okunamadı veya bozuk. Lütfen geçerli bir .docx/.pdf yükleyin.", 422
            ) from exc
        except Exception as exc:  # pragma: no cover - beklenmeyen
            _log.exception("Analiz sırasında beklenmeyen hata (analysis_id=%s)", analysis_id)
            raise AnalysisError("Analiz sırasında beklenmeyen bir hata oluştu.", 500) from exc

        out_dir = storage.analysis_dir(analysis_id)
        write_reports(report, out_dir)

        created_at = report.metadata.analyzed_at
        # Normalizer'a MASKELENMIŞ raporu ver (TC kimlik gibi kişisel veriler
        # API yanıtında ve normalized.json'da sızmasın).
        normalized = normalize(
            mask_obj(report.to_json_dict()),
            analysis_id=analysis_id,
            filename=filename,
            created_at=created_at,
        )
        # strict_mode şu an motorun varsayılan davranışıdır; bilgi olarak saklanır.
        normalized["meta"]["strict_mode"] = bool(strict_mode)
        normalized["meta"]["enable_llm"] = bool(normalized["meta"].get("llm_used"))
        storage.write_normalized(analysis_id, normalized)
        completed = True
    finally:
        if not completed:
            # Başarısız/iptal: artık dosya yükleme dosyasını bırakma.
            try:
                upload_path.unlink(missing_ok=True)
            except OSError:
                pass

    storage.write_meta(analysis_id, {
        "analysis_id": analysis_id,
        "filename": mask_tckn(safe_filename(filename)),
        "created_at": created_at,
        "status": "completed",
        "score_percent": normalized["score"]["percent"],
        "score_earned": normalized["score"]["earned"],
        "score_max": normalized["score"]["max"],
        "confidence": normalized["score"]["confidence"],
        "critical_risk_count": normalized["stats"]["critical_risk_count"],
        "missing_count": normalized["stats"]["missing_answer_count"],
        "category": normalized["meta"]["category"],
        "enable_llm": bool(enable_llm),
        "strict_mode": bool(strict_mode),
    })
    return normalized
