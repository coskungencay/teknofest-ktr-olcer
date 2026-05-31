"""Opsiyonel LLM hakem katmanı — Katman 2.

API key yoksa bu katman hiç çalışmaz (scoring_engine `settings.llm_active()`
kontrol eder). Her madde ayrı çağrıdır; bozuk JSON gelirse bir kez "JSON only"
retry yapılır, yine bozuksa None döner ve heuristic skor korunur (fallback).
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from ktr_olcer.config import Settings
from ktr_olcer.models import RequirementAnswer, RubricRequirement

SYSTEM_PROMPT = (
    "Sen TEKNOFEST Roket Yarışması A1 Lise KTR raporlarını ön değerlendiren sert ve "
    "kanıta dayalı bir teknik hakemsin. Resmi jüri değilsin; puanların tahminidir. "
    "Sadece verilen gereksinim metni, puan değeri, cevap metni ve kanıt özetine göre "
    "değerlendirme yap. Kanıt yoksa puan kır. Belirsizliği açıkça belirt. Uydurma "
    "bilgi ekleme. Cevap JSON formatında olmalı."
)

REQUIREMENT_PROMPT = """Aşağıdaki KTR gereksinimini değerlendir.

GEREKSİNİM ID: {requirement_id}
BÖLÜM: {section_title}
MAKSİMUM PUAN: {max_points}
PUANSIZ/ZORUNLU: {is_unscored} / {is_required}
ELEME RİSKİ VAR MI: {elimination_risk}

GEREKSİNİM METNİ:
{requirement_text}

BEKLENEN KANIT TÜRLERİ:
{required_evidence_types}

CEVAP METNİ:
{answer_text}

OTOMATİK KANIT ÖZETİ:
{evidence_summary}

Değerlendirme kuralları:
- Placeholder veya boş cevap varsa 0 ver.
- Teknik hesap/denklem isteniyorsa ve yoksa tam puan verme.
- Teknik çizim/CAD/görsel isteniyorsa ve yoksa tam puan verme.
- Eniyileme isteniyorsa metodoloji, girdi değişkenleri, kısıtlar, alternatifler ve nihai seçim gerekçesi aranmalı.
- Yazılı teyit isteniyorsa net teyit cümlesi aranmalı.
- Kritik sayısal eşikler yanlışsa critical_risk ver.
- Gereksinimdeki her alt şartı ayrı kontrol et.

