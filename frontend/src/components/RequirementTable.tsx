import { useMemo, useState } from "react";
import type {
  RequirementTableProps,
  Requirement,
  ReqStatus,
  RiskLevel,
} from "../types";
import { STATUS_LABEL_TR, RISK_LABEL_TR } from "../types";

type QuickFilter = "all" | "critical" | "missing" | "low" | "full";

const QUICK_FILTERS: { key: QuickFilter; label: string }[] = [
  { key: "all", label: "Tümü" },
  { key: "critical", label: "Kritikler" },
  { key: "missing", label: "Eksikler" },
  { key: "low", label: "Düşük puan (<%50)" },
  { key: "full", label: "Tam puan" },
];

function statusChipClass(status: ReqStatus): string {
  switch (status) {
    case "critical_risk":
      return "bg-danger/15 text-danger border border-danger/30";
    case "full":
      return "bg-ok/15 text-ok border border-ok/30";
    case "partial":
    case "weak":
      return "bg-warn/15 text-warn border border-warn/30";
    case "missing":
      return "bg-ink-700 text-muted border border-line";
    case "not_applicable":
    default:
      return "bg-ink-700 text-muted border border-line";
  }
}

function riskChipClass(level: RiskLevel): string {
  switch (level) {
    case "critical":
      return "bg-danger/15 text-danger border border-danger/30";
    case "high":
    case "medium":
      return "bg-warn/15 text-warn border border-warn/30";
    case "low":
      return "bg-ok/15 text-ok border border-ok/30";
    case "info":
      return "bg-accent-cyan/15 text-accent-cyan border border-accent-cyan/30";
    case "none":
    default:
      return "bg-ink-700 text-muted border border-line";
  }
}

