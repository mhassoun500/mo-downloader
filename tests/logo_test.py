#!/usr/bin/env python3
"""The moving logo (app page and extension window) looks right in Chromium, Firefox and WebKit (the engine of the Mac
app's window and of Safari): half full at 50 %, a check mark at the end, whole again afterwards.

    python tests/logo_test.py [folder for pictures]
"""
import asyncio
import io
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else None
RESULTS = []


def look(png):
    """Bright (white or gold) pixels of the letter: share in its upper half, in its lower half, and in the left leg."""
    im = Image.open(io.BytesIO(png)).convert("RGB").resize((256, 256))
    lit = lambda x, y: im.getpixel((x, y))[0] > 215  # noqa: E731  (the dimmed letter and the green stay far below)
    area = lambda x0, x1, y0, y1: sum(lit(x, y) for x in range(x0, x1) for y in range(y0, y1)) / ((x1 - x0) * (y1 - y0))  # noqa: E731
    return round(area(54, 202, 76, 124), 2), round(area(54, 202, 136, 184), 2), round(area(58, 84, 150, 184), 2)


async def one(p, name, kind):
    src = (ROOT / ("src/page.html" if kind == "page" else "browser-extension/popup.html")).read_text(encoding="utf-8")
    js = (ROOT / ("src/page.html" if kind == "page" else "browser-extension/popup.js")).read_text(encoding="utf-8")
    style = re.search(r"<style>(.*?)</style>", src, re.S).group(1)
    logo = re.search(r'<span class="lg open" id="logo">.*?</svg></span>', src, re.S).group(0)
    fn = re.search(r"function logoState\(.*?\n}\n", js, re.S).group(0)
    b = await getattr(p, name).launch()
    pg = await b.new_page(viewport={"width": 300, "height": 300})
    await pg.set_content(f"<style>{style} #logo{{width:256px!important;height:256px!important}}</style>{logo}<script>{fn}</script>")
    shot, seen = pg.locator("#logo"), {}

    async def take(what, call=None, wait=1300):
        if call:
            await pg.evaluate(f"() => logoState(document.getElementById('logo'), {call})")
        await pg.wait_for_timeout(wait)
        png = await shot.screenshot()
        seen[what] = look(png)
        if OUT:
            OUT.mkdir(parents=True, exist_ok=True)
            (OUT / f"{name}-{kind}-{what}.png").write_bytes(png)
    await take("opened", wait=1900)
    await take("half", "50")
    await take("done", "null, true")
    await take("after", wait=2600)
    await b.close()
    whole, half, done = seen["opened"], seen["half"], seen["done"]
    ok = (whole[0] > .5 and whole[2] > .9 and half[0] < .05 and half[1] > .3 and half[2] > .9
          and done[2] < .05 and done[0] > .1 and seen["after"] == whole)
    RESULTS.append(ok)
    print(("  PASS  " if ok else "  FAIL  ") + f"{name}: {kind}  — {seen}", flush=True)


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        for name in ("chromium", "firefox", "webkit"):
            for kind in ("page", "popup"):
                try:
                    await one(p, name, kind)
                except Exception as e:  # noqa: BLE001
                    RESULTS.append(False)
                    print(f"  FAIL  {name}: {kind}  — {str(e)[:300]}")

asyncio.run(main())
print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
sys.exit(0 if all(RESULTS) else 1)
