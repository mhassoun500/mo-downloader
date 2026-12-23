"""Store packages of the browser extension, one per store, with the version in the file name.

    python build-kit/package_extension.py            -> dist/MO-Downloader-Extension-<ver>-chrome.zip
                                                        dist/MO-Downloader-Extension-<ver>-edge.zip
                                                        dist/MO-Downloader-Extension-<ver>-firefox.zip
The copy inside the app keeps its "key" (fixed ID for the app's helper); the stores give their own ID, so the
packages leave it out, and each one keeps only the background entry its browser uses.
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "browser-extension"
DIST = ROOT / "dist"
SKIP = {"store-ids.json", ".DS_Store"}


def manifest_for(store):
    m = json.loads((SRC / "manifest.json").read_text(encoding="utf-8"))
    m.pop("key", None)
    if store == "firefox":
        m["background"] = {"scripts": ["background.js"]}
        gecko = m.setdefault("browser_specific_settings", {}).setdefault("gecko", {})
        gecko.setdefault("id", "mo-downloader@mo.local")
        # Firefox asks every new add-on to declare what it collects: nothing leaves the computer
        gecko["data_collection_permissions"] = {"required": ["none"]}
        gecko["strict_min_version"] = "140.0"  # the first Firefox that understands the line above
        m["browser_specific_settings"]["gecko_android"] = {"strict_min_version": "142.0"}
    else:
        m["background"] = {"service_worker": "background.js"}
        m.pop("browser_specific_settings", None)
    if store == "chrome":
        # Chrome Web Store policy: no downloading from YouTube. The button doesn't appear there and the
        # extension refuses YouTube links (store.json); the app itself still downloads them.
        for cs in m.get("content_scripts", []):
            cs["exclude_matches"] = YOUTUBE
    return m


YOUTUBE = ["*://*.youtube.com/*", "*://youtube.com/*", "*://youtu.be/*", "*://*.youtube-nocookie.com/*"]


def build(store, version, ext_version):
    DIST.mkdir(exist_ok=True)
    out = DIST / f"MO-Downloader-Extension-{version}-{store}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(SRC.rglob("*")):
            if f.is_file() and f.name not in SKIP and f.name != "manifest.json":
                z.write(f, f.relative_to(SRC).as_posix())
        z.writestr("manifest.json", json.dumps(manifest_for(store), ensure_ascii=False, indent=2))
        if store == "chrome":
            z.writestr("store.json", json.dumps({"block_youtube": True}))
    print(f"{out.name}  (extension {ext_version})")
    return out


def main():
    version = (ROOT / "VERSION").read_text().strip()
    ext_version = json.loads((SRC / "manifest.json").read_text(encoding="utf-8"))["version"]
    stores = sys.argv[1:] or ["chrome", "edge", "firefox"]
    for s in stores:
        build(s, version, ext_version)


if __name__ == "__main__":
    main()
