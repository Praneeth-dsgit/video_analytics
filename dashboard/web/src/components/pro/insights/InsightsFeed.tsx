import React, { useMemo, useRef, useEffect } from "react";
import { useRealtime } from "../../../context/RealtimeContext";
import { InsightCard } from "./InsightCard";

export const InsightsFeed: React.FC = () => {
  const { insights } = useRealtime();
  const containerRef = useRef<HTMLDivElement | null>(null);

  const items = useMemo(() => insights.slice(0, 80), [insights]);

  // Auto-scroll: keep near top for "most recent first" feed without forcing jumps
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    if (el.scrollTop < 40) el.scrollTop = 0;
  }, [items.length]);

  return (
    <section className="rounded-2xl border border-white/5 bg-[var(--panel)] p-4 shadow-[0_0_0_1px_rgba(255,255,255,0.02)]">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <div className="text-sm font-semibold text-slate-200">Insights Feed</div>
          <div className="mt-0.5 text-xs text-slate-500">Realtime multi-agent + LLM narrative</div>
        </div>
        <div className="text-xs text-slate-400">
          <span className="font-mono">{items.length}</span> items
        </div>
      </div>

      <div ref={containerRef} className="h-[calc(100vh-210px)] min-h-[520px] overflow-auto pr-1">
        <div className="grid gap-3">
          {items.length === 0 ? (
            <div className="rounded-xl border border-white/5 bg-white/[0.02] p-4 text-sm text-slate-400">
              Waiting for insights…
            </div>
          ) : (
            items.map((it, idx) => <InsightCard key={`${it.timestamp}-${idx}`} item={it as any} />)
          )}
        </div>
      </div>
    </section>
  );
};

