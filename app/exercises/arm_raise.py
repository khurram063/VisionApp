"""Raising both arms: DOWN (arms at sides) -> UP (both wrists above nose)."""
from __future__ import annotations

from ..geometry import (
    LEFT_ELBOW,
    LEFT_HIP,
    LEFT_SHOULDER,
    LEFT_WRIST,
    NOSE,
    RIGHT_ELBOW,
    RIGHT_HIP,
    RIGHT_SHOULDER,
    RIGHT_WRIST,
    MovingAverage,
    angle,
)
from .base import ExerciseDetector


class ArmRaiseDetector(ExerciseDetector):
    name = "Arm Raises"
    position_hint = "Face the camera, full upper body in view"
    required_landmarks = (
        NOSE,
        LEFT_SHOULDER, RIGHT_SHOULDER,
        LEFT_ELBOW, RIGHT_ELBOW,
        LEFT_WRIST, RIGHT_WRIST,
        LEFT_HIP, RIGHT_HIP,
    )

    DOWN_ANGLE = 40.0   # shoulder angle below this = arms at sides
    UP_ANGLE = 140.0    # shoulder angle above this = arms raised

    def __init__(self):
        super().__init__()
        self._left = MovingAverage(5)
        self._right = MovingAverage(5)

    def reset(self) -> None:
        super().reset()
        self._left.reset()
        self._right.reset()

    def classify(self, lms):
        left = self._left.update(angle(lms[LEFT_HIP], lms[LEFT_SHOULDER], lms[LEFT_ELBOW]))
        right = self._right.update(angle(lms[RIGHT_HIP], lms[RIGHT_SHOULDER], lms[RIGHT_ELBOW]))
        wrists_up = (
            lms[LEFT_WRIST].y < lms[NOSE].y and lms[RIGHT_WRIST].y < lms[NOSE].y
        )
        self._track("arm_angle", min(left, right))
        self._track("wrists_up", 1.0 if wrists_up else 0.0)
        if left > self.UP_ANGLE and right > self.UP_ANGLE and wrists_up:
            return "mid"
        if left < self.DOWN_ANGLE and right < self.DOWN_ANGLE and not wrists_up:
            return "start"
        return None

    def feedback(self):
        arm = self._minmax("arm_angle")
        if arm is None:
            return None
        low, high = arm
        if high < self.UP_ANGLE:
            return "Raise both arms higher, all the way above your head."
        wrists = self._minmax("wrists_up")
        if not wrists or wrists[1] < 0.5:
            return "Lift your hands above your head."
        if low > self.DOWN_ANGLE:
            return "Lower your arms fully to your sides between reps."
        return None
