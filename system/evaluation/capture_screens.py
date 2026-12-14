"""Capture screenshots of the web app for the report (optional, needs Playwright).

    python -m app.web --port 8765 &
    CHROME=/usr/bin/google-chrome python evaluation/capture_screens.py
"""
import asyncio
import os
from pathlib import Path

from playwright.async_api import async_playwright

OUT = Path(__file__).resolve().parent / "results"
URL = os.environ.get("URL", "http://127.0.0.1:8765/")


async def main():
    async with async_playwright() as p:
        kw = {"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}
        browser = await p.chromium.launch(args=["--no-sandbox"], **kw)
        page = await browser.new_page(viewport={"width": 1500, "height": 1300})
        await page.goto(URL)
        await page.wait_for_selector("#svg svg")
        await page.screenshot(path=str(OUT / "ui_baseline.png"))
        await page.check("#species-checks input[value=wolf]")
        await page.click("#run-remove")
        await page.wait_for_selector("#out .grid")
        await page.screenshot(path=str(OUT / "ui_remove_wolf.png"))
        await page.click(".tab[data-p=p2]")
        await page.select_option("#eater", "wolf")
        await page.select_option("#eaten", "aspen")
        await page.click("#run-assert")
        await page.wait_for_selector("#out .banner")
        await page.screenshot(path=str(OUT / "ui_reject_link.png"))
        await browser.close()


asyncio.run(main())
