import asyncio
import logging
import os
import time
from typing import Any, Dict, List, Optional, Tuple

try:
    import cv2  # type: ignore
except Exception:  # pragma: no cover
    cv2 = None

try:
    from ultralytics import YOLO  # type: ignore
except Exception:  # pragma: no cover
    YOLO = None

try:
    # pip install deep-sort-realtime
    from deep_sort_realtime.deepsort_tracker import DeepSort  # type: ignore
except Exception:  # pragma: no cover
    DeepSort = None

from ..schemas import (
    AlertsPayload,
    InsightsPayload,
    PlayerTelemetry,
    PositionsPayload,
    RealtimePayloadType,
    StatusPayload,
)
from .publisher import RealtimePublisher
from ..agents.performance import PerformanceAnalyst
from ..agents.tactical import TacticalAnalyst
from ..agents.opposition import OppositionAnalyst
from ..agents.physical import PhysicalAnalyst
from ..llm.client import LLMClient
from ..ocr.scoreboard import detect_team_labels_from_frame

logger = logging.getLogger("realtime_analyst.video_stream")

_AGENTS = [
    PerformanceAnalyst(),
    TacticalAnalyst(),
    OppositionAnalyst(),
    PhysicalAnalyst(),
]
_LLM_CLIENT = LLMClient()


