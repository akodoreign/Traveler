"""Block-built cliffs of whole maps become weathered rock (tools/cpp/rock_weather.cpp). The blocks they are made from stay in remaster/rock_in, so it can
run again.      venv/Scripts/python -X utf8 -E tools/rock_weather.py [TERRAIN ...]      then tools/ground_edges.py for the rims"""
import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
from borders import world
import human_fit as hf
from terrain_sample import heights
import surface_forge as sf

HERE = Path(__file__).resolve().parent
WORK = HERE.parent.parent / "remaster"
OUT = WORK / "out/resource/native_environment"
IN = WORK / "rock_in"
BLOCKS = r"_(march|deep)_maze_lit$|_isawa_ridge_voxels$|^m391_autumn_valley$|^m383_dragon_mountain$"
ROCK = r"rock|cliff|taint|earth|ash|slate|shale|stone|ridge|scree|sand|soil|snow|ice|basalt|bank|recess|pitch|granite|bluff|ground|moss|grass|meadow|trail|path"


def main(names):
    maps = json.loads(hf.read(sf.FOLDER + "index.json"))
    maps = maps.get("maps", maps)
    alls = {t for v in maps.values() for t in (v.get("terrain") if isinstance(v.get("terrain"), list) else [v.get("terrain")]) if t}
    IN.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = []
    for t in names or sorted(t for t in alls if re.search(BLOCKS, t)):
        text = hf.read(sf.FOLDER + t + ".pm").decode("utf8", "replace")
        model = re.search(r'modeldata = "([^"]+)"', text)[1]
        if not (IN / model).exists():
            (IN / model).write_bytes(hf.read(sf.FOLDER + model))
        tex = [(re.search(r'texture0 = "tex/([^"]+)"', b) or ["", ""])[1] for b in re.findall(r"  \{\n?(.*?)\n?  \}", text, re.S)]
        flags = " ".join(str(int(bool(re.search(ROCK, x)) and not re.search("blackpitch|kaiu|wood|trim|steps", x))) for x in tex)
        if "_maze_lit" in t:
            # The rock layer of the source model tells us which columns to
            # weather. Neighbouring floor and navigability come from the grid.
            m = t[:4].upper()
            b = world.blocks(m)
            slot = next(i for i, x in enumerate(tex) if "waste_taint" in x)
            mesh = hf.Mesh((IN / model).read_bytes())
            surface = heights(mesh, [slot], b["W"], b["D"])
            mask = np.isfinite(surface)
            assert np.max(abs(surface[mask] - b["top"][mask]*.5)) < .1
            # Hidden helper cells (notably the arrow in M460) have no source
            # surface. Reconstruct only missing floor patches at authored height.
            visible = heights(mesh, range(len(mesh.faces)), b["W"], b["D"])
            missing = (~np.isfinite(visible)) | (b["reach"] & (visible < b["top"]*.5 - .075))
            field = IN / (m + ".field")
            field.write_bytes(f"{b['W']} {b['D']} {slot}\n".encode() + b"".join(
                a.astype("u1").tobytes() for a in (b["top"] * mask, b["reach"], b["top"], missing)))
            flags = "maze:" + str(field)
        jobs.append(f"{IN / model}\t{OUT / model}\t{flags}")
    (WORK / "rock_jobs.txt").write_text("\n".join(jobs), encoding="utf8")
    run = subprocess.run([str(HERE / "cpp/bin/rock_weather.exe"), str(WORK / "rock_jobs.txt"), "2"], capture_output=True, text=True)
    print("\n".join(line.replace(str(OUT), "") for line in run.stdout.splitlines()), run.stderr[-300:])
    run.check_returncode()


if __name__ == "__main__":
    main(sys.argv[1:])
