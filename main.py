import argparse
import time
from pathlib import Path

# Load .env so OPENAI_API_KEY etc. are available (e.g. for LLM analytics)
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass  # python-dotenv not installed; rely on system env

import cv2

from detection.yolo_detector import YoloV8Detector
from tracking.byte_tracker import ByteTracker
from analytics.engine import AnalyticsEngine
from analytics.llm_analytics import query_vision_llm_for_analytics
from streaming.sse_server import AnalyticsSSEServer
from streaming.websocket_server import AnalyticsWebSocketServer


def parse_args():
    parser = argparse.ArgumentParser(description="Real-time football analytics pipeline")
    parser.add_argument(
        "--source",
        type=str,
        default="0",
        help="Video source: RTSP/HTTP URL, video file path, or webcam index (default: 0)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="yolov8n.pt",
        help="Path or name of YOLOv8 model (Ultralytics format)",
    )
    parser.add_argument(
        "--ws-port",
        type=int,
        default=8765,
        help="Port for analytics streaming (SSE or WebSocket)",
    )
    parser.add_argument(
        "--stream",
        type=str,
        choices=("sse", "ws"),
        default="sse",
        help="Streaming method: sse (HTTP, default) or ws (WebSocket)",
    )
    parser.add_argument(
        "--display",
        action="store_true",
        help="Show local OpenCV window with annotated frames",
    )
    parser.add_argument(
        "--device",
        type=str,
        default="cuda",
        help="Computation device for YOLOv8 (cuda, cpu, mps, etc.)",
    )
    parser.add_argument(
        "--use-llm",
        action="store_true",
        help="Use LLM for possession and goal inference (set OPENAI_API_KEY or OPENAI_BASE_URL for Ollama)",
    )
    parser.add_argument(
        "--llm-interval",
        type=int,
        default=30,
        metavar="N",
        help="Call LLM every N frames when --use-llm (default 30)",
    )
    parser.add_argument(
        "--analyzer",
        type=str,
        choices=("yolo", "vision"),
        default="yolo",
        help="Analyzer: yolo = YOLO + tracking + optional LLM; vision = vision LLM only on frames (no YOLO)",
    )
    return parser.parse_args()


def resolve_video_path(source: str) -> str:
    """Resolve video path so 'video.mp4' works when file is at video.mp4/video.mp4."""
    if source.isdigit() or source.startswith(("rtsp://", "http://", "https://")):
        return source
    path = Path(source).resolve()
    if path.is_file():
        return str(path)
    if path.is_dir():
        # e.g. video.mp4 folder containing video.mp4 file
        same_name = path / path.name
        if same_name.is_file():
            return str(same_name)
    # Try cwd-relative
    cwd_file = Path.cwd() / source
    if cwd_file.is_file():
        return str(cwd_file.resolve())
    return source


def open_video_capture(source: str):
    if source.isdigit():
        cap = cv2.VideoCapture(int(source))
    else:
        resolved = resolve_video_path(source)
        cap = cv2.VideoCapture(resolved)
    if not cap.isOpened():
        raise RuntimeError(
            f"Failed to open video source: {source}\n"
            "Check that the path exists (e.g. video.mp4 or video.mp4\\video.mp4) and is a valid video file."
        )
    return cap


def _video_time_sec(cap):
    pos_msec = cap.get(cv2.CAP_PROP_POS_MSEC)
    pos_frames = cap.get(cv2.CAP_PROP_POS_FRAMES)
    fps_vid = cap.get(cv2.CAP_PROP_FPS) or 30.0
    if pos_msec is not None and pos_msec >= 0:
        video_time_sec = pos_msec / 1000.0
        if pos_frames is not None and pos_frames >= 0 and fps_vid > 0 and pos_frames > 30 and video_time_sec < 0.5:
            video_time_sec = pos_frames / fps_vid
        return video_time_sec
    if pos_frames is not None and pos_frames >= 0 and fps_vid > 0:
        return pos_frames / fps_vid
    return None


