import argparse
import asyncio
import json
import runpy
import sys
import time
from pathlib import Path

from ..cli.platform import PLATFORMS, platform_agent
from .agent_nodes import agent_nodes
from .runner import TestProject, run_document, timestamp
from .report import write_report


def platform_project(platform: str, target: dict) -> TestProject:
    return TestProject(
        nodes=agent_nodes(platform),
        file_setup=lambda path: platform_agent(platform, target, name=path.stem),
    )


def _read_project(config: Path) -> TestProject:
    project = runpy.run_path(str(config)).get("project")
    if not isinstance(project, TestProject):
        raise ValueError("Python config must define project = TestProject(...)")
    return project


async def run_cli(argv):
    if argv[:1] == ["nodes"]:
        parser = argparse.ArgumentParser(prog="pymidscene test nodes")
        source = parser.add_mutually_exclusive_group(required=True)
        source.add_argument("--config", type=Path)
        source.add_argument("--platform", choices=(*PLATFORMS, "connect"))
        args = parser.parse_args(argv[1:])
        try:
            nodes = _read_project(args.config).nodes if args.config else agent_nodes(args.platform)
            print(json.dumps([
                {"name": name, "stringInputKey": node.string_input_key} for name, node in nodes.items()
            ], indent=2))
            return 0
        except (OSError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
    if argv[:1] == ["create"]:
        parser = argparse.ArgumentParser(prog="pymidscene test create")
        parser.add_argument("directory", type=Path)
        parser.add_argument("--platform", choices=(*PLATFORMS, "connect"), default="web")
        args = parser.parse_args(argv[1:])
        try:
            args.directory.mkdir(parents=True)
            target = {"url": "https://example.com"} if args.platform == "web" else {}
            (args.directory / "midscene.config.py").write_text(
                "from pymidscene.test.cli import platform_project\n\n"
                f"project = platform_project({args.platform!r}, {target!r})\n",
                encoding="utf-8",
            )
            (args.directory / "example.yaml").write_text(
                "cases:\n  - name: Check the screen\n    steps:\n      - aiAssert: The screen is visible\n",
                encoding="utf-8",
            )
            return 0
        except OSError as exc:
            print(str(exc), file=sys.stderr)
            return 1
    parser = argparse.ArgumentParser(prog="pymidscene test")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument(
        "--config",
        default=Path("midscene.config.py"),
        type=Path,
        help="Python module defining project = TestProject(...)",
    )
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--result-dir", type=Path)
    args = parser.parse_args(argv)
    if args.concurrency < 1:
        parser.error("--concurrency must be positive")
    try:
        project = _read_project(args.config)
        semaphore = asyncio.Semaphore(args.concurrency)

        async def run(path):
            async with semaphore:
                try:
                    return await run_document(path, project)
                except Exception as exc:
                    return {"sourcePath": str(path), "status": "failed", "error": str(exc)}

        started_at, started = timestamp(), time.monotonic()
        files = [
            file
            for path in args.files
            for file in (sorted(path.rglob("*.yaml")) + sorted(path.rglob("*.yml")) if path.is_dir() else [path])
        ]
        if not files:
            raise ValueError("No Test YAML documents were found")
        reports = await asyncio.gather(*(run(path) for path in dict.fromkeys(files)))
        payload = json.dumps(reports, indent=2, ensure_ascii=False)
        if args.result_dir:
            run_dir = write_report(
                args.result_dir,
                reports,
                args.config.stem,
                project.retries,
                started_at,
                round((time.monotonic() - started) * 1000),
            )
            print(f"Report: {run_dir / 'report.html'}", file=sys.stderr)
        print(payload)
        return int(any(report["status"] == "failed" for report in reports))
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
