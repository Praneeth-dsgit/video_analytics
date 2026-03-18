<<<<<<< HEAD
# Football Analytics - Real-time Computer Vision Pipeline

This project implements a **real-time football analytics system** using computer vision and deep learning. It ingests a live or recorded video feed of a football match, performs detection and tracking, computes player and ball analytics, and streams results to a **real-time dashboard**.

## Project Structure

```text
football-analytics/
├── detection/          # YOLOv8 detection module
├── tracking/           # ByteTrack-style tracker (IoU-based demo)
├── analytics/          # Speed, distance, possession, heatmap
├── streaming/          # WebSocket analytics streaming
├── dashboard/          # React + Tailwind web UI (streamlit_app.py optional)
├── main.py             # Pipeline orchestration
└── requirements.txt    # Python dependencies
```

## Features

- **Video input**: RTSP stream, webcam, or video file via OpenCV.
- **Object detection**: YOLOv8 (Ultralytics) to detect players and the ball.
- **Tracking**: Simple IoU-based multi-object tracker with persistent IDs, swappable for BYTETrack/DeepSORT.
- **Analytics**:
  - Player positions
  - Player speed (m/s)
  - Distance covered per player (m)
  - Ball possession (closest player)
  - Team possession percentage
  - Player movement heatmaps (field-space histogram)
- **Streaming**: Analytics dictionaries are streamed over WebSockets.
- **Dashboard**: React + Tailwind web app connects via WebSocket and shows possession, player metrics, and heatmap.
## Installation

1. Create and activate a Python 3.9+ virtual environment (recommended).

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Ensure you have a YOLOv8 model:

- By default, the code uses `yolov8n.pt` from Ultralytics.
- The first run will download the model automatically if you pass the name.
- For custom, football-specific models, pass your `.pt` path via `--model`.

## Running the System

### 1. Start the analytics pipeline

From the project root:

```bash
python main.py --source path/to/football_video.mp4 --display --device cuda
```

Arguments:

- `--source`: 
  - Webcam: `--source 0`
  - RTSP: `--source rtsp://user:pass@ip:port/path`
  - File: `--source path/to/video.mp4`
- `--model`: YOLOv8 model path or name (default: `yolov8n.pt`).
- `--device`: `cuda`, `cpu`, `mps`, etc.
- `--display`: Show an OpenCV window with annotated video.
- `--ws-port`: Port for streaming (default: `8765`).
- `--stream`: `sse` (HTTP, default) or `ws` (WebSocket).
- `--use-llm`: Use an LLM to infer possession and goals from the scene (instead of hardcoded rules). Requires `openai` and either `OPENAI_API_KEY` or a local Ollama (`OPENAI_BASE_URL=http://localhost:11434/v1`).
- `--llm-interval` **N**: Call the LLM every N frames when `--use-llm` (default 30).
- `--analyzer`: `yolo` (default) = YOLO detection + tracking + optional LLM; `vision` = **vision LLM only** (no YOLO): frames are sent directly to a vision-capable model (e.g. gpt-4o-mini) for possession, goals, and coach/organizer/fan/club insights. No player tracking or heatmap.

**Vision-only mode (`--analyzer vision`):** Skips YOLO and tracking entirely. Every N frames (see `--llm-interval`) the current frame is sent to a vision LLM; the model returns possession, goal detection, and the same Live insights (coach/organizer/fan/club). Requires a vision-capable API (e.g. OpenAI gpt-4o-mini). Lighter on GPU, but no per-player metrics or heatmap.

**LLM analytics (optional):** With `--use-llm`, the pipeline sends a structured scene description (player positions, ball, score, time) to an LLM and uses its JSON output for possession and goal detection. Set `OPENAI_API_KEY` for OpenAI, or run [Ollama](https://ollama.ai) and set `OPENAI_BASE_URL=http://localhost:11434/v1` and `LLM_ANALYTICS_MODEL=llama2` (or another model).

### 2. Start the web dashboard (React + Tailwind)

In a separate terminal, from the project root:

```bash
cd dashboard/web
npm install
npm run dev
```

Open http://localhost:5173 in your browser. Use stream URL **`http://localhost:8765/stream`** (SSE, default) or **`ws://localhost:8765`** (WebSocket if you run with `--stream ws`), then click **Connect**. The dashboard shows:

- **Match overview**: Team A / Team B possession %, current ball possessor
- **Player metrics**: Speed and distance per player by team
- **Tactical view**: Player movement heatmap

(Optional: the previous Streamlit dashboard is still available as `streamlit run dashboard/streamlit_app.py`.)

## Notes and Extensions

- **Tracker**: `ByteTracker` is currently a simple IoU-based tracker with a `ByteTrack`-style API to keep the implementation lightweight. You can integrate a full BYTETrack or DeepSORT implementation here without changing the rest of the pipeline.
- **Team assignment**: For demo purposes, teams are assigned by even/odd player IDs. In a production system, replace `_assign_team` in `analytics/engine.py` with a jersey-color classifier or manual mapping.
- **Camera model**: The mapping from pixels to field coordinates is a simple linear scaling designed for approximate metrics. For accurate distances and speeds, you should calibrate the camera and use a homography.
- **Pass detection**: The analytics engine exposes the current ball possessor; you can extend this by tracking transitions of possession over time to infer passes.

## Example Usage

**Run on a video file and stream analytics:**

```bash
python main.py --source video.mp4 --display --device cpu
```

In another terminal, start the React dashboard:

```bash
cd dashboard/web && npm install && npm run dev
```

Open http://localhost:5173, connect to `http://localhost:8765/stream`, and watch analytics update in real time.

---

## Realtime Football Analyst (FastAPI + WebSocket)

An alternative realtime path is provided under `backend/` with a WebSocket server streaming mock data suitable for rapid UI development and agent integration.

### Quickstart (Backend)
1. `cd backend`
2. `pip install -r requirements.txt`
3. `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`
   - Health: `http://localhost:8000/health`
   - WebSocket: `ws://localhost:8000/ws`

The server emits:
- positions (10 Hz), insights (~2s), alerts (~5s), heatmap (~5s)

To enable OpenAI LLM insights, set `OPENAI_API_KEY`.

### Frontend wiring
- Wrap your page with `RealtimeProvider` (`dashboard/web/src/context/RealtimeContext.tsx`)
- Drop in components:
  - `dashboard/web/src/components/PitchMap.tsx`
  - `dashboard/web/src/components/InsightsPanel.tsx`
  - `dashboard/web/src/components/AlertsPanel.tsx`
  - `dashboard/web/src/components/Heatmap.tsx`
  - Or use `dashboard/web/src/components/Dashboard.tsx`

Optional: set `VITE_WS_URL=ws://localhost:8000/ws` for custom URLs.

=======
# video_analytics
>>>>>>> 9519879ca2dd878bcf94240c7ed0ad190e245f03
