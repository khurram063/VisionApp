"""Per-session rep counting with target tracking."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RepEvent:
    count: int
    completed: bool


class RepCounter:
    def __init__(self, target: int = 10):
        self.target = target
        self.count = 0
        self.completed = False

    def register_rep(self) -> RepEvent | None:
        """Record one rep. Returns a RepEvent, or None if session already done."""
        if self.completed:
            return None
        self.count += 1
        if self.count >= self.target:
            self.completed = True
        return RepEvent(count=self.count, completed=self.completed)

    def reset(self) -> None:
        self.count = 0
        self.completed = False
