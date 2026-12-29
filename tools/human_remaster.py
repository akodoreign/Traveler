"""Remaster every human model with the C++ tool tools/cpp/human_remaster.cpp (build it with tools/cpp/build.bat).
python -E tools/human_remaster.py extract            the models as released -> E:/TravelerStage/remaster/in (once; the source for good)
python -E tools/human_remaster.py run [PATTERN ...]  in -> out (all, or only models whose path holds a PATTERN,
                                                    or that have such a surface: skin, hair ...)
python -E tools/human_remaster.py try [PATTERN ...]  put results into this checkout and let the game read them (for a look)
python -E tools/human_remaster.py untry              take them out again
"""
import colorsys
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

WORK = Path("E:/TravelerStage/remaster")
FOLDERS = ("native_human", "native_tailoring", "native_chara", "native_ornament", "native_gear", "native_weapons",
           "native_celebrate")
WORDS = (("hair", "hair"), ("saya|wood|cedar|reed|leather|sole|iron_sand", "leather"),
         ("iron|gold|silver|steel|metal|lames|katana|yari|tanto|claws|nodachi|facet|bronze|filigree", "metal"),
         ("skin|hands|neck|throat|core", "skin"),
         ("cloth|linen|silk|wrap|fabric|lining|fold|tie|cord|dots|checks|waves|diamonds|stripes|flames|stitch|apron|edge|"
          "streamers|tassel|gear", "cloth"))


def kind(pm, name, block):
    low = name.lower()
    for words, what in WORDS:
        if re.search(words, low):
            return what
    value = dict(re.findall(r"^\s*(\w+) = (.+?),?\s*$", block, re.M))
    if float(value.get("metal", 0)) > .45:
        return "metal"
    r, g, b = (int(value.get("basecol", "0xffffffff"), 16) >> s & 255 for s in (24, 16, 8))
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if "face" in pm and (value.get("texture0", "null") != "null" or (.02 < h < .11 and .2 < s < .9 and v > .4)):
        return "skin"
    return "cloth" if "tailoring" in pm or "outfit" in pm else "plain"


def models():
    """{model file: the surfaces' kinds}, from every .pm that names it."""
    entries = hf.packs()[1]
    names = {n for n in entries if n.endswith(".pm") and n.split("/")[1] in FOLDERS}
    for d in FOLDERS:
        names |= {p.relative_to(hf.PROJECT).as_posix() for p in (hf.PROJECT / "resource" / d).rglob("*.pm")}
    out = {}
    for n in sorted(names):
        text = hf.read(n).decode("utf8", "replace").replace("\r", "")
        data = re.search(r'modeldata = "([^"]+)"', text)
        if not data:
            continue
        mdl = n.rsplit("/", 1)[0] + "/" + data[1]
        blocks = re.findall(r"\{([^{}]*)\}", text[text.index("material"):])
        out.setdefault(mdl, [kind(n, (re.search(r'name = "([^"]*)"', b) or [0, ""])[1], b) for b in blocks])
    return out


def extract():
    todo = models()
    (WORK / "in").mkdir(parents=True, exist_ok=True)
    (WORK / "kinds.json").write_text(json.dumps(todo), encoding="utf8")
    n = 0
    for name in todo:
        file = WORK / "in" / name
        if not file.exists() and hf.exists(name):
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(hf.read(name))
            n += 1
    print(len(todo), "models,", n, "extracted")


# Everybody in the game is put together from native_human and native_tailoring; the whole bodies in native_chara are never
# loaded any more (all 451 people of its roster are modular), so only the weapons and masks there are worth a
# download.
UNUSED = re.compile(r"/native_chara/.*_(body|outfit)\.")


def chosen(patterns, root="in"):
    todo = json.loads((WORK / "kinds.json").read_text(encoding="utf8"))
    todo = {n: k for n, k in todo.items() if not UNUSED.search(n)}
    return {n: k for n, k in todo.items() if (WORK / root / n).exists() and (not patterns or any(p in n or p in k for p in patterns))}


