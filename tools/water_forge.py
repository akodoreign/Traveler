"""The living water: the ripple picture, and for every map with water a small picture that knows the way to the shore and the depth
(tools/cpp/water_forge.exe); plugin/rokugan/RokuganWater.sk and wave.skfx draw with them. -> remaster/out and
plugin/rokugan/RokuganWaterData.sk. Run it again after a map's ground, water or placements were changed.
    python -X utf8 -E tools/water_forge.py [MAP ...]"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from functools import lru_cache
import re
import subprocess
import sys

import numpy as np
from PIL import Image

import human_fit as hf
from borders import world

HERE = Path(__file__).resolve().parent
EXE = HERE / "cpp/bin/water_forge.exe"
WORK = Path("E:/TravelerStage/remaster")
ENV = "resource/native_environment/"
OUT, TMP = WORK / "out" / ENV / "tex", WORK / "water_tmp"
DATA = HERE.parent / "_tools/rpgcobo-tool/project/plugin/rokugan/RokuganWaterData.sk"
#  what kind of water a series of pictures is (the first that fits); the default is a river
KINDS = (("lava", r"lava|magma|oracle_ember|oracle_volcanic"), ("still", r"ink_silk"), ("chart", r"chart_roll"), ("blood", r"blood"), ("storm", r"storm|torii_"),
         ("paddy", r"paddy|terrace"), ("pond", r"pond|echo_pool|spring|clear_aqua|snake_den|swamp|kudo_pit|under_ice|cave|cavern|tidal_pool"),
         ("sea", r"^surf|sea|coast|swell|harbor|harbour|bay|tide|tortoise|kiku|inshore|gull|inlet|cove|crane_rolling|orochi|east_arena|war_sea|cvf"))
AFLOAT = r"water|fish|koi|boat|ship|barge|raft|skiff|junk|sampan|reed|lil(y|ies)|rice|grass|cattail|foam|wake|mist|flag|leaf|lotus|swan|duck|gull"


def kind_of(row):
    s = (row.get("waterSequence") or {}).get("prefix") or row.get("waterMode") or "surf"
    return next((k for k, w in KINDS if re.search(w, s)), "river")


@lru_cache(None)
def mesh_file(model):
    """the model's .mdl as a file on disk (newest: results before the game's)"""
    text = hf.read(f"{ENV}{model}.pm").decode("utf8", "replace")
    name = re.search(r'modeldata = "([^"]+)"', text)[1]
    out = TMP / name
    out.write_bytes(hf.read(ENV + name))
    return out


def job(m, row, border):
    # Arenas, title and hidden grids have no entry in blocks.npz.
    # Never rasterize the hidden tide-gate collision helpers as islands.
    b = None if row.get("hideStockScenery") or m in ("M212", "M236") else world.blocks(m)
    size = world.MAPS[m]["size"]
    lines, W, D = [], size[0] / 2, size[2] / 2
    water = hf.Mesh(mesh_file(row["water"]).read_bytes()).points
    lo, hi = water.min(0), water.max(0)
    for r in border.get("s", []):
        p = hf.Mesh(mesh_file(r[0]).read_bytes()).points
        lo, hi = np.minimum(lo, p.min(0)), np.maximum(hi, p.max(0))
    if row.get("hideStockScenery") and row.get("terrain"):
        p = hf.Mesh(mesh_file(row["terrain"]).read_bytes()).points
        W, D = max(W, p[:, 0].max()), max(D, p[:, 2].max())
    x0, z0, x1, z1 = max(lo[0]-3, -24.), max(lo[2]-3, -24.), min(hi[0]+3, W + 24.), min(hi[2]+3, D + 24.)
    if not x1 > x0 or not z1 > z0:
        raise ValueError(f"{m}: the water is entirely outside the playable grid")
    cells = int(np.clip((x1 - x0) * 9, 64, 1024))
    if (z1 - z0) / (x1 - x0) * cells > 1024:
        cells = int(1024 * (x1 - x0) / (z1 - z0))
    lines.append(f"rect {x0:.3f} {z0:.3f} {x1 - x0:.3f} {z1 - z0:.3f} {cells}")
    lines += [f"water {mesh_file(row['water'])}"] + [f"water {mesh_file(r[0])}" for r in border.get("s", [])]
    if row.get("terrain"):
        lines.append(f"land {mesh_file(row['terrain'])}")
    if b is not None:
        f = TMP / f"{m}.blocks"
        f.write_bytes(np.clip(b["top"], 0, 255).astype("u1").tobytes())
        lines.append(f"blocks {f} {b['W']} {b['D']}")
    lines += [f"land {mesh_file(r[0])}" for r in border.get("m", []) if r[0] == f"bdr_{m}"]
    for p in row.get("placements", []):
        if re.search(AFLOAT, p[0]) or not (x0 - 4 < p[1] < x1 + 4 and z0 - 4 < p[3] < z1 + 4):
            continue
        try:
            lines.append("thing %s %.3f %.3f %.3f %.3f %.4f" % (mesh_file(p[0]), *p[1:6]))
        except (KeyError, FileNotFoundError, TypeError, OSError):
            pass
    (TMP / f"{m}.txt").write_text("\n".join(lines).replace("\\", "/"), encoding="utf8")
    n, h = cells, max(8, round((z1 - z0) / ((x1 - x0) / cells)))
    return [x0, z0, x1 - x0, h * (x1 - x0) / n]


def main(only):
    TMP.mkdir(exist_ok=True)
    mesh_file.cache_clear()
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run([EXE, "ripple", TMP / "ripple.png", "512"], check=True)
    Image.open(TMP / "ripple.png").convert("RGB").save(OUT / "nw_ripple.png", optimize=True)
    index = hf.table("native_environment/index.json")
    maps, border = index.get("maps", index), hf.table("native_environment/borders.json")
    todo = {m: r for m, r in sorted(maps.items()) if isinstance(r, dict) and r.get("water")}
    rows = {}
    if only and DATA.exists():
        rows = {k: v for k, v in re.findall(r'\["(M\d+)"\] = (\{.*\})', DATA.read_text(encoding="utf8"))}
    for m, r in todo.items():
        if only and m not in only:
            continue
        kind, rect = kind_of(r), None
        if kind not in ("lava", "still", "chart", "blood"):
            rect = job(m, r, border.get(m) or {})
        rows[m] = '{ kind = "%s"%s }' % (kind, "" if rect is None else ", rect = [%.3f, %.3f, %.3f, %.3f]" % tuple(rect))

    def one(m):
        r = subprocess.run([EXE, "shore", TMP / f"{m}.png", TMP / f"{m}.txt"], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"{m}: {r.stderr}")
        Image.open(TMP / f"{m}.png").convert("RGB").save(OUT / f"nw_{m}.webp", lossless=True, method=4)
        return m, r.stdout.strip()
    with ThreadPoolExecutor(4) as pool:
        for m, s in pool.map(one, [m for m in rows if "rect" in rows[m] and (not only or m in only)]):
            print(m, rows[m].split('"')[1], s)
    DATA.write_text("//\twritten by tools/water_forge.py: what kind of water a map has, and the ground its picture nw_<map>.webp covers (x, z, width, depth)\n"
                    "::Rokugan.WATERS <- {\n" + "".join(f'\t["{k}"] = {v},\n' for k, v in sorted(rows.items())) + "};\n", encoding="utf8", newline="\n")
    print(len(rows), "maps with water")


if __name__ == "__main__":
    main(sys.argv[1:])
