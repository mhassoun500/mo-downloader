"""Print one version's section of CHANGELOG.md (Arabic), for the release page.

    python build-kit/release_notes.py 2.8 > notes.md
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def section(version):
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(rf"^## {re.escape(version)}(?![\d.]).*?$\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        return None
    return m.group(1).strip()


if __name__ == "__main__":
    v = sys.argv[1].lstrip("vV") if len(sys.argv) > 1 else (ROOT / "VERSION").read_text().strip()
    body = section(v)
    if body is None:
        sys.exit(f"CHANGELOG.md has no section for {v}")
    files = (f"\n\n### الملفات\n- ويندوز: `MO-Downloader-{v}-Setup.exe`\n"
             f"- ماك (Apple Silicon وIntel): `MO-Downloader-{v}-mac-universal.dmg`\n"
             f"- إضافة المتصفح للمتاجر: `MO-Downloader-Extension-{v}-chrome.zip` و`-firefox.zip`\n"
             f"- النسخة المصدرية (بايثون): Source code (zip)\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(body + files)
