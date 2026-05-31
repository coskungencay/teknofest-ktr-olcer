"""score_report.json -> frontend için sabit, kararlı JSON shape.

CLI çıktısı (ScoreReport) değişse bile frontend bu normalize edilmiş shape'i
görür. Tüm puanlama mantığı motorundadır; burada yalnızca yeniden şekillendirme
ve önceliklendirme yapılır.
"""

from __future__ import annotations

from typing import Any

from ktr_olcer.utils import mask_tckn


def _pct(earned: float, mx: float) -> float | None:
    if not mx:
        return None
    return round(100.0 * earned / mx, 1)


def _section_status(percent: float | None, critical: int, mx: float) -> str:
    if mx == 0:
        return "info"          # puansız bölüm
    if critical > 0:
        return "critical"
    if percent is None:
        return "poor"
    if percent < 40:
        return "poor"
    if percent < 65:
        return "risky"
    if percent < 80:
        return "fair"
    return "strong"


def _risk_level(status: str, requirement_id: str, mx: float, critical_ids: set[str], is_unscored: bool) -> str:
    if status == "critical_risk" or requirement_id in critical_ids:
        return "critical"
    if is_unscored:
        return "info"
    if status in ("missing", "weak"):
        return "high" if mx >= 10 else "medium"
    if status == "partial":
        return "low"
    return "none"  # full / not_applicable


def _join(items: list[str] | None, sep: str = " ") -> str:
    return sep.join(i for i in (items or []) if i).strip()


def normalize(
    report: dict[str, Any],
    *,
    analysis_id: str,
    filename: str,
    created_at: str,
) -> dict[str, Any]:
    """ScoreReport dict (model_dump json) -> normalized dict."""
    summary = report.get("summary", {})
    metadata = report.get("metadata", {})
    sections_in = report.get("sections", [])
    crit_in = report.get("critical_risks", [])
    fname_checks = report.get("filename_checks", {})
    attach_checks = report.get("attachments_checks", {})

    critical_ids = {c.get("requirement_id") for c in crit_in}
    # Bölüm başlığı haritası (requirement -> section title).
    section_titles = {s.get("section_id"): s.get("title", "") for s in sections_in}

    # --- sections ---
    sections_out: list[dict] = []
    requirements_out: list[dict] = []
    for s in sections_in:
        reqs = s.get("requirements", [])
        missing_count = sum(1 for r in reqs if r.get("status") == "missing")
        critical_count = sum(
            1 for r in reqs
            if r.get("status") == "critical_risk" or r.get("requirement_id") in critical_ids
        )
        mx = float(s.get("max_points") or 0)
        earned = round(float(s.get("estimated_points") or 0), 1)
        pct = _pct(earned, mx)
        sections_out.append({
            "code": s.get("section_id"),
            "title": s.get("title", ""),
            "earned": earned,
            "max": mx,
            "percent": pct,
            "status": _section_status(pct, critical_count, mx),
            "requirement_count": len(reqs),
            "missing_count": missing_count,
            "critical_count": critical_count,
        })

        for r in reqs:
            r_mx = float(r.get("max_points") or 0)
            r_earned = round(float(r.get("estimated_points") or 0), 1)
            status = r.get("status", "missing")
            is_unscored = bool(r.get("is_unscored"))
            requirements_out.append({
                "id": r.get("requirement_id"),
                "section_code": r.get("section_id"),
                "section_title": section_titles.get(r.get("section_id"), ""),
                "title": r.get("label", ""),
                "earned": r_earned,
                "max": r_mx,
                "percent": _pct(r_earned, r_mx),
                "status": status,
                "is_unscored": is_unscored,
                "confidence": round(float(r.get("confidence") or 0), 2),
                "risk_level": _risk_level(status, r.get("requirement_id"), r_mx, critical_ids, is_unscored),
                "finding": _join(r.get("reasons"), " "),
                "evidence": list(r.get("evidence_snippets") or []),
                "missing_evidence": list(r.get("missing_items") or []),
                "recommendation": _join(r.get("improvement_suggestions"), " "),
                "critical_risks": list(r.get("critical_risks") or []),
                "scored_by": r.get("scored_by", "heuristic"),
            })

    req_by_id = {r["id"]: r for r in requirements_out}

    # --- risks (requirement_id'ye göre tekilleştirilir; motorun kritik bulgusu önceliklidir) ---
    risks_out: list[dict] = []
    risk_ids_seen: set[str] = set()
    for c in crit_in:
        rid = c.get("requirement_id")
        risk_ids_seen.add(rid)
        risks_out.append({
            "level": c.get("severity", "critical"),
            "requirement_id": rid,
            "title": (req_by_id.get(rid, {}) or {}).get("title", rid),
            "message": c.get("message", ""),
            "recommendation": c.get("action", ""),
        })
    # Dosya adı/ek sorunları yalnızca kritik listede zaten yoksa eklenir
    # (X.filename motor tarafından kritik olarak gelebilir -> çift gösterim olmasın).
    if "X.filename" not in risk_ids_seen:
        for issue in (fname_checks.get("issues") or []):
            risks_out.append({
                "level": "high", "requirement_id": "X.filename",
                "title": "Dosya adı kuralı", "message": issue,
                "recommendation": "KTR dosya adını şablona uygun hale getirin.",
            })
    if "X.ekler" not in risk_ids_seen:
        for issue in (attach_checks.get("issues") or []):
            risks_out.append({
                "level": "medium", "requirement_id": "X.ekler",
                "title": "Ek kontrolü", "message": issue,
                "recommendation": "İlgili eki şablon formatında ve doğru dosya adıyla ekleyin.",
            })

    # --- actions (önceliklendirilmiş) ---
    actions_out = _build_actions(requirements_out, risks_out, fname_checks, attach_checks)

    earned = round(float(summary.get("estimated_points") or 0), 1)
    mx = float(summary.get("max_points") or 0)
    return {
        "meta": {
            "analysis_id": analysis_id,
            "filename": mask_tckn(filename),
            "created_at": created_at,
            "category": summary.get("category_detected", "A1"),
            "max_points": mx,
            "rubric_version": metadata.get("rubric_version", "a1_ktr_2026"),
            "tool_version": metadata.get("tool_version", ""),
            "llm_used": bool(metadata.get("llm_used")),
            "disclaimer": (
                "Bu araç, TEKNOFEST KTR şablonuna göre otomatik ön değerlendirme ve "
                "iyileştirme önerisi üretir. Resmi jüri değerlendirmesinin yerine geçmez."
            ),
        },
        "score": {
            "earned": earned,
            "max": mx,
            "percent": float(summary.get("percentage") or 0),
            "confidence": round(float(summary.get("confidence") or 0) * 100),
        },
        "stats": {
            "critical_risk_count": int(summary.get("critical_risk_count") or 0),
            "missing_answer_count": int(summary.get("missing_answer_count") or 0),
            "placeholder_count": int(summary.get("placeholder_count") or 0),
        },
        "sections": sections_out,
        "requirements": requirements_out,
        "risks": risks_out,
        "actions": actions_out,
        "filename_checks": {
            "valid": bool(fname_checks.get("ktr_filename_valid", True)),
            "detected": mask_tckn(fname_checks.get("detected_filename", "")),
            "issues": list(fname_checks.get("issues") or []),
        },
        "attachments_checks": {
            "checklist_found": bool(attach_checks.get("checklist_found")),
            "mass_budget_found": bool(attach_checks.get("mass_budget_found")),
            "openrocket_output_found": bool(attach_checks.get("openrocket_output_found")),
            "issues": list(attach_checks.get("issues") or []),
        },
        "executive_summary": report.get("executive_summary", ""),
        "downloads": {
            "json": f"/api/analyses/{analysis_id}/download/json",
            "md": f"/api/analyses/{analysis_id}/download/md",
            "html": f"/api/analyses/{analysis_id}/download/html",
        },
    }


