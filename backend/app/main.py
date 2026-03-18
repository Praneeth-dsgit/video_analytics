from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import asyncio
import logging
import os
from pathlib import Path
from typing import Dict, Any, Set
from .schemas import RealtimeEnvelope, RealtimePayloadType
from .pipeline.mock_stream import MockStream
from .pipeline.video_stream import RealVideoStream
from .pipeline.publisher import RealtimePublisher

# -----------------------------------------------------------------------------
# Analytics: The project's analytics package (analytics/engine.py) is used by
# the root pipeline (main.py on port 8765), not by this FastAPI app. This app
# uses its own pipeline (RealVideoStream or MockStream) and publishes positions,
# insights, alerts, heatmap in its own format. To use possession/distance/heatmap
# from AnalyticsEngine here, you would need to call engine.update() from
# RealVideoStream with tracks + frame and publish the engine's output.
# -----------------------------------------------------------------------------

logging.basicConfig(
    level=logging.DEBUG if os.getenv("DEBUG") else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("realtime_analyst")

# Project root: backend/app/main.py -> app -> backend -> project root
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_VIDEO_DIR = _PROJECT_ROOT / "video"
_VIDEO_EXTENSIONS = (".mp4", ".avi", ".mkv", ".mov", ".webm")


def _get_default_video_source() -> str | None:
    """First video file in project's video folder, or None."""
    if not _VIDEO_DIR.is_dir():
        return None
    for ext in _VIDEO_EXTENSIONS:
        for path in sorted(_VIDEO_DIR.glob(f"*{ext}")):
            if path.is_file():
                return str(path)
    return None

app = FastAPI(title="Realtime Football Analyst")

# CORS for local dev (React Vite dev server usually 5173)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Simple connection manager
class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info("WebSocket client connected; total connections=%s", len(self.active_connections))

    def disconnect(self, websocket: WebSocket) -> None:
        self.active_connections.discard(websocket)
        logger.info("WebSocket client disconnected; total connections=%s", len(self.active_connections))

    async def broadcast(self, message: Dict[str, Any]) -> None:
        to_remove = []
        n = len(self.active_connections)
        for ws in list(self.active_connections):
            try:
                await ws.send_json(message)
            except Exception as e:
                logger.debug("Broadcast failed for one client: %s", e)
                to_remove.append(ws)
        for ws in to_remove:
            self.disconnect(ws)
        if n and message.get("payload_type"):
            logger.debug("Broadcast %s to %s client(s)", message.get("payload_type"), n)


manager = ConnectionManager()
publisher = RealtimePublisher(broadcast_callable=manager.broadcast)
mock_stream = MockStream(publisher=publisher)
real_stream = RealVideoStream(publisher=publisher)


@app.get("/health")
async def health() -> JSONResponse:
    logger.debug("Health check")
    return JSONResponse({"status": "ok"})


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.debug("WebSocket closed by client")


@app.on_event("startup")
async def on_startup() -> None:
    video_source = os.getenv("VIDEO_SOURCE") or _get_default_video_source()
    if video_source:
        real_stream.source = video_source
        logger.info("Starting real video stream: source=%s", video_source)
        asyncio.create_task(real_stream.run())
    else:
        logger.info("No video source (VIDEO_SOURCE or video/ folder); starting mock stream")
        asyncio.create_task(mock_stream.run())


@app.on_event("shutdown")
async def on_shutdown() -> None:
    logger.info("Shutting down: stopping streams")
    await mock_stream.stop()
    await real_stream.stop()

