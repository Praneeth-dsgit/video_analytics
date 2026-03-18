Realtime AI Football Analyst - Quickstart
=========================================

Backend (FastAPI + WebSocket)
-----------------------------
Prereqs: Python 3.10+

1) Install deps:
   - cd backend
   - pip install -r requirements.txt

2) Run server:
   - PowerShell: .\run_server.ps1
   - Or: python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

Health: http://localhost:8000/health
WebSocket: ws://localhost:8000/ws

Notes:
- Mock stream is enabled on startup and emits:
  - positions (10 Hz), insights (~2s), alerts (~5s), heatmap (~5s)
- To enable OpenAI, set OPENAI_API_KEY and ensure the openai package is installed.

Real Video + DeepSORT (optional)
--------------------------------
To run real detection + tracking (YOLO + DeepSORT), set environment variables before starting:

Windows PowerShell example:

```powershell
$env:VIDEO_SOURCE="0"              # "0" for webcam, or file path / RTSP URL
$env:YOLO_MODEL="yolov8n.pt"       # default
$env:FRAME_SAMPLE_EVERY="2"        # process every Nth frame (latency control)
$env:DETECT_BATCH_SIZE="4"         # batch N frames per YOLO call
$env:FRAME_TARGET_WIDTH="960"      # resize width for faster inference
$env:DETECT_CONF_THRESH="0.3"
$env:DETECT_IOU_THRESH="0.45"
$env:DEEPSORT_MAX_AGE="30"
$env:DEEPSORT_N_INIT="3"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Dependencies required:
- `opencv-python`, `ultralytics`, `deep-sort-realtime` (already in `backend/requirements.txt`)

Frontend (React)
----------------
1) Ensure your React dev server is running (e.g., Vite at http://localhost:5173)
2) Wrap your app/page with RealtimeProvider:

   import { RealtimeProvider } from "./src/context/RealtimeContext";

   export function App() {
     return (
       <RealtimeProvider>
         {/* your routes / components */}
       </RealtimeProvider>
     );
   }

3) Use components:
   - src/components/PitchMap.tsx
   - src/components/InsightsPanel.tsx
   - src/components/AlertsPanel.tsx
   - Or use src/components/Dashboard.tsx for a composed view.

4) Configure WebSocket URL (optional):
   - Create .env and set VITE_WS_URL=ws://localhost:8000/ws

Analytics (project root) vs this backend
----------------------------------------
The **analytics** package (`analytics/engine.py` – possession %, distance, heatmap, goals) is used by the **root pipeline** (`python main.py` on port 8765), **not** by this FastAPI backend. This backend uses its own pipeline (RealVideoStream or MockStream) and publishes positions/insights/alerts/heatmap in its own WebSocket format. To get possession and full heatmap from the analytics engine here, you would need to call `AnalyticsEngine.update()` from RealVideoStream and publish the engine output.

Logging
-------
- Default: INFO. Set `DEBUG=1` for verbose (DEBUG) logs.
- Logs include: WebSocket connect/disconnect, stream start/stop, video open/loop, publish types, and (at DEBUG) frame progress and broadcast counts.

