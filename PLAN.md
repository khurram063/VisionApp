# VisionApp — Exercise Monitoring with Webcam (Windows)

## 1. Goal

A Windows desktop application that uses the webcam to watch a person exercise,
recognizes **four exercises**, counts repetitions, and gives **spoken audio feedback**:

| # | Exercise          | Audio on each rep                  | Audio on completion                              |
|---|-------------------|------------------------------------|--------------------------------------------------|
| 1 | Raising both arms | "One", "Two", … (rep count)        | "Yes, you completed the exercise: Arm Raises"    |
| 2 | Squats            | "One", "Two", … (rep count)        | "Yes, you completed the exercise: Squats"        |
| 3 | Push-ups          | "One", "Two", … (rep count)        | "Yes, you completed the exercise: Push-ups"      |
| 4 | Sit-ups           | "One", "Two", … (rep count)        | "Yes, you completed the exercise: Sit-ups"       |

A rep is announced the moment it is completed (e.g., the person finishes one sit-up →
the app says "One"). When the target number of reps for the session is reached, the app
announces completion with the exercise name.

---

## 2. Technology Stack

| Layer              | Choice                                   | Why                                                            |
|--------------------|------------------------------------------|----------------------------------------------------------------|
| Language           | Python 3.14 (64-bit)                     | Best ecosystem for computer vision; MediaPipe support          |
| Pose estimation    | **MediaPipe Tasks PoseLandmarker** (`mediapipe` 1.x) | 33 body landmarks, real-time on CPU, no GPU required. Note: MediaPipe 1.x removed the legacy `mp.solutions.pose` API; the app uses the Tasks API with the `pose_landmarker_full.task` model bundled in `models/`. |
| Camera / video     | **OpenCV** (`opencv-python`)             | Webcam capture, drawing skeleton overlay, display              |
| Audio (speech)     | **pyttsx3** (Windows SAPI5 TTS)          | Offline text-to-speech, built into Windows, no internet needed |
| UI (v1)            | OpenCV window (`cv2.imshow`)             | Simple window: live feed + skeleton + rep counter overlay      |
| Math               | NumPy                                    | Joint-angle calculations                                       |
| Packaging          | PyInstaller                              | Single-folder `.exe` distribution for Windows                  |

**System requirements:** Windows 10/11 (64-bit), any built-in or USB webcam, 4 GB RAM,
no GPU needed (MediaPipe Pose "lite/full" models run ~30 FPS on a modern CPU).

---

## 3. How Exercise Detection Works

MediaPipe Pose returns 33 landmarks per frame (shoulders, elbows, wrists, hips, knees,
ankles, …), each with (x, y, z, visibility). We compute **joint angles** from landmark
triplets and run each exercise through a small **finite-state machine (FSM)** so a rep
is only counted on a full DOWN → UP (or UP → DOWN → UP) cycle. This prevents double
counting and ignores partial movements.

### Angle helper
```
angle(A, B, C) = degrees between vectors BA and BC   # B is the joint vertex
```

### 3.1 Raising both arms
- **Signal:** angle at each shoulder (hip–shoulder–elbow), plus wrist-above-head check.
- **States:** `DOWN` (arms at sides, shoulder angle < 30°) → `UP` (both wrists above
  nose landmark AND shoulder angle > 150°) → back to `DOWN` = **1 rep**.
- Both arms must satisfy the condition simultaneously.

### 3.2 Squats
- **Signals:** knee angle (hip–knee–ankle) averaged over both legs, **plus a hip-drop
  ratio** (hip-to-knee height over shin length: ~1.0 standing, ~0 deep squat).
  The hip-drop ratio is essential for front-view squats, where the knee bends toward
  the camera and the projected 2D knee angle barely changes.
- **States:** `STANDING` (knee angle > 155° and ratio > 0.75) → `SQUAT`
  (knee angle < 125° **or** ratio < 0.45) → `STANDING` = **1 rep**.
- Guard: torso tilt from vertical < 65° (allows the natural forward lean,
  still distinguishes from lying down).

### 3.3 Push-ups
- **Signal:** elbow angle (shoulder–elbow–wrist); body must be horizontal
  (shoulder and hip at similar height, both low in the frame).
