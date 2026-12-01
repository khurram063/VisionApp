"""Animated stick-figure demonstration shown before each exercise.

For every exercise two keyframe poses (start/mid) are defined; the figure
is interpolated between them in a loop, and the motion path of the key
moving joints is drawn as arrows so the user can mimic the movement.
"""
from __future__ import annotations

import math
import time

import cv2

from .geometry import (
    LEFT_ANKLE,
    LEFT_ELBOW,
    LEFT_HIP,
    LEFT_KNEE,
    LEFT_SHOULDER,
    LEFT_WRIST,
    NOSE,
    RIGHT_ANKLE,
    RIGHT_ELBOW,
    RIGHT_HIP,
    RIGHT_KNEE,
    RIGHT_SHOULDER,
    RIGHT_WRIST,
)

GREEN = (80, 220, 80)
WHITE = (240, 240, 240)
YELLOW = (60, 220, 240)

DEMO_CONNECTIONS = (
    (LEFT_SHOULDER, RIGHT_SHOULDER),
    (LEFT_SHOULDER, LEFT_ELBOW), (LEFT_ELBOW, LEFT_WRIST),
    (RIGHT_SHOULDER, RIGHT_ELBOW), (RIGHT_ELBOW, RIGHT_WRIST),
    (LEFT_SHOULDER, LEFT_HIP), (RIGHT_SHOULDER, RIGHT_HIP),
    (LEFT_HIP, RIGHT_HIP),
    (LEFT_HIP, LEFT_KNEE), (LEFT_KNEE, LEFT_ANKLE),
    (RIGHT_HIP, RIGHT_KNEE), (RIGHT_KNEE, RIGHT_ANKLE),
)

# Each entry: (start pose, mid pose, joints whose motion path is drawn).
# Poses are {landmark index: (x, y)} in 0..1 demo-panel coordinates.
_ARMS_DOWN = {
    NOSE: (0.5, 0.1),
    LEFT_SHOULDER: (0.38, 0.24), RIGHT_SHOULDER: (0.62, 0.24),
    LEFT_ELBOW: (0.35, 0.4), RIGHT_ELBOW: (0.65, 0.4),
    LEFT_WRIST: (0.34, 0.55), RIGHT_WRIST: (0.66, 0.55),
    LEFT_HIP: (0.43, 0.55), RIGHT_HIP: (0.57, 0.55),
    LEFT_KNEE: (0.43, 0.75), RIGHT_KNEE: (0.57, 0.75),
    LEFT_ANKLE: (0.43, 0.94), RIGHT_ANKLE: (0.57, 0.94),
}
_ARMS_UP = {**_ARMS_DOWN,
    LEFT_ELBOW: (0.33, 0.14), RIGHT_ELBOW: (0.67, 0.14),
    LEFT_WRIST: (0.34, 0.02), RIGHT_WRIST: (0.66, 0.02),
}

_STAND_SIDE = {
    NOSE: (0.42, 0.1),
    LEFT_SHOULDER: (0.5, 0.24), RIGHT_SHOULDER: (0.5, 0.24),
    LEFT_ELBOW: (0.5, 0.38), RIGHT_ELBOW: (0.5, 0.38),
    LEFT_WRIST: (0.5, 0.52), RIGHT_WRIST: (0.5, 0.52),
    LEFT_HIP: (0.5, 0.55), RIGHT_HIP: (0.5, 0.55),
    LEFT_KNEE: (0.5, 0.75), RIGHT_KNEE: (0.5, 0.75),
    LEFT_ANKLE: (0.5, 0.94), RIGHT_ANKLE: (0.5, 0.94),
}
_SQUAT_SIDE = {**_STAND_SIDE,
    NOSE: (0.33, 0.34),
    LEFT_SHOULDER: (0.4, 0.47), RIGHT_SHOULDER: (0.4, 0.47),
    LEFT_ELBOW: (0.3, 0.52), RIGHT_ELBOW: (0.3, 0.52),
    LEFT_WRIST: (0.22, 0.5), RIGHT_WRIST: (0.22, 0.5),
    LEFT_HIP: (0.55, 0.72), RIGHT_HIP: (0.55, 0.72),
    LEFT_KNEE: (0.38, 0.76), RIGHT_KNEE: (0.38, 0.76),
    LEFT_ANKLE: (0.44, 0.94), RIGHT_ANKLE: (0.44, 0.94),
}

