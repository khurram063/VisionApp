"""Sit-ups: LYING (torso flat) -> UP (torso raised toward knees)."""
from __future__ import annotations

from ..geometry import (
    LEFT_HIP,
    LEFT_KNEE,
    LEFT_SHOULDER,
    RIGHT_HIP,
    RIGHT_KNEE,
    RIGHT_SHOULDER,
    MovingAverage,
    angle,
)
from .base import ExerciseDetector


class SitupDetector(ExerciseDetector):
    name = "Sit-ups"
    position_hint = "Turn sideways to the camera, whole body in view"
    required_landmarks = (
        LEFT_SHOULDER, RIGHT_SHOULDER,
        LEFT_HIP, RIGHT_HIP,
        LEFT_KNEE, RIGHT_KNEE,
    )

    LYING_ANGLE = 130.0  # hip angle above this = lying flat
    UP_ANGLE = 80.0      # hip angle below this = torso raised

    def __init__(self):
        super().__init__()
        self._hip = MovingAverage(5)

    def reset(self) -> None:
        super().reset()
        self._hip.reset()

    def classify(self, lms):
        left = angle(lms[LEFT_SHOULDER], lms[LEFT_HIP], lms[LEFT_KNEE])
        right = angle(lms[RIGHT_SHOULDER], lms[RIGHT_HIP], lms[RIGHT_KNEE])
        hip = self._hip.update((left + right) / 2.0)
        self._track("hip", hip)

        if hip > self.LYING_ANGLE:
            return "start"
        if hip < self.UP_ANGLE:
            return "mid"
        return None

    def feedback(self):
        hip = self._minmax("hip")
        if hip is None:
            return None
        if hip[0] > self.UP_ANGLE:
            return "Come up higher. Lift your torso toward your knees."
        if hip[1] < self.LYING_ANGLE:
            return "Lie back down fully between reps."
        return None
