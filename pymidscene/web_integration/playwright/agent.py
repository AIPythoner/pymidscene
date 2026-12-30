"""
PlaywrightAgent - 对应 JS 版本的 PlaywrightAgent

简化 API，直接传入 Playwright page 对象即可使用。
与 JS 版本对齐，默认启用日志记录，自动生成 HTML 报告。

示例:
    from playwright.async_api import async_playwright
    from pymidscene import PlaywrightAgent

    # 方式1：通过环境变量配置（推荐）
    os.environ["MIDSCENE_MODEL_NAME"] = "qwen-vl-max"
    os.environ["MIDSCENE_MODEL_API_KEY"] = "your-key"
    os.environ["MIDSCENE_MODEL_BASE_URL"] = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    os.environ["MIDSCENE_MODEL_FAMILY"] = "qwen2.5-vl"

    agent = PlaywrightAgent(page)
    await agent.ai_click("登录按钮")

    # 结束时生成报告
    agent.finish()

    # 方式2：使用上下文管理器（自动生成报告）
    async with PlaywrightAgent(page) as agent:
        await agent.ai_click("登录按钮")
    # 退出时自动调用 finish()
"""

from typing import Optional, Dict, Any
from playwright.async_api import Page as AsyncPlaywrightPage
from ...shared.types import LocateResultElement

try:
    from playwright.sync_api import Page as SyncPlaywrightPage
except ImportError:
    SyncPlaywrightPage = None

from .page import WebPage
from ...core.agent.agent import Agent
from ...shared.logger import logger


