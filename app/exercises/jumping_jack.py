"""Jumping jacks: arms at sides + feet together -> arms overhead + feet apart."""
from __future__ import annotations

from ..geometry import (
    LEFT_ANKLE,
    LEFT_SHOULDER,
    LEFT_WRIST,
    NOSE,
    RIGHT_ANKLE,
    RIGHT_SHOULDER,
    RIGHT_WRIST,
    MovingAverage,
)
from .base import ExerciseDetector


class JumpingJackDetector(ExerciseDetector):
    name = "Jumping Jacks"
    position_hint = "Face the camera, full body in view"
    required_landmarks = (
        NOSE,
        LEFT_SHOULDER, RIGHT_SHOULDER,
        LEFT_WRIST, RIGHT_WRIST,
        LEFT_ANKLE, RIGHT_ANKLE,
    )
    # jumping jacks are fast; allow quicker state transitions than the default
    min_transition_interval = 0.25

    SPREAD_APART = 1.6     # ankle spread / shoulder width above this = feet apart
    SPREAD_TOGETHER = 1.2  # below this = feet together

    def __init__(self):
        super().__init__()
        self._spread = MovingAverage(3)  # short window to keep up with fast reps

    def reset(self) -> None:
        super().reset()
        self._spread.reset()

    def classify(self, lms):
        shoulder_width = abs(lms[LEFT_SHOULDER].x - lms[RIGHT_SHOULDER].x)
        ankle_spread = abs(lms[LEFT_ANKLE].x - lms[RIGHT_ANKLE].x)
        spread = self._spread.update(ankle_spread / max(shoulder_width, 0.05))

        wrists_up = (
            lms[LEFT_WRIST].y < lms[NOSE].y and lms[RIGHT_WRIST].y < lms[NOSE].y
        )
        wrists_down = (
            lms[LEFT_WRIST].y > lms[LEFT_SHOULDER].y
            and lms[RIGHT_WRIST].y > lms[RIGHT_SHOULDER].y
        )

        self._track("spread", spread)
        self._track("wrists_up", 1.0 if wrists_up else 0.0)

        if wrists_up and spread > self.SPREAD_APART:
            return "mid"
        if wrists_down and spread < self.SPREAD_TOGETHER:
            return "start"
        return None

    def feedback(self):
        spread = self._minmax("spread")
        if spread is None:
            return None
        if spread[1] < self.SPREAD_APART:
            return "Jump your feet wider apart."
        wrists = self._minmax("wrists_up")
        if not wrists or wrists[1] < 0.5:
            return "Swing your arms all the way above your head."
        if spread[0] > self.SPREAD_TOGETHER:
            return "Bring your feet back together between jumps."
        return None
