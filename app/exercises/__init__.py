from .arm_raise import ArmRaiseDetector
from .base import ExerciseDetector
from .jumping_jack import JumpingJackDetector
from .pushup import PushupDetector
from .sit_to_stand import SitToStandDetector
from .situp import SitupDetector
from .squat import SquatDetector

__all__ = [
    "ExerciseDetector",
    "ArmRaiseDetector",
    "SquatDetector",
    "PushupDetector",
    "SitupDetector",
    "JumpingJackDetector",
    "SitToStandDetector",
]
