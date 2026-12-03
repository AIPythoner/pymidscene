import asyncio
import json
import math
import os
import re
import time
import uuid
from datetime import datetime, timezone
from contextlib import AsyncExitStack
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable

import yaml


@dataclass
class Node:
    """An async step handler receives its resolved input and the file's resource."""

    run: Callable[[dict, Any], Awaitable[Any]]
    string_input_key: str | None = None


@dataclass
class TestProject:
    nodes: dict[str, Node]
    variables: dict = field(default_factory=dict)
    file_setup: Callable | None = None  # (path) -> async context manager
    retries: int = 0


_REFERENCE = re.compile(r"\$\{\{\s*([A-Za-z_]\w*)\s*\}\}|\$\{([^{}]+)\}")


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _resolve(value, variables):
    if isinstance(value, list):
        return [_resolve(child, variables) for child in value]
    if isinstance(value, dict):
        return {key: _resolve(child, variables) for key, child in value.items()}
    if not isinstance(value, str):
        return value
    if "${{" in _REFERENCE.sub("", value):
        raise ValueError("Invalid environment variable reference")
    exact = _REFERENCE.fullmatch(value)
    if exact and exact[2]:
        if exact[2] not in variables:
            raise ValueError(f'Undefined project variable "{exact[2]}"')
        return variables[exact[2]]

    def substitute(match):
        source, name = (os.environ, match[1]) if match[1] else (variables, match[2])
        if name not in source:
            raise ValueError(f'Undefined variable "{name}"')
        result = source[name]
        if isinstance(result, (dict, list)):
            raise ValueError(f'Embedded variable "{name}" must be a primitive')
        return result if isinstance(result, str) else json.dumps(result)

    return _REFERENCE.sub(substitute, value)


def _steps(raw, project, location):
    if not isinstance(raw, list):
        raise ValueError(f"{location} must be a list of steps")
    steps = []
    for index, step in enumerate(raw, 1):
        if not isinstance(step, dict) or len(step) != 1:
            raise ValueError(f"{location} step {index} must contain one node")
        name, params = next(iter(step.items()))
        if name not in project.nodes:
            raise ValueError(f"{location} step {index}: unknown node {name!r}")
        shorthand = project.nodes[name].string_input_key
        if isinstance(params, str) and shorthand:
            params = {shorthand: params}
        if params is None and shorthand is None:
            params = {}
        if not isinstance(params, dict):
            raise ValueError(f"{location} step {index}: {name} requires a mapping")
        meta = params.get("$", {})
        if not isinstance(meta, dict) or meta.keys() - {"timeout", "continue-on-error"}:
            raise ValueError(f"{location} step {index}: invalid $ metadata")
        timeout = meta.get("timeout")
        if "timeout" in meta and (
            type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0
        ):
            raise ValueError(f"{location} step {index}: timeout must be positive milliseconds")
        if type(meta.get("continue-on-error", False)) is not bool:
            raise ValueError(f"{location} step {index}: continue-on-error must be a boolean")
        data = _resolve({k: v for k, v in params.items() if k != "$"}, project.variables)
        steps.append((name, data, meta))
    return steps


