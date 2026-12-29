"""Windows: what the extension's buttons open comes in front of the program in use (the browser, played here by
Notepad with a mouse click in it), not behind it.

    python tests/win_front_test.py "<path to MO Downloader.exe>"
"""
import ctypes
import json
import os
import subprocess
import sys
import time
import urllib.request
from ctypes import wintypes
from pathlib import Path

EXE = Path(sys.argv[1])
O = urllib.request.build_opener(urllib.request.ProxyHandler({}))
U = ctypes.windll.user32
U.GetForegroundWindow.restype = wintypes.HWND
RESULTS = []


def call(path, body=None):
    r = urllib.request.Request("http://127.0.0.1:8765/api/" + path, data=None if body is None else json.dumps(body).encode(),
                               headers={"X-MO-Ext": "1", "Content-Type": "application/json"})
    return json.loads(O.open(r, timeout=30).read())


def front():
    h = U.GetForegroundWindow()
    c, t = ctypes.create_unicode_buffer(200), ctypes.create_unicode_buffer(300)
    U.GetClassNameW(h, c, 200)
    U.GetWindowTextW(h, t, 300)
    return h, c.value, t.value


def wait(fn, secs):
    end = time.time() + secs
    while time.time() < end:
        try:
            v = fn()
        except Exception:  # noqa: BLE001
            v = None
        if v:
            return v
        time.sleep(.3)
    return None


def to_front(h):
    for _ in range(10):
        U.keybd_event(0xE8, 0, 0, 0)
        U.keybd_event(0xE8, 0, 2, 0)
        U.SetForegroundWindow(wintypes.HWND(h))
        time.sleep(.3)
        if front()[1] == "Notepad":
            return


def use_notepad():
    """A person working in another program: its window in front, and the last click was in it."""
    ps = subprocess.run(["powershell", "-NoProfile", "-Command", "(New-Object -ComObject Shell.Application).Windows() | %{ $_.Quit() };"
                         "Get-Process notepad -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    del ps
    subprocess.Popen(["notepad.exe"])
    h = wait(lambda: U.FindWindowW("Notepad", None), 20)
    time.sleep(2)
    to_front(h)
    r = wintypes.RECT()
    U.GetWindowRect(wintypes.HWND(h), ctypes.byref(r))
    U.SetCursorPos((r.left + r.right) // 2, (r.top + r.bottom) // 2)
    U.mouse_event(2, 0, 0, 0, 0)
    U.mouse_event(4, 0, 0, 0, 0)
    time.sleep(1)
    return front()


def check(name, ok, info=""):
    RESULTS.append(bool(ok))
    print(("  PASS  " if ok else "  FAIL  ") + name + f"  — {info}", flush=True)


sys.stdout.reconfigure(encoding="utf-8")
if not wait(lambda: call("ping"), 2):
    subprocess.Popen([str(EXE)], env={**os.environ})
wait(lambda: call("ping"), 120)
time.sleep(8)
for again in ("", " (again, its window already open behind)"):
    if not again:
        was = use_notepad()
    else:
        to_front(U.FindWindowW("Notepad", None))
        time.sleep(1)
        was = front()
    r = call("ext/open_folder", {})
    ok = wait(lambda: front()[1] == "CabinetWClass", 8)
    check("the downloads folder comes to the front" + again, was[1] == "Notepad" and ok, f"before {was[1:]} · {r} · now {front()[1:]}")
was = use_notepad()
r = call("ext/show", {})
ok = wait(lambda: front()[2].startswith("MO Downloader") and front()[1] != "CabinetWClass", 8)
check("the app's window comes to the front", was[1] == "Notepad" and ok, f"before {was[1:]} · {r} · now {front()[1:]}")
subprocess.run(["taskkill", "/F", "/IM", EXE.name], capture_output=True)  # the next checks start it themselves
subprocess.run(["taskkill", "/F", "/IM", "notepad.exe"], capture_output=True)
print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
sys.exit(0 if all(RESULTS) else 1)
