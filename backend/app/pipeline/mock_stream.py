import asyncio
import logging
import math
import random
import time
from typing import List

from ..schemas import (
    AlertsPayload,
    HeatmapPayload,
    InsightsPayload,
    PlayerTelemetry,
    PositionsPayload,
    RealtimePayloadType,
    StatusPayload,
)
from .publisher import RealtimePublisher

logger = logging.getLogger("realtime_analyst.mock_stream")


class MockStream:
    """
    Lightweight realtime simulator producing:
    - player positions (22 players)
    - periodic insights from agents
    - basic alerts
    - evolving heatmap
    """

    def __init__(self, publisher: RealtimePublisher, tick_hz: float = 10.0) -> None:
        self.publisher = publisher
        self.tick_hz = tick_hz
        self._running = False
        self._task: asyncio.Task | None = None
        self._t0 = time.time()
        self._heat_grid = [[0.0 for _ in range(24)] for _ in range(16)]  # 24x16 grid

    async def run(self) -> None:
        if self._running:
            return
        self._running = True
        logger.info("MockStream started (tick_hz=%.1f)", self.tick_hz)
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._running = False
        logger.info("MockStream stopping")
        if self._task:
            await asyncio.sleep(0)

    async def _loop(self) -> None:
        dt = 1.0 / self.tick_hz
        players = self._init_players()
        counter = 0
        while self._running:
            now = time.time() - self._t0
            self._update_players(players, now, dt)
            self._accumulate_heatmap(players)

            await self._emit_positions(players, now)
            if counter % int(self.tick_hz * 2) == 0:  # every ~2s
                await self._emit_insights(now)
            if counter % int(self.tick_hz * 5) == 0:  # every ~5s
                await self._emit_alerts(now)
                await self._emit_heatmap()
            if counter % int(self.tick_hz) == 0:  # every ~1s emit status
                await self._emit_status(players, counter)

            counter += 1
            if counter % int(self.tick_hz * 10) == 0:
                logger.debug("MockStream tick %s: emitted positions (players=%s)", counter, len(players))
            await asyncio.sleep(dt)

    def _init_players(self) -> List[PlayerTelemetry]:
        players: List[PlayerTelemetry] = []
        for i in range(22):
            team = "home" if i < 11 else "away"
            angle = (i % 11) / 11.0 * 2 * math.pi
            x = 0.5 + 0.3 * math.cos(angle)
            y = 0.5 + 0.3 * math.sin(angle) * (1 if team == "home" else -1)
            players.append(
                {
                    "player_id": i + 1,
                    "team": "home" if i < 11 else "away",
                    "x": max(0.0, min(1.0, x)),
                    "y": max(0.0, min(1.0, y)),
                    "speed": 0.0,
                    "timestamp": 0.0,
                }
            )
        return players

    def _update_players(self, players: List[PlayerTelemetry], t: float, dt: float) -> None:
        for p in players:
            # small orbital movement plus noise
            base_speed = 1.5 + 0.8 * math.sin(t * 0.5 + p["player_id"])
            dx = 0.02 * math.cos(t + p["player_id"] * 0.3) + random.uniform(-0.005, 0.005)
            dy = 0.02 * math.sin(t + p["player_id"] * 0.25) + random.uniform(-0.005, 0.005)
            p["x"] = max(0.0, min(1.0, p["x"] + dx))
            p["y"] = max(0.0, min(1.0, p["y"] + dy))
            p["speed"] = max(0.0, base_speed + random.uniform(-0.2, 0.2))
            p["timestamp"] = t

    async def _emit_positions(self, players: List[PlayerTelemetry], now: float) -> None:
        payload: PositionsPayload = {
            "type": "positions",
            "players": players,
        }
        await self.publisher.publish(RealtimePayloadType.positions, payload)

    async def _emit_insights(self, now: float) -> None:
        items = [
            {
                "agent": "performance",
                "title": "xG trending up",
                "detail": "Last 2 minutes xG +0.12 from central shots.",
                "confidence": 0.78,
                "timestamp": now,
            },
            {
                "agent": "tactical",
                "title": "4-2-3-1 shape",
                "detail": "Home team maintaining 4-2-3-1 in mid-block.",
                "confidence": 0.72,
                "timestamp": now,
            },
        ]
        payload: InsightsPayload = {"type": "insights", "items": items}
        await self.publisher.publish(RealtimePayloadType.insights, payload)

    async def _emit_alerts(self, now: float) -> None:
        items = [
            {"level": "warning", "message": "High press detected left flank.", "timestamp": now},
        ]
        payload: AlertsPayload = {"type": "alerts", "items": items}
        await self.publisher.publish(RealtimePayloadType.alerts, payload)

    def _accumulate_heatmap(self, players: List[PlayerTelemetry]) -> None:
        w, h = 24, 16
        for p in players:
            gx = min(w - 1, max(0, int(p["x"] * w)))
            gy = min(h - 1, max(0, int(p["y"] * h)))
            self._heat_grid[gy][gx] += 0.5
        # mild decay
        for y in range(h):
            for x in range(w):
                self._heat_grid[y][x] *= 0.995

    async def _emit_heatmap(self) -> None:
        cells = []
        for y, row in enumerate(self._heat_grid):
            for x, val in enumerate(row):
                cells.append({"x": x, "y": y, "intensity": float(val)})
        payload: HeatmapPayload = {"type": "heatmap", "grid_size": 24, "cells": cells}
        await self.publisher.publish(RealtimePayloadType.heatmap, payload)

    async def _emit_status(self, players: List[PlayerTelemetry], counter: int) -> None:
        payload: StatusPayload = {
            "stream_type": "mock",
            "source": "mock",
            "players_count": len(players),
            "agents_summary": "Performance, Tactical (mock insights every 2s)",
            "analytics_summary": "Heatmap from positions; possession/analytics engine not connected.",
            "message": f"Mock stream running — tick {counter}, {len(players)} players",
        }
        await self.publisher.publish(RealtimePayloadType.status, payload)

