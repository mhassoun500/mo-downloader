"""One Mac app for both processors: merge the Apple Silicon and Intel builds into a universal app and .dmg.

    python build-kit/make_universal.py <arm64.dmg> <x64.dmg>  ->  dist/MO-Downloader-<ver>-mac-universal.dmg

Every program and library that exists in both builds is joined with `lipo` (one file, both processors); files only one
build has (e.g. ffmpeg, whose file name names its processor) are kept side by side; everything else is identical.
"""
import filecmp
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT))
import macpack  # noqa: E402

ROOT = KIT.parent
DIST = ROOT / "dist"


def archs(f):
    r = subprocess.run(["lipo", "-archs", str(f)], capture_output=True, text=True)
    return set(r.stdout.split()) if r.returncode == 0 else set()


def mount(dmg):
    mnt = Path(tempfile.mkdtemp(prefix="mnt-"))
    macpack.run("hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", mnt, dmg, capture_output=True)
    return mnt


def merge(arm, intel, out):
    shutil.copytree(arm, out, symlinks=True)
    joined = added = differ = 0
    for f in sorted(Path(intel).rglob("*")):
        rel = f.relative_to(intel)
        t = Path(out) / rel
        if f.is_symlink() or f.is_dir():
            if not t.exists() and not t.is_symlink():
                if f.is_symlink():
                    t.parent.mkdir(parents=True, exist_ok=True)
                    t.symlink_to(f.readlink())
                else:
                    t.mkdir(parents=True, exist_ok=True)
            continue
        if not t.exists():
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t)
            added += 1
            continue
        if macpack.is_macho(f) and macpack.is_macho(t):
            a, b = archs(t), archs(f)
            if b - a:
                tmp = t.with_name(t.name + ".universal")
                macpack.run("lipo", "-create", t, f, "-output", tmp, capture_output=True)
                tmp.replace(t)
                joined += 1
            continue
        if not filecmp.cmp(f, t, shallow=False):
            differ += 1
            print("  differs (Apple Silicon copy kept):", rel)
    print(f"merged: {joined} programs joined, {added} Intel-only files added, {differ} other files differ")


def main():
    arm_dmg, x64_dmg = sys.argv[1], sys.argv[2]
    version = (ROOT / "VERSION").read_text().strip()
    m1, m2 = mount(arm_dmg), mount(x64_dmg)
    work = Path(tempfile.mkdtemp(prefix="universal-"))
    app = work / f"{macpack.NAME}.app"
    try:
        merge(m1 / app.name, m2 / app.name, app)
    finally:
        for m in (m1, m2):
            subprocess.run(["hdiutil", "detach", "-force", str(m)], capture_output=True)
    exe = app / "Contents" / "MacOS" / macpack.NAME
    print("main program:", sorted(archs(exe)))
    if archs(exe) != {"arm64", "x86_64"}:
        sys.exit("the main program is not universal")
    macpack.sign_app(app)
    DIST.mkdir(exist_ok=True)
    out = DIST / f"MO-Downloader-{version}-mac-universal.dmg"
    macpack.make_dmg(app, out)
    keep = ROOT / "build-tmp" / "universal"
    shutil.rmtree(keep, ignore_errors=True)
    keep.parent.mkdir(exist_ok=True)
    shutil.copytree(app, keep / app.name, symlinks=True)
    print("DONE:", out)


if __name__ == "__main__":
    main()