class PlaywrightAgent:
    """
    Playwright Agent - 简化的 API 入口

    直接传入 Playwright page 对象，无需手动创建 WebPage 适配器。
    对应 JS 版本的 `new PlaywrightAgent(page, opts)`。

    与 JS 版本对齐：
    - 默认启用日志记录
    - 自动在当前目录创建 midscene_run 目录
    - 调用 finish() 或使用上下文管理器自动生成 HTML 报告

    Args:
        page: Playwright Page 实例（支持同步和异步）
        model_config: 模型配置字典，键为环境变量名称
            - MIDSCENE_MODEL_NAME: 模型名称（如 "qwen-vl-max"）
            - MIDSCENE_MODEL_API_KEY: API 密钥
            - MIDSCENE_MODEL_BASE_URL: API 基础 URL
            - MIDSCENE_MODEL_FAMILY: 模型家族（qwen2.5-vl, doubao-vision 等）
        cache_id: 缓存 ID，用于标识缓存文件
        cache_strategy: 缓存策略
            - "read-write": 读写缓存（默认）
            - "read-only": 只读缓存
            - "write-only": 只写缓存
        enable_recording: 是否启用执行记录（默认启用）
        report_dir: 报告保存目录（默认为当前目录）

    示例:
        # 基础用法
        agent = PlaywrightAgent(page)
        await agent.ai_click("登录按钮")
        agent.finish()  # 生成报告

        # 使用上下文管理器（推荐）
        async with PlaywrightAgent(page) as agent:
            await agent.ai_click("登录按钮")
        # 自动生成报告
    """

    def __init__(
        self,
        page: Any,
        model_config: Optional[Dict[str, Any]] = None,
        cache_id: Optional[str] = None,
        cache_strategy: str = "read-write",
        enable_recording: bool = True,  # 默认启用，与 JS 版本对齐
        report_dir: Optional[str] = None,
        wait_for_navigation_timeout: Optional[int] = None,
        wait_for_network_idle_timeout: Optional[int] = None,
        input_strategy: str = 'legacy',
        keyboard_type_delay: float | None = None,
        ai_contexts: dict[str, str] | None = None,
        report_file_name: Optional[str] = None,
    ):
        """初始化 PlaywrightAgent"""
        # 创建 WebPage 适配器
        self._web_page = WebPage(
            page,
            wait_for_navigation_timeout=wait_for_navigation_timeout,
            wait_for_network_idle_timeout=wait_for_network_idle_timeout,
            input_strategy=input_strategy,
            keyboard_type_delay=keyboard_type_delay,
        )

        # 创建内部 Agent
        self._agent = Agent(
            interface=self._web_page,
            model_config=model_config,
            ai_contexts=ai_contexts,
            cache_id=cache_id,
            cache_strategy=cache_strategy,
            enable_recording=enable_recording,
            driver_type="playwright",
            report_dir=report_dir,
            report_file_name=report_file_name,
        )

        # 保存原始 page 引用
        self.page = page

        logger.info(
            f"PlaywrightAgent initialized: "
            f"cache_id={cache_id}, recording={enable_recording}"
        )

    # ==================== 核心 AI 方法 ====================

    def set_ai_context(self, target: str, context: str | None) -> None:
        self._agent.set_ai_context(target, context)

    async def freeze_page_context(self) -> None:
        await self._agent.freeze_page_context()

    async def unfreeze_page_context(self) -> None:
        await self._agent.unfreeze_page_context()

    @property
    def metrics(self) -> dict:
        return self._agent.metrics

    async def ai_locate(self, description: str, **options) -> Optional[LocateResultElement]:
        """
        AI 元素定位

        Args:
            description: 元素的自然语言描述

        Returns:
            定位结果，包含 center、rect 等信息
        """
        return await self._agent.ai_locate(description, **options)

    async def ai_click(self, description: str, **options) -> bool:
        """
        AI 点击操作

        Args:
            description: 要点击元素的自然语言描述

        Returns:
            是否成功点击
        """
        return await self._agent.ai_click(description, **options)

    async def ai_input(self, description: str, text: str, **options) -> bool:
        """
        AI 输入操作

        Args:
            description: 输入框的自然语言描述
            text: 要输入的文本

        Returns:
            是否成功输入
        """
        return await self._agent.ai_input(description, text, **options)

    async def ai_query(
        self,
        data_schema: str | Dict[str, str],
        use_cache: bool = True, **options) -> Dict[str, Any]:
        """
        AI 数据提取

        Args:
            data_schema: 数据结构定义
            use_cache: 是否使用缓存

        Returns:
            提取的结构化数据
        """
        return await self._agent.ai_query(data_schema, use_cache, **options)

    async def ai_assert(self, assertion: str, error_message: Optional[str] = None, **options) -> bool:
        """
        AI 断言

        Args:
            assertion: 断言条件描述
            error_message: 断言失败时的错误消息

        Raises:
            AssertionError: 断言失败时抛出
        """
        return await self._agent.ai_assert(assertion, error_message or "", **options)

    async def ai_action(self, action: str, **options) -> bool:
        """
        执行 AI 动作（完整的 plan-execute-replan 循环）

        与 JS 版本的 aiAction / aiAct 完全对齐：
        - AI 分析截图并规划动作序列
        - 如果目标元素不在视口中，AI 会自动规划 Scroll 动作
        - 执行后重新截图并 replan，直到任务完成

        Args:
            action: 动作的自然语言描述（如 "点击自主声明选项的下拉选择框"）

        Returns:
            是否成功执行
        """
        return await self._agent.ai_act(action, **options)

    async def ai_act(self, action: str, **options) -> bool:
        """
        ai_action 的别名（与 JS 版本 aiAct 对齐）

        Args:
            action: 动作的自然语言描述

        Returns:
            是否成功执行
        """
        return await self._agent.ai_act(action, **options)

    async def ai_wait_for(
        self,
        assertion: str,
        timeout: float = 30,
        interval: float = 2
    ) -> bool:
        """
        等待页面满足某个条件（与 JS 版本 aiWaitFor 对齐）

        轮询检查页面状态，直到断言条件满足或超时。

        Args:
            assertion: 断言条件描述（如 "页面显示了笔记管理"）
            timeout: 超时时间（秒，默认30）
            interval: 轮询间隔（秒，默认2）

        Returns:
            条件是否满足

        Raises:
            TimeoutError: 超时未满足条件
        """
        return await self._agent.ai_wait_for(
            assertion, timeout=timeout, interval=interval
        )

    async def ai_scroll(
        self,
        direction: str = "down",
        distance: int = 500,
        scroll_type: str = "singleAction",
        locate_prompt: Optional[str] = None
    ) -> bool:
        """
        AI 滚动操作（与 JS 版本 aiScroll 对齐）

        Args:
            direction: 滚动方向（up/down/left/right）
            distance: 滚动距离（像素）
            scroll_type: 滚动类型（singleAction/scrollToBottom/scrollToTop）
            locate_prompt: 可选的元素描述，在该元素上滚动

        Returns:
            是否成功
        """
        return await self._agent.ai_scroll(
            direction, distance, scroll_type, locate_prompt
        )

    async def wait_for_network_idle(self, timeout: int = 1000) -> None:
        """
        等待网络空闲（与 JS 版本 PlaywrightAgent.waitForNetworkIdle 对齐）

        Args:
            timeout: 超时时间（毫秒）
        """
        await self._web_page.wait_for_network_idle(timeout)

    # ==================== 日志/报告方法 ====================

    def finish(self, filename: Optional[str] = None) -> Optional[str]:
        """
        结束会话并生成 HTML 报告

        与 JS 版本对齐，在任务完成后调用此方法生成可视化报告。
        报告将保存到 midscene_run/report/ 目录。

        Args:
            filename: 自定义报告文件名（可选）

        Returns:
            报告文件路径（如果启用了记录）
        """
        return self._agent.finish(filename=filename)

    def save_report(self, filename: Optional[str] = None) -> Optional[str]:
        """
        手动保存报告（不结束会话）

        Args:
            filename: 自定义报告文件名（可选）

        Returns:
            报告文件路径
        """
        return self._agent.save_report(filename=filename)

    def get_report_dir(self) -> Optional[str]:
        """
        获取报告目录路径

        Returns:
            报告目录的绝对路径
        """
        return self._agent.get_report_dir()

    # ==================== 辅助方法 ====================

    def get_cache_stats(self) -> Optional[Dict[str, Any]]:
        """获取缓存统计信息"""
        return self._agent.get_cache_stats()

    @property
    def recorder(self):
        """获取执行记录器"""
        return self._agent.recorder

    @property
    def session_recorder(self):
        """获取会话记录器"""
        return self._agent.session_recorder

    @property
    def interface(self):
        """获取底层 WebPage 接口"""
        return self._web_page

    @property
    def agent(self):
        """获取底层 Agent 实例"""
        return self._agent

    # ==================== 上下文管理器 ====================

    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出 - 自动保存报告"""
        if exc_type and self._agent.session_recorder:
            # 如果有异常，标记当前步骤失败
            if self._agent.session_recorder.current_step:
                self._agent.session_recorder.fail_step(str(exc_val))

        self.finish()
        return False


__all__ = ["PlaywrightAgent"]
