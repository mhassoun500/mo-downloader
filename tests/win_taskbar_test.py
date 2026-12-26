"""Windows: which icon the taskbar shows for the running app — taken from the taskbar itself, on a real desktop.

    python tests/win_taskbar_test.py <folder for pictures> <name>

The button's picture is compared with the logo's green. A generic Windows icon has none of it."""
import ctypes
import json
import os
import subprocess
import sys
import time
import urllib.request
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab

out, name = Path(sys.argv[1]), sys.argv[2]
out.mkdir(parents=True, exist_ok=True)
APP = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "MO Downloader" / "MO Downloader.exe"
O = urllib.request.build_opener(urllib.request.ProxyHandler({}))
u = ctypes.windll.user32
u.SetProcessDPIAware()


def running():
    for p in range(8765, 8775):
        try:
            if json.loads(O.open(f"http://127.0.0.1:{p}/api/ping", timeout=1).read()).get("app"):
                return p
        except Exception:
            pass


if not running():
    subprocess.Popen([str(APP)])
for _ in range(90):
    if running():
        break
    time.sleep(1)
time.sleep(10)
u.FindWindowW.restype = ctypes.c_void_p
tray = u.FindWindowW("Shell_TrayWnd", None)
r = wintypes.RECT()
u.GetWindowRect(ctypes.c_void_p(tray), ctypes.byref(r))
full = ImageGrab.grab()
full.save(out / f"{name}-screen.png")
bar = full.crop((r.left, r.top, r.right, r.bottom))
bar.save(out / f"{name}-taskbar.png")
# the notification area (right side) also shows the logo: look only at the buttons
px = bar.crop((0, 0, int(bar.width * 0.75), bar.height)).convert("RGB")
green = sum(1 for R, G, B in px.getdata() if G > R + 45 and G > B + 8 and 60 < G < 150)
print(f"{name}: taskbar {bar.size}, logo-green pixels among the buttons: {green}")
link = subprocess.run(["powershell", "-NoProfile", "-Command",
                       "$d=[Environment]::GetFolderPath('Programs');"
                       "$i=(New-Object -ComObject Shell.Application).NameSpace($d).ParseName('MO Downloader.lnk');"
                       "$s=(New-Object -ComObject WScript.Shell).CreateShortcut(\"$d\\MO Downloader.lnk\");"
                       "\"id=$($i.ExtendedProperty('System.AppUserModel.ID')) icon=$($s.IconLocation)\""],
                      capture_output=True, text=True).stdout.strip()
print(f"{name}: Start menu shortcut {link}")
sys.exit(0 if green >= 60 else 1)
