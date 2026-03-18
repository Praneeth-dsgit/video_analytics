from __future__ import annotations

import asyncio
import json
import threading
from typing import Any, Dict, Set

import websockets


class AnalyticsWebSocketServer:
    """
    Minimal WebSocket server that broadcasts analytics dictionaries
    as JSON to all connected clients.
    """

    def __init__(self, host: str = "0.0.0.0", port: int = 8765):
        self.host = host
        self.port = port
        self._clients: Set[websockets.WebSocketServerProtocol] = set()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._server: websockets.server.Serve | None = None
        self._thread: threading.Thread | None = None

    async def _handler(self, websocket, path):
        self._clients.add(websocket)
        try:
            async for _ in websocket:
                # This is a one-way stream; ignore client messages for now.
                pass
        finally:
            self._clients.remove(websocket)

    async def _start(self):
        self._server = await websockets.serve(self._handler, self.host, self.port)
        await self._server.wait_closed()

    def start_in_background(self):
        if self._thread is not None:
            return

        def run():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._loop.run_until_complete(self._start())

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()

    def stop(self):
        if self._loop and self._server:
            self._loop.call_soon_threadsafe(self._server.ws_server.close)

    def broadcast(self, analytics: Dict[str, Any]):
        """
        Schedule sending analytics to all clients.
        This can be called from any thread.
        """
        if not self._loop or not self._clients:
            return

        msg = json.dumps(analytics, default=float)

        async def _send_all():
            coros = [client.send(msg) for client in list(self._clients)]
            if coros:
                await asyncio.gather(*coros, return_exceptions=True)

        asyncio.run_coroutine_threadsafe(_send_all(), self._loop)

