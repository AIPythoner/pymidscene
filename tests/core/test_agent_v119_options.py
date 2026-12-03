import base64
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from PIL import Image

from pymidscene.cli.player import ScriptPlayer
from pymidscene.cli.yaml_script import parse_yaml_script
from pymidscene.core.agent.agent import Agent


def make_agent():
    image = BytesIO()
    Image.new("RGB", (800, 600)).save(image, format="PNG")
    device = SimpleNamespace(
        screenshot=AsyncMock(return_value=base64.b64encode(image.getvalue()).decode()),
        get_size=AsyncMock(return_value={"width": 800, "height": 600}),
        click=AsyncMock(),
    )
    return Agent(
        device,
        model_config={
            "MIDSCENE_MODEL_NAME": "default",
            "MIDSCENE_MODEL_BASE_URL": "https://default.invalid",
            "MIDSCENE_LOCATE_MODEL_NAME": "locate",
            "MIDSCENE_LOCATE_MODEL_FAMILY": "qwen2.5-vl",
            "MIDSCENE_LOCATE_MODEL_BASE_URL": "https://locate.invalid",
        },
        enable_recording=False,
    )


@pytest.mark.asyncio
async def test_planning_effort_independent_of_action_deep_locate():
    agent = make_agent()
    replies = iter(
        [
            '<action-type>Tap</action-type><action-param-json>{"locate":{"prompt":"submit"}}</action-param-json>',
            '{"bbox":[300,200,500,400]}',
            '{"bbox_2d":[15,15]}',
            '<complete-task success="true">done</complete-task>',
        ]
    )
    calls = []

    async def request(messages, intent):
        calls.append(intent)
        return {"content": next(replies)}

    agent._call_ai_with_config_async = request
    script = parse_yaml_script(
        """
connect: {}
tasks:
  - name: submit
    flow:
      - aiAct: submit
        effort: fast
        deepThink: true
        deepLocate: true
"""
    )
    player = ScriptPlayer(script, "test.yaml", 0)
    await player._dispatch(script.tasks[0].flow[0], agent, "connect")
    assert calls == ["planning", "locate", "locate", "planning"]
    agent.interface.click.assert_awaited_once()


@pytest.mark.asyncio
async def test_context_precedence_and_freezing():
    agent = make_agent()
    prompts = []

    async def request(messages, intent):
        prompts.append(messages[-1]["content"][-1]["text"])
        return {"content": '{"bbox_2d":[3,5]}'}

    agent._call_ai_with_config_async = request
    agent.set_ai_context("default", "shared")
    agent.set_ai_context("aiLocate", "local")
    await agent.freeze_page_context()
    await agent.ai_locate("x")
    await agent.ai_locate("x", context="once")
    agent.set_ai_context("aiLocate", "")
    await agent.ai_locate("x")
    agent.set_ai_context("aiLocate", None)
    await agent.ai_locate("x")
    agent.interface.screenshot.assert_awaited_once()
    await agent.unfreeze_page_context()
    await agent.ai_locate("x")
    assert agent.interface.screenshot.await_count == 2
    assert [
        "<CONTEXT>\n" + s + "\n</CONTEXT>" in prompts[i]
        for i, s in ((0, "local"), (1, "once"), (3, "shared"))
    ] == [True, True, True]
    assert "<CONTEXT>" not in prompts[2]
