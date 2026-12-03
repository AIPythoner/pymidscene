"""Collect Midscene Test YAML documents when pytest receives --midscene-config."""

import asyncio
from pathlib import Path

import pytest
import yaml

from .cli import _read_project
from .runner import run_document


def pytest_addoption(parser):
    parser.addoption(
        "--midscene-config", type=Path, help="Python config for Midscene Test YAML documents"
    )


def pytest_collect_file(file_path, parent):
    config = parent.config.getoption("--midscene-config")
    if config is None or file_path.suffix not in (".yaml", ".yml"):
        return None
    try:
        parsed = yaml.safe_load(file_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        if parent.session.isinitpath(file_path):
            raise
        return None
    if not isinstance(parsed, dict) or "cases" not in parsed:
        return None
    return MidsceneFile.from_parent(parent, path=file_path, project_path=config)


class MidsceneFile(pytest.File):
    def __init__(self, *, project_path, **kwargs):
        super().__init__(**kwargs)
        self.project_path = project_path

    def collect(self):
        yield MidsceneItem.from_parent(self, name=self.path.stem)


class MidsceneItem(pytest.Item):
    def runtest(self):
        project = _read_project(self.parent.project_path)
        report = asyncio.run(run_document(self.path, project))
        if report["status"] != "success":
            fragments = [report.get("beforeAll", []), report.get("afterAll", [])]
            for case in report.get("cases", []):
                if case["status"] == "failed":
                    for attempt in case["attempts"][-1:]:
                        fragments.extend(
                            attempt.get(phase, []) for phase in ("beforeEach", "steps", "afterEach")
                        )
            descriptions = [
                f"{step['node']}: {step['error']['message']}"
                for fragment in fragments
                for step in fragment
                if step.get("error")
            ]
            pytest.fail(
                "\n".join(descriptions) or f"Midscene Test {report['status']}", pytrace=False
            )

    def reportinfo(self):
        return self.path, 0, f"Midscene Test {self.name}"
