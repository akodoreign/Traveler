"""Release this checkout as the next game version when the resource packs have not changed: new and changed files stay
loose, the pack entries are copied from the last manifest. Everything is hashed from the committed blobs.

    ../venv/Scripts/python -X utf8 -E tools/release_loose.py "message" [--push]        (work committed first)"""
import datetime
import json
import subprocess
import sys

import release_here as R

PACKS = ("_tools/rpgcobo-tool/project/rtpacks/", "_tools/rpgcobo-tool/rtpack-tools/")


def main():
    if subprocess.run(["git", "diff", "--quiet", "HEAD"]).returncode:
        sys.exit("commit the work first")
    R.git("fetch", "-q", "origin", "main")
    if subprocess.run(["git", "merge-base", "--is-ancestor", "origin/main", "HEAD"]).returncode:
        sys.exit("origin/main has commits this checkout lacks")
    last = R.git("log", "-1", "--format=%H", "--", "version.json").strip()
    old = json.load(open("rt_manifest.json", encoding="utf-8"))
    packs = sorted(k for k in old["files"] if k.startswith(PACKS))           # (older generations may have been cleaned out since)
    changed = [ln.split("\t")[1] for ln in R.git("diff", "--name-status", last, "HEAD", "--", *PACKS).splitlines()]
    if set(changed) & set(packs) or set(packs) - set(R.git("ls-files", "--", *PACKS).splitlines()):
        sys.exit("the packs changed: use release_here.py --pack-generation")
    files = R.manifest_from_index()
    files.update({k: v for k, v in old["files"].items() if k.startswith(PACKS)})
    n = old["version"] + 1
    same = sum(files.get(k) == v for k, v in old["files"].items())
    print("version %d: %d files (%d as before, %d new or changed, %d gone; %.0f MB to fetch)" % (
        n, len(files), same, len(files) - same, sum(k not in files for k in old["files"]),
        sum(v[1] for k, v in files.items() if old["files"].get(k) != v) / 1e6))
    if "--push" not in sys.argv:
        return
    json.dump({"version": n, "date": datetime.date.today().isoformat()}, open("version.json", "w", newline="\n"))
    json.dump({"version": n, "files": files}, open("rt_manifest.json", "w", newline="\n"), separators=(",", ":"), sort_keys=True)
    R.git("add", "version.json", "rt_manifest.json")
    R.git("commit", "-q", "-m", "Version %d: %s" % (n, sys.argv[1]), "-m", "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>")
    R.git("push", "-q", "origin", "HEAD:main")
    print(R.git("log", "--oneline", "-1").strip())


if __name__ == "__main__":
    main()
