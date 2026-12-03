"""Score recorded grounding predictions in original screenshot pixels."""
import argparse
import asyncio
import base64
import hashlib
import html
import io
import json
import math
import sys
import time
from pathlib import Path

from PIL import Image

from .core.agent.agent import Agent
from .core.screenshot_device import ScreenshotDevice
from .shared.env.model_config_manager import ModelConfigManager
from .shared.types import Size


def _numbers(value, count):
    return (
        isinstance(value, (tuple, list))
        and len(value) == count
        and all(type(v) in (int, float) and math.isfinite(v) for v in value)
    )


def score_prediction(truth, prediction):
    if truth != "REFUSAL" and not _numbers(truth, 4):
        raise ValueError("groundTruth must be REFUSAL or [top, right, bottom, left]")
    kind = prediction["type"]
    if kind == "REFUSAL":
        return {"type": kind, "correct": truth == "REFUSAL"}
    if kind == "ERROR":
        return {"type": kind, "correct": False, "error": prediction["error"]}
    center = prediction.get("center")
    if kind != "POINT" or not _numbers(center, 2):
        raise ValueError("expected POINT with finite [x, y], REFUSAL, or ERROR")
    x, y = center
    correct = truth != "REFUSAL" and truth[3] <= x <= truth[1] and truth[0] <= y <= truth[2]
    return {"type": kind, "center": center, "correct": correct}


def score_dataset(directory: Path, predictions: dict) -> dict:
    if not isinstance(predictions, dict) or not predictions:
        raise ValueError("predictions must be a non-empty object keyed by testcase name")
    cases = {p.parent.name: p for p in directory.glob("*/index.json")}
    rows = []
    for name, prediction in predictions.items():
        if name not in cases:
            raise ValueError(f"Unknown testcase: {name}")
        case, digest = _read_case(cases[name])
        if not isinstance(prediction, dict):
            raise ValueError(f"Invalid prediction for {name}")
        result = score_prediction(case["groundTruth"], prediction)
        rows.append(
            {
                "name": name,
                "platform": case["platform"],
                "category": case["category"]["item"],
                "testcaseSha256": digest,
                "reference": case["reference"]["url"],
                **result,
            }
        )
    correct = sum(row["correct"] for row in rows)
    errors = sum(row["type"] == "ERROR" for row in rows)
    return {
        "total": len(rows),
        "valid": len(rows) - errors,
        "errors": errors,
        "correct": correct,
        "accuracy": correct / len(rows) * 100,
        "cases": rows,
    }


def _read_case(path: Path) -> tuple[dict, str]:
    name = path.parent.name
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != path.with_name("index.sha256").read_text(encoding="utf-8").strip():
        raise ValueError(f"Testcase checksum mismatch: {name}")
    case = json.loads(raw)
    if case["schemaVersion"] != 1 or case["name"] != name:
        raise ValueError(f"Invalid testcase identity: {name}")
    return case, digest


def _read_image(case: dict, directory: Path) -> tuple[bytes, tuple[int, int], Path]:
    info = case["reference"]["image"]
    formats = {"jpeg": ("image.jpg", "JPEG"), "png": ("image.png", "PNG")}
    filename, expected = formats[info["format"]]
    path = directory / filename
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != info["sha256"]:
        raise ValueError(f"Image checksum mismatch: {case['name']}")
    with Image.open(io.BytesIO(data)) as image:
        if image.format != expected:
            raise ValueError(f"Image format mismatch: {case['name']}")
        width, height = image.size
        image.verify()
    truth = case["groundTruth"]
    if truth != "REFUSAL" and (
        not _numbers(truth, 4) or not 0 <= truth[3] <= truth[1] <= width
        or not 0 <= truth[0] <= truth[2] <= height
    ):
        raise ValueError(f"Ground truth is outside the screenshot: {case['name']}")
    return data, (width, height), path


