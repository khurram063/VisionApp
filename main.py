"""VisionApp - webcam exercise monitor with spoken rep counting.

Usage:
    python main.py [--config PATH] [--target N] [--camera INDEX] [--rest SECONDS]

Exercises and per-exercise rep targets come from config.json (see app/config.py).
The workout runs through the configured exercises in order; each completed
exercise is announced and the app moves to the next one automatically.
Keys: 1-9 select the configured exercises, SPACE=skip demo, m=form tip, r=reset.
"""
from __future__ import annotations

import argparse
import sys
import threading
import time

from app.audio import Speaker
from app.camera import Camera
from app.coach import FormCoach
from app.config import load_config
from app.demo import DemoPlayer
from app.media import pause_playing_media
from app.pose_engine import PoseEngine
from app.ui import AppWindow, QuitGuard
from app.workout import WorkoutSession


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Webcam exercise monitor")
    parser.add_argument("--config", default=None,
                        help="path to config file (default: config.json next to main.py)")
    parser.add_argument("--target", type=int, default=None,
                        help="override rep target for ALL exercises")
    parser.add_argument("--camera", type=int, default=None,
                        help="webcam index (overrides config)")
    parser.add_argument("--rest", type=float, default=None,
                        help="rest seconds between exercises (overrides config)")
    parser.add_argument("--no-demo", action="store_true",
                        help="skip exercise demonstrations (overrides config)")
    parser.add_argument("--windowed", action="store_true",
                        help="run in a normal window instead of fullscreen")
    return parser.parse_args(argv)


def _pause_media_quietly(speaker) -> None:
    try:
        if pause_playing_media():
            speaker.say("I paused your video. Time to work out.")
    except Exception:
        pass  # never block the workout on media control


def main(argv=None) -> int:
    args = parse_args(argv)

    try:
        cfg = load_config(args.config)
    except (ValueError, FileNotFoundError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    items = cfg.items
    if args.target is not None:
        items = [(cls, args.target) for cls, _ in items]
    rest = args.rest if args.rest is not None else cfg.rest_seconds
    camera_index = args.camera if args.camera is not None else cfg.camera
    show_demo = False if args.no_demo else cfg.show_demo

    speaker = Speaker()
    if cfg.pause_media:
        threading.Thread(target=_pause_media_quietly, args=(speaker,),
                         daemon=True).start()
    try:
        camera = Camera(index=camera_index)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        speaker.close()
        return 1
    pose = PoseEngine()

    key_hint = "  ".join(
        f"{i + 1} {cls.name}" for i, (cls, _) in enumerate(items[:9])
    ) + "  |  m tip  r reset"
    window = AppWindow(key_hint=key_hint,
                       fullscreen=cfg.fullscreen and not args.windowed)
    quit_guard = QuitGuard(required=cfg.quit_presses)

    session = WorkoutSession(items, rest_seconds=rest, show_demo=show_demo,
                             demo_seconds=cfg.demo_seconds)
    demo_player = DemoPlayer()
    coach = FormCoach(enabled=cfg.feedback_enabled, auto=cfg.feedback_auto,
                      auto_seconds=cfg.feedback_auto_seconds)
    speaker.say(
        f"Starting workout. First exercise: {session.detector.name}. "
        f"Target {session.target} reps."
    )

    start = time.monotonic()
    fps, frames, fps_t0 = 0.0, 0, start
    workout_done_at = None
    SHUTDOWN_DELAY = 5.0  # seconds to show/speak completion before exiting

    try:
        while True:
            frame = camera.read()
            if frame is None:
                time.sleep(0.01)
                continue

            now = time.monotonic()
            landmarks = pose.detect(frame, int((now - start) * 1000))

            for line in session.tick(now):
                speaker.say(line)

            if landmarks is not None and session.active:
                if session.detector.update(landmarks, now):
                    window.flash_rep()
                    coach.note_activity(now)
                    for line in session.register_rep(now):
                        speaker.say(line)

            for line in coach.maybe_auto(session, landmarks is not None, now):
                speaker.say(line)

            if landmarks is not None:
                window.draw_skeleton(frame, landmarks)

            frames += 1
            if now - fps_t0 >= 1.0:
                fps, frames, fps_t0 = frames / (now - fps_t0), 0, now

            window.draw_hud(
                frame,
                exercise=session.detector,
                counter=session.counter,
                fps=fps,
                person_visible=landmarks is not None,
                rest_remaining=session.rest_remaining(now),
                next_name=session.next_name,
                workout_done=session.workout_done,
            )
            if session.in_demo:
                demo_player.draw(frame, session.detector.name,
                                 session.demo_remaining(now))

            key = window.show(frame)
            window.ensure_open()  # reopen if force-closed (Alt+F4)

            # Shut down automatically once the whole workout is complete
            if session.workout_done:
                if workout_done_at is None:
                    workout_done_at = now
                elif now - workout_done_at > SHUTDOWN_DELAY:
                    break
            else:
                workout_done_at = None  # user restarted via r or 1-9

            if key == ord("q"):
                remaining = quit_guard.press(now)
                if remaining == 0:
                    break
                plural = "s" if remaining != 1 else ""
                # on-screen only; quitting instructions are never spoken
                window.notice(f"Press q {remaining} more time{plural} to quit.")
            elif key == ord("r"):
                for line in session.reset():
                    speaker.say(line)
            elif key == ord("m"):
                for line in coach.ask(session, landmarks is not None, now):
                    speaker.say(line)
            elif key == ord(" "):
                for line in session.skip_demo(now):
                    speaker.say(line)
            elif ord("1") <= key <= ord("9"):
                idx = key - ord("1")
                if idx < session.exercise_count and idx != session.index:
                    for line in session.select(idx):
                        speaker.say(line)
    finally:
        camera.release()
        pose.close()
        window.close()
        speaker.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
