"""Regression tests for custom report filename and MIDSCENE_REPORT_FILE_NAME (issue #2)."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from pymidscene.core.agent.agent import Agent
from pymidscene.core.dump import SessionRecorder
from pymidscene.web_integration.playwright.agent import PlaywrightAgent


def _make_agent(tmp_path: Path, report_file_name: str | None = None) -> Agent:
    interface = MagicMock()
    interface.interface_type = "playwright"
    return Agent(
        interface=interface,
        model_config={"MIDSCENE_MODEL_API_KEY": "test-key", "MIDSCENE_MODEL_NAME": "gpt-4o"},
        enable_recording=True,
        report_dir=str(tmp_path),
        report_file_name=report_file_name,
    )


def test_session_recorder_finish_accepts_filename(tmp_path: Path):
    recorder = SessionRecorder(driver_type="playwright", base_dir=str(tmp_path))
    report_path = recorder.finish("custom_login_report")
    assert report_path is not None
    p = Path(report_path)
    assert p.exists()
    assert p.name == "custom_login_report.html"


def test_agent_finish_and_save_report_accept_filename(tmp_path: Path):
    agent = _make_agent(tmp_path)
    manual_path = agent.save_report("manual_snapshot.html")
    assert manual_path is not None
    assert Path(manual_path).name == "manual_snapshot.html"
    assert Path(manual_path).exists()

    final_path = agent.finish("final_report")
    assert final_path is not None
    assert Path(final_path).name == "final_report.html"
    assert Path(final_path).exists()


def test_playwright_agent_forwards_report_filename(tmp_path: Path):
    pw_agent = PlaywrightAgent(
        page=MagicMock(),
        model_config={"MIDSCENE_MODEL_API_KEY": "test-key", "MIDSCENE_MODEL_NAME": "gpt-4o"},
        enable_recording=True,
        report_dir=str(tmp_path),
        report_file_name="pw_init_name",
    )
    snap = pw_agent.save_report("pw_manual")
    assert snap is not None
    assert Path(snap).name == "pw_manual.html"

    final = pw_agent.finish()
    assert final is not None
    assert Path(final).name == "pw_init_name.html"


def test_report_filename_from_env_and_init_priority(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("MIDSCENE_REPORT_FILE_NAME", "env_global_report")

    # 1. Global env var used when neither init nor finish specifies a filename
    agent_env = _make_agent(tmp_path / "env_only")
    p_env = agent_env.finish()
    assert p_env is not None
    assert Path(p_env).name == "env_global_report.html"
    assert Path(p_env).exists()

    # 2. Init report_file_name overrides global env var
    agent_init = _make_agent(tmp_path / "init_override", report_file_name="init_report.html")
    p_init = agent_init.finish()
    assert p_init is not None
    assert Path(p_init).name == "init_report.html"

    # 3. Explicit finish(filename=...) overrides both init and env var
    agent_explicit = _make_agent(
        tmp_path / "explicit_override", report_file_name="init_report.html"
    )
    p_exp = agent_explicit.finish("explicit_report")
    assert p_exp is not None
    assert Path(p_exp).name == "explicit_report.html"
