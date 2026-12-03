from pathlib import Path
import os

import pytest

from pymidscene.test import Node, TestProject as Project, js_nodes, run_document

FIXTURE = Path(__file__).with_name("native-test")


def assert_case_counts(report):
    assert report["status"] == "success", report
    assert [case["status"] for case in report["cases"]] == ["success", "success"]
    assert [
        case["attempts"][0]["steps"][0]["output"]["data"]["value"] for case in report["cases"]
    ] == [3, 6]
    assert report["afterAll"][-1]["output"]["data"]["value"] == 7


@pytest.mark.asyncio
async def test_python_native_nodes():
    count = 0

    async def add(params, resource):
        nonlocal count
        count += params["value"]
        return {"data": count}

    async def check(params, resource):
        assert str(count) == params["expected"]
        return {"data": count}

    project = Project(
        {"counter.add": Node(add), "counter.check": Node(check, "expected")}, {"step": 2}
    )
    assert_case_counts(await run_document(FIXTURE / "flow.yaml", project))


@pytest.mark.asyncio
async def test_js_nodes_execute_in_python_runner():
    if not os.getenv("MIDSCENE_UPSTREAM_ROOT"):
        pytest.skip("requires @midscene/test@1.19.0")
    async with js_nodes(FIXTURE / "nodes.cjs") as nodes:
        assert_case_counts(await run_document(FIXTURE / "flow.yaml", Project(nodes, {"step": 2})))


@pytest.mark.asyncio
async def test_retry_keeps_failed_attempt_and_runs_cleanup(tmp_path):
    path = tmp_path / "retry.yaml"
    path.write_text("cases:\n  - name: retry\n    steps:\n      - example: {}\nafterEach:\n  - clean: {}\n")
    calls = []
    async def example(params, resource):
        calls.append("step")
        if calls.count("step") == 1:
            raise ValueError("first attempt")
    async def clean(params, resource):
        calls.append("clean")
    report = await run_document(path, Project({"example": Node(example), "clean": Node(clean)}, retries=1))
    assert report["status"] == "success"
    attempts = report["cases"][0]["attempts"]
    assert [a["status"] for a in attempts] == ["failed", "success"]
    assert attempts[0]["steps"][0]["error"]["message"] == "first attempt"
    assert calls == ["step", "clean", "step", "clean"]