def _build_actions(requirements, risks, fname_checks, attach_checks) -> list[dict]:
    """Öncelikli düzeltme planı (bkz. prompt 4.7)."""
    actions: list[dict] = []
    seen: set[str] = set()

    def add(priority: int, rid: str, title: str, impact: str, suggestion: str, gain: float):
        if rid in seen:
            return
        seen.add(rid)
        actions.append({
            "priority": priority, "requirement_id": rid,
            "title": title, "impact": impact, "suggestion": suggestion, "_gain": gain,
        })

    # P1 — eleme/diskalifiye riski (kritik). Gain = max (en üstte tutmak için).
    for r in requirements:
        if r["risk_level"] == "critical":
            impact = f"{r['max']:g} puan + eleme riski" if r["max"] else "eleme riski"
            add(1, r["id"], f"{r['id']} — {r['title']} düzeltilmeli", impact,
                r["recommendation"] or _first(r["critical_risks"]), r["max"])

    # P2 — yüksek puanlı ama eksik/zayıf maddeler.
    for r in requirements:
        if r["status"] in ("missing", "weak") and r["risk_level"] != "critical":
            gain = r["max"] - r["earned"]
            if gain >= 3:
                add(2, r["id"], f"{r['id']} — {r['title']}", f"+{gain:g} puan", r["recommendation"], gain)

    # P3 — düşük eforla yüksek puan (partial maddeler).
    for r in requirements:
        if r["status"] == "partial":
            gain = r["max"] - r["earned"]
            if gain >= 2:
                add(3, r["id"], f"{r['id']} — {r['title']}", f"+{gain:g} puan", r["recommendation"], gain)

    # P4 — dosya adı / ek hataları.
    if not fname_checks.get("ktr_filename_valid", True):
        add(4, "X.filename", "Dosya adı kuralına uydurulmalı", "değerlendirmeye alınmama riski",
            "; ".join(fname_checks.get("issues") or []), 0)
    if attach_checks.get("issues"):
        add(4, "X.ekler", "Ek dosyalar tamamlanmalı", "ek puan + uygunluk",
            "; ".join(attach_checks.get("issues") or []), 0)

    # Önce öncelik, sonra AZALAN kazanç (en etkili düzeltmeler üstte), sonra deterministik id.
    actions.sort(key=lambda a: (a["priority"], -a["_gain"], a["requirement_id"]))
    for a in actions:
        a.pop("_gain", None)
    return actions[:12]


def _first(items: list[str]) -> str:
    return items[0] if items else ""
