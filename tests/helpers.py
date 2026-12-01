"""Shared helpers: build synthetic 33-landmark poses for detector tests."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Landmark:
    x: float
    y: float
    z: float = 0.0
    visibility: float = 1.0


def make_pose(overrides: dict, visibility: float = 1.0) -> list:
    """A 33-landmark list, defaulting to (0.5, 0.5), with ``overrides``.

    ``overrides`` maps landmark index -> (x, y).
    """
    lms = [Landmark(0.5, 0.5, visibility=visibility) for _ in range(33)]
    for idx, (x, y) in overrides.items():
        lms[idx] = Landmark(x, y, visibility=visibility)
    return lms


def feed(detector, landmarks, frames: int, t0: float, dt: float = 0.2):
    """Feed the same pose for ``frames`` frames; return (reps, next_t)."""
    reps = 0
    t = t0
    for _ in range(frames):
        if detector.update(landmarks, now=t):
            reps += 1
        t += dt
    return reps, t