def _case_paths(directory: Path, names: list[str] | None) -> list[Path]:
    indexed = {p.parent.name: p for p in sorted(directory.glob("*/index.json"))}
    if missing := set(names or ()) - indexed.keys():
        raise ValueError(f"Unknown testcase: {', '.join(sorted(missing))}")
    paths = [indexed[name] for name in dict.fromkeys(names)] if names else list(indexed.values())
    if not paths:
        raise ValueError(f"No grounding testcases in {directory}")
    return paths


class _StaticScreen(ScreenshotDevice):
    def __init__(self, data: bytes, size: tuple[int, int]):
        self._image = base64.b64encode(data).decode("ascii")
        self._size = Size(width=size[0], height=size[1], dpr=1)

    async def capture_screenshot_with_size(self):
        return self._image, self._size


async def run_benchmark(
    directory: Path, names: list[str] | None = None, *, concurrency: int = 1,
    model_config: dict | None = None, deep_locate: bool = False,
    input_price: float | None = None, output_price: float | None = None,
) -> dict:
    if concurrency < 1:
        raise ValueError("Benchmark concurrency must be positive")
    if any(price is not None and (not math.isfinite(price) or price < 0) for price in (input_price, output_price)):
        raise ValueError("Token prices must be non-negative finite numbers")
    model = ModelConfigManager(model_config).get_model_config("locate")
    semaphore = asyncio.Semaphore(concurrency)
    paths = _case_paths(directory, names)

    async def predict(path):
        async with semaphore:
            case, _ = _read_case(path)
            data, size, _ = _read_image(case, path.parent)
            agent = Agent(
                _StaticScreen(data, size), model_config=model_config,
                enable_recording=False, driver_type="static",
            )
            started = time.perf_counter()
            try:
                prompt = case["instruction"][case["instructionLanguage"]]
                result = await agent.ai_locate(
                    prompt, use_cache=False, deep_locate=deep_locate, strict_response=True,
                )
                prediction = {"type": "REFUSAL"} if result is None else {"type": "POINT", "center": result.center}
            except Exception as exc:
                prediction = {"type": "ERROR", "error": {"name": type(exc).__name__, "message": str(exc)}}
            metrics = agent.metrics
            duration = round((time.perf_counter() - started) * 1000)
            cost = None
            if metrics["calls"] and input_price is not None and output_price is not None:
                cost = metrics["totalPromptTokens"] * input_price + metrics["totalCompletionTokens"] * output_price
            return case["name"], prediction, {"durationMs": duration, "usage": metrics, "cost": cost}

    results = await asyncio.gather(*(predict(path) for path in paths))
    profiles = {name: profile for name, _, profile in results}
    report = score_dataset(directory, {name: result for name, result, _ in results})
    report["model"] = {"name": model.model_name, "family": model.model_family, "protocol": model.protocol}
    for row in report["cases"]:
        row["profile"] = profiles[row["name"]]
    return report


def _benchmark_report(reports: list[dict], path: Path) -> None:
    rows = []
    summary = []
    for report in reports:
        model_info = report.get("model") or {}
        model = str(model_info.get("name") or "Recorded predictions")
        summary.append(f"<p>{html.escape(model)} · {report['correct']}/{report['total']} correct · {report['accuracy']:.2f}% · {report['errors']} errors</p>")
        for row in report["cases"]:
            center = ", ".join(map(str, row.get("center", ())))
            profile = row.get("profile") or {}
            cells = (model, row["name"], row["platform"], row["category"], row["type"], center,
                     "Yes" if row["correct"] else "No", profile.get("durationMs", ""), profile.get("cost", ""))
            rows.append("<tr>" + "".join(f"<td>{html.escape(str(cell if cell is not None else ''))}</td>" for cell in cells) + "</tr>")
    path.write_text(
        '<!doctype html><meta charset="utf-8"><title>Grounding benchmark</title>'
        "<style>body{font:16px system-ui;margin:2rem}table{border-collapse:collapse}td,th{border-bottom:1px solid #ddd;padding:.5rem;text-align:left}</style>"
        "<h1>Grounding benchmark</h1>" + "".join(summary) +
        "<table><thead><tr><th>Model<th>Case<th>Platform<th>Category<th>Result<th>Center<th>Correct<th>ms<th>Cost</tr></thead><tbody>"
        + "".join(rows) + "</tbody></table>",
        encoding="utf-8",
    )


