"""Inspect model routing and verify configured endpoints with a synthetic screen."""

import argparse
import base64
import io
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from dotenv import load_dotenv
from PIL import Image, ImageDraw

from ..core.agent.agent import Agent
from ..core.screenshot_device import ScreenshotDevice
from ..shared.env.model_config_manager import ModelConfigManager

_INTENTS = ("default", "locate", "planning", "insight")


class _Fixture(ScreenshotDevice):
    def __init__(self):
        image = Image.new("RGB", (320, 200), "white")
        draw = ImageDraw.Draw(image)
        draw.rectangle((70, 65, 250, 135), fill=(39, 93, 180))
        draw.text((115, 94), "Continue", fill="white")
        output = io.BytesIO()
        image.save(output, format="JPEG")
        self.image = base64.b64encode(output.getvalue()).decode("ascii")

    async def capture_screenshot_with_size(self):
        return self.image, {"width": 320, "height": 200, "dpr": 1}


def model_info(manager: ModelConfigManager) -> dict:
    info = {}
    for intent in _INTENTS:
        config = manager.get_model_config(intent)
        parts = urlsplit(config.endpoint or config.openai_base_url)
        info[intent] = {
            "name": config.model_name,
            "slot": config.slot,
            "family": config.model_family,
            "endpoint": urlunsplit(
                (parts.scheme, parts.netloc.rsplit("@", 1)[-1], parts.path, "", "")
            ),
            "protocol": config.protocol,
            "streamMode": config.stream_mode,
        }
    return info


async def verify_models(model_config=None) -> dict:
    agent = Agent(
        _Fixture(), model_config=model_config, enable_recording=False, driver_type="static"
    )
    models = model_info(agent.model_config_manager)
    checks = []
    for intent, instruction in (
        ("default", "Reply with only the number 2."),
        ("locate", "the blue Continue button"),
        ("planning", "Reply with only the word ready."),
        ("insight", "There is a blue Continue button."),
    ):
        start = time.perf_counter()
        check = {"intent": intent, **models[intent]}
        try:
            if intent == "locate":
                element = await agent.ai_locate(instruction, use_cache=False, deep_locate=False)
                passed = (
                    element is not None
                    and 70 <= element.center[0] <= 250
                    and 65 <= element.center[1] <= 135
                )
            elif intent == "insight":
                passed = (await agent.ai_boolean(instruction)) is True
            else:
                messages = [{"role": "user", "content": instruction}]
                response = await agent._call_ai_with_config_async(messages, intent)
                passed = bool(response.get("content"))
            check["passed"] = passed
        except Exception as exc:
            # Error bodies can include credentials supplied by a provider.
            check.update(passed=False, error=type(exc).__name__)
        check["durationMs"] = round((time.perf_counter() - start) * 1000)
        checks.append(check)
    return {"success": all(check["passed"] for check in checks), "checks": checks}


async def run_cli(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="pymidscene model")
    parser.add_argument("command", choices=("check", "verify"))
    args = parser.parse_args(argv)
    load_dotenv(Path.cwd() / ".env", override=args.command == "verify")
    try:
        if args.command == "check":
            result = model_info(ModelConfigManager())
        else:
            result = await verify_models()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return int(result.get("success") is False)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
