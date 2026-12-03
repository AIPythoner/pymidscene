"""Desktop control over the upstream native RDP helper's JSON-line protocol."""

import asyncio
import json
import math
import os
import shutil
import sys
from contextlib import suppress
from pathlib import Path
from typing import Any

from ..core.screenshot_device import ScreenshotDevice
from ..shared.types import Size


class RDPDevice(ScreenshotDevice):
    def __init__(
        self,
        host: str,
        *,
        helper_path: str | None = None,
        timeout: float = 30,
        **connection_options: Any,
    ) -> None:
        if not isinstance(host, str) or not host.strip():
            raise ValueError("RDP requires a hostname")
        self._config = {
            "host": host.strip().removeprefix("[").removesuffix("]"),
            **connection_options,
        }
        self._helper_path = helper_path
        self._timeout = timeout
        self._process: asyncio.subprocess.Process | None = None
        self._sequence = 0
        self._lock = asyncio.Lock()

    def _find_helper(self) -> str:
        override = self._helper_path or os.environ.get("MIDSCENE_RDP_HELPER")
        if override:
            return override
        executable = "rdp-helper.exe" if sys.platform == "win32" else "rdp-helper"
        from_path = shutil.which(executable)
        if from_path:
            return from_path
        roots = [
            Path.cwd() / "node_modules",
            *map(Path, os.environ.get("NODE_PATH", "").split(os.pathsep)),
        ]
        for root in roots:
            candidate = root / "@midscene" / "computer" / "bin" / sys.platform / executable
            if candidate.is_file():
                return str(candidate.resolve())
        raise RuntimeError(
            "Set MIDSCENE_RDP_HELPER to the path of the Midscene v1.19.0 native RDP helper"
        )

    async def _close(self) -> None:
        process, self._process = self._process, None
        if process is None:
            return
        assert process.stdin is not None
        process.stdin.close()
        try:
            await asyncio.wait_for(process.wait(), 2)
        except asyncio.TimeoutError:
            with suppress(ProcessLookupError):
                process.kill()
            await process.wait()

    async def _request(self, request: dict, response_type: str) -> dict:
        process = self._process
        if process is None or process.returncode is not None:
            raise RuntimeError("RDP session is disconnected")
        assert process.stdin is not None and process.stdout is not None
        self._sequence += 1
        request_id = str(self._sequence)
        try:
            process.stdin.write(json.dumps({"id": request_id, "payload": request}).encode() + b"\n")
            await asyncio.wait_for(process.stdin.drain(), self._timeout)
            line = await asyncio.wait_for(process.stdout.readline(), self._timeout)
            if not line:
                raise RuntimeError("RDP helper closed its output")
            response = json.loads(line)
            if not isinstance(response, dict) or response.get("id") != request_id:
                raise RuntimeError("Unexpected response from the RDP helper")
            if response.get("ok") is True:
                payload = response.get("payload")
                if not isinstance(payload, dict) or payload.get("type") != response_type:
                    raise RuntimeError(f"RDP helper did not return {response_type}")
                return payload
        except BaseException:
            await self._close()
            raise
        error = response.get("error", {})
        message = error.get("message", "Unknown error") if isinstance(error, dict) else str(error)
        raise RuntimeError(f"RDP {request['type']} failed: {message}")

    async def connect(self) -> None:
        async with self._lock:
            if self._process is not None and self._process.returncode is None:
                return
            await self._close()
            self._process = await asyncio.create_subprocess_exec(
                self._find_helper(),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                limit=64 * 1024 * 1024,
            )
            try:
                await self._request({"type": "connect", "config": self._config}, "connected")
            except BaseException:
                await self._close()
                raise

    async def destroy(self) -> None:
        async with self._lock:
            try:
                if self._process is not None and self._process.returncode is None:
                    await self._request({"type": "disconnect"}, "ok")
            finally:
                await self._close()

    async def capture_screenshot_with_size(self) -> tuple[str, Size]:
        async with self._lock:
            frame = await self._request({"type": "screenshot"}, "screenshot")
            size = await self._request({"type": "size"}, "size")
        image = frame["base64"].split(",", 1)[-1]
        return image, {**size["size"], "dpr": size["size"].get("dpr", 1)}

    async def get_size(self) -> Size:
        async with self._lock:
            frame = await self._request({"type": "size"}, "size")
        return {**frame["size"], "dpr": frame["size"].get("dpr", 1)}

    async def _move(self, x: float, y: float) -> None:
        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError("Pointer coordinates must be finite")
        await self._request(
            {"type": "mouseMove", "x": max(0, round(x)), "y": max(0, round(y))}, "ok"
        )

    async def _button(self, button: str, action: str) -> None:
        await self._request({"type": "mouseButton", "button": button, "action": action}, "ok")

    async def _click(self, x: float, y: float, button: str, action: str = "click") -> None:
        async with self._lock:
            await self._move(x, y)
            await self._button(button, action)

    async def click(self, x: float, y: float) -> None:
        await self._click(x, y, "left")

    async def double_click(self, x: float, y: float) -> None:
        await self._click(x, y, "left", "doubleClick")

    async def right_click(self, x: float, y: float) -> None:
        await self._click(x, y, "right")

    async def middle_click(self, x: float, y: float) -> None:
        await self._click(x, y, "middle")

    async def hover(self, x: float, y: float) -> None:
        async with self._lock:
            await self._move(x, y)

    async def long_press(self, x: float, y: float, duration: int = 500) -> None:
        async with self._lock:
            await self._move(x, y)
            await self._button("left", "down")
            try:
                await asyncio.sleep(duration / 1000)
            finally:
                if self._process is not None:
                    await self._button("left", "up")

    async def drag_and_drop(self, x: float, y: float, to_x: float, to_y: float) -> None:
        async with self._lock:
            await self._move(x, y)
            await self._button("left", "down")
            try:
                await self._move(to_x, to_y)
            finally:
                if self._process is not None:
                    await self._button("left", "up")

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
        if direction not in ("up", "down", "left", "right") or (
            distance is not None and distance < 0
        ):
            raise ValueError("Scroll requires a valid direction and non-negative distance")
        if distance == 0:
            return
        request = {
            "type": "wheel",
            "direction": direction,
            "amount": 300 if distance is None else distance,
        }
        if x is not None and y is not None:
            request.update(x=round(x), y=round(y))
        async with self._lock:
            await self._request(request, "ok")

    async def key_press(self, key: str) -> None:
        async with self._lock:
            await self._request({"type": "keyPress", "keyName": key}, "ok")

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
        async with self._lock:
            if x is not None and y is not None:
                await self._move(x, y)
                await self._button("left", "click")
            if mode != "append":
                await self._request({"type": "clearInput"}, "ok")
            if mode != "clear" and text:
                await self._request({"type": "typeText", "text": text}, "ok")
