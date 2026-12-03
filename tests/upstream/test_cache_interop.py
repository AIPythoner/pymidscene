import os
from pathlib import Path
import subprocess
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pymidscene.core.agent.agent import Agent
from pymidscene.core.agent.task_cache import TaskCache


@pytest.mark.asyncio
async def test_contextual_cached_action_replanned_in_place(tmp_path):
    if not os.getenv("MIDSCENE_UPSTREAM_ROOT"):
        pytest.skip("requires @midscene/core@1.19.0")
    path = tmp_path / "interop.cache.yaml"
    key = "<CONTEXT>\nlist\n</CONTEXT>\n\n<LOCATE_TARGET>\nopen\n</LOCATE_TARGET>"

    def upstream(mode):
        subprocess.run(
            ["node", str(Path(__file__).with_name("cache.cjs")), mode, str(path), key],
            check=True,
            timeout=30,
        )

    upstream("write")
    interface = SimpleNamespace(
        get_element_by_xpath=AsyncMock(
            return_value={
                "center": [20, 30],
                "rect": {"left": 15, "top": 25, "width": 10, "height": 10},
            }
        ),
        get_element_xpath=AsyncMock(return_value="//correct"),
        screenshot=AsyncMock(return_value="image"),
        get_size=AsyncMock(return_value={"width": 100, "height": 100}),
        click=AsyncMock(side_effect=[None, RuntimeError("stale"), None]),
    )
    agent = Agent(
        interface,
        model_config={
            "MIDSCENE_MODEL_NAME": "qwen2.5",
            "MIDSCENE_MODEL_BASE_URL": "https://unused.invalid",
        },
        enable_recording=False,
    )
    agent.set_ai_context("aiTap", " list ")
    agent.task_cache = TaskCache("interop", True, cache_file_path=str(path))
    agent._call_ai_with_config_async = AsyncMock(return_value={"content": '{"bbox_2d":[1,2,3,4]}'})
    for expected in (True, False, True):
        assert await agent._execute_planned_action("Tap", {"locate": "open"}) is expected
    agent._call_ai_with_config_async.assert_awaited_once()
    messages, intent = agent._call_ai_with_config_async.await_args.args
    assert intent == "locate" and key in messages[-1]["content"][-1]["text"]
    agent.flush_cache(clean_unused=True)
    upstream("read")
