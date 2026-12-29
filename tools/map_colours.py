"""What each map needs to shine: measures the photographs of tools/map_photos.py with tools/cpp/map_colours.cpp and writes the table the game uses.
    venv/Scripts/python -X utf8 -E tools/map_photos.py ; venv/Scripts/python -X utf8 -E tools/map_colours.py [--check]
--check measures the pictures taken with the table on (map_photos.py --with) and only reports."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from map_photos import is_redirect

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent / "_tools/rpgcobo-tool/project"
WORK = Path(os.environ.get("TRAVELER_REMASTER", "E:/TravelerStage/remaster"))
DATA = PROJECT / "plugin/rokugan/RokuganColoursData.sk"


def place(mid, m):
    """What kind of place it is: that decides how light and how rich it is at its best."""
    r, name = m.get("rsetid") or "", (m.get("name") or "").lower()
    if mid.startswith("M8") or "arena" in r or "battle" in r:
        if "cave" in r or "cave" in name:
            return "cave"
        return "snow" if re.search("snow|frost|winter", name + " " + r) else "arena"
    for words, kind in (("shadow|snake_den", "shadow"), ("night|moon", "night"), ("cave|bellstone", "cave"), ("snow", "snow"), ("rooms|hall|keep", "hall")):
        if re.search(words, r):
            return kind
    if re.search("cave|cavern|tunnel|mine|cellar", name):
        return "cave"
    return "snow" if re.search("snow|frost|winter", name) else "field"


def main():
    check = "--check" in sys.argv
    maps = json.loads((PROJECT / "data/map.json").read_text(encoding="utf8"))
    maps = {k: m for k, m in maps.items() if k != "M000" and m.get("size") and not is_redirect(m)}
    shots = sorted((WORK / ("maps_with" if check else "maps")).glob("M*.png"))
    todo, out = WORK / "map_jobs.tsv", WORK / ("map_check.tsv" if check else "map_colours.tsv")
    todo.write_text("".join(f"{p.stem}\t{p.as_posix()}\t{place(p.stem, maps[p.stem])}\n" for p in shots if p.stem in maps), encoding="utf8")
    if not todo.stat().st_size:
        sys.exit("No matching map captures")
    print(subprocess.run([HERE / "cpp/bin/map_colours.exe", todo, out, "8"], capture_output=True, text=True, check=True).stdout.strip())
    rows = [line.split("\t") for line in out.read_text(encoding="utf8").splitlines()]
    black = [r[0] for r in rows if len(r) < 14]
    rows = sorted((r for r in rows if len(r) >= 14), key=lambda r: float(r[13]))
    if not rows:
        sys.exit("No usable map measurements")
    print("no picture to judge:", *black)
    print("map class light depth rich grey hues red blue | exposure richer red blue | score")
    for r in rows[:12] + rows[-3:]:
        print(*r[:9], "|", *r[9:13], "|", r[13], (maps[r[0]].get("name") or "")[:40])
    print("score: average", round(sum(float(r[13]) for r in rows) / max(1, len(rows)), 1), " below 55:", sum(float(r[13]) < 55 for r in rows))
    if check:
        return
    old = dict(re.findall(r'^\t(M\w+) = (\[.*?\])', DATA.read_text(encoding="utf8"), re.M)) if "--keep" in sys.argv else {}
    old.update({r[0]: f"[{', '.join(str(float(v)) for v in r[9:13])}]" for r in rows})
    DATA.write_text("//\twritten by tools/map_colours.py from the measurements of tools/cpp/map_colours.cpp: map = [exposure x, richness, red, blue]\n"
                    "::Rokugan.MAP_COLOURS <- {\n" + "".join(f"\t{k} = {v},\n" for k, v in sorted(old.items())) + "};\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
