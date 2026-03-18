from abc import ABC, abstractmethod
from typing import Any, Dict, List


class AnalystAgent(ABC):
    @abstractmethod
    def analyze(self, frame_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        ...

