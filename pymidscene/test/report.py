import json
import uuid
from pathlib import Path

from ..core.report_template_resources import (
    load_report_template,
    materialize_report_template_static_assets,
)
from .runner import timestamp


def write_report(
    directory: Path, reports: list, name: str, retries: int, started_at: str, duration_ms: int
):
    documents = [r for r in reports if "documentId" in r]
    errors = [
        {"sourcePath": r["sourcePath"], "error": {"name": "Error", "message": r["error"]}}
        for r in reports
        if "error" in r
    ]
    cases = [case for doc in documents for case in doc["cases"]]
    status = "failed" if any(r["status"] == "failed" for r in reports) else "success"
    project = {
        "projectId": name,
        "name": name,
        "status": status,
        "retry": retries,
        "collectionErrors": errors,
        "documents": documents,
    }
    dump = {
        "schemaVersion": 1,
        "kind": "test-runner",
        "runId": uuid.uuid4().hex,
        "status": status,
        "startedAt": started_at,
        "endedAt": timestamp(),
        "durationMs": duration_ms,
        "projects": [project],
        "summary": {
            "total": len(cases),
            "passed": sum(c["status"] == "success" for c in cases),
            "failed": sum(c["status"] == "failed" for c in cases),
            "notRun": sum(c["status"] == "not-run" for c in cases),
            "filtered": 0,
            "collectionErrors": len(errors),
            "documentFailures": sum(d["status"] == "failed" for d in documents),
            "projectFailures": int(status == "failed"),
        },
        "metrics": {
            "modelCallCount": 0,
            "modelTimeMs": 0,
            "promptTokens": 0,
            "completionTokens": 0,
            "cachedInputTokens": 0,
            "totalTokens": 0,
            "collection": {
                "status": "unknown",
                "expectedExecutionCount": 0,
                "capturedExecutionCount": 0,
                "reasons": ["Custom node model usage is not collected."],
            },
        },
    }
    return write_report_dump(directory / dump["runId"], dump)


def write_report_dump(directory: Path, dump: dict) -> Path:
    directory.mkdir(parents=True, exist_ok=False)
    payload = json.dumps(dump, ensure_ascii=False, indent=2)
    (directory / "results.json").write_text(payload, encoding="utf-8")
    script = (
        '<script type="midscene_test_run_dump">' + payload.replace("<", "\\u003c") + "</script>"
    )
    html = load_report_template().html.replace("<head>", "<head>\n" + script, 1)
    materialize_report_template_static_assets(directory)
    (directory / "report.html").write_text(html, encoding="utf-8")
    return directory
