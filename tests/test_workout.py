"""WorkoutSession progression tests."""
from app.exercises import ArmRaiseDetector, SquatDetector
from app.workout import WorkoutSession


def make_session(target=2, rest=5.0):
    return WorkoutSession([(ArmRaiseDetector, target), (SquatDetector, target)],
                          rest_seconds=rest)


class TestDemoFlow:
    def make_demo(self, rest=5.0, demo=4.0):
        return WorkoutSession([(ArmRaiseDetector, 1), (SquatDetector, 1)],
                              rest_seconds=rest, show_demo=True, demo_seconds=demo)

    def test_demo_plays_before_first_exercise(self):
        s = self.make_demo()
        assert s.in_demo and not s.active
        lines = s.tick(now=0.0)
        assert lines == ["Watch the demonstration for Arm Raises."]
        assert s.tick(now=2.0) == []           # demo still running
        assert s.demo_remaining(2.0) == 2.0
        lines = s.tick(now=4.0)
        assert "your turn" in lines[0] and "Arm Raises" in lines[0]
        assert "1 rep." in lines[0]            # singular target
        assert s.active and not s.in_demo

    def test_demo_plays_before_next_exercise(self):
        s = self.make_demo()
        s.tick(now=0.0)
        s.tick(now=4.0)                        # arm raises active
        s.register_rep(now=5.0)                # completes -> rest
        lines = s.tick(now=10.0)               # rest over -> demo for squats
        assert lines == ["Watch the demonstration for Squats."]
        assert s.in_demo and not s.active
        lines = s.tick(now=14.0)
        assert "Squats" in lines[0]
        assert s.active

    def test_space_skips_demo(self):
        s = self.make_demo()
        s.tick(now=0.0)
        lines = s.skip_demo(now=1.0)
        assert "your turn" in lines[0]
        assert s.active and not s.in_demo
        assert s.skip_demo(now=2.0) == []      # no-op when no demo running

    def test_manual_select_replays_demo(self):
        s = self.make_demo()
        s.tick(now=0.0)
        s.tick(now=4.0)                        # active
        s.select(1)
        assert s.in_demo and not s.active
        assert s.tick(now=5.0) == ["Watch the demonstration for Squats."]

    def test_no_demo_when_disabled(self):
        s = make_session()                     # show_demo defaults to False
        assert not s.in_demo and s.active
        assert s.tick(now=0.0) == []


class TestPerExerciseReps:
    def test_each_exercise_uses_its_own_target(self):
        s = WorkoutSession([(ArmRaiseDetector, 1), (SquatDetector, 3)],
                           rest_seconds=1.0)
        assert s.target == 1
        s.register_rep(now=0.0)          # completes exercise 1
        s.tick(now=10.0)                 # switch to squats
        assert s.target == 3
        assert s.register_rep(now=11.0) == ["1"]

    def test_next_announcement_includes_rep_count(self):
        s = WorkoutSession([(ArmRaiseDetector, 1), (SquatDetector, 7)],
                           rest_seconds=1.0)
        lines = s.register_rep(now=0.0)
        assert "Squats, 7 reps" in lines[1]


class TestRepSpeech:
    def test_each_rep_speaks_its_number(self):
        s = make_session(target=3)
        assert s.register_rep(now=0.0) == ["1"]
        assert s.register_rep(now=1.0) == ["2"]

    def test_completion_announces_exercise_and_next(self):
        s = make_session(target=1)
        lines = s.register_rep(now=0.0)
        assert lines[0] == "1. Yes, you completed the exercise: Arm Raises."
        assert "Next exercise: Squats" in lines[1]
        assert s.resting and not s.active


class TestProgression:
    def test_advances_after_rest(self):
        s = make_session(target=1, rest=5.0)
        s.register_rep(now=0.0)
        assert s.tick(now=3.0) == []          # still resting
        assert s.rest_remaining(3.0) == 2.0
        assert s.next_name == "Squats"
        lines = s.tick(now=5.0)
        assert lines == ["Start Squats now."]
        assert s.index == 1 and s.active
        assert s.counter.count == 0

    def test_last_exercise_finishes_workout(self):
        s = make_session(target=1)
        s.register_rep(now=0.0)
        s.tick(now=100.0)
        lines = s.register_rep(now=101.0)
        assert any("Congratulations" in ln for ln in lines)
        assert s.workout_done and not s.active

    def test_no_reps_registered_while_resting(self):
        s = make_session(target=1)
        s.register_rep(now=0.0)
        assert not s.active  # main loop gates detector updates on session.active

    def test_no_reps_after_workout_done(self):
        s = make_session(target=1)
        s.register_rep(now=0.0)
        s.tick(now=100.0)
        s.register_rep(now=101.0)
        assert s.register_rep(now=102.0) == []


class TestManualControls:
    def test_select_jumps_and_cancels_rest(self):
        s = make_session(target=1)
        s.register_rep(now=0.0)  # resting toward squats
        lines = s.select(1)
        assert "Switched to Squats" in lines[0]
        assert s.active and s.index == 1

    def test_reset_restarts_after_workout_done(self):
        s = make_session(target=1)
        s.register_rep(now=0.0)
        s.tick(now=100.0)
        s.register_rep(now=101.0)
        assert s.workout_done
        s.reset()
        assert s.active and s.counter.count == 0
