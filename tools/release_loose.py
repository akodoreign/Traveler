"""Release this checkout as the next game version: new and changed files stay loose, the entries of unchanged packs are
copied from the last manifest and a new, committed pack generation is hashed. (A push must
stay under 2 GB: new packs beyond that go up first in commits of their own, always with `git -c pack.useSparse=false push`.) Everything is hashed from the committed blobs.

    ../venv/Scripts/python -X utf8 -E tools/release_loose.py "message" [--push]        (work committed first)"""
from concurrent.futures import ThreadPoolExecutor
import datetime
import json
import os
import subprocess
import sys

import release_here as R

PACKS = ("_tools/rpgcobo-tool/project/rtpacks/", "_tools/rpgcobo-tool/rtpack-tools/")


def main():
    # --leave PATH: an open edit that stays out of the release (loose files are hashed from the index, not the disk)
    leave = {sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--leave"}
    edited = set(R.git("diff", "--name-only", "HEAD").splitlines()) - leave
    if edited and "--dry" not in sys.argv or R.git("diff", "--cached", "--name-only").strip():
        sys.exit("commit the work first: " + ", ".join(sorted(edited)[:5]))
    R.git("fetch", "-q", "origin", "main")
    if subprocess.run(["git", "merge-base", "--is-ancestor", "origin/main", "HEAD"]).returncode:
        sys.exit("origin/main has commits this checkout lacks")
    last = R.git("log", "-1", "--format=%H", "--", "version.json").strip()
    old = json.load(open("rt_manifest.json", encoding="utf-8"))
    changed = {ln.split("\t")[-1] for ln in R.git("diff", "--no-renames", "--name-status", last, "HEAD", "--", *PACKS).splitlines()}
    files = R.manifest_from_index()
    shards = {k.rsplit("/", 1)[1]: v for k, v in old["files"].items() if k.endswith(".pak")}
    fresh = []
    for path in R.git("ls-files", "--", *PACKS).splitlines():
        if path in old["files"] and path not in changed:
            files[path] = old["files"][path]
        else:                                                   # a new generation, committed (route_repack.py append)
            fresh.append(path)
    with ThreadPoolExecutor(8) as pool:
        files.update((path, [str(value), os.path.getsize(path)]) for path, value in zip(fresh, pool.map(R.crc, fresh)))
    index = json.load(open(PACKS[0] + "active.json", encoding="utf-8"))
    home = PACKS[0] + index["generation"] + "/"
    if {home + k: v[0] for k, v in index["packs"].items()} != {k: v[1] for k, v in files.items() if k.startswith(PACKS[0]) and k.endswith(".pak")}:
        sys.exit("the committed packs and active.json do not agree")
    reused = {k for k, v in files.items() if k.endswith(".pak") and shards.get(k.rsplit("/", 1)[1]) == v}   # (as the updater does)
    n = old["version"] + 1
    same = sum(files.get(k) == v for k, v in old["files"].items())
    print("version %d: %d files (%d as before, %d new or changed, %d gone; %.0f MB to fetch)" % (
        n, len(files), same, len(files) - same, sum(k not in files for k in old["files"]),
        sum(v[1] for k, v in files.items() if old["files"].get(k) != v and k not in reused) / 1e6))
    if "--push" not in sys.argv:
        return
    json.dump({"version": n, "date": datetime.date.today().isoformat(), "release": "%d.%02d" % divmod(101 + n - 462, 100)}, open("version.json", "w", newline="\n"))
    json.dump({"version": n, "files": files}, open("rt_manifest.json", "w", newline="\n"), separators=(",", ":"), sort_keys=True)
    R.git("add", "version.json", "rt_manifest.json")
    R.git("commit", "-q", "-m", "Version %d: %s" % (n, sys.argv[1]), "-m", "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>")
    pushed = subprocess.run(["git", "-c", "pack.useSparse=false", "push", "origin", "HEAD:main"], capture_output=True, text=True, encoding="utf-8")
    if pushed.returncode:                                       # (useSparse: git's shortcut sent every moved pack file again, 9 GB)
        sys.exit("NOT RELEASED, the push failed (the commit is here; push again):\n" + pushed.stderr[-1500:])
    print(R.git("log", "--oneline", "-1").strip())


if __name__ == "__main__":
    main()
