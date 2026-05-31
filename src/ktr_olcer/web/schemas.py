"""Web API yanıt şemaları (OpenAPI/dokümantasyon için).

Büyük 'normalized' sonuç esnek dict olarak döner (result_normalizer sözleşmesi);
burada yalnızca küçük/sabit yanıtlar tiplenir.
"""

from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    ok: bool = True
    app: str = "KTR Ölçer"
    version: str = ""
    llm_configured: bool = False


class AnalysisListItem(BaseModel):
    analysis_id: str
    filename: str = ""
    created_at: str = ""
    status: str = "completed"
    score_percent: float = 0.0
    score_earned: float = 0.0
    score_max: float = 0.0
    confidence: float = 0.0
    critical_risk_count: int = 0
    missing_count: int = 0
    category: str = "A1"


class DeleteResponse(BaseModel):
    deleted: bool
    analysis_id: str
