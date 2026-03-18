"""
LLM-based football analytics: use an LLM to infer possession, goals, and scorer
from a structured scene description instead of hardcoded rules.
"""

from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2

# Load .env so OPENAI_API_KEY is available when this module is used
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass

# Optional: only needed when use_llm=True
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None  # type: ignore


SYSTEM_PROMPT = """You are an experienced football analyst watching a live feed. You get a snapshot of the match: where every player is on the pitch, their speed and distance covered, where the ball is, the current score, and the time. Your job is to read the game and report back in a structured way for multiple audiences: coaches, organizers, fans, and clubs.

Core (always provide):
- possession: "white" or "black" or "unknown"
- possession_player_id: the track_id of the player who has the ball, or null
- goal_detected: true only if the ball has clearly gone into the goal (past the line). Not for shots in play.
- scorer_team, scorer_player_id: only if goal_detected is true
- comment: one brief analyst line, e.g. "White building from the back", "Black pressing high", or null

Additional insights (use null when not applicable). Think from each perspective:

Coach: phase_of_play (e.g. "building from back", "pressing high", "counter-attack", "transition", "set piece"), tactical_note (short tip: e.g. "White could exploit the left channel"), pressing_team ("white"/"black"/null), shape_note (e.g. "compact", "stretched", "narrow"), key_area (e.g. "left channel", "final third", "centre").

Organizer: match_phase (e.g. "open", "cagey", "end-to-end", "one-sided"), intensity ("low"/"medium"/"high"), notable_moment (one short line for timeline/engagement, e.g. "Sustained spell in Black's half").

Fan: headline (one exciting short line for viewers), momentum ("white"/"black"/"even"), drama_note (optional colour, e.g. "Game opening up").

Club: performance_note (which side is on top / key strength), standout_area (e.g. "White's midfield control", "Black's counter threat").

Reply with a single JSON object only (no other text, no markdown). Use exactly these keys. Omit optional keys or set to null if unclear.

{
  "possession": "white" or "black" or "unknown",
  "possession_player_id": number or null,
  "goal_detected": boolean,
  "scorer_team": "white" or "black" or null,
  "scorer_player_id": number or null,
  "comment": string or null,
  "coach": {
    "phase_of_play": string or null,
    "tactical_note": string or null,
    "pressing_team": "white" or "black" or null,
    "shape_note": string or null,
    "key_area": string or null
  },
  "organizer": {
    "match_phase": string or null,
    "intensity": "low" or "medium" or "high" or null,
    "notable_moment": string or null
  },
  "fan": {
    "headline": string or null,
    "momentum": "white" or "black" or "even" or null,
    "drama_note": string or null
  },
  "club": {
    "performance_note": string or null,
    "standout_area": string or null
  }
}

Be decisive but accurate. Keep all text short (one line per field)."""


VISION_SYSTEM_PROMPT = """You are an experienced football analyst. You are shown a single frame from a live football match video. Your job is to analyze what you see and reply with a structured JSON object.

First, identify the two teams from the image (jersey colors, kit). Do not assume "white" or "black"—describe what you actually see (e.g. "Red", "Blue", "Yellow", "White", "Stripes").
- team_a_name: short label for the first team you identify (e.g. "Red", "Home")
- team_b_name: short label for the second team (e.g. "Blue", "Away")

Then infer:
- possession: "team_a" or "team_b" or "unknown" (which team has the ball)
- possession_player_id: null
- possession_player_description: who has the ball, e.g. "Number 10", "player in red", "goalkeeper" (or null)
- goal_detected: true only if the ball is clearly in the goal (past the line, in the net)
- scorer_team: "team_a" or "team_b" only if goal_detected is true
- scorer_player_id: null
- scorer_player_description: e.g. "Number 9" or null if goal_detected
- comment: one brief analyst line

Also provide the same optional insights (use null when unclear):
- coach: phase_of_play, tactical_note, pressing_team ("team_a"/"team_b"/null), shape_note, key_area
- organizer: match_phase, intensity, notable_moment
- fan: headline, momentum ("team_a"/"team_b"/"even"/null), drama_note
- club: performance_note, standout_area

Reply with a single JSON object only (no other text, no markdown). Keep all text short."""


