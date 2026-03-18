import React, { useMemo, useState } from "react";

type Player = {
  player_id: number;
  team: "home" | "away";
  x: number;
  y: number;
  speed: number;
  timestamp: number;
};

type Focus = { type: "player"; player_id: number } | { type: "none" };

export const PlayerLayer: React.FC<{
  players: Player[];
  trails: Map<number, Array<{ x: number; y: number }>>;
  focus: Focus;
  onFocus: (f: Focus) => void;
  teamALabel?: string;
  teamBLabel?: string;
}> = ({ players, trails, focus, onFocus, teamALabel = "Team A", teamBLabel = "Team B" }) => {
  const [hover, setHover] = useState<Player | null>(null);

  const rendered = useMemo(() => {
    return players.map((p) => {
      const cx = p.x * 100;
      const cy = p.y * 60;
      const isFocused = focus.type === "player" && focus.player_id === p.player_id;
      const fill = p.team === "home" ? "var(--team-home)" : "var(--team-away)";
      const label = `${p.team === "home" ? "A" : "B"}${p.player_id}`;

      const trail = trails.get(p.player_id) ?? [];
      const trailPath =
        trail.length > 1
          ? "M " + trail.map((pt) => `${pt.x * 100} ${pt.y * 60}`).join(" L ")
          : null;

      return (
        <g
          key={p.player_id}
          onMouseEnter={() => setHover(p)}
          onMouseLeave={() => setHover(null)}
          onClick={() => onFocus({ type: "player", player_id: p.player_id })}
          style={{ cursor: "pointer" }}
        >
          {trailPath && (
            <path
              d={trailPath}
              fill="none"
              stroke={p.team === "home" ? "rgba(43,124,255,0.35)" : "rgba(255,59,92,0.35)"}
              strokeWidth={isFocused ? 0.9 : 0.6}
            />
          )}
          <circle
            cx={cx}
            cy={cy}
            r={isFocused ? 2.2 : 1.8}
            fill={fill}
            opacity={0.92}
            stroke={isFocused ? "rgba(255,255,255,0.9)" : "rgba(255,255,255,0.35)"}
            strokeWidth={isFocused ? 0.65 : 0.35}
          />
          <text
            x={cx}
            y={cy}
            textAnchor="middle"
            dominantBaseline="central"
            fontSize="2.8"
            fontWeight="800"
            fill="#0B0F14"
            style={{ paintOrder: "stroke", stroke: "rgba(255,255,255,0.85)", strokeWidth: 0.55 }}
          >
            {label}
          </text>
        </g>
      );
    });
  }, [players, trails, focus, onFocus]);

  return (
    <>
      {rendered}
      {hover && (
        <g>
          <rect
            x={hover.x * 100 + 1.5}
            y={hover.y * 60 - 6}
            width="26"
            height="9"
            rx="1.5"
            fill="rgba(15,23,42,0.92)"
            stroke="rgba(255,255,255,0.12)"
          />
          <text x={hover.x * 100 + 2.8} y={hover.y * 60 - 1.5} fontSize="2.6" fill="rgba(226,232,240,0.95)">
            <tspan fontWeight="800">{hover.team === "home" ? teamALabel.toUpperCase() : teamBLabel.toUpperCase()} </tspan>
            <tspan fontFamily="monospace">#{hover.player_id}</tspan>
            <tspan> · </tspan>
            <tspan fontFamily="monospace">{hover.speed.toFixed(1)} m/s</tspan>
          </text>
        </g>
      )}
    </>
  );
};

