import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from pymidscene.core.agent.agent import Agent


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "sample",
    json.loads((Path(__file__).parents[1] / "upstream/qwen-locate.json").read_text()),
    ids=lambda s: s["family"],
)
async def test_qwen_request_and_coordinates(sample, monkeypatch):
    family = sample["family"]
    agent = Agent(
        SimpleNamespace(
            screenshot=AsyncMock(return_value="image"),
            get_size=AsyncMock(return_value=sample["size"]),
        ),
        model_config={
            "MIDSCENE_MODEL_NAME": "default",
            "MIDSCENE_MODEL_BASE_URL": "https://default.invalid",
            "MIDSCENE_LOCATE_MODEL_NAME": family,
            "MIDSCENE_LOCATE_MODEL_FAMILY": family,
            "MIDSCENE_LOCATE_MODEL_BASE_URL": "https://locate.invalid",
        },
        enable_recording=False,
    )
    monkeypatch.delenv("MIDSCENE_FORCE_DEEP_THINK", raising=False)

    def respond(request):
        body = json.loads(request.content)
        assert body["model"] == family
        assert sample["field"] in body["messages"][0]["content"]
        value = {sample["field"]: sample["raw"]}
        if family in ("qwen3", "qwen3.5", "qwen3.6", "qwen4"):
            assert body["enable_thinking"] is False
            value = [value]
        if family == "qwen4":
            assert body["response_format"] == {"type": "json_object"}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(value)}}]})

    client = httpx.Client
    monkeypatch.setattr(
        httpx, "Client", lambda **kw: client(transport=httpx.MockTransport(respond), **kw)
    )
    located = await agent.ai_locate("submit")
    assert list(located.center) == sample["center"]
    assert located.rect == sample["rect"]
