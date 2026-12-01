import math

import pytest

from app.geometry import MovingAverage, angle, torso_tilt_from_vertical, visible
from tests.helpers import Landmark, make_pose


class TestAngle:
    def test_right_angle(self):
        a = Landmark(0.0, 1.0)
        b = Landmark(0.0, 0.0)
        c = Landmark(1.0, 0.0)
        assert angle(a, b, c) == pytest.approx(90.0)

    def test_straight_line(self):
        a = Landmark(0.0, 0.0)
        b = Landmark(0.5, 0.0)
        c = Landmark(1.0, 0.0)
        assert angle(a, b, c) == pytest.approx(180.0)

    def test_folded_back(self):
        a = Landmark(1.0, 0.0)
        b = Landmark(0.0, 0.0)
        c = Landmark(1.0, 0.0)
        assert angle(a, b, c) == pytest.approx(0.0)

    def test_45_degrees(self):
        a = Landmark(1.0, 1.0)
        b = Landmark(0.0, 0.0)
        c = Landmark(1.0, 0.0)
        assert angle(a, b, c) == pytest.approx(45.0)

    def test_coincident_points_safe(self):
        p = Landmark(0.3, 0.3)
        assert angle(p, p, p) == 180.0


class TestTorsoTilt:
    def test_vertical_torso(self):
        assert torso_tilt_from_vertical(Landmark(0.5, 0.2), Landmark(0.5, 0.6)) == pytest.approx(0.0)

    def test_horizontal_torso(self):
        assert torso_tilt_from_vertical(Landmark(0.2, 0.5), Landmark(0.6, 0.5)) == pytest.approx(90.0)

    def test_45_tilt(self):
        assert torso_tilt_from_vertical(Landmark(0.3, 0.3), Landmark(0.5, 0.5)) == pytest.approx(45.0)


class TestMovingAverage:
    def test_averages_window(self):
        ma = MovingAverage(3)
        ma.update(1.0)
        ma.update(2.0)
        assert ma.update(3.0) == pytest.approx(2.0)
        # window slides: (2 + 3 + 7) / 3
        assert ma.update(7.0) == pytest.approx(4.0)

    def test_reset(self):
        ma = MovingAverage(3)
        ma.update(100.0)
        ma.reset()
        assert ma.update(2.0) == pytest.approx(2.0)


class TestVisible:
    def test_all_visible(self):
        lms = make_pose({}, visibility=0.9)
        assert visible(lms, (0, 11, 12))

    def test_one_hidden(self):
        lms = make_pose({}, visibility=0.9)
        lms[11] = Landmark(0.5, 0.5, visibility=0.2)
        assert not visible(lms, (0, 11, 12))

    def test_missing_visibility_treated_visible(self):
        class Bare:
            x, y = 0.5, 0.5

        assert visible([Bare(), Bare()], (0, 1))
