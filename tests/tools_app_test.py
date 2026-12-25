#!/usr/bin/env python3
"""The conversion tools inside the real, installed app (Windows / macOS runners): every operation on several kinds of
files with the app's own ffmpeg, and the «choose a file» button — its window is really opened and a file is chosen.

    python tests/tools_app_test.py "<MO Downloader.exe | MO Downloader.app>" [folder for screenshots]
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import imageio_ffmpeg

WIN = sys.platform == "win32"
APP = Path(sys.argv[1]).resolve()
SHOTS = Path(sys.argv[2]) if len(sys.argv) > 2 else None
O = urllib.request.build_opener(urllib.request.ProxyHandler({}))
RESULTS = []
FF = imageio_ffmpeg.get_ffmpeg_exe()


def check(name, ok, info=""):
    RESULTS.append(bool(ok))
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  — {info}" if info else ""), flush=True)


def ping():
    for p in range(8765, 8775):
        try:
            if json.loads(O.open(f"http://127.0.0.1:{p}/api/ping", timeout=1).read()).get("app") == "MO Downloader":
                return p
        except Exception:
            pass


def make(d):
    def ff(*a):
        subprocess.run([FF, "-loglevel", "error", "-y", *a], check=True)
    v = lambda s: ["-f", "lavfi", "-i", f"testsrc2=size={s}:rate=25:duration=3"]  # noqa: E731
    a = ["-f", "lavfi", "-i", "sine=duration=3"]
    ff(*v("1280x720"), *a, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(d / "normal.mp4"))
    ff(*v("640x360"), *a, "-c:v", "libx265", "-pix_fmt", "yuv420p10le", "-tag:v", "hvc1", "-c:a", "aac", str(d / "phone 10bit.mov"))
    ff(*v("640x360"), *a, "-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "8", "-c:a", "libopus", str(d / "web.webm"))
    ff(*v("640x360"), *a, "-c:v", "mpeg4", "-c:a", "libmp3lame", str(d / "old.avi"))
    ff("-i", str(d / "web.webm"), "-c", "copy", str(d / "film.mkv"))
    shutil.copy(d / "normal.mp4", d / "فيديو عربي (1) 100% & 'x'.mp4")


def shot(name):
    if not SHOTS:
        return
    SHOTS.mkdir(parents=True, exist_ok=True)
    f = str(SHOTS / f"{name}.png")
    if WIN:
        subprocess.run([sys.executable, "-c", f"from PIL import ImageGrab; ImageGrab.grab().save(r'{f}')"])
    else:
        subprocess.run(["screencapture", "-x", f])


def choose(path):
    """Type the path in the opened dialog and confirm, as a person would."""
    if WIN:
        ps = ("$w = New-Object -ComObject WScript.Shell; $ok = $false; foreach ($i in 1..20) { "
              "foreach ($t in 'Open','فتح') { if ($w.AppActivate($t)) { $ok = $true; break } }; if ($ok) { break }; Start-Sleep -m 500 }; "
              "Start-Sleep -m 700; $w.SendKeys('%n'); Start-Sleep -m 300; Set-Clipboard -Value $env:MO_PICK; $w.SendKeys('^v'); Start-Sleep -m 500; $w.SendKeys('{ENTER}'); \"dialog=$ok\"")
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                           env={**os.environ, "MO_PICK": str(path)})
    else:
        r = subprocess.run(["osascript", "-e", 'tell application "System Events"', "-e", "delay 1",
                            "-e", 'keystroke "g" using {command down, shift down}', "-e", "delay 1.5",
                            "-e", f'keystroke "{path}"', "-e", "delay 1", "-e", "key code 36", "-e", "delay 1.5",
                            "-e", "key code 36", "-e", "end tell"], capture_output=True, text=True)
    print("   ", (r.stdout + r.stderr).strip()[:300])


work = Path(tempfile.mkdtemp(prefix="mo-tools-")).resolve()
make(work)
subprocess.Popen([str(APP)] if WIN else ["open", "-n", str(APP)])
port = None
for _ in range(240):
    port = ping()
    if port:
        break
    time.sleep(0.5)
check("app running", port, str(port))
base = f"http://127.0.0.1:{port}"
TOK = re.search(r'const TOKEN = "([^"]+)"', O.open(base + "/").read().decode()).group(1)


def api(path, body=None, timeout=60):
    rq = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                                headers={"X-Token": TOK, "Content-Type": "application/json"})
    try:
        return json.loads(O.open(rq, timeout=timeout).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


OPS = [{"tool": "compress", "target_mb": 1}, {"tool": "resize", "height": 360}, {"tool": "preset", "preset": "mobile"},
       {"tool": "preset", "preset": "tv"}, {"tool": "edit"}, {"tool": "audio", "format": "mp3"}, {"tool": "audio", "format": "opus"}]
for op in OPS:
    bad = []
    for f in sorted(p for p in work.iterdir() if p.suffix in (".mp4", ".mov", ".webm", ".avi", ".mkv") and "(" not in p.name.replace("(1)", "")):
        r = api("/api/tool", {**op, "input": str(f)})
        if "id" not in r:
            if op["tool"] != "edit" or "جاهز" not in r.get("error", ""):
                bad.append(f"{f.name}: {r.get('error')}")
            continue
        for _ in range(360):
            j = next(x for x in api("/api/jobs")["jobs"] if x["id"] == r["id"])
            if j["status"] in ("done", "error"):
                break
            time.sleep(0.5)
        if j["status"] != "done" or not os.path.getsize(j["file"]):
            bad.append(f"{f.name}: {j['status']} {j.get('error')}")
    check("tool " + " ".join(map(str, op.values())), not bad, " | ".join(bad)[:900])

time.sleep(2)
got = {}
t = threading.Thread(target=lambda: got.update(api("/api/pick_file", {"initial": str(work)}, 60)), daemon=True)
t.start()
time.sleep(4)
opened = t.is_alive()
shot("file-dialog")
if opened:
    choose(work / "normal.mp4")
    t.join(20)
    shot("after-choosing")
check("«choose a file» opens its window", opened, str(got)[:300])
check("…and returns the chosen file", got.get("path") and Path(got["path"]).name == "normal.mp4", str(got)[:300])
log = Path.home() / ".media_downloader" / "log.txt"
if not all(RESULTS) and log.exists():
    print("---- log\n" + log.read_text(errors="replace")[-3000:])
try:
    api("/api/shutdown", {})
except Exception:
    pass
print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
os._exit(0 if all(RESULTS) else 1)