_PUSHUP_UP = {
    NOSE: (0.12, 0.5),
    LEFT_SHOULDER: (0.24, 0.56), RIGHT_SHOULDER: (0.24, 0.56),
    LEFT_ELBOW: (0.24, 0.72), RIGHT_ELBOW: (0.24, 0.72),
    LEFT_WRIST: (0.24, 0.9), RIGHT_WRIST: (0.24, 0.9),
    LEFT_HIP: (0.55, 0.64), RIGHT_HIP: (0.55, 0.64),
    LEFT_KNEE: (0.7, 0.7), RIGHT_KNEE: (0.7, 0.7),
    LEFT_ANKLE: (0.86, 0.76), RIGHT_ANKLE: (0.86, 0.76),
}
_PUSHUP_DOWN = {**_PUSHUP_UP,
    NOSE: (0.12, 0.72),
    LEFT_SHOULDER: (0.24, 0.8), RIGHT_SHOULDER: (0.24, 0.8),
    LEFT_ELBOW: (0.33, 0.86), RIGHT_ELBOW: (0.33, 0.86),
    LEFT_HIP: (0.55, 0.78), RIGHT_HIP: (0.55, 0.78),
    LEFT_KNEE: (0.7, 0.78), RIGHT_KNEE: (0.7, 0.78),
    LEFT_ANKLE: (0.86, 0.78), RIGHT_ANKLE: (0.86, 0.78),
}

_LYING = {
    NOSE: (0.14, 0.72),
    LEFT_SHOULDER: (0.22, 0.78), RIGHT_SHOULDER: (0.22, 0.78),
    LEFT_ELBOW: (0.3, 0.76), RIGHT_ELBOW: (0.3, 0.76),
    LEFT_WRIST: (0.38, 0.74), RIGHT_WRIST: (0.38, 0.74),
    LEFT_HIP: (0.5, 0.84), RIGHT_HIP: (0.5, 0.84),
    LEFT_KNEE: (0.64, 0.64), RIGHT_KNEE: (0.64, 0.64),
    LEFT_ANKLE: (0.74, 0.88), RIGHT_ANKLE: (0.74, 0.88),
}
_SITUP_UP = {**_LYING,
    NOSE: (0.4, 0.48),
    LEFT_SHOULDER: (0.42, 0.56), RIGHT_SHOULDER: (0.42, 0.56),
    LEFT_ELBOW: (0.5, 0.6), RIGHT_ELBOW: (0.5, 0.6),
    LEFT_WRIST: (0.58, 0.62), RIGHT_WRIST: (0.58, 0.62),
}

_JACK_DOWN = {
    NOSE: (0.5, 0.1),
    LEFT_SHOULDER: (0.38, 0.24), RIGHT_SHOULDER: (0.62, 0.24),
    LEFT_ELBOW: (0.35, 0.4), RIGHT_ELBOW: (0.65, 0.4),
    LEFT_WRIST: (0.34, 0.55), RIGHT_WRIST: (0.66, 0.55),
    LEFT_HIP: (0.43, 0.55), RIGHT_HIP: (0.57, 0.55),
    LEFT_KNEE: (0.45, 0.75), RIGHT_KNEE: (0.55, 0.75),
    LEFT_ANKLE: (0.46, 0.94), RIGHT_ANKLE: (0.54, 0.94),
}
_JACK_UP = {**_JACK_DOWN,
    LEFT_ELBOW: (0.3, 0.14), RIGHT_ELBOW: (0.7, 0.14),
    LEFT_WRIST: (0.38, 0.02), RIGHT_WRIST: (0.62, 0.02),
    LEFT_KNEE: (0.36, 0.75), RIGHT_KNEE: (0.64, 0.75),
    LEFT_ANKLE: (0.28, 0.94), RIGHT_ANKLE: (0.72, 0.94),
}

