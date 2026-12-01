"""Form coach: speaks the user's most likely mistake.

Triggered on demand (keyboard 'm') or automatically when the user is visibly
exercising but hasn't completed a rep for ``auto_seconds``.
"""
from __future__ import annotations


class FormCoach:
    def __init__(self, enabled: bool = True, auto: bool = True,
                 auto_seconds: float = 10.0):
        self.enabled = enabled
        self.auto = auto
        self.auto_seconds = auto_seconds
        self._last_activity: float | None = None

    def note_activity(self, now: float) -> None:
        """Reset the auto-feedback timer (rep counted, exercise switched...)."""
        self._last_activity = now

    def ask(self, session, person_visible: bool, now: float) -> list:
        """Explicit request ('m' key); returns sentences to speak."""
        if not self.enabled or not session.active:
            return []
        self._last_activity = now
        return self._lines(session, person_visible)

    def maybe_auto(self, session, person_visible: bool, now: float) -> list:
        """Volunteer feedback after ``auto_seconds`` without a completed rep."""
        if not session.active:
            self._last_activity = now  # timer starts when exercise begins
            return []
        if not (self.enabled and self.auto and person_visible):
            return []
        if self._last_activity is None:
            self._last_activity = now
            return []
        if now - self._last_activity < self.auto_seconds:
            return []
        self._last_activity = now
        return self._lines(session, person_visible)

    @staticmethod
    def _lines(session, person_visible: bool) -> list:
        if not person_visible:
            return [f"I can't see you fully. {session.detector.position_hint}."]
        mistake = session.detector.feedback()
        if mistake:
            return [mistake]
        return ["Your form looks good. Keep going!"]
