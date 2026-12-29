"""Grounds that meet get a ragged, natural rim (tools/cpp/ground_edges.cpp, system/shader/pbr.skfx "fringe"): TERRAIN_rim.pm/.mdl beside every terrain
that needs one, and plugin/rokugan/RokuganGroundRims.sk, the list of them.   Run it again after terrains or their pictures were remade.
    venv/Scripts/python -X utf8 -E tools/ground_edges.py [TERRAIN ...]"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import human_fit as hf
import surface_forge as sf
import surface_kinds as sk

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "remaster/out/resource/native_environment"
TMP = HERE.parent.parent / "remaster/rim_tmp"
PLUGIN = HERE.parent / "_tools/rpgcobo-tool/project/plugin/rokugan"
#  which ground lies on which: snow covers everything, then what grows, then what the wind carries; ways and paving lie lowest
NEVER = r"water|river|swell|surf|tide|_sea|lava|magma|foam|roof|wood|board|deck|plank|cedar|cypress|bamboo|tatami|mat_|rug|carpet|plaster|paper|shoji|banner|cloth|lacquer|gold(?!en)|metal|iron|brass|bronze|copper|glass|gate|door|window|sill|cap(_|$)|kerb|curb|coping|curtain|lantern|sky|shadow(?!lands)|leaf|bridge|pond|pool|paddy|flow(?!er)|blackpitch|hole|void|abyss|roll_|ice(_|$)|crystal|trim|frame|(^|_)rail|beam|hull|sail|mortar"
RANK = ((1, r"path|road|trail|lane|street|track|causeway"), (0, r"pav|flag|sett|cobble|court|plaza|terrace|dressed|ashlar|walk|step|stair|floor_stone|stone_floor|tile"), (7, r"snow|frost|rime"), (6, r"moss|fern"),
        (5, r"grass|meadow|turf|lawn|green|pasture|field"), (4, r"sand|dune|beach|ash|drift"), (3, r"earth|soil|mud|loam|dirt|silt|clay|ground|bank|peat|humus|waste|taint"), (2, r"gravel|scree|shingle|pebble"), (0, r"stone"), (2.5, r"rock|cliff|slate|shale|granite|basalt"), (.5, r"floor"))
KIND = {"snow": 7, "moss": 6, "grass": 5, "sand": 4, "earth": 3, "gravel": 2, "rock": 2.5, "sett": 0}


def rank(tex, block, kinds, plan):
    name = re.sub(r"_(story|daylight|coastal|palette|dried|lit|relief|vivid).*$", "", tex.split("/")[-1].rsplit(".", 1)[0])
    if 'tec = "pbr.' not in block or "blend" in block or "alphatest" in block or re.search(NEVER, name) or kinds.get(tex, {}).get("look") in ("card", "atlas", "gone"):
        return -1
    return next((r for r, words in RANK if re.search(words, name)), KIND.get(plan.get(tex, ("",))[0], -1))


def main(names):
    kinds, plan = sk.kinds(), sf.plan()
    maps = json.loads(hf.read(sf.FOLDER + "index.json"))
    maps = maps.get("maps", maps)
    alls = sorted({t for v in maps.values() for t in (v.get("terrain") if isinstance(v.get("terrain"), list) else [v.get("terrain")]) if t})
    TMP.mkdir(exist_ok=True)
    jobs, blocks = [], {}
    grounds = {m[1]: json.loads(m[2]) for m in re.finditer(r'\["([^"]+)\.pm"\] = (\[[^\]]*\])', (PLUGIN / "RokuganGroundData.sk").read_text(encoding="utf8"))}
    for t in names or alls:
        if not hf.exists(sf.FOLDER + t + ".pm"):
            continue
        text = hf.read(sf.FOLDER + t + ".pm").decode("utf8", "replace")
        b = re.findall(r"  \{\n?(.*?)\n?  \}", text, re.S) or re.findall(r"\{([^{}]*name = [^{}]*)\}", text)
        r = [rank((re.search(r'texture0 = "([^"]+)"', x) or ["", ""])[1], x, kinds, plan) for x in b]
        if len({x for x in r if x >= 0}) < 1 or sum(x >= 0 for x in r) < 2:
            continue
        model = TMP / (t + ".mdl")
        model.write_bytes(hf.read(sf.FOLDER + re.search(r'modeldata = "([^"]+)"', text)[1]))
        blocks[t] = (text, b)
        jobs.append(f"{model}\t{OUT / (t + '_rim.mdl')}\t{' '.join(map(str, r))}")
    (TMP / "jobs.txt").write_text("\n".join(jobs), encoding="utf8")
    if not names:
        for f in OUT.glob("*_rim.*"):
            f.unlink()
    run = subprocess.run([str(HERE / "cpp/bin/ground_edges.exe"), str(TMP / "jobs.txt"), str(max(2, os.cpu_count() // 2))], capture_output=True, text=True)
    made = {}
    for line in run.stdout.splitlines():
        if line.startswith("FAILED"):
            print(line)
            continue
        out, points, worn = line.split("\t")
        t = Path(out).name[:-len("_rim.mdl")]
        text, b = blocks[t]
        mats = []
        for i in map(int, worn.split()):
            x = re.sub(r'tec = "[^"]+"', 'tec = "pbr.%s"' % ("fringeground" if i in grounds.get(t, ()) else "fringe"), b[i])
            x = re.sub(r"\s*texture3 = \S+", "", x).rstrip()
            mats.append("  {\n" + x + '\n    texture3 = "tex/sf_ground.png"\n  }')
        bnd = re.search(r"bnd = \[[^\]]*\]", text)
        (OUT / (t + "_rim.pm")).write_text(f'return {{\nmodeldata = "{t}_rim.mdl"\n{bnd[0] if bnd else ""}\nmaterial = [\n' + "\n".join(mats) + "\n]\n}\n", encoding="utf8", newline="\n")
        made[t] = int(points)
    for f in TMP.glob("*.mdl"):
        f.unlink()
    have = sorted(f.name[:-len("_rim.pm")] for f in OUT.glob("*_rim.pm"))
    (PLUGIN / "RokuganGroundRims.sk").write_text("//\twritten by tools/ground_edges.py: the terrains whose grounds have a ragged rim (TERRAIN_rim.pm)\n::Rokugan.GROUND_RIMS <- {\n" + "".join(f"\t{t} = 1,\n" if re.fullmatch(r"[A-Za-z_]\w*", t) else f'\t["{t}"] = 1,\n' for t in have) + "};\n", encoding="utf8", newline="\n")
    size = sum(f.stat().st_size for f in OUT.glob("*_rim.mdl"))
    print(len(jobs), "terrains looked at,", len(made), "got a rim,", len(have), "in all,", round(size / 1e6), "MB; most points", sorted(made.items(), key=lambda k: -k[1])[:4], run.stderr[-300:])


if __name__ == "__main__":
    main(sys.argv[1:])