- **States:** `UP` (elbow angle > 155°, body horizontal) → `DOWN` (elbow angle < 95°) →
  `UP` = **1 rep**.
- Works with side view or 45° view of the person.

### 3.4 Sit-ups
- **Signal:** hip angle (shoulder–hip–knee); vertical distance between shoulder and hip.
- **States:** `LYING` (hip angle > 140°, shoulders near floor level) →
  `UP` (hip angle < 70°, torso raised) → `LYING` = **1 rep**.
- Requires side view of the person lying down.

### 3.5 Jumping jacks
- **Signals:** both wrists above the nose, plus ankle spread relative to shoulder
  width (feet together ≈ <1.2×, feet apart ≈ >1.6×).
- **States:** `DOWN` (wrists below shoulders AND feet together) → `UP` (wrists above
  nose AND feet apart) → `DOWN` = **1 rep**. Both conditions must hold simultaneously,
  so arm-waves or side-steps alone don't count.
- Faster transition debounce (0.25 s) than other exercises to keep up with quick reps.

### 3.6 Sit-to-Stand
- **Signals:** knee angle (hip–knee–ankle) plus the hip-drop ratio (same metric as
  squats, which also covers front views).
- **States:** `SEATED` (knee angle < 120° or ratio < 0.5) → `STANDING` (knee angle
  > 155° and ratio > 0.8) → `SEATED` = **1 rep**. One full stand-up from a chair and
  sit back down.
- Works from a chair in side or front view.

### Robustness rules (all exercises)
- **Visibility gating:** required landmarks must have visibility > 0.6, otherwise the
  frame is ignored (prevents phantom reps when the person is partially out of frame).
- **Smoothing:** angles are smoothed with a short moving average (≈5 frames) to kill jitter.
- **Hysteresis:** enter/exit thresholds differ (e.g., squat enters at <100°, exits at >160°)
  so noise at the boundary can't toggle states.
- **Debounce:** a minimum time (~0.5 s) must pass between state changes.

---

## 4. Application Architecture

```
VisionApp/
├── PLAN.md                      # this document
├── requirements.txt
├── run.bat                      # convenience launcher
├── models/
│   └── pose_landmarker_full.task  # MediaPipe pose model (downloaded)
├── main.py                      # entry point: arg parsing, app loop
├── app/
│   ├── __init__.py
│   ├── camera.py                # webcam capture thread (OpenCV)
│   ├── pose_engine.py           # MediaPipe Pose wrapper → landmarks per frame
│   ├── geometry.py              # angle(), distances, smoothing utilities
│   ├── exercises/
│   │   ├── __init__.py
│   │   ├── base.py              # ExerciseDetector base class + FSM helpers
│   │   ├── arm_raise.py         # ArmRaiseDetector
│   │   ├── squat.py             # SquatDetector
│   │   ├── pushup.py            # PushupDetector
│   │   └── situp.py             # SitupDetector
│   ├── rep_counter.py           # per-exercise rep count + target tracking
│   ├── audio.py                 # TTS queue (pyttsx3 on worker thread)
│   └── ui.py                    # OpenCV window: frame + skeleton + HUD overlay
└── tests/
    ├── test_geometry.py         # angle math unit tests
    └── test_fsm.py              # feed synthetic landmark sequences → assert rep counts
```

### Threading model (keeps video smooth)
```
┌─────────────┐   frames   ┌──────────────┐  landmarks  ┌──────────────┐
│ Camera      │ ─────────▶ │ Pose + Logic │ ──────────▶ │ UI (main)    │
│ thread      │  (queue)   │ (main loop)  │             │ imshow + HUD │
└─────────────┘            └──────┬───────┘             └──────────────┘
                                  │ speech requests (queue)
                           ┌──────▼───────┐
                           │ Audio thread │  pyttsx3 — never blocks video
                           └──────────────┘
```
- **Camera thread:** continuously grabs frames so the pipeline always processes the newest frame.
- **Main loop:** pose inference → active exercise detector(s) → rep counter → draw HUD.
- **Audio thread:** owns the TTS engine; speech requests go through a queue so saying
  "Seven" never freezes the video. Completion announcements take priority in the queue.

