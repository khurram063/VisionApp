"""OpenCV window: skeleton overlay + HUD (exercise, state, reps, FPS, hints)."""
from __future__ import annotations

import time

import cv2

# Skeleton connections for the 33-landmark pose model
POSE_CONNECTIONS = (
    (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),
    (11, 23), (12, 24), (23, 24),
    (23, 25), (25, 27), (24, 26), (26, 28),
    (27, 29), (29, 31), (27, 31), (28, 30), (30, 32), (28, 32),
    (15, 17), (15, 19), (15, 21), (17, 19),
    (16, 18), (16, 20), (16, 22), (18, 20),
    (9, 10), (0, 2), (0, 5), (2, 7), (5, 8),
)

GREEN = (80, 220, 80)
WHITE = (240, 240, 240)
YELLOW = (60, 220, 240)
RED = (60, 60, 230)

FLASH_SECONDS = 0.3


class QuitGuard:
    """Require multiple 'q' presses in quick succession before quitting."""

    def __init__(self, required: int = 3, window_seconds: float = 3.0):
        self.required = required
        self.window_seconds = window_seconds
        self._count = 0
        self._last: float = None

    def press(self, now: float) -> int:
        """Register a press; returns presses still needed (0 = quit now)."""
        if self._last is None or now - self._last > self.window_seconds:
            self._count = 0
        self._count += 1
        self._last = now
        return max(0, self.required - self._count)


class AppWindow:
    TITLE = "VisionApp - Exercise Monitor"
    DEFAULT_KEY_HINT = "1-4 select exercise  |  r reset"

    def __init__(self, key_hint: str = None, fullscreen: bool = False):
        self._flash_until = 0.0
        self._key_hint = key_hint or self.DEFAULT_KEY_HINT
        self._fullscreen = fullscreen
        self._notice_text = None
        self._notice_until = 0.0
        self._create()

    def _create(self) -> None:
        cv2.namedWindow(self.TITLE, cv2.WINDOW_NORMAL)
        if self._fullscreen:
            cv2.setWindowProperty(self.TITLE, cv2.WND_PROP_FULLSCREEN,
                                  cv2.WINDOW_FULLSCREEN)

    def ensure_open(self) -> None:
        """Reopen the window if it was force-closed (e.g., Alt+F4)."""
        if self.is_closed():
            self._create()

    def notice(self, text: str, seconds: float = 2.5) -> None:
        """Show a transient on-screen message."""
        self._notice_text = text
        self._notice_until = time.monotonic() + seconds

    def flash_rep(self) -> None:
        self._flash_until = time.monotonic() + FLASH_SECONDS

    @staticmethod
    def draw_skeleton(frame, landmarks) -> None:
        h, w = frame.shape[:2]
        pts = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]
        for a, b in POSE_CONNECTIONS:
            if a < len(pts) and b < len(pts):
                cv2.line(frame, pts[a], pts[b], GREEN, 2)
        for p in pts:
            cv2.circle(frame, p, 3, WHITE, -1)

    def draw_hud(self, frame, *, exercise, counter, fps, person_visible,
                 rest_remaining=0.0, next_name=None, workout_done=False) -> None:
        h, w = frame.shape[:2]

        # Semi-transparent header bar
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 92), (30, 30, 30), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

        cv2.putText(frame, exercise.name, (16, 36),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, YELLOW, 2)
        state = "DONE" if counter.completed else exercise.state.upper()
        cv2.putText(frame, f"Reps: {counter.count} / {counter.target}   [{state}]",
                    (16, 76), cv2.FONT_HERSHEY_SIMPLEX, 0.9, WHITE, 2)
        cv2.putText(frame, f"{fps:.0f} FPS", (w - 130, 36),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, WHITE, 2)

        if not person_visible:
            cv2.putText(frame, "Please step into view", (16, h - 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, RED, 2)
        elif exercise.position_hint:
            cv2.putText(frame, exercise.position_hint, (16, h - 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, WHITE, 2)

        cv2.putText(frame, self._key_hint,
                    (16, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, WHITE, 1)

        if self._notice_text and time.monotonic() < self._notice_until:
            cv2.putText(frame, self._notice_text, (16, h - 95),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, RED, 3)

        if workout_done:
            cv2.putText(frame, "WORKOUT COMPLETE!", (16, 140),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, GREEN, 3)
            cv2.putText(frame, "Great job! Closing...", (16, 180),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, WHITE, 2)
        elif rest_remaining > 0 and next_name:
            cv2.putText(frame, "EXERCISE COMPLETE!", (16, 140),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, GREEN, 3)
            cv2.putText(frame,
                        f"Next: {next_name} in {rest_remaining:.0f}s - get ready!",
                        (16, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.9, YELLOW, 2)
        elif counter.completed:
            cv2.putText(frame, "EXERCISE COMPLETE!", (16, 140),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, GREEN, 3)

        # Green flash border on counted rep
        if time.monotonic() < self._flash_until:
            cv2.rectangle(frame, (0, 0), (w - 1, h - 1), GREEN, 14)

    def show(self, frame) -> int:
        cv2.imshow(self.TITLE, frame)
        return cv2.waitKey(1) & 0xFF

    def is_closed(self) -> bool:
        try:
            return cv2.getWindowProperty(self.TITLE, cv2.WND_PROP_VISIBLE) < 1
        except cv2.error:
            return True

    def close(self) -> None:
        cv2.destroyAllWindows()
