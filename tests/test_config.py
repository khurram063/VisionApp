"""Config file loading tests."""
import json

import pytest

from app.config import load_config
from app.exercises import PushupDetector, SquatDetector


def write_config(tmp_path, data):
    path = tmp_path / "config.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path)


class TestLoadConfig:
    def test_exercises_order_and_reps(self, tmp_path):
        path = write_config(tmp_path, {
            "rest_seconds": 9,
            "camera": 2,
            "exercises": [
                {"name": "squats", "reps": 15},
                {"name": "pushups", "reps": 5},
            ],
        })
        cfg = load_config(path)
        assert cfg.items == [(SquatDetector, 15), (PushupDetector, 5)]
        assert cfg.rest_seconds == 9.0
        assert cfg.camera == 2

    def test_unknown_exercise_rejected(self, tmp_path):
        path = write_config(tmp_path, {"exercises": [{"name": "burpees", "reps": 5}]})
        with pytest.raises(ValueError, match="burpees"):
            load_config(path)

    def test_invalid_reps_rejected(self, tmp_path):
        path = write_config(tmp_path, {"exercises": [{"name": "squats", "reps": 0}]})
        with pytest.raises(ValueError, match="reps"):
            load_config(path)

    def test_explicit_missing_path_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_config(str(tmp_path / "nope.json"))

    def test_defaults_when_reps_omitted(self, tmp_path):
        path = write_config(tmp_path, {"exercises": [{"name": "squats"}]})
        cfg = load_config(path)
        assert cfg.items == [(SquatDetector, 10)]

    def test_screen_and_media_flags(self, tmp_path):
        path = write_config(tmp_path, {
            "fullscreen": False,
            "pause_media_on_start": False,
            "quit_presses": 5,
            "exercises": [{"name": "squats"}],
        })
        cfg = load_config(path)
        assert cfg.fullscreen is False
        assert cfg.pause_media is False
        assert cfg.quit_presses == 5

    def test_screen_and_media_defaults(self, tmp_path):
        path = write_config(tmp_path, {"exercises": [{"name": "squats"}]})
        cfg = load_config(path)
        assert cfg.fullscreen is True
        assert cfg.pause_media is True
        assert cfg.quit_presses == 3
