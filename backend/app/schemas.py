from typing import List, Literal, Optional, TypedDict
from dataclasses import dataclass
from enum import Enum
from datetime import datetime


class RealtimePayloadType(str, Enum):
    positions = "positions"
    insights = "insights"
    alerts = "alerts"
    heatmap = "heatmap"
    status = "status"


class StatusPayload(TypedDict, total=False):
    stream_type: Literal["mock", "video"]
    source: str
    frame_index: int
    players_count: int
    video_time_sec: float  # current position in video (seconds), for syncing with actual playback
    team_a_name: str
    team_b_name: str
    agents_summary: str
    analytics_summary: str
    message: str


class PlayerTelemetry(TypedDict):
    player_id: int
    team: Literal["home", "away"]
    x: float  # 0..1 normalized pitch x
    y: float  # 0..1 normalized pitch y
    speed: float  # m/s
    timestamp: float


class PositionsPayload(TypedDict):
    type: Literal["positions"]
    players: List[PlayerTelemetry]


class InsightItem(TypedDict):
    agent: Literal["performance", "tactical", "opposition", "physical"]
    title: str
    detail: str
    confidence: float
    timestamp: float


class InsightsPayload(TypedDict):
    type: Literal["insights"]
    items: List[InsightItem]


class AlertItem(TypedDict):
    level: Literal["info", "warning", "critical"]
    message: str
    timestamp: float


class AlertsPayload(TypedDict):
    type: Literal["alerts"]
    items: List[AlertItem]


class HeatmapCell(TypedDict):
    x: int
    y: int
    intensity: float


class HeatmapPayload(TypedDict):
    type: Literal["heatmap"]
    grid_size: int
    cells: List[HeatmapCell]


class RealtimeEnvelope(TypedDict):
    channel: Literal["realtime"]
    payload_type: RealtimePayloadType
    payload: PositionsPayload | InsightsPayload | AlertsPayload | HeatmapPayload | StatusPayload
    produced_at: float

