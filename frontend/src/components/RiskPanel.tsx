import type { RiskPanelProps, Risk, RiskLevel } from "../types";
import { RISK_LABEL_TR } from "../types";

// Risk seviyesine göre görsel tonlar (sol kenarlık, chip ve nokta rengi).
type LevelStyle = {
  border: string;
  chip: string;
  dot: string;
};

const LEVEL_STYLE: Record<RiskLevel, LevelStyle> = {
  critical: {
    border: "border-l-danger",
    chip: "bg-danger/15 text-danger border border-danger/30",
    dot: "bg-danger",
  },
  high: {
    border: "border-l-warn",
    chip: "bg-warn/15 text-warn border border-warn/30",
    dot: "bg-warn",
  },
  medium: {
    border: "border-l-accent-cyan",
    chip: "bg-accent-cyan/15 text-accent-cyan border border-accent-cyan/30",
    dot: "bg-accent-cyan",
  },
  low: {
    border: "border-l-slate-500",
    chip: "bg-ink-700 text-muted border border-line",
    dot: "bg-slate-500",
  },
  none: {
    border: "border-l-slate-500",
    chip: "bg-ink-700 text-muted border border-line",
    dot: "bg-slate-500",
  },
  info: {
    border: "border-l-accent-blue",
    chip: "bg-accent-blue/15 text-accent-blue border border-accent-blue/30",
    dot: "bg-accent-blue",
  },
};

function levelStyle(level: RiskLevel): LevelStyle {
  return LEVEL_STYLE[level] ?? LEVEL_STYLE.none;
}

export default function RiskPanel({ risks }: RiskPanelProps) {
  return (
    <section className="card card-pad">
      <div className="flex items-center justify-between gap-3 mb-4">
        <h2 className="text-base font-semibold flex items-center gap-2">
          <span className="text-danger" aria-hidden="true">
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z" />
              <line x1="12" y1="9" x2="12" y2="13" />
              <line x1="12" y1="17" x2="12.01" y2="17" />
            </svg>
          </span>
          Kritik Riskler ({risks.length})
        </h2>
      </div>

      {risks.length === 0 ? (
        <div className="rounded-xl border border-ok/30 bg-ok/10 px-4 py-6 text-center">
          <div className="text-ok text-2xl mb-1" aria-hidden="true">
            ✓
          </div>
          <p className="text-ok font-medium">Kritik risk tespit edilmedi.</p>
          <p className="label-muted mt-1">
            Rapor genelinde acil müdahale gerektiren bulgu bulunamadı.
          </p>
        </div>
      ) : (
        <ul className="flex flex-col gap-3">
          {risks.map((risk: Risk, index: number) => {
            const style = levelStyle(risk.level);
            return (
              <li
                key={`${risk.requirement_id}-${index}`}
                className={`rounded-lg bg-ink-800 border border-line border-l-4 ${style.border} px-4 py-3`}
              >
                <div className="flex flex-wrap items-center gap-2 mb-1.5">
                  <span
                    className={`chip ${style.chip} inline-flex items-center gap-1.5`}
                  >
                    <span
                      className={`inline-block h-2 w-2 rounded-full ${style.dot}`}
                      aria-hidden="true"
                    />
                    {RISK_LABEL_TR[risk.level]}
                  </span>
                  <span className="chip bg-ink-700 text-muted border border-line font-mono">
                    {risk.requirement_id}
                  </span>
                </div>

                <p className="font-semibold text-slate-100 leading-snug">
                  {risk.title}
                </p>

                {risk.message ? (
                  <p className="text-slate-300 text-sm mt-1 leading-relaxed">
                    {risk.message}
                  </p>
                ) : null}

                {risk.recommendation ? (
                  <p className="text-muted text-sm mt-2 leading-relaxed">
                    <span className="font-medium text-slate-400">Öneri:</span>{" "}
                    {risk.recommendation}
                  </p>
                ) : null}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
