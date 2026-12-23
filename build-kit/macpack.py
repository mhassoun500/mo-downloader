"""macOS packaging shared by build.py (one processor) and make_universal.py (both processors in one app):
the Safari extension inside the app, ad-hoc signing, and the .dmg."""
import json
import os
import plistlib
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent
ROOT = KIT.parent
NAME = "MO Downloader"
BUNDLE_ID = "local.mo.downloader"
MACHO = {b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xfe\xed\xfa\xcf", b"\xfe\xed\xfa\xce"}


def run(*cmd, **kw):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def is_macho(f):
    try:
        with open(f, "rb") as fh:
            return fh.read(4) in MACHO
    except OSError:
        return False


# ------------------------------------------------------------------ Safari
def safari_source(dst):
    """The browser extension adjusted for Safari: background page instead of a service worker, and without the
    parts Safari doesn't have (downloads, the app helper, the fixed Chrome ID)."""
    shutil.copytree(ROOT / "browser-extension", dst)
    (dst / "store-ids.json").unlink(missing_ok=True)
    mf = dst / "manifest.json"
    m = json.loads(mf.read_text(encoding="utf-8"))
    m.pop("key", None)
    m.pop("browser_specific_settings", None)
    m["background"] = {"scripts": ["background.js"], "persistent": False}
    m["permissions"] = [p for p in m.get("permissions", []) if p not in ("downloads", "nativeMessaging")]
    mf.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    return dst


def build_safari_appex(work):
    """Turn the extension into a Safari web extension (.appex) with Apple's converter and Xcode, for both
    processors, signed to run locally (no paid Apple account)."""
    if not shutil.which("xcrun"):
        print("xcrun not found: no Safari extension in this build")
        return None
    work = Path(work)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    src = safari_source(work / "extension")
    proj = work / "project"
    run("xcrun", "safari-web-extension-converter", src, "--project-location", proj, "--app-name", "MO Downloader Safari",
        "--bundle-identifier", BUNDLE_ID, "--macos-only", "--copy-resources", "--swift", "--no-open", "--no-prompt",
        "--force")
    xcodeproj = next(proj.rglob("*.xcodeproj"))
    # the extension's identifier must start with the app's (local.mo.downloader), or Xcode refuses to build
    pbx = xcodeproj / "project.pbxproj"
    txt = pbx.read_text(encoding="utf-8")

    def fix(m):
        old = m.group(2).strip('"')
        new = BUNDLE_ID + ".Extension" if "extension" in old.lower() else BUNDLE_ID
        print("bundle id:", old, "->", new)
        return m.group(1) + new + ";"
    txt = re.sub(r"(PRODUCT_BUNDLE_IDENTIFIER = )([^;]+);", fix, txt)
    pbx.write_text(txt, encoding="utf-8")
    listing = subprocess.run(["xcodebuild", "-list", "-json", "-project", str(xcodeproj)], capture_output=True, text=True)
    schemes = json.loads(listing.stdout)["project"]["schemes"]
    scheme = next((s for s in schemes if "Extension" not in s), schemes[0])
    dd = work / "dd"
    run("xcodebuild", "-project", xcodeproj, "-scheme", scheme, "-configuration", "Release", "-derivedDataPath", dd,
        "ARCHS=arm64 x86_64", "ONLY_ACTIVE_ARCH=NO", "CODE_SIGN_IDENTITY=-", "CODE_SIGN_STYLE=Manual",
        "DEVELOPMENT_TEAM=", "PROVISIONING_PROFILE_SPECIFIER=", "MACOSX_DEPLOYMENT_TARGET=11.0", "build")
    appex = next((p for p in dd.rglob("*.appex") if "Build/Products" in str(p)), None)
    if not appex:
        raise RuntimeError("the Safari extension was not built")
    with open(appex / "Contents" / "Info.plist", "rb") as f:
        print("Safari extension:", plistlib.load(f).get("CFBundleIdentifier"), appex)
    return appex


def embed_safari(app, work):
    """Put the Safari extension inside the app: it stays installed (no more temporary extension)."""
    try:
        appex = build_safari_appex(work)
    except Exception as e:  # noqa: BLE001  — the app is still fine without it
        print("Safari extension not built:", e)
        return None
    if not appex:
        return None
    plugins = Path(app) / "Contents" / "PlugIns"
    plugins.mkdir(exist_ok=True)
    dst = plugins / appex.name
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(appex, dst, symlinks=True)
    return dst


# ------------------------------------------------------------------ signing and .dmg
def sign_app(app):
    """Ad-hoc signature for every program inside (needed on Apple Silicon). The Safari extension keeps the
    sandbox rights Xcode gave it; it is re-signed with them, never stripped."""
    app = Path(app)
    plugins = app / "Contents" / "PlugIns"
    for f in app.rglob("*"):
        if f.is_file() and not f.is_symlink() and plugins not in f.parents and is_macho(f):
            os.chmod(f, f.stat().st_mode | 0o755)
            subprocess.call(["codesign", "--force", "--sign", "-", str(f)])
    for appex in plugins.glob("*.appex") if plugins.exists() else []:
        run("codesign", "--force", "--sign", "-", "--preserve-metadata=entitlements,requirements,flags", appex)
    run("codesign", "--force", "--sign", "-", app)


def make_dmg(app, out):
    stage = Path(tempfile.mkdtemp(prefix="dmg-"))
    shutil.copytree(app, stage / Path(app).name, symlinks=True)
    os.symlink("/Applications", stage / "Applications")
    Path(out).unlink(missing_ok=True)
    run("hdiutil", "create", "-volname", NAME, "-srcfolder", stage, "-ov", "-format", "UDZO", out)
    shutil.rmtree(stage, ignore_errors=True)
    return out
