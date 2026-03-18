import os
import re
from typing import Optional, Tuple

try:
    import pytesseract  # type: ignore
except Exception:  # pragma: no cover
    pytesseract = None

try:
    from PIL import Image  # type: ignore
except Exception:  # pragma: no cover
    Image = None

try:
    import cv2  # type: ignore
except Exception:  # pragma: no cover
    cv2 = None


_SCORE_RE = re.compile(
    r"(?P<a>[A-Z]{2,12})\s*(?P<as>\d{1,2})?\s*[-:]\s*(?P<bs>\d{1,2})?\s*(?P<b>[A-Z]{2,12})"
)


def _parse_roi_env() -> Tuple[float, float, float, float]:
    """
    Normalized ROI (x, y, w, h).
    Override with SCOREBOARD_ROI like: "0.02,0.02,0.35,0.12"
    """
    raw = os.getenv("SCOREBOARD_ROI", "").strip()
    if not raw:
        return (0.01, 0.01, 0.42, 0.14)  # typical top-left scoreboard area
    parts = [p.strip() for p in raw.split(",")]
    if len(parts) != 4:
        return (0.01, 0.01, 0.42, 0.14)
    try:
        x, y, w, h = [float(p) for p in parts]
        return (x, y, w, h)
    except Exception:
        return (0.01, 0.01, 0.42, 0.14)


def _sanitize(text: str) -> str:
    t = text.upper()
    t = t.replace("|", "I").replace("—", "-").replace("–", "-")
    t = re.sub(r"[^A-Z0-9\s:\-]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def detect_team_labels_from_frame(frame_bgr) -> Optional[Tuple[str, str]]:
    """
    Attempt to read team abbreviations/names from a broadcast scoreboard overlay.
    Returns (team_a, team_b) or None.

    Requirements:
    - pytesseract installed + Tesseract OCR installed on system (or TESSERACT_CMD set)
    """
    if pytesseract is None or Image is None or cv2 is None:
        return None

    # Optional path override for the tesseract binary
    tcmd = os.getenv("TESSERACT_CMD")
    if tcmd:
        try:
            pytesseract.pytesseract.tesseract_cmd = tcmd  # type: ignore
        except Exception:
            pass

    h, w = frame_bgr.shape[:2]
    if w <= 0 or h <= 0:
        return None

    rx, ry, rw, rh = _parse_roi_env()
    x1 = max(0, int(rx * w))
    y1 = max(0, int(ry * h))
    x2 = min(w, int((rx + rw) * w))
    y2 = min(h, int((ry + rh) * h))
    if x2 <= x1 or y2 <= y1:
        return None

    roi = frame_bgr[y1:y2, x1:x2]

    # Preprocess: grayscale + threshold to help OCR
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    _, th = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    img = Image.fromarray(th)
    config = "--psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:- "
    try:
        text = pytesseract.image_to_string(img, config=config)  # type: ignore
    except Exception:
        return None

    s = _sanitize(text)
    m = _SCORE_RE.search(s)
    if not m:
        # Try looser match: "AAA BBB" without score
        parts = [p for p in s.split(" ") if len(p) >= 2 and p.isalpha()]
        if len(parts) >= 2:
            return (parts[0][:12], parts[1][:12])
        return None

    a = m.group("a")[:12]
    b = m.group("b")[:12]
    if a and b and a != b:
        return (a, b)
    return None

