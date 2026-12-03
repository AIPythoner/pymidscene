import os
from pathlib import Path

import pytest
from playwright.async_api import async_playwright

from pymidscene.test.cli import run_cli


@pytest.mark.asyncio
async def test_offline_overview_opens_case_and_step(tmp_path):
    fixture = Path(__file__).with_name("native-test")
    rc = await run_cli([str(fixture / "flow.yaml"), "--config", str(fixture / "project.py"),
                        "--result-dir", str(tmp_path)])
    assert rc == 0
    report, = tmp_path.glob("*/report.html")
    async with async_playwright() as playwright:
        executable = os.getenv("MIDSCENE_TEST_CHROMIUM") or playwright.chromium.executable_path
        if not Path(executable).is_file():
            pytest.skip("requires Chromium for the offline UI check")
        browser = await playwright.chromium.launch(executable_path=executable)
        try:
            page = await browser.new_page(offline=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            await page.goto(report.as_uri())
            await page.get_by_text("flow.yaml", exact=False).first.click(timeout=5000)
            await page.get_by_text("First case", exact=True).first.click()
            assert "runner-page=case" in page.url
            assert "counter.check" in await page.locator("body").inner_text()
            assert not errors
        finally:
            await browser.close()
