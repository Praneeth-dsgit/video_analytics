from __future__ import annotations

from dataclasses import dataclass, field
import os
from typing import Dict, Tuple, List, Any, Optional

import numpy as np

try:
    from .llm_analytics import infer_analytics_with_llm, get_team_names_from_image
except ImportError:
    try:
        from analytics.llm_analytics import infer_analytics_with_llm, get_team_names_from_image
    except ImportError:
        infer_analytics_with_llm = None  # type: ignore
        get_team_names_from_image = None  # type: ignore

# Luminance above this -> white jersey, below -> black (lower = more players count as white; 255 = pure white)
JERSEY_WHITE_LUMINANCE_THRESHOLD = 105

# Goal mouth regions in normalized image coords (0-1): (x_min, y_min, x_max, y_max).
# Ball must be inside one of these to count as "in goal" (between the posts).
# Tune for your camera: narrow x = goal width, y = vertical between posts.
LEFT_GOAL_MOUTH = (0.0, 0.28, 0.065, 0.72)   # left edge, middle height
RIGHT_GOAL_MOUTH = (0.935, 0.28, 1.0, 0.72)   # right edge, middle height


def _ball_in_goal_mouth(
    ball_center_px: Tuple[float, float],
    image_shape: Tuple[int, int],
) -> Optional[str]:
    """Return 'left' or 'right' if ball center is inside that goal mouth, else None."""
    img_h, img_w = image_shape[0], image_shape[1]
    if img_w <= 0 or img_h <= 0:
        return None
    x_px, y_px = ball_center_px
    xn, yn = x_px / img_w, y_px / img_h
    xl1, yl1, xl2, yl2 = LEFT_GOAL_MOUTH
    xr1, yr1, xr2, yr2 = RIGHT_GOAL_MOUTH
    if xl1 <= xn <= xl2 and yl1 <= yn <= yl2:
        return "left"
    if xr1 <= xn <= xr2 and yr1 <= yn <= yr2:
        return "right"
    return None


@dataclass
class PlayerHistory:
    track_id: int
    positions: List[Tuple[float, float]] = field(default_factory=list)
    total_distance_m: float = 0.0
    last_pos: Tuple[float, float] | None = None
    last_team: str | None = None


def _jersey_color_from_bbox(frame: np.ndarray, bbox: Tuple[float, float, float, float]) -> str:
    """Classify jersey as 'white' or 'black' from mean luminance in torso (avoid head/shorts)."""
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = bbox
    x1, x2 = max(0, int(x1)), min(w, int(x2))
    y1, y2 = max(0, int(y1)), min(h, int(y2))
    if x2 <= x1 or y2 <= y1:
        return "black"
    # Torso only: 25%–60% of bbox height (jersey area, avoid head and dark shorts)
    bh = y2 - y1
    top = y1 + int(bh * 0.25)
    bot = y1 + int(bh * 0.60)
    if bot <= top:
        bot = top + 1
    roi = frame[top:bot, x1:x2]
    if roi.size == 0:
        return "black"
    if len(roi.shape) == 3:
        # BGR (OpenCV)
        b, g, r = roi[:, :, 0], roi[:, :, 1], roi[:, :, 2]
        luminance = 0.299 * r.astype(float) + 0.587 * g.astype(float) + 0.114 * b.astype(float)
    else:
        luminance = roi.astype(float)
    mean_lum = float(np.mean(luminance))
    return "white" if mean_lum >= JERSEY_WHITE_LUMINANCE_THRESHOLD else "black"


