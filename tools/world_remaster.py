"""Takes the blockiness out of the places (ground, walls, stairs, buildings) with tools/cpp/world_remaster.cpp.
python -X utf8 -E tools/world_remaster.py [PATTERN ...]     native_environment models whose name holds a PATTERN (all without)
    originals -> E:/TravelerStage/remaster/world_in (once), results -> remaster/out (then human_remaster.py try / route_repack.py append)
python -X utf8 -E tools/world_remaster.py --names           which surface is taken for what"""
import collections
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

WORK = Path("E:/TravelerStage/remaster")
FOLDER = "resource/native_environment/"
# first match wins; the surface's own name and its picture's name are both looked at
WORDS = (("cliff", "^rs1_(rock|meadow|snow|earth|sand|ash)_s$|^rs1_rock$"),
         ("still", "water|river|sea|glass|shoji|paper|cloth|banner|flag|silk|curtain_cloth|noren|carpet|rug|flame|fire|glow|light|lamp|lantern|leaf|leaves|"
                   "foliage|needle|blossom|petal|flower|reed|vine|ivy|rope|cord|crest|sign|kanji|mist|smoke|shadow$|gold|brass|bronze|iron|steel|metal|skull|bone|tatami|straw|mat$"),
         ("laid", "paving|pave|laid|walkstone|flag|cobble|step|stair|tile_floor|court"),
         ("roof", "roof|tile|thatch|shingle"),
         ("ground", "grass|meadow|earth|path|gravel|sand(?!stone)|snow|mud|dirt|soil|field|moss|(?:^|_)ash$|bank|road|ground"),
         ("stone", "stone|rock|ashlar|cliff|cap|masonry|granite|boulder|wall|quarr"),
         ("wood", "wood|oak|cedar|timber|plank|beam|bamboo|pillar|post|ink|vermil|lacquer|door|frame|trunk|bark"),
         ("plaster", "plaster|cream|white|clay|stucco"))


def kind(block):
    value = dict(re.findall(r"^\s*(\w+) = (.+?),?\s*$", block, re.M))
    if "alphatest" in value or "blend" in value or not value.get("tec", '"pbr.basic"').startswith('"pbr.basic'):
        return "still"
    for text in (value.get("name", ""), value.get("texture0", "")):
        low = text.strip('"').lower().rsplit("/", 1)[-1].removesuffix(".png")
        for what, words in WORDS:
            if re.search(words, low):
                return what
    return "still"


def models(patterns):
    names = {n for n in hf.packs()[1] if n.startswith(FOLDER) and n.endswith(".pm")}
    names |= {p.relative_to(hf.PROJECT).as_posix() for p in (hf.PROJECT / FOLDER).rglob("*.pm")}
    out = {}
    for name in sorted(names):
        if patterns and not any(p in name for p in patterns):
            continue
        text = hf.read(name).decode("utf8", "replace").replace("\r", "")
        data = re.search(r'modeldata = "([^"]+)"', text)
        if data and "material" in text:
            blocks = re.findall(r"\{([^{}]*)\}", text[text.index("material"):])
            out.setdefault(name.rsplit("/", 1)[0] + "/" + data[1], [(re.search(r'name = "([^"]*)"', b) or [0, ""])[1] + ":" + kind(b) for b in blocks])
    return out


def main():
    patterns = [a for a in sys.argv[1:] if not a.startswith("--")]
    todo, lines = models(patterns), []
    if "--names" in sys.argv:
        seen = collections.defaultdict(collections.Counter)
        for surfaces in todo.values():
            for s in surfaces:
                seen[s.rsplit(":", 1)[1]][s.rsplit(":", 1)[0]] += 1
        for what, names in seen.items():
            print(what, sum(names.values()), names.most_common(40))
        return
    for name, surfaces in todo.items():
        source, out = WORK / "world_in" / name, WORK / "out" / name
        if not source.exists():
            if not hf.exists(name):
                continue
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(hf.read(name))
        out.parent.mkdir(parents=True, exist_ok=True)
        lines.append(f"{source}\t{out}\t{','.join(s.rsplit(':', 1)[1] for s in surfaces)}")
    jobs = WORK / "world_jobs.txt"
    jobs.write_text("\n".join(lines) + "\n", encoding="utf8")
    done = subprocess.run([HERE / "cpp/bin/world_remaster.exe", jobs], capture_output=True, text=True)
    rows = done.stdout.splitlines()
    print(*(r for r in rows if "FAILED" in r or len(rows) < 25), sep="\n")
    print(len(rows), "models", done.stderr[-300:])


if __name__ == "__main__":
    main()
