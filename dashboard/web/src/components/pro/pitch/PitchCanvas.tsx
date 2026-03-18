import React, { useMemo, useRef, useState } from "react";
import { useRealtime } from "../../../context/RealtimeContext";
import { HeatmapLayer } from "./layers/HeatmapLayer";
import { PlayerLayer } from "./layers/PlayerLayer";
import { BallLayer } from "./layers/BallLayer";

type Focus = { type: "player"; player_id: number } | { type: "none" };

export const PitchCanvas: React.FC = () => {
  const { players, ball, heatmap, status } = useRealtime();
  const [focus, setFocus] = useState<Focus>({ type: "none" });
  const [showHeat, setShowHeat] = useState(true);
  const [showTrails, setShowTrails] = useState(true);

  // Maintain trails locally (not in global context)
  const trailsRef = useRef<Map<number, Array<{ x: number; y: number }>>>(new Map());
  useMemo(() => {
    for (const p of players) {
      const arr = trailsRef.current.get(p.player_id) ?? [];
      arr.push({ x: p.x, y: p.y });
      if (arr.length > 18) arr.shift();
      trailsRef.current.set(p.player_id, arr);
    }
  }, [players]);

  return (
    <section className="rounded-2xl border border-white/5 bg-[var(--panel)] p-4 shadow-[0_0_0_1px_rgba(255,255,255,0.02)]">
      <div className="mb-3 flex items-center justify-between gap-3">
        <div>
          <div className="text-sm font-semibold text-slate-200">Live Pitch</div>
          <div className="mt-0.5 text-xs text-slate-500">
            {status?.source ? <span className="truncate">{status.source}</span> : "—"}
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setShowHeat((v) => !v)}
            className={[
              "rounded-lg px-3 py-1.5 text-xs font-medium transition",
              showHeat ? "bg-cyan-500/15 text-cyan-200" : "bg-white/5 text-slate-300 hover:bg-white/10",
            ].join(" ")}
          >
            Heatmap
          </button>
          <button
            type="button"
            onClick={() => setShowTrails((v) => !v)}
            className={[
              "rounded-lg px-3 py-1.5 text-xs font-medium transition",
              showTrails ? "bg-indigo-500/15 text-indigo-200" : "bg-white/5 text-slate-300 hover:bg-white/10",
            ].join(" ")}
          >
            Trails
          </button>
        </div>
      </div>

      <div className="relative aspect-[5/3] w-full overflow-hidden rounded-xl bg-[#0b5d2a]">
        <svg viewBox="0 0 100 60" preserveAspectRatio="none" className="absolute inset-0">
          <defs>
            <linearGradient id="pitchStripe" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#0b5d2a" />
              <stop offset="100%" stopColor="#0a4f24" />
            </linearGradient>
          </defs>
          <rect x="0" y="0" width="100" height="60" fill="url(#pitchStripe)" />
          {/* Pitch lines */}
          <rect x="0" y="0" width="100" height="60" fill="none" stroke="rgba(209,250,229,0.85)" strokeWidth="0.45" />
          <line x1="50" y1="0" x2="50" y2="60" stroke="rgba(209,250,229,0.85)" strokeWidth="0.35" />
          <circle cx="50" cy="30" r="9" stroke="rgba(209,250,229,0.85)" strokeWidth="0.35" fill="none" />
          <rect x="0" y="12" width="18" height="36" fill="none" stroke="rgba(209,250,229,0.85)" strokeWidth="0.35" />
          <rect x="82" y="12" width="18" height="36" fill="none" stroke="rgba(209,250,229,0.85)" strokeWidth="0.35" />

          {showHeat && heatmap && <HeatmapLayer heatmap={heatmap} />}
          <PlayerLayer
            players={players}
            trails={showTrails ? trailsRef.current : new Map()}
            focus={focus}
            onFocus={setFocus}
            teamALabel={status?.team_a_name?.trim() ? status.team_a_name : "Team A"}
            teamBLabel={status?.team_b_name?.trim() ? status.team_b_name : "Team B"}
          />
          <BallLayer ball={ball} />
        </svg>

        <div className="pointer-events-none absolute left-3 top-3 flex gap-2 text-xs">
          <div className="rounded-full bg-[var(--team-home)]/20 px-2 py-1 text-slate-100">
            {status?.team_a_name?.trim() ? status.team_a_name : "Team A"}
          </div>
          <div className="rounded-full bg-[var(--team-away)]/20 px-2 py-1 text-slate-100">
            {status?.team_b_name?.trim() ? status.team_b_name : "Team B"}
          </div>
        </div>
      </div>
    </section>
  );
};

