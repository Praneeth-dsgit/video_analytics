"""
Server-Sent Events (SSE) server for streaming analytics over HTTP.
Use http://localhost:8765/stream in the dashboard instead of ws://.
"""

from __future__ import annotations

import json
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Set


class SSEHandler(BaseHTTPRequestHandler):
    """Handles GET /stream with Server-Sent Events."""

    def log_message(self, format, *args):
        pass  # quiet by default

    def do_GET(self):
        if self.path != "/stream" and self.path != "/stream/":
            self.send_error(404, "Not found")
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

        client_queue: queue.Queue = queue.Queue(maxsize=1)
        self.server._sse_queues.add(client_queue)

        try:
            while True:
                msg = client_queue.get()
                if msg is None:
                    break
                try:
                    self.wfile.write(f"data: {msg}\n\n".encode())
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    break
        finally:
            self.server._sse_queues.discard(client_queue)


class AnalyticsSSEServer:
    """
    HTTP server that streams analytics via Server-Sent Events at GET /stream.
    Use http://localhost:PORT/stream in the dashboard (no WebSocket).
    """

    def __init__(self, host: str = "0.0.0.0", port: int = 8765):
        self.host = host
        self.port = port
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def start_in_background(self):
        if self._thread is not None:
            return

        def run():
            self._server = ThreadingHTTPServer((self.host, self.port), SSEHandler)
            self._server._sse_queues: Set[queue.Queue] = set()
            self._server.serve_forever()

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        print(f"[INFO] SSE server at http://{self.host}:{self.port}/stream")

    def stop(self):
        if self._server:
            self._server.shutdown()
            self._server = None
        self._thread = None

    def broadcast(self, analytics: Dict[str, Any]):
        """Send analytics to all connected SSE clients. Safe to call from any thread."""
        if not self._server or not getattr(self._server, "_sse_queues", None):
            return
        msg = json.dumps(analytics, default=float)
        for q in list(self._server._sse_queues):
            try:
                q.put_nowait(msg)
            except queue.Full:
                try:
                    q.get_nowait()
                    q.put_nowait(msg)
                except (queue.Empty, queue.Full):
                    pass
            except Exception:
                pass
