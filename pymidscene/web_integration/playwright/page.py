"""
Playwright 页面适配器 - 对应 packages/web-integration/src/playwright/page.ts

将 Playwright Page 适配为 PyMidscene 的统一接口。
"""

from typing import Optional, Any, List
import base64
import asyncio
import re
import math
import sys

from playwright.async_api import Page as PlaywrightPage

from ..base import AbstractInterface
from ...core.types import UIContext, ScreenshotItem
from ...shared.types import Size
from ...shared.logger import logger


class WebPage(AbstractInterface):
    """Playwright 页面适配器"""

    # 默认配置(对齐 JS shared/constants: 5000ms / 2000ms)
    DEFAULT_WAIT_FOR_NAVIGATION_TIMEOUT = 5000
    DEFAULT_WAIT_FOR_NETWORK_IDLE_TIMEOUT = 2000

    def __init__(
        self,
        page: PlaywrightPage,
        wait_for_navigation_timeout: Optional[int] = None,
        wait_for_network_idle_timeout: Optional[int] = None,
        force_same_tab_navigation: bool = True,
        input_strategy: str = 'legacy',
        keyboard_type_delay: float | None = None,
    ):
        """
        初始化 Playwright 页面适配器

        Args:
            page: Playwright Page 实例
            wait_for_navigation_timeout: 导航超时时间（毫秒）
            wait_for_network_idle_timeout: 网络空闲超时时间（毫秒）
        """
        self.page = page
        self.input_strategy = input_strategy
        self.keyboard_type_delay = keyboard_type_delay
        self.wait_for_navigation_timeout = (
            wait_for_navigation_timeout
            if wait_for_navigation_timeout is not None
            else self.DEFAULT_WAIT_FOR_NAVIGATION_TIMEOUT
        )
        self.wait_for_network_idle_timeout = (
            wait_for_network_idle_timeout
            if wait_for_network_idle_timeout is not None
            else self.DEFAULT_WAIT_FOR_NETWORK_IDLE_TIMEOUT
        )

        # 对齐 JS base-page.ts:508 `everMoved`: 鼠标是否被移动过.
        # 滚动前只有"从未移动过"才把指针挪到视口中心, 否则保留上次位置
        # (hover 某容器后滚动应滚那个容器).
        self._mouse_ever_moved = False

        # 对齐 JS forceClosePopup(base-page.ts:781-812, 默认开启):
        # target=_blank 的点击会开新 tab, agent 的截图仍是旧 tab → 后续
        # 动作全部脱靶. 关闭新 tab 并在当前 tab 打开其 URL.
        if force_same_tab_navigation:
            self.page.on("popup", self._on_popup_force_same_tab)

        logger.debug(
            f"WebPage initialized: "
            f"nav_timeout={self.wait_for_navigation_timeout}ms, "
            f"idle_timeout={self.wait_for_network_idle_timeout}ms"
        )

    async def _on_popup_force_same_tab(self, popup: PlaywrightPage) -> None:
        """popup 事件处理: 关掉新 tab, 当前 tab goto 它的 URL."""
        try:
            # Playwright 的 popup 初始常是 about:blank, 等导航提交后再取 URL
            try:
                await popup.wait_for_load_state(
                    "domcontentloaded", timeout=5000
                )
            except Exception:
                pass
            url = popup.url
            logger.info(f"Popup opened: {url}, forcing same-tab navigation")
            if not popup.is_closed():
                try:
                    await popup.close()
                except Exception as exc:
                    logger.debug(f"Failed to close popup {url}: {exc}")
            if url and url != "about:blank" and not self.page.is_closed():
                try:
                    await self.page.goto(url)
                except Exception as exc:
                    logger.debug(f"Failed to goto {url}: {exc}")
        except Exception as exc:  # 事件回调不允许向外抛
            logger.warning(f"force_same_tab_navigation handler failed: {exc}")

    async def navigate(self, url: str) -> None:
        """对应 JS base-page.ts `navigate`."""
        await self.page.goto(url)
        await self.wait_for_navigation()

    async def reload(self) -> None:
        """对应 JS `reload`."""
        await self.page.reload()
        await self.wait_for_navigation()

    async def go_back(self) -> None:
        """对应 JS `goBack`."""
        await self.page.go_back()
        await self.wait_for_navigation()

    async def get_ui_context(self) -> UIContext:
        """获取当前 UI 上下文"""
        screenshot_data = await self.screenshot()
        size = await self.get_size()

        # 创建 UIContext（简化版，完整实现需要更多字段）
        class WebUIContext(UIContext):
            def __init__(self, screenshot: ScreenshotItem, size: Size):
                self.screenshot = screenshot
                self.size = size
                self._is_frozen = False

        return WebUIContext(
            screenshot=ScreenshotItem(screenshot_data),
            size=size
        )

    async def get_size(self) -> Size:
        """
        获取视口尺寸 (CSS 像素) 并附带真实 devicePixelRatio.

        对应 JS base-page.ts:316-327,与 JS 保持同样的契约:
        width/height 为 CSS 像素,dpr 用于还原图像像素 → CSS 的缩放关系.
        HiDPI 屏幕下若 dpr 未返回,所有归一化-to-像素/像素 直通路径都会
        产生系统性点击偏移,因此这里总是读取真实值.
        """
        # 用 documentElement.clientWidth/clientHeight(排除滚动条宽度),对齐 JS
        # base-page.ts:316-324 —— innerWidth/Height 会把经典滚动条的 15-17px 算进
        # 去,导致归一化坐标的参考系比 JS 宽,右/下边缘出现系统性偏移。
        size_info = await self.page.evaluate(
            """
            () => ({
                width: document.documentElement.clientWidth,
                height: document.documentElement.clientHeight,
                dpr: window.devicePixelRatio || 1
            })
            """
        )
        return {
            "width": float(size_info["width"]),
            "height": float(size_info["height"]),
            "dpr": float(size_info.get("dpr") or 1)
        }

    async def screenshot(self, full_page: bool = False) -> str:
        """
        获取截图(JPEG q=90 + raw base64,与 JS base-page.ts `screenshotBase64` 对齐).

        历史:之前用 PNG 返回 —— 相同内容下 PNG 体积是 JPEG q=90 的 3-5 倍,
        直接意味着 AI 请求的 image token 成本高 3-5 倍.JS 版本用 JPEG q=90 是
        midscene 的既定选择,这里对齐.

        返回格式:仍是**纯 base64**,不带 `data:image/jpeg;base64,` 前缀.调用方
        (agent._build_messages 和 SessionRecorder)会在需要时自行加前缀,这样
        既不破坏现有 call sites,又保持跨调用的数据紧凑.

        Args:
            full_page: 是否截取完整页面

        Returns:
            JPEG 图像的 Base64 字符串(无 data: 前缀)
        """
        logger.debug(f"Taking screenshot: full_page={full_page}")

        # 截图前先等导航落定(对齐 JS base-page.ts:332)—— 否则刚跳转/点击后
        # 立刻截图可能拍到旧/空白文档。timeout=10s 也对齐 JS(base-page.ts:348),
        # 避免卡页面继承 Playwright 30s 默认而阻塞 3 倍时间。
        await self.wait_for_navigation()
        screenshot_bytes = await self.page.screenshot(
            type="jpeg",
            quality=90,
            full_page=full_page,
            timeout=10000,
        )
        screenshot_base64 = base64.b64encode(screenshot_bytes).decode('utf-8')

        logger.debug(f"Screenshot taken: size={len(screenshot_base64)} chars (jpeg)")
        return screenshot_base64

    async def click(self, x: float, y: float) -> None:
        """
        点击指定坐标.

        Args:
            x: X 坐标 (CSS 像素,相对文档左上角)
            y: Y 坐标 (CSS 像素,相对文档左上角)
        """
        logger.debug(f"Clicking at ({x}, {y})")

        # 对齐 JS base-page.ts:368-396: 模型输出的就是视口截图坐标,
        # 直接点击, 不做任何"视口外滚动修正"(那会把视口坐标当文档坐标用).
        await self.page.mouse.click(x, y)
        self._mouse_ever_moved = True

        # 等待可能的导航
        await self.wait_for_navigation()

    async def input_text(
        self,
        text: str,
        x: Optional[float] = None,
        y: Optional[float] = None,
        clear_first: bool = True,
        *,
        input_strategy: str | None = None,
        keyboard_type_delay: float | None = None,
    ) -> None:
        """Type into the target or the current selection. Delays are milliseconds."""
        strategy = self.input_strategy if input_strategy is None else input_strategy
        delay = self.keyboard_type_delay if keyboard_type_delay is None else keyboard_type_delay
        if strategy not in ("legacy", "bulk", "sequential"):
            raise ValueError(f"Unknown input strategy: {strategy}")
        if delay is not None and (not math.isfinite(delay) or delay < 0):
            raise ValueError("keyboard_type_delay must be finite and non-negative")
        if strategy == "bulk" and delay:
            raise ValueError("bulk input requires a zero or omitted keyboard_type_delay")

        targeted = x is not None and y is not None
        if clear_first:
            if targeted:
                await self.page.mouse.click(x, y)
                self._mouse_ever_moved = True
            await self.page.keyboard.press("Meta+a" if sys.platform == "darwin" else "Control+a")
            if not text or (targeted and strategy != "bulk"):
                await self.page.keyboard.press("Backspace")
                if text:
                    await self.page.evaluate("() => new Promise(resolve => requestAnimationFrame(resolve))")

        if text:
            if strategy == "bulk":
                await self.page.keyboard.insert_text(text)
            elif strategy == "sequential":
                for index, character in enumerate(text):
                    await self.page.keyboard.type(character, delay=0)
                    if delay and index < len(text) - 1:
                        await asyncio.sleep(delay / 1000)
            else:
                await self.page.keyboard.type(text, delay=80 if delay is None else delay)
        await self.wait_for_navigation()

    async def double_click(self, x: float, y: float) -> None:
        """
        双击坐标。对应 JS base-page.ts `leftDoubleClick`。
        """
        logger.debug(f"Double-clicking at ({x}, {y})")
        await self.page.mouse.dblclick(x, y)
        self._mouse_ever_moved = True
        await self.wait_for_navigation()

    async def right_click(self, x: float, y: float) -> None:
        """
        右键点击坐标。对应 JS base-page.ts `rightClick`。
        """
        logger.debug(f"Right-clicking at ({x}, {y})")
        await self.page.mouse.click(x, y, button="right")
        self._mouse_ever_moved = True
        await self.wait_for_navigation()

    async def drag_and_drop(
        self,
        from_x: float,
        from_y: float,
        to_x: float,
        to_y: float,
    ) -> None:
        """
        拖放操作。对应 JS base-page.ts `dragAndDrop`。
        Playwright 原生无单步 drag-and-drop API,用 mouse.move → down → move → up 组合。
        """
        logger.debug(f"Drag from ({from_x}, {from_y}) to ({to_x}, {to_y})")
        # 节拍对齐 JS base-page.ts:416-439: move → 200ms → down → 300ms →
        # 20 步插值 move → 500ms → up → 200ms. 拖拽排序/HTML5 DnD 等页面
        # 依赖这些事件间隔.
        await self.page.mouse.move(from_x, from_y)
        await asyncio.sleep(0.2)
        await self.page.mouse.down()
        await asyncio.sleep(0.3)
        steps = 20
        for i in range(1, steps + 1):
            ix = from_x + (to_x - from_x) * (i / steps)
            iy = from_y + (to_y - from_y) * (i / steps)
            await self.page.mouse.move(ix, iy)
        await asyncio.sleep(0.5)
        await self.page.mouse.up()
        await asyncio.sleep(0.2)
        self._mouse_ever_moved = True
        await self.wait_for_navigation()

    async def long_press(
        self, x: float, y: float, duration: int = 500
    ) -> None:
        """
        长按. 对应 JS base-page.ts:671-695 `longPress`:
        duration 夹在 [300, 600]ms, mouse move → down → 等待 → up.
        """
        duration = max(300, min(int(duration or 500), 600))
        logger.debug(f"Long-pressing at ({x}, {y}) for {duration}ms")
        await self.page.mouse.move(x, y)
        await self.page.mouse.down(button="left")
        await asyncio.sleep(duration / 1000)
        await self.page.mouse.up(button="left")
        self._mouse_ever_moved = True
        await self.wait_for_navigation()

    async def hover(self, x: float, y: float) -> None:
        """
        悬停到指定坐标.

        Args:
            x: X 坐标 (CSS 像素)
            y: Y 坐标 (CSS 像素)
        """
        logger.debug(f"Hovering at ({x}, {y})")

        await self.page.mouse.move(x, y)
        self._mouse_ever_moved = True
        await self.wait_for_navigation()

    async def scroll(
        self,
        direction: str,
        distance: Optional[int] = None,
        starting_point: Optional[dict] = None
    ) -> None:
        """
        滚动页面（与 JS 版本对齐，使用 mouse.wheel）

        JS 版本使用 mouse.wheel 而非 window.scrollBy，这是关键区别：
        - mouse.wheel 会滚动鼠标指针下方的实际可滚动容器（如 SPA 内部的 div）
        - window.scrollBy 只滚动主文档窗口，对内部滚动容器无效

        对应 JS: base-page.ts scrollDown/scrollUp/scrollLeft/scrollRight

        Args:
            direction: 滚动方向（up/down/left/right）
            distance: 滚动距离（像素），默认为视口高度的 70%（与 JS 版本一致）
            starting_point: 滚动起点坐标 {"x": ..., "y": ...}，默认为视口中心
        """
        logger.debug(f"Scrolling {direction}, distance={distance}")

        if distance is None:
            # 默认滚动视口高度的 70%（与 JS 版本 innerHeight * 0.7 对齐）
            size = await self.get_size()
            if direction in ("up", "down"):
                distance = int(size["height"] * 0.7)
            else:
                distance = int(size["width"] * 0.7)

        # 滚动前先移动鼠标到指定位置；无指定位置时只有"鼠标从未移动过"
        # 才移到视口中心（对应 JS moveToPointBeforeScroll 的 everMoved 语义：
        # hover 某容器后滚动应保留指针位置、滚动那个容器）
        await self._move_to_point_before_scroll(starting_point)

        # 根据方向计算滚动量
        delta_x = 0
        delta_y = 0

        if direction == "down":
            delta_y = distance
        elif direction == "up":
            delta_y = -distance
        elif direction == "right":
            delta_x = distance
        elif direction == "left":
            delta_x = -distance
        else:
            raise ValueError(f"Invalid scroll direction: {direction}")

        # 使用 mouse.wheel 滚动（与 JS 版本完全一致）
        await self.page.mouse.wheel(delta_x, delta_y)

        # 等待滚动完成（与 JS 版本 sleep(500) 对齐）
        await asyncio.sleep(0.5)
        # 滚动可能触发无限加载导致的跳转/重排,等导航落定(对齐 JS afterInvokeAction)
        await self.wait_for_navigation()

    async def _move_to_point_before_scroll(
        self, starting_point: dict | None
    ) -> None:
        """对应 JS base-page.ts:509-519 `moveToPointBeforeScroll`."""
        if starting_point:
            await self.page.mouse.move(starting_point["x"], starting_point["y"])
            self._mouse_ever_moved = True
        elif not self._mouse_ever_moved:
            size = await self.get_size()
            await self.page.mouse.move(
                int(size["width"] / 2), int(size["height"] / 2)
            )
            self._mouse_ever_moved = True

    @staticmethod
    def _start_point_to_dict(
        start_point: tuple[float, float] | None,
    ) -> dict | None:
        if start_point is None:
            return None
        return {"x": start_point[0], "y": start_point[1]}

    async def scroll_until_top(
        self, start_point: tuple[float, float] | None = None
    ) -> None:
        """对应 JS base-page.ts:521-524 `scrollUntilTop`: 大值 mouse.wheel.

        能滚动指针下方的内部滚动容器（SPA 列表/模态框），这是
        `window.scrollTo` 做不到的。
        """
        await self._move_to_point_before_scroll(
            self._start_point_to_dict(start_point)
        )
        await self.page.mouse.wheel(0, -9999999)

    async def scroll_until_bottom(
        self, start_point: tuple[float, float] | None = None
    ) -> None:
        """对应 JS `scrollUntilBottom`."""
        await self._move_to_point_before_scroll(
            self._start_point_to_dict(start_point)
        )
        await self.page.mouse.wheel(0, 9999999)

    async def scroll_until_left(
        self, start_point: tuple[float, float] | None = None
    ) -> None:
        """对应 JS `scrollUntilLeft`."""
        await self._move_to_point_before_scroll(
            self._start_point_to_dict(start_point)
        )
        await self.page.mouse.wheel(-9999999, 0)

    async def scroll_until_right(
        self, start_point: tuple[float, float] | None = None
    ) -> None:
        """对应 JS `scrollUntilRight`."""
        await self._move_to_point_before_scroll(
            self._start_point_to_dict(start_point)
        )
        await self.page.mouse.wheel(9999999, 0)

    # 规划器常见的键名写法 → Playwright 认可的键名
    _KEY_NAME_MAP = {
        "ctrl": "Control",
        "control": "Control",
        "cmd": "Meta",
        "command": "Meta",
        "meta": "Meta",
        "win": "Meta",
        "alt": "Alt",
        "option": "Alt",
        "shift": "Shift",
        "esc": "Escape",
        "escape": "Escape",
        "enter": "Enter",
        "return": "Enter",
        "backspace": "Backspace",
        "delete": "Delete",
        "del": "Delete",
        "tab": "Tab",
        "space": "Space",
        "spacebar": "Space",
        "up": "ArrowUp",
        "down": "ArrowDown",
        "left": "ArrowLeft",
        "right": "ArrowRight",
        "arrowup": "ArrowUp",
        "arrowdown": "ArrowDown",
        "arrowleft": "ArrowLeft",
        "arrowright": "ArrowRight",
        "pageup": "PageUp",
        "pagedown": "PageDown",
        "home": "Home",
        "end": "End",
        "insert": "Insert",
    }

    @classmethod
    def _normalize_key(cls, key: str) -> str:
        """
        对齐 JS web-page.ts `normalizeKeyInputs`/`transformHotkeyInput`:
        接受 "ctrl + a"、"meta a"、"Ctrl+A" 等规划器输出, 转成 Playwright
        认可的 "Control+a" 组合键格式; 否则 Ctrl+A 全选这类 keyName 会
        直接抛 "Unknown key".
        """
        parts = [p for p in re.split(r"[+\s]+", key.strip()) if p]
        if not parts:
            return key
        normalized = []
        for part in parts:
            lower = part.lower()
            if lower in cls._KEY_NAME_MAP:
                normalized.append(cls._KEY_NAME_MAP[lower])
            elif len(part) == 1:
                # 组合键中的字母小写(Playwright 习惯), 单键保持原样
                normalized.append(part.lower() if len(parts) > 1 else part)
            else:
                normalized.append(part[0].upper() + part[1:])
        return "+".join(normalized)

    async def key_press(self, key: str) -> None:
        """
        按键

        Args:
            key: 按键名称（Enter、Escape、"Ctrl+A" 等组合键）
        """
        normalized = self._normalize_key(key)
        logger.debug(f"Pressing key: {key} -> {normalized}")

        await self.page.keyboard.press(normalized)

        # 等待可能的导航（如按 Enter 提交表单）
        await self.wait_for_navigation()

    async def wait_for_navigation(self, timeout: Optional[int] = None) -> None:
        """
        等待导航完成

        Args:
            timeout: 超时时间（毫秒）
        """
        timeout_ms = (
            timeout if timeout is not None else self.wait_for_navigation_timeout
        )

        if timeout_ms == 0:
            logger.debug("Navigation timeout is 0, skipping wait")
            return

        logger.debug(f"Waiting for navigation (timeout={timeout_ms}ms)")

        try:
            # 等待 HTML 元素存在（表示页面已加载）
            await self.page.wait_for_selector(
                "html",
                timeout=timeout_ms
            )
        except Exception as e:
            logger.warning(
                f"Waiting for navigation timed out, but continuing execution: {e}"
            )

    async def wait_for_network_idle(self, timeout: Optional[int] = None) -> None:
        """
        等待网络空闲

        Args:
            timeout: 超时时间（毫秒）
        """
        timeout_ms = (
            timeout if timeout is not None else self.wait_for_network_idle_timeout
        )

        if timeout_ms == 0:
            logger.debug("Network idle timeout is 0, skipping wait")
            return

        logger.debug(f"Waiting for network idle (timeout={timeout_ms}ms)")

        try:
            # Playwright 的网络空闲等待
            await self.page.wait_for_load_state(
                "networkidle",
                timeout=timeout_ms
            )
        except Exception as e:
            logger.warning(
                f"Waiting for network idle timed out, but continuing execution: {e}"
            )

    async def evaluate_javascript(self, script: str) -> Any:
        """
        执行 JavaScript 代码

        Args:
            script: JavaScript 代码

        Returns:
            执行结果
        """
        logger.debug(f"Evaluating JavaScript: {script[:100]}...")

        result = await self.page.evaluate(script)

        logger.debug(f"JavaScript evaluation result: {str(result)[:100]}...")

        return result

    async def wait(self, timeout_ms: int) -> None:
        """
        等待指定时间

        Args:
            timeout_ms: 等待时间（毫秒）
        """
        logger.debug(f"Waiting for {timeout_ms}ms")
        await asyncio.sleep(timeout_ms / 1000)

    # ==================== XPath 相关方法（与 JS 版本对齐） ====================

    async def get_element_xpath(self, x: float, y: float) -> Optional[str]:
        """
        获取指定坐标处元素的 XPath

        Args:
            x: X 坐标
            y: Y 坐标

        Returns:
            元素的 XPath 路径，如果找不到则返回 None
        """
        logger.debug(f"Getting XPath for element at ({x}, {y})")

        # JavaScript 代码：获取坐标处元素的 XPath
        xpath = await self.page.evaluate("""
            (coords) => {
                const { x, y } = coords;
                const element = document.elementFromPoint(x, y);
                if (!element) return null;

                // 生成 XPath 的函数
                function getXPath(el) {
                    if (!el || el.nodeType !== Node.ELEMENT_NODE) return '';
                    
                    // 如果有 ID，使用 ID 定位（更稳定）
                    // 注意：JS 版本不使用 ID，我们也保持一致
                    
                    const parts = [];
                    let current = el;
                    
                    while (current && current.nodeType === Node.ELEMENT_NODE) {
                        let index = 1;
                        let sibling = current.previousElementSibling;
                        
                        while (sibling) {
                            if (sibling.nodeName === current.nodeName) {
                                index++;
                            }
                            sibling = sibling.previousElementSibling;
                        }
                        
                        const tagName = current.nodeName.toLowerCase();
                        parts.unshift(`${tagName}[${index}]`);
                        current = current.parentElement;
                    }
                    
                    return '/' + parts.join('/');
                }

                return getXPath(element);
            }
        """, {"x": x, "y": y})

        if xpath:
            logger.debug(f"XPath found: {xpath}")
        else:
            logger.warning(f"No element found at ({x}, {y})")

        return xpath

    async def get_element_xpaths(self, x: float, y: float) -> List[str]:
        """
        Return **multiple** XPath candidates for the element at ``(x, y)``.

        M1: a single ``tag[n]`` path is brittle — one sibling insertion
        shifts all indices and cache misses. We return several fallback
        candidates in priority order so cache hits survive minor DOM drift:

        1. ``//tag[@id='...']`` if the element has an id
        2. ``//tag[@data-testid='...']`` / ``[@aria-label='...']`` etc.
        3. ``//tag[normalize-space(text())='<text>']`` when the element has
           short stable text
        4. the full ``/html/body/.../tag[n]`` tag-indexed path (legacy fallback)

        Mirrors (loosely) JS ``getXpathsByPoint`` from
        ``@midscene/shared/extractor`` which also returns a ranked list.
        """
        logger.debug(f"Getting XPath candidates for element at ({x}, {y})")

        xpaths: List[str] = await self.page.evaluate(
            """
            (coords) => {
                const { x, y } = coords;
                const el = document.elementFromPoint(x, y);
                if (!el) return [];

                const results = [];

                const escAttr = (v) => String(v).replace(/'/g, "\\\\'");
                const tag = el.nodeName.toLowerCase();

                // 1. id
                if (el.id && /^[A-Za-z][\\w\\-:.]*$/.test(el.id)) {
                    results.push(`//${tag}[@id='${escAttr(el.id)}']`);
                }
                // 2. test/a11y attrs
                for (const attr of ['data-testid','data-test-id','data-test','aria-label','name','role']) {
                    const v = el.getAttribute(attr);
                    if (v && v.length <= 80) {
                        results.push(`//${tag}[@${attr}='${escAttr(v)}']`);
                    }
                }
                // 3. short stable text
                const text = (el.textContent || '').trim();
                if (text && text.length <= 40 && /\\S/.test(text)) {
                    const oneLine = text.replace(/\\s+/g, ' ');
                    results.push(`//${tag}[normalize-space(text())='${escAttr(oneLine)}']`);
                }

                // 4. full tag[n] path (always include as last-ditch fallback)
                const parts = [];
                let cur = el;
                while (cur && cur.nodeType === Node.ELEMENT_NODE) {
                    let idx = 1;
                    let sib = cur.previousElementSibling;
                    while (sib) {
                        if (sib.nodeName === cur.nodeName) idx++;
                        sib = sib.previousElementSibling;
                    }
                    parts.unshift(`${cur.nodeName.toLowerCase()}[${idx}]`);
                    cur = cur.parentElement;
                }
                results.push('/' + parts.join('/'));

                // Dedup preserving order
                const seen = new Set();
                return results.filter(p => {
                    if (seen.has(p)) return false;
                    seen.add(p);
                    return true;
                });
            }
            """,
            {"x": x, "y": y},
        )
        if xpaths:
            logger.debug(f"XPath candidates ({len(xpaths)}): {xpaths[0][:80]}...")
        return xpaths or []

    async def get_element_by_xpath(self, xpath: str) -> Optional[dict]:
        """
        通过 XPath 获取元素信息（边界框和中心点）

        Args:
            xpath: 元素的 XPath 路径

        Returns:
            包含 bbox 和 center 的字典，如果找不到则返回 None
        """
        logger.debug(f"Getting element by XPath: {xpath}")

        try:
            # 使用 Playwright 的 locator 通过 XPath 定位
            locator = self.page.locator(f"xpath={xpath}")
            
            # 检查元素是否存在
            count = await locator.count()
            if count == 0:
                logger.warning(f"Element not found for XPath: {xpath}")
                return None

            # 获取第一个匹配元素的边界框
            bounding_box = await locator.first.bounding_box()
            
            if bounding_box is None:
                logger.warning(f"Element has no bounding box: {xpath}")
                return None

            # 计算中心点
            center_x = bounding_box["x"] + bounding_box["width"] / 2
            center_y = bounding_box["y"] + bounding_box["height"] / 2

            result = {
                "bbox": [
                    bounding_box["x"],
                    bounding_box["y"],
                    bounding_box["x"] + bounding_box["width"],
                    bounding_box["y"] + bounding_box["height"]
                ],
                "center": [center_x, center_y],
                "rect": {
                    "left": bounding_box["x"],
                    "top": bounding_box["y"],
                    "width": bounding_box["width"],
                    "height": bounding_box["height"]
                }
            }

            logger.debug(f"Element found: center=({center_x}, {center_y})")
            return result

        except Exception as e:
            logger.warning(f"Failed to get element by XPath: {xpath}, error: {e}")
            return None

    async def click_by_xpath(self, xpath: str) -> bool:
        """
        通过 XPath 点击元素

        Args:
            xpath: 元素的 XPath 路径

        Returns:
            是否成功点击
        """
        logger.debug(f"Clicking element by XPath: {xpath}")

        try:
            locator = self.page.locator(f"xpath={xpath}")
            await locator.first.click()
            await self.wait_for_navigation()
            return True
        except Exception as e:
            logger.warning(f"Failed to click by XPath: {xpath}, error: {e}")
            return False

    async def input_by_xpath(self, xpath: str, text: str, clear_first: bool = True) -> bool:
        """
        通过 XPath 在元素中输入文本

        Args:
            xpath: 元素的 XPath 路径
            text: 要输入的文本
            clear_first: 是否先清空

        Returns:
            是否成功输入
        """
        logger.debug(f"Inputting text by XPath: {xpath}, text: '{text}'")

        try:
            locator = self.page.locator(f"xpath={xpath}")
            
            if clear_first:
                await locator.first.fill(text)
            else:
                await locator.first.type(text)
            
            return True
        except Exception as e:
            logger.warning(f"Failed to input by XPath: {xpath}, error: {e}")
            return False

    async def scroll_element_into_view(
        self,
        x: float,
        y: float,
        block: str = 'center',
        behavior: str = 'instant'
    ) -> bool:
        """
        将指定坐标的元素滚动到视口中
        
        对应 JS 版本: node.scrollIntoView({ behavior: 'instant', block: 'center' })
        
        Args:
            x: 元素中心 X 坐标
            y: 元素中心 Y 坐标
            block: 垂直对齐方式 (start/center/end/nearest)
            behavior: 滚动行为 (instant/smooth/auto)
        
        Returns:
            是否成功滚动
        """
        logger.debug(f"Scrolling element at ({x}, {y}) into view (block={block}, behavior={behavior})")
        
        try:
            # 执行 JS 代码：获取元素并滚动到视口中心
            result = await self.page.evaluate("""
                (coords) => {
                    const { x, y, block, behavior } = coords;
                    const element = document.elementFromPoint(x, y);
                    
                    if (!element) {
                        return { success: false, reason: 'Element not found at coordinates' };
                    }
                    
                    // 检查元素是否在视口中
                    const rect = element.getBoundingClientRect();
                    const isInViewport = (
                        rect.top >= 0 &&
                        rect.left >= 0 &&
                        rect.bottom <= window.innerHeight &&
                        rect.right <= window.innerWidth
                    );
                    
                    if (isInViewport) {
                        return { success: true, reason: 'Element already in viewport', scrolled: false };
                    }
                    
                    // 滚动元素到视口中心（与 JS 版本完全一致）
                    element.scrollIntoView({ 
                        behavior: behavior,  // 'instant' - 立即滚动，无动画
                        block: block         // 'center' - 垂直居中
                    });
                    
                    return { success: true, reason: 'Element scrolled into view', scrolled: true };
                }
            """, {"x": x, "y": y, "block": block, "behavior": behavior})
            
            if result.get('scrolled'):
                logger.info(f"Element scrolled into view: {result.get('reason')}")
                # 等待滚动完成
                await asyncio.sleep(0.3)
            else:
                logger.debug(f"No scroll needed: {result.get('reason')}")
            
            return result.get('success', False)
            
        except Exception as e:
            logger.warning(f"Failed to scroll element into view: {e}")
            return False

    async def scroll_element_by_xpath_into_view(
        self,
        xpath: str,
        block: str = 'center',
        behavior: str = 'instant'
    ) -> bool:
        """
        通过 XPath 将元素滚动到视口中（与 JS 版本完全对齐）
        
        对应 JS 版本: getElementInfoByXpath 中的自动滚动逻辑
        
        Args:
            xpath: 元素的 XPath 路径
            block: 垂直对齐方式 (start/center/end/nearest)
            behavior: 滚动行为 (instant/smooth/auto)
        
        Returns:
            是否成功滚动
        """
        logger.debug(f"Scrolling element by XPath into view: {xpath}")
        
        try:
            # 执行 JS 代码：通过 XPath 获取元素并滚动
            result = await self.page.evaluate("""
                (params) => {
                    const { xpath, block, behavior } = params;
                    
                    // 通过 XPath 查找元素
                    const xpathResult = document.evaluate(
                        xpath,
                        document,
                        null,
                        XPathResult.FIRST_ORDERED_NODE_TYPE,
                        null
                    );
                    
                    const element = xpathResult.singleNodeValue;
                    
                    if (!element || !(element instanceof Element)) {
                        return { success: false, reason: 'Element not found or not an Element type' };
                    }
                    
                    // 检查元素是否部分在视口中（与 JS 版本逻辑一致）
                    const rect = element.getBoundingClientRect();
                    const isPartiallyInViewport = (
                        rect.bottom > 0 &&
                        rect.right > 0 &&
                        rect.top < window.innerHeight &&
                        rect.left < window.innerWidth
                    );
                    
                    if (isPartiallyInViewport) {
                        return { success: true, reason: 'Element already partially in viewport', scrolled: false };
                    }
                    
                    // 🔑 关键：滚动到视口中心（与 JS 版本完全一致）
                    element.scrollIntoView({ 
                        behavior: behavior,  // 'instant' - 立即滚动
                        block: block         // 'center' - 垂直居中
                    });
                    
                    return { success: true, reason: 'Element scrolled into view', scrolled: true };
                }
            """, {"xpath": xpath, "block": block, "behavior": behavior})
            
            if result.get('scrolled'):
                logger.info(f"Element scrolled into view by XPath: {result.get('reason')}")
                # 等待滚动完成
                await asyncio.sleep(0.3)
            else:
                logger.debug(f"No scroll needed: {result.get('reason')}")
            
            return result.get('success', False)
            
        except Exception as e:
            logger.warning(f"Failed to scroll element by XPath into view: {e}")
            return False

    async def execute_script(self, script: str) -> Any:
        """
        执行 JavaScript 脚本（别名方法，与 execute_javascript 一致）
        
        Args:
            script: JavaScript 代码
        
        Returns:
            执行结果
        """
        return await self.evaluate_javascript(script)


__all__ = ["WebPage"]
