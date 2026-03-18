import json
import os
import re
from typing import Any, Dict, List

try:
    from openai import OpenAI  # type: ignore
except Exception:  # pragma: no cover
    OpenAI = None  # fallback typing only

from .prompts import combined_system_prompt


class LLMClient:
    """
    Wraps OpenAI client, returns JSON-serializable insights using per-agent prompts.
    Falls back to empty list when API key or package is unavailable (caller can use rule-based agents).
    """

    def __init__(self) -> None:
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.available = self.api_key is not None and OpenAI is not None
        if self.available:
            self.client = OpenAI(api_key=self.api_key)  # type: ignore
        else:
            self.client = None
        self.model = os.getenv("LLM_MODEL", "gpt-4o-mini")

    def generate_insights(self, structured_snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate 4 insights (performance, tactical, opposition, physical) in one LLM call."""
        if not self.available or self.client is None:
            return []
        system = combined_system_prompt()
        user = (
            "Frame data (player positions normalized 0-1, team home/away, frame_index):\n"
            + json.dumps(structured_snapshot, default=str)[:8000]
        )
        try:
            resp = self.client.chat.completions.create(  # type: ignore
                model=self.model,
                temperature=0.2,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            content = resp.choices[0].message.content  # type: ignore
            if not content:
                return []
            # Handle markdown code blocks if present
            text = content.strip()
            if "```json" in text:
                text = re.search(r"```json\s*([\s\S]*?)\s*```", text)
                text = text.group(1).strip() if text else text
            elif "```" in text:
                text = re.sub(r"^```\w*\n?", "", text).strip()
                text = re.sub(r"\n?```$", "", text).strip()
            data = json.loads(text)
            if isinstance(data, list):
                # Normalize agent names and ensure required fields
                out: List[Dict[str, Any]] = []
                for item in data:
                    if not isinstance(item, dict):
                        continue
                    agent = (item.get("agent") or "").lower()
                    if agent not in ("performance", "tactical", "opposition", "physical"):
                        agent = "performance"
                    out.append({
                        "agent": agent,
                        "title": str(item.get("title", ""))[:120],
                        "detail": str(item.get("detail", ""))[:500],
                        "confidence": min(1.0, max(0.0, float(item.get("confidence", 0.5)))),
                    })
                return out[:4]
            return []
        except Exception:
            return []

