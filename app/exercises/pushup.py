"""Push-ups: UP (arms extended, body horizontal) -> DOWN (elbows bent)."""
from __future__ import annotations

from ..geometry import (
    LEFT_ELBOW,
    LEFT_HIP,
    LEFT_SHOULDER,
    LEFT_WRIST,
    RIGHT_ELBOW,
    RIGHT_HIP,
    RIGHT_SHOULDER,
    RIGHT_WRIST,
    MovingAverage,
    angle,
)
from .base import ExerciseDetector


class PushupDetector(ExerciseDetector):
    name = "Push-ups"
    position_hint = "Turn sideways to the camera, whole body in view"
    required_landmarks = (
        LEFT_SHOULDER, RIGHT_SHOULDER,
        LEFT_ELBOW, RIGHT_ELBOW,
        LEFT_WRIST, RIGHT_WRIST,
        LEFT_HIP, RIGHT_HIP,
    )

    UP_ANGLE = 150.0      # elbow angle above this = arms extended
    DOWN_ANGLE = 100.0    # elbow angle below this = bottom of push-up
    MAX_BODY_DROP = 0.18  # |shoulder_y - hip_y| must stay small (horizontal body)

    def __init__(self):
        super().__init__()
        self._elbow = MovingAverage(5)

    def reset(self) -> None:
        super().reset()
        self._elbow.reset()

    def _horizontal(self, lms) -> bool:
        shoulder_y = (lms[LEFT_SHOULDER].y + lms[RIGHT_SHOULDER].y) / 2.0
        hip_y = (lms[LEFT_HIP].y + lms[RIGHT_HIP].y) / 2.0
        return abs(shoulder_y - hip_y) < self.MAX_BODY_DROP

    def classify(self, lms):
        left = angle(lms[LEFT_SHOULDER], lms[LEFT_ELBOW], lms[LEFT_WRIST])
        right = angle(lms[RIGHT_SHOULDER], lms[RIGHT_ELBOW], lms[RIGHT_WRIST])
        elbow = self._elbow.update((left + right) / 2.0)
        horizontal = self._horizontal(lms)

        self._track("elbow", elbow)
        self._track("horizontal", 1.0 if horizontal else 0.0)

        if not horizontal:
            return None
        if elbow > self.UP_ANGLE:
            return "start"
        if elbow < self.DOWN_ANGLE:
            return "mid"
        return None

    def feedback(self):
        horizontal = self._minmax("horizontal")
        if horizontal is None:
            return None
        if horizontal[1] < 0.5:
            return "Get into a straight plank position, body horizontal to the floor."
        elbow = self._minmax("elbow")
        if elbow is None:
            return None
        if elbow[0] > self.DOWN_ANGLE:
            return "Go lower. Bend your elbows until your chest is near the floor."
        if elbow[1] < self.UP_ANGLE:
            return "Push all the way up until your arms are straight."
        if horizontal[0] < 0.5:
            return "Keep your body straight during the whole push-up."
        return None