class AnalyticsEngine:
    """
    Maintains tracking history and computes:
    - player positions in image coords
    - estimated speed (m/s) and distance covered
    - ball possession (closest player)
    - simple team possession %
    - coarse heatmaps (2D histograms in field space)
    """

    def __init__(
        self,
        pitch_size_m: Tuple[float, float] = (105.0, 68.0),
        heatmap_bins=(20, 10),
        use_llm: Optional[bool] = None,
        llm_interval_frames: int = 30,
    ):
        self.pitch_length_m, self.pitch_width_m = pitch_size_m
        self.heatmap_bins = heatmap_bins
        self.use_llm = use_llm if use_llm is not None else os.environ.get("USE_LLM_ANALYTICS", "").lower() in ("1", "true", "yes")
        self.llm_interval_frames = max(1, llm_interval_frames)

        self.player_histories: Dict[int, PlayerHistory] = {}
        self.team_possession_time = {"white": 0.0, "black": 0.0}
        self.current_possession_team: str | None = None
        self.goals_white = 0
        self.goals_black = 0
        self._goal_cooldown_until_frame = 0
        self._image_shape: Tuple[int, int] = (1080, 1920)  # h, w for field mapping
        self._elapsed_time_sec = 0.0
        self._current_video_time_sec = 0.0  # video timeline (from file/stream) for goal times
        self._goal_events: List[Dict[str, Any]] = []  # { time_sec, team, player_id, scorer_display_id }
        self._last_llm_possession: Optional[str] = None
        self._last_llm_possession_player_id: Optional[int] = None
        self._llm_comment: Optional[str] = None
        self._llm_insights: Optional[Dict[str, Any]] = None  # coach, organizer, fan, club
        self._team_a_display_name: Optional[str] = None
        self._team_b_display_name: Optional[str] = None
        self._track_to_display_id: Dict[int, str] = {}  # track_id -> "W001" | "B001" etc.
        self._white_next_num = 1  # 1..11
        self._black_next_num = 1

        self.frame_index = 0

    def _display_id_for(self, track_id: int, team: str) -> str:
        """Assign W001–W011 for white, B001–B011 for black; persist by track_id."""
        if track_id in self._track_to_display_id:
            return self._track_to_display_id[track_id]
        if team == "white" and self._white_next_num <= 11:
            did = f"W{self._white_next_num:03d}"
            self._white_next_num += 1
        elif team == "black" and self._black_next_num <= 11:
            did = f"B{self._black_next_num:03d}"
            self._black_next_num += 1
        else:
            did = f"W{track_id}" if team == "white" else f"B{track_id}"
        self._track_to_display_id[track_id] = did
        return did

    @staticmethod
    def _bbox_center(bbox):
        x1, y1, x2, y2 = bbox
        return (0.5 * (x1 + x2), 0.5 * (y1 + y2))

    def _assign_team_fallback(self, track_id: int) -> str:
        """Fallback when no frame for jersey classification."""
        return "white" if track_id % 2 == 0 else "black"

    def update(
        self,
        tracks: List[Dict[str, Any]],
        dt: float,
        frame: Optional[np.ndarray] = None,
        frame_shape: Optional[Tuple[int, ...]] = None,
        video_time_sec: Optional[float] = None,
    ) -> Dict[str, Any]:
        self.frame_index += 1
        self._elapsed_time_sec += dt
        if video_time_sec is not None and video_time_sec >= 0:
            self._current_video_time_sec = video_time_sec
        else:
            self._current_video_time_sec = self._elapsed_time_sec
        if frame_shape is not None:
            self._image_shape = (int(frame_shape[0]), int(frame_shape[1]))

        # Separate players and ball
        players = [t for t in tracks if t.get("is_player")]
        balls = [t for t in tracks if t.get("is_ball")]

        ball_pos = None
        ball_pos_m = None
        if balls:
            ball_pos = self._bbox_center(balls[0]["bbox"])
            ball_pos_m = self._image_to_field(ball_pos)

        player_metrics = {}
        heatmap_points = []

        for t in players:
            pid = t["track_id"]
            cx, cy = self._bbox_center(t["bbox"])
            bbox = t["bbox"]

            hist = self.player_histories.get(pid)
            if hist is None:
                hist = PlayerHistory(track_id=pid)
                self.player_histories[pid] = hist

            # Jersey-based team: white vs black (when frame available)
            if frame is not None:
                try:
                    team = _jersey_color_from_bbox(frame, bbox)
                except Exception:
                    team = hist.last_team or self._assign_team_fallback(pid)
            else:
                team = hist.last_team or self._assign_team_fallback(pid)
            hist.last_team = team
            display_id = self._display_id_for(pid, team)

            pos_m = self._image_to_field((cx, cy))
            if hist.last_pos is not None:
                dx = pos_m[0] - hist.last_pos[0]
                dy = pos_m[1] - hist.last_pos[1]
                step_dist = float(np.hypot(dx, dy))
                hist.total_distance_m += step_dist
                speed = step_dist / max(dt, 1e-6)
            else:
                speed = 0.0

            hist.last_pos = pos_m
            hist.positions.append(pos_m)

            player_metrics[pid] = {
                "track_id": pid,
                "display_id": display_id,
                "team": team,
                "position_m": pos_m,
                "speed_m_s": speed,
                "distance_m": hist.total_distance_m,
            }

            heatmap_points.append(pos_m)

        # Possession: geometric fallback (closest player to ball)
        possession_player_id_geo = None
        if ball_pos is not None and players:
            bx, by = ball_pos
            dists = []
            for t in players:
                cx, cy = self._bbox_center(t["bbox"])
                dists.append(((cx - bx) ** 2 + (cy - by) ** 2, t["track_id"]))
            dists.sort(key=lambda x: x[0])
            possession_player_id_geo = dists[0][1]

        possession_player_id = possession_player_id_geo
        llm_result = None
        if self.use_llm and (self.frame_index % self.llm_interval_frames == 0):
            if get_team_names_from_image is not None and frame is not None and self._team_a_display_name is None:
                try:
                    names = get_team_names_from_image(frame)
                    if names:
                        self._team_a_display_name = names.get("team_a_name")
                        self._team_b_display_name = names.get("team_b_name")
                except Exception:
                    pass
            if infer_analytics_with_llm is not None:
                llm_result = infer_analytics_with_llm(
                list(player_metrics.values()),
                ball_pos,
                self._image_shape,
                self._current_video_time_sec,
                self.goals_white,
                self.goals_black,
            )
            if llm_result:
                import sys
                if self._llm_insights is None:  # first time we got a result
                    print("[LLM] Insights received; coach/organizer/fan/club cards will update on dashboard.", file=sys.stderr)
                self._llm_comment = llm_result.get("comment")
                self._llm_insights = {
                    "coach": llm_result.get("coach"),
                    "organizer": llm_result.get("organizer"),
                    "fan": llm_result.get("fan"),
                    "club": llm_result.get("club"),
                }
                pos_team = (llm_result.get("possession") or "").strip().lower()
                if pos_team in ("white", "black"):
                    self._last_llm_possession = pos_team
                    self._last_llm_possession_player_id = llm_result.get("possession_player_id")
                pid_llm = llm_result.get("possession_player_id")
                if pid_llm is not None and (pid_llm in player_metrics or any(p.get("track_id") == pid_llm for p in player_metrics.values())):
                    possession_player_id = pid_llm
                if pos_team in ("white", "black"):
                    self.current_possession_team = pos_team

                # Goal from LLM
                cooldown_frames = 90
                if (
                    llm_result.get("goal_detected") is True
                    and self.frame_index > self._goal_cooldown_until_frame
                ):
                    scorer_team = (llm_result.get("scorer_team") or "").strip().lower()
                    scorer_id = llm_result.get("scorer_player_id")
                    if scorer_team in ("white", "black"):
                        if scorer_team == "white":
                            self.goals_white += 1
                        else:
                            self.goals_black += 1
                        sid = scorer_id if scorer_id is not None else possession_player_id
                        scorer_display_id = self._track_to_display_id.get(sid, str(sid)) if sid is not None else None
                        self._goal_events.append({
                            "time_sec": round(self._current_video_time_sec, 1),
                            "team": scorer_team,
                            "player_id": sid,
                            "scorer_display_id": scorer_display_id,
                        })
                        self._goal_cooldown_until_frame = self.frame_index + cooldown_frames

        if not llm_result or self.current_possession_team is None:
            if self.use_llm and self._last_llm_possession is not None:
                self.current_possession_team = self._last_llm_possession
                possession_player_id = self._last_llm_possession_player_id or possession_player_id_geo
            elif possession_player_id_geo is not None:
                team = self.player_histories[possession_player_id_geo].last_team or self._assign_team_fallback(possession_player_id_geo)
                self.current_possession_team = team
                possession_player_id = possession_player_id_geo
            else:
                possession_player_id = possession_player_id_geo

        if self.current_possession_team is not None:
            self.team_possession_time[self.current_possession_team] += dt

        # Fallback: geometric goal detection only when not using LLM or LLM call failed (no result)
        if not self.use_llm or llm_result is None:
            goal_side = _ball_in_goal_mouth(ball_pos, self._image_shape) if ball_pos else None
            cooldown_frames = 90
            if (
                goal_side is not None
                and self.frame_index > self._goal_cooldown_until_frame
                and self.current_possession_team is not None
            ):
                scorer_id = possession_player_id
                team = self.current_possession_team
                if team == "white":
                    self.goals_white += 1
                else:
                    self.goals_black += 1
                scorer_display_id = self._track_to_display_id.get(scorer_id, str(scorer_id)) if scorer_id is not None else None
                self._goal_events.append({
                    "time_sec": round(self._current_video_time_sec, 1),
                    "team": team,
                    "player_id": scorer_id,
                    "scorer_display_id": scorer_display_id,
                })
                self._goal_cooldown_until_frame = self.frame_index + cooldown_frames

        total_poss_time = self.team_possession_time["white"] + self.team_possession_time["black"]
        if total_poss_time > 0:
            team_possession_pct = {
                "white": 100.0 * self.team_possession_time["white"] / total_poss_time,
                "black": 100.0 * self.team_possession_time["black"] / total_poss_time,
            }
        else:
            team_possession_pct = {"white": 0.0, "black": 0.0}

        # Heatmap as 2D histogram over the field
        if heatmap_points:
            pts = np.array(heatmap_points)
            heatmap, xedges, yedges = np.histogram2d(
                pts[:, 0],
                pts[:, 1],
                bins=self.heatmap_bins,
                range=[
                    [0, self.pitch_length_m],
                    [0, self.pitch_width_m],
                ],
            )
            heatmap = heatmap.astype(float).tolist()
        else:
            heatmap = [[0.0] * self.heatmap_bins[1] for _ in range(self.heatmap_bins[0])]

        # Placeholder for pass detection: detect ball holder changes
        # between frames; here we just return the current possessor id.

        current_possession_display_id = (self._track_to_display_id.get(possession_player_id) if possession_player_id is not None else None)

        analytics = {
            "frame_index": self.frame_index,
            "players": player_metrics,
            "ball_position_px": ball_pos,
            "current_possession_player_id": possession_player_id,
            "current_possession_display_id": current_possession_display_id,
            "team_possession": team_possession_pct,
            "goals_white": self.goals_white,
            "goals_black": self.goals_black,
            "goal_events": list(self._goal_events),
            "heatmap": heatmap,
            "llm_enabled": self.use_llm,
        }
        if self._llm_comment:
            analytics["llm_comment"] = self._llm_comment
        if self._llm_insights is not None:
            analytics["llm_insights"] = self._llm_insights
        if self._team_a_display_name:
            analytics["team_a_display_name"] = self._team_a_display_name
        if self._team_b_display_name:
            analytics["team_b_display_name"] = self._team_b_display_name

        return analytics

    def _image_to_field(self, pos_px: Tuple[float, float]) -> Tuple[float, float]:
        """Map image coords to field coords using current frame size (pitch fills frame)."""
        img_h, img_w = self._image_shape[0], self._image_shape[1]
        if img_w <= 0 or img_h <= 0:
            img_w, img_h = 1920.0, 1080.0
        x_px, y_px = pos_px
        x_m = (x_px / float(img_w)) * self.pitch_length_m
        y_m = (y_px / float(img_h)) * self.pitch_width_m
        return float(x_m), float(y_m)

