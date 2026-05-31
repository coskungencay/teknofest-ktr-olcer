import type { KpiCardProps } from "../types";

type Tone = NonNullable<KpiCardProps["tone"]>;

const VALUE_COLOR: Record<Tone, string> = {
  accent: "text-accent-cyan",
  ok: "text-ok",
  warn: "text-warn",
  danger: "text-danger",
  muted: "text-muted",
};

const FILL_COLOR: Record<Tone, string> = {
  accent: "bg-accent-cyan",
  ok: "bg-ok",
  warn: "bg-warn",
  danger: "bg-danger",
  muted: "bg-muted",
};

export default function KpiCard({
  label,
  value,
  sub,
  tone = "accent",
  progress,
}: KpiCardProps) {
  const hasProgress = typeof progress === "number" && !Number.isNaN(progress);
  const clamped = hasProgress ? Math.max(0, Math.min(100, progress)) : 0;

  return (
    <div className="card card-pad flex flex-col gap-2">
      <span className="label-muted uppercase tracking-wide text-xs">{label}</span>

      <span className={`text-3xl font-mono font-bold leading-tight ${VALUE_COLOR[tone]}`}>
        {value}
      </span>

      {sub ? <span className="text-muted text-sm">{sub}</span> : null}

      {hasProgress ? (
        <div
          className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-white/10"
          role="progressbar"
          aria-valuenow={Math.round(clamped)}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <div
            className={`h-full rounded-full transition-all ${FILL_COLOR[tone]}`}
            style={{ width: `${clamped}%` }}
          />
        </div>
      ) : null}
    </div>
  );
}
