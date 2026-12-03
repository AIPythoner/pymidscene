"""View, merge, and publish local artifacts from a Midscene Test run."""

import argparse
import json
import sys
import uuid
import webbrowser
from pathlib import Path

from .badge import badge, serve_badges
from .report import write_report_dump
from .runner import timestamp


def _read_report(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if (
        not isinstance(data, dict)
        or data.get("kind") != "test-runner"
        or data.get("schemaVersion") != 1
    ):
        raise ValueError(f"Expected a version 1 Test run report at {path}")
    return data


def _merge_reports(paths: list[Path], output: Path) -> None:
    reports = [_read_report(path) for path in paths]
    combined = {
        "kind": "test-runner",
        "schemaVersion": 1,
        "runId": uuid.uuid4().hex,
        "status": "failed"
        if any(report["status"] == "failed" for report in reports)
        else "success",
        "startedAt": min(report["startedAt"] for report in reports),
        "endedAt": timestamp(),
        "durationMs": sum(report["durationMs"] for report in reports),
        "projects": [
            {**project, "projectId": f"{report['runId']}-{index}"}
            for report in reports
            for index, project in enumerate(report["projects"])
        ],
        "summary": {},
        "metrics": {"collection": {"status": "unknown", "reasons": ["Merged standalone reports."]}},
    }
    for report in reports:
        for name, count in report["summary"].items():
            combined["summary"][name] = combined["summary"].get(name, 0) + count
    write_report_dump(output, combined)


async def run_cli(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="pymidscene report")
    commands = parser.add_subparsers(dest="command", required=True)
    view = commands.add_parser("view")
    view.add_argument("path", type=Path)
    view.add_argument("--path-only", action="store_true")
    merge = commands.add_parser("merge")
    merge.add_argument("inputs", nargs="+", type=Path)
    merge.add_argument("--output", required=True, type=Path)
    render = commands.add_parser("badge")
    render.add_argument("report", type=Path)
    render.add_argument("--style", choices=("flat", "large", "card"), default="flat")
    render.add_argument("--theme", choices=("light", "dark"), default="light")
    render.add_argument("--output", type=Path)
    server = commands.add_parser("serve-badges")
    server.add_argument("--port", type=int, default=5810)
    args = parser.parse_args(argv)
    try:
        if args.command == "view":
            path = args.path / "report.html" if args.path.is_dir() else args.path
            path = path.resolve(strict=True)
            if path.suffix.lower() not in (".html", ".htm"):
                raise ValueError("Expected an HTML report")
            print(path)
            if not args.path_only and not webbrowser.open(path.as_uri()):
                raise RuntimeError("No web browser could be started")
        elif args.command == "merge":
            _merge_reports(args.inputs, args.output)
            print(args.output / "report.html")
        elif args.command == "badge":
            summary = _read_report(args.report)["summary"]
            svg, _ = badge(
                summary["passed"],
                summary["failed"],
                summary.get("notRun", 0),
                args.style,
                args.theme,
            )
            if args.output:
                args.output.write_text(svg, encoding="utf-8")
            else:
                print(svg)
        else:
            await serve_badges(args.port)
        return 0
    except (ImportError, OSError, KeyError, TypeError, ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
