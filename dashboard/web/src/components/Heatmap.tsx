import React, { useMemo } from "react";
import { useRealtime } from "../context/RealtimeContext";

const LiveHeatmap: React.FC = () => {
  const { heatmap } = useRealtime();
  const gridSize = heatmap?.gridSize ?? 24;
  const cells = heatmap?.cells ?? [];

  const maxIntensity = useMemo(() => {
    return cells.reduce((m, c) => (c.intensity > m ? c.intensity : m), 1);
  }, [cells]);

  return (
    <div style={{ border: "1px solid #333", borderRadius: 8, padding: 8, background: "#0b5d2a" }}>
      <div style={{ color: "white", marginBottom: 6, fontWeight: 600 }}>Heatmap</div>
      <div style={{ position: "relative", width: "100%", paddingTop: "60%", background: "#0b5d2a", borderRadius: 6 }}>
        <svg viewBox="0 0 100 60" preserveAspectRatio="none" style={{ position: "absolute", inset: 0 }}>
          {/* grid cells */}
          {cells.map((c, idx) => {
            const w = 100 / gridSize;
            const h = 60 / Math.round((gridSize * 2) / 3);
            const x = c.x * w;
            const y = c.y * h;
            const t = Math.min(1, c.intensity / (maxIntensity || 1));
            const color = `rgba(255, 102, 0, ${t})`;
            return <rect key={idx} x={x} y={y} width={w + 0.1} height={h + 0.1} fill={color} />;
          })}
          <rect x="0" y="0" width="100" height="60" fill="none" stroke="#d1fae5" strokeWidth="0.4"></rect>
        </svg>
      </div>
    </div>
  );
};

export default LiveHeatmap;

import type { AnalyticsPayload } from '../types/analytics'

interface HeatmapProps {
  analytics: AnalyticsPayload
}

export function AnalyticsHeatmap({ analytics }: HeatmapProps) {
  const heatmap = analytics.heatmap ?? []

  const { grid, maxVal } = useMemo(() => {
    if (!heatmap.length) return { grid: [] as number[][], maxVal: 1 }
    const rows = heatmap.length
    const cols = heatmap[0]?.length ?? 0
    let maxVal = 0
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const v = heatmap[r]?.[c] ?? 0
        if (v > maxVal) maxVal = v
      }
    }
    return { grid: heatmap, maxVal: maxVal || 1 }
  }, [heatmap])

  if (!grid.length) {
    return (
      <section className="rounded-xl bg-slate-800/80 p-6 shadow-lg">
        <h2 className="mb-4 text-lg font-semibold text-slate-200">Tactical View</h2>
        <p className="text-slate-500">No heatmap data yet.</p>
      </section>
    )
  }

  const rows = grid.length
  const cols = grid[0]?.length ?? 0

  return (
    <section className="rounded-xl bg-slate-800/80 p-6 shadow-lg">
      <h2 className="mb-4 text-lg font-semibold text-slate-200">Player Movement Heatmap</h2>
      <p className="mb-2 text-xs text-slate-400">Higher intensity = more time in area</p>
      <div
        className="inline-grid gap-0.5 rounded border border-slate-600 bg-slate-900 p-1"
        style={{
          gridTemplateColumns: `repeat(${cols}, minmax(8px, 1fr))`,
          gridTemplateRows: `repeat(${rows}, minmax(8px, 1fr))`,
        }}
      >
        {grid.flatMap((row, r) =>
          row.map((val, c) => {
            const intensity = Math.min(1, val / maxVal)
            const green = Math.round(100 + intensity * 155)
            const blue = Math.round(100 + intensity * 155)
            return (
              <div
                key={`${r}-${c}`}
                className="h-4 w-4 min-w-[8px] rounded-sm"
                style={{
                  backgroundColor: `rgb(34, ${green}, ${blue})`,
                }}
                title={`${val.toFixed(0)}`}
              />
            )
          })
        )}
      </div>
    </section>
  )
}