### Exercise mode selection
- Exercises, their order, and **per-exercise rep targets** come from `config.json`:
  ```json
  {
    "rest_seconds": 6,
    "camera": 0,
    "show_demo": true,
    "demo_seconds": 6,
    "exercises": [
      { "name": "arm_raises", "reps": 10 },
      { "name": "squats", "reps": 10 },
      { "name": "pushups", "reps": 10 },
      { "name": "situps", "reps": 10 }
    ]
  }
  ```
  Valid names: `arm_raises`, `squats`, `pushups`, `situps`, `jumping_jacks`,
  `sit_to_stand`.
  Remove or reorder entries
  to customize the workout. CLI flags override: `--config PATH`, `--target N`
  (all exercises), `--rest SECONDS`, `--camera INDEX`, `--no-demo`, `--windowed`.
- **Kiosk behavior:** `"fullscreen": true` makes the app cover the whole screen
  (no title bar or close button). Quitting requires pressing `q`
  `quit_presses` times (default 3) within 3 seconds of each other; the app
  announces how many presses remain. If the window is force-closed (Alt+F4) it
  reopens immediately. Note: killing the process from Task Manager cannot be
  prevented by any Windows app.
- **Media pause:** `"pause_media_on_start": true` pauses any media that is playing
  when the app starts (e.g., YouTube in Chrome) using the Windows system
  media-session API (`winrt` packages); only sessions actually *playing* are paused.
  Fallback when the API is unavailable: the global media Play/Pause key.
- **Exercise demonstration:** when `show_demo` is enabled, an animated stick-figure
  demo plays for `demo_seconds` before each exercise. It loops through the ideal
  movement and draws the motion path of the key joints (arrows), so the user can
  copy the form. Rep detection is paused during the demo; SPACE skips it.
- **Form feedback (mistake coach):** controlled by the `form_feedback` config section:
  ```json
  "form_feedback": { "enabled": true, "auto": true, "auto_seconds": 10 }
  ```
  Each detector tracks its key metrics (joint angles, ratios) over the last ~8 s and
  can diagnose the most likely mistake, e.g. "Go lower — bend your knees more",
  "Get into a straight plank position", "Jump your feet wider apart",
  "Stand up fully — straighten your legs completely". Triggers:
  - **`m` key** — ask "what mistake am I making?" at any time during an exercise.
  - **Automatic** (when `auto` is true) — if the user is visible but hasn't completed
    a rep for `auto_seconds`, the app volunteers the likely mistake. Completing a rep
    resets the timer. If no mistake is found it says "Your form looks good."
- The workout runs through the configured exercises **in order**. When one exercise
  reaches its rep target, the app announces it,
  tells the user the next exercise, counts down a short rest (default 6 s,
  `--rest` flag), then starts the next exercise automatically. After the last
  exercise it announces: "Congratulations! You completed all exercises.", shows
  WORKOUT COMPLETE for a few seconds, finishes speaking, and then the program
  shuts down automatically.
- Keyboard keys can still jump manually: `1`-`9` select the configured exercises,
  `m` = tell me my mistake, `SPACE` = skip demo, `r` = reset count, `q` = quit.

### UI window contents (v1 — simple window)
- Live mirror-image camera feed.
- Skeleton overlay (MediaPipe drawing utils).
- HUD text: active exercise name, current state (UP/DOWN), rep count `7 / 10`,
  FPS, and key hints.
- Green flash border for 300 ms when a rep is counted (visual confirmation alongside audio).

### Audio behavior
- On each completed rep → speak the new count: "One", "Two", … (every rep is spoken).
- On reaching the target → speak: **"Yes, you completed the exercise: &lt;name&gt;"**,
  then announce the next exercise and its positioning hint, rest, and continue.
- All speech is queued and spoken in order on a worker thread so video never stutters.
- Implementation note: a **fresh pyttsx3 engine is created per utterance** — on
  Windows, a reused SAPI engine driven from a worker thread goes silent after its
  first `runAndWait()`.

---

## 5. Implementation Phases

