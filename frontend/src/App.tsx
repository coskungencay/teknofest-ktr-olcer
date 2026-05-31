import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api/client";
import type {
  AnalysisListItem,
  AnalyzeOptions,
  NormalizedResult,
  Requirement,
} from "./types";
import UploadDropzone from "./components/UploadDropzone";
import KpiCard from "./components/KpiCard";
import ScoreGauge from "./components/ScoreGauge";
import SectionScoreChart from "./components/SectionScoreChart";
import RiskPanel from "./components/RiskPanel";
import RequirementTable from "./components/RequirementTable";
import RequirementDrawer from "./components/RequirementDrawer";
import ActionList from "./components/ActionList";
import AnalysisHistory from "./components/AnalysisHistory";

const PROGRESS_STEPS = [
  "Dosya okunuyor",
  "Bölümler ayrıştırılıyor",
  "Kanıtlar çıkarılıyor",
  "Puanlama yapılıyor",
  "Riskler hesaplanıyor",
  "Rapor hazırlanıyor",
];

const DISCLAIMER =
  "Bu araç, TEKNOFEST KTR şablonuna göre otomatik ön değerlendirme ve iyileştirme önerisi üretir. Resmi jüri değerlendirmesinin yerine geçmez.";

export default function App() {
  const [result, setResult] = useState<NormalizedResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<AnalysisListItem[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [selected, setSelected] = useState<Requirement | null>(null);
  const [sectionFilter, setSectionFilter] = useState<string>("");
  const tableRef = useRef<HTMLDivElement>(null);

  const refreshHistory = useCallback(async () => {
    setHistoryLoading(true);
    try {
      setHistory(await api.listAnalyses());
    } catch {
      /* sessizce yoksay */
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshHistory();
  }, [refreshHistory]);

  const handleAnalyze = useCallback(
    async (file: File, opts: AnalyzeOptions) => {
      setLoading(true);
      setError(null);
      let step = 0;
      setProgress(PROGRESS_STEPS[0]);
      const timer = window.setInterval(() => {
        step = Math.min(step + 1, PROGRESS_STEPS.length - 1);
        setProgress(PROGRESS_STEPS[step]);
      }, 700);
      try {
        const res = await api.analyze(file, opts);
        setResult(res.result);
        setSectionFilter("");
        await refreshHistory();
      } catch (e) {
        setError(e instanceof Error ? e.message : "Analiz başarısız oldu.");
      } finally {
        window.clearInterval(timer);
        setLoading(false);
        setProgress("");
      }
    },
    [refreshHistory],
  );

  const openAnalysis = useCallback(async (id: string) => {
    setError(null);
    try {
      const r = await api.getAnalysis(id);
      setResult(r);
      setSectionFilter("");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Analiz açılamadı.");
    }
  }, []);

  const deleteAnalysis = useCallback(
    async (id: string) => {
      try {
        await api.deleteAnalysis(id);
        if (result?.meta.analysis_id === id) setResult(null);
        await refreshHistory();
      } catch {
        /* yoksay */
      }
    },
    [refreshHistory, result],
  );

  const selectSection = useCallback((code: string) => {
    setSectionFilter(code);
    tableRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, []);

  return (
    <div className="min-h-full">
      <header className="border-b border-line bg-ink-900/80 backdrop-blur sticky top-0 z-30">
        <div className="mx-auto max-w-7xl px-5 py-4 flex items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-semibold tracking-tight">
              <span className="bg-gradient-to-r from-accent-cyan via-accent-blue to-accent-purple bg-clip-text text-transparent">
                KTR Ölçer
              </span>{" "}
              Dashboard
            </h1>
            <p className="text-xs text-muted">
              TEKNOFEST Roket Yarışması A1 KTR rapor analiz sistemi
            </p>
          </div>
          {result && (
            <button className="btn-ghost" onClick={() => setResult(null)}>
              + Yeni Analiz
            </button>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-5 py-6 space-y-6">
        {!result ? (
          <>
            <UploadDropzone
              onAnalyze={handleAnalyze}
              loading={loading}
              progressLabel={progress}
              error={error}
            />
            <AnalysisHistory
              items={history}
              onOpen={openAnalysis}
              onDelete={deleteAnalysis}
              loading={historyLoading}
            />
            <p className="text-center text-xs text-muted">{DISCLAIMER}</p>
          </>
        ) : (
          <>
            {/* KPI satırı */}
            <section className="grid grid-cols-2 gap-4 md:grid-cols-4">
              <KpiCard
                label="Toplam Puan"
                value={`${result.score.earned} / ${result.score.max}`}
                tone="accent"
              />
              <KpiCard
                label="Başarı Yüzdesi"
                value={`%${result.score.percent}`}
                tone={result.score.percent >= 65 ? "ok" : result.score.percent >= 40 ? "warn" : "danger"}
                progress={result.score.percent}
              />
              <KpiCard
                label="Güven Skoru"
                value={`%${result.score.confidence}`}
                tone="muted"
                progress={result.score.confidence}
              />
              <KpiCard
                label="Kritik Risk"
                value={String(result.stats.critical_risk_count)}
                sub={`${result.stats.missing_answer_count} eksik · ${result.stats.placeholder_count} placeholder`}
                tone={result.stats.critical_risk_count > 0 ? "danger" : "ok"}
              />
            </section>

            {result.executive_summary && (
              <p className="text-sm text-slate-300">{result.executive_summary}</p>
            )}

            {/* Gauge + bölüm grafiği */}
            <section className="grid gap-4 lg:grid-cols-3">
              <div className="lg:col-span-1">
                <ScoreGauge
                  percent={result.score.percent}
                  earned={result.score.earned}
                  max={result.score.max}
                  confidence={result.score.confidence}
                />
              </div>
              <div className="lg:col-span-2">
                <SectionScoreChart sections={result.sections} onSelectSection={selectSection} />
              </div>
            </section>

            {/* Aksiyon + risk */}
            <section className="grid gap-4 lg:grid-cols-2">
              <ActionList actions={result.actions} />
              <RiskPanel risks={result.risks} />
            </section>

            {/* Madde tablosu */}
            <section ref={tableRef}>
              <RequirementTable
                requirements={result.requirements}
                onSelect={setSelected}
                sectionFilter={sectionFilter}
                onSectionFilterChange={setSectionFilter}
              />
            </section>

            {/* İndirme paneli */}
            <section className="card card-pad">
              <h2 className="label-muted mb-3">Rapor İndir</h2>
              <div className="flex flex-wrap gap-3">
                <DownloadLink id={result.meta.analysis_id} fmt="json" label="JSON indir" />
                <DownloadLink id={result.meta.analysis_id} fmt="md" label="Markdown indir" />
                <DownloadLink id={result.meta.analysis_id} fmt="html" label="HTML indir" />
              </div>
              <p className="mt-4 text-xs text-muted">{result.meta.disclaimer || DISCLAIMER}</p>
            </section>

            <AnalysisHistory
              items={history}
              onOpen={openAnalysis}
              onDelete={deleteAnalysis}
              loading={historyLoading}
            />
          </>
        )}
      </main>

      <RequirementDrawer requirement={selected} onClose={() => setSelected(null)} />
    </div>
  );
}

function DownloadLink({ id, fmt, label }: { id: string; fmt: "json" | "md" | "html"; label: string }) {
  return (
    <a className="btn-ghost" href={api.downloadUrl(id, fmt)} target="_blank" rel="noreferrer">
      {label}
    </a>
  );
}
