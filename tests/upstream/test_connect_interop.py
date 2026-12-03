"""Set MIDSCENE_UPSTREAM_ROOT and NODE_PATH to run the pinned JS host."""
import asyncio
import base64
import io
import json
import os
from pathlib import Path

import pytest
from PIL import Image

from pymidscene.cli.agent_factory import setup_agent
from pymidscene.cli.yaml_script import parse_yaml_script
from pymidscene.connect import ConnectError, RemoteDevice


@pytest.mark.asyncio
async def test_official_client():
    if not os.getenv("MIDSCENE_UPSTREAM_ROOT"):
        pytest.skip("requires @midscene/connect@1.19.0")
    pytest.importorskip("aiohttp")
    pytest.importorskip("jsonschema")
    from pymidscene.connect.server import ConnectDevice, CustomAction, serve_device

    image = io.BytesIO()
    Image.new("RGB", (40, 30)).save(image, format="PNG")
    calls = []
    device = ConnectDevice(
        "Python fixture",
        image.getvalue,
        primitives={"tap": calls.append},
        actions={
            "echoText": CustomAction(
                "Echo the supplied text",
                lambda body: body,
                {
                    "type": "object",
                    "properties": {"text": {"type": "string"}},
                    "required": ["text"],
                },
            )
        },
        destroy=lambda: calls.append("closed"),
    )
    async with serve_device(device, port=0, token="fixture") as url:
        proc = await asyncio.create_subprocess_exec(
            "node", str(Path(__file__).with_name("connect-client.cjs")), url
        )
        try:
            assert await asyncio.wait_for(proc.wait(), 30) == 0
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
    assert calls == [{"point": {"x": 12, "y": 3}}, "closed"]


@pytest.mark.asyncio
async def test_official_server(tmp_path):
    root = os.getenv("MIDSCENE_UPSTREAM_ROOT")
    if not root:
        pytest.skip("requires v1.19.0 checkout and @midscene/connect@1.19.0")
    fixture = Path(root) / "packages/connect/tests/fixtures/mock-device.mjs"
    server = await asyncio.create_subprocess_exec(
        "node",
        str(Path(__file__).with_name("connect-server.cjs")),
        str(fixture.resolve()),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
    )
    try:
        url = (await asyncio.wait_for(server.stdout.readline(), 30)).decode().strip()
        assert url.startswith("http://127.0.0.1:")
        with pytest.raises(ConnectError) as rejected:
            await RemoteDevice.connect(url, "wrong")
        assert (rejected.value.status, rejected.value.code) == (401, "UNAUTHORIZED")
        script = parse_yaml_script(f"connect:\n  url: {url}\n  token: fixture\ntasks: []")
        setup = await setup_agent(script, "interop", report_dir=str(tmp_path))
        try:
            device = setup.agent.interface
            assert device.info["name"] == "Mock Screen"
            image, size = await setup.agent._capture_ai_screenshot()
            assert Image.open(io.BytesIO(base64.b64decode(image))).size == (400, 300)
            assert (size["width"], size["height"]) == (400, 300)
            await device.click(12, 34)
            assert await device.call_action("wakeVoiceAssistant", {"phrase": "test"}) == {
                "heard": "test"
            }
            with pytest.raises(ConnectError) as missing:
                await device.call_action("unavailable")
            assert (missing.value.status, missing.value.code) == (404, "NOT_FOUND")
        finally:
            await setup.teardown[0]()
        server.stdin.close()
        calls = json.loads(await asyncio.wait_for(server.stdout.readline(), 10))
        assert calls == [
            ["tap", {"x": 12, "y": 34}, {}],
            ["wakeVoiceAssistant", {"phrase": "test"}],
            ["destroy"],
        ]
        assert await asyncio.wait_for(server.wait(), 10) == 0
    finally:
        if server.returncode is None:
            server.kill()
            await server.wait()