### Phase 0 — Environment setup (½ day)
On a new computer, just run **`install.bat`** — it automates all of the below and
finishes by asking whether to also set up the 20-minute schedule (`schedule.bat`).
1. Install Python 3.11 64-bit.
2. `python -m venv .venv` + `pip install -r requirements.txt`:
   ```
   mediapipe>=0.10
   opencv-python>=4.9
   numpy>=1.26
   pyttsx3>=2.90
   ```
3. Smoke test: webcam opens, MediaPipe detects a pose, pyttsx3 speaks a sentence.

### Phase 1 — Core pipeline (1–2 days)
- `camera.py`: threaded capture, auto-select camera index, mirror frame.
- `pose_engine.py`: MediaPipe Pose (model_complexity=1), returns landmarks or None.
- `ui.py`: window with skeleton overlay + FPS counter.
- **Milestone:** live skeleton on screen at ≥20 FPS.

### Phase 2 — Geometry + FSM framework (1 day)
- `geometry.py`: joint angle, moving-average smoother, visibility gate.
- `base.py`: `ExerciseDetector` with states, hysteresis thresholds, debounce,
  `update(landmarks) -> rep_completed: bool`.
- Unit tests with synthetic landmark sequences.
- **Milestone:** `test_fsm.py` green.

### Phase 3 — First exercise: Arm raises (1 day)
- Implement `arm_raise.py`; tune thresholds live in front of the camera.
- Wire in `rep_counter.py` + `audio.py` (count speech + completion speech).
- **Milestone:** full loop works end-to-end for arm raises — the target UX is proven.

### Phase 4 — Squats, Push-ups, Sit-ups (2–3 days)
- One detector at a time, each tuned with real test sessions (front view for squats,
  side view for push-ups/sit-ups).
- Add per-exercise on-screen positioning hint ("Turn sideways for sit-ups").
- **Milestone:** all four exercises count accurately (≥90% of clean reps; no false reps
  while walking around in frame).

### Phase 5 — Polish + packaging (1–2 days)
- Keyboard controls, reset, rep-target CLI flag, green rep flash.
- Error handling: no camera found, camera unplugged mid-session, no person in frame
  ("Please step into view" overlay).
- PyInstaller build: `pyinstaller --name VisionApp main.py` (bundle MediaPipe model files
  via `--collect-data mediapipe`); test the exe on a clean Windows machine.
- **Milestone:** double-clickable `VisionApp.exe` runs without Python installed.

**Total estimate: ~6–9 working days for v1.**

---

## 6. Testing Plan

| Level        | What                                                                       |
|--------------|-----------------------------------------------------------------------------|
| Unit         | Angle math, smoothing, FSM transitions with synthetic landmark sequences     |
| Detector     | Recorded video clips of each exercise fed through the pipeline → assert rep counts (clips stored locally, not committed) |
| Negative     | Walking, stretching, standing still → assert **0** reps counted              |
| Live         | Real sessions: different distances (1.5–3 m), lighting, clothing             |
| Audio        | Fast reps → no video stutter; completion message always spoken               |
| Packaging    | Exe on a machine without Python; camera permission prompt (Windows Settings → Privacy → Camera) |

---

## 7. Known Constraints & Mitigations

| Risk                                   | Mitigation                                                        |
|----------------------------------------|-------------------------------------------------------------------|
| Push-ups/sit-ups need a side view      | On-screen positioning hint per exercise; visibility gating        |
| Low light hurts landmark quality       | Visibility threshold + "move to better light" overlay message     |
| Camera at bad height for floor work    | Document recommended setup: camera ~0.5–1 m high, 2–3 m away      |
| TTS lag during fast reps               | Speech queue with drop-intermediate policy                        |
| Multiple people in frame               | MediaPipe Pose tracks the most prominent person (v1: one person)  |
| Windows camera privacy settings block access | Startup check with a clear error message and instructions    |

---

## 8. Future (v2+) Ideas
- Automatic exercise recognition (run all detectors, pick the confident one).
- Form feedback ("go lower on your squat").
- Workout routines (circuits with rest timers), session history/stats dashboard.
- Native UI (PySide6) replacing the OpenCV window.