def run_vision_analyzer(cap, stream_server, args):
    """Run pipeline using only vision LLM on sampled frames (no YOLO/tracking)."""
    frame_index = 0
    goals_white = 0
    goals_black = 0
    goal_events = []
    goal_cooldown_until_frame = -1
    last_analytics = None
    team_a_display_name = None
    team_b_display_name = None
    interval = max(1, args.llm_interval)
    fps_smoothing = 0.9
    fps = 0.0
    prev_time = time.time()

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[INFO] End of stream or failed to read frame.")
            break
        now = time.time()
        dt = now - prev_time
        prev_time = now
        if dt > 0:
            fps = fps_smoothing * fps + (1 - fps_smoothing) * (1.0 / dt)

        video_time_sec = _video_time_sec(cap) or 0.0

        if frame_index % interval == 0:
            result = query_vision_llm_for_analytics(
                frame,
                video_time_sec,
                goals_white,
                goals_black,
            )
            if result:
                if result.get("team_a_name"):
                    team_a_display_name = str(result["team_a_name"]).strip()
                if result.get("team_b_name"):
                    team_b_display_name = str(result["team_b_name"]).strip()

                if result.get("goal_detected") is True and frame_index > goal_cooldown_until_frame:
                    scorer_team_raw = (result.get("scorer_team") or "").strip().lower()
                    scorer_team = None
                    if scorer_team_raw == "team_a":
                        scorer_team = "white"
                        goals_white += 1
                    elif scorer_team_raw == "team_b":
                        scorer_team = "black"
                        goals_black += 1
                    if scorer_team:
                        goal_events.append({
                            "time_sec": round(video_time_sec, 1),
                            "team": scorer_team,
                            "player_id": 0,
                            "scorer_display_id": result.get("scorer_player_description"),
                        })
                        goal_cooldown_until_frame = frame_index + 90

                pos_raw = (result.get("possession") or "").strip().lower()
                team_possession = {"white": 50.0, "black": 50.0}
                if pos_raw == "team_a":
                    team_possession = {"white": 100.0, "black": 0.0}
                elif pos_raw == "team_b":
                    team_possession = {"white": 0.0, "black": 100.0}

                last_analytics = {
                    "frame_index": frame_index,
                    "players": {},
                    "ball_position_px": None,
                    "current_possession_player_id": None,
                    "current_possession_display_id": result.get("possession_player_description"),
                    "team_possession": team_possession,
                    "goals_white": goals_white,
                    "goals_black": goals_black,
                    "goal_events": list(goal_events),
                    "llm_comment": result.get("comment"),
                    "llm_insights": {
                        "coach": result.get("coach"),
                        "organizer": result.get("organizer"),
                        "fan": result.get("fan"),
                        "club": result.get("club"),
                    },
                    "llm_enabled": True,
                    "heatmap": [],
                }
                if team_a_display_name:
                    last_analytics["team_a_display_name"] = team_a_display_name
                if team_b_display_name:
                    last_analytics["team_b_display_name"] = team_b_display_name

        if last_analytics is not None:
            last_analytics["frame_index"] = frame_index
            last_analytics["goals_white"] = goals_white
            last_analytics["goals_black"] = goals_black
            last_analytics["goal_events"] = list(goal_events)
            if team_a_display_name:
                last_analytics["team_a_display_name"] = team_a_display_name
            if team_b_display_name:
                last_analytics["team_b_display_name"] = team_b_display_name
            stream_server.broadcast(last_analytics)

        if args.display:
            cv2.imshow("Football Analytics (vision)", frame)
            if cv2.waitKey(1) & 0xFF == 27:
                break
        if int(time.time()) % 5 == 0 and frame_index % 30 == 0:
            print(f"[INFO] Vision analyzer frame {frame_index}, FPS: {fps:.1f}")

        frame_index += 1


def main():
    args = parse_args()

    project_root = Path(__file__).resolve().parent
    print(f"[INFO] Project root: {project_root}")

    use_vision_only = args.analyzer == "vision"

    if use_vision_only:
        print("[INFO] Analyzer: vision-only (no YOLO). Frames sent to vision LLM. Set OPENAI_API_KEY.")
    else:
        detector = YoloV8Detector(model_path=args.model, device=args.device)
        tracker = ByteTracker()
        analytics_engine = AnalyticsEngine(
            pitch_size_m=(105.0, 68.0),
            use_llm=args.use_llm,
            llm_interval_frames=args.llm_interval,
        )
        if args.use_llm:
            print("[INFO] LLM analytics enabled (--use-llm). Set OPENAI_API_KEY or OPENAI_BASE_URL for Ollama.")

    if args.stream == "sse":
        stream_server = AnalyticsSSEServer(host="0.0.0.0", port=args.ws_port)
    else:
        stream_server = AnalyticsWebSocketServer(host="0.0.0.0", port=args.ws_port)
    stream_server.start_in_background()

    cap = open_video_capture(args.source)

    try:
        if use_vision_only:
            run_vision_analyzer(cap, stream_server, args)
        else:
            fps_smoothing = 0.9
            fps = 0.0
            prev_time = time.time()
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("[INFO] End of stream or failed to read frame.")
                    break
                now = time.time()
                dt = now - prev_time
                prev_time = now
                video_time_sec = _video_time_sec(cap)
                detections = detector.detect(frame)
                tracks = tracker.update(detections, frame.shape)
                analytics = analytics_engine.update(
                    tracks, dt, frame=frame, frame_shape=frame.shape, video_time_sec=video_time_sec
                )
                stream_server.broadcast(analytics)
                if args.display:
                    annotated = detector.draw_detections(frame.copy(), tracks, analytics)
                    cv2.imshow("Football Analytics", annotated)
                    if cv2.waitKey(1) & 0xFF == 27:
                        break
                if dt > 0:
                    fps = fps_smoothing * fps + (1 - fps_smoothing) * (1.0 / dt)
                if int(time.time()) % 2 == 0:
                    print(f"[INFO] Approx FPS: {fps:.1f}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        stream_server.stop()


if __name__ == "__main__":
    main()

