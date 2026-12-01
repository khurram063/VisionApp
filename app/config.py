"""Load workout configuration from config.json.

Example config:
{
  "rest_seconds": 6,
  "camera": 0,
  "exercises": [
    { "name": "squats", "reps": 15 },
    { "name": "pushups", "reps": 5 }
  ]
}

Valid exercise names: arm_raises, squats, pushups, situps, jumping_jacks,
sit_to_stand.
Exercises run in the order listed; each has its own rep target.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

from .exercises import (
    ArmRaiseDetector,
    JumpingJackDetector,
    PushupDetector,
    SitToStandDetector,
    SitupDetector,
    SquatDetector,
)

EXERCISE_MAP = {
    "arm_raises": ArmRaiseDetector,
    "squats": SquatDetector,
    "pushups": PushupDetector,
    "situps": SitupDetector,
    "jumping_jacks": JumpingJackDetector,
    "sit_to_stand": SitToStandDetector,
}

DEFAULT_REPS = 10

DEFAULT_CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "config.json",
)


@dataclass
class AppConfig:
    #: list of (detector_class, reps) in workout order
    items: list
    rest_seconds: float = 6.0
    camera: int = 0
    show_demo: bool = True
    demo_seconds: float = 6.0
    feedback_enabled: bool = True
    feedback_auto: bool = True
    feedback_auto_seconds: float = 10.0
    fullscreen: bool = True
    pause_media: bool = True
    quit_presses: int = 3


def _default_items() -> list:
    return [(cls, DEFAULT_REPS) for cls in EXERCISE_MAP.values()]


def load_config(path: str | None = None) -> AppConfig:
    """Parse the config file; missing file falls back to all-exercise defaults."""
    explicit = path is not None
    if path is None:
        path = DEFAULT_CONFIG_PATH
    if not os.path.isfile(path):
        if explicit:
            raise FileNotFoundError(f"Config file not found: {path}")
        return AppConfig(items=_default_items())

    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    items = []
    for entry in data.get("exercises", []):
        name = str(entry.get("name", "")).strip().lower()
        if name not in EXERCISE_MAP:
            raise ValueError(
                f"Unknown exercise '{name}' in {path}. "
                f"Valid names: {', '.join(EXERCISE_MAP)}"
            )
        reps = int(entry.get("reps", DEFAULT_REPS))
        if reps < 1:
            raise ValueError(f"Exercise '{name}' must have reps >= 1 (got {reps})")
        items.append((EXERCISE_MAP[name], reps))
    if not items:
        items = _default_items()

    feedback = data.get("form_feedback", {})
    return AppConfig(
        items=items,
        rest_seconds=float(data.get("rest_seconds", 6.0)),
        camera=int(data.get("camera", 0)),
        show_demo=bool(data.get("show_demo", True)),
        demo_seconds=float(data.get("demo_seconds", 6.0)),
        feedback_enabled=bool(feedback.get("enabled", True)),
        feedback_auto=bool(feedback.get("auto", True)),
        feedback_auto_seconds=float(feedback.get("auto_seconds", 10.0)),
        fullscreen=bool(data.get("fullscreen", True)),
        pause_media=bool(data.get("pause_media_on_start", True)),
        quit_presses=max(1, int(data.get("quit_presses", 3))),
    )
