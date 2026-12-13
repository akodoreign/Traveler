"""Export the directly reusable parts of Rokugan Traveler for an Unreal Engine 5 rebuild.

Copies (never moves) from the repo into E:/TravelerUnreal/export:
  data/      engine database JSON (project/data/*.json, trans/) and resource catalogs (resource/*.json)
  audio/     bgm, snd, voice_tts, IR
  art2d/     bust portraits, enemy sprites, effects, icons, event pictures, map backdrops, fonts
  models_glb/  every .glb under _art/sources (standard glTF; Unreal imports these directly)
and writes export/manifest.json (per-file size + sha1, per-category counts by extension).

Re-runnable: a file already exported with the same size and sha1 is skipped.
Usage: python -E export_easy.py <repo_root> <export_root>
"""
import hashlib
import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def plan(repo):
    proj = repo / "_tools" / "rpgcobo-tool" / "project"
    res = proj / "resource"
    jobs = []  # (category, source_file, relative_dest)

    data = proj / "data"
    for p in sorted(data.glob("*.json")):
        jobs.append(("data", p, Path("engine") / p.name))
    if (data / "trans").is_dir():
        for p in sorted((data / "trans").rglob("*")):
            if p.is_file():
                jobs.append(("data", p, Path("engine") / "trans" / p.relative_to(data / "trans")))
    for p in sorted(res.glob("*.json")):
        jobs.append(("data", p, Path("resource_catalogs") / p.name))

    for sub in ("bgm", "snd", "voice_tts", "IR"):
        d = res / sub
        if d.is_dir():
            for p in sorted(d.rglob("*")):
                if p.is_file():
                    jobs.append(("audio", p, Path(sub) / p.relative_to(d)))

    for sub in ("bust", "enemy_pic", "enemy_pic2x", "efx", "icon", "event_pic", "mapbg", "font"):
        d = res / sub
        if d.is_dir():
            for p in sorted(d.rglob("*")):
                if p.is_file():
                    jobs.append(("art2d", p, Path(sub) / p.relative_to(d)))

    src = repo / "_art" / "sources"
    for p in sorted(src.rglob("*.glb")):
        jobs.append(("models_glb", p, p.relative_to(src)))
    return jobs


def main():
    repo, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    manifest_path = out / "manifest.json"
    old = {}
    if manifest_path.exists():
        old = {f["dest"]: f for f in json.loads(manifest_path.read_text(encoding="utf-8"))["files"]}

    files, counts, sizes = [], Counter(), Counter()
    copied = skipped = 0
    for cat, srcfile, rel in plan(repo):
        dest = out / cat / rel
        key = (Path(cat) / rel).as_posix()
        size = srcfile.stat().st_size
        prev = old.get(key)
        if prev and dest.exists() and dest.stat().st_size == size and prev["size"] == size:
            digest = prev["sha1"]
            if sha1(srcfile) == digest:
                skipped += 1
            else:
                digest = None
        else:
            digest = None
        if digest is None:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(srcfile, dest)
            digest = sha1(dest)
            copied += 1
        ext = srcfile.suffix.lower() or "(none)"
        counts[(cat, ext)] += 1
        sizes[cat] += size
        files.append({"dest": key, "source": srcfile.relative_to(repo).as_posix(), "size": size, "sha1": digest})

    summary = {}
    for (cat, ext), n in sorted(counts.items()):
        summary.setdefault(cat, {"bytes": sizes[cat], "by_ext": {}})["by_ext"][ext] = n
    manifest = {"repo": str(repo), "summary": summary, "files": files}
    out.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("copied %d, unchanged %d, total %d" % (copied, skipped, len(files)))
    for cat, s in summary.items():
        print("  %-11s %7.1f MB  %s" % (cat, s["bytes"] / 1e6, s["by_ext"]))


if __name__ == "__main__":
    main()
