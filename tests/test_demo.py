"""Demo panel: keyframe completeness and render smoke test."""
import numpy as np

from app.config import EXERCISE_MAP
from app.demo import DEMO_CONNECTIONS, DEMO_KEYFRAMES, DemoPlayer


class TestKeyframes:
    def test_every_configured_exercise_has_a_demo(self):
        for cls in EXERCISE_MAP.values():
            assert cls.name in DEMO_KEYFRAMES

    def test_poses_cover_all_drawn_joints(self):
        needed = {i for conn in DEMO_CONNECTIONS for i in conn}
        for name, (start, mid, trace) in DEMO_KEYFRAMES.items():
            assert needed <= set(start), f"{name} start pose missing joints"
            assert set(start) == set(mid), f"{name} keyframes have different joints"
            for j in trace:
                assert j in start, f"{name} trace joint {j} missing"


class TestRender:
    def test_draw_modifies_frame(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        DemoPlayer().draw(frame, "Squats", remaining=3.0)
        assert frame.any()  # panel/skeleton pixels were drawn

    def test_unknown_exercise_is_noop(self):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        DemoPlayer().draw(frame, "Burpees", remaining=3.0)
        assert not frame.any()
