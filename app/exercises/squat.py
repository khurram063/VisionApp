"""Squats: STANDING -> SQUAT, detected by knee angle OR hip drop.

When facing the camera, the knee bend happens toward the lens, so the 2D
knee angle barely changes. The hip-drop ratio (hip-to-knee height vs. shin
length) catches front-view squats; the knee angle catches side-view squats.
"""
from __future__ import annotations

from ..geometry import (
    LEFT_ANKLE,
    LEFT_HIP,
    LEFT_KNEE,
    LEFT_SHOULDER,
    RIGHT_ANKLE,
    RIGHT_HIP,
    RIGHT_KNEE,
    RIGHT_SHOULDER,
    MovingAverage,
    angle,
    hip_drop_ratio,
    torso_tilt_from_vertical,
)
from .base import ExerciseDetector


class SquatDetector(ExerciseDetector):
    name = "Squats"
    position_hint = "Face the camera, full body in view"
    required_landmarks = (
        LEFT_SHOULDER, RIGHT_SHOULDER,
        LEFT_HIP, RIGHT_HIP,
        LEFT_KNEE, RIGHT_KNEE,
        LEFT_ANKLE, RIGHT_ANKLE,
    )

    STAND_ANGLE = 155.0    # knee angle above this = legs straight
    SQUAT_ANGLE = 125.0    # knee angle below this = squat depth reached
    STAND_RATIO = 0.75     # hip-drop ratio above this = standing tall
    DEEP_RATIO = 0.45      # hip-drop ratio below this = hips dropped (squat)
    MAX_TORSO_TILT = 65.0  # allow the natural forward lean of a squat

    def __init__(self):
        super().__init__()
        self._knee = MovingAverage(5)
        self._ratio = MovingAverage(5)

    def reset(self) -> None:
        super().reset()
        self._knee.reset()
        self._ratio.reset()

    @staticmethod
    def _hip_drop_ratio(hip, knee, ankle) -> float:
        return hip_drop_ratio(hip, knee, ankle)

    def classify(self, lms):
        knee = self._knee.update((
            angle(lms[LEFT_HIP], lms[LEFT_KNEE], lms[LEFT_ANKLE])
            + angle(lms[RIGHT_HIP], lms[RIGHT_KNEE], lms[RIGHT_ANKLE])
        ) / 2.0)
        ratio = self._ratio.update((
            self._hip_drop_ratio(lms[LEFT_HIP], lms[LEFT_KNEE], lms[LEFT_ANKLE])
            + self._hip_drop_ratio(lms[RIGHT_HIP], lms[RIGHT_KNEE], lms[RIGHT_ANKLE])
        ) / 2.0)

        tilt_l = torso_tilt_from_vertical(lms[LEFT_SHOULDER], lms[LEFT_HIP])
        tilt_r = torso_tilt_from_vertical(lms[RIGHT_SHOULDER], lms[RIGHT_HIP])
        torso_ok = (tilt_l + tilt_r) / 2.0 < self.MAX_TORSO_TILT

        self._track("knee", knee)
        self._track("ratio", ratio)
        self._track("tilt", (tilt_l + tilt_r) / 2.0)

        if (knee < self.SQUAT_ANGLE or ratio < self.DEEP_RATIO) and torso_ok:
            return "mid"
        if knee > self.STAND_ANGLE and ratio > self.STAND_RATIO:
            return "start"
        return None

    def feedback(self):
        knee = self._minmax("knee")
        ratio = self._minmax("ratio")
        if knee is None or ratio is None:
            return None
        deep_enough = knee[0] < self.SQUAT_ANGLE or ratio[0] < self.DEEP_RATIO
        if not deep_enough:
            return "Go lower. Bend your knees more and drop your hips."
        tilt = self._minmax("tilt")
        if tilt and tilt[1] > self.MAX_TORSO_TILT:
            return "Keep your chest up. You are leaning too far forward."
        if knee[1] < self.STAND_ANGLE:
            return "Stand up fully and straighten your legs between reps."
        return None
