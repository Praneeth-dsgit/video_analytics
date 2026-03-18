import React from "react";
import { useRealtime } from "../context/RealtimeContext";

const WS_URL = (import.meta as any).env?.VITE_WS_URL || "ws://localhost:8000/ws";

function formatVideoTime(sec: number): string {
  if (!Number.isFinite(sec) || sec < 0) return "0:00";
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  const h = Math.floor(m / 60);
  const mm = m % 60;
  if (h > 0) return `${h}:${mm.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
  return `${mm}:${s.toString().padStart(2, "0")}`;
}

const StatusPanel: React.FC = () => {
  const { connected, status, reconnectCount } = useRealtime();

  return (
    <div
      style={{
        border: "1px solid #334155",
        borderRadius: 8,
        padding: 16,
        background: "#0f172a",
        color: "#e2e8f0",
        marginBottom: 12,
      }}
    >
      <h2 style={{ margin: "0 0 12px 0", fontSize: 18, fontWeight: 600 }}>
        System status
      </h2>

      <section style={{ marginBottom: 12 }}>
        <div style={{ fontWeight: 600, marginBottom: 4 }}>Connection</div>
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 8,
            padding: "6px 10px",
            borderRadius: 6,
            background: connected ? "#064e3b" : "#451a1a",
            color: connected ? "#6ee7b7" : "#fca5a5",
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: "50%",
              background: connected ? "#22c55e" : "#ef4444",
            }}
          />
          {connected ? "Connected" : reconnectCount > 0 ? `Reconnecting… (attempt ${reconnectCount})` : "Disconnected"}
        </div>
        <div style={{ fontSize: 12, color: "#94a3b8", marginTop: 4 }}>
          {WS_URL}
        </div>
        {!connected && (
          <div style={{ fontSize: 12, color: "#fbbf24", marginTop: 8 }}>
            Start the backend: <code style={{ background: "#1e293b", padding: "2px 6px", borderRadius: 4 }}>cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000</code>
          </div>
        )}
      </section>

      {status ? (
        <>
          <section style={{ marginBottom: 12 }}>
            <div style={{ fontWeight: 600, marginBottom: 4 }}>Video / stream</div>
            <div style={{ fontSize: 14 }}>
              <span
                style={{
                  padding: "2px 8px",
                  borderRadius: 4,
                  background: status.stream_type === "video" ? "#1e3a5f" : "#422006",
                  marginRight: 8,
                }}
              >
                {status.stream_type === "video" ? "Video" : "Mock"}
              </span>
              <span style={{ wordBreak: "break-all" }}>{status.source}</span>
              {status.frame_index != null && (
                <div style={{ marginTop: 4, color: "#94a3b8" }}>
                  Frame {status.frame_index.toLocaleString()} · {status.players_count} players
                  {status.video_time_sec != null && status.stream_type === "video" && (
                    <span style={{ marginLeft: 8, fontWeight: 600, color: "#67e8f9" }}>
                      Video time: {formatVideoTime(status.video_time_sec)}
                    </span>
                  )}
                </div>
              )}
              {status.stream_type === "mock" && (
                <div style={{ marginTop: 4, color: "#94a3b8" }}>
                  {status.players_count} simulated players
                </div>
              )}
            </div>
          </section>

          <section style={{ marginBottom: 12 }}>
            <div style={{ fontWeight: 600, marginBottom: 4 }}>AI agents</div>
            <div style={{ fontSize: 14, color: "#cbd5e1" }}>
              {status.agents_summary || "—"}
            </div>
          </section>

          <section>
            <div style={{ fontWeight: 600, marginBottom: 4 }}>Analytics</div>
            <div style={{ fontSize: 14, color: "#cbd5e1" }}>
              {status.analytics_summary || "—"}
            </div>
          </section>

          {status.message && (
            <div
              style={{
                marginTop: 12,
                padding: 8,
                borderRadius: 6,
                background: "#1e293b",
                fontSize: 12,
                color: "#94a3b8",
              }}
            >
              {status.message}
            </div>
          )}
        </>
      ) : (
        <div style={{ color: "#64748b", fontSize: 14 }}>
          {connected
            ? "Waiting for status from backend…"
            : "Connect to the backend to see video processing, agents, and analytics."}
        </div>
      )}
    </div>
  );
};

export default StatusPanel;
