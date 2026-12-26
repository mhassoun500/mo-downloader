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

        moving = await pg.evaluate("() => document.getElementById('logo').getAnimations({subtree: true}).length")
        rt.check("logo: the ribbon unfolds when the page opens", moving >= 4, str(moving))
        # from here on, remember every state that the logo goes through
        await pg.evaluate("""() => { const el = document.getElementById('logo'), on = el.querySelector('.lg-on');
          window.logoSeen = []; const note = () => logoSeen.push([el.className, on.style.clipPath]);
          new MutationObserver(note).observe(el, {attributes: true, subtree: true, attributeFilter: ['class', 'style']}); }""")
        want = (rt.REPO / "VERSION").read_text(encoding="utf-8").strip()
        rt.check("page: the version is in the title and beside the name", await pg.title() == f"MO Downloader {want}"
                 and await pg.inner_text("#ver") == want, await pg.title())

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

        await pg.wait_for_timeout(4500)
        seen = await pg.evaluate("() => logoSeen")
        fill = [100 - float(c.split("(")[1].split("%")[0]) for k, c in seen if "part" in k and "%" in c]
        up = sorted({round(x) for x in fill if 2 < x < 98})
        rt.check("logo: the letter fills with the real progress", len(up) >= 4, str(up)[:200])
        rt.check("logo: a check mark at the end, then whole and still", any("done" in k for k, _ in seen)
                 and await pg.get_attribute("#logo", "class") in ("lg", "lg open"), await pg.get_attribute("#logo", "class"))
        await pg.evaluate("() => { logoSeen.length = 0; }")
        # a failed one: replace its link
        bad = add("/files/missing.mp4")
        app.wait(bad)
        await pg.wait_for_timeout(1500)
        seen = await pg.evaluate("() => logoSeen")
        rt.check("logo: no check mark for a failed download", not any("done" in k for k, _ in seen), str(seen)[:200])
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

        # the conversion tools, started with the page's own button; and no button on the page may be dead
        import shutil
        film = home / "my film.mp4"
        shutil.copy(home.parent / "site" / "clip.mp4", film)
        await pg.click('[data-p="tools"]')
        spot = lambda: pg.evaluate("() => document.querySelector('#p-tools button.primary').getBoundingClientRect().top")  # noqa: E731
        y0 = await spot()
        await pg.fill("#tin", str(film))
        await pg.dispatch_event("#tin", "change")
        await pg.wait_for_timeout(1500)
        y1, info = await spot(), await pg.inner_text("#tinfo")
        rt.check("page: «start» doesn't move when the file's details appear", y0 == y1 and info.strip(), f"{y0} {y1} {info}")
        bad = []
        for op in ("compress", "resize", "preset", "audio"):
            await pg.fill("#tin", f'"{film}"' if op == "resize" else str(film))  # (pasted with quotes: Windows «Copy as path»)
            await pg.select_option("#top", op)
            old = {j["id"] for j in app.api("/api/jobs")["jobs"]}
            await pg.click("#p-tools button.primary")
            for _ in range(30):
                await pg.wait_for_timeout(200)
                new = [j for j in app.api("/api/jobs")["jobs"] if j["id"] not in old]
                if new:
                    break
            j = app.wait(new[0]["id"]) if new else {}
            if j.get("status") != "done":
                bad.append(f"{op}: {await pg.inner_text('#tmsg')} · {j.get('status')} {j.get('stage')} {j.get('error')}")
        rt.check("page: the «start» button of the conversion tools works", not bad, " | ".join(bad))
        await pg.fill("#tin", "my film.mp4")
        await pg.click("#p-tools button.primary")
        await pg.wait_for_timeout(1500)
        rt.check("page: a bare file name is explained", "المسار الكامل" in await pg.inner_text("#tmsg"), await pg.inner_text("#tmsg"))
        dead = await pg.evaluate("() => [...document.querySelectorAll('button[id]')].filter(b => !b.onclick).map(b => b.id)")
        rt.check("page: every button does something", not dead, str(dead))
        await pg.click('[data-p="sites"]')
        await pg.fill("#turl", SITE + "/files/clip.mp4")
        await pg.click("#tgo")
        await pg.wait_for_selector("#tres:not(.hidden):not(.loading)", timeout=60000)
        rt.check("page: «test this link» still works", bool((await pg.inner_text("#tres")).strip()), "")

        await pg.click('[data-p="dl"]')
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
