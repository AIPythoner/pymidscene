import os
from pathlib import Path

import pytest
from playwright.async_api import async_playwright

from pymidscene.web_integration.playwright import PlaywrightAgent


@pytest.mark.asyncio
async def test_web_input_events_and_selection():
    async with async_playwright() as playwright:
        executable = os.getenv("MIDSCENE_TEST_CHROMIUM") or playwright.chromium.executable_path
        if not Path(executable).is_file():
            pytest.skip("requires installed Chromium or MIDSCENE_TEST_CHROMIUM")
        browser = await playwright.chromium.launch(executable_path=executable)
        try:
            page = await browser.new_page()
            await page.set_content('<input value="abcd" oninput="events.push(this.value)">')
            await page.evaluate("window.events = []")
            field = page.locator("input")
            await field.focus()
            agent = PlaywrightAgent(page, enable_recording=False, wait_for_navigation_timeout=0)
            await field.evaluate("el => el.setSelectionRange(2, 2)")
            await agent.ai_input("", "X", mode="typeOnly", input_strategy="bulk")
            assert await field.input_value() == "abXcd"
            await field.evaluate("el => el.setSelectionRange(1, 4)")
            await agent.ai_input("", "Y", mode="typeOnly", input_strategy="bulk")
            await agent.ai_input("", "new", mode="replace", input_strategy="bulk")
            assert await page.evaluate("events") == ["abXcd", "aYd", "new"]
            await agent.ai_input(
                "", "!", mode="typeOnly", input_strategy="sequential", keyboard_type_delay=0
            )
            assert await field.input_value() == "new!"
        finally:
            await browser.close()
