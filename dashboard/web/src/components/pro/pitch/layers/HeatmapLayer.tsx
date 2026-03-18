import React, { useMemo } from "react";

type HeatCell = { x: number; y: number; intensity: number };

export const HeatmapLayer: React.FC<{ heatmap: { gridSize: number; cells: HeatCell[] } }> = ({ heatmap }) => {
  const { gridSize, cells } = heatmap;
  const rows = Math.round((gridSize * 2) / 3);
  const cellW = 100 / gridSize;
  const cellH = 60 / rows;

  const maxIntensity = useMemo(() => cells.reduce((m, c) => (c.intensity > m ? c.intensity : m), 1), [cells]);

  return (
    <g opacity={0.75}>
      {cells.map((c, idx) => {
        const t = Math.min(1, c.intensity / (maxIntensity || 1));
        const a = 0.02 + t * 0.38;
        const fill = `rgba(255, 160, 80, ${a})`;
        return (
          <rect
            key={idx}
            x={c.x * cellW}
            y={c.y * cellH}
            width={cellW + 0.1}
            height={cellH + 0.1}
            fill={fill}
          />
        );
      })}
    </g>
  );
};

