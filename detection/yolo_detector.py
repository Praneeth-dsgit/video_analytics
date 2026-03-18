from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple, Dict, Any

import cv2
import numpy as np
import torch
from ultralytics import YOLO


@dataclass
class Detection:
    bbox: Tuple[float, float, float, float]  # x1, y1, x2, y2
    confidence: float
    cls_id: int
    cls_name: str


class YoloV8Detector:
    """
    Thin wrapper around Ultralytics YOLOv8 for football use case.
    Expects a model with classes including 'person' and 'sports ball'.
    """

    def __init__(self, model_path: str = "yolov8n.pt", device: str = "cuda"):
        self.model = YOLO(model_path)

        # Gracefully handle environments without CUDA support
        target_device = device
        if device.startswith("cuda"):
            if not torch.cuda.is_available():
                print("[WARN] CUDA requested but not available. Falling back to CPU.")
                target_device = "cpu"
        try:
            self.model.to(target_device)
        except AssertionError:
            # Torch not compiled with CUDA enabled or similar issues
            print(f"[WARN] Failed to move model to '{target_device}'. Falling back to CPU.")
            self.model.to("cpu")

        # Basic COCO mapping defaults; can be overridden via config if needed
        self.player_classes = {"person"}
        self.ball_classes = {"sports ball"}
        self.ref_classes = {"referee"}  # optional / custom-trained

    def detect(self, frame: np.ndarray) -> List[Detection]:
        """
        Run YOLOv8 inference on a single frame.
        Returns a list of Detection objects.
        """
        results = self.model(frame, verbose=False)[0]
        detections: List[Detection] = []

        for box in results.boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = float(box.conf[0])
            cls_id = int(box.cls[0])
            cls_name = self.model.names.get(cls_id, str(cls_id))

            detections.append(
                Detection(
                    bbox=(x1, y1, x2, y2),
                    confidence=conf,
                    cls_id=cls_id,
                    cls_name=cls_name,
                )
            )

        return detections

    def draw_detections(
        self,
        frame: np.ndarray,
        tracks: List[Dict[str, Any]],
        analytics: Dict[str, Any] | None = None,
    ) -> np.ndarray:
        """
        Draw tracked objects and selected analytics on the frame.
        Expects each track: {'track_id', 'bbox', 'cls_name', 'is_ball', 'is_player'}
        """
        out = frame

        for t in tracks:
            x1, y1, x2, y2 = map(int, t["bbox"])
            track_id = t["track_id"]
            cls_name = t.get("cls_name", "")

            if t.get("is_ball"):
                color = (0, 255, 255)
            elif t.get("is_player"):
                color = (0, 255, 0)
            else:
                color = (255, 0, 0)

            cv2.rectangle(out, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                out,
                f"{cls_name} #{track_id}",
                (x1, max(0, y1 - 5)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                1,
                cv2.LINE_AA,
            )

        # Optionally overlay simple possession / FPS text from analytics
        if analytics:
            text_lines = []
            possession = analytics.get("team_possession", {})
            if possession:
                text_lines.append(
                    f"Team A: {possession.get('team_a', 0):.1f}% "
                    f"Team B: {possession.get('team_b', 0):.1f}%"
                )
            fps = analytics.get("fps")
            if fps:
                text_lines.append(f"FPS: {fps:.1f}")

            y0 = 20
            for line in text_lines:
                cv2.putText(
                    out,
                    line,
                    (10, y0),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )
                y0 += 24

        return out

