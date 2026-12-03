"""Local desktop capture and pointer input in display-relative coordinates."""

import asyncio
import base64
import math
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from contextlib import contextmanager, suppress
from dataclasses import dataclass

from ..core.screenshot_device import ScreenshotDevice
from ..shared.types import Size
from ..shared.utils import resize_image_base64_to_size
from .xvfb import stop_xvfb

_KEY_ALIASES = {
    "arrowup": "up",
    "arrowdown": "down",
    "arrowleft": "left",
    "arrowright": "right",
    "control": "ctrl",
    "command": "cmd",
    "meta": "cmd",
    "return": "enter",
    "escape": "esc",
    "pageup": "page_up",
    "pagedown": "page_down",
}
_X11_KEYS = {
    "esc": "Escape",
    "enter": "Return",
    "backspace": "BackSpace",
    "delete": "Delete",
    "tab": "Tab",
    "space": "space",
    "home": "Home",
    "end": "End",
    "cmd": "Super",
    "page_up": "Prior",
    "page_down": "Next",
    "insert": "Insert",
    "up": "Up",
    "down": "Down",
    "left": "Left",
    "right": "Right",
}
_WHEEL = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}


@dataclass(frozen=True)
class DisplayInfo:
    id: str
    name: str
    primary: bool
    left: int
    top: int
    width: int
    height: int


@contextmanager
def _physical_pixels():
    if sys.platform != "win32":
        yield
        return
    import ctypes

    set_context = ctypes.windll.user32.SetThreadDpiAwarenessContext
    set_context.argtypes = [ctypes.c_void_p]
    set_context.restype = ctypes.c_void_p
    previous = set_context(ctypes.c_void_p(-4))
    if not previous:
        raise RuntimeError("Failed to select Windows per-monitor DPI awareness")
    try:
        yield
    finally:
        set_context(previous)


