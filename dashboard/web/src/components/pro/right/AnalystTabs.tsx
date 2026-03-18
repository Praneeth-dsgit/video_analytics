import React, { useMemo, useState } from "react";
import { useRealtime } from "../../../context/RealtimeContext";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type Tab = "performance" | "tactical" | "opposition" | "physical";

const tabs: Array<{ id: Tab; label: string }> = [
  { id: "performance", label: "Performance" },
  { id: "tactical", label: "Tactical" },
  { id: "opposition", label: "Opposition" },
  { id: "physical", label: "Physical" },
];

function pct(n: number) {
  return `${Math.round(n)}%`;
}

export const AnalystTabs: React.FC = () => {
  const { players, alerts } = useRealtime();
  const [tab, setTab] = useState<Tab>("performance");

  const home = useMemo(() => players.filter((p) => p.team === "home"), [players]);
  const away = useMemo(() => players.filter((p) => p.team === "away"), [players]);

  const possessionHome = useMemo(() => {
    // Placeholder: infer possession from density in final third (demo)
    const h = home.reduce((acc, p) => acc + (p.x > 0.55 ? 1 : 0), 0);
    const a = away.reduce((acc, p) => acc + (p.x < 0.45 ? 1 : 0), 0);
    const total = Math.max(1, h + a);
    return (h / total) * 100;
  }, [home, away]);

  const xgSeries = useMemo(() => {
    // Placeholder series so charts render; later compute from events
    const pts = Array.from({ length: 24 }).map((_, i) => ({
      t: i,
      home: Math.max(0, Math.sin(i / 4) * 0.18 + i * 0.01),
      away: Math.max(0, Math.cos(i / 5) * 0.15 + i * 0.008),
    }));
    return pts;
  }, []);

  return (
    <section className="rounded-2xl border border-white/5 bg-[var(--panel)] p-4 shadow-[0_0_0_1px_rgba(255,255,255,0.02)]">
      <div className="mb-3">
        <div className="text-sm font-semibold text-slate-200">Analyst Modules</div>
        <div className="mt-0.5 text-xs text-slate-500">Deep dives by discipline</div>
      </div>

      <div className="mb-3 grid grid-cols-2 gap-2">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={[
              "rounded-xl px-3 py-2 text-xs font-semibold transition",
              tab === t.id ? "bg-white/10 text-slate-100" : "bg-white/[0.03] text-slate-300 hover:bg-white/5",
            ].join(" ")}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "performance" && (
        <div className="grid gap-3">
          <div className="rounded-2xl border border-white/5 bg-[var(--panel-2)] p-3">
            <div className="mb-2 flex items-center justify-between">
              <div className="text-xs font-semibold text-slate-200">xG Trend</div>
              <div className="text-[11px] font-mono text-slate-400">last 24</div>
            </div>
            <div className="h-28">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={xgSeries} margin={{ left: -10, right: 10, top: 5, bottom: 0 }}>
                  <defs>
                    <linearGradient id="xgHome" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="rgba(43,124,255,0.55)" />
                      <stop offset="100%" stopColor="rgba(43,124,255,0.02)" />
                    </linearGradient>
                    <linearGradient id="xgAway" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="rgba(255,59,92,0.55)" />
                      <stop offset="100%" stopColor="rgba(255,59,92,0.02)" />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                  <XAxis dataKey="t" tick={{ fill: "rgba(148,163,184,0.8)", fontSize: 10 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: "rgba(148,163,184,0.8)", fontSize: 10 }} axisLine={false} tickLine={false} width={26} />
                  <Tooltip
                    contentStyle={{ background: "#0B0F14", border: "1px solid rgba(255,255,255,0.08)", borderRadius: 12 }}
                    labelStyle={{ color: "rgba(226,232,240,0.85)" }}
                  />
                  <Area type="monotone" dataKey="home" stroke="rgba(43,124,255,0.9)" fill="url(#xgHome)" strokeWidth={1.6} />
                  <Area type="monotone" dataKey="away" stroke="rgba(255,59,92,0.9)" fill="url(#xgAway)" strokeWidth={1.6} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-2xl border border-white/5 bg-[var(--panel-2)] p-3">
              <div className="text-xs font-semibold text-slate-200">Possession</div>
              <div className="mt-2 flex items-end justify-between">
                <div>
                  <div className="text-[11px] text-slate-400">Home</div>
                  <div className="font-mono text-2xl font-semibold text-slate-100">{pct(possessionHome)}</div>
                </div>
                <div className="text-right">
                  <div className="text-[11px] text-slate-400">Away</div>
                  <div className="font-mono text-2xl font-semibold text-slate-100">{pct(100 - possessionHome)}</div>
                </div>
              </div>
              <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/5">
                <div className="h-full bg-[var(--team-home)]" style={{ width: `${possessionHome}%` }} />
              </div>
            </div>

            <div className="rounded-2xl border border-white/5 bg-[var(--panel-2)] p-3">
              <div className="text-xs font-semibold text-slate-200">Player Ratings</div>
              <div className="mt-2 grid gap-2">
                {[...home.slice(0, 3), ...away.slice(0, 2)].slice(0, 5).map((p) => (
                  <div key={p.player_id} className="flex items-center justify-between">
                    <div className="text-xs text-slate-300">
                      <span className={p.team === "home" ? "text-[var(--team-home)]" : "text-[var(--team-away)]"}>
                        {p.team === "home" ? "H" : "A"}
                      </span>
                      <span className="ml-1 font-mono">#{p.player_id}</span>
                    </div>
                    <div className="font-mono text-xs text-slate-200">{(6.0 + (p.speed % 3)).toFixed(1)}</div>
                  </div>
                ))}
                {players.length === 0 && <div className="text-xs text-slate-500">Waiting for players…</div>}
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === "tactical" && (
        <div className="grid gap-3">
          <div className="rounded-2xl border border-white/5 bg-[var(--panel-2)] p-3">
            <div className="text-xs font-semibold text-slate-200">Formation (heuristic)</div>
            <div className="mt-2 text-sm text-slate-300">Home: 4‑2‑3‑1 · Away: 4‑4‑2</div>
            <div className="mt-2 text-xs text-slate-500">Replace with formation clustering over tracked positions.</div>
          </div>
          <div className="rounded-2xl border border-white/5 bg-[var(--panel-2)] p-3">
            <div className="text-xs font-semibold text-slate-200">Pressing intensity</div>
            <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/5">
              <div className="h-full bg-[var(--warning)]" style={{ width: "62%" }} />
            </div>
            <div className="mt-2 text-xs text-slate-500">62/100 (demo)</div>
          </div>
        </div>
      )}

      {tab === "opposition" && (
        <div className="grid gap-3">
          <div className="rounded-2xl border border-white/5 bg-[var(--panel-2)] p-3">
            <div className="text-xs font-semibold text-slate-200">Weak zones</div>
            <div className="mt-2 text-xs text-slate-500">Mini pitch + heat overlay (demo).</div>
            <div className="mt-3 h-24 rounded-xl bg-gradient-to-br from-white/5 to-white/[0.02]" />
          </div>
          <div className="rounded-2xl border border-white/5 bg-[var(--panel-2)] p-3">
            <div className="text-xs font-semibold text-slate-200">Suggested actions</div>
            <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-300">
              <li>Exploit right half-space on quick switches.</li>
              <li>Target far-post runs behind the fullback.</li>
              <li>Pull DM out with wall pass, then vertical.</li>
            </ul>
          </div>
        </div>
      )}

      {tab === "physical" && (
        <div className="grid gap-3">
          <div className="rounded-2xl border border-white/5 bg-[var(--panel-2)] p-3">
            <div className="text-xs font-semibold text-slate-200">Stamina (demo)</div>
            <div className="mt-2 grid gap-2">
              {[...home.slice(0, 3), ...away.slice(0, 2)].slice(0, 5).map((p) => {
                const stamina = Math.max(0, 100 - p.speed * 18);
                return (
                  <div key={p.player_id} className="grid grid-cols-[50px_1fr_36px] items-center gap-2">
                    <div className="text-xs font-mono text-slate-300">
                      {p.team === "home" ? "H" : "A"}#{p.player_id}
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-white/5">
                      <div
                        className="h-full bg-emerald-500"
                        style={{ width: `${stamina}%`, opacity: stamina < 35 ? 0.6 : 0.95 }}
                      />
                    </div>
                    <div className="text-right text-xs font-mono text-slate-200">{Math.round(stamina)}</div>
                  </div>
                );
              })}
            </div>
          </div>
          <div className="rounded-2xl border border-white/5 bg-[var(--panel-2)] p-3">
            <div className="text-xs font-semibold text-slate-200">Fatigue alerts</div>
            <div className="mt-2 text-xs text-slate-300">
              {alerts[0]?.message ?? "No fatigue alerts yet."}
            </div>
          </div>
        </div>
      )}
    </section>
  );
};

