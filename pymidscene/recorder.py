"""Capture and replay the manual interactions sent through Playground."""

import argparse
import json
import math
import sys
import time
from pathlib import Path

from .cli.platform import PLATFORMS, platform_agent

_POINTER_METHODS = {
    "Tap": "click",
    "DoubleClick": "double_click",
    "MiddleClick": "middle_click",
    "RightClick": "right_click",
    "Hover": "hover",
    "LongPress": "long_press",
    "DragAndDrop": "drag_and_drop",
    "Swipe": "drag_and_drop",
}
_OTHER_METHODS = {
    "KeyboardPress": "key_press",
    "Input": "input_text",
    "TypeText": "input_text",
    "ClearInput": "input_text",
    "Scroll": "scroll",
    "Back": "back",
    "Home": "home",
    "RecentApps": "recent_apps",
    "Reload": "reload",
    "GoBack": "go_back",
    "GoForward": "go_forward",
}


def interaction_names(device) -> list[str]:
    return [
        action
        for action, method in {**_POINTER_METHODS, **_OTHER_METHODS}.items()
        if callable(getattr(device, method, None))
    ]


async def interact(core, event: dict) -> None:
    device = core.interface
    action = event.get("actionType")
    if action not in interaction_names(device):
        raise ValueError(f"Manual action {action!r} is unavailable")

    def coordinate(key):
        value = event[key]
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{key} must be a finite non-negative coordinate")
        return value

    def optional_point():
        if "x" in event or "y" in event:
            return coordinate("x"), coordinate("y")
        return None, None

    if action in _POINTER_METHODS:
        position = [coordinate("x"), coordinate("y")]
        if action in ("DragAndDrop", "Swipe"):
            position.extend((coordinate("endX"), coordinate("endY")))
        if action == "LongPress":
            duration = event.get("duration", 500)
            if type(duration) not in (int, float) or not 0 <= duration <= 10_000:
                raise ValueError("LongPress duration must be between 0 and 10000 ms")
            position.append(round(duration))
        await getattr(device, _POINTER_METHODS[action])(*position)
    elif action == "Scroll":
        direction = event.get("direction", "down")
        distance = event.get("distance")
        if direction not in ("up", "down", "left", "right") or (
            distance is not None
            and (type(distance) not in (float, int) or not 0 <= distance <= 100_000)
        ):
            raise ValueError("Invalid scroll direction or distance")
        x, y = optional_point()
        if x is not None:
            await core._scroll_from_point(direction, distance, (x, y))
        else:
            await device.scroll(direction, distance)
    elif action == "KeyboardPress":
        key = event.get("keyName", event.get("key"))
        if not isinstance(key, str) or not key:
            raise ValueError("KeyboardPress requires a key name")
        await device.key_press(key)
    elif action in ("Input", "TypeText", "ClearInput"):
        value = "" if action == "ClearInput" else event.get("value", event.get("text"))
        if not isinstance(value, str):
            raise ValueError(f"{action} requires text")
        x, y = optional_point()
        mode = "clear" if action == "ClearInput" else event.get("mode", "append")
        await core._input_at(value, x, y, mode)
    else:
        method = getattr(device, _OTHER_METHODS[action])
        await method()


class Recorder:
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.events: list[dict] = []

    def append(self, event: dict) -> None:
        self.events.append({**event, "timestamp": round(time.time() * 1000)})

    def export(self) -> dict:
        return {"schemaVersion": 1, "sessionId": self.session_id, "events": self.events.copy()}


async def replay(core, recording: dict) -> int:
    events = recording.get("events")
    if (
        recording.get("schemaVersion") != 1
        or not isinstance(events, list)
        or not all(
            isinstance(event, dict) and event.get("actionType") in interaction_names(core.interface)
            for event in events
        )
    ):
        raise ValueError("Invalid or unsupported Playground recording")
    for index, event in enumerate(events, start=1):
        try:
            await interact(core, event)
        except Exception as exc:
            raise RuntimeError(
                f"Recording step {index} ({event['actionType']}) failed: {exc}"
            ) from exc
    return len(events)


async def run_cli(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="pymidscene recorder")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("replay")
    command.add_argument("recording", type=Path)
    command.add_argument("--platform", choices=(*PLATFORMS, "connect"), required=True)
    command.add_argument("--target", default="{}", help="Platform target JSON")
    args = parser.parse_args(argv)
    try:
        recording = json.loads(args.recording.read_text(encoding="utf-8"))
        target = json.loads(args.target)
        if not isinstance(recording, dict) or not isinstance(target, dict):
            raise ValueError("Recording and target must be JSON objects")
        async with platform_agent(args.platform, target) as agent:
            steps = await replay(getattr(agent, "agent", agent), recording)
        print(f"{steps} steps replayed")
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
