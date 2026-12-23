"""Screenshots for the extension stores (1280x800) and a 440x280 tile, taken from the real extension and app.

    python build-kit/store_screenshots.py      (needs ffmpeg and playwright's chromium)
"""
import asyncio
import io
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "store"
EXT = ROOT / "browser-extension"
sys.path.insert(0, str(ROOT / "tests"))
import run_tests as rt  # noqa: E402

BG = (14, 59, 46)


def font(size, bold=False):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


async def shots(tmp, app_base):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            tempfile.mkdtemp(), headless=True, channel="chromium", viewport={"width": 1280, "height": 800},
            args=[f"--disable-extensions-except={EXT}", f"--load-extension={EXT}"])
        sw = ctx.service_workers[0] if ctx.service_workers else await ctx.wait_for_event("serviceworker", timeout=20000)
        eid = sw.url.split("/")[2]
        pg = await ctx.new_page()
        await pg.goto(rt.SITE + "/pages/demo.html")
        await pg.wait_for_timeout(1500)
        await pg.mouse.move(640, 380)
        await pg.wait_for_timeout(500)
        box = await pg.evaluate("() => { const v = document.querySelector('video').getBoundingClientRect(); return [v.left, v.top]; }")
        await pg.mouse.move(box[0] + 32, box[1] + 32)
        await pg.mouse.click(box[0] + 32, box[1] + 32)
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=str(OUT / "screenshot-1-button.png"))
        pop = await ctx.new_page()
        await pop.set_viewport_size({"width": 360, "height": 640})
        await pop.goto(f"chrome-extension://{eid}/popup.html")
        await pop.wait_for_timeout(800)
        await pop.evaluate("async () => { tab = (await chrome.tabs.query({url: '" + rt.SITE + "/pages/demo.html'}))[0]; await refreshStatus(); await refreshMedia(); }")
        await pop.wait_for_timeout(800)
        popup_png = await pop.screenshot()
        await pop.close()
        await pg.bring_to_front()
        await pg.screenshot(path=str(tmp / "page.png"))
        ap = await ctx.new_page()
        await ap.set_viewport_size({"width": 1280, "height": 800})
        await ap.goto(app_base + "/")
        await ap.wait_for_timeout(1500)
        await ap.fill("#url", rt.SITE + "/files/clip.mp4")
        await ap.click("#analyze")
        await ap.wait_for_timeout(4000)
        await ap.evaluate("() => { for (const i of document.querySelectorAll('input.ltr')) if (/tmp|home/.test(i.value))"
                          " i.value = 'C:\\\\Users\\\\You\\\\Downloads\\\\MO Downloader';"
                          " document.querySelectorAll('.pill.warn').forEach(e => e.remove()); }")
        await ap.screenshot(path=str(OUT / "screenshot-3-app.png"))
        await ctx.close()
    page = Image.open(tmp / "page.png").convert("RGB")
    page = Image.eval(page, lambda v: int(v * 0.55))
    pop_img = Image.open(io.BytesIO(popup_png)).convert("RGB")
    page.paste(pop_img, (1280 - 360 - 40, 80))
    ImageDraw.Draw(page).rectangle([1280 - 400 - 1, 79, 1280 - 40, 80 + 640], outline=(255, 255, 255), width=2)
    page.save(OUT / "screenshot-2-popup.png")


def tile():
    im = Image.new("RGB", (440, 280), BG)
    logo = Image.open(ROOT / "src" / "logo128.png").convert("RGBA").resize((120, 120), Image.LANCZOS)
    im.paste(logo, (160, 40), logo)
    d = ImageDraw.Draw(im)
    t = "MO Downloader"
    w = d.textlength(t, font=font(30, True))
    d.text(((440 - w) / 2, 180), t, fill=(255, 255, 255), font=font(30, True))
    s = "Video, audio and images in one click"
    w = d.textlength(s, font=font(16))
    d.text(((440 - w) / 2, 225), s, fill=(255, 201, 77), font=font(16))
    im.save(OUT / "promo-tile-440x280.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    site, home = tmp / "site", tmp / "home"
    site.mkdir()
    home.mkdir()
    rt.make_media(site)
    (site / "pages").mkdir()
    (site / "pages" / "demo.html").write_text(
        '<html><head><meta charset="utf-8"><title>Travel video</title></head><body style="margin:0;font-family:sans-serif;'
        'background:#f6f3ec"><div style="padding:24px 60px"><h2 style="margin:0 0 16px">A day by the sea</h2>'
        '<video src="/files/clip.mp4" width="860" height="484" controls style="background:#000"></video>'
        '<p style="color:#555">Hover a video: the MO Downloader logo appears — press it and choose a quality.</p>'
        '<video src="/files/master.m3u8" width="0" height="0" muted autoplay></video>'
        '<script>fetch("/files/master.m3u8")</script></div></body></html>', encoding="utf-8")
    srv = subprocess.Popen([sys.executable, str(ROOT / "tests" / "testsite.py"), str(site), str(rt.SITE_PORT)])
    rt.wait_url(rt.SITE + "/files/clip.mp4")
    rt.APP_PORT = 8768
    app = rt.App(home)
    try:
        asyncio.run(shots(tmp, app.base))
        tile()
    finally:
        app.stop()
        srv.terminate()
    for f in sorted(OUT.glob("*.png")):
        print(f.name, Image.open(f).size)


if __name__ == "__main__":
    main()
