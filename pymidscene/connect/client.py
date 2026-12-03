import os
from typing import Any
from urllib.parse import quote

import httpx

from ..core.types import ScreenshotItem, UIContext
from ..web_integration.base import AbstractInterface
from .preview import read_frames


class ConnectError(RuntimeError):
    def __init__(self, message: str, status: int | None = None, code: str | None = None):
        super().__init__(message)
        self.status = status
        self.code = code


class ConnectClient:
    def __init__(self, url: str | None = None, token: str | None = None):
        self.url = (url or os.getenv("MIDSCENE_CONNECT_URL") or "http://127.0.0.1:5820").rstrip("/")
        token = token or os.getenv("MIDSCENE_CONNECT_TOKEN")
        self._http = httpx.AsyncClient(
            base_url=self.url + "/api/",
            headers={"Authorization": f"Bearer {token}"} if token else {},
        )

    async def request(self, method: str, path: str, body: dict | None = None) -> dict:
        try:
            response = await self._http.request(method, path.lstrip("/"), json=body)
        except httpx.RequestError as exc:
            raise ConnectError(f"Cannot reach the device at {self.url}: {exc}") from exc
        try:
            data = response.json() if response.content else {}
        except ValueError as exc:
            raise ConnectError("Unexpected non-JSON device response", response.status_code) from exc
        if not isinstance(data, dict):
            raise ConnectError("Expected a JSON object from the device", response.status_code)
        if not response.is_success:
            raise ConnectError(
                data.get("error") or response.reason_phrase, response.status_code, data.get("code")
            )
        return data

    async def info(self) -> dict:
        info = await self.request("GET", "info")
        if info.get("protocol") != "midscene-connect/1":
            raise ConnectError(f"Unsupported Connect protocol: {info.get('protocol')!r}")
        return info

    async def aclose(self):
        await self._http.aclose()

    async def preview_frames(self):
        """Yield complete JPEG frames, closing the HTTP response when the iterator is closed."""
        try:
            async with self._http.stream("GET", "preview") as response:
                if not response.is_success:
                    await response.aread()
                    try:
                        error = response.json()
                    except ValueError:
                        error = {}
                    raise ConnectError(
                        error.get("error", response.reason_phrase), response.status_code, error.get("code")
                    )
                async for frame in read_frames(response.headers.get("content-type", ""), response.aiter_bytes()):
                    yield frame
        except (ValueError, httpx.RequestError) as exc:
            raise ConnectError(f"Connect preview failed: {exc}") from exc


class RemoteDevice(AbstractInterface):
    interface_type = "midscene-connect"

    def __init__(self, client: ConnectClient, info: dict):
        self.client = client
        self.info = info

    @classmethod
    async def connect(cls, url: str | None = None, token: str | None = None):
        client = ConnectClient(url, token)
        try:
            return cls(client, await client.info())
        except BaseException:
            await client.aclose()
            raise

    async def capture_screenshot_with_size(self):
        frame = await self.client.request("GET", "screenshot")
        header, separator, data = frame["image"].partition(",")
        if not separator or header not in ("data:image/png;base64", "data:image/jpeg;base64"):
            raise ConnectError("Expected a PNG or JPEG screenshot data URL")
        return data, {"width": frame["width"], "height": frame["height"], "dpr": 1}

    async def screenshot(self, full_page: bool = False):
        image, _ = await self.capture_screenshot_with_size()
        return image

    async def get_size(self):
        return await self.client.request("GET", "size")

    async def get_ui_context(self):
        image, size = await self.capture_screenshot_with_size()
        return UIContext(ScreenshotItem(image), size)

    async def call_primitive(self, name: str, **params):
        return await self.client.request("POST", f"primitives/{quote(name, safe='')}", params)

    async def call_action(self, name: str, params: dict | None = None) -> Any:
        result = await self.client.request("POST", f"actions/{quote(name, safe='')}", params or {})
        return result.get("result")

    def action_space(self) -> list[dict]:
        primitives = [{"name": name, "primitive": True} for name in self.info.get("primitives", [])]
        return [*primitives, *self.info.get("actions", [])]

    async def click(self, x, y):
        await self.call_primitive("tap", point={"x": x, "y": y})

    async def double_click(self, x, y):
        await self.call_primitive("doubleClick", point={"x": x, "y": y})

    async def middle_click(self, x, y):
        await self.call_primitive("middleClick", point={"x": x, "y": y})

    async def right_click(self, x, y):
        await self.call_primitive("rightClick", point={"x": x, "y": y})

    async def hover(self, x, y):
        await self.call_primitive("hover", point={"x": x, "y": y})

    async def long_press(self, x, y, duration=1000):
        await self.call_primitive("longPress", point={"x": x, "y": y}, duration=duration)

    async def drag_and_drop(self, x, y, to_x, to_y):
        action = "dragAndDrop" if "dragAndDrop" in self.info.get("primitives", []) else "swipe"
        await self.call_primitive(action, **{"from": {"x": x, "y": y}, "to": {"x": to_x, "y": to_y}})

    async def key_press(self, key):
        await self.call_primitive("keyboardPress", key=key)

    async def input_text(self, text, x=None, y=None, clear_first=True):
        if x is not None and y is not None:
            await self.click(x, y)
        if clear_first and not text:
            await self.call_primitive("clearInput")
        else:
            await self.call_primitive("typeText", text=text, replace=clear_first)

    async def scroll(self, direction, distance=None):
        params = {"direction": direction}
        if distance is not None:
            params["distance"] = distance
        await self.call_primitive("scroll", **params)

    async def wait_for_navigation(self, timeout=None):
        """Connect actions resolve when the remote operation finishes."""

    async def wait_for_network_idle(self, timeout=None):
        """Connect exposes no browser network state."""

    async def evaluate_javascript(self, script):
        raise NotImplementedError("The Connect protocol does not provide JavaScript evaluation")

    async def destroy(self):
        await self.client.aclose()