async def run_document(path: Path, project: TestProject) -> dict:
    """Validate the entire document before opening resources or invoking any node."""
    path = Path(path)
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    phases = ("beforeAll", "beforeEach", "afterEach", "afterAll")
    if not isinstance(doc, dict) or doc.keys() - {*phases, "cases"}:
        raise ValueError(f"{path}: invalid workflow document")
    if not isinstance(doc.get("cases"), list) or not doc["cases"]:
        raise ValueError(f"{path}: cases must be a nonempty list")
    if type(project.retries) is not int or project.retries < 0:
        raise ValueError("retries must be a non-negative integer")
    hooks = {phase: _steps(doc.get(phase, []), project, phase) for phase in phases}
    cases = []
    for case in doc["cases"]:
        if not isinstance(case, dict) or case.keys() - {"name", "steps", "tags"}:
            raise ValueError(f"{path}: invalid case")
        if (
            not isinstance(case.get("name"), str)
            or not case["name"].strip()
            or not case.get("steps")
        ):
            raise ValueError(f"{path}: each case needs a name and nonempty steps")
        tags = case.get("tags", [])
        if not isinstance(tags, list) or not all(
            isinstance(tag, str) and tag.strip() for tag in tags
        ):
            raise ValueError(f"{path}: invalid tags in {case['name']}")
        cases.append((case["name"], tags, _steps(case["steps"], project, case["name"])))

    async def execute(steps, phase, output):
        passed = True
        for index, (name, data, meta) in enumerate(steps):
            started = time.monotonic()
            entry = {
                "id": uuid.uuid4().hex,
                "node": name,
                "phase": phase,
                "stepIndex": index,
                "input": {"value": data},
                "startedAt": timestamp(),
                "continuedAfterError": False,
            }
            output.append(entry)
            try:
                call = project.nodes[name].run(data, resource)
                result = await asyncio.wait_for(call, meta.get("timeout", 120_000) / 1000)
                entry["status"] = "success"
                if result is not None:
                    if not isinstance(result, dict):
                        raise ValueError("Node output must be a mapping with summary or data")
                    entry["output"] = {}
                    if "summary" in result:
                        entry["output"]["summary"] = result["summary"]
                    if "data" in result:
                        entry["output"]["data"] = {"value": result["data"]}
            except Exception as exc:
                entry.update(
                    status="failed",
                    error={"name": type(exc).__name__, "message": str(exc) or type(exc).__name__},
                )
                entry["continuedAfterError"] = meta.get("continue-on-error", False)
                passed = False
                if not meta.get("continue-on-error"):
                    break
            finally:
                entry.update(
                    endedAt=timestamp(), durationMs=round((time.monotonic() - started) * 1000)
                )
        return passed

    report = {
        "documentId": uuid.uuid4().hex,
        "sourcePath": str(path),
        "status": "success",
        "startedAt": timestamp(),
        "beforeAll": [],
        "afterAll": [],
        "cases": [],
    }
    async with AsyncExitStack() as stack:
        resource = (
            await stack.enter_async_context(project.file_setup(path))
            if project.file_setup
            else None
        )
        try:
            ready = await execute(hooks["beforeAll"], "beforeAll", report["beforeAll"])
            if not ready:
                report["status"] = "failed"
            for case_index, (name, tags, steps) in enumerate(cases):
                case = {
                    "caseId": uuid.uuid4().hex,
                    "caseIndex": case_index,
                    "name": name,
                    "tags": tags,
                    "status": "not-run",
                    "attempts": [],
                }
                report["cases"].append(case)
                if not ready:
                    continue
                for attempt_index in range(project.retries + 1):
                    start = time.monotonic()
                    attempt = {
                        "attemptId": uuid.uuid4().hex,
                        "attemptIndex": attempt_index,
                        "startedAt": timestamp(),
                        "beforeEach": [],
                        "steps": [],
                        "afterEach": [],
                    }
                    case["attempts"].append(attempt)
                    try:
                        ok = await execute(hooks["beforeEach"], "beforeEach", attempt["beforeEach"])
                        if ok:
                            ok = await execute(steps, "steps", attempt["steps"])
                    finally:
                        cleaned = await execute(
                            hooks["afterEach"], "afterEach", attempt["afterEach"]
                        )
                    attempt.update(
                        status="success" if ok and cleaned else "failed",
                        endedAt=timestamp(),
                        durationMs=round((time.monotonic() - start) * 1000),
                    )
                    if ok and cleaned:
                        case["status"] = "success"
                        break
                else:
                    report["status"] = case["status"] = "failed"
        finally:
            if not await execute(hooks["afterAll"], "afterAll", report["afterAll"]):
                report["status"] = "failed"
    report["endedAt"] = timestamp()
    return report
