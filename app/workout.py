"""Workout routine: ordered exercises, auto-advance with a rest period.

All methods return a list of sentences for the speaker, keeping speech
decisions testable and main.py thin.
"""
from __future__ import annotations

from .rep_counter import RepCounter


class WorkoutSession:
    def __init__(self, items, rest_seconds: float = 6.0,
                 show_demo: bool = False, demo_seconds: float = 6.0):
        """``items``: list of (detector_class, reps) in workout order."""
        self._items = [(cls, int(reps)) for cls, reps in items]
        self.rest_seconds = rest_seconds
        self.show_demo = show_demo
        self.demo_seconds = demo_seconds
        self.index = 0
        cls, reps = self._items[0]
        self.detector = cls()
        self.counter = RepCounter(reps)
        self._switch_at: float | None = None
        self._demo_until: float | None = None
        self._demo_pending = show_demo  # demo for the first exercise
        self.workout_done = False

    @property
    def target(self) -> int:
        return self.counter.target

    # -- state queries -------------------------------------------------------
    @property
    def active(self) -> bool:
        """True when reps should be detected (not demo/rest/finished)."""
        return (not self.workout_done and self._switch_at is None
                and not self.in_demo)

    @property
    def resting(self) -> bool:
        return self._switch_at is not None

    @property
    def in_demo(self) -> bool:
        return self._demo_until is not None or self._demo_pending

    def demo_remaining(self, now: float) -> float:
        return max(0.0, self._demo_until - now) if self._demo_until is not None else 0.0

    def rest_remaining(self, now: float) -> float:
        return max(0.0, self._switch_at - now) if self._switch_at is not None else 0.0

    @property
    def next_name(self) -> str | None:
        if self._switch_at is not None and self.index + 1 < len(self._items):
            return self._items[self.index + 1][0].name
        return None

    # -- events --------------------------------------------------------------
    def register_rep(self, now: float) -> list:
        """Record a completed rep; returns sentences to speak."""
        event = self.counter.register_rep()
        if event is None:
            return []
        if not event.completed:
            return [str(event.count)]
        lines = [
            f"{event.count}. Yes, you completed the exercise: {self.detector.name}."
        ]
        if self.index + 1 < len(self._items):
            nxt, nxt_reps = self._items[self.index + 1]
            lines.append(
                f"Next exercise: {nxt.name}, {nxt_reps} reps. {nxt.position_hint}. "
                "Get ready."
            )
            self._switch_at = now + self.rest_seconds
        else:
            lines.append("Congratulations! You completed all exercises. Great workout!")
            self.workout_done = True
        return lines

    def tick(self, now: float) -> list:
        """Drive demo and rest transitions; returns sentences to speak."""
        if self._demo_pending:
            self._demo_pending = False
            self._demo_until = now + self.demo_seconds
            return [f"Watch the demonstration for {self.detector.name}."]
        if self._demo_until is not None:
            if now < self._demo_until:
                return []
            self._demo_until = None
            return [self._start_line()]
        if self._switch_at is None or now < self._switch_at:
            return []
        self._switch_at = None
        self.index += 1
        cls, reps = self._items[self.index]
        self.detector = cls()
        self.counter = RepCounter(reps)
        if self.show_demo:
            self._demo_until = now + self.demo_seconds
            return [f"Watch the demonstration for {self.detector.name}."]
        return [f"Start {self.detector.name} now."]

    def skip_demo(self, now: float) -> list:
        """Skip the running demo (SPACE key)."""
        if not self.in_demo:
            return []
        self._demo_pending = False
        self._demo_until = None
        return [self._start_line()]

    def _start_line(self) -> str:
        reps = self.target
        plural = "s" if reps != 1 else ""
        return (f"Now it's your turn. Start {self.detector.name}. "
                f"Target {reps} rep{plural}.")

    def select(self, index: int) -> list:
        """Manually jump to an exercise (keyboard keys 1-9)."""
        self._switch_at = None
        self._demo_until = None
        self.workout_done = False
        self.index = index
        cls, reps = self._items[index]
        self.detector = cls()
        self.counter = RepCounter(reps)
        self._demo_pending = self.show_demo  # replay demo for the new exercise
        return [f"Switched to {self.detector.name}. Target {self.target} reps."]

    @property
    def exercise_count(self) -> int:
        return len(self._items)

    def reset(self) -> list:
        """Reset the current exercise session (key r); does not replay the demo."""
        self._switch_at = None
        self._demo_until = None
        self._demo_pending = False
        self.workout_done = False
        self.detector.reset()
        self.counter.reset()
        return [f"Counter reset. {self.detector.name}."]
