#!/usr/bin/env python3
"""The app's own page in a real browser (Chromium): choosing list items, dragging the queue into another order,
search and sort, rename, replaced link, the file card — and that the English interface has no Arabic left in them.

    python tests/ui_test.py [folder for screenshots]
"""
import asyncio
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_tests as rt  # noqa: E402

SITE = rt.SITE
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ARABIC = """(sel) => { const out = []; for (const root of document.querySelectorAll(sel)) {
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let n;
  while ((n = w.nextNode())) { const e = n.parentElement; if (!e || e.closest('.hidden, [translate=no], .t, .ltr')) continue;
    if (/[\\u0600-\\u06FF]/.test(n.nodeValue)) out.push(n.nodeValue.trim()); }
  for (const e of root.querySelectorAll('[title],[placeholder]')) for (const a of ['title', 'placeholder'])
    if (!e.closest('.hidden, .t') && /[\\u0600-\\u06FF]/.test(e.getAttribute(a) || '')) out.push(a + '=' + e.getAttribute(a)); }
  return out; }"""


async def drive(app, home):
    from playwright.async_api import async_playwright
    errors = []

    async def shot(pg, name):
        if SHOTS:
            SHOTS.mkdir(parents=True, exist_ok=True)
            await pg.screenshot(path=str(SHOTS / f"{name}.png"), full_page=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1200, "height": 900})
        pg.on("pageerror", lambda e: errors.append(str(e)))
        await pg.goto(app.base + "/")

        # a list: untick two of four
        await pg.fill("#url", SITE + "/list/four.html")
        await pg.check("#playlist")
        await pg.click("#analyze")
        await pg.wait_for_selector("#plist input")
        boxes = pg.locator("#plist input")
        await boxes.nth(1).uncheck()
        await boxes.nth(2).uncheck()
        text = await pg.inner_text("#plcount")
        rt.check("page: the list says how many are chosen", "2 / 4" in text, text)
        await pg.fill("#plq", "(4)")
        visible = await pg.locator("#plist > div:visible").count()
        await pg.fill("#plq", "")
        rt.check("page: search inside the list", visible == 1, str(visible))
        await shot(pg, "1-list")
        app.api("/api/settings", {"max_parallel": 1})
        await pg.click("#pldownload")
        for _ in range(80):
            jobs = app.api("/api/jobs")["jobs"]
            if jobs and jobs[0]["status"] == "done":
                break
            time.sleep(0.25)
        rt.check("page: only the ticked items came", jobs[0].get("done_count") == 2, str(jobs[0].get("done_count")))
        await pg.click("#plnone")
        rt.check("page: nothing ticked → no download button", await pg.is_disabled("#pldownload"), "")

        # the queue: drag the last waiting one above the first waiting one
        def add(f):
            return app.api("/api/download", {"url": SITE + f, "mode": "preset", "preset": "best", "title": f.split("/")[-1]})["id"]
        first = add("/slow/big.mp4")
        ids = [add(f"/slow/clip{i}.mp4") for i in (4, 5, 6)]
        await pg.wait_for_selector(".grip")
        await pg.wait_for_timeout(1200)
        rows = pg.locator("#jobs .item[draggable=true]")
        rt.check("page: waiting downloads can be dragged", await rows.count() == 3, str(await rows.count()))
        await shot(pg, "2-queue")
        await rows.nth(2).drag_to(rows.nth(0), target_position={"x": 300, "y": 5})
        await pg.wait_for_timeout(900)
        order = [j["id"] for j in app.api("/api/jobs")["jobs"] if j["id"] in ids]
        rt.check("page: dragging changes the order", order == [ids[2], ids[0], ids[1]], str(order == [ids[2], ids[0], ids[1]]))
        await pg.fill("#jq", "clip5")
        n = await pg.locator("#jobs .item").count()
        await pg.fill("#jq", "")
        await pg.select_option("#jstate", "done")
        d = await pg.locator("#jobs .item").count()
        await pg.select_option("#jstate", "")
        rt.check("page: search and filter in the downloads", n == 1 and d >= 1, f"{n} · {d}")

        # rename the running one from the page
        item = pg.locator("#jobs .item").first
        await item.get_by_text("إعادة تسمية…").click()
        await pg.fill("#askI", "from the page")
        await shot(pg, "3-rename")
        await pg.click("#askYes")
        await pg.wait_for_selector("#ask", state="hidden")
        j = app.wait(first)
        rt.check("page: rename while downloading", Path(j.get("file") or "x").name == "from the page.mp4", str(j.get("file")))
        for i in ids:
            app.wait(i)

        # a failed one: replace its link
        bad = add("/files/missing.mp4")
        app.wait(bad)
        await pg.wait_for_timeout(1500)
        await pg.get_by_text("استبدال الرابط…").first.click()
        await pg.fill("#askI", SITE + "/files/clip7.mp4")
        await pg.click("#askYes")
        await pg.wait_for_selector("#ask", state="hidden")
        j = app.wait(bad)
        rt.check("page: replace a failed link", j["status"] == "done" and bool(j.get("file")) and not j.get("gallery"), str(j)[:200])

        # a shared file that isn't a video
        await pg.fill("#url", "https://drive.google.com/file/d/ZIPFILE0000000000000000001/view")
        await pg.click("#analyze")
        await pg.wait_for_selector("#fileresult:not(.hidden)")
        await shot(pg, "4-file")
        await pg.click("#fgo")
        await pg.wait_for_timeout(2500)
        rt.check("page: a Drive file is downloaded", (home / "Downloads" / "MO Downloader" / "notes.zip").exists(), "")
        await pg.check("#jsleep")
        await pg.wait_for_timeout(500)
        rt.check("page: «sleep when done» is set", app.api("/api/jobs")["when_done"] == "sleep", "")
        await pg.wait_for_timeout(1500)
        await pg.uncheck("#jsleep")

        # the same parts in English
        app.api("/api/settings", {"lang": "en"})
        await pg.goto(app.base + "/")
        await pg.fill("#url", SITE + "/list/four.html")
        await pg.check("#playlist")
        await pg.click("#analyze")
        await pg.wait_for_selector("#plist input")
        await pg.locator("#plist input").first.uncheck()
        add("/slow/big.mp4"), add("/slow/clip4.mp4"), add("/slow/clip5.mp4")
        await pg.wait_for_selector(".grip")
        await pg.wait_for_timeout(1000)
        left = await pg.evaluate(ARABIC, "#plresult, #jtools, #jobs")
        await pg.locator("#jobs .item").first.get_by_text("Rename…").click()
        left += await pg.evaluate(ARABIC, "#ask")
        await shot(pg, "5-english")
        rt.check("page in English: no Arabic left in the new parts", not left, str(sorted(set(left)))[:400])
        rt.check("page: no script errors", not errors, str(errors)[:300])
        await b.close()


def main():
    tmp = Path(tempfile.mkdtemp(prefix="mo-ui-"))
    home = tmp / "home"
    home.mkdir()
    (tmp / "site").mkdir()
    rt.make_media(tmp / "site")
    site = subprocess.Popen([sys.executable, str(rt.REPO / "tests" / "testsite.py"), str(tmp / "site"), str(rt.SITE_PORT)])
    rt.wait_url(SITE + "/files/clip.mp4")
    app = rt.App(home, {"MO_DRIVE_DL": SITE + "/gdrive/download", "MO_SLEEP_FILE": str(tmp / "slept"), "MO_SLEEP_DELAY": "600"})
    try:
        asyncio.run(drive(app, home))
    finally:
        app.stop()
        site.terminate()
    bad = [r for r in rt.RESULTS if not r[1]]
    print(f"\n{len(rt.RESULTS) - len(bad)}/{len(rt.RESULTS)} passed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