def _benchmark_viewer(paths: list[Path], output: Path) -> None:
    items = []
    for path in paths:
        case, _ = _read_case(path)
        _, size, image = _read_image(case, path.parent)
        instruction = case["instruction"][case["instructionLanguage"]]
        truth = html.escape(str(case["groundTruth"]))
        name = html.escape(case["name"])
        uri = html.escape(image.resolve().as_uri(), quote=True)
        items.append(
            f'<details><summary>{name} · {html.escape(instruction)}</summary>'
            f'<p>Expected {truth} · {size[0]} × {size[1]}</p>'
            f'<img loading="lazy" style="max-width:100%" src="{uri}" alt="{name}"></details>'
        )
    output.write_text(
        '<!doctype html><meta charset="utf-8"><title>Grounding testcases</title>'
        '<style>body{font:16px system-ui;margin:2rem}details{padding:.4rem 0}</style>'
        "<h1>Grounding testcases</h1>" + "".join(items),
        encoding="utf-8",
    )


async def benchmark_cli(argv: list[str]) -> int:
    if argv[:1] == ["score"]:
        return score_cli(argv[1:])
    parser = argparse.ArgumentParser(prog="pymidscene model benchmark-grounding")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "run", "viewer"):
        command = commands.add_parser(name)
        command.add_argument("--testcases", "--dataset", type=Path, required=True)
        command.add_argument("--names", nargs="+")
        if name != "prepare":
            command.add_argument("--output", type=Path, required=True)
        if name == "run":
            command.add_argument("--concurrency", type=int, default=1)
            command.add_argument("--deep-locate", action="store_true")
            command.add_argument("--input-price", type=float)
            command.add_argument("--output-price", type=float)
    for name in ("report", "merge"):
        command = commands.add_parser(name)
        command.add_argument("inputs", type=Path, nargs="+")
        command.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            from dotenv import load_dotenv

            load_dotenv(Path.cwd() / ".env")
            report = await run_benchmark(
                args.testcases, args.names, concurrency=args.concurrency, deep_locate=args.deep_locate,
                input_price=args.input_price, output_price=args.output_price,
            )
            args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        elif args.command in ("report", "merge"):
            reports = []
            for path in args.inputs:
                data = json.loads(path.read_text(encoding="utf-8"))
                reports.extend(data if isinstance(data, list) else [data])
            if args.command == "merge":
                indexed = {}
                for report in reports:
                    for row in report["cases"]:
                        name, digest = row["name"], row["testcaseSha256"]
                        if indexed.setdefault(name, digest) != digest:
                            raise ValueError(f"Conflicting testcase version: {name}")
                args.output.write_text(json.dumps(reports, indent=2, ensure_ascii=False), encoding="utf-8")
            else:
                _benchmark_report(reports, args.output)
        else:
            paths = _case_paths(args.testcases, args.names)
            if args.command == "viewer":
                _benchmark_viewer(paths, args.output)
            else:
                for path in paths:
                    case, _ = _read_case(path)
                    _read_image(case, path.parent)
                print(f"{len(paths)} testcases verified")
                return 0
        print(args.output)
        return 0
    except (KeyError, TypeError, ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


def score_cli(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="pymidscene benchmark-grounding score")
    parser.add_argument("--dataset", required=True, type=Path, help="official testcases directory")
    parser.add_argument(
        "--predictions", required=True, type=Path, help="JSON mapping case IDs to predictions"
    )
    args = parser.parse_args(argv)
    try:
        report = score_dataset(
            args.dataset, json.loads(args.predictions.read_text(encoding="utf-8"))
        )
    except (ValueError, KeyError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0
