"""Sit-to-Stand: SEATED (hips at knee level) -> STANDING (legs straight).

Works from a chair: a rep is one full stand-up followed by sitting back down.
Uses knee angle (side view) plus the hip-drop ratio (front view, where the
projected knee angle barely changes).
"""
from __future__ import annotations

from ..geometry import (
    LEFT_ANKLE,
    LEFT_HIP,
    LEFT_KNEE,
    RIGHT_ANKLE,
    RIGHT_HIP,
    RIGHT_KNEE,
    MovingAverage,
    angle,
    hip_drop_ratio,
)
from .base import ExerciseDetector


class SitToStandDetector(ExerciseDetector):
    name = "Sit to Stand"
    position_hint = "Sit on a chair, full body in view"
    required_landmarks = (
        LEFT_HIP, RIGHT_HIP,
        LEFT_KNEE, RIGHT_KNEE,
        LEFT_ANKLE, RIGHT_ANKLE,
    )

    SIT_ANGLE = 120.0    # knee angle below this = seated
    SIT_RATIO = 0.5      # hip-drop ratio below this = seated
    STAND_ANGLE = 155.0  # knee angle above this = legs straight
    STAND_RATIO = 0.8    # hip-drop ratio above this = hips high

    def __init__(self):
        super().__init__()
        self._knee = MovingAverage(5)
        self._ratio = MovingAverage(5)

    def reset(self) -> None:
        super().reset()
        self._knee.reset()
        self._ratio.reset()

    def classify(self, lms):
        knee = self._knee.update((
            angle(lms[LEFT_HIP], lms[LEFT_KNEE], lms[LEFT_ANKLE])
            + angle(lms[RIGHT_HIP], lms[RIGHT_KNEE], lms[RIGHT_ANKLE])
        ) / 2.0)
        ratio = self._ratio.update((
            hip_drop_ratio(lms[LEFT_HIP], lms[LEFT_KNEE], lms[LEFT_ANKLE])
            + hip_drop_ratio(lms[RIGHT_HIP], lms[RIGHT_KNEE], lms[RIGHT_ANKLE])
        ) / 2.0)

        self._track("knee", knee)
        self._track("ratio", ratio)

        if knee < self.SIT_ANGLE or ratio < self.SIT_RATIO:
            return "start"  # seated
        if knee > self.STAND_ANGLE and ratio > self.STAND_RATIO:
            return "mid"    # standing tall
        return None

    def feedback(self):
        knee = self._minmax("knee")
        ratio = self._minmax("ratio")
        if knee is None or ratio is None:
            return None
        if knee[1] < self.STAND_ANGLE or ratio[1] < self.STAND_RATIO:
            return "Stand up fully. Straighten your legs completely."
        if knee[0] > self.SIT_ANGLE and ratio[0] > self.SIT_RATIO:
            return "Sit back down fully to finish the rep."
        return None
