import type { ActionListProps, ActionItem } from "../types";

/** Öncelik numarasına göre rozet renk sınıfları. */
function priorityBadgeClasses(priority: number): string {
  switch (priority) {
    case 1:
      return "bg-danger/15 text-danger border border-danger/40";
    case 2:
      return "bg-warn/15 text-warn border border-warn/40";
    case 3:
      return "bg-accent-cyan/15 text-accent-cyan border border-accent-cyan/40";
    default:
      return "bg-ink-700 text-muted border border-line";
  }
}

/** Etki metnine göre chip renk sınıfları (eleme/risk -> amber, kazanım -> cyan). */
function impactChipClasses(impact: string): string {
  const lower = impact.toLocaleLowerCase("tr-TR");
  const isRisk =
    lower.includes("eleme") ||
    lower.includes("risk") ||
    lower.includes("kritik") ||
    lower.includes("ceza");
  return isRisk
    ? "bg-warn/10 text-warn border border-warn/30"
    : "bg-accent-cyan/10 text-accent-cyan border border-accent-cyan/30";
}

export default function ActionList({ actions }: ActionListProps) {
  return (
    <section className="card card-pad">
      <header className="mb-4">
        <h2 className="text-base font-semibold text-slate-100">
          Öncelikli Düzeltme Planı
        </h2>
        <p className="label-muted mt-0.5">İlk önce bunları düzelt</p>
      </header>

      {actions.length === 0 ? (
        <div className="flex items-center gap-3 rounded-xl border border-line bg-ink-800/60 px-4 py-6 text-sm text-muted">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth={2}
            strokeLinecap="round"
            strokeLinejoin="round"
            className="h-5 w-5 shrink-0 text-ok"
            aria-hidden="true"
          >
            <path d="M20 6 9 17l-5-5" />
          </svg>
          <span>Öncelikli aksiyon yok — rapor güçlü görünüyor.</span>
        </div>
      ) : (
        <ol className="flex flex-col gap-3">
          {actions.map((action: ActionItem, index: number) => (
            <li
              key={`${action.requirement_id}-${action.priority}-${index}`}
              className="flex gap-3 rounded-xl border border-line bg-ink-800/60 p-3 transition-colors hover:bg-ink-700/60"
            >
              <span
                className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full font-mono text-sm font-semibold ${priorityBadgeClasses(
                  action.priority,
                )}`}
                aria-label={`Öncelik ${action.priority}`}
              >
                {action.priority}
              </span>

              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-slate-100">
                    {action.title}
                  </span>
                  {action.impact ? (
                    <span
                      className={`chip ${impactChipClasses(action.impact)}`}
                    >
                      {action.impact}
                    </span>
                  ) : null}
                  <span className="chip font-mono text-muted">
                    {action.requirement_id}
                  </span>
                </div>
                {action.suggestion ? (
                  <p className="mt-1.5 text-sm leading-relaxed text-muted">
                    {action.suggestion}
                  </p>
                ) : null}
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
