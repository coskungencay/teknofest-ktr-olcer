"""Rubric manifest (YAML) yükleme ve doğrulama."""

from __future__ import annotations

from pathlib import Path

import yaml

from ktr_olcer.constants import HARD_CONSTRAINTS
from ktr_olcer.models import Rubric


def _default_rubric_path() -> Path:
    """Varsayılan manifesti birden çok konumda arar.

    Kurulu wheel'de paket içi kopya kullanılır; geliştirme/geriye uyum için
    repo kökü ve çalışma dizini de denenir.
    """
    candidates = [
        Path(__file__).resolve().parent / "rubrics" / "a1_ktr_2026.yaml",     # paket içi (wheel + editable)
        Path(__file__).resolve().parents[2] / "rubrics" / "a1_ktr_2026.yaml",  # repo kökü (geriye uyum)
        Path.cwd() / "rubrics" / "a1_ktr_2026.yaml",                           # çalışma dizini
    ]
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


DEFAULT_RUBRIC_PATH = _default_rubric_path()


class RubricError(Exception):
    """Manifest bulunamadı / geçersiz."""


def load_rubric(path: str | Path | None = None) -> Rubric:
    """Manifesti yükler, Pydantic ile doğrular ve sıralar.

    Türkçe, kullanıcı dostu hata mesajı verir.
    """
    rubric_path = Path(path) if path else DEFAULT_RUBRIC_PATH
    if not rubric_path.exists():
        raise RubricError(
            f"Rubric manifesti bulunamadı: {rubric_path}\n"
            "Beklenen konum: rubrics/a1_ktr_2026.yaml"
        )

    try:
        raw = yaml.safe_load(rubric_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:  # pragma: no cover - bozuk YAML
        raise RubricError(f"Rubric YAML okunamadı ({rubric_path}): {exc}") from exc

    try:
        rubric = Rubric.model_validate(raw)
    except Exception as exc:
        raise RubricError(f"Rubric manifesti şemaya uymuyor: {exc}") from exc

    # Bölümleri sırala ve her gereksinime üst bölüm bilgisini doldur.
    rubric.sections.sort(key=lambda s: s.order)
    for section in rubric.sections:
        for req in section.requirements:
            req.section_id = section.id
            req.section_title = section.title
    return rubric


def validate_rubric(rubric: Rubric) -> list[str]:
    """Manifestte iç tutarlılık uyarıları üretir (hata fırlatmaz)."""
    warnings: list[str] = []
    seen_ids: set[str] = set()

    for req in rubric.all_requirements():
        # Yinelenen id.
        if req.id in seen_ids:
            warnings.append(f"Yinelenen gereksinim id'si: {req.id}")
        seen_ids.add(req.id)

        # Puansız maddenin puanı olmamalı, puanlı maddenin puanı olmalı.
        if req.is_unscored and req.points:
            warnings.append(f"{req.id}: puansız işaretli ama puan değeri var ({req.points}).")
        if not req.is_unscored and not req.points:
            warnings.append(f"{req.id}: puanlı görünüyor ama puan değeri yok/0.")

        # hard_constraints sözlükte tanımlı mı?
        for hc in req.hard_constraints:
            if hc not in HARD_CONSTRAINTS:
                warnings.append(
                    f"{req.id}: bilinmeyen hard_constraint anahtarı '{hc}' "
                    "(constants.HARD_CONSTRAINTS içinde tanımlı değil)."
                )

    # Sayaç kontrolleri tutarlı mı (counter_check.expected_total == madde sayısı)?
    for section in rubric.sections:
        cc = section.counter_check
        if cc and cc.expected_total != len(section.requirements):
            warnings.append(
                f"Bölüm {section.id}: sayaç beklenen {cc.expected_total} ama "
                f"manifestte {len(section.requirements)} madde var."
            )

    return warnings
