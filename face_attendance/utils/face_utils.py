"""
utils/face_utils.py — All face recognition logic lives here.
Keeps routes thin and business logic testable.
"""
import base64
import io
import logging
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# ── Try importing face_recognition; graceful degradation if dlib not installed
try:
    import face_recognition
    import cv2
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    logger.warning("face_recognition / OpenCV not available. Recognition features disabled.")


# ──────────────────────────────────────────────
# Image helpers
# ──────────────────────────────────────────────

def base64_to_numpy(b64_string: str) -> Optional[np.ndarray]:
    """Convert a base64-encoded image string (from webcam canvas) to a numpy RGB array."""
    try:
        # Strip data-URI prefix if present  (data:image/png;base64,...)
        if "," in b64_string:
            b64_string = b64_string.split(",", 1)[1]
        img_bytes = base64.b64decode(b64_string)
        from PIL import Image
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        return np.array(img)
    except Exception as exc:
        logger.error("base64_to_numpy failed: %s", exc)
        return None


def numpy_to_base64(img_array: np.ndarray, fmt: str = "JPEG") -> str:
    """Convert numpy RGB array back to a base64 data-URI."""
    from PIL import Image
    img = Image.fromarray(img_array)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    encoded = base64.b64encode(buf.getvalue()).decode()
    return f"data:image/{fmt.lower()};base64,{encoded}"


# ──────────────────────────────────────────────
# Face encoding helpers
# ──────────────────────────────────────────────

def extract_encoding(img_array: np.ndarray) -> Optional[np.ndarray]:
    """
    Detect exactly one face in the image and return its 128-d encoding.
    Returns None if zero or multiple faces detected.
    """
    if not FACE_RECOGNITION_AVAILABLE:
        return None
    try:
        locations = face_recognition.face_locations(img_array, model="hog")
        if len(locations) != 1:
            return None
        encodings = face_recognition.face_encodings(img_array, locations)
        return encodings[0] if encodings else None
    except Exception as exc:
        logger.error("extract_encoding failed: %s", exc)
        return None


def compare_face(
    unknown_encoding: np.ndarray,
    known_encodings: list,
    tolerance: float = 0.55,
) -> Tuple[bool, float]:
    """
    Compare unknown face against a list of known encodings.
    Returns (matched: bool, best_confidence: float 0-100).
    """
    if not known_encodings:
        return False, 0.0
    distances = face_recognition.face_distance(known_encodings, unknown_encoding)
    best_dist = float(np.min(distances))
    matched   = best_dist <= tolerance
    confidence = round((1 - best_dist) * 100, 1)
    return matched, confidence


def draw_face_boxes(img_array: np.ndarray, locations: list, labels: list = None) -> np.ndarray:
    """Draw bounding boxes (and optional labels) on detected faces. Returns BGR image."""
    import cv2
    frame = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
    for i, (top, right, bottom, left) in enumerate(locations):
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 200, 100), 2)
        if labels and i < len(labels):
            cv2.putText(
                frame, labels[i], (left, top - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 100), 2
            )
    return frame


# ──────────────────────────────────────────────
# Attendance helpers
# ──────────────────────────────────────────────

def is_duplicate(employee_id: int, window_minutes: int = 30) -> bool:
    """
    Return True if a check-in for this employee already exists
    within the last `window_minutes`.
    """
    from models.attendance import Attendance
    cutoff = datetime.now() - timedelta(minutes=window_minutes)
    record = Attendance.query.filter(
        Attendance.employee_id == employee_id,
        Attendance.check_in >= cutoff,
    ).first()
    return record is not None


def check_late(check_in_time: datetime, work_start: str = "09:30") -> bool:
    """Return True if check_in is after the configured work-start time."""
    try:
        h, m = map(int, work_start.split(":"))
        threshold = check_in_time.replace(hour=h, minute=m, second=0, microsecond=0)
        return check_in_time > threshold
    except Exception:
        return False


def get_all_encodings():
    """
    Load all face encodings from DB into memory.
    Returns list of (employee_id, numpy_array) tuples.
    """
    from models.face_encoding import FaceEncoding
    records = FaceEncoding.query.all()
    return [(r.employee_id, r.get_encoding()) for r in records]


def identify_face(unknown_encoding: np.ndarray, tolerance: float = 0.55):
    """
    Match unknown_encoding against all stored encodings.
    Returns (employee_id, confidence) or (None, 0.0) if no match.
    """
    all_enc = get_all_encodings()
    if not all_enc:
        return None, 0.0

    # Group by employee to average distances
    from collections import defaultdict
    emp_distances = defaultdict(list)
    for emp_id, enc in all_enc:
        dist = float(face_recognition.face_distance([enc], unknown_encoding)[0])
        emp_distances[emp_id].append(dist)

    # Pick employee with best average distance
    best_emp, best_avg = None, 1.0
    for emp_id, dists in emp_distances.items():
        avg = float(np.mean(dists))
        if avg < best_avg:
            best_avg = avg
            best_emp = emp_id

    if best_emp is not None and best_avg <= tolerance:
        confidence = round((1 - best_avg) * 100, 1)
        return best_emp, confidence
    return None, 0.0
