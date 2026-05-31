import {
  ResponsiveContainer,
  RadialBarChart,
  RadialBar,
  PolarAngleAxis,
} from "recharts";
import type { ScoreGaugeProps } from "../types";

// Yüzdeye göre renk bandı.
function colorForPercent(percent: number): string {
  if (percent < 40) return "#ef4444"; // danger
  if (percent < 65) return "#eab308"; // warn
  if (percent < 80) return "#38bdf8"; // accent-cyan
  return "#22c55e"; // ok
}

// Renk bandına karşılık gelen Türkçe etiket.
function bandLabel(percent: number): string {
  if (percent < 40) return "Kritik";
  if (percent < 65) return "Zayıf";
  if (percent < 80) return "Orta";
  return "Güçlü";
}

export default function ScoreGauge({
  percent,
  earned,
  max,
  confidence,
}: ScoreGaugeProps) {
  const clamped = Math.max(0, Math.min(100, percent));
  const color = colorForPercent(clamped);
  const chartData = [{ name: "score", value: clamped }];

  return (
    <div className="card card-pad">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold tracking-wide text-slate-200">
          Genel Skor
        </h2>
        <span
          className="chip"
          style={{
            color,
            borderColor: `${color}55`,
            backgroundColor: `${color}1a`,
          }}
        >
          {bandLabel(clamped)}
        </span>
      </div>

      <div className="relative mt-2" style={{ height: 240 }}>
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart
            innerRadius="74%"
            outerRadius="100%"
            startAngle={210}
            endAngle={-30}
            data={chartData}
            barSize={18}
          >
            <PolarAngleAxis
              type="number"
              domain={[0, 100]}
              angleAxisId={0}
              tick={false}
            />
            <RadialBar
              dataKey="value"
              angleAxisId={0}
              cornerRadius={10}
              background={{ fill: "rgba(255,255,255,0.06)" }}
              fill={color}
              isAnimationActive={false}
            />
          </RadialBarChart>
        </ResponsiveContainer>

        {/* Merkez katmanı */}
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
          <span
            className="font-mono text-5xl font-bold leading-none tracking-tight"
            style={{ color }}
          >
            %{clamped.toFixed(1)}
          </span>
          <span className="mt-3 font-mono text-sm text-slate-200">
            {earned} / {max} puan
          </span>
          <span className="mt-1 text-xs text-muted">
            %{confidence} güven
          </span>
        </div>
      </div>
    </div>
  );
}