Sadece şu JSON şemasında cevap ver:
{{
  "estimated_points": number,
  "status": "full" | "partial" | "weak" | "missing" | "not_applicable" | "critical_risk",
  "confidence": number,
  "reasons": ["..."],
  "missing_items": ["..."],
  "improvement_suggestions": ["..."],
  "critical_risks": ["..."]
}}"""


def _extract_json(text: str) -> dict | None:
    if not text:
        return None
    # Doğrudan parse dene.
    try:
        return json.loads(text)
    except Exception:
        pass
    # İlk { ... son } aralığını dene.
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except Exception:
            return None
    return None


class BaseLLMJudge:
    """LLM hakem soyutlaması. Alt sınıflar `_call` uygular."""

    provider = "base"

    def __init__(self, settings: Settings):
        self.settings = settings
        self.cache_dir = Path(settings.llm_cache_dir)
        self.max_retries = max(0, settings.llm_max_retries)

    # --- alt sınıf override eder ---
    def _call(self, system: str, prompt: str) -> str:  # pragma: no cover - abstract
        raise NotImplementedError

    # --- ortak mantık ---
    def _cache_key(self, req: RubricRequirement, answer: RequirementAnswer) -> str:
        raw = f"{self.provider}|{self.settings.llm_model}|{req.id}|{req.max_points}|{answer.clean_answer_text}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _cache_get(self, key: str) -> dict | None:
        f = self.cache_dir / f"{key}.json"
        if f.exists():
            try:
                return json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                return None
        return None

    def _cache_set(self, key: str, value: dict) -> None:
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            (self.cache_dir / f"{key}.json").write_text(
                json.dumps(value, ensure_ascii=False), encoding="utf-8"
            )
        except Exception:
            pass  # önbellek başarısız olsa da analiz sürer

    def _render(self, req: RubricRequirement, answer: RequirementAnswer, evidence_summary: str) -> str:
        return REQUIREMENT_PROMPT.format(
            requirement_id=req.id,
            section_title=req.section_title,
            max_points=req.max_points,
            is_unscored=req.is_unscored,
            is_required=req.is_required,
            elimination_risk=req.elimination_risk,
            requirement_text=req.full_text or req.label,
            required_evidence_types=", ".join(t.value for t in req.required_evidence_types) or "yok",
            answer_text=answer.clean_answer_text[:6000] or "(boş)",
            evidence_summary=evidence_summary,
        )

    def score(self, req: RubricRequirement, answer: RequirementAnswer, evidence_summary: str) -> dict | None:
        if answer.is_empty:
            return None  # deterministik katman zaten 0 verir
        key = self._cache_key(req, answer)
        cached = self._cache_get(key)
        if cached is not None:
            return cached

        prompt = self._render(req, answer, evidence_summary)
        parsed: dict | None = None
        attempt = 0
        while attempt <= self.max_retries:
            extra = "" if attempt == 0 else "\n\nSADECE GEÇERLİ JSON DÖN, başka metin yazma."
            raw = self._call(SYSTEM_PROMPT, prompt + extra)
            parsed = _extract_json(raw)
            if parsed is not None:
                break
            attempt += 1

        if parsed is None:
            return None  # fallback: heuristic korunur
        self._cache_set(key, parsed)
        return parsed


class MockJudge(BaseLLMJudge):
    """Test/çevrimdışı için deterministik sahte hakem. Dışarı veri göndermez."""

    provider = "mock"

    def _call(self, system: str, prompt: str) -> str:
        # Cevap uzunluğuna göre kabaca puan üreten geçerli JSON.
        answer_len = len(prompt)
        has_eq = "=" in prompt
        result = {
            "estimated_points": 0,
            "status": "partial" if answer_len > 1200 else "weak",
            "confidence": 0.6,
            "reasons": ["(mock) Heuristik özet üzerinden tahmini değerlendirme."],
            "missing_items": [] if has_eq else ["(mock) Denklem/hesap görülmedi."],
            "improvement_suggestions": ["(mock) Sayısal kanıt ve referansları artırın."],
            "critical_risks": [],
        }
        return json.dumps(result, ensure_ascii=False)


class OpenAIJudge(BaseLLMJudge):
    provider = "openai"

    def _call(self, system: str, prompt: str) -> str:
        try:
            from openai import OpenAI
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(
                "OpenAI sağlayıcısı için 'openai' paketi gerekli: pip install openai"
            ) from exc
        client = OpenAI(api_key=self.settings.openai_api_key)
        model = self.settings.llm_model or "gpt-4o-mini"
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            temperature=0,
            response_format={"type": "json_object"},
        )
        return resp.choices[0].message.content or ""


class AnthropicJudge(BaseLLMJudge):
    provider = "anthropic"

    def _call(self, system: str, prompt: str) -> str:
        try:
            import anthropic
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(
                "Anthropic sağlayıcısı için 'anthropic' paketi gerekli: pip install anthropic"
            ) from exc
        client = anthropic.Anthropic(api_key=self.settings.anthropic_api_key)
        model = self.settings.llm_model or "claude-sonnet-4-6"
        resp = client.messages.create(
            model=model,
            max_tokens=1024,
            temperature=0,
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        parts = [b.text for b in resp.content if getattr(b, "type", "") == "text"]
        return "".join(parts)


def build_judge(settings: Settings) -> BaseLLMJudge | None:
    """Sağlayıcıya göre hakem üretir. Etkin değilse None."""
    if not settings.llm_active():
        return None
    provider = settings.llm_provider
    if provider == "mock":
        return MockJudge(settings)
    if provider == "openai":
        return OpenAIJudge(settings)
    if provider == "anthropic":
        return AnthropicJudge(settings)
    return None
