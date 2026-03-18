from typing import Any, Dict, List
from .base import AnalystAgent


class OppositionAnalyst(AnalystAgent):
    def analyze(self, frame_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        return [
            {
                "agent": "opposition",
                "title": "Right channel vulnerable",
                "detail": "Space repeatedly opening behind RB.",
                "confidence": 0.62,
            }
        ]