_SITTING_CHAIR = {
    NOSE: (0.33, 0.3),
    LEFT_SHOULDER: (0.4, 0.42), RIGHT_SHOULDER: (0.4, 0.42),
    LEFT_ELBOW: (0.42, 0.54), RIGHT_ELBOW: (0.42, 0.54),
    LEFT_WRIST: (0.52, 0.58), RIGHT_WRIST: (0.52, 0.58),
    LEFT_HIP: (0.42, 0.64), RIGHT_HIP: (0.42, 0.64),
    LEFT_KNEE: (0.6, 0.66), RIGHT_KNEE: (0.6, 0.66),
    LEFT_ANKLE: (0.58, 0.92), RIGHT_ANKLE: (0.58, 0.92),
}

DEMO_KEYFRAMES = {
    "Arm Raises": (_ARMS_DOWN, _ARMS_UP, (LEFT_WRIST, RIGHT_WRIST)),
    "Squats": (_STAND_SIDE, _SQUAT_SIDE, (LEFT_HIP,)),
    "Push-ups": (_PUSHUP_UP, _PUSHUP_DOWN, (LEFT_SHOULDER,)),
    "Sit-ups": (_LYING, _SITUP_UP, (LEFT_SHOULDER,)),
    "Jumping Jacks": (_JACK_DOWN, _JACK_UP,
                      (LEFT_WRIST, RIGHT_WRIST, LEFT_ANKLE, RIGHT_ANKLE)),
    "Sit to Stand": (_SITTING_CHAIR, _STAND_SIDE, (LEFT_HIP,)),
}


class DemoPlayer:
    """Draws the looping exercise demonstration panel onto a frame."""

    PERIOD = 2.4  # seconds for one full demo rep

    def draw(self, frame, exercise_name: str, remaining: float) -> None:
        keyframes = DEMO_KEYFRAMES.get(exercise_name)
        if keyframes is None:
            return
        start_pose, mid_pose, trace_joints = keyframes
        h, w = frame.shape[:2]
        pw, ph = int(w * 0.42), int(h * 0.66)
        x0, y0 = w - pw - 16, int(h * 0.16)

        # Dark panel background
        overlay = frame.copy()
        cv2.rectangle(overlay, (x0, y0), (x0 + pw, y0 + ph), (20, 20, 20), -1)
        cv2.addWeighted(overlay, 0.78, frame, 0.22, 0, frame)
        cv2.rectangle(frame, (x0, y0), (x0 + pw, y0 + ph), YELLOW, 2)

        def map_pt(p):
            return (x0 + int(p[0] * pw * 0.9 + pw * 0.05),
                    y0 + int(p[1] * ph * 0.78 + ph * 0.12))

        # Motion path arrows for the key moving joints
        for j in trace_joints:
            a, b = map_pt(start_pose[j]), map_pt(mid_pose[j])
            cv2.arrowedLine(frame, a, b, YELLOW, 2, tipLength=0.12)
            cv2.arrowedLine(frame, b, a, YELLOW, 2, tipLength=0.12)

        # Interpolated stick figure
        phase = (1 - math.cos(2 * math.pi * time.monotonic() / self.PERIOD)) / 2
        pts = {
            i: map_pt((
                start_pose[i][0] + (mid_pose[i][0] - start_pose[i][0]) * phase,
                start_pose[i][1] + (mid_pose[i][1] - start_pose[i][1]) * phase,
            ))
            for i in start_pose
        }
        for a, b in DEMO_CONNECTIONS:
            cv2.line(frame, pts[a], pts[b], GREEN, 3)
        neck = ((pts[LEFT_SHOULDER][0] + pts[RIGHT_SHOULDER][0]) // 2,
                (pts[LEFT_SHOULDER][1] + pts[RIGHT_SHOULDER][1]) // 2)
        cv2.line(frame, pts[NOSE], neck, GREEN, 3)
        cv2.circle(frame, pts[NOSE], max(6, pw // 28), GREEN, 3)  # head
        for j in trace_joints:
            cv2.circle(frame, pts[j], 6, YELLOW, -1)

        cv2.putText(frame, f"DEMO: {exercise_name}", (x0 + 10, y0 + 26),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, YELLOW, 2)
        cv2.putText(frame, f"Starting in {max(0.0, remaining):.0f}s",
                    (x0 + 10, y0 + ph - 34), cv2.FONT_HERSHEY_SIMPLEX, 0.6, WHITE, 2)
        cv2.putText(frame, "SPACE: skip demo", (x0 + 10, y0 + ph - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, WHITE, 1)
