"""Direct SDK actions for the devices supported by the YAML runner."""

import argparse
import base64
import json
import sys
from contextlib import asynccontextmanager
from dataclasses import asdict, is_dataclass
from pathlib import Path

from dotenv import load_dotenv

from .agent_factory import setup_agent
from .yaml_script import MidsceneYamlScript

PLATFORMS = ("web", "android", "ios", "computer", "harmony")


@asynccontextmanager
async def platform_agent(platform: str, target: dict, *, name: str | None = None, headed=False):
    script = MidsceneYamlScript(raw={platform: target}, **{platform: target})
    setup = await setup_agent(script, name or platform, headed=headed)
    try:
        yield setup.agent
    finally:
        try:
            setup.agent.finish()
        finally:
            for teardown in reversed(setup.teardown):
                await teardown()


def _add_actions(parser: argparse.ArgumentParser, platform: str) -> None:
    actions = parser.add_subparsers(dest="command", required=True)
    actions.add_parser("devices", aliases=["list-displays"] if platform == "computer" else [])
    screenshot = actions.add_parser("screenshot")
    screenshot.add_argument("--output", type=Path)
    tap = actions.add_parser("tap")
    tap.add_argument("--x", required=True, type=float)
    tap.add_argument("--y", required=True, type=float)
    keyboard = actions.add_parser("keyboard-press")
    keyboard.add_argument("key")
    text = actions.add_parser("type-text")
    text.add_argument("text")
    text.add_argument("--x", type=float)
    text.add_argument("--y", type=float)
    text.add_argument("--mode", choices=("append", "replace", "clear"), default="append")
    scroll = actions.add_parser("scroll")
    scroll.add_argument("direction", choices=("up", "down", "left", "right"))
    scroll.add_argument("--distance", type=int)
    for name in ("act", "locate", "assert", "ask", "query"):
        action = actions.add_parser(name)
        action.add_argument("prompt")
    if platform in ("android", "ios", "harmony"):
        launch = actions.add_parser("launch")
        launch.add_argument("target")
    if platform == "harmony":
        terminate = actions.add_parser("terminate")
        terminate.add_argument("target")
        hdc = actions.add_parser("run-hdc-shell")
        hdc.add_argument("command_text")
    playground = actions.add_parser("playground")
    playground.add_argument("--port", type=int, default=5800)
    playground.add_argument(
        "--frontend", type=Path, help="v1.19.0 @midscene/playground static directory"
    )


async def _devices(platform: str, target: dict):
    if platform == "harmony":
        from ..harmony import HdcClient

        return await HdcClient(target.get("hdcPath")).list_targets()
    if platform == "computer":
        from ..computer import ComputerDevice

        async with platform_agent(platform, target) as agent:
            if isinstance(agent.device, ComputerDevice):
                return [asdict(display) for display in await agent.device.list_displays()]
            return [await agent.device.get_size()]
    if platform == "android":
        from ..android.utils import get_connected_devices

        return [asdict(device) for device in await get_connected_devices()]
    raise ValueError(f"{platform} discovery uses the configured target address")


async def run_cli(platform: str, argv: list[str]) -> int:
    options = argparse.ArgumentParser(add_help=False)
    options.add_argument("--target", help="Platform target mapping as a JSON object")
    options.add_argument("--url", help="Web page URL")
    options.add_argument("--device-id")
    options.add_argument("--display-id")
    options.add_argument("--headed", action="store_true")
    args, rest = options.parse_known_args(argv)
    parser = argparse.ArgumentParser(prog=f"pymidscene {platform}", parents=[options])
    _add_actions(parser, platform)
    action = parser.parse_args(rest)
    load_dotenv(Path.cwd() / ".env")
    try:
        target = json.loads(args.target) if args.target is not None else {}
        if not isinstance(target, dict):
            raise ValueError("--target must be a JSON object")
        for key, value in (
            ("url", args.url),
            ("deviceId", args.device_id),
            ("displayId", args.display_id),
        ):
            if value is not None:
                target[key] = value
        name = action.command
        if name in ("devices", "list-displays"):
            print(json.dumps(await _devices(platform, target), ensure_ascii=False))
            return 0
        if name == "playground":
            from ..playground import run_server

            await run_server(
                platform, target, port=action.port, frontend=action.frontend, headed=args.headed
            )
            return 0
        async with platform_agent(platform, target, headed=args.headed) as agent:
            core = getattr(agent, "agent", agent)
            device = core.interface
            if name == "screenshot":
                image = await device.screenshot()
                if action.output:
                    action.output.write_bytes(
                        base64.b64decode(image.split(",", 1)[-1], validate=True)
                    )
                    print(action.output)
                else:
                    print(image)
                return 0
            if name == "tap":
                await device.click(action.x, action.y)
            elif name == "keyboard-press":
                await device.key_press(action.key)
            elif name == "type-text":
                await core._input_at(action.text, action.x, action.y, action.mode)
            elif name == "scroll":
                await device.scroll(action.direction, action.distance)
            elif name in ("launch", "terminate"):
                await getattr(agent, name)(action.target)
            elif name == "run-hdc-shell":
                print(await agent.run_hdc_shell(action.command_text))
            else:
                result = await getattr(core, f"ai_{name}")(action.prompt)
                print(
                    json.dumps(
                        asdict(result) if is_dataclass(result) else result, ensure_ascii=False
                    )
                )
                if (name == "act" and result is False) or (name == "locate" and result is None):
                    return 1
        return 0
    except (OSError, RuntimeError, ValueError, ImportError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
