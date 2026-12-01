"""Threaded webcam capture so the pipeline always sees the newest frame."""
from __future__ import annotations

import threading

import cv2


class Camera:
    def __init__(self, index: int = 0, width: int = 1280, height: int = 720):
        self._cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not self._cap.isOpened():
            # CAP_DSHOW sometimes fails on virtual cameras; retry default backend.
            self._cap = cv2.VideoCapture(index)
        if not self._cap.isOpened():
            raise RuntimeError(
                f"Could not open camera {index}. Check that a webcam is connected "
                "and that camera access is allowed in Windows Settings > Privacy "
                "& security > Camera."
            )
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self._lock = threading.Lock()
        self._frame = None
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        while self._running:
            ok, frame = self._cap.read()
            if not ok:
                continue
            with self._lock:
                self._frame = frame

    def read(self):
        """Latest BGR frame, mirrored, or None if nothing captured yet."""
        with self._lock:
            frame = self._frame
        if frame is None:
            return None
        return cv2.flip(frame, 1)

    def release(self) -> None:
        self._running = False
        self._thread.join(timeout=2)
        self._cap.release()
