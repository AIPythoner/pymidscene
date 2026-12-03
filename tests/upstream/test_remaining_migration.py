"""Exercise the added migrations through their public transports and entry points."""

import asyncio
import base64
import io
import json
import os
import sys
from contextlib import aclosing, asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import pytest
from PIL import Image

from pymidscene import Agent
from pymidscene.cli.agent_factory import setup_agent
from pymidscene.cli.yaml_script import parse_yaml_script
from pymidscene.core.screenshot_device import ScreenshotDevice


def frame(format="PNG") -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (100, 50), "white").save(output, format=format)
    return output.getvalue()


class StaticScreen(ScreenshotDevice):
    async def capture_screenshot_with_size(self):
        return base64.b64encode(frame()).decode("ascii"), {"width": 100, "height": 50, "dpr": 1}


@asynccontextmanager
async def model_server(handler):
    web = pytest.importorskip("aiohttp.web")
    app = web.Application()
    app.router.add_post("/{path:.*}", handler)
    runner = web.AppRunner(app)
    try:
        await runner.setup()
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        yield f"http://127.0.0.1:{runner.addresses[0][1]}"
    finally:
        await runner.cleanup()


@pytest.mark.asyncio
@pytest.mark.parametrize("protocol", ["openai-chat", "openai-responses"])
async def test_public_agent_model_stream(protocol):
    web = pytest.importorskip("aiohttp.web")
    calls = []

    async def handler(request):
        body = await request.json()
        calls.append((request.path, request.headers["X-Model-Profile"], body))
        if protocol == "openai-chat":
            events = [
                {"choices": [{"delta": {"content": '{"bbox":'}}]},
                {"choices": [{"delta": {"content": "[10,10,40,30]}"}}]},
                {
                    "choices": [],
                    "usage": {"prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10},
                },
            ]
        else:
            events = [
                {
                    "type": "response.completed",
                    "response": {
                        "status": "completed",
                        "output": [
                            {
                                "type": "message",
                                "content": [
                                    {"type": "output_text", "text": '{"bbox":[10,10,40,30]}'},
                                ],
                            }
                        ],
                        "usage": {"input_tokens": 7, "output_tokens": 3, "total_tokens": 10},
                    },
                }
            ]
        return web.Response(
            text="".join(f"data: {json.dumps(event)}\n\n" for event in events) + "data: [DONE]\n\n",
            content_type="text/event-stream",
        )

    async with model_server(handler) as url:
        agent = Agent(
            StaticScreen(),
            enable_recording=False,
            model_config={
                "MIDSCENE_MODEL_NAME": "base",
                "MIDSCENE_MODEL_BASE_URL": url,
                "MIDSCENE_LOCATE_MODEL_NAME": "locate",
                "MIDSCENE_LOCATE_MODEL_BASE_URL": url,
                "MIDSCENE_LOCATE_MODEL_FAMILY": "gpt-5",
                "MIDSCENE_LOCATE_MODEL_PROTOCOL": protocol,
                "MIDSCENE_LOCATE_MODEL_STREAM_MODE": "stream",
                "MIDSCENE_LOCATE_MODEL_EXTRA_BODY_JSON": {"custom": "profile"},
                "MIDSCENE_LOCATE_MODEL_INIT_CONFIG_JSON": {
                    "defaultHeaders": {"X-Model-Profile": "locate"}
                },
                "MIDSCENE_LOCATE_MODEL_RETRY_COUNT": "0",
            },
        )
        result = await agent.ai_locate("button", use_cache=False)
    assert result.center == (25, 20)
    route, profile, body = calls[0]
    assert profile == "locate" and body["stream"] and body["custom"] == "profile"
    if protocol == "openai-responses":
        assert route == "/v1/responses"
        assert body["input"][1]["content"][0]["type"] == "input_image"
    else:
        assert route == "/v1/chat/completions"
        assert body["messages"][1]["content"][0]["type"] == "image_url"
    assert agent.metrics["byIntent"]["locate"]["totalTokens"] == 10


@pytest.mark.asyncio
async def test_jev_endpoint_box_and_boolean():
    web = pytest.importorskip("aiohttp.web")
    calls = []

    async def handler(request):
        body = await request.json()
        calls.append((request.path, request.headers["Authorization"], body))
        if "target" in body["questions"]:
            answer = {
                "target": {
                    "type": "box",
                    "box": {
                        "left": 0.2,
                        "right": 0.4,
                        "top": 0.2,
                        "bottom": 0.6,
                    },
                }
            }
        else:
            answer = {"result": {"type": "noul", "noul": 0.9}}
        return web.json_response(
            {"answers": answer, "usage": {"input_tokens": 7, "output_tokens": 3}}
        )

    async with model_server(handler) as url:
        agent = Agent(
            StaticScreen(),
            enable_recording=False,
            model_config={
                "MIDSCENE_MODEL_NAME": "jev-test",
                "MIDSCENE_MODEL_FAMILY": "jev",
                "MIDSCENE_MODEL_ENDPOINT": url + "/grounding",
                "MIDSCENE_MODEL_API_KEY": "fixture-key",
                "MIDSCENE_MODEL_RETRY_COUNT": "0",
            },
        )
        located = await agent.ai_locate("button", use_cache=False)
        assert located.center == (30, 20)
        assert await agent.ai_boolean("Button is visible")
        assert await agent.ai_assert("Button is visible")
    assert [call[:2] for call in calls] == [("/grounding", "Bearer fixture-key")] * 3
    assert calls[0][2]["assets"][calls[0][2]["state"]["screenshot"]]["format"] == "png"
    assert agent.metrics["totalTokens"] == 30


@pytest.mark.asyncio
async def test_harmony_yaml_agent_and_test_nodes(monkeypatch):
    from pymidscene.harmony.hdc import HdcClient
    from pymidscene.test.agent_nodes import agent_nodes

    calls = []

    async def run(self, *args):
        calls.append(args)
        if args == ("list", "targets"):
            return "phone\n"
        if args[:2] == ("file", "recv"):
            Path(args[-1]).write_bytes(frame("JPEG"))
        if args == ("shell", "echo ok"):
            return "ok"
        return ""

    monkeypatch.setattr(HdcClient, "exec", run)
    script = parse_yaml_script("harmony: {launch: com.example/MainAbility}\ntasks: []")
    setup = await setup_agent(script, "harmony-test")
    try:
        agent = setup.agent
        assert agent.device.device_id == "phone"
        assert (await agent.interface.get_ui_context()).size["width"] == 100
        await agent._input_at("it's safe", 10, 15, "replace")
        await agent._scroll_from_point("down", 13, (20, 23))
        nodes = agent_nodes("harmony")
        assert (await nodes["runHdcShell"].run({"command": "echo ok"}, agent))["data"] == {
            "stdout": "ok"
        }
        await nodes["recentApps"].run({}, agent)
    finally:
        await setup.teardown[0]()
    assert ("shell", "aa start -a MainAbility -b com.example") in calls
    assert any(
        args[0] == "shell" and args[1].startswith("uitest uiInput inputText 10 15")
        for args in calls
    )
    assert ("shell", "uitest uiInput swipe 20 23 20 10") in calls
    assert ("shell", "uitest uiInput keyEvent 10011") in calls
    assert calls[-1][1].startswith("rm -f /data/local/tmp/pymidscene-")


@pytest.mark.asyncio
async def test_connect_preview_and_docs():
    pytest.importorskip("aiohttp")
    pytest.importorskip("jsonschema")
    from pymidscene.connect.client import ConnectClient
    from pymidscene.connect.server import ConnectDevice, serve_device

    jpeg = frame("JPEG")
    closed = asyncio.Event()

    async def preview():
        try:
            yield jpeg
            await asyncio.Event().wait()
        finally:
            closed.set()

    device = ConnectDevice("fixture", frame, preview=preview)
    async with serve_device(device, port=0, token="test-token") as url:
        async with httpx.AsyncClient() as http:
            assert (await http.get(url + "/api/preview")).status_code == 401
            spec = (await http.get(url + "/api/openapi.json")).json()
            assert "/api/preview" in spec["paths"] and spec["security"] == [{"bearer": []}]
        client = ConnectClient(url, "test-token")
        assert (await client.info())["preview"] is True
        async with aclosing(client.preview_frames()) as frames:
            assert await anext(frames) == jpeg
        await client.aclose()
        await asyncio.wait_for(closed.wait(), 5)


@pytest.mark.asyncio
async def test_bridge_tab_protocol_and_disconnect():
    socketio = pytest.importorskip("socketio")
    pytest.importorskip("aiohttp")
    from pymidscene.web_integration.bridge import BridgeDevice

    device = BridgeDevice(timeout=2)
    await device.start(0)
    client = socketio.AsyncClient(reconnection=False)
    events = []

    @client.on("bridge-call")
    async def handle(call):
        events.append(call)
        if call["method"] == "no_reply":
            await client.disconnect()
            return
        await client.emit(
            "bridge-call-response",
            {
                "id": call["id"],
                "response": {
                    "size": {"width": 100, "height": 50},
                    "screenshotBase64": "data:image/jpeg;base64,"
                    + base64.b64encode(frame("JPEG")).decode("ascii"),
                    "getBrowserTabList": [{"id": 4, "url": "about:blank"}],
                }.get(call["method"]),
            },
        )

    try:
        await client.connect(f"http://127.0.0.1:{device.port}", transports=["websocket"])
        await device.connect_current_tab(4)
        assert (await device.list_tabs())[0]["id"] == 4
        await device.select_tab(4)
        await device.click(8, 9)
        assert (await device.get_ui_context()).size["height"] == 50
        assert events[0]["args"] == [{"tabId": 4}]
        assert events[3]["args"] == [8, 9]
        with pytest.raises(RuntimeError, match="disconnected"):
            await device.call("no_reply")
    finally:
        await client.disconnect()
        await device.destroy()


@pytest.mark.asyncio
async def test_official_extension_bridge_tab_switch(tmp_path):
    extension_path = os.getenv("MIDSCENE_TEST_EXTENSION")
    if not extension_path:
        pytest.skip(
            "requires the pinned official extension ZIP extracted to MIDSCENE_TEST_EXTENSION"
        )
    pytest.importorskip("socketio")
    web = pytest.importorskip("aiohttp.web")
    from playwright.async_api import async_playwright

    from pymidscene.web_integration.bridge import BridgeDevice

    async def form(request):
        return web.Response(
            text=f"<title>{request.path}</title><button onclick=this.textContent='Clicked'>Tap</button>",
            content_type="text/html",
        )

    app = web.Application()
    app.router.add_get("/{path}", form)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", 0).start()
    origin = f"http://127.0.0.1:{runner.addresses[0][1]}"
    device = BridgeDevice(timeout=10)
    await device.start(0)
    try:
        async with async_playwright() as playwright:
            if not Path(playwright.chromium.executable_path).is_file():
                pytest.skip("requires installed Playwright Chromium")
            context = await playwright.chromium.launch_persistent_context(
                tmp_path / "profile",
                channel="chromium",
                headless=True,
                args=[
                    f"--disable-extensions-except={extension_path}",
                    f"--load-extension={extension_path}",
                ],
            )
            context.set_default_timeout(8000)
            try:
                worker = (
                    context.service_workers[0]
                    if context.service_workers
                    else await context.wait_for_event("serviceworker")
                )
                extension_id = urlsplit(worker.url).netloc
                first, second = await context.new_page(), await context.new_page()
                await first.goto(f"{origin}/first")
                await second.goto(f"{origin}/second")
                await context.add_init_script(
                    "if (location.protocol === 'chrome-extension:') "
                    f"localStorage.setItem('midscene-bridge-server-url', 'ws://127.0.0.1:{device.port}');"
                )
                panel = await context.new_page()
                await panel.goto(f"chrome-extension://{extension_id}/index.html")
                await panel.locator(".menu-trigger").click()
                await panel.get_by_role("menuitem", name="Bridge Mode").click()
                toggle = panel.locator(".bridge-toggle-btn")
                if (await toggle.inner_text()).strip() == "Stop":
                    await toggle.click()
                    await panel.get_by_text("Start", exact=True).wait_for()
                async with context.expect_page() as approval:
                    await toggle.click()
                popup = await approval.value
                await popup.get_by_role("button", name="Allow", exact=True).click()
                tabs = {tab["url"]: int(tab["id"]) for tab in await device.list_tabs()}
                await device.connect_current_tab(
                    tabs[f"{origin}/first"], enableWaterFlowAnimation=False
                )
                await device.click(18, 16)
                assert await first.locator("button").inner_text() == "Clicked"
                with pytest.raises(RuntimeError, match="Active tab id is already set"):
                    await device.select_tab(tabs[f"{origin}/second"])
                async with context.expect_page() as reconnect:
                    await device.disconnect()
                popup = await reconnect.value
                await popup.get_by_role("button", name="Allow", exact=True).click()
                await device.connect_current_tab(
                    tabs[f"{origin}/second"], enableWaterFlowAnimation=False
                )
                assert await device.evaluate_javascript("location.pathname") == "/second"
                screenshot = await device.screenshot()
                with Image.open(io.BytesIO(base64.b64decode(screenshot))) as image:
                    assert image.width > 0 and image.height > 0
                await device.click(18, 16)
                assert await second.locator("button").inner_text() == "Clicked"
                await device.destroy()
            finally:
                await context.close()
    finally:
        await device.destroy()
        await runner.cleanup()


@pytest.mark.asyncio
async def test_official_playground_web_preview_record_and_replay():
    pytest.importorskip("aiohttp")
    from playwright.async_api import async_playwright

    from pymidscene.cli.platform import platform_agent
    from pymidscene.playground import find_frontend, serve_playground
    from pymidscene.recorder import replay

    try:
        frontend = find_frontend(None)
    except ValueError:
        pytest.skip("requires pinned @midscene/playground static files via NODE_PATH")
    url = "data:text/html,<button onclick=this.textContent='Clicked'>Tap</button>"
    async with async_playwright() as playwright:
        if not Path(playwright.chromium.executable_path).is_file():
            pytest.skip("requires installed Playwright Chromium")
        browser = await playwright.chromium.launch()
        try:
            async with serve_playground("web", {"url": url}, port=0, frontend=frontend) as address:
                page = await browser.new_page()
                await page.goto(address)
                await page.locator("#root").locator("> *").first.wait_for()
                assert await page.title() == "Midscene Playground"
                async with httpx.AsyncClient(base_url=address) as http:
                    assert (await http.post("/session", json={})).json()["session"]["connected"]
                    frame_response = await http.get("/screenshot")
                    assert frame_response.json()["screenshot"].startswith("data:image/jpeg;base64,")
                    assert (
                        await http.post("/recorder/start", json={"sessionId": "fixture"})
                    ).json()["ok"]
                    assert (
                        await http.post("/interact", json={"actionType": "Tap", "x": 17, "y": 16})
                    ).is_success
                    assert (await http.post("/recorder/stop")).is_success
                    recording = (await http.get("/recorder/export")).json()
                    assert (await http.delete("/session")).json()["session"]["connected"] is False
            async with platform_agent("web", {"url": url}) as agent:
                assert await replay(agent.agent, recording) == 1
                assert await agent.interface.page.locator("button").inner_text() == "Clicked"
        finally:
            await browser.close()


@pytest.mark.asyncio
async def test_rdp_helper_process_protocol(monkeypatch):
    from pymidscene.computer import RDPDevice

    helper = """
import json
import sys

for line in sys.stdin:
    request = json.loads(line)
    operation = request["payload"]
    kind = operation["type"]
    payload = {"type": "ok"}
    if kind == "connect":
        assert operation["config"]["host"] == "::1"
        payload = {"type": "connected", "info": {}}
    elif kind == "size":
        payload = {"type": "size", "size": {"width": 100, "height": 50}}
    elif kind == "screenshot":
        payload = {"type": "screenshot", "base64": sys.argv[1]}
    elif kind == "mouseMove":
        assert (operation["x"], operation["y"]) == (15, 27)
    print(json.dumps({"id": request["id"], "ok": True, "payload": payload}), flush=True)
    if kind == "disconnect":
        break
"""
    create = asyncio.create_subprocess_exec

    async def start(executable, *args, **options):
        assert executable == "test-helper"
        return await create(
            sys.executable,
            "-u",
            "-c",
            helper,
            base64.b64encode(frame()).decode("ascii"),
            **options,
        )

    monkeypatch.setattr(asyncio, "create_subprocess_exec", start)
    device = RDPDevice("[::1]", helper_path="test-helper", timeout=3)
    await device.connect()
    try:
        context = await device.get_ui_context()
        assert context.size == {"width": 100, "height": 50, "dpr": 1}
        assert base64.b64decode(context.screenshot.data) == frame()
        await device.click(15, 27)
    finally:
        await device.destroy()
    with pytest.raises(RuntimeError, match="disconnected"):
        await device.get_size()


@pytest.mark.asyncio
async def test_bound_yaml_and_gherkin_use_one_agent(monkeypatch):
    agent = Agent(StaticScreen(), enable_recording=False)
    actions = []

    async def act(prompt, **options):
        actions.append(("act", prompt, options))
        return True

    async def assert_state(prompt, message="", **options):
        actions.append(("assert", prompt, options))
        return True

    monkeypatch.setattr(agent, "ai_act", act)
    monkeypatch.setattr(agent, "ai_assert", assert_state)
    await agent.run_gherkin_scenario(
        "Scenario: Save\nGiven the form is open\nWhen I click Save\nThen the form closes\nAnd confirmation appears",
        context="Use demo form",
    )
    await agent.run_yaml(
        "tasks:\n  - name: Validate\n    flow:\n      - aiAssert: Confirmation remains"
    )
    assert actions == [
        (
            "act",
            "Set up this precondition: the form is open",
            {"use_cache": False, "context": "Use demo form"},
        ),
        (
            "act",
            "Perform this user action: I click Save",
            {"use_cache": False, "context": "Use demo form"},
        ),
        ("assert", "Verify that the form closes", {"context": "Use demo form"}),
        ("assert", "Verify that confirmation appears", {"context": "Use demo form"}),
        ("assert", "Confirmation remains", {"keep_raw_response": True}),
    ]


@pytest.mark.asyncio
async def test_observer_insights_use_the_recorded_window(monkeypatch):
    agent = Agent(StaticScreen(), enable_recording=False)
    observer = await agent.start_observing(interval_ms=200, max_frames=2)
    assert observer.buffered_frame_count == 1
    with pytest.raises(RuntimeError, match="already active"):
        await agent.start_observing()
    with pytest.raises(RuntimeError, match="before freezing"):
        await agent.freeze_page_context()
    observation = await observer.stop()
    assert observation.frame_count == 2

    async def respond(messages, intent):
        parts = messages[1]["content"]
        assert [part["type"] for part in parts] == [
            "text",
            "image_url",
            "text",
            "image_url",
            "text",
        ]
        assert "earliest to latest" in parts[-1]["text"]
        return {"content": "A white screen."}

    monkeypatch.setattr(observation._agent, "_call_ai_with_config_async", respond)
    monkeypatch.setattr(observation._agent, "_get_model_config", lambda intent: None)
    assert await observation.ai_ask("What did the screen show?") == "A white screen."
    await observation.dispose()
    with pytest.raises(RuntimeError, match="disposed"):
        await observation.ai_ask("Disposed screen")


@pytest.mark.asyncio
async def test_markdown_references_reach_the_planner(tmp_path, monkeypatch):
    (tmp_path / "example.png").write_bytes(frame())
    workflow = tmp_path / "workflow.md"
    workflow.write_text(
        'Find this button ![Button](example.png "Example") and continue.\n'
        "```text\n![Ignore](not-an-image.png)\n```\n",
        encoding="utf-8",
    )
    agent = Agent(
        StaticScreen(),
        enable_recording=False,
        model_config={
            "MIDSCENE_MODEL_NAME": "test",
            "MIDSCENE_MODEL_BASE_URL": "http://127.0.0.1:9999",
            "MIDSCENE_MODEL_FAMILY": "qwen2.5-vl",
        },
    )

    async def respond(messages, intent):
        assert intent == "planning"
        prompt_text, name, reference = messages[1]["content"]
        assert "参考图片-001" in prompt_text["text"]
        assert "not-an-image.png" in prompt_text["text"]
        assert name["text"] == "参考图片-001"
        assert reference["image_url"]["url"].startswith("data:image/png;base64,")
        return {"content": '<log>done</log><complete-task success="true">ok</complete-task>'}

    monkeypatch.setattr(agent, "_call_ai_with_config_async", respond)
    assert await agent.run_markdown(workflow)


@pytest.mark.asyncio
@pytest.mark.skipif(
    sys.platform != "win32" or os.getenv("MIDSCENE_WINDOWS_DESKTOP_SMOKE") != "1",
    reason="requires an interactive Windows desktop and permission to focus a temporary window",
)
async def test_windows_desktop_capture_and_input():
    import ctypes
    import tkinter as tk
    from ctypes import wintypes

    pytest.importorskip("mss")
    pytest.importorskip("pynput")
    pytest.importorskip("pyperclip")
    from pymidscene.computer import ComputerDevice

    root = tk.Tk()
    device = ComputerDevice()
    try:
        root.title("PyMidscene temporary hardware smoke")
        root.geometry("350x180+80+90")
        root.attributes("-topmost", True)
        field = tk.Entry(root, bg="#8ff0a4")
        taps = []
        field.bind("<Button-1>", lambda event: taps.append(True))
        field.pack(padx=35, pady=40, fill="x")
        root.update()
        root.focus_force()
        root.update()
        display = next(item for item in await device.list_displays() if item.primary)
        x, y = field.winfo_rootx() + 12, field.winfo_rooty() + 10
        user32 = ctypes.WinDLL("user32")
        ancestor = user32.GetAncestor
        ancestor.argtypes = [wintypes.HWND, wintypes.UINT]
        ancestor.restype = wintypes.HWND
        from_point = user32.WindowFromPoint
        from_point.argtypes = [wintypes.POINT]
        from_point.restype = wintypes.HWND
        encoded, size = await device.capture_screenshot_with_size()
        local = (x - display.left, y - display.top)
        with Image.open(io.BytesIO(base64.b64decode(encoded))) as screenshot:
            assert screenshot.size == (size["width"], size["height"])
            assert screenshot.getpixel((local[0] + 10, local[1])) == (143, 240, 164)
        for strategy, text in (("sequential", "Desktop42"), ("bulk", "PyMidscene 迁移")):
            assert ancestor(from_point(wintypes.POINT(x, y)), 2) == ancestor(root.winfo_id(), 2)
            taps.clear()
            await device.click(*local)
            for _ in range(50):
                root.update()
                if taps:
                    break
                await asyncio.sleep(0.02)
            assert taps, "The desktop click must reach the temporary test field"
            field.focus_force()
            root.update()
            operation = asyncio.create_task(device.input_text(text, input_strategy=strategy))
            while not operation.done():
                root.update()
                await asyncio.sleep(0.01)
            await operation
            for _ in range(50):
                root.update()
                if field.get() == text:
                    break
                await asyncio.sleep(0.02)
            assert field.get() == text
    finally:
        root.destroy()
        await device.destroy()
