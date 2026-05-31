import type { AnalysisHistoryProps, AnalysisListItem } from "../types";

/** Skor yüzdesine göre renk/ton bandı. */
function scoreTone(percent: number): {
  text: string;
  ring: string;
} {
  if (percent < 40) return { text: "text-danger", ring: "border-danger/40" };
  if (percent < 65) return { text: "text-warn", ring: "border-warn/40" };
  if (percent < 80) return { text: "text-accent-cyan", ring: "border-accent-cyan/40" };
  return { text: "text-ok", ring: "border-ok/40" };
}

/** ISO tarih dizesini Türkçe yerel biçime çevirir. */
function formatDate(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString("tr-TR");
}

export default function AnalysisHistory({
  items,
  onOpen,
  onDelete,
  loading,
}: AnalysisHistoryProps) {
  return (
    <div className="card card-pad">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 className="text-sm font-semibold tracking-wide">Analiz Geçmişi</h2>
        {!loading && items.length > 0 ? (
          <span className="label-muted font-mono">{items.length} kayıt</span>
        ) : null}
      </div>

      {loading ? (
        <div className="py-10 text-center text-sm text-muted">Yükleniyor…</div>
      ) : items.length === 0 ? (
        <div className="rounded-lg border border-line bg-ink-800/40 py-10 text-center text-sm text-muted">
          Henüz analiz yok.
        </div>
      ) : (
        <ul className="max-h-[420px] space-y-2 overflow-auto pr-1">
          {items.map((item: AnalysisListItem) => {
            const tone = scoreTone(item.score_percent);
            return (
              <li
                key={item.analysis_id}
                className="rounded-lg border border-line bg-ink-800/50 px-3 py-2.5 transition-colors hover:border-accent-blue/40 hover:bg-ink-700/50"
              >
                <div className="flex items-center justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div
                      className="truncate text-sm font-medium"
                      title={item.filename}
                    >
                      {item.filename}
                    </div>
                    <div className="mt-0.5 truncate font-mono text-xs text-muted">
                      {formatDate(item.created_at)}
                    </div>
                  </div>

                  <div
                    className={`shrink-0 rounded-md border ${tone.ring} bg-ink-900/60 px-2 py-1 text-right font-mono text-sm font-semibold ${tone.text}`}
                    title="Puan"
                  >
                    %{Math.round(item.score_percent)}
                  </div>
                </div>

                <div className="mt-2 flex items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span
                      className={`chip ${
                        item.critical_risk_count > 0
                          ? "border-danger/40 bg-danger/10 text-danger"
                          : "text-muted"
                      }`}
                    >
                      {item.critical_risk_count} kritik
                    </span>
                    {item.category ? (
                      <span className="chip border-accent-purple/30 bg-accent-purple/10 text-accent-purple">
                        {item.category}
                      </span>
                    ) : null}
                  </div>

                  <div className="flex shrink-0 items-center gap-1.5">
                    <button
                      type="button"
                      className="btn btn-ghost px-2 py-1 text-xs"
                      onClick={() => onOpen(item.analysis_id)}
                    >
                      Aç
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost px-2 py-1 text-xs text-danger hover:bg-danger/10"
                      onClick={() => onDelete(item.analysis_id)}
                    >
                      Sil
                    </button>
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
