#!/usr/bin/env python3
"""Bump the app version (version.properties), add a CHANGELOG section, commit and tag.

    python3 tools/bump_version.py patch "Fix tracking colours"
    python3 tools/bump_version.py minor "Add NIFTY index scan"
"""
import datetime
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VP = os.path.join(ROOT, "version.properties")
CL = os.path.join(ROOT, "CHANGELOG.md")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("major", "minor", "patch"):
        sys.exit(__doc__)
    part, note = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
    text = open(VP).read()
    v = {k: int(re.search(rf"VERSION_{k}=(\d+)", text).group(1)) for k in ("MAJOR", "MINOR", "PATCH")}
    if part == "major":
        v = dict(MAJOR=v["MAJOR"] + 1, MINOR=0, PATCH=0)
    elif part == "minor":
        v = dict(MAJOR=v["MAJOR"], MINOR=v["MINOR"] + 1, PATCH=0)
    else:
        v["PATCH"] += 1
    for k, n in v.items():
        text = re.sub(rf"VERSION_{k}=\d+", f"VERSION_{k}={n}", text)
    open(VP, "w").write(text)
    ver = f"{v['MAJOR']}.{v['MINOR']}.{v['PATCH']}"
    cl = open(CL).read()
    entry = f"## [{ver}] - {datetime.date.today():%Y-%m-%d}\n\n- {note or 'TODO: describe the change'}\n\n"
    cl = cl.replace("## [", entry + "## [", 1)
    open(CL, "w").write(cl)
    subprocess.run(["git", "add", VP, CL], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", f"Release v{ver}" + (f": {note}" if note else "")], cwd=ROOT, check=True)
    subprocess.run(["git", "tag", "-a", f"v{ver}", "-m", f"Option Desk v{ver}"], cwd=ROOT, check=True)
    print(f"Version {ver} committed and tagged v{ver}. Push with:  git push --follow-tags")


if __name__ == "__main__":
    main()
