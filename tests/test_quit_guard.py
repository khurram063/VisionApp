"""QuitGuard: multiple q presses required, within a time window."""
from app.ui import QuitGuard


class TestQuitGuard:
    def test_three_quick_presses_quit(self):
        g = QuitGuard(required=3, window_seconds=3.0)
        assert g.press(now=0.0) == 2
        assert g.press(now=1.0) == 1
        assert g.press(now=2.0) == 0

    def test_slow_presses_reset_the_count(self):
        g = QuitGuard(required=3, window_seconds=3.0)
        assert g.press(now=0.0) == 2
        assert g.press(now=10.0) == 2   # too late; counts as a fresh first press
        assert g.press(now=11.0) == 1
        assert g.press(now=12.0) == 0

    def test_single_press_config(self):
        g = QuitGuard(required=1)
        assert g.press(now=0.0) == 0