class ComputerDevice(ScreenshotDevice):
    """Control a local Windows, macOS, or X11 desktop."""

    def __init__(
        self,
        *,
        display_id: str | None = None,
        display: str | None = None,
        keyboard_type_delay: float = 0,
        input_strategy: str = "legacy",
    ) -> None:
        if sys.platform not in ("win32", "darwin", "linux"):
            raise RuntimeError(f"Desktop control is unavailable on {sys.platform}")
        if display is not None and sys.platform != "linux":
            raise ValueError("An X11 display can only be selected on Linux")
        self.display_id = str(display_id) if display_id is not None else None
        self.display = display
        self.keyboard_type_delay = keyboard_type_delay
        self.input_strategy = input_strategy
        self._lock = asyncio.Lock()
        self._destroyed = False
        self._xvfb: asyncio.subprocess.Process | None = None

    async def _run(self, function: Callable, *args):
        async with self._lock:
            if self._destroyed:
                raise RuntimeError("Computer device has been destroyed")
            task = asyncio.create_task(asyncio.to_thread(self._native_call, function, args))
            try:
                return await asyncio.shield(task)
            except asyncio.CancelledError:
                await asyncio.gather(task, return_exceptions=True)
                raise

    @staticmethod
    def _native_call(function: Callable, args: tuple):
        with _physical_pixels():
            return function(*args)

    def _capture_backend(self):
        try:
            from mss import MSS
        except ImportError as exc:
            raise RuntimeError("Install pymidscene[computer] to capture a desktop") from exc
        return MSS(display=self.display) if sys.platform == "linux" else MSS()

    @staticmethod
    def _displays(capture) -> list[DisplayInfo]:
        primary = capture.primary_monitor
        return [
            DisplayInfo(
                str(monitor.get("unique_id", index)),
                str(monitor.get("name") or f"Display {index}"),
                monitor == primary,
                monitor["left"],
                monitor["top"],
                monitor["width"],
                monitor["height"],
            )
            for index, monitor in enumerate(capture.monitors[1:], 1)
        ]

    def _monitor(self, capture):
        if self.display_id is None:
            return capture.primary_monitor
        for index, monitor in enumerate(capture.monitors[1:], 1):
            if self.display_id in (str(index), monitor.get("unique_id"), monitor.get("output")):
                return monitor
        raise ValueError(f"Desktop display {self.display_id!r} was not found")

    async def list_displays(self) -> list[DisplayInfo]:
        def read():
            with self._capture_backend() as capture:
                return self._displays(capture)

        return await self._run(read)

    async def connect(self) -> None:
        await self.get_size()

    async def get_size(self) -> Size:
        def read():
            with self._capture_backend() as capture:
                monitor = self._monitor(capture)
                return Size(width=monitor["width"], height=monitor["height"], dpr=1)

        return await self._run(read)

    async def capture_screenshot_with_size(self) -> tuple[str, Size]:
        def capture_frame():
            with self._capture_backend() as capture:
                from mss.tools import to_png

                monitor = self._monitor(capture)
                frame = capture.grab(monitor)
                encoded = base64.b64encode(to_png(frame.rgb, frame.size)).decode("ascii")
                # Quartz reports monitor bounds in points and may capture backing pixels.
                width, height = monitor["width"], monitor["height"]
                if (frame.width, frame.height) != (width, height):
                    encoded = resize_image_base64_to_size(encoded, width, height)
                return encoded, Size(width=width, height=height, dpr=1)

        return await self._run(capture_frame)

    def _position(self, x: float, y: float) -> tuple[int, int]:
        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError("Pointer coordinates must be finite")
        with self._capture_backend() as capture:
            monitor = self._monitor(capture)
            return (
                monitor["left"] + min(max(0, round(x)), monitor["width"] - 1),
                monitor["top"] + min(max(0, round(y)), monitor["height"] - 1),
            )

    def _xdotool(self, *args: str) -> None:
        executable = shutil.which("xdotool")
        if executable is None:
            raise RuntimeError("Install xdotool to send input to an X11 desktop")
        env = {**os.environ, "DISPLAY": self.display} if self.display else None
        subprocess.run([executable, *args], env=env, check=True, timeout=20)

    @staticmethod
    def _controllers():
        try:
            from pynput import keyboard, mouse
        except ImportError as exc:
            raise RuntimeError("Install pymidscene[computer] to send desktop input") from exc
        return keyboard, mouse

    def _pointer(self, x: float, y: float, button: str | None = None, count: int = 1) -> None:
        position = self._position(x, y)
        if sys.platform == "linux":
            click = (
                [
                    "click",
                    "--repeat",
                    str(count),
                    {"left": "1", "middle": "2", "right": "3"}[button],
                ]
                if button
                else []
            )
            self._xdotool("mousemove", "--", *map(str, position))
            if click:
                self._xdotool(*click)
        else:
            _, mouse = self._controllers()
            pointer = mouse.Controller()
            pointer.position = position
            if button:
                pointer.click(getattr(mouse.Button, button), count)

    async def click(self, x: float, y: float) -> None:
        await self._run(self._pointer, x, y, "left")

    async def right_click(self, x: float, y: float) -> None:
        await self._run(self._pointer, x, y, "right")

    async def middle_click(self, x: float, y: float) -> None:
        await self._run(self._pointer, x, y, "middle")

    async def double_click(self, x: float, y: float) -> None:
        await self._run(self._pointer, x, y, "left", 2)

    async def hover(self, x: float, y: float) -> None:
        await self._run(self._pointer, x, y)

    def _button_down_up(self, position, target, duration: float = 0) -> None:
        self._pointer(*position)
        if sys.platform == "linux":
            self._xdotool("mousedown", "1")
            try:
                self._pointer(*target)
                time.sleep(duration)
            finally:
                self._xdotool("mouseup", "1")
        else:
            _, mouse = self._controllers()
            pointer = mouse.Controller()
            pointer.press(mouse.Button.left)
            try:
                pointer.position = self._position(*target)
                time.sleep(duration)
            finally:
                pointer.release(mouse.Button.left)

    async def long_press(self, x: float, y: float, duration: int = 500) -> None:
        await self._run(self._button_down_up, (x, y), (x, y), duration / 1000)

    async def drag_and_drop(self, x: float, y: float, to_x: float, to_y: float) -> None:
        await self._run(self._button_down_up, (x, y), (to_x, to_y))

    async def scroll(
        self,
        direction: str,
        distance: int | None = None,
        x: float | None = None,
        y: float | None = None,
        *,
        start_point=None,
    ) -> None:
        if start_point is not None:
            x, y = start_point
        if direction not in _WHEEL or (distance is not None and distance < 0):
            raise ValueError("Scroll requires a valid direction and non-negative distance")
        if distance == 0:
            return
        detents = 3 if distance is None else max(1, round(distance / 120))
        dx, dy = _WHEEL[direction]

        def wheel():
            if x is not None and y is not None:
                self._pointer(x, y)
            if sys.platform == "linux":
                button = {"up": "4", "down": "5", "left": "6", "right": "7"}[direction]
                self._xdotool("click", "--repeat", str(detents), button)
            else:
                _, mouse = self._controllers()
                mouse.Controller().scroll(dx * detents, dy * detents)

        await self._run(wheel)

    def _press(self, key: str) -> None:
        parts = [part.strip().lower() for part in key.split("+")]
        keys = [_KEY_ALIASES.get(part, part) for part in parts]
        if not all(keys):
            raise ValueError(f"Invalid keyboard shortcut: {key!r}")
        if sys.platform == "linux":
            x11 = [
                _X11_KEYS.get(part, part.upper() if part.startswith("f") else part) for part in keys
            ]
            self._xdotool("key", "--clearmodifiers", "--", "+".join(x11))
        else:
            keyboard, _ = self._controllers()
            resolved = [
                part if len(part) == 1 else getattr(keyboard.Key, part, None) for part in keys
            ]
            if None in resolved:
                raise ValueError(f"Unsupported desktop keyboard key: {key!r}")
            controller = keyboard.Controller()
            with controller.pressed(*resolved[:-1]):
                controller.tap(resolved[-1])

    async def key_press(self, key: str) -> None:
        await self._run(self._press, key)

    async def input_text(
        self,
        text: str,
        x: float | None = None,
        y: float | None = None,
        mode: str | None = None,
        *,
        clear_first: bool = True,
        input_strategy: str | None = None,
        keyboard_type_delay: float | None = None,
    ) -> None:
        strategy = self.input_strategy if input_strategy is None else input_strategy
        delay = self.keyboard_type_delay if keyboard_type_delay is None else keyboard_type_delay
        if (
            strategy not in ("legacy", "bulk", "sequential")
            or not math.isfinite(delay)
            or delay < 0
        ):
            raise ValueError("Invalid desktop input strategy or typing delay")
        if strategy == "bulk" and delay:
            raise ValueError("Bulk input requires a zero keyboard type delay")
        mode = mode or ("replace" if clear_first else "append")
        if mode not in ("replace", "append", "clear"):
            raise ValueError(f"Unsupported input mode: {mode}")
        modifier = "cmd" if sys.platform == "darwin" else "ctrl"

        def send():
            if x is not None and y is not None:
                self._pointer(x, y, "left")
            if mode != "append":
                self._press(f"{modifier}+a")
                self._press("Backspace")
            if mode == "clear" or not text:
                return
            if strategy == "bulk" or (strategy == "legacy" and delay == 0):
                try:
                    import pyperclip

                    if (
                        sys.platform == "linux"
                        and self.display
                        and self.display != os.environ.get("DISPLAY")
                    ):
                        xsel = shutil.which("xsel")
                        if not xsel:
                            raise RuntimeError(
                                "Install xsel for clipboard input on the selected X11 display"
                            )
                        subprocess.run(
                            [xsel, "--clipboard", "--input"],
                            input=text.encode("utf-8"),
                            env={**os.environ, "DISPLAY": self.display},
                            check=True,
                            timeout=20,
                        )
                    else:
                        old = None
                        with suppress(pyperclip.PyperclipException):
                            old = pyperclip.paste()
                        pyperclip.copy(text)
                        try:
                            self._press(f"{modifier}+v")
                            time.sleep(0.1)
                        finally:
                            with suppress(pyperclip.PyperclipException):
                                if old is not None and pyperclip.paste() == text:
                                    pyperclip.copy(old)
                        return
                    self._press(f"{modifier}+v")
                    return
                except (ImportError, RuntimeError):
                    if strategy == "bulk":
                        raise
            if sys.platform == "linux":
                self._xdotool("type", "--clearmodifiers", "--delay", str(round(delay)), "--", text)
            elif sys.platform == "win32":
                from .windows import type_unicode

                for char in text:
                    type_unicode(char)
                    if delay:
                        time.sleep(delay / 1000)
            else:
                keyboard, _ = self._controllers()
                controller = keyboard.Controller()
                for char in text:
                    controller.type(char)
                    if delay:
                        time.sleep(delay / 1000)

        await self._run(send)

    async def destroy(self) -> None:
        async with self._lock:
            self._destroyed = True
            if self._xvfb is not None:
                await stop_xvfb(self._xvfb)
                self._xvfb = None
