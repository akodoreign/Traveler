"""Stray chess-board squares on floors and grounds become floor again (tools/cpp/floor_mend.cpp). Looks at every terrain and every building laid over a
whole map (placed once, at 0 0 0).      venv/Scripts/python -X utf8 -E tools/floor_mend.py [--look]     (--look: only says what it would mend)"""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

import human_fit as hf
import surface_forge as sf

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "remaster/out/resource/native_environment"
TMP = HERE.parent.parent / "remaster/mend_tmp"
ONLY = r"_accent"                                                               # what such squares are made of (chequered mats are something else)
NOT = r"tatami|track|court_|logo|crest|board"


def main():
    maps = json.loads(hf.read(sf.FOLDER + "index.json"))
    maps = maps.get("maps", maps)
    names = set()
    for v in maps.values():
        t = v.get("terrain")
        names |= set(t if isinstance(t, list) else [t] if t else [])
        names |= {r[0] for r in v.get("placements") or () if not r[1] and not r[3]}
    TMP.mkdir(exist_ok=True)
    jobs, pictures = [], {}
    for n in sorted(names):
        if not hf.exists(sf.FOLDER + n + ".pm"):
            continue
        text = hf.read(sf.FOLDER + n + ".pm").decode("utf8", "replace")
        model = re.search(r'modeldata = "([^"]+)"', text)
        tex = [(re.search(r'texture0 = "tex/([^"]+)"', b) or ["", ""])[1] for b in re.findall(r"  \{\n?(.*?)\n?  \}", text, re.S)]
        may = [i for i, t in enumerate(tex) if re.search(ONLY, t) and not re.search(NOT, t)]
        if not model or not may or not hf.exists(sf.FOLDER + model[1]):
            continue
        (TMP / model[1]).write_bytes(hf.read(sf.FOLDER + model[1]))
        pictures[model[1]] = tex
        jobs.append(f"{TMP / model[1]}\t{(TMP / ('new_' + model[1])) if '--look' in sys.argv else OUT / model[1]}\t{' '.join(map(str, may))}")
    (TMP / "jobs.txt").write_text("\n".join(jobs), encoding="utf8")
    run = subprocess.run([str(HERE / "cpp/bin/floor_mend.exe"), str(TMP / "jobs.txt"), "8"], capture_output=True, text=True)
    kinds, count = Counter(), 0
    for line in run.stdout.splitlines():
        if line.startswith("FAILED"):
            print(line)
            continue
        out, n, moves = line.split("\t")
        tex = pictures[Path(out).name.removeprefix("new_")]
        count += 1
        for a, b, c in re.findall(r"(\d+)>(\d+):(\d+)", moves):
            kinds[tex[int(a)], "->", tex[int(b)]] += int(c)
            if "--look" in sys.argv:
                kinds["e.g. " + Path(out).name, tex[int(a)]] = int(c)
    print(len(jobs), "models looked at,", count, "mended")
    for k, n in kinds.most_common(70):
        print(n, *k)
    for f in TMP.glob("*.mdl"):
        f.unlink()


if __name__ == "__main__":
    main()
