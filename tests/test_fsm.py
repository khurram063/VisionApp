"""FSM + detector tests with synthetic landmark sequences."""
from app.exercises import (
    ArmRaiseDetector,
    ExerciseDetector,
    JumpingJackDetector,
    PushupDetector,
    SitToStandDetector,
    SitupDetector,
    SquatDetector,
)
from app.geometry import (
    LEFT_ANKLE,
    LEFT_ELBOW,
    LEFT_HIP,
    LEFT_KNEE,
    LEFT_SHOULDER,
    LEFT_WRIST,
    NOSE,
    RIGHT_ANKLE,
    RIGHT_ELBOW,
    RIGHT_HIP,
    RIGHT_KNEE,
    RIGHT_SHOULDER,
    RIGHT_WRIST,
)
from tests.helpers import feed, make_pose


# ---------------------------------------------------------------------------
# Base FSM behavior (scripted phases, no geometry)
# ---------------------------------------------------------------------------
class ScriptedDetector(ExerciseDetector):
    required_landmarks = ()

    def __init__(self, phases):
        super().__init__()
        self._phases = iter(phases)

    def classify(self, lms):
        return next(self._phases)


DUMMY = make_pose({})


def run_script(phases, dt=1.0):
    det = ScriptedDetector(phases)
    reps = 0
    t = 0.0
    for _ in range(len(phases)):
        if det.update(DUMMY, now=t):
            reps += 1
        t += dt
    return reps


class TestBaseFSM:
    def test_full_cycle_counts_one_rep(self):
        assert run_script(["start", "mid", "start"]) == 1

    def test_two_cycles(self):
        assert run_script(["start", "mid", "start", "mid", "start"]) == 2

    def test_no_rep_without_mid(self):
        assert run_script(["start", None, "start", None]) == 0

    def test_ambiguous_zone_keeps_state(self):
        assert run_script(["start", "mid", None, None, "start"]) == 1

    def test_debounce_blocks_fast_toggles(self):
        # dt below min_transition_interval: mid is never entered
        assert run_script(["start", "mid", "start", "mid", "start"], dt=0.1) == 0

    def test_low_visibility_frames_ignored(self):
        det = ScriptedDetector(["start", "mid", "start"])
        det.required_landmarks = (0,)
        hidden = make_pose({}, visibility=0.1)
        assert det.update(hidden, now=0.0) is False
        assert det.update(hidden, now=1.0) is False
        assert det.update(hidden, now=2.0) is False

    def test_none_landmarks_ignored(self):
        det = ScriptedDetector(["mid"])
        assert det.update(None, now=0.0) is False


# ---------------------------------------------------------------------------
# Synthetic poses per exercise
# ---------------------------------------------------------------------------
ARMS_DOWN = make_pose({
    NOSE: (0.5, 0.2),
    LEFT_SHOULDER: (0.4, 0.35), RIGHT_SHOULDER: (0.6, 0.35),
    LEFT_ELBOW: (0.38, 0.5), RIGHT_ELBOW: (0.62, 0.5),
    LEFT_WRIST: (0.37, 0.62), RIGHT_WRIST: (0.63, 0.62),
    LEFT_HIP: (0.42, 0.65), RIGHT_HIP: (0.58, 0.65),
})
ARMS_UP = make_pose({
    NOSE: (0.5, 0.2),
    LEFT_SHOULDER: (0.4, 0.35), RIGHT_SHOULDER: (0.6, 0.35),
    LEFT_ELBOW: (0.38, 0.15), RIGHT_ELBOW: (0.62, 0.15),
    LEFT_WRIST: (0.37, 0.05), RIGHT_WRIST: (0.63, 0.05),
    LEFT_HIP: (0.42, 0.65), RIGHT_HIP: (0.58, 0.65),
})

