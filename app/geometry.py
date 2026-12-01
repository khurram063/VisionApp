"""Joint-angle math, smoothing, and landmark index constants."""
from __future__ import annotations

import math
from collections import deque

# MediaPipe Pose landmark indices (33-landmark model)
NOSE = 0
LEFT_SHOULDER = 11
RIGHT_SHOULDER = 12
LEFT_ELBOW = 13
RIGHT_ELBOW = 14
LEFT_WRIST = 15
RIGHT_WRIST = 16
LEFT_HIP = 23
RIGHT_HIP = 24
LEFT_KNEE = 25
RIGHT_KNEE = 26
LEFT_ANKLE = 27
RIGHT_ANKLE = 28


def angle(a, b, c) -> float:
    """Angle in degrees at vertex ``b`` formed by points ``a`` and ``c``.

    Points are any objects with ``x`` and ``y`` attributes (normalized coords).
    Returns a value in [0, 180].
    """
    v1 = (a.x - b.x, a.y - b.y)
    v2 = (c.x - b.x, c.y - b.y)
    n1 = math.hypot(*v1)
    n2 = math.hypot(*v2)
    if n1 == 0.0 or n2 == 0.0:
        return 180.0
    cos = (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)
    cos = max(-1.0, min(1.0, cos))
    return math.degrees(math.acos(cos))


def torso_tilt_from_vertical(shoulder, hip) -> float:
    """Degrees the shoulder->hip line deviates from vertical (0 = upright)."""
    dx = shoulder.x - hip.x
    dy = shoulder.y - hip.y
    if dx == 0.0 and dy == 0.0:
        return 0.0
    return math.degrees(math.atan2(abs(dx), abs(dy)))


def hip_drop_ratio(hip, knee, ankle) -> float:
    """Hip-to-knee height over shin length: ~1.0 standing, ~0 squatting/seated.

    Robust to front views, where the projected knee angle barely changes.
    """
    shin = ankle.y - knee.y
    if shin < 0.05:  # leg horizontal/implausible; treat as not dropped
        return 10.0
    return (knee.y - hip.y) / shin


class MovingAverage:
    """Simple moving average over the last ``window`` samples."""

    def __init__(self, window: int = 5):
        self._buf: deque = deque(maxlen=window)

    def update(self, value: float) -> float:
        self._buf.append(value)
        return sum(self._buf) / len(self._buf)

    def reset(self) -> None:
        self._buf.clear()


def visible(landmarks, indices, threshold: float = 0.6) -> bool:
    """True when every landmark in ``indices`` has visibility above threshold.

    Landmarks lacking a usable visibility score are treated as visible.
    """
    for i in indices:
        v = getattr(landmarks[i], "visibility", None)
        if v is not None and v < threshold:
            return False
    return True
