import React, { createContext, useContext, useEffect, useMemo, useRef, useState } from "react";
import { startMockRealtime } from "../mocks/mockRealtime";

type Player = {
  player_id: number;
  team: "home" | "away";
  x: number;
  y: number;
  speed: number;
  timestamp: number;
};

type Ball = {
  x: number;
  y: number;
};

type Insight = {
  agent: "performance" | "tactical" | "opposition" | "physical";
  title: string;
  detail: string;
  confidence: number;
  priority?: "critical" | "warning" | "info";
  timestamp: number;
};

type Alert = {
  level: "info" | "warning" | "critical";
  message: string;
  timestamp: number;
};

type HeatCell = { x: number; y: number; intensity: number };

export type StreamStatus = {
  stream_type: "mock" | "video";
  source: string;
  frame_index?: number;
  players_count: number;
  /** Current position in video (seconds) for syncing with actual playback */
  video_time_sec?: number;
  team_a_name?: string;
  team_b_name?: string;
  agents_summary: string;
  analytics_summary: string;
  message: string;
} | null;

type RealtimeContextValue = {
  players: Player[];
  ball: Ball | null;
  insights: Insight[];
  alerts: Alert[];
  heatmap: { gridSize: number; cells: HeatCell[] } | null;
  status: StreamStatus;
  connected: boolean;
  reconnectCount: number;
};

const RealtimeContext = createContext<RealtimeContextValue | undefined>(undefined);

const WS_URL = (import.meta as any).env?.VITE_WS_URL || "ws://localhost:8000/ws";
const RECONNECT_DELAY_MS = 3000;

export const RealtimeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [players, setPlayers] = useState<Player[]>([]);
  const [ball, setBall] = useState<Ball | null>(null);
  const [insights, setInsights] = useState<Insight[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [heatmap, setHeatmap] = useState<{ gridSize: number; cells: HeatCell[] } | null>(null);
  const [status, setStatus] = useState<StreamStatus>(null);
  const [connected, setConnected] = useState(false);
  const [reconnectCount, setReconnectCount] = useState(0);
  const wsRef = useRef<WebSocket | null>(null);
  const cancelledRef = useRef(false);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    cancelledRef.current = false;
    const useMock = Boolean((import.meta as any).env?.VITE_USE_MOCK_WS);

    if (useMock) {
      setConnected(true);
      const stop = startMockRealtime((msg) => {
        switch (msg.payload_type) {
          case "positions":
            setPlayers(msg.payload.players || []);
            setBall(msg.payload.ball || null);
            break;
          case "insights":
            setInsights((prev) => [...(msg.payload.items || []), ...prev].slice(0, 80));
            break;
          case "alerts":
            setAlerts((prev) => [...(msg.payload.items || []), ...prev].slice(0, 80));
            break;
          case "heatmap":
            setHeatmap({ gridSize: msg.payload.grid_size, cells: msg.payload.cells });
            break;
          case "status":
            setStatus(msg.payload as StreamStatus);
            break;
          default:
            break;
        }
      });
      return () => {
        stop();
        setConnected(false);
      };
    }

    function connect() {
      if (cancelledRef.current) return;
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        if (cancelledRef.current) {
          ws.close();
          return;
        }
        setConnected(true);
      };
      ws.onclose = () => {
        setConnected(false);
        wsRef.current = null;
        if (cancelledRef.current) return;
        setReconnectCount((c) => c + 1);
        reconnectTimeoutRef.current = setTimeout(connect, RECONNECT_DELAY_MS);
      };
      ws.onerror = () => setConnected(false);
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg?.channel !== "realtime") return;
          switch (msg.payload_type) {
            case "positions":
              setPlayers(msg.payload.players || []);
              setBall(msg.payload.ball || null);
              break;
            case "insights":
              setInsights((prev) => [...msg.payload.items, ...prev].slice(0, 50));
              break;
            case "alerts":
              setAlerts((prev) => [...msg.payload.items, ...prev].slice(0, 50));
              break;
            case "heatmap":
              setHeatmap({ gridSize: msg.payload.grid_size, cells: msg.payload.cells });
              break;
            case "status":
              setStatus(msg.payload as StreamStatus);
              break;
            default:
              break;
          }
        } catch {
          // ignore
        }
      };
    }

    connect();

    const pingInterval = setInterval(() => {
      const ws = wsRef.current;
      if (ws?.readyState === WebSocket.OPEN) {
        ws.send("ping");
      }
    }, 3000);

    return () => {
      cancelledRef.current = true;
      clearInterval(pingInterval);
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }
      const ws = wsRef.current;
      if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CLOSING)) {
        ws.close();
      }
      wsRef.current = null;
    };
  }, []);

  const value = useMemo<RealtimeContextValue>(
    () => ({ players, ball, insights, alerts, heatmap, status, connected, reconnectCount }),
    [players, ball, insights, alerts, heatmap, status, connected, reconnectCount]
  );

  return <RealtimeContext.Provider value={value}>{children}</RealtimeContext.Provider>;
};

export const useRealtime = (): RealtimeContextValue => {
  const ctx = useContext(RealtimeContext);
  if (!ctx) throw new Error("useRealtime must be used within RealtimeProvider");
  return ctx;
};

