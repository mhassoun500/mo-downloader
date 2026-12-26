"""Every icon of the app and the extension, drawn from src/logo*.svg (run it only when the logo changes).

    python build-kit/make_icons.py        (needs rsvg-convert and pillow)

When the logo changes, also change LOGO_ICO in src/server.py and installer.iss: Windows keeps an icon it has
already shown under the file's name, so a new logo needs a new file name to appear everywhere."""
import base64
import io
import re
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"


def draw(px, svg=None):
    svg = svg or ("logo-small.svg" if px <= 32 else "logo.svg")
    out = subprocess.run(["rsvg-convert", "-w", str(px), "-h", str(px), str(SRC / svg)], capture_output=True, check=True)
    return Image.open(io.BytesIO(out.stdout)).convert("RGBA")


def main():
    draw(128).save(SRC / "logo128.png", optimize=True)
    draw(256).save(ROOT / "app" / "mo_downloader.png", optimize=True)
    ico = [draw(s) for s in (256, 128, 64, 48, 40, 32, 24, 20, 16)]
    ico[0].save(ROOT / "app" / "mo_downloader.ico", sizes=[i.size for i in ico], append_images=ico[1:])
    mac = [draw(s, "logo-mac.svg") for s in (1024, 512, 256, 128, 64)] + [draw(32)]
    for f in (ROOT / "build-kit" / "AppIcon.icns", ROOT / "MO Downloader.app" / "Contents" / "Resources" / "AppIcon.icns"):
        mac[0].save(f, append_images=mac[1:])
    for s in (16, 32, 48, 128):
        draw(s).save(ROOT / "browser-extension" / "icons" / f"icon{s}.png", optimize=True)
    # the download button that the extension puts on videos
    buf = io.BytesIO()
    draw(80).save(buf, "PNG", optimize=True)
    js = ROOT / "browser-extension" / "content.js"
    t, n = re.subn(r'const LOGO = "[^"]*"', f'const LOGO = "{base64.b64encode(buf.getvalue()).decode()}"',
                   js.read_text(encoding="utf-8"))
    assert n == 1
    js.write_text(t, encoding="utf-8")


if __name__ == "__main__":
    main()
