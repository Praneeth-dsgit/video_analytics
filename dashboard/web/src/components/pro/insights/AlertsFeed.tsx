import React, { useMemo } from "react";
import { useRealtime } from "../../../context/RealtimeContext";

function formatTime(ts: number) {
  if (!Number.isFinite(ts)) return "—";
  const d = new Date(ts * 1000);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function levelStyle(level: string) {
  if (level === "critical") return "border-[var(--critical)]/40 bg-[var(--critical)]/10 text-red-200";
  if (level === "warning") return "border-[var(--warning)]/35 bg-[var(--warning)]/10 text-amber-200";
  return "border-[var(--info)]/25 bg-[var(--info)]/10 text-cyan-200";
}

export const AlertsFeed: React.FC = () => {
  const { alerts } = useRealtime();
  const items = useMemo(() => alerts.slice(0, 30), [alerts]);

  return (
    <section className="rounded-2xl border border-white/5 bg-[var(--panel)] p-4 shadow-[0_0_0_1px_rgba(255,255,255,0.02)]">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <div className="text-sm font-semibold text-slate-200">Alerts</div>
          <div className="mt-0.5 text-xs text-slate-500">Operational + tactical triggers</div>
        </div>
        <div className="text-xs text-slate-400">
          <span className="font-mono">{items.length}</span>
        </div>
      </div>

      <div className="grid gap-2">
        {items.length === 0 ? (
          <div className="rounded-xl border border-white/5 bg-white/[0.02] p-4 text-sm text-slate-400">
            No alerts yet.
          </div>
        ) : (
          items.map((a, idx) => (
            <div key={idx} className={["rounded-xl border px-3 py-2 text-sm", levelStyle(a.level)].join(" ")}>
              <div className="flex items-center justify-between gap-2">
                <div className="text-[11px] font-semibold uppercase tracking-wide opacity-90">{a.level}</div>
                <div className="text-[11px] text-slate-400">{formatTime(a.timestamp)}</div>
              </div>
              <div className="mt-1 text-slate-100/90">{a.message}</div>
            </div>
          ))
        )}
      </div>
    </section>
  );
};