def run(patterns):
    todo = chosen(patterns)
    lines = []
    for name, kinds in todo.items():
        out = WORK / "out" / name
        out.parent.mkdir(parents=True, exist_ok=True)
        lines.append(f"{WORK / 'in' / name}\t{out}\t{','.join(kinds)}")
    (WORK / "jobs.txt").write_text("\n".join(lines), encoding="utf8")
    r = subprocess.run([str(HERE / "cpp/bin/human_remaster.exe"), str(WORK / "jobs.txt")], capture_output=True, text=True)
    (WORK / "report.txt").write_text(r.stdout, encoding="utf8")
    print(r.stderr.strip())
    for ln in r.stdout.splitlines():
        if "FAILED" in ln or len(todo) < 13:
            print(ln.replace(str(WORK / "out"), ""))
    before, after = (sum((WORK / d / n).stat().st_size for n in todo if (WORK / d / n).exists()) for d in ("in", "out"))
    print(f"{before / 1e6:.0f} MB -> {after / 1e6:.0f} MB")
    return r.returncode


def results(patterns):
    """Everything made so far: models, their .pm files, pictures."""
    root = WORK / "out"
    names = (p.relative_to(root).as_posix() for p in root.rglob("*.*"))
    return sorted(n for n in names if not UNUSED.search(n) and (not patterns or any(p in n for p in patterns)))


def attempt(patterns):
    import onlyone
    with onlyone.lock("index"):
        _attempt(patterns)


def _attempt(patterns):
    """Loose results are read when the pack's index does not list the file."""
    todo = results(patterns)
    index = hf.PROJECT / "rtpacks/active.json"
    data = json.loads(index.read_bytes())
    listing = WORK / "tried.json"
    names = json.loads(listing.read_text(encoding="utf8")) if listing.exists() else {}
    for name in todo:
        packed = data["entries"].pop(name, None)
        file = hf.PROJECT / name
        if name not in names:
            # a loose file that nothing else holds is kept first, so untry can bring it back
            names[name] = file.exists() and not packed
            if names[name]:
                keep = WORK / "loose" / name
                keep.parent.mkdir(parents=True, exist_ok=True)
                keep.write_bytes(file.read_bytes())
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes((WORK / "out" / name).read_bytes())
    index.write_text(json.dumps(data, separators=(",", ":")), encoding="utf8")
    listing.write_text(json.dumps(names), encoding="utf8")
    print(len(todo), "files in the game for a look; 'untry' takes them out")


def untry():
    """Puts back every file `try` wrote (it keeps a list): tracked ones as git has them, the others as they were before."""
    repo, listing = HERE.parent, WORK / "tried.json"
    git = lambda *a, **k: subprocess.run(["git", "-C", str(repo), *a], check=True, **k)
    names = json.loads(listing.read_text(encoding="utf8")) if listing.exists() else {}
    git("checkout", "--", str(hf.PROJECT / "rtpacks/active.json"))
    prefix = hf.PROJECT.resolve().relative_to(repo.resolve()).as_posix() + "/"
    tracked = set(git("ls-files", prefix + "resource", capture_output=True, text=True, encoding="utf8").stdout.splitlines())
    back = [prefix + n for n in names if prefix + n in tracked]
    if back:
        git("checkout", "--pathspec-from-file=-", input="\n".join(back).encode())
    for name, was_loose in names.items():
        file = hf.PROJECT / name
        if prefix + name in tracked:
            continue
        if was_loose:
            file.write_bytes((WORK / "loose" / name).read_bytes())
        elif file.exists():
            file.unlink()
    listing.unlink(missing_ok=True)
    print(len(names), "files taken out,", len(back), "of them restored from git")


if __name__ == "__main__":
    what, args = (sys.argv + ["", ""])[1], sys.argv[2:]
    sys.exit({"extract": lambda: extract(), "run": lambda: run(args), "try": lambda: attempt(args),
              "untry": lambda: untry()}.get(what, lambda: print(__doc__))() or 0)
