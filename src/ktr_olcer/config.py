"""Çalışma zamanı yapılandırması.

LLM tamamen opsiyoneldir. `KTR_LLM_ENABLED` `true` değilse veya gerekli API
anahtarı yoksa sistem yalnızca yerel heuristic motoruyla çalışır ve dışarı
hiçbir veri göndermez.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:  # python-dotenv opsiyonel; yoksa ortam değişkenleri yine de okunur.
    from dotenv import load_dotenv
except Exception:  # pragma: no cover - dotenv kuruluysa buraya düşmez
    def load_dotenv(*_args, **_kwargs):  # type: ignore
        return False


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "evet", "on"}


@dataclass
class Settings:
    """Ortam değişkenlerinden okunan ayarlar."""

    llm_enabled: bool = False
    llm_provider: str = "mock"  # openai | anthropic | mock
    llm_model: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    llm_cache_dir: Path = field(default_factory=lambda: Path(".cache/llm"))
    llm_max_retries: int = 1

    @classmethod
    def load(cls, env_file: str | os.PathLike[str] | None = None) -> "Settings":
        """`.env` (varsa) ve ortam değişkenlerinden ayarları yükler."""
        if env_file is not None:
            load_dotenv(env_file)
        else:
            # Mevcut çalışma dizininde .env varsa yükle.
            default_env = Path(".env")
            if default_env.exists():
                load_dotenv(default_env)

        return cls(
            llm_enabled=_as_bool(os.getenv("KTR_LLM_ENABLED"), False),
            llm_provider=(os.getenv("KTR_LLM_PROVIDER") or "mock").strip().lower(),
            llm_model=(os.getenv("KTR_LLM_MODEL") or "").strip(),
            openai_api_key=(os.getenv("OPENAI_API_KEY") or "").strip(),
            anthropic_api_key=(os.getenv("ANTHROPIC_API_KEY") or "").strip(),
            llm_cache_dir=Path(os.getenv("KTR_LLM_CACHE_DIR") or ".cache/llm"),
            llm_max_retries=int(os.getenv("KTR_LLM_MAX_RETRIES") or "1"),
        )

    def llm_active(self) -> bool:
        """LLM gerçekten kullanılabilir mi? (etkin + gerekli anahtar mevcut)"""
        if not self.llm_enabled:
            return False
        if self.llm_provider == "mock":
            return True
        if self.llm_provider == "openai":
            return bool(self.openai_api_key)
        if self.llm_provider == "anthropic":
            return bool(self.anthropic_api_key)
        return False
