"""Pause whatever media is playing on the system (e.g., YouTube in Chrome).

Primary: Windows Global System Media Transport Controls (the API behind the
volume-overlay play/pause buttons) - pauses only sessions that are actually
playing. Fallback: simulate the keyboard media Play/Pause key (a toggle).
"""
from __future__ import annotations

import ctypes


def pause_playing_media() -> list:
    """Pause all playing media sessions; returns the app ids that were paused."""
    try:
        return _pause_via_winrt()
    except Exception:
        return _pause_via_media_key()


def _pause_via_winrt() -> list:
    import asyncio

    from winrt.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionManager as _Manager,
        GlobalSystemMediaTransportControlsSessionPlaybackStatus as _Status,
    )

    async def _pause_all():
        paused = []
        manager = await _Manager.request_async()
        for session in manager.get_sessions():
            info = session.get_playback_info()
            if info.playback_status == _Status.PLAYING:
                if await session.try_pause_async():
                    paused.append(str(session.source_app_user_model_id))
        return paused

    return asyncio.run(_pause_all())


def _pause_via_media_key() -> list:
    """Toggle the global media Play/Pause key (best-effort fallback)."""
    VK_MEDIA_PLAY_PAUSE = 0xB3
    KEYEVENTF_EXTENDEDKEY = 0x1
    KEYEVENTF_KEYUP = 0x2
    user32 = ctypes.windll.user32
    user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, KEYEVENTF_EXTENDEDKEY, 0)
    user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0,
                       KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)
    return ["media-key-toggle"]
