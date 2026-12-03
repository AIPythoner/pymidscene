"""UI context for devices that capture a frame and its geometry together."""

from ..shared.types import Size
from .types import ScreenshotItem, UIContext


class ScreenshotDevice:
    async def capture_screenshot_with_size(self) -> tuple[str, Size]:
        raise NotImplementedError

    async def get_ui_context(self) -> UIContext:
        screenshot, size = await self.capture_screenshot_with_size()
        return UIContext(ScreenshotItem(screenshot), size)

    async def screenshot(self, full_page: bool = False) -> str:
        screenshot, _ = await self.capture_screenshot_with_size()
        return screenshot

    async def get_size(self) -> Size:
        _, size = await self.capture_screenshot_with_size()
        return size
