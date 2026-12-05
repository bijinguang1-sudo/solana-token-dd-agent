"""Capture UI screenshots with Playwright (system Chromium).

The browser build blocks direct loopback navigation, so requests are
intercepted and proxied to the app server from Python.
"""
import asyncio
import urllib.request
from pathlib import Path

from playwright.async_api import async_playwright

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "screenshots"
URL = "http://demo.test:8000"
ORIGIN = "http://127.0.0.1:8000"

CHROME_ARGS = [
    "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
    "--hatch-webgl-allowed-domains-file=/tmp/webgl-policy.txt",
    "--hatch-webgl-allowed-domains-sha256=8097045f0459c96c4cdc76e3a1af4e0f43f640b4b59c43d6db35e3641c0264c6",
]


async def proxy(route):
    req = route.request
    url = req.url.replace("demo.test:8000", "127.0.0.1:8000")
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            body = resp.read()
            await route.fulfill(status=resp.status, body=body,
                                headers={"content-type": resp.headers.get("content-type", "text/html")})
    except Exception as e:
        await route.fulfill(status=502, body=str(e).encode())


async def main():
    OUT.mkdir(exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            executable_path="/opt/meta-chromium/chrome",
            args=CHROME_ARGS,
        )
        page = await browser.new_page(viewport={"width": 1280, "height": 860})
        await page.route("**://demo.test:8000/**", proxy)
        await page.goto(URL, wait_until="networkidle")
        await page.wait_for_timeout(600)
        await page.screenshot(path=str(OUT / "01-home.png"))

        await page.click('.chip[data-token="BONK"]')
        await page.wait_for_selector("#v-name:not(:empty)", timeout=15000)
        await page.wait_for_timeout(900)
        await page.evaluate("window.scrollTo(0, 0)")
        await page.screenshot(path=str(OUT / "02-report-bonk.png"))

        await page.click('.chip[data-token="JUP"]')
        await page.wait_for_function(
            "document.getElementById('v-name').textContent.includes('Jupiter')", timeout=15000
        )
        await page.wait_for_timeout(700)
        await page.evaluate("document.querySelector('.flag.risk').scrollIntoView({block:'center'})")
        await page.wait_for_timeout(500)
        await page.screenshot(path=str(OUT / "03-flags-rubric.png"))

        await page.evaluate("document.getElementById('sources').scrollIntoView({block:'center'})")
        await page.wait_for_timeout(500)
        await page.screenshot(path=str(OUT / "04-sources.png"))
        await browser.close()
    print("screenshots written to", OUT)


if __name__ == "__main__":
    asyncio.run(main())