class RealVideoStream:
    """
    Realtime video processing using YOLO detection and DeepSORT tracking.
    Includes latency optimizations:
    - frame sampling (process every Nth frame)
    - batched detection (accumulate K frames per inference when supported)
    - optional resize to target width
    """

    def __init__(self, publisher: RealtimePublisher) -> None:
        self.publisher = publisher
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._t0 = time.time()

        # Config via env
        self.source = os.getenv("VIDEO_SOURCE", "0")  # "0" webcam, or rtsp/url/file path
        # Safer defaults for "it works" visibility; tune via env for latency.
        self.sample_every_n = int(os.getenv("FRAME_SAMPLE_EVERY", "1"))  # process every Nth frame
        self.batch_size = int(os.getenv("DETECT_BATCH_SIZE", "1"))
        self.target_width = int(os.getenv("FRAME_TARGET_WIDTH", "960"))  # keep <= 960 for latency
        self.conf_threshold = float(os.getenv("DETECT_CONF_THRESH", "0.3"))
        self.iou_threshold = float(os.getenv("DETECT_IOU_THRESH", "0.45"))
        self.max_age = int(os.getenv("DEEPSORT_MAX_AGE", "30"))
        self.n_init = int(os.getenv("DEEPSORT_N_INIT", "3"))

        # Models (lazy)
        self._yolo: Any = None
        self._tracker: Any = None

    def _ensure_models(self) -> None:
        if self._yolo is None and YOLO is not None:
            model_name = os.getenv("YOLO_MODEL", "yolov8n.pt")
            logger.info("Loading YOLO model: %s", model_name)
            self._yolo = YOLO(model_name)
        if self._tracker is None and DeepSort is not None:
            logger.info("Initializing DeepSORT (max_age=%s, n_init=%s)", self.max_age, self.n_init)
            self._tracker = DeepSort(max_age=self.max_age, n_init=self.n_init)

    async def run(self) -> None:
        if self._running:
            return
        self._running = True
        logger.info("RealVideoStream started: source=%s", self.source)
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._running = False
        if self._task:
            await asyncio.sleep(0)

    async def _loop(self) -> None:
        if cv2 is None:
            logger.warning("OpenCV not available; RealVideoStream will not run")
            return
        cap = self._open_capture(self.source)
        if cap is None:
            logger.error("Failed to open video source: %s", self.source)
            return
        if hasattr(cap, "isOpened") and not cap.isOpened():
            logger.error("VideoCapture not opened for source: %s", self.source)
            await self._emit_status(0, 0)
            await self._emit_alerts([], 0, time.time() - self._t0)
            return
        logger.info("Video capture opened: %s", self.source)

        self._ensure_models()
        frame_idx = 0
        batch_frames: List[Tuple[int, Any, float, float]] = []  # (idx, frame_bgr, scale_x, scale_y)
        last_positions_ts = 0.0
        last_insights_frame = -9999
        last_alert_ts = 0.0
        consecutive_fail_reads = 0
        last_fail_report_ts = 0.0
        last_heartbeat_ts = 0.0
        last_status_ts = 0.0
        last_players_count = 0
        loop = asyncio.get_event_loop()
        last_video_time_sec = 0.0
        team_a_name: str | None = None
        team_b_name: str | None = None
        last_ocr_ts = 0.0

        def read_frame_with_time():
            r, f = cap.read()
            t = (cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0) if (r and f is not None) else 0.0
            return (r, f, t)

        try:
            while self._running:
                try:
                    # Run blocking read in thread so the event loop can accept WebSocket connections
                    ret, frame, video_time_sec = await loop.run_in_executor(None, read_frame_with_time)
                    last_video_time_sec = video_time_sec
                except Exception:
                    logger.exception("Exception while reading video frame")
                    ret, frame = False, None

                if not ret or frame is None:
                    consecutive_fail_reads += 1
                    now = time.time() - self._t0

                    # Periodically surface the failure to the dashboard
                    if now - last_fail_report_ts >= 1.0:
                        msg = (
                            f"No frames read from source for {consecutive_fail_reads} reads. "
                            f"Check codec/support or file integrity."
                        )
                        logger.warning(msg)
                        await self.publisher.publish(
                            RealtimePayloadType.status,
                            {
                                "stream_type": "video",
                                "source": self.source,
                                "frame_index": frame_idx,
                                "players_count": 0,
                                "video_time_sec": last_video_time_sec,
                                "agents_summary": "Waiting for frames…",
                                "analytics_summary": "No frames => no detections/tracks.",
                                "message": msg,
                            },
                        )
                        await self.publisher.publish(
                            RealtimePayloadType.alerts,
                            {
                                "type": "alerts",
                                "items": [{"level": "critical", "message": msg, "timestamp": now}],
                            },
                        )
                        last_fail_report_ts = now

                    # End of file: loop if source is a file path
                    if self.source and not self.source.isdigit() and os.path.isfile(self.source):
                        # Try reopening once in a while (don't spam reopen every 10ms)
                        if consecutive_fail_reads % 30 == 0:
                            logger.info("Attempting to reopen video after failed reads: %s", self.source)
                            try:
                                cap.release()
                            except Exception:
                                pass
                            cap = self._open_capture(self.source)
                    await asyncio.sleep(0.05)
                    continue

                consecutive_fail_reads = 0

                frame_idx += 1
                if frame_idx % self.sample_every_n != 0:
                    continue

                # Heartbeat (so the terminal/UI doesn't look "stuck")
                now_ts = time.time() - self._t0
                if now_ts - last_heartbeat_ts >= 2.0:
                    logger.info(
                        "Processing… frame=%s (sample=%s, batch=%s, last_players=%s)",
                        frame_idx,
                        self.sample_every_n,
                        self.batch_size,
                        last_players_count,
                    )
                    last_heartbeat_ts = now_ts

                # OCR scoreboard occasionally to detect team labels (best-effort)
                if now_ts - last_ocr_ts >= 5.0 and (team_a_name is None or team_b_name is None):
                    try:
                        labels = await loop.run_in_executor(None, lambda: detect_team_labels_from_frame(frame))
                        if labels:
                            team_a_name, team_b_name = labels[0], labels[1]
                            logger.info("OCR detected teams: %s vs %s", team_a_name, team_b_name)
                    except Exception:
                        logger.debug("OCR failed (non-fatal)")
                    last_ocr_ts = now_ts

                # Resize for latency
                h, w = frame.shape[:2]
                scale_x = 1.0
                scale_y = 1.0
                if w > self.target_width and self.target_width > 0:
                    scale = self.target_width / float(w)
                    nh = int(h * scale)
                    frame = cv2.resize(frame, (self.target_width, nh))
                    scale_x = scale
                    scale_y = scale

                batch_frames.append((frame_idx, frame, scale_x, scale_y))

                if len(batch_frames) >= self.batch_size:
                    # Run YOLO + DeepSORT in thread so the event loop stays responsive for WebSockets
                    batch_snapshot = list(batch_frames)
                    processed = await loop.run_in_executor(
                        None,
                        lambda: self._process_batch_sync(batch_snapshot),
                    )
                    now = time.time() - self._t0
                    for frame_idx_out, players in processed:
                        last_players_count = len(players)
                        if frame_idx_out % 90 == 0:
                            logger.debug("Frame %s: %s players tracked", frame_idx_out, len(players))
                        # throttle publish to ~20 Hz max
                        if now - last_positions_ts > 0.05:
                            await self._emit_positions(players, now)
                            await self._emit_status(frame_idx_out, len(players), last_video_time_sec, team_a_name, team_b_name)
                            last_positions_ts = now
                            last_status_ts = now
                        # Insights from agents every ~60 frames (~2s at 30fps sampled)
                        if frame_idx_out - last_insights_frame >= 60:
                            await self._emit_insights(players, frame_idx_out, now)
                            last_insights_frame = frame_idx_out
                        # Alerts every ~5s
                        if now - last_alert_ts >= 5.0:
                            await self._emit_alerts(players, frame_idx_out, now)
                            last_alert_ts = now
                    batch_frames = []
                else:
                    # Publish a "waiting" status once per second until we have a full batch,
                    # so the dashboard shows activity immediately.
                    now = time.time() - self._t0
                    if now - last_status_ts >= 1.0:
                        await self.publisher.publish(
                            RealtimePayloadType.status,
                            {
                                "stream_type": "video",
                                "source": self.source,
                                "frame_index": frame_idx,
                                "players_count": last_players_count,
                                "video_time_sec": last_video_time_sec,
                                "team_a_name": team_a_name or "",
                                "team_b_name": team_b_name or "",
                                "agents_summary": "Performance, Tactical, Opposition, Physical (every ~2s).",
                                "analytics_summary": "Reading frames… waiting for detection batch.",
                                "message": f"Reading frames (buffered {len(batch_frames)}/{self.batch_size})",
                            },
                        )
                        last_status_ts = now
        except Exception:
            logger.exception("RealVideoStream crashed unexpectedly")
        finally:
            if cap is not None:
                cap.release()
                logger.info("RealVideoStream loop ended; capture released")

    def _open_capture(self, src: str):
        if src.isdigit():
            return cv2.VideoCapture(int(src))
        return cv2.VideoCapture(src)

    def _process_batch_sync(
        self, batch_frames: List[Tuple[int, Any, float, float]]
    ) -> List[Tuple[int, List[PlayerTelemetry]]]:
        """Run detection + tracking synchronously for run_in_executor (keeps event loop free)."""
        if not batch_frames:
            return []
        detections_per_frame = self._detect_batch(batch_frames)
        result: List[Tuple[int, List[PlayerTelemetry]]] = []
        for (idx, frm, sx, sy), dets in zip(batch_frames, detections_per_frame):
            players = self._track_and_format(frm, dets, sx, sy)
            result.append((idx, players))
        return result

    def _detect_batch(self, frames: List[Tuple[int, Any, float, float]]) -> List[List[Tuple[float, float, float, float, float]]]:
        """
        Returns for each frame: list of detections as (x1, y1, x2, y2, conf)
        """
        if self._yolo is None:
            # No detector -> no detections
            return [[] for _ in frames]
        imgs = [f[1] for f in frames]
        # Ultralytics YOLO supports list inputs for batching
        results = self._yolo(imgs, conf=self.conf_threshold, iou=self.iou_threshold, verbose=False)
        batched = []
        for r in results:
            dets: List[Tuple[float, float, float, float, float]] = []
            if getattr(r, "boxes", None) is not None:
                for b in r.boxes:
                    # b.xyxy, b.conf, b.cls
                    x1, y1, x2, y2 = [float(v) for v in b.xyxy[0].tolist()]
                    conf = float(b.conf[0].item()) if hasattr(b, "conf") else 0.0
                    # Optionally filter classes: keep person=0
                    cls = int(b.cls[0].item()) if hasattr(b, "cls") else -1
                    if cls == 0 and conf >= self.conf_threshold:
                        dets.append((x1, y1, x2, y2, conf))
            batched.append(dets)
        return batched

    def _track_and_format(
        self, frame_bgr: Any, detections: List[Tuple[float, float, float, float, float]], sx: float, sy: float
    ) -> List[PlayerTelemetry]:
        h, w = frame_bgr.shape[:2]
        norm = lambda x, y: (max(0.0, min(1.0, x / float(w))), max(0.0, min(1.0, y / float(h))))
        tracks_out: List[Dict[str, Any]] = []

        if self._tracker is None:
            # No tracker: synthesize IDs from bbox positions as a placeholder
            t: List[PlayerTelemetry] = []
            for i, (x1, y1, x2, y2, conf) in enumerate(detections):
                cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
                nx, ny = norm(cx, cy)
                pid = i + 1
                team = "home" if pid % 2 == 0 else "away"
                t.append({"player_id": pid, "team": team, "x": nx, "y": ny, "speed": 0.0, "timestamp": time.time() - self._t0})
            return t

        # deep-sort-realtime expects detections as:
        #   [ ([x1, y1, x2, y2], confidence, class_name), ... ]
        # If we pass a flat list of floats, the tracker asserts len(det[0])==4 and crashes.
        ds_in = [([x1, y1, x2, y2], conf, "player") for (x1, y1, x2, y2, conf) in detections]
        tracks = self._tracker.update_tracks(ds_in, frame=frame_bgr) if ds_in else self._tracker.update_tracks([], frame=frame_bgr)

        players: List[PlayerTelemetry] = []
        for trk in tracks:
            if not trk.is_confirmed():
                continue
            tid = int(trk.track_id)
            ltrb = trk.to_ltrb()  # left, top, right, bottom
            x1, y1, x2, y2 = ltrb
            cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            nx, ny = norm(cx, cy)
            team = "home" if (tid % 2 == 0) else "away"
            # Speed estimation: simple placeholder using bbox size (pixel heuristic)
            # Real implementation: maintain per-id kinematic state across frames
            approx_speed = 0.0
            players.append({"player_id": tid, "team": team, "x": nx, "y": ny, "speed": approx_speed, "timestamp": time.time() - self._t0})

        return players

    async def _emit_positions(self, players: List[PlayerTelemetry], now: float) -> None:
        payload: PositionsPayload = {"type": "positions", "players": players}
        await self.publisher.publish(RealtimePayloadType.positions, payload)

    async def _emit_status(
        self,
        frame_index: int,
        players_count: int,
        video_time_sec: float = 0.0,
        team_a_name: str | None = None,
        team_b_name: str | None = None,
    ) -> None:
        payload: StatusPayload = {
            "stream_type": "video",
            "source": self.source,
            "frame_index": frame_index,
            "players_count": players_count,
            "video_time_sec": video_time_sec,
            "team_a_name": team_a_name or "",
            "team_b_name": team_b_name or "",
            "agents_summary": "Performance, Tactical, Opposition, Physical (every ~2s).",
            "analytics_summary": "Positions + DeepSORT; analytics engine not connected.",
            "message": f"Frame {frame_index}, {players_count} players tracked",
        }
        await self.publisher.publish(RealtimePayloadType.status, payload)

    async def _emit_insights(self, players: List[PlayerTelemetry], frame_index: int, now: float) -> None:
        frame_data: Dict[str, Any] = {
            "players": [
                {"player_id": p["player_id"], "team": p["team"], "x": p["x"], "y": p["y"], "speed": p["speed"]}
                for p in players
            ],
            "frame_index": frame_index,
        }
        items: List[Dict[str, Any]] = []

        if _LLM_CLIENT.available:
            try:
                loop = asyncio.get_event_loop()
                llm_items = await loop.run_in_executor(
                    None,
                    lambda: _LLM_CLIENT.generate_insights(frame_data),
                )
                if llm_items:
                    for o in llm_items:
                        o["timestamp"] = now
                        items.append(o)
                    logger.debug("LLM returned %s insights", len(items))
            except Exception as e:
                logger.warning("LLM insight generation failed: %s", e)

        if not items:
            for agent in _AGENTS:
                try:
                    out = agent.analyze(frame_data)
                    for o in out:
                        o["timestamp"] = now
                        items.append(o)
                except Exception as e:
                    logger.debug("Agent %s error: %s", type(agent).__name__, e)
        if not items:
            items = [
                {"agent": "performance", "title": "Processing", "detail": "Analyzing frame.", "confidence": 0.5, "timestamp": now},
            ]
        payload: InsightsPayload = {"type": "insights", "items": items}
        await self.publisher.publish(RealtimePayloadType.insights, payload)

    async def _emit_alerts(self, players: List[PlayerTelemetry], frame_index: int, now: float) -> None:
        n = len(players)
        level = "info" if n < 15 else "warning" if n < 22 else "info"
        message = f"Tracking {n} players at frame {frame_index}."
        payload: AlertsPayload = {"type": "alerts", "items": [{"level": level, "message": message, "timestamp": now}]}
        await self.publisher.publish(RealtimePayloadType.alerts, payload)

