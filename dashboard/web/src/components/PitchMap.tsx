import React, { useMemo } from "react";
import { useRealtime } from "../context/RealtimeContext";

function formatVideoTime(sec: number): string {
  if (!Number.isFinite(sec) || sec < 0) return "0:00";
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  const h = Math.floor(m / 60);
  const mm = m % 60;
  if (h > 0) return `${h}:${mm.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
  return `${mm}:${s.toString().padStart(2, "0")}`;
}

const Pitch: React.FC = () => {
  const { players, connected, status } = useRealtime();

  const dots = useMemo(
    () =>
      players.map((p) => {
        const cx = p.x * 100;
        const cy = p.y * 100;
        const color = p.team === "home" ? "#24a0ed" : "#f43f5e";
        const label = `${p.team === "home" ? "H" : "A"}${p.player_id}`;
        return (
          <g key={p.player_id}>
            <circle cx={`${cx}%`} cy={`${cy}%`} r="1.7%" fill={color} opacity={0.9} />
            <text
              x={`${cx}%`}
              y={`${cy}%`}
              textAnchor="middle"
              dominantBaseline="central"
              fontSize="3"
              fontWeight="700"
              fill="#0b1020"
              style={{ paintOrder: "stroke", stroke: "rgba(255,255,255,0.85)", strokeWidth: 0.6 }}
            >
              {label}
            </text>
          </g>
        );
      }),
    [players]
  );

  return (
    <div style={{ border: "1px solid #333", borderRadius: 8, padding: 8, background: "#0b5d2a" }}>
      <div style={{ color: "white", marginBottom: 6, fontWeight: 600, display: "flex", alignItems: "center", gap: 12 }}>
        <span>Pitch Map {connected ? "• Live" : "• Offline"}</span>
        {status?.stream_type === "video" && status.video_time_sec != null && (
          <span style={{ fontSize: 14, color: "#67e8f9", fontWeight: 700 }}>
            Video: {formatVideoTime(status.video_time_sec)}
          </span>
        )}
        <span style={{ marginLeft: "auto", display: "inline-flex", gap: 10, alignItems: "center", fontSize: 12, opacity: 0.95 }}>
          <span style={{ display: "inline-flex", gap: 6, alignItems: "center" }}>
            <span style={{ width: 10, height: 10, borderRadius: 999, background: "#24a0ed", display: "inline-block" }} />
            Home (H#)
          </span>
          <span style={{ display: "inline-flex", gap: 6, alignItems: "center" }}>
            <span style={{ width: 10, height: 10, borderRadius: 999, background: "#f43f5e", display: "inline-block" }} />
            Away (A#)
          </span>
        </span>
      </div>
      <div style={{ position: "relative", width: "100%", paddingTop: "60%", background: "#0b5d2a", borderRadius: 6 }}>
        <svg viewBox="0 0 100 60" preserveAspectRatio="none" style={{ position: "absolute", inset: 0 }}>
          {/* Pitch lines */}
          <rect x="0" y="0" width="100" height="60" fill="none" stroke="#d1fae5" strokeWidth="0.5"></rect>
          <line x1="50" y1="0" x2="50" y2="60" stroke="#d1fae5" strokeWidth="0.4"></line>
          <circle cx="50" cy="30" r="9" stroke="#d1fae5" strokeWidth="0.4" fill="none"></circle>
          {/* Boxes */}
          <rect x="0" y="12" width="18" height="36" fill="none" stroke="#d1fae5" strokeWidth="0.4"></rect>
          <rect x="82" y="12" width="18" height="36" fill="none" stroke="#d1fae5" strokeWidth="0.4"></rect>
          {/* Dots */}
          {dots}
        </svg>
      </div>
    </div>
  );
};

export default Pitch;