STANDING = make_pose({
    LEFT_SHOULDER: (0.45, 0.2), RIGHT_SHOULDER: (0.55, 0.2),
    LEFT_HIP: (0.45, 0.5), RIGHT_HIP: (0.55, 0.5),
    LEFT_KNEE: (0.45, 0.7), RIGHT_KNEE: (0.55, 0.7),
    LEFT_ANKLE: (0.45, 0.9), RIGHT_ANKLE: (0.55, 0.9),
})
SQUATTING = make_pose({
    LEFT_SHOULDER: (0.62, 0.4), RIGHT_SHOULDER: (0.72, 0.4),
    LEFT_HIP: (0.6, 0.68), RIGHT_HIP: (0.7, 0.68),
    LEFT_KNEE: (0.45, 0.7), RIGHT_KNEE: (0.55, 0.7),
    LEFT_ANKLE: (0.45, 0.9), RIGHT_ANKLE: (0.55, 0.9),
})
HALF_SQUAT = make_pose({
    # knee angle ~135 deg: between hysteresis thresholds -> no state change
    LEFT_SHOULDER: (0.55, 0.3), RIGHT_SHOULDER: (0.65, 0.3),
    LEFT_HIP: (0.59, 0.56), RIGHT_HIP: (0.69, 0.56),
    LEFT_KNEE: (0.45, 0.7), RIGHT_KNEE: (0.55, 0.7),
    LEFT_ANKLE: (0.45, 0.9), RIGHT_ANKLE: (0.55, 0.9),
})
# Front view: knee bend points at the camera so the 2D knee angle stays
# straight, but the hips visibly drop toward knee level.
FRONT_SQUAT = make_pose({
    LEFT_SHOULDER: (0.45, 0.35), RIGHT_SHOULDER: (0.55, 0.35),
    LEFT_HIP: (0.45, 0.62), RIGHT_HIP: (0.55, 0.62),
    LEFT_KNEE: (0.45, 0.7), RIGHT_KNEE: (0.55, 0.7),
    LEFT_ANKLE: (0.45, 0.9), RIGHT_ANKLE: (0.55, 0.9),
})

PUSHUP_UP = make_pose({
    LEFT_SHOULDER: (0.3, 0.6), RIGHT_SHOULDER: (0.3, 0.6),
    LEFT_ELBOW: (0.3, 0.75), RIGHT_ELBOW: (0.3, 0.75),
    LEFT_WRIST: (0.3, 0.9), RIGHT_WRIST: (0.3, 0.9),
    LEFT_HIP: (0.6, 0.62), RIGHT_HIP: (0.6, 0.62),
})
PUSHUP_DOWN = make_pose({
    LEFT_SHOULDER: (0.25, 0.75), RIGHT_SHOULDER: (0.25, 0.75),
    LEFT_ELBOW: (0.35, 0.8), RIGHT_ELBOW: (0.35, 0.8),
    LEFT_WRIST: (0.25, 0.85), RIGHT_WRIST: (0.25, 0.85),
    LEFT_HIP: (0.6, 0.78), RIGHT_HIP: (0.6, 0.78),
})
# Standing with arms bent: elbows bent but body vertical -> must not count
STANDING_ARMS_BENT = make_pose({
    LEFT_SHOULDER: (0.45, 0.2), RIGHT_SHOULDER: (0.55, 0.2),
    LEFT_ELBOW: (0.42, 0.35), RIGHT_ELBOW: (0.58, 0.35),
    LEFT_WRIST: (0.5, 0.3), RIGHT_WRIST: (0.5, 0.3),
    LEFT_HIP: (0.45, 0.6), RIGHT_HIP: (0.55, 0.6),
})

LYING = make_pose({
    LEFT_SHOULDER: (0.2, 0.8), RIGHT_SHOULDER: (0.2, 0.8),
    LEFT_HIP: (0.5, 0.82), RIGHT_HIP: (0.5, 0.82),
    LEFT_KNEE: (0.65, 0.7), RIGHT_KNEE: (0.65, 0.7),
})
SITUP_UP = make_pose({
    LEFT_SHOULDER: (0.45, 0.55), RIGHT_SHOULDER: (0.45, 0.55),
    LEFT_HIP: (0.5, 0.82), RIGHT_HIP: (0.5, 0.82),
    LEFT_KNEE: (0.65, 0.7), RIGHT_KNEE: (0.65, 0.7),
})

JACK_DOWN = make_pose({
    NOSE: (0.5, 0.2),
    LEFT_SHOULDER: (0.4, 0.35), RIGHT_SHOULDER: (0.6, 0.35),
    LEFT_WRIST: (0.37, 0.62), RIGHT_WRIST: (0.63, 0.62),
    LEFT_ANKLE: (0.46, 0.9), RIGHT_ANKLE: (0.54, 0.9),
})
JACK_UP = make_pose({
    NOSE: (0.5, 0.2),
    LEFT_SHOULDER: (0.4, 0.35), RIGHT_SHOULDER: (0.6, 0.35),
    LEFT_WRIST: (0.4, 0.1), RIGHT_WRIST: (0.6, 0.1),
    LEFT_ANKLE: (0.28, 0.9), RIGHT_ANKLE: (0.72, 0.9),
})
# Arms overhead but feet together: half a jumping jack, must not count
JACK_ARMS_ONLY = make_pose({
    NOSE: (0.5, 0.2),
    LEFT_SHOULDER: (0.4, 0.35), RIGHT_SHOULDER: (0.6, 0.35),
    LEFT_WRIST: (0.4, 0.1), RIGHT_WRIST: (0.6, 0.1),
    LEFT_ANKLE: (0.46, 0.9), RIGHT_ANKLE: (0.54, 0.9),
})

