from typing import Any, Dict, List
from .base import AnalystAgent


class PhysicalAnalyst(AnalystAgent):
    def analyze(self, frame_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        return [
            {
                "agent": "physical",
                "title": "High sprint volume",
                "detail": "3 sprints (>7 m/s) in last minute.",
                "confidence": 0.58,
            }
        ]

