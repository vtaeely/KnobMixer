from __future__ import annotations

import ctypes
from ctypes import wintypes

from app.services.logger_service import get_logger

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
VK_MEDIA_PLAY_PAUSE = 0xB3

ULONG_PTR = wintypes.WPARAM


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("union", INPUT_UNION),
    ]


user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT
user32.keybd_event.argtypes = [
    wintypes.BYTE,
    wintypes.BYTE,
    wintypes.DWORD,
    ULONG_PTR,
]
user32.keybd_event.restype = None


class MediaControlService:
    def __init__(self) -> None:
        self.logger = get_logger(__name__)

    def press_play_pause(self) -> bool:
        if self._send_input_play_pause():
            return True
        return self._keybd_event_play_pause()

    def _send_input_play_pause(self) -> bool:
        inputs = (INPUT * 2)(
            INPUT(
                type=INPUT_KEYBOARD,
                union=INPUT_UNION(ki=KEYBDINPUT(VK_MEDIA_PLAY_PAUSE, 0, 0, 0, 0)),
            ),
            INPUT(
                type=INPUT_KEYBOARD,
                union=INPUT_UNION(ki=KEYBDINPUT(VK_MEDIA_PLAY_PAUSE, 0, KEYEVENTF_KEYUP, 0, 0)),
            ),
        )

        sent = user32.SendInput(2, inputs, ctypes.sizeof(INPUT))
        if sent == 2:
            self.logger.info("Sent media Play/Pause key through SendInput")
            return True

        self.logger.warning("SendInput Play/Pause failed, WinError=%s", ctypes.get_last_error())
        return False

    def _keybd_event_play_pause(self) -> bool:
        try:
            user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, 0, 0)
            user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, KEYEVENTF_KEYUP, 0)
            self.logger.info("Sent media Play/Pause key through keybd_event")
            return True
        except Exception:
            self.logger.exception("keybd_event Play/Pause failed")
            return False
