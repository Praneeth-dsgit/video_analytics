from typing import Any, Dict, List
from .base import AnalystAgent


class TacticalAnalyst(AnalystAgent):
    def analyze(self, frame_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        return [
            {
                "agent": "tactical",
                "title": "Shape stable",
                "detail": "Team compactness holding in mid-third.",
                "confidence": 0.65,
            }
        ]

