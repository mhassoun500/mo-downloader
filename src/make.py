"""Assemble the single-file app: server.py + page.html + logo -> mo_downloader.py

The version number lives only in the VERSION file at the top of the project; this script writes it into the app,
the macOS bundle (Info.plist) and the read-me, and build-kit/build.py reads it from there too."""
import base64, re, sys
from pathlib import Path
src = Path(__file__).parent
root = src.parent
version = (root / "VERSION").read_text(encoding="utf-8").strip()
assert re.fullmatch(r"\d+(\.\d+){1,3}", version), version
page = (src / "page.html").read_text(encoding="utf-8")
assert '"""' not in page
ids = re.findall(r'\bid="([\w-]+)"', page)
twice = sorted({i for i in ids if ids.count(i) > 1})
assert not twice, f"the same id on two elements (the second one's button would do nothing): {twice}"
code = (src / "server.py").read_text(encoding="utf-8")
code, n = re.subn(r'^APP_VERSION = "[^"]*"', f'APP_VERSION = "{version}"', code, count=1, flags=re.M)
assert n == 1, "APP_VERSION line not found"
code = code.replace("__LOGO_B64__", base64.b64encode((src / "logo128.png").read_bytes()).decode(), 1)
iss = (root / "build-kit" / "installer.iss").read_text(encoding="utf-8")
logo_ico = re.search(r'^LOGO_ICO = "([^"]+)"', code, flags=re.M).group(1)
assert f'#define LogoIco "{logo_ico}"' in iss, "the logo's file name differs between server.py and installer.iss"
import json
i18n = json.loads((src / "i18n_en.json").read_text(encoding="utf-8")) if (src / "i18n_en.json").exists() else {}
i18n_txt = json.dumps(i18n, ensure_ascii=False, separators=(",", ":"))
assert '"""' not in i18n_txt
assert page.count("__APP_VERSION__") == 2
page = page.replace("__APP_VERSION__", version)
page = page.replace("/*__I18N__*/{}", i18n_txt, 1)
code = code.replace('json.loads(r"""__I18N__""")', "json.loads(" + repr(i18n_txt) + ")", 1)
code = code.replace('r"""__PAGE__"""', 'r"""' + page + '"""', 1)
out = Path(sys.argv[1])
out.write_text(code, encoding="utf-8")

plist = root / "MO Downloader.app" / "Contents" / "Info.plist"
if plist.exists():
    t = plist.read_text(encoding="utf-8")
    t2 = re.sub(r"(<key>CFBundle(?:Short)?Version(?:String)?</key><string>)[^<]*(</string>)", rf"\g<1>{version}\g<2>", t)
    if t2 != t:
        plist.write_text(t2, encoding="utf-8")
readme = root / "اقرأني.txt"
if readme.exists():
    t = readme.read_text(encoding="utf-8")
    t2 = re.sub(r"\AMO Downloader [\d.]+", f"MO Downloader {version}", t)
    if t2 != t:
        readme.write_text(t2, encoding="utf-8")
# the browser extension carries the same number as the app
for manifest in (root / "browser-extension" / "manifest.json",
                 root / "MO Downloader.app" / "Contents" / "Resources" / "browser-extension" / "manifest.json"):
    if manifest.exists():
        t = manifest.read_text(encoding="utf-8")
        t2, n = re.subn(r'("version": ")[^"]*(")', rf"\g<1>{version}\g<2>", t, count=1)
        assert n == 1, "no version line in the extension's manifest"
        if t2 != t:
            manifest.write_text(t2, encoding="utf-8")
print("built", out, len(code), "version", version)
