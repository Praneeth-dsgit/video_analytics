import React from "react";
import { useRealtime } from "../context/RealtimeContext";

const InsightsPanel: React.FC = () => {
  const { insights } = useRealtime();
  return (
    <div style={{ border: "1px solid #333", borderRadius: 8, padding: 8, background: "#0b1020", color: "white" }}>
      <div style={{ marginBottom: 6, fontWeight: 600 }}>Insights</div>
      <div style={{ display: "grid", gap: 8, maxHeight: 260, overflow: "auto" }}>
        {insights.map((it, idx) => (
          <div key={idx} style={{ background: "#151a2b", padding: 8, borderRadius: 6 }}>
            <div style={{ fontSize: 12, opacity: 0.8 }}>{it.agent.toUpperCase()}</div>
            <div style={{ fontWeight: 600 }}>{it.title}</div>
            <div style={{ fontSize: 14, opacity: 0.9 }}>{it.detail}</div>
            <div style={{ fontSize: 12, opacity: 0.7 }}>Conf: {(it.confidence * 100).toFixed(0)}%</div>
          </div>
        ))}
        {insights.length === 0 && <div style={{ opacity: 0.7 }}>No insights yet.</div>}
      </div>
    </div>
  );
};

export default InsightsPanel;

