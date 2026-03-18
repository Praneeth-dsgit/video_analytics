import React from "react";

export type InsightItem = {
  agent: "performance" | "tactical" | "opposition" | "physical";
  title: string;
  detail: string;
  confidence: number;
  priority?: "critical" | "warning" | "info";
  timestamp: number;
};

function formatTime(ts: number) {
  if (!Number.isFinite(ts)) return "—";
  const d = new Date(ts * 1000);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function prioColor(p?: string) {
  if (p === "critical") return "border-[var(--critical)]/40 bg-[var(--critical)]/10 text-red-200";
  if (p === "warning") return "border-[var(--warning)]/35 bg-[var(--warning)]/10 text-amber-200";
  return "border-[var(--info)]/25 bg-[var(--info)]/10 text-cyan-200";
}

function agentBadge(a: InsightItem["agent"]) {
  switch (a) {
    case "performance":
      return "bg-emerald-500/10 text-emerald-200";
    case "tactical":
      return "bg-indigo-500/10 text-indigo-200";
    case "opposition":
      return "bg-fuchsia-500/10 text-fuchsia-200";
    case "physical":
      return "bg-orange-500/10 text-orange-200";
  }
}

export const InsightCard: React.FC<{ item: InsightItem; onClick?: () => void }> = ({ item, onClick }) => {
  const prio =
    item.priority ??
    (item.confidence >= 0.8 ? "critical" : item.confidence >= 0.65 ? "warning" : "info");
  return (
    <button
      type="button"
      onClick={onClick}
      className={[
        "w-full rounded-2xl border p-3 text-left transition",
        "hover:border-white/10 hover:bg-white/[0.03] active:scale-[0.998]",
        prioColor(prio),
      ].join(" ")}
    >
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className={["rounded-full px-2 py-0.5 text-[11px] font-semibold", agentBadge(item.agent)].join(" ")}>
            {item.agent.toUpperCase()}
          </span>
          <span className="text-xs font-mono text-slate-200/90">{(item.confidence * 100).toFixed(0)}%</span>
        </div>
        <span className="text-[11px] text-slate-400">{formatTime(item.timestamp)}</span>
      </div>

      <div className="mt-2 text-sm font-semibold text-slate-100">{item.title}</div>
      <div className="mt-1 text-sm leading-snug text-slate-200/90">{item.detail}</div>
    </button>
  );
};

