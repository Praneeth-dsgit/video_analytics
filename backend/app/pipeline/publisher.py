import logging
import time
from typing import Any, Awaitable, Callable, Dict

from ..schemas import RealtimeEnvelope, RealtimePayloadType

logger = logging.getLogger("realtime_analyst.publisher")


class RealtimePublisher:
    def __init__(self, broadcast_callable: Callable[[Dict[str, Any]], Awaitable[None]]) -> None:
        self.broadcast_callable = broadcast_callable

    async def publish(self, payload_type: RealtimePayloadType, payload: Dict[str, Any]) -> None:
        envelope: RealtimeEnvelope = {
            "channel": "realtime",
            "payload_type": payload_type,
            "payload": payload,
            "produced_at": time.time(),
        }
        logger.debug("Publishing payload_type=%s", payload_type)
        await self.broadcast_callable(envelope)