# Seated on a chair, side view: knee bent ~90 deg, hips at knee level
SITTING_CHAIR = make_pose({
    LEFT_HIP: (0.42, 0.62), RIGHT_HIP: (0.42, 0.62),
    LEFT_KNEE: (0.6, 0.64), RIGHT_KNEE: (0.6, 0.64),
    LEFT_ANKLE: (0.58, 0.9), RIGHT_ANKLE: (0.58, 0.9),
})


def run_cycles(detector, start_pose, mid_pose, cycles):
    """Alternate start/mid poses; return total reps counted."""
    total = 0
    t = 0.0
    frames = 8  # enough to flush the 5-frame smoother
    reps, t = feed(detector, start_pose, frames, t)
    total += reps
    for _ in range(cycles):
        reps, t = feed(detector, mid_pose, frames, t)
        total += reps
        reps, t = feed(detector, start_pose, frames, t)
        total += reps
    return total


class TestArmRaise:
    def test_three_reps(self):
        assert run_cycles(ArmRaiseDetector(), ARMS_DOWN, ARMS_UP, 3) == 3

    def test_no_rep_when_arms_stay_down(self):
        det = ArmRaiseDetector()
        reps, _ = feed(det, ARMS_DOWN, 30, 0.0)
        assert reps == 0


class TestSquat:
    def test_two_reps(self):
        assert run_cycles(SquatDetector(), STANDING, SQUATTING, 2) == 2

    def test_front_view_squat_counts_via_hip_drop(self):
        # knee angle stays ~180 in this projection; hip drop must trigger it
        assert run_cycles(SquatDetector(), STANDING, FRONT_SQUAT, 2) == 2

    def test_half_squat_does_not_count(self):
        det = SquatDetector()
        t = 0.0
        _, t = feed(det, STANDING, 8, t)
        _, t = feed(det, HALF_SQUAT, 8, t)
        reps, _ = feed(det, STANDING, 8, t)
        assert reps == 0


class TestPushup:
    def test_two_reps(self):
        assert run_cycles(PushupDetector(), PUSHUP_UP, PUSHUP_DOWN, 2) == 2

    def test_vertical_body_never_counts(self):
        det = PushupDetector()
        t = 0.0
        _, t = feed(det, STANDING_ARMS_BENT, 15, t)
        reps, _ = feed(det, STANDING_ARMS_BENT, 15, t)
        assert reps == 0 and det.state == "start"


class TestSitup:
    def test_two_reps(self):
        assert run_cycles(SitupDetector(), LYING, SITUP_UP, 2) == 2

    def test_lying_still_no_reps(self):
        det = SitupDetector()
        reps, _ = feed(det, LYING, 30, 0.0)
        assert reps == 0


class TestJumpingJack:
    def test_three_reps(self):
        assert run_cycles(JumpingJackDetector(), JACK_DOWN, JACK_UP, 3) == 3

    def test_arms_only_does_not_count(self):
        det = JumpingJackDetector()
        t = 0.0
        _, t = feed(det, JACK_DOWN, 8, t)
        _, t = feed(det, JACK_ARMS_ONLY, 8, t)
        reps, _ = feed(det, JACK_DOWN, 8, t)
        assert reps == 0

    def test_standing_still_no_reps(self):
        det = JumpingJackDetector()
        reps, _ = feed(det, JACK_DOWN, 30, 0.0)
        assert reps == 0


class TestSitToStand:
    def test_two_reps_side_view(self):
        assert run_cycles(SitToStandDetector(), SITTING_CHAIR, STANDING, 2) == 2

    def test_front_view_counts_via_hip_drop(self):
        # FRONT_SQUAT doubles as a front-view seated pose: straight projected
        # knees but hips at knee level
        assert run_cycles(SitToStandDetector(), FRONT_SQUAT, STANDING, 2) == 2

    def test_staying_seated_no_reps(self):
        det = SitToStandDetector()
        reps, _ = feed(det, SITTING_CHAIR, 30, 0.0)
        assert reps == 0


class TestRepCounterIntegration:
    def test_counter_completes_at_target(self):
        from app.rep_counter import RepCounter

        counter = RepCounter(target=2)
        e1 = counter.register_rep()
        assert e1.count == 1 and not e1.completed
        e2 = counter.register_rep()
        assert e2.count == 2 and e2.completed
        assert counter.register_rep() is None  # locked until reset
        counter.reset()
        assert counter.register_rep().count == 1
