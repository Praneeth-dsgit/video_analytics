type Team = "home" | "away";

export type MockEnvelope =
  | { channel: "realtime"; payload_type: "positions"; payload: any; produced_at: number }
  | { channel: "realtime"; payload_type: "insights"; payload: any; produced_at: number }
  | { channel: "realtime"; payload_type: "alerts"; payload: any; produced_at: number }
  | { channel: "realtime"; payload_type: "heatmap"; payload: any; produced_at: number }
  | { channel: "realtime"; payload_type: "status"; payload: any; produced_at: number };

export function startMockRealtime(onMessage: (env: MockEnvelope) => void) {
  let t0 = performance.now();
  let running = true;

  const players = Array.from({ length: 22 }).map((_, i) => {
    const team: Team = i < 11 ? "home" : "away";
    const angle = ((i % 11) / 11) * Math.PI * 2;
    return {
      player_id: i + 1,
      team,
      x: 0.5 + 0.28 * Math.cos(angle),
      y: 0.5 + 0.22 * Math.sin(angle) * (team === "home" ? 1 : -1),
      speed: 0,
      timestamp: 0,
      trail: [] as Array<{ x: number; y: number }>,
    };
  });

  function tick() {
    if (!running) return;
    const nowSec = (performance.now() - t0) / 1000;

    // Move players
    for (const p of players) {
      const jitter = () => (Math.random() - 0.5) * 0.012;
      p.x = clamp01(p.x + jitter());
      p.y = clamp01(p.y + jitter());
      p.speed = 1.2 + Math.random() * 2.2;
      p.timestamp = nowSec;
      p.trail.push({ x: p.x, y: p.y });
      if (p.trail.length > 20) p.trail.shift();
    }

    // Derived ball position: follow a random player slowly
    const carrier = players[Math.floor(nowSec) % players.length];
    const ball = { x: clamp01(carrier.x + 0.02), y: clamp01(carrier.y - 0.01) };

    onMessage({
      channel: "realtime",
      payload_type: "positions",
      produced_at: Date.now() / 1000,
      payload: { type: "positions", players: players.map(({ trail, ...rest }) => rest), ball },
    });

    onMessage({
      channel: "realtime",
      payload_type: "status",
      produced_at: Date.now() / 1000,
      payload: {
        stream_type: "mock",
        source: "mock",
        frame_index: Math.floor(nowSec * 30),
        video_time_sec: nowSec,
        players_count: players.length,
        agents_summary: "LLM + 4 agents (mock)",
        analytics_summary: "Heatmap + trails + alerts (mock)",
        message: "Mock stream running (frontend)",
      },
    });

    if (Math.floor(nowSec) % 2 === 0) {
      onMessage({
        channel: "realtime",
        payload_type: "insights",
        produced_at: Date.now() / 1000,
        payload: {
          type: "insights",
          items: [
            {
              agent: "tactical",
              title: "Mid-block compactness",
              detail: "Away team narrowing the central lane; switch to far side looks on.",
              confidence: 0.74,
              priority: "info",
              timestamp: nowSec,
            },
            {
              agent: "performance",
              title: "High-value zone entry",
              detail: "Home entered zone 14 with support; shot probability rising.",
              confidence: 0.68,
              priority: "warning",
              timestamp: nowSec,
            }
          ],
        },
      });
    }

    if (Math.floor(nowSec) % 5 === 0) {
      onMessage({
        channel: "realtime",
        payload_type: "alerts",
        produced_at: Date.now() / 1000,
        payload: {
          type: "alerts",
          items: [
            { level: "warning", message: "Press trigger: ball-side winger jumped.", timestamp: nowSec },
          ],
        },
      });
    }

    requestAnimationFrame(tick);
  }

  requestAnimationFrame(tick);

  return () => {
    running = false;
  };
}

function clamp01(v: number) {
  return Math.max(0, Math.min(1, v));
}

