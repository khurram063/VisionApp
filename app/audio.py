"""Text-to-speech worker thread.

Every message is queued and spoken in order. A fresh pyttsx3 engine is
created per utterance: on Windows, a reused SAPI engine goes silent after
its first runAndWait() when driven from a worker thread.
"""
from __future__ import annotations

import queue
import threading


class Speaker:
    _STOP = object()

    def __init__(self):
        self._queue: queue.Queue = queue.Queue()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def say(self, text: str) -> None:
        """Queue a sentence; everything queued is spoken, in order."""
        self._queue.put(text)

    def _loop(self) -> None:
        import pyttsx3  # must be used on this thread

        while True:
            text = self._queue.get()
            if text is self._STOP:
                break
            try:
                engine = pyttsx3.init()
                engine.say(text)
                engine.runAndWait()
                engine.stop()
                del engine  # drop the cached instance so the next init() is fresh
            except Exception:
                pass  # audio failure must never kill the app

    def close(self) -> None:
        self._queue.put(self._STOP)
        self._thread.join(timeout=10)
