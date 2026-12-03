"""HarmonyOS screenshots and input using HDC and the device's UI Test service."""

import asyncio
import base64
import io
import math
import tempfile
import uuid
from contextlib import suppress
from pathlib import Path

from PIL import Image

from ..core.screenshot_device import ScreenshotDevice
from ..shared.types import Size
from .hdc import HdcClient

_KEYS = {
    "enter": "2054",
    "backspace": "2055",
    "tab": "2049",
    "escape": "2070",
    "home": "Home",
    "arrowup": "2012",
    "arrowdown": "2013",
    "arrowleft": "2014",
    "arrowright": "2015",
    "space": "2050",
    "delete": "2071",
    "alt": "2045",
    "shift": "2047",
    "control": "2072",
    "meta": "2076",
    "back": "Back",
    "power": "Power",
}
_KEY_ALIASES = {
    "return": "enter",
    "esc": "escape",
    "ctrl": "control",
    "up": "arrowup",
    "down": "arrowdown",
    "left": "arrowleft",
    "right": "arrowright",
}


def _coordinate(value: float) -> str:
    if not math.isfinite(value) or value < 0:
        raise ValueError("HDC coordinates must be non-negative and finite")
    return str(math.floor(value + 0.5))


class HarmonyDevice(ScreenshotDevice):
    def __init__(
        self,
        device_id: str,
        *,
        hdc_path: str | None = None,
        app_name_mapping: dict[str, str] | None = None,
    ) -> None:
        if not device_id:
            raise ValueError("Harmony device ID is required")
        self.device_id = device_id
        self._hdc = HdcClient(hdc_path, device_id)
        self._aliases = {
            name.strip().casefold(): target for name, target in (app_name_mapping or {}).items()
        }
        self._remote = f"/data/local/tmp/pymidscene-{uuid.uuid4().hex}.jpeg"
        self._frame_lock = asyncio.Lock()
        self._has_remote_frame = False
        self._size: Size | None = None
        self._last_tap: tuple[float, float] | None = None
        self._destroyed = False
        self._abilities: dict[str, tuple[str, str]] = {}

    async def connect(self) -> None:
        await self.get_size()

    def _ensure_open(self) -> None:
        if self._destroyed:
            raise RuntimeError(f"Harmony device {self.device_id} has been destroyed")

    async def capture_screenshot_with_size(self) -> tuple[str, Size]:
        async with self._frame_lock:
            self._ensure_open()
            with tempfile.TemporaryDirectory(prefix="pymidscene-hdc-") as directory:
                local = Path(directory) / "screen.jpeg"
                for attempt in range(2):
                    self._has_remote_frame = True
                    await self._hdc.checked_shell("snapshot_display", "-f", self._remote)
                    await self._hdc.exec("file", "recv", self._remote, str(local))
                    data = local.read_bytes()
                    if data:
                        with Image.open(io.BytesIO(data)) as image:
                            image.load()
                            width, height = image.size
                        self._size = Size(width=width, height=height, dpr=None)
                        encoded = base64.b64encode(data).decode("ascii")
                        return encoded, self._size
                    if attempt == 0:
                        await asyncio.sleep(0.2)
        raise RuntimeError("HDC returned an empty screenshot after two attempts")

    async def _input(self, operation: str, *args: str) -> None:
        self._ensure_open()
        await self._hdc.ui_input(operation, *args)

    async def click(self, x: float, y: float) -> None:
        await self._input("click", _coordinate(x), _coordinate(y))
        self._last_tap = (x, y)

    async def double_click(self, x: float, y: float) -> None:
        await self._input("doubleClick", _coordinate(x), _coordinate(y))
        self._last_tap = (x, y)

    async def long_press(self, x: float, y: float, duration: int = 500) -> None:
        await self._input("longClick", _coordinate(x), _coordinate(y))
        self._last_tap = (x, y)

    async def drag_and_drop(self, x: float, y: float, to_x: float, to_y: float) -> None:
        await self._input("drag", *map(_coordinate, (x, y, to_x, to_y)))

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
        vectors = {"up": (0, 1), "down": (0, -1), "left": (1, 0), "right": (-1, 0)}
        if direction not in vectors:
            raise ValueError(f"Unknown scroll direction: {direction}")
        dx, dy = vectors[direction]
        size = self._size or await self.get_size()
        width, height = size["width"], size["height"]
        horizontal = dx != 0
        limit = width if horizontal else height
        amount = limit * 0.45 if distance is None else float(distance)
        if not math.isfinite(amount) or amount < 0:
            raise ValueError("Scroll distance must be non-negative and finite")
        if amount == 0 or limit < 3:
            return
        amount = min(amount, limit - 2)
        if x is None:
            x = width * (0.5 - 0.25 * dx)
        if y is None:
            y = height * (0.5 - 0.25 * dy)
        if horizontal:
            low, high = (1, width - 1 - amount) if dx > 0 else (1 + amount, width - 1)
            x = max(low, min(x, high))
        else:
            low, high = (1, height - 1 - amount) if dy > 0 else (1 + amount, height - 1)
            y = max(low, min(y, high))
        await self._input("swipe", *map(_coordinate, (x, y, x + dx * amount, y + dy * amount)))

    async def key_press(self, key: str) -> None:
        name = "space" if key == " " else key.strip().lower()
        if len(name) == 1 and "a" <= name <= "z":
            code = str(2017 + ord(name) - ord("a"))
        elif len(name) == 1 and "0" <= name <= "9":
            code = str(2000 + int(name))
        else:
            code = _KEYS.get(_KEY_ALIASES.get(name, name))
        if code is None:
            raise ValueError(f"Unsupported HarmonyOS keyboard key: {key!r}")
        await self._input("keyEvent", code)

    async def input_text(
        self,
        text: str,
        x: float | None = None,
        y: float | None = None,
        mode: str | None = None,
        *,
        clear_first: bool = True,
    ) -> None:
        mode = mode or ("replace" if clear_first else "append")
        if mode not in ("replace", "append", "clear"):
            raise ValueError(f"Unsupported input mode: {mode}")
        point = (x, y) if x is not None and y is not None else self._last_tap
        if point is None:
            raise ValueError("Harmony text input needs coordinates or a previous tap")
        if mode != "append":
            if x is not None and y is not None:
                await self.click(x, y)
            await self._input("keyEvent", "2072", "2017")
            await self._input("keyEvent", "2055")
        if mode != "clear" and text:
            await self._input("inputText", *map(_coordinate, point), text)

    async def back(self) -> None:
        await self.key_press("Back")

    async def home(self) -> None:
        await self.key_press("Home")

    async def recent_apps(self) -> None:
        await self._input("keyEvent", "10011")

    async def run_hdc_shell(self, command: str) -> str:
        self._ensure_open()
        return await self._hdc.shell(command)

    async def launch(self, target: str) -> None:
        self._ensure_open()
        target = self._aliases.get(target.strip().casefold(), target)
        if "://" in target:
            await self._hdc.checked_shell("aa", "start", "-U", target)
        elif "/" in target:
            bundle, ability = target.split("/", 1)
            await self._hdc.checked_shell("aa", "start", "-a", ability, "-b", bundle)
        else:
            cached = self._abilities.get(target)
            ability, module = cached or await self._hdc.resolve_ability(target)
            try:
                await self._hdc.checked_shell(
                    "aa", "start", "-a", ability, "-b", target, "-m", module
                )
            except RuntimeError:
                self._abilities.pop(target, None)
                if not cached:
                    raise
                ability, module = await self._hdc.resolve_ability(target)
                if cached == (ability, module):
                    raise
                await self._hdc.checked_shell(
                    "aa", "start", "-a", ability, "-b", target, "-m", module
                )
            self._abilities[target] = (ability, module)

    async def terminate(self, target: str) -> None:
        self._ensure_open()
        bundle = self._aliases.get(target.strip().casefold(), target).split("/", 1)[0]
        await self._hdc.checked_shell("aa", "force-stop", bundle)

    async def destroy(self) -> None:
        async with self._frame_lock:
            self._destroyed = True
            if self._has_remote_frame:
                with suppress(OSError, RuntimeError, TimeoutError):
                    await self._hdc.checked_shell("rm", "-f", self._remote)
                self._has_remote_frame = False
