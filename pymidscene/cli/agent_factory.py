"""
目标块 -> Agent 构造 - 对齐 @midscene/cli/src/create-yaml-player.ts 的
``setupAgent`` 闭包。

按 ``web | android | ios | interface`` 检测目标并构造对应平台的 agent,返回
``SetupResult(agent, platform, teardown)``;``teardown`` 是一组在脚本跑完后
逆序执行的异步清理回调(关闭 context/浏览器、断开设备等)。
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import os
from collections.abc import Awaitable, Callable
from contextlib import AsyncExitStack
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from ..shared.logger import logger
from .yaml_script import MidsceneYamlScript, detect_target_type

TeardownFn = Callable[[], Awaitable[None]]

# 默认浏览器视口(对齐 JS launchPuppeteerPage 的 1440x768)。
_DEFAULT_VIEWPORT_WIDTH = 1440
_DEFAULT_VIEWPORT_HEIGHT = 768

# camelCase yaml key -> AndroidDeviceOpt 字段(snake_case)。
_ANDROID_OPT_MAP = {
    "adbPath": "android_adb_path",
    "androidAdbPath": "android_adb_path",
    "remoteAdbHost": "remote_adb_host",
    "remoteAdbPort": "remote_adb_port",
    "displayId": "display_id",
    "usePhysicalDisplayIdForDisplayLookup": "use_physical_display_id_for_display_lookup",
    "usePhysicalDisplayIdForScreenshot": "use_physical_display_id_for_screenshot",
    "screenshotResizeScale": "screenshot_resize_scale",
    "alwaysRefreshScreenInfo": "always_refresh_screen_info",
    "minScreenshotBufferSize": "min_screenshot_buffer_size",
    "autoDismissKeyboard": "auto_dismiss_keyboard",
    "keyboardDismissStrategy": "keyboard_dismiss_strategy",
    "imeStrategy": "ime_strategy",
}

_IOS_OPT_MAP = {
    "wdaHost": "wda_host",
    "wdaPort": "wda_port",
    "wdaDisplayId": "wda_display_id",
    "defaultActiveApplication": "default_active_application",
    "wdaBaseUrl": "wda_base_url",
    "wdaTimeout": "wda_timeout",
    "autoDismissKeyboard": "auto_dismiss_keyboard",
}


@dataclass
class SetupResult:
    """``setup_agent`` 的返回:agent 包装器 + 平台名 + 清理回调。"""

    agent: Any
    platform: str
    teardown: list[TeardownFn] = field(default_factory=list)


def _resolve_cache_id(script: MidsceneYamlScript, file_name: str) -> str | None:
    """对齐 JS processCacheConfig:cache 缺省=关;true=用文件名;dict 看 id。"""
    cache = script.agent.get("cache")
    if cache is False or cache is None:
        return None
    if cache is True:
        return file_name
    if isinstance(cache, dict):
        return cache.get("id", file_name)
    return None


def _agent_kwargs(
    script: MidsceneYamlScript, file_name: str, report_dir: str | None
) -> dict:
    kwargs: dict = {"cache_id": _resolve_cache_id(script, file_name)}
    if script.agent.get("aiContexts") is not None:
        kwargs["ai_contexts"] = script.agent["aiContexts"]
    if report_dir:
        kwargs["report_dir"] = report_dir
    return kwargs


def _map_opt(env: dict, key_map: dict) -> dict:
    out: dict = {}
    for camel_key, snake_key in key_map.items():
        if camel_key in env and env[camel_key] is not None:
            out[snake_key] = env[camel_key]
    return out


async def _setup_web(
    script: MidsceneYamlScript,
    file_name: str,
    headed: bool,
    keep_window: bool,
    shared_context: Any,
    report_dir: str | None,
) -> SetupResult:
    web = script.web or {}
    url = web.get("url")
    if web.get("bridgeMode"):
        from ..core.agent.agent import Agent
        from ..web_integration.bridge import BridgeDevice

        mode = web["bridgeMode"]
        if mode not in ("currentTab", "newTabWithUrl") or (mode == "newTabWithUrl" and not url):
            raise ValueError("bridgeMode requires currentTab or newTabWithUrl (with a URL)")
        device = BridgeDevice(timeout=float(web.get("bridgeTimeout", 30000)) / 1000)
        try:
            await device.start(int(web.get("bridgePort", 3766)))
            logger.info(f"Connect the Midscene Chrome extension to http://127.0.0.1:{device.port}")
            if mode == "currentTab":
                await device.connect_current_tab(web.get("tabId"))
            else:
                await device.connect_new_tab(url)
                if web.get("closeNewTabsAfterDisconnect"):
                    await device.call("setDestroyOptions", {"closeTab": True})
            agent = Agent(device, driver_type="web", **_agent_kwargs(script, file_name, report_dir))
        except BaseException:
            await device.destroy()
            raise
        return SetupResult(agent=agent, platform="web", teardown=[device.destroy])
    endpoint = web.get("cdpEndpoint")
    if not (url or endpoint or web.get("serve")):
        raise ValueError("web target requires a 'url', 'serve', or 'cdpEndpoint' field")

    from playwright.async_api import async_playwright

    from ..web_integration.playwright.agent import PlaywrightAgent

    async with AsyncExitStack() as cleanup:
        if web.get("serve"):
            try:
                from aiohttp import web as http_server
            except ImportError as exc:
                raise RuntimeError("Install pymidscene[playground] for the local static server") from exc
            root = Path(web["serve"]).resolve(strict=True)
            application = http_server.Application()
            application.router.add_static("/", root)
            server = http_server.AppRunner(application)
            cleanup.push_async_callback(server.cleanup)
            await server.setup()
            await http_server.TCPSite(server, "127.0.0.1", 0).start()
            url = urljoin(f"http://127.0.0.1:{server.addresses[0][1]}/", url or "index.html")
        if endpoint:
            pw = await async_playwright().start()
            cleanup.push_async_callback(pw.stop)
            browser = await pw.chromium.connect_over_cdp(endpoint)
            if not browser.contexts:
                raise RuntimeError("Connected Chrome has no default context")
            context = browser.contexts[0]
        elif shared_context is not None:
            context = shared_context
        else:
            context_kwargs = _map_opt(web, {
                "userAgent": "user_agent", "viewportScale": "device_scale_factor",
                "acceptInsecureCerts": "ignore_https_errors",
            })
            if headed:
                context_kwargs["no_viewport"] = True
            else:
                context_kwargs["viewport"] = {
                    "width": int(web.get("viewportWidth") or _DEFAULT_VIEWPORT_WIDTH),
                    "height": int(web.get("viewportHeight") or _DEFAULT_VIEWPORT_HEIGHT),
                }
            pw = await async_playwright().start()
            cleanup.push_async_callback(pw.stop)
            launch_options = {"args": web["chromeArgs"]} if web.get("chromeArgs") else {}
            browser = await pw.chromium.launch(headless=not headed, **launch_options)
            cleanup.push_async_callback(browser.close)
            context = await browser.new_context(**context_kwargs)
            cleanup.push_async_callback(context.close)

        cookie_path = web.get("cookie")
        if cookie_path:
            with open(cookie_path, encoding="utf-8") as fh:
                await context.add_cookies(json.load(fh))

        if endpoint and not url:
            if not context.pages:
                raise RuntimeError("Connected Chrome has no page. Provide web.url to open a new page.")
            web_pages = [item for item in context.pages if item.url.startswith(("http://", "https://"))]
            page = (web_pages or context.pages)[-1]
        else:
            page = await context.new_page()
            if endpoint or shared_context is not None:
                cleanup.push_async_callback(page.close)
            await page.goto(url)

        wait_idle = web.get("waitForNetworkIdle")
        if wait_idle is None or (isinstance(wait_idle, dict) and wait_idle.get("timeout", 1) != 0):
            idle_options = wait_idle if isinstance(wait_idle, dict) else {}
            try:
                kwargs = {"timeout": idle_options["timeout"]} if "timeout" in idle_options else {}
                await page.wait_for_load_state("networkidle", **kwargs)
            except Exception as exc:  # noqa: BLE001
                if not idle_options.get("continueOnNetworkIdleError", True):
                    raise
                logger.warning(f"waitForNetworkIdle: {exc} (continuing)")

        input_options = _map_opt(web, {
            "inputStrategy": "input_strategy", "keyboardTypeDelay": "keyboard_type_delay",
        })
        agent = PlaywrightAgent(page, **input_options, **_agent_kwargs(script, file_name, report_dir))
        owned = cleanup.pop_all()

    async def _teardown() -> None:
        if not keep_window:
            await owned.aclose()

    return SetupResult(agent=agent, platform="web", teardown=[_teardown])


async def _setup_android(
    script: MidsceneYamlScript, file_name: str, report_dir: str | None
) -> SetupResult:
    from ..android.device import AndroidDeviceOpt
    from ..android.utils import agent_from_adb_device

    android = script.android or {}
    opt = AndroidDeviceOpt(**_map_opt(android, _ANDROID_OPT_MAP))
    agent = await agent_from_adb_device(
        device_id=android.get("deviceId"),
        device_opt=opt,
        **_agent_kwargs(script, file_name, report_dir),
    )
    if android.get("launch"):
        await agent.launch(android["launch"])

    async def _teardown() -> None:
        try:
            await agent.device.destroy()
        except Exception:  # noqa: BLE001
            pass

    return SetupResult(agent=agent, platform="android", teardown=[_teardown])


async def _setup_ios(
    script: MidsceneYamlScript, file_name: str, report_dir: str | None
) -> SetupResult:
    from ..ios.device import IOSDeviceOpt
    from ..ios.utils import agent_from_webdriver_agent

    ios = script.ios or {}
    opt = IOSDeviceOpt(**_map_opt(ios, _IOS_OPT_MAP))
    agent = await agent_from_webdriver_agent(
        device_opt=opt, **_agent_kwargs(script, file_name, report_dir)
    )
    if ios.get("launch"):
        await agent.launch(ios["launch"])

    async def _teardown() -> None:
        try:
            await agent.device.destroy()
        except Exception:  # noqa: BLE001
            pass

    return SetupResult(agent=agent, platform="ios", teardown=[_teardown])


async def _setup_interface(
    script: MidsceneYamlScript, file_name: str, report_dir: str | None
) -> SetupResult:
    from ..core.agent.agent import Agent

    iface = script.interface or {}
    module_spec = iface.get("module")
    if not module_spec:
        raise ValueError("interface target requires a 'module' field")

    # 相对路径基于 cwd 解析(对齐 JS:相对/绝对 -> 基于 cwd)。
    if module_spec.startswith((".", os.sep)) or os.path.isabs(module_spec):
        path = os.path.join(os.getcwd(), module_spec)
        mod_name = os.path.splitext(os.path.basename(path))[0]
        spec = importlib.util.spec_from_file_location(mod_name, path)
        if spec is None or spec.loader is None:
            raise ValueError(f"Cannot import interface module from {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    else:
        module = importlib.import_module(module_spec)

    export = iface.get("export")
    device_cls = getattr(module, export) if export else getattr(
        module, "default", None
    )
    if device_cls is None:
        raise ValueError(
            f"interface module '{module_spec}' has no export "
            f"'{export or 'default'}'"
        )
    device = device_cls(**(iface.get("param") or {}))
    if hasattr(device, "connect"):
        await device.connect()
    agent = Agent(interface=device, **_agent_kwargs(script, file_name, report_dir))

    async def _teardown() -> None:
        if hasattr(device, "destroy"):
            try:
                await device.destroy()
            except Exception:  # noqa: BLE001
                pass

    return SetupResult(agent=agent, platform="interface", teardown=[_teardown])


async def setup_agent(
    script: MidsceneYamlScript,
    file_name: str,
    *,
    headed: bool = False,
    keep_window: bool = False,
    shared_context: Any = None,
    report_dir: str | None = None,
) -> SetupResult:
    """检测目标类型并构造对应平台的 agent。"""
    platform = detect_target_type(script)
    if platform == "web":
        return await _setup_web(
            script, file_name, headed, keep_window, shared_context, report_dir
        )
    if platform == "android":
        return await _setup_android(script, file_name, report_dir)
    if platform == "ios":
        return await _setup_ios(script, file_name, report_dir)
    if platform == "harmony":
        from ..harmony import agent_from_hdc_device

        target = script.harmony or {}
        agent = await agent_from_hdc_device(
            **_map_opt(target, {
                "deviceId": "device_id", "hdcPath": "hdc_path", "appNameMapping": "app_name_mapping",
            }),
            **_agent_kwargs(script, file_name, report_dir),
        )
        try:
            if target.get("launch"):
                await agent.launch(target["launch"])
        except BaseException:
            await agent.device.destroy()
            raise
        return SetupResult(agent=agent, platform=platform, teardown=[agent.device.destroy])
    if platform == "computer":
        from ..computer import agent_for_computer, agent_for_rdp_computer

        target = script.computer or {}
        opts = _agent_kwargs(script, file_name, report_dir)
        if target.get("host"):
            network_keys = (
                "port", "username", "password", "domain", "localAddress", "adminSession",
                "ignoreCertificate", "securityProtocol", "desktopWidth", "desktopHeight",
            )
            agent = await agent_for_rdp_computer(
                target["host"], helper_path=target.get("helperPath"),
                connection_options={key: target[key] for key in network_keys if key in target},
                **opts,
            )
        else:
            agent = await agent_for_computer(
                **_map_opt(target, {
                    "displayId": "display_id", "display": "display", "headless": "use_xvfb",
                    "xvfbWidth": "xvfb_width", "xvfbHeight": "xvfb_height",
                    "keyboardTypeDelay": "keyboard_type_delay", "inputStrategy": "input_strategy",
                }),
                **opts,
            )
        return SetupResult(agent=agent, platform=platform, teardown=[agent.device.destroy])
    if platform == "connect":
        from ..connect import agent_over_connect_protocol

        target = script.connect or {}
        agent = await agent_over_connect_protocol(
            target.get("url"), target.get("token"), **_agent_kwargs(script, file_name, report_dir),
        )
        return SetupResult(agent=agent, platform=platform, teardown=[agent.interface.destroy])
    return await _setup_interface(script, file_name, report_dir)


__all__ = ["SetupResult", "setup_agent"]