TEAM_NAMES_VISION_PROMPT = """Look at this single frame from a football match. Identify the two teams by their jerseys/kits. Reply with a JSON object only:
{
  "team_a_name": "short name for first team, e.g. Red or Home",
  "team_b_name": "short name for second team, e.g. Blue or Away"
}
Use what you actually see (colors, stripes, etc.), not generic labels. One line each."""


def _build_scene_description(
    players: List[Dict[str, Any]],
    ball_pos_normalized: Optional[tuple],
    video_time_sec: float,
    goals_white: int,
    goals_black: int,
    image_shape: tuple,
) -> str:
    """Build a scene description that reads like an analyst's match feed."""
    lines = [
        f"Match clock: {video_time_sec:.1f}s. Score: White {goals_white} – Black {goals_black}.",
        "",
        "Pitch positions (x and y are 0–1 along the length and width of the pitch):",
    ]
    for p in players:
        display_id = p.get("display_id") or f"P{p.get('track_id', 0)}"
        track_id = p.get("track_id")
        team = p.get("team", "unknown")
        pos = p.get("position_m", (0, 0))
        xn = pos[0] / 105.0 if isinstance(pos[0], (int, float)) else 0
        yn = pos[1] / 68.0 if isinstance(pos[1], (int, float)) else 0
        speed = p.get("speed_m_s")
        dist = p.get("distance_m")
        speed_s = f", speed={speed:.1f}m/s" if isinstance(speed, (int, float)) else ""
        dist_s = f", distance={dist:.0f}m" if isinstance(dist, (int, float)) else ""
        lines.append(f"  {display_id} (track_id={track_id}) ({team}): x={xn:.2f}, y={yn:.2f}{speed_s}{dist_s}")
    lines.append("")
    if ball_pos_normalized:
        lines.append(f"Ball: x={ball_pos_normalized[0]:.2f}, y={ball_pos_normalized[1]:.2f}")
    else:
        lines.append("Ball: not visible in this frame.")
    return "\n".join(lines)


def _parse_llm_response(text: str) -> Optional[Dict[str, Any]]:
    """Extract JSON from LLM response (handle markdown code blocks)."""
    text = text.strip()
    # Remove markdown code block if present
    m = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if m:
        text = m.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find first { ... } in text
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end])
            except json.JSONDecodeError:
                pass
    return None


