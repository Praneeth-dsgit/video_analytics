import React from "react";
import { useRealtime } from "../context/RealtimeContext";

const AlertsPanel: React.FC = () => {
  const { alerts } = useRealtime();
  return (
    <div style={{ border: "1px solid #333", borderRadius: 8, padding: 8, background: "#1f0f10", color: "white" }}>
      <div style={{ marginBottom: 6, fontWeight: 600 }}>Alerts</div>
      <div style={{ display: "grid", gap: 8, maxHeight: 200, overflow: "auto" }}>
        {alerts.map((a, idx) => {
          const bg =
            a.level === "critical" ? "#7f1d1d" : a.level === "warning" ? "#78350f" : a.level === "info" ? "#1e3a8a" : "#111827";
          return (
            <div key={idx} style={{ background: bg, padding: 8, borderRadius: 6 }}>
              <div style={{ fontWeight: 600, textTransform: "capitalize" }}>{a.level}</div>
              <div>{a.message}</div>
            </div>
          );
        })}
        {alerts.length === 0 && <div style={{ opacity: 0.7 }}>No alerts.</div>}
      </div>
    </div>
  );
};

export default AlertsPanel;

