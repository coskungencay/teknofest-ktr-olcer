import { useMemo } from "react";
import type { SectionScoreChartProps, Section, SectionStatus } from "../types";
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { TooltipProps } from "recharts";

// Bölüm durumuna göre çubuk rengi (spesifikasyondaki paletle birebir).
const STATUS_FILL: Record<SectionStatus, string> = {
  critical: "#ef4444",
  poor: "#ef4444",
  risky: "#eab308",
  fair: "#38bdf8",
  strong: "#22c55e",
  info: "#64748b",
};

const SECTION_STATUS_LABEL_TR: Record<SectionStatus, string> = {
  critical: "Kritik",
  poor: "Yetersiz",
  risky: "Riskli",
  fair: "Orta",
  strong: "Güçlü",
  info: "Bilgi",
};

interface ChartDatum {
  code: string;
  title: string;
  percent: number;
  earned: number;
  max: number;
  status: SectionStatus;
  requirement_count: number;
  missing_count: number;
  critical_count: number;
}

function SectionTooltip({ active, payload }: TooltipProps<number, string>) {
  if (!active || !payload || payload.length === 0) return null;
  const datum = payload[0]?.payload as ChartDatum | undefined;
  if (!datum) return null;

  return (
    <div className="card card-pad max-w-xs border-line bg-ink-800 shadow-xl">
      <div className="mb-2 flex items-center gap-2">
        <span
          className="inline-block h-2.5 w-2.5 rounded-full"
          style={{ backgroundColor: STATUS_FILL[datum.status] }}
        />
        <span className="font-mono text-xs text-muted">{datum.code}</span>
        <span className="chip text-[11px]">
          {SECTION_STATUS_LABEL_TR[datum.status]}
        </span>
      </div>
      <div className="mb-2 text-sm font-medium leading-snug text-white">
        {datum.title}
      </div>
      <div className="space-y-1 text-xs text-muted">
        <div className="flex items-center justify-between gap-4">
          <span>Puan</span>
          <span className="font-mono text-white">
            {datum.earned}/{datum.max} (%{datum.percent})
          </span>
        </div>
        <div className="flex items-center justify-between gap-4">
          <span>Gereksinim sayısı</span>
          <span className="font-mono text-white">{datum.requirement_count}</span>
        </div>
        <div className="flex items-center justify-between gap-4">
          <span>Eksik yanıt</span>
          <span className="font-mono text-warn">{datum.missing_count}</span>
        </div>
        <div className="flex items-center justify-between gap-4">
          <span>Kritik risk</span>
          <span className="font-mono text-danger">{datum.critical_count}</span>
        </div>
      </div>
    </div>
  );
}

export default function SectionScoreChart({
  sections,
  onSelectSection,
}: SectionScoreChartProps) {
  const data = useMemo<ChartDatum[]>(
    () =>
      sections.map((s: Section) => ({
        code: s.code,
        title: s.title,
        percent: s.percent ?? 0,
        earned: s.earned,
        max: s.max,
        status: s.status,
        requirement_count: s.requirement_count,
        missing_count: s.missing_count,
        critical_count: s.critical_count,
      })),
    [sections],
  );

  const chartHeight = sections.length * 34 + 40;

  return (
    <section className="card card-pad">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h3 className="text-base font-semibold text-white">
          Bölüm Bazlı Performans
        </h3>
        <span className="label-muted">{sections.length} bölüm</span>
      </div>

      {sections.length === 0 ? (
        <div className="flex h-32 items-center justify-center rounded-lg border border-dashed border-line text-sm text-muted">
          Gösterilecek bölüm verisi bulunamadı.
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={chartHeight}>
          <BarChart
            data={data}
            layout="vertical"
            margin={{ top: 4, right: 24, bottom: 4, left: 8 }}
            barCategoryGap="22%"
          >
            <XAxis
              type="number"
              domain={[0, 100]}
              ticks={[0, 25, 50, 75, 100]}
              stroke="#94a3b8"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              tickFormatter={(v: number) => `%${v}`}
              axisLine={{ stroke: "#94a3b8" }}
              tickLine={{ stroke: "#94a3b8" }}
            />
            <YAxis
              type="category"
              dataKey="code"
              width={64}
              stroke="#94a3b8"
              tick={{
                fill: "#94a3b8",
                fontSize: 12,
                fontFamily:
                  "ui-monospace, SFMono-Regular, Menlo, Monaco, monospace",
              }}
              axisLine={{ stroke: "#94a3b8" }}
              tickLine={false}
            />
            <Tooltip
              cursor={{ fill: "rgba(255,255,255,0.04)" }}
              content={<SectionTooltip />}
            />
            <Bar
              dataKey="percent"
              radius={[0, 4, 4, 0]}
              maxBarSize={26}
              cursor="pointer"
              onClick={(entry: unknown) => {
                const d = entry as { payload?: ChartDatum } | undefined;
                if (d?.payload) onSelectSection(d.payload.code);
              }}
              isAnimationActive={false}
            >
              {data.map((d: ChartDatum) => (
                <Cell
                  key={d.code}
                  fill={STATUS_FILL[d.status]}
                  fillOpacity={d.status === "info" ? 0.45 : 1}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      )}
    </section>
  );
}
