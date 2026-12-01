"""Base class: two-phase finite-state machine for rep counting.

A rep is counted on a full START -> MID -> START cycle. Subclasses implement
``classify`` which maps (smoothed) landmarks to 'start', 'mid', or None
(None = ambiguous zone between hysteresis thresholds; state is kept).

Detectors also record their key metrics over a sliding time window (via
``_track``) so ``feedback()`` can diagnose the user's most likely form
mistake on demand.
"""
from __future__ import annotations

import time
from collections import deque

from ..geometry import visible


class ExerciseDetector:
    name = "exercise"
    position_hint = ""
    #: landmarks that must be visible for a frame to be considered
    required_landmarks: tuple = ()
    #: minimum seconds between state transitions (debounce)
    min_transition_interval = 0.4
    visibility_threshold = 0.6
    #: sliding window (seconds) used by feedback() to judge recent form
    feedback_window = 8.0

    def __init__(self):
        self.state = "start"
        self.reached_mid = False
        self._last_transition = 0.0
        self._history: dict = {}
        self._now = 0.0

    # -- subclass API ------------------------------------------------------
    def classify(self, landmarks):
        """Return 'start', 'mid', or None for the current frame."""
        raise NotImplementedError

    def feedback(self):
        """Most likely current form mistake as a sentence, or None if OK."""
        return None

    def _track(self, name: str, value: float) -> None:
        """Record a metric sample for feedback diagnosis."""
        dq = self._history.setdefault(name, deque())
        dq.append((self._now, value))
        cutoff = self._now - self.feedback_window - 2.0
        while dq and dq[0][0] < cutoff:
            dq.popleft()

    def _minmax(self, name: str):
        """(min, max) of a tracked metric over the feedback window, or None."""
        dq = self._history.get(name)
        if not dq:
            return None
        cutoff = self._now - self.feedback_window
        vals = [v for t, v in dq if t >= cutoff]
        if not vals:
            return None
        return min(vals), max(vals)

    def reset(self) -> None:
        self.state = "start"
        self.reached_mid = False
        self._last_transition = 0.0
        self._history.clear()

    # -- main entry --------------------------------------------------------
    def update(self, landmarks, now: float | None = None) -> bool:
        """Feed one frame of landmarks; return True when a rep completes."""
        if now is None:
            now = time.monotonic()
        if landmarks is None:
            return False
        if not visible(landmarks, self.required_landmarks, self.visibility_threshold):
            return False

        self._now = now  # timestamp for metric tracking inside classify()
        phase = self.classify(landmarks)
        if phase is None or phase == self.state:
            return False
        if now - self._last_transition < self.min_transition_interval:
            return False

        self._last_transition = now
        self.state = phase
        if phase == "mid":
            self.reached_mid = True
            return False
        # phase == 'start': rep completes only if we actually reached mid
        if self.reached_mid:
            self.reached_mid = False
            return True
        return False
