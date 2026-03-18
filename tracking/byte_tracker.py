from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple, Dict, Any

import numpy as np

from detection.yolo_detector import Detection


@dataclass
class TrackState:
    track_id: int
    bbox: Tuple[float, float, float, float]
    cls_name: str
    is_player: bool
    is_ball: bool
    last_updated: int


class ByteTracker:
    """
    Lightweight BYTETracker-style wrapper.
    For a production system, integrate an actual ByteTrack implementation.
    Here we provide a simple IoU-based tracker with persistent IDs and an API
    that you can later swap with a proper ByteTrack or DeepSORT backend.
    """

    def __init__(self, iou_threshold: float = 0.3, max_age: int = 30):
        self.iou_threshold = iou_threshold
        self.max_age = max_age
        self.next_id = 1
        self.tracks: Dict[int, TrackState] = {}
        self.frame_index = 0

    @staticmethod
    def _iou(box_a: Tuple[float, float, float, float], box_b: Tuple[float, float, float, float]) -> float:
        ax1, ay1, ax2, ay2 = box_a
        bx1, by1, bx2, by2 = box_b

        inter_x1 = max(ax1, bx1)
        inter_y1 = max(ay1, by1)
        inter_x2 = min(ax2, bx2)
        inter_y2 = min(ay2, by2)

        inter_w = max(0.0, inter_x2 - inter_x1)
        inter_h = max(0.0, inter_y2 - inter_y1)
        inter_area = inter_w * inter_h
        if inter_area <= 0:
            return 0.0

        area_a = (ax2 - ax1) * (ay2 - ay1)
        area_b = (bx2 - bx1) * (by2 - by1)
        union = area_a + area_b - inter_area
        if union <= 0:
            return 0.0
        return inter_area / union

    def update(self, detections: List[Detection], frame_shape) -> List[Dict[str, Any]]:
        self.frame_index += 1

        # Build list of candidate detections
        det_boxes = [d.bbox for d in detections]

        assigned_tracks = {}
        unmatched_dets = set(range(len(detections)))

        # Greedy IoU matching (simplified)
        for track_id, track in list(self.tracks.items()):
            best_iou = 0.0
            best_det_idx = None
            for i in unmatched_dets:
                iou = self._iou(track.bbox, det_boxes[i])
                if iou > best_iou:
                    best_iou = iou
                    best_det_idx = i
            if best_det_idx is not None and best_iou >= self.iou_threshold:
                assigned_tracks[best_det_idx] = track_id
                unmatched_dets.remove(best_det_idx)
                # Update track state
                det = detections[best_det_idx]
                is_player = det.cls_name in {"person"}  # extend as needed
                is_ball = det.cls_name in {"sports ball"}
                self.tracks[track_id] = TrackState(
                    track_id=track_id,
                    bbox=det.bbox,
                    cls_name=det.cls_name,
                    is_player=is_player,
                    is_ball=is_ball,
                    last_updated=self.frame_index,
                )

        # Create new tracks for unmatched detections
        for idx in unmatched_dets:
            det = detections[idx]
            is_player = det.cls_name in {"person"}
            is_ball = det.cls_name in {"sports ball"}
            track_id = self.next_id
            self.next_id += 1
            self.tracks[track_id] = TrackState(
                track_id=track_id,
                bbox=det.bbox,
                cls_name=det.cls_name,
                is_player=is_player,
                is_ball=is_ball,
                last_updated=self.frame_index,
            )

        # Remove stale tracks
        dead_ids = [
            tid
            for tid, t in self.tracks.items()
            if self.frame_index - t.last_updated > self.max_age
        ]
        for tid in dead_ids:
            self.tracks.pop(tid, None)

        # Export public track list
        public_tracks: List[Dict[str, Any]] = []
        for t in self.tracks.values():
            public_tracks.append(
                {
                    "track_id": t.track_id,
                    "bbox": t.bbox,
                    "cls_name": t.cls_name,
                    "is_player": t.is_player,
                    "is_ball": t.is_ball,
                }
            )

        return public_tracks

