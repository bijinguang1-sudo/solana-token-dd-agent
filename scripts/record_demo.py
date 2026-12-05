"""Record the ≤3-minute demo video (Playwright screen capture + captions).

Produces demo.webm next to this script's project root; convert to MP4 with:
  ffmpeg -i demo.webm -c:v libx264 -pix_fmt yuv420p -movflags +faststart demo.mp4
"""
import asyncio
import urllib.request
from pathlib import Path

from playwright.async_api import async_playwright

BASE = Path(__file__).resolve().parent.parent
URL = "http://demo.test:8000"
JUP_MINT = "JUPyiwrYJFskUPiHa7hkeR8VUtASFoSYbKedZNsDvCN"

CHROME_ARGS = [
    "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
    "--hatch-webgl-allowed-domains-file=/tmp/webgl-policy.txt",
    "--hatch-webgl-allowed-domains-sha256=8097045f0459c96c4cdc76e3a1af4e0f43f640b4b59c43d6db35e3641c0264c6",
]


async def proxy(route):
    url = route.request.url.replace("demo.test:8000", "127.0.0.1:8000")
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            await route.fulfill(status=resp.status, body=resp.read(),
                                headers={"content-type": resp.headers.get("content-type", "text/html")})
    except Exception as e:
        await route.fulfill(status=502, body=str(e).encode())


async def caption(page, text, hold_ms):
    await page.evaluate(f"window.__caption({text!r})")
    await page.wait_for_timeout(hold_ms)


async def scroll_to(page, selector, hold_ms):
    await page.evaluate(
        f"document.querySelector({selector!r}).scrollIntoView({{behavior:'smooth', block:'center'}})"
    )
    await page.wait_for_timeout(hold_ms)


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            executable_path="/opt/meta-chromium/chrome",
            args=CHROME_ARGS,
        )
        ctx = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=str(BASE),
            record_video_size={"width": 1280, "height": 720},
        )
        page = await ctx.new_page()
        await page.route("**://demo.test:8000/**", proxy)
        await page.goto(URL, wait_until="networkidle")
        await page.wait_for_timeout(800)

        await caption(page, "Solana Token Due-Diligence Agent", 3500)
        await caption(page, "Checking a new Solana token usually means ten tabs and a spreadsheet.", 4500)
        await caption(page, "This agent does it in one run — every figure sourced, nothing invented.", 4500)

        await caption(page, "Paste a mint address. We will check Jupiter (JUP).", 3000)
        await page.fill("#token-input", JUP_MINT)
        await page.wait_for_timeout(700)
        await page.click("#run-btn")
        await page.wait_for_selector("#v-name:not(:empty)", timeout=20000)
        await page.wait_for_timeout(1200)

        await caption(page, "One memo: verdict first — risk score 37, moderate risk.", 5000)
        await caption(page, "Snapshot and 30-day market behaviour from CoinGecko.", 4500)
        await scroll_to(page, "#spark", 3500)

        await caption(page, "Liquidity by pool, and who actually holds the supply.", 4500)
        await scroll_to(page, "#pools-table", 4000)

        await caption(page, "Security flags from Solana RPC: mint authority is still active.", 5000)
        await scroll_to(page, ".flag.risk", 4500)

        await caption(page, "The score is a transparent rubric — every point explained.", 4500)
        await scroll_to(page, "#rubric-table", 4000)

        await caption(page, "And every figure cites its source: endpoint plus fetch time.", 5000)
        await scroll_to(page, "#sources", 4500)

        await caption(page, "Contrast: BONK scores far lower — revoked authorities, deep liquidity.", 4000)
        await page.evaluate("window.scrollTo({top:0, behavior:'smooth'})")
        await page.wait_for_timeout(800)
        await page.click('.chip[data-token="BONK"]')
        await page.wait_for_function(
            "document.getElementById('v-name').textContent.includes('Bonk')", timeout=20000
        )
        await page.wait_for_timeout(1500)
        await caption(page, "Same checks, different token, different verdict.", 4500)

        await caption(page, "Runs offline on sample data, live with a CoinGecko key. Data by CoinGecko.", 5500)
        await caption(page, "Solana Token Due-Diligence Agent — built for the CoinGecko Long Tail hackathon.", 5000)
        await page.evaluate("window.__caption('')")
        await page.wait_for_timeout(600)

        video = page.video
        await ctx.close()
        await browser.close()
        path = await video.path()
        Path(path).rename(BASE / "demo.webm")
    print("video written:", BASE / "demo.webm")


if __name__ == "__main__":
    asyncio.run(main())
