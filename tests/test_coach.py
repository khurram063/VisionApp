"""Form feedback: detector diagnosis + FormCoach triggering."""
from app.coach import FormCoach
from app.exercises import (
    ArmRaiseDetector,
    JumpingJackDetector,
    PushupDetector,
    SitToStandDetector,
    SquatDetector,
)
from app.geometry import (
    LEFT_ELBOW,
    LEFT_HIP,
    LEFT_SHOULDER,
    LEFT_WRIST,
    NOSE,
    RIGHT_ELBOW,
    RIGHT_HIP,
    RIGHT_SHOULDER,
    RIGHT_WRIST,
)
from tests.helpers import feed, make_pose
from tests.test_fsm import (
    HALF_SQUAT,
    JACK_ARMS_ONLY,
    JACK_DOWN,
    SITTING_CHAIR,
    SQUATTING,
    STANDING,
    STANDING_ARMS_BENT,
    ARMS_DOWN,
)

# Arms lifted only to shoulder height: not a valid arm raise
ARMS_HALF = make_pose({
    NOSE: (0.5, 0.2),
    LEFT_SHOULDER: (0.4, 0.35), RIGHT_SHOULDER: (0.6, 0.35),
    LEFT_ELBOW: (0.25, 0.35), RIGHT_ELBOW: (0.75, 0.35),
    LEFT_WRIST: (0.15, 0.35), RIGHT_WRIST: (0.85, 0.35),
    LEFT_HIP: (0.42, 0.65), RIGHT_HIP: (0.58, 0.65),
})


class TestDetectorFeedback:
    def test_no_data_gives_none(self):
        assert SquatDetector().feedback() is None

    def test_shallow_squat_says_go_lower(self):
        det = SquatDetector()
        t = 0.0
        _, t = feed(det, STANDING, 8, t)
        _, t = feed(det, HALF_SQUAT, 8, t)
        assert "lower" in det.feedback().lower()

    def test_good_squat_has_no_mistake(self):
        det = SquatDetector()
        t = 0.0
        _, t = feed(det, STANDING, 8, t)
        _, t = feed(det, SQUATTING, 8, t)
        _, t = feed(det, STANDING, 8, t)
        assert det.feedback() is None

    def test_half_arm_raise_says_raise_higher(self):
        det = ArmRaiseDetector()
        t = 0.0
        _, t = feed(det, ARMS_DOWN, 8, t)
        _, t = feed(det, ARMS_HALF, 8, t)
        assert "higher" in det.feedback().lower()

    def test_pushup_without_plank_says_get_horizontal(self):
        det = PushupDetector()
        feed(det, STANDING_ARMS_BENT, 10, 0.0)
        assert "plank" in det.feedback().lower()

    def test_jack_arms_only_says_feet_wider(self):
        det = JumpingJackDetector()
        t = 0.0
        _, t = feed(det, JACK_DOWN, 8, t)
        _, t = feed(det, JACK_ARMS_ONLY, 8, t)
        assert "feet wider" in det.feedback().lower()

    def test_staying_seated_says_stand_up(self):
        det = SitToStandDetector()
        feed(det, SITTING_CHAIR, 10, 0.0)
        assert "stand up" in det.feedback().lower()


class FakeDetector:
    position_hint = "Face the camera"

    def __init__(self, mistake=None):
        self._mistake = mistake

    def feedback(self):
        return self._mistake


class FakeSession:
    def __init__(self, mistake=None, active=True):
        self.active = active
        self.detector = FakeDetector(mistake)


class TestFormCoach:
    def test_ask_reports_mistake(self):
        coach = FormCoach()
        session = FakeSession(mistake="Go lower.")
        assert coach.ask(session, True, now=0.0) == ["Go lower."]

    def test_ask_good_form(self):
        coach = FormCoach()
        assert "good" in coach.ask(FakeSession(), True, now=0.0)[0].lower()

    def test_ask_person_not_visible(self):
        coach = FormCoach()
        lines = coach.ask(FakeSession(), False, now=0.0)
        assert "can't see you" in lines[0]

    def test_disabled_coach_is_silent(self):
        coach = FormCoach(enabled=False)
        session = FakeSession(mistake="Go lower.")
        assert coach.ask(session, True, now=0.0) == []
        coach.maybe_auto(session, True, now=0.0)
        assert coach.maybe_auto(session, True, now=100.0) == []

    def test_auto_fires_after_timeout_and_rearms(self):
        coach = FormCoach(auto=True, auto_seconds=10.0)
        session = FakeSession(mistake="Go lower.")
        assert coach.maybe_auto(session, True, now=0.0) == []   # arms timer
        assert coach.maybe_auto(session, True, now=5.0) == []   # too early
        assert coach.maybe_auto(session, True, now=10.0) == ["Go lower."]
        assert coach.maybe_auto(session, True, now=15.0) == []  # rearmed
        assert coach.maybe_auto(session, True, now=20.0) == ["Go lower."]

    def test_rep_resets_auto_timer(self):
        coach = FormCoach(auto=True, auto_seconds=10.0)
        session = FakeSession(mistake="Go lower.")
        coach.maybe_auto(session, True, now=0.0)
        coach.note_activity(now=9.0)                            # rep counted
        assert coach.maybe_auto(session, True, now=12.0) == []
        assert coach.maybe_auto(session, True, now=19.0) == ["Go lower."]

    def test_inactive_session_holds_timer(self):
        coach = FormCoach(auto=True, auto_seconds=10.0)
        resting = FakeSession(mistake="Go lower.", active=False)
        active = FakeSession(mistake="Go lower.")
        coach.maybe_auto(resting, True, now=0.0)
        assert coach.maybe_auto(resting, True, now=20.0) == []  # resting: no tips
        # exercise starts at t=20; must not fire until t=30
        assert coach.maybe_auto(active, True, now=25.0) == []
        assert coach.maybe_auto(active, True, now=30.0) == ["Go lower."]
