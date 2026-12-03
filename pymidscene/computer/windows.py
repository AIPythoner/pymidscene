"""Windows desktop input that sends text independently of the keyboard layout."""

import ctypes
from ctypes import wintypes


class _KeyboardInput(ctypes.Structure):
    _fields_ = [
        ("virtual_key", wintypes.WORD),
        ("scan", wintypes.WORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extra", ctypes.c_size_t),
    ]


class _MouseInput(ctypes.Structure):
    _fields_ = [
        ("x", wintypes.LONG),
        ("y", wintypes.LONG),
        ("data", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extra", ctypes.c_size_t),
    ]


class _InputData(ctypes.Union):
    _fields_ = [("keyboard", _KeyboardInput), ("mouse", _MouseInput)]


class _Input(ctypes.Structure):
    _fields_ = [("kind", wintypes.DWORD), ("data", _InputData)]


def type_unicode(character: str) -> None:
    encoded = character.encode("utf-16-le")
    units = [int.from_bytes(encoded[i : i + 2], "little") for i in range(0, len(encoded), 2)]
    events = [
        _Input(1, _InputData(keyboard=_KeyboardInput(0, unit, flags, 0, 0)))
        for unit in units
        for flags in (0x4, 0x6)
    ]
    # A separate function binding keeps pynput's INPUT signature intact.
    send = ctypes.WinDLL("user32", use_last_error=True).SendInput
    send.argtypes = [wintypes.UINT, ctypes.POINTER(_Input), ctypes.c_int]
    send.restype = wintypes.UINT
    if send(len(events), (_Input * len(events))(*events), ctypes.sizeof(_Input)) != len(events):
        raise RuntimeError("Windows did not accept the text input events")
