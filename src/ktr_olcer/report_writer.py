"""score_report.md / .json / .html ve batch_summary.csv üretimi.

Çıktılar deterministiktir. TC kimlik gibi 11 haneli kişisel veriler raporda
maskelenir; ham kaynak dosya hiçbir zaman değiştirilmez.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ktr_olcer import DISCLAIMER_TR
from ktr_olcer.models import ScoreReport
from ktr_olcer.utils import mask_tckn

_TEMPLATE_DIR = Path(__file__).resolve().parent / "templates_html"


def _mask_obj(obj):
    """Sözlük/list/metin içinde TC kimlik numaralarını maskeler (özyinelemeli)."""
    if isinstance(obj, str):
        return mask_tckn(obj)
    if isinstance(obj, list):
        return [_mask_obj(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _mask_obj(v) for k, v in obj.items()}
    return obj


def mask_obj(obj):
    """TC kimlik maskelemeyi sözlük/list/metin üzerinde uygular (genel API)."""
    return _mask_obj(obj)


def _masked_report(report: ScoreReport) -> tuple[dict, ScoreReport]:
    """(maskelenmiş_dict, maskelenmiş_model) döner."""
    raw = report.to_json_dict()
    masked = _mask_obj(raw)
    model = ScoreReport.model_validate(masked)
    return masked, model


# --------------------------------------------------------------------------- #
# Markdown
# --------------------------------------------------------------------------- #

def render_markdown(report: ScoreReport) -> str:
    s = report.summary
    m = report.metadata
    L: list[str] = []
    L.append("# KTR Ölçer Ön Değerlendirme Raporu\n")
    L.append(f"> {DISCLAIMER_TR}\n")

    L.append("## 1. Genel Özet")
    L.append(f"- Dosya: {m.source_file}")
    L.append(f"- Tarih: {m.analyzed_at}")
    L.append(f"- Kategori tespiti: {s.category_detected}")
    L.append(f"- Tahmini toplam puan: {s.estimated_points:g} / {s.max_points:g} (%{s.percentage:g})")
    L.append(f"- Güven seviyesi: {s.confidence:.0%}")
    L.append(f"- Kritik risk sayısı: {s.critical_risk_count}")
    L.append(f"- Boş/placeholder cevap sayısı: {s.missing_answer_count} / placeholder {s.placeholder_count}")
    L.append(f"- LLM hakemi: {'açık' if m.llm_used else 'kapalı'}")
    if report.executive_summary:
        L.append(f"\n{report.executive_summary}")
    L.append("")

    L.append("## 2. En Kritik Riskler")
    if report.critical_risks:
        L.append("| Öncelik | Madde | Risk | Aksiyon |")
        L.append("|---|---|---|---|")
        for i, r in enumerate(report.critical_risks, 1):
            L.append(f"| {i} | {r.requirement_id} | {r.message} | {r.action} |")
    else:
        L.append("Kritik risk tespit edilmedi.")
    L.append("")

    L.append("## 3. Bölüm Bazlı Puan")
    L.append("| Bölüm | Tahmini | Maks | Oran | Durum |")
    L.append("|---|---:|---:|---:|---|")
    for sec in report.sections:
        durum = "—" if sec.max_points == 0 else ("iyi" if sec.percentage >= 70 else ("orta" if sec.percentage >= 40 else "zayıf"))
        L.append(f"| {sec.section_id} {sec.title} | {sec.estimated_points:g} | {sec.max_points:g} | %{sec.percentage:g} | {durum} |")
    L.append("")

    L.append("## 4. Hızlı Puan Artıracak Aksiyonlar")
    if report.quick_wins:
        for i, q in enumerate(report.quick_wins, 1):
            L.append(f"{i}. {q}")
    else:
        L.append("—")
    L.append("")

    L.append("## 5. Madde Bazlı Detay")
    for sec in report.sections:
        L.append(f"### {sec.section_id}. {sec.title}")
        for r in sec.requirements:
            unscored = " (puansız)" if r.is_unscored else ""
            L.append(f"#### {r.requirement_id} — {r.label} — {r.max_points:g} puan{unscored}")
            L.append(f"Tahmini: {r.estimated_points:g} / {r.max_points:g} | Durum: {r.status.value} | Güven: {r.confidence:.2f} | Kaynak: {r.scored_by}")
            if r.evidence_snippets:
                L.append("\nKanıt:")
                for e in r.evidence_snippets:
                    L.append(f"- “{e}”")
            if r.critical_risks:
                L.append("\nKritik:")
                for c in r.critical_risks:
                    L.append(f"- ⚠ {c}")
            if r.missing_items:
                L.append("\nEksikler:")
                for mi in r.missing_items:
                    L.append(f"- {mi}")
            if r.improvement_suggestions:
                L.append("\nDaha iyi nasıl yazılır:")
                for sug in r.improvement_suggestions:
                    L.append(f"- {sug}")
            L.append("")
    L.append("")

    L.append("## 6. Dosya Adı ve Ek Kontrolleri")
    fc = report.filename_checks
    L.append(f"- KTR dosya adı: `{fc.detected_filename}` — {'geçerli' if fc.ktr_filename_valid else 'SORUNLU'}")
    for iss in fc.issues:
        L.append(f"  - {iss}")
    ac = report.attachments_checks
    L.append(f"- Kontrol Listesi: {'bulundu' if ac.checklist_found else 'bulunamadı'}")
    L.append(f"- Kütle Bütçesi: {'bulundu' if ac.mass_budget_found else 'bulunamadı'}")
    L.append(f"- OpenRocket Çıktısı: {'bulundu' if ac.openrocket_output_found else 'bulunamadı'}")
    for iss in ac.issues:
        L.append(f"  - {iss}")
    L.append("")
    L.append("## 7. JSON Eki")
    L.append("`score_report.json` dosyasına bakınız.")
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------- #
# HTML
# --------------------------------------------------------------------------- #

def render_html(report: ScoreReport) -> str:
    env = Environment(
        loader=FileSystemLoader(str(_TEMPLATE_DIR)),
        autoescape=select_autoescape(["html", "j2"]),
    )
    template = env.get_template("report.html.j2")
    return template.render(
        disclaimer=DISCLAIMER_TR,
        source_name=Path(report.metadata.source_file).name,
        summary=report.summary,
        metadata=report.metadata,
        sections=report.sections,
        critical_risks=report.critical_risks,
        quick_wins=report.quick_wins,
        filename_checks=report.filename_checks,
        attachments_checks=report.attachments_checks,
        executive_summary=report.executive_summary,
    )


# --------------------------------------------------------------------------- #
# Yazıcılar
# --------------------------------------------------------------------------- #

def write_reports(report: ScoreReport, out_dir: str | Path) -> dict[str, Path]:
    """md/json/html üretir, yolları döner."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    masked_dict, masked_model = _masked_report(report)

    md_path = out / "score_report.md"
    json_path = out / "score_report.json"
    html_path = out / "score_report.html"

    md_path.write_text(render_markdown(masked_model), encoding="utf-8")
    json_path.write_text(json.dumps(masked_dict, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(render_html(masked_model), encoding="utf-8")

    return {"md": md_path, "json": json_path, "html": html_path}


def write_batch_summary(rows: list[dict], out_dir: str | Path) -> Path:
    """batch_summary.csv üretir."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "batch_summary.csv"
    fields = [
        "dosya", "tahmini_puan", "maks_puan", "yuzde", "guven",
        "kritik_risk", "bos_cevap", "placeholder", "kategori", "rapor_dizini",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({
                k: (mask_tckn(str(row.get(k, ""))) if isinstance(row.get(k), str) else row.get(k, ""))
                for k in fields
            })
    return csv_path