def query_llm_for_analytics(
    scene_description: str,
    *,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Send scene to LLM and return parsed analytics dict.
    Uses OpenAI API; set OPENAI_API_KEY or pass api_key. For Ollama use base_url="http://localhost:11434/v1" and model="llama2" (or similar).
    """
    if OpenAI is None:
        return None
    api_key = api_key or os.environ.get("OPENAI_API_KEY")
    base_url = base_url or os.environ.get("OPENAI_BASE_URL")
    model = model or os.environ.get("LLM_ANALYTICS_MODEL", "gpt-4o-mini")
    if not api_key and not base_url:
        # Ollama often needs no API key
        if not base_url:
            base_url = "http://localhost:11434/v1"
        api_key = "ollama"
    client = OpenAI(api_key=api_key or "ollama", base_url=base_url)
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": scene_description},
            ],
            max_tokens=700,
            temperature=0.1,
        )
        content = (resp.choices[0].message.content or "").strip()
        return _parse_llm_response(content)
    except Exception as e:
        import sys
        print(f"[LLM] API call failed: {e}", file=sys.stderr)
        return None


def infer_analytics_with_llm(
    players: List[Dict[str, Any]],
    ball_pos_px: Optional[tuple],
    image_shape: tuple,
    video_time_sec: float,
    goals_white: int,
    goals_black: int,
    **llm_kw: Any,
) -> Optional[Dict[str, Any]]:
    """
    Build scene, call LLM, return analytics dict with possession, goal_detected, scorer_team, scorer_player_id, comment.
    """
    img_h, img_w = image_shape[0], image_shape[1]
    ball_norm = None
    if ball_pos_px and img_w > 0 and img_h > 0:
        ball_norm = (ball_pos_px[0] / img_w, ball_pos_px[1] / img_h)
    scene = _build_scene_description(
        players, ball_norm, video_time_sec, goals_white, goals_black, image_shape
    )
    return query_llm_for_analytics(scene, **llm_kw)


def query_vision_llm_for_analytics(
    image_bgr: Any,
    video_time_sec: float,
    goals_white: int,
    goals_black: int,
    *,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Send a single video frame (BGR image) to a vision-capable LLM and return
    the same analytics dict (possession, goal_detected, comment, coach, organizer, fan, club).
    Uses OpenAI-compatible API; vision models include gpt-4o, gpt-4o-mini.
    """
    if OpenAI is None:
        return None
    _, buf = cv2.imencode(".jpg", image_bgr)
    b64 = base64.standard_b64encode(buf).decode("ascii")
    data_url = f"data:image/jpeg;base64,{b64}"

    api_key = api_key or os.environ.get("OPENAI_API_KEY")
    base_url = base_url or os.environ.get("OPENAI_BASE_URL")
    model = model or os.environ.get("LLM_ANALYTICS_MODEL", "gpt-4o-mini")
    if not api_key and not base_url:
        if not base_url:
            base_url = "http://localhost:11434/v1"
        api_key = "ollama"

    user_content = (
        f"Match clock: {video_time_sec:.1f}s. Current score: {goals_white} – {goals_black}. "
        "Identify the two teams and analyze this frame. Reply with the JSON object only (no markdown, no extra text)."
    )

    client = OpenAI(api_key=api_key or "ollama", base_url=base_url)
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": VISION_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_content},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ],
            max_tokens=700,
            temperature=0.1,
        )
        content = (resp.choices[0].message.content or "").strip()
        return _parse_llm_response(content)
    except Exception as e:
        import sys
        print(f"[LLM] Vision API call failed: {e}", file=sys.stderr)
        return None


def get_team_names_from_image(
    image_bgr: Any,
    *,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Optional[Dict[str, str]]:
    """
    One-time vision call to get display names for the two teams (e.g. "Red", "Blue").
    Used by YOLO pipeline to avoid hardcoded "White"/"Black". Returns {"team_a_name": "...", "team_b_name": "..."} or None.
    """
    if OpenAI is None:
        return None
    _, buf = cv2.imencode(".jpg", image_bgr)
    b64 = base64.standard_b64encode(buf).decode("ascii")
    data_url = f"data:image/jpeg;base64,{b64}"
    api_key = api_key or os.environ.get("OPENAI_API_KEY")
    base_url = base_url or os.environ.get("OPENAI_BASE_URL")
    model = model or os.environ.get("LLM_ANALYTICS_MODEL", "gpt-4o-mini")
    if not api_key and not base_url:
        base_url = base_url or "http://localhost:11434/v1"
        api_key = "ollama"
    client = OpenAI(api_key=api_key or "ollama", base_url=base_url)
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": TEAM_NAMES_VISION_PROMPT},
                {"role": "user", "content": [{"type": "image_url", "image_url": {"url": data_url}}]},
            ],
            max_tokens=150,
            temperature=0.1,
        )
        content = (resp.choices[0].message.content or "").strip()
        out = _parse_llm_response(content)
        if out and isinstance(out.get("team_a_name"), str) and isinstance(out.get("team_b_name"), str):
            return {"team_a_name": out["team_a_name"], "team_b_name": out["team_b_name"]}
        return out
    except Exception:
        return None
