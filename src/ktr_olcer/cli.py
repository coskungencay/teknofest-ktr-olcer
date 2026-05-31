"""KTR Ölçer komut satırı arayüzü.

Komutlar:
  analyze            Tek KTR dosyası analiz eder.
  batch              Bir klasördeki tüm KTR dosyalarını analiz eder.
  validate-template  Resmi şablonu manifest ile karşılaştırır.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ktr_olcer import DISCLAIMER_TR, __version__
from ktr_olcer.config import Settings
from ktr_olcer.document_loader import DocumentLoadError
from ktr_olcer.report_writer import write_batch_summary, write_reports
from ktr_olcer.rubric_loader import RubricError, load_rubric, validate_rubric
from ktr_olcer.scoring_engine import analyze_document
from ktr_olcer.utils import slugify

SUPPORTED_SUFFIXES = {".docx", ".pdf"}


def _eprint(msg: str) -> None:
    print(msg, file=sys.stderr)


def _load_rubric_or_exit(path: str | None):
    try:
        rubric = load_rubric(path)
    except RubricError as exc:
        _eprint(f"HATA (rubric): {exc}")
        raise SystemExit(2)
    for w in validate_rubric(rubric):
        _eprint(f"UYARI (rubric): {w}")
    return rubric


def _print_console_summary(report, paths: dict) -> None:
    s = report.summary
    print("\nKTR Ölçer tamamlandı.")
    print(f"Dosya: {report.metadata.source_file}")
    print(f"Tahmini Puan: {s.estimated_points:g} / {s.max_points:g} (%{s.percentage:g})")
    print(f"Güven: {s.confidence:.0%}")
    print(f"Kritik Risk: {s.critical_risk_count}")
    print(f"Boş Cevap: {s.missing_answer_count}")
    print(f"Rapor: {paths['md']}")


def cmd_analyze(args) -> int:
    rubric = _load_rubric_or_exit(args.rubric)
    settings = Settings.load(args.env)
    src = Path(args.file)
    out_dir = args.out or str(Path("reports") / slugify(src.stem))
    try:
        report = analyze_document(str(src), rubric, settings, only_section=args.section)
    except DocumentLoadError as exc:
        _eprint(f"HATA (dosya): {exc}")
        return 2
    paths = write_reports(report, out_dir)
    print(DISCLAIMER_TR)
    _print_console_summary(report, paths)
    return 0


def cmd_batch(args) -> int:
    rubric = _load_rubric_or_exit(args.rubric)
    settings = Settings.load(args.env)
    src_dir = Path(args.dir)
    if not src_dir.is_dir():
        _eprint(f"HATA: klasör bulunamadı: {src_dir}")
        return 2
    out_root = Path(args.out or "reports/batch")
    files = sorted(p for p in src_dir.iterdir() if p.suffix.lower() in SUPPORTED_SUFFIXES)
    if not files:
        _eprint(f"HATA: {src_dir} içinde .docx/.pdf dosyası yok.")
        return 2

    rows = []
    print(DISCLAIMER_TR)
    for f in files:
        out_dir = out_root / slugify(f.stem)
        try:
            report = analyze_document(str(f), rubric, settings)
        except DocumentLoadError as exc:
            _eprint(f"ATLANDI {f.name}: {exc}")
            continue
        paths = write_reports(report, out_dir)
        s = report.summary
        rows.append({
            "dosya": f.name,
            "tahmini_puan": s.estimated_points,
            "maks_puan": s.max_points,
            "yuzde": s.percentage,
            "guven": s.confidence,
            "kritik_risk": s.critical_risk_count,
            "bos_cevap": s.missing_answer_count,
            "placeholder": s.placeholder_count,
            "kategori": s.category_detected,
            "rapor_dizini": str(out_dir),
        })
        print(f"  ✔ {f.name}: {s.estimated_points:g}/{s.max_points:g} (%{s.percentage:g}), kritik {s.critical_risk_count}")

    if rows:
        csv_path = write_batch_summary(rows, out_root)
        print(f"\nToplu özet: {csv_path}")
        print(f"{len(rows)} dosya analiz edildi.")
        return 0
    _eprint("Hiçbir dosya başarıyla analiz edilemedi.")
    return 1


def cmd_validate_template(args) -> int:
    from ktr_olcer.template_parser import parse_template

    rubric = _load_rubric_or_exit(args.rubric)
    try:
        result = parse_template(args.file, rubric)
    except DocumentLoadError as exc:
        _eprint(f"HATA (şablon): {exc}")
        return 2
    print(f"Şablon: {result.source_path}")
    print(f"Bulunan bölümler ({len(result.sections_found)}): {', '.join(result.sections_found) or '—'}")
    if result.sections_missing:
        print(f"Eksik bölümler: {', '.join(result.sections_missing)}")
    print(f"Toplam CEVAP işareti: {result.cevap_total}")
    print(f"CEVAP puan etiketlerinden toplam: {result.points_total:g}")
    print(f"Manifest toplam puan: {rubric.max_points:g}")
    print(f"Sayaç satırları: {result.counters or '—'}")
    print(f"Eleme/diskalifiye risk ifadesi sayısı: {result.risk_phrase_count}")
    if result.section_cevap_counts:
        print("Bölüm başına CEVAP sayısı:")
        for sid, c in result.section_cevap_counts.items():
            print(f"  {sid}: {c}")
    if result.warnings:
        print("\nUyarılar:")
        for w in result.warnings:
            print(f"  - {w}")
    else:
        print("\nUyarı yok: şablon manifest ile uyumlu görünüyor.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ktr-olcer",
        description="TEKNOFEST A1 Lise KTR raporu ön değerlendirme aracı. " + DISCLAIMER_TR,
    )
    parser.add_argument("--version", action="version", version=f"ktr-olcer {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_an = sub.add_parser("analyze", help="Tek KTR dosyası analiz et")
    p_an.add_argument("file", help="KTR .docx/.pdf dosyası")
    p_an.add_argument("--template", help="(opsiyonel) Resmi şablon dosyası", default=None)
    p_an.add_argument("--out", help="Çıktı klasörü (varsayılan reports/<dosya>)", default=None)
    p_an.add_argument("--rubric", help="Rubric YAML yolu (varsayılan paket içi)", default=None)
    p_an.add_argument("--section", help="Yalnızca tek bölüm (örn. V)", default=None)
    p_an.add_argument("--env", help=".env dosya yolu", default=None)
    p_an.set_defaults(func=cmd_analyze)

    p_ba = sub.add_parser("batch", help="Bir klasördeki tüm KTR dosyalarını analiz et")
    p_ba.add_argument("dir", help="KTR dosyalarının bulunduğu klasör")
    p_ba.add_argument("--out", help="Çıktı kök klasörü (varsayılan reports/batch)", default=None)
    p_ba.add_argument("--rubric", help="Rubric YAML yolu", default=None)
    p_ba.add_argument("--env", help=".env dosya yolu", default=None)
    p_ba.set_defaults(func=cmd_batch)

    p_vt = sub.add_parser("validate-template", help="Resmi şablonu manifest ile karşılaştır")
    p_vt.add_argument("file", help="Şablon .docx/.pdf dosyası")
    p_vt.add_argument("--rubric", help="Rubric YAML yolu", default=None)
    p_vt.set_defaults(func=cmd_validate_template)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except SystemExit as exc:  # _load_rubric_or_exit
        return int(exc.code) if exc.code is not None else 0
    except KeyboardInterrupt:  # pragma: no cover
        _eprint("\nİptal edildi.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
