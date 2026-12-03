"""Local Socket.IO control channel for the Midscene Chrome extension."""

import asyncio
import base64
import io
import re
from contextlib import suppress

import socketio
from aiohttp import web
from PIL import Image

from ..core.screenshot_device import ScreenshotDevice
from ..shared.types import Size
from ..shared.utils import resize_image_base64_to_size
from .playwright.page import WebPage


def _allowed_origin(origin, environ=None) -> bool:
    return origin is None or bool(re.fullmatch(r"chrome-extension://[a-p]{32}", origin))


class BridgeDevice(ScreenshotDevice):
    interface_type = "page-over-chrome-extension-bridge"

    def __init__(self, *, timeout: float = 30) -> None:
        self.timeout = timeout
        self._server = socketio.AsyncServer(
            async_mode="aiohttp",
            cors_allowed_origins=_allowed_origin,
            ping_timeout=60,
            max_http_buffer_size=100 * 1024 * 1024,
        )
        self._transport_tasks: set[asyncio.Task] = set()
        start_transport_task = self._server.eio.start_background_task

        def track_transport_task(target, *args, **kwargs):
            task = start_transport_task(target, *args, **kwargs)
            self._transport_tasks.add(task)
            task.add_done_callback(self._transport_tasks.discard)
            return task

        # Engine.IO schedules heartbeat tasks independently of aiohttp handlers.
        self._server.eio.start_background_task = track_transport_task
        self._app = web.Application()
        self._server.attach(self._app)
        self._runner = None
        self._closing = False
        self.port = None
        self._sid = None
        self._connected = asyncio.Event()
        self._sequence = 0
        self._pending: dict[str, asyncio.Future] = {}
        self._emit_lock = asyncio.Lock()
        self._server.on("connect", self._on_connect)
        self._server.on("disconnect", self._on_disconnect)
        self._server.on("bridge-call-response", self._on_response)

    async def start(self, port: int = 3766) -> None:
        if self._runner is not None:
            raise RuntimeError("Chrome Bridge is already listening")
        runner = web.AppRunner(self._app, shutdown_timeout=5)
        try:
            await runner.setup()
            await web.TCPSite(runner, "127.0.0.1", port).start()
        except BaseException:
            await runner.cleanup()
            raise
        self._runner = runner
        self.port = runner.addresses[0][1]

    async def _on_connect(self, sid, environ, auth=None):
        if self._closing or self._sid is not None or not _allowed_origin(environ.get("HTTP_ORIGIN")):
            return False
        if "MIDSCENE_BRIDGE_SIGNAL_KILL" in environ.get("QUERY_STRING", ""):
            return False
        self._sid = sid
        await self._server.emit("bridge-connected", {"version": "1.19.0"}, to=sid)
        self._connected.set()
        return True

    async def _on_disconnect(self, sid, reason=None):
        if sid == self._sid:
            self._sid = None
            self._connected.clear()
            for future in self._pending.values():
                if not future.done():
                    future.set_exception(
                        RuntimeError(f"Chrome Bridge disconnected: {reason or 'closed'}")
                    )

    async def _on_response(self, sid, payload):
        if (
            sid != self._sid
            or not isinstance(payload, dict)
            or not isinstance(payload.get("id"), str)
        ):
            return
        future = self._pending.get(payload["id"])
        if future is None or future.done():
            return
        if error := payload.get("error"):
            future.set_exception(RuntimeError(str(error)))
        else:
            future.set_result(payload.get("response"))

    async def call(self, method: str, *args):
        async def request():
            await self._connected.wait()
            async with self._emit_lock:
                if self._sid is None:
                    raise RuntimeError("Chrome Bridge disconnected before the call")
                self._sequence += 1
                request_id = str(self._sequence)
                future = asyncio.get_running_loop().create_future()
                self._pending[request_id] = future
                try:
                    await self._server.emit(
                        "bridge-call",
                        {
                            "id": request_id,
                            "method": method,
                            "args": list(args),
                        },
                        to=self._sid,
                    )
                except BaseException:
                    self._pending.pop(request_id, None)
                    raise
            try:
                return await future
            finally:
                self._pending.pop(request_id, None)

        try:
            return await asyncio.wait_for(request(), self.timeout)
        except asyncio.TimeoutError as exc:
            raise RuntimeError(f"Chrome Bridge timed out calling {method}") from exc

    async def connect_current_tab(self, tab_id: int | None = None, **options) -> None:
        if tab_id is not None:
            options["tabId"] = tab_id
        await self.call("connectCurrentTab", options)

    async def connect_new_tab(self, url: str, **options) -> None:
        await self.call("connectNewTabWithUrl", url, options)

    async def list_tabs(self):
        return await self.call("getBrowserTabList")

    async def select_tab(self, tab_id: int) -> None:
        await self.call("setActiveTabId", tab_id)

    async def capture_screenshot_with_size(self) -> tuple[str, Size]:
        size = await self.get_size()
        encoded = (await self.call("screenshotBase64")).split(",", 1)[-1]
        with Image.open(io.BytesIO(base64.b64decode(encoded, validate=True))) as image:
            if image.size != (size["width"], size["height"]):
                encoded = resize_image_base64_to_size(encoded, size["width"], size["height"])
        return encoded, size

    async def get_size(self) -> Size:
        size = await self.call("size")
        return Size(width=size["width"], height=size["height"], dpr=1)

    async def click(self, x: float, y: float) -> None:
        await self.call("mouse.click", x, y)

    async def right_click(self, x: float, y: float) -> None:
        await self.call("mouse.click", x, y, {"button": "right"})

    async def middle_click(self, x: float, y: float) -> None:
        await self.call("mouse.click", x, y, {"button": "middle"})

    async def double_click(self, x: float, y: float) -> None:
        await self.call("mouse.click", x, y, {"count": 2})

    async def hover(self, x: float, y: float) -> None:
        await self.call("mouse.move", x, y)

    async def scroll(
        self, direction: str, distance: int | None = None, *, start_point=None
    ) -> None:
        dx, dy = {"down": (0, 1), "up": (0, -1), "right": (1, 0), "left": (-1, 0)}[direction]
        amount = distance if distance is not None else 500
        await self.call("mouse.wheel", dx * amount, dy * amount, *(start_point or ()))

    async def key_press(self, key: str) -> None:
        keys = [{"key": part} for part in WebPage._normalize_key(key).split("+")]
        await self.call("keyboard.press", keys)

    async def input_text(
        self,
        text: str,
        x=None,
        y=None,
        clear_first=True,
        *,
        input_strategy: str | None = None,
        keyboard_type_delay: float | None = None,
    ) -> None:
        if x is not None and y is not None:
            await self.click(x, y)
        if clear_first:
            platform = await self.evaluate_javascript("navigator.platform")
            await self.key_press("Meta+a" if platform.startswith("Mac") else "Control+a")
            await self.key_press("Backspace")
        if input_strategy == "sequential":
            for character in text:
                await self.call("keyboard.insertText", character)
                if keyboard_type_delay:
                    await asyncio.sleep(keyboard_type_delay / 1000)
        elif text:
            await self.call("keyboard.insertText", text)

    async def drag_and_drop(self, x: float, y: float, to_x: float, to_y: float) -> None:
        await self.call("mouse.drag", {"x": x, "y": y}, {"x": to_x, "y": to_y})

    async def evaluate_javascript(self, script: str):
        response = await self.call("evaluateJavaScript", script)
        if not isinstance(response, dict):
            raise RuntimeError("Chrome Bridge returned an invalid JavaScript result")
        if details := response.get("exceptionDetails"):
            exception = details.get("exception") or {}
            raise RuntimeError(
                exception.get("description") or details.get("text", "JavaScript failed")
            )
        return response.get("result", {}).get("value")

    async def navigate(self, url: str) -> None:
        await self.call("navigate", url)

    async def reload(self) -> None:
        await self.call("reload")

    async def go_back(self) -> None:
        await self.call("goBack")

    async def wait_for_network_idle(self, timeout=None) -> None:
        await self.call("waitUntilNetworkIdle")

    async def disconnect(self) -> None:
        if self._sid is not None:
            with suppress(RuntimeError, asyncio.TimeoutError):
                await asyncio.wait_for(self.call("destroy"), 2)
        if self._sid is not None:
            await self._server.disconnect(self._sid)

    async def destroy(self) -> None:
        runner, self._runner = self._runner, None
        if runner is None:
            return
        self._closing = True
        try:
            await self.disconnect()
        finally:
            try:
                for sid in tuple(self._server.eio.sockets):
                    with suppress(asyncio.TimeoutError):
                        await asyncio.wait_for(self._server.eio.disconnect(sid), 2)
                await self._server.shutdown()
            finally:
                tasks = tuple(self._transport_tasks)
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                await runner.cleanup()
