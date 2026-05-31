import { useEffect } from "react";
import type { RequirementDrawerProps, ReqStatus, RiskLevel } from "../types";
import { STATUS_LABEL_TR, RISK_LABEL_TR } from "../types";

const STATUS_CHIP: Record<ReqStatus, string> = {
  full: "bg-ok/10 text-ok border-ok/30",
  partial: "bg-warn/10 text-warn border-warn/30",
  weak: "bg-warn/10 text-warn border-warn/30",
  missing: "bg-ink-700 text-muted border-line",
  not_applicable: "bg-ink-700 text-muted border-line",
  critical_risk: "bg-danger/10 text-danger border-danger/30",
};

const RISK_CHIP: Record<RiskLevel, string> = {
  critical: "bg-danger/10 text-danger border-danger/30",
  high: "bg-danger/10 text-danger border-danger/30",
  medium: "bg-warn/10 text-warn border-warn/30",
  low: "bg-accent-cyan/10 text-accent-cyan border-accent-cyan/30",
  none: "bg-ink-700 text-muted border-line",
  info: "bg-accent-blue/10 text-accent-blue border-accent-blue/30",
};

export default function RequirementDrawer({ requirement, onClose }: RequirementDrawerProps) {
  useEffect(() => {
    if (!requirement) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [requirement, onClose]);

  if (!requirement) return null;

  const {
    id,
    section_title,
    title,
    earned,
    max,
    status,
    risk_level,
    finding,
    evidence,
    missing_evidence,
    recommendation,
    critical_risks,
  } = requirement;

  const hasRecommendation = recommendation.trim().length > 0;
  const checklist: string[] = [
    ...(hasRecommendation ? [recommendation] : []),
    ...missing_evidence,
  ];

  return (
    <div className="fixed inset-0 z-50">
      <div
        className="absolute inset-0 bg-black/60"
        onClick={onClose}
        aria-hidden="true"
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`${id} gereksinim detayı`}
        className="absolute right-0 top-0 h-full w-full max-w-xl bg-ink-800 border-l border-line overflow-y-auto p-6"
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="font-mono text-sm text-accent-cyan">{id}</div>
            <div className="label-muted mt-1">{section_title}</div>
            <h2 className="text-lg font-semibold text-white mt-2 leading-snug">{title}</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Kapat"
            className="btn btn-ghost shrink-0 text-muted hover:text-white text-lg leading-none px-3 py-2"
          >
            ✕
          </button>
        </div>

        {/* Score + status + risk */}
        <div className="flex flex-wrap items-center gap-3 mt-5">
          <span className="font-mono text-base text-white">
            {earned} / {max} puan
          </span>
          <span className={`chip border ${STATUS_CHIP[status]}`}>
            {STATUS_LABEL_TR[status]}
          </span>
          <span className={`chip border ${RISK_CHIP[risk_level]}`}>
            Risk: {RISK_LABEL_TR[risk_level]}
          </span>
        </div>

        {/* Critical risks */}
        {critical_risks.length > 0 && (
          <div className="mt-5 rounded-xl border border-danger/40 bg-danger/10 p-4">
            <div className="flex items-center gap-2 text-danger font-semibold text-sm">
              <span aria-hidden="true">⚠</span>
              Kritik Riskler
            </div>
            <ul className="mt-2 space-y-1.5 text-sm text-danger/90">
              {critical_risks.map((risk: string, i: number) => (
                <li key={i} className="flex gap-2">
                  <span aria-hidden="true" className="select-none">•</span>
                  <span>{risk}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Gerekçe */}
        <section className="mt-6">
          <h3 className="text-sm font-semibold text-white uppercase tracking-wide">Gerekçe</h3>
          <p className="mt-2 text-sm text-muted leading-relaxed whitespace-pre-line">
            {finding.trim().length > 0 ? finding : "Gerekçe belirtilmemiş."}
          </p>
        </section>

        {/* Kanıtlar */}
        <section className="mt-6">
          <h3 className="text-sm font-semibold text-white uppercase tracking-wide">Kanıtlar</h3>
          {evidence.length > 0 ? (
            <ul className="mt-2 space-y-2">
              {evidence.map((item: string, i: number) => (
                <li
                  key={i}
                  className="flex gap-2 text-sm text-muted rounded-lg border border-line bg-ink-900 px-3 py-2"
                >
                  <span aria-hidden="true" className="text-ok select-none">✓</span>
                  <span className="leading-relaxed">{item}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-muted italic">Kanıt bulunamadı.</p>
          )}
        </section>

        {/* Eksik Kanıtlar */}
        <section className="mt-6">
          <h3 className="text-sm font-semibold text-white uppercase tracking-wide">Eksik Kanıtlar</h3>
          {missing_evidence.length > 0 ? (
            <ul className="mt-2 space-y-2">
              {missing_evidence.map((item: string, i: number) => (
                <li
                  key={i}
                  className="flex gap-2 text-sm text-muted rounded-lg border border-line bg-ink-900 px-3 py-2"
                >
                  <span aria-hidden="true" className="text-warn select-none">!</span>
                  <span className="leading-relaxed">{item}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-muted italic">Eksik kanıt yok.</p>
          )}
        </section>

        {/* Önerilen İyileştirme */}
        {hasRecommendation && (
          <section className="mt-6 rounded-xl border border-accent-blue/30 bg-accent-blue/10 p-4">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-accent-blue">
              <span aria-hidden="true">💡</span>
              Önerilen İyileştirme
            </h3>
            <p className="mt-2 text-sm text-slate-200 leading-relaxed whitespace-pre-line">
              {recommendation}
            </p>
          </section>
        )}

        {/* Rapora ne eklenmeli? */}
        <section className="mt-6 rounded-xl border border-accent-purple/40 bg-accent-purple/10 p-4">
          <h3 className="text-sm font-semibold text-white">
            Bu madde için rapora ne eklenmeli?
          </h3>
          {checklist.length > 0 ? (
            <ul className="mt-3 space-y-2.5">
              {checklist.map((item: string, i: number) => (
                <li key={i} className="flex gap-2.5 text-sm text-slate-200">
                  <span
                    aria-hidden="true"
                    className="mt-0.5 shrink-0 h-4 w-4 rounded border border-accent-purple/50 bg-ink-900 inline-block"
                  />
                  <span className="leading-relaxed">{item}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-muted italic">
              Bu madde için ek eylem önerisi bulunmuyor.
            </p>
          )}
        </section>
      </div>
    </div>
  );
}