export default function RequirementTable({
  requirements,
  onSelect,
  sectionFilter,
  onSectionFilterChange,
}: RequirementTableProps) {
  const [query, setQuery] = useState("");
  const [quick, setQuick] = useState<QuickFilter>("all");
  const [internalSection, setInternalSection] = useState("");

  const controlled = sectionFilter !== undefined;
  const activeSection = controlled ? sectionFilter : internalSection;

  const handleSectionChange = (code: string) => {
    if (onSectionFilterChange) onSectionFilterChange(code);
    if (!controlled) setInternalSection(code);
  };

  const sectionOptions = useMemo(() => {
    const map = new Map<string, string>();
    for (const r of requirements) {
      if (!map.has(r.section_code)) map.set(r.section_code, r.section_title);
    }
    return Array.from(map.entries())
      .map(([code, title]) => ({ code, title }))
      .sort((a, b) => a.code.localeCompare(b.code, "tr"));
  }, [requirements]);

  const filtered = useMemo(() => {
    const q = query.trim().toLocaleLowerCase("tr");
    return requirements.filter((r) => {
      if (activeSection && r.section_code !== activeSection) return false;

      if (quick === "critical" && r.risk_level !== "critical") return false;
      if (quick === "missing" && r.status !== "missing") return false;
      if (quick === "low" && !(r.percent !== null && r.percent < 50)) return false;
      if (quick === "full" && r.status !== "full") return false;

      if (q) {
        const haystack = [r.id, r.title, r.section_code, r.section_title]
          .join(" ")
          .toLocaleLowerCase("tr");
        if (!haystack.includes(q)) return false;
      }
      return true;
    });
  }, [requirements, activeSection, quick, query]);

  const renderScore = (r: Requirement) =>
    r.is_unscored ? "—" : `${r.earned}/${r.max}`;

  return (
    <section className="card card-pad">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-base font-semibold tracking-tight text-white">
          Madde Bazlı Analiz
        </h2>
        <span className="label-muted font-mono">{filtered.length} madde</span>
      </div>

      {/* Kontroller */}
      <div className="mt-4 flex flex-col gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative min-w-[220px] flex-1">
            <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted">
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <circle cx="11" cy="11" r="8" />
                <path d="m21 21-4.3-4.3" />
              </svg>
            </span>
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Kod, başlık veya bölümde ara…"
              aria-label="Maddelerde ara"
              className="w-full rounded-lg border border-line bg-ink-900 py-2 pl-9 pr-3 text-sm text-white placeholder:text-muted focus:border-accent-cyan focus:outline-none"
            />
          </div>

          <select
            value={activeSection ?? ""}
            onChange={(e) => handleSectionChange(e.target.value)}
            aria-label="Bölüm filtresi"
            className="rounded-lg border border-line bg-ink-900 py-2 pl-3 pr-8 text-sm text-white focus:border-accent-cyan focus:outline-none"
          >
            <option value="">Tüm bölümler</option>
            {sectionOptions.map((s) => (
              <option key={s.code} value={s.code}>
                {s.code} — {s.title}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap gap-2">
          {QUICK_FILTERS.map((f) => {
            const active = quick === f.key;
            return (
              <button
                key={f.key}
                type="button"
                onClick={() => setQuick(f.key)}
                className={
                  "rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors " +
                  (active
                    ? "border-accent-cyan/40 bg-accent-cyan/15 text-accent-cyan"
                    : "border-line bg-ink-800 text-muted hover:bg-ink-700 hover:text-white")
                }
              >
                {f.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Tablo */}
      <div className="mt-4 overflow-auto rounded-xl border border-line max-h-[640px]">
        {filtered.length === 0 ? (
          <div className="flex flex-col items-center justify-center gap-2 px-6 py-16 text-center">
            <span className="text-2xl">∅</span>
            <p className="text-sm text-muted">
              Seçilen filtrelerle eşleşen madde bulunamadı.
            </p>
          </div>
        ) : (
          <table className="w-full border-collapse text-sm">
            <thead className="sticky top-0 z-10 bg-ink-800">
              <tr className="text-left text-xs uppercase tracking-wide text-muted">
                <th className="px-3 py-2.5 font-medium">Kod</th>
                <th className="px-3 py-2.5 font-medium">Bölüm</th>
                <th className="px-3 py-2.5 font-medium">Başlık</th>
                <th className="px-3 py-2.5 font-medium">Puan</th>
                <th className="px-3 py-2.5 font-medium">Durum</th>
                <th className="px-3 py-2.5 font-medium">Güven</th>
                <th className="px-3 py-2.5 font-medium">Risk</th>
                <th className="px-3 py-2.5 font-medium">Gerekçe</th>
                <th className="px-3 py-2.5 font-medium text-right">İşlem</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((r) => (
                <tr
                  key={r.id}
                  onClick={() => onSelect(r)}
                  className="cursor-pointer border-t border-line transition-colors hover:bg-ink-700/60"
                >
                  <td className="whitespace-nowrap px-3 py-2.5 font-mono text-xs text-accent-cyan">
                    {r.id}
                  </td>
                  <td className="whitespace-nowrap px-3 py-2.5 font-mono text-xs text-muted">
                    {r.section_code}
                  </td>
                  <td className="max-w-[260px] truncate px-3 py-2.5 text-white" title={r.title}>
                    {r.title}
                  </td>
                  <td className="whitespace-nowrap px-3 py-2.5 font-mono text-xs text-white">
                    {renderScore(r)}
                  </td>
                  <td className="px-3 py-2.5">
                    <span
                      className={
                        "inline-block rounded-md px-2 py-0.5 text-xs font-medium " +
                        statusChipClass(r.status)
                      }
                    >
                      {STATUS_LABEL_TR[r.status]}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-3 py-2.5 font-mono text-xs text-muted">
                    {`${Math.round(r.confidence * 100)}%`}
                  </td>
                  <td className="px-3 py-2.5">
                    <span
                      className={
                        "inline-block rounded-md px-2 py-0.5 text-xs font-medium " +
                        riskChipClass(r.risk_level)
                      }
                    >
                      {RISK_LABEL_TR[r.risk_level]}
                    </span>
                  </td>
                  <td
                    className="max-w-[320px] truncate px-3 py-2.5 text-muted"
                    title={r.finding}
                  >
                    {r.finding || "—"}
                  </td>
                  <td className="whitespace-nowrap px-3 py-2.5 text-right">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onSelect(r);
                      }}
                      className="btn btn-ghost text-xs"
                    >
                      İncele
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
