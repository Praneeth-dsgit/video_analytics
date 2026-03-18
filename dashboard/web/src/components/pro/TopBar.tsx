import React from "react";
import { useRealtime } from "../../context/RealtimeContext";

function formatVideoTime(sec: number): string {
  if (!Number.isFinite(sec) || sec < 0) return "0:00";
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  const h = Math.floor(m / 60);
  const mm = m % 60;
  if (h > 0) return `${h}:${mm.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
  return `${mm}:${s.toString().padStart(2, "0")}`;
}

export const TopBar: React.FC = () => {
  const { connected, status } = useRealtime();

  return (
    <header className="sticky top-0 z-20 border-b border-white/5 bg-[#0B0F14]/80 backdrop-blur">
      <div className="mx-auto flex max-w-[1600px] items-center justify-between gap-4 px-5 py-4">
        <div className="flex items-baseline gap-3">
          <div className="text-sm font-semibold tracking-wide text-slate-200">
            AI Match Analyst
          </div>
          <div className="text-xs text-slate-500">
            Realtime football intelligence
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div
            className={[
              "inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-medium",
              connected ? "bg-emerald-500/10 text-emerald-200" : "bg-red-500/10 text-red-200",
            ].join(" ")}
          >
            <span className={["h-2 w-2 rounded-full", connected ? "bg-emerald-400" : "bg-red-400"].join(" ")} />
            {connected ? "Connected" : "Disconnected"}
          </div>

          {status?.video_time_sec != null && (
            <div className="rounded-lg border border-white/5 bg-[var(--panel)] px-3 py-1">
              <div className="flex items-center gap-2 text-xs">
                <span className="text-slate-400">Video</span>
                <span className="font-mono font-semibold text-cyan-200">{formatVideoTime(status.video_time_sec)}</span>
              </div>
            </div>
          )}

          <div className="hidden rounded-lg border border-white/5 bg-[var(--panel)] px-3 py-1 md:block">
            <div className="text-xs text-slate-400">Mode</div>
            <div className="text-xs font-semibold text-slate-200">{status?.stream_type ?? "—"}</div>
          </div>
        </div>
      </div>
    </header>
  );
};

