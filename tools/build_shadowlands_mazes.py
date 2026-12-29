"""Rebuild the Shadowlands mazes (gen_maps.shadowlands_maze / deep_maze, 2026-12-22): the .bw worlds, the terrain
meshes (mNNN_march_maze / mNNN_deep_maze) and their rows in map.json and native_environment/index.json.

    ../venv/Scripts/python -X utf8 -E tools/build_shadowlands_mazes.py [dry] M171 M458 ...     (default M171-M177)

The materials and prop placements start from the maps as they were before the mazes (commit BASE), so it can be run
again after any change to the layout. `dry` only builds the worlds and compares the old layout with BASE.
"""
import sys, os, json, re, time, shutil, subprocess, zlib
from pathlib import Path
R = Path(__file__).resolve().parents[1]; S = R / "_art/preview/shadowlands_mazes"
BASE = "9dfa643f"
S.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(R / "tools")); sys.path.insert(0, str(R / "_art/sources/environment3d"))
import numpy as np, gen_maps as gm, engine_lock
import export_coast
import ast
from export_coast import Geometry


def _borrow(path, names):                               # those definitions only: the module itself needs scipy
    tree = ast.parse(path.read_text(encoding="utf-8"))
    tree.body = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in names)
                 or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") in names for t in n.targets))]
    ns = {"np": np, "Geometry": Geometry}
    exec(compile(tree, str(path), "exec"), ns)
    return ns


world_mesh = _borrow(R / "_art/sources/environment3d/build_kaiu_kit.py", ("world_mesh", "faces", "MATERIALS", "TILE_SCAN", "MATS"))["world_mesh"]


def surface(gm, m):                                     # build_shadowlands_march.surface (that module needs scipy)
    textures = {gm.SL_GROUND: "ochre_ash" if m.mid < "M400" else "waste_earth",      # tan floors, red walls: readable
                gm.SL_ASH: "waste_ash",
                gm.STONE: "waste_shale", gm.ROAD: "waste_trail", gm.TARSTAIN: "waste_taint", gm.POPPYF: "waste_taint",
                gm.TAR: "blackpitch", gm.EMBER: "waste_taint", gm.LAVA: "waste_shale"}
    import copy
    view = copy.copy(m)                                  # foul floor must not look like the red walls
    view.blk = m.blk.copy()
    h, w = m.sl_wall.shape
    wall = np.pad(m.sl_wall, ((gm.PAD_BOTTOM, m.d - gm.PAD_BOTTOM - h), (gm.PAD_X, m.w - gm.PAD_X - w)), mode="edge")
    foul = np.isin(m.blk, (gm.TARSTAIN, gm.EMBER, gm.POPPYF)) & ~wall
    if m.mid < "M400":
        foul[gm.PAD_BOTTOM + h - 3:] = False             # (the back cliff)
        textures[gm.SL_ASH] = "waste_earth"
    view.blk[foul] = 60000
    textures[60000] = "waste_ash"
    scene = world_mesh(gm, view, textures)
    scene.materials = ["waste_shale" if key == "cliff" else key for key in scene.materials]
    return scene


PACKS = R / "_tools/rpgcobo-tool/project/rtpacks"
ACTIVE = json.loads((PACKS / "active.json").read_text(encoding="utf-8"))


def read(key):                                          # a file out of the resource packs
    pak, off, size = ACTIVE["entries"][key][:3]
    with open(next(PACKS.glob("*/" + pak)), "rb") as f:
        f.seek(off)
        b = f.read(size)
    return zlib.decompress(b) if b[:2] in (b"x\x9c", b"x\xda", b"x\x01") else b


ENV = R / "_tools/rpgcobo-tool/project/resource/native_environment"
MAPS = [a for a in sys.argv[1:] if a.startswith("M")] or ["M%d" % i for i in range(171, 178)]
GIT = "_tools/rpgcobo-tool/project/"


def base(path):
    return subprocess.run(["git", "-C", str(R), "show", BASE + ":" + GIT + path], capture_output=True, check=True).stdout


BASEIX = json.loads(base("resource/native_environment/index.json"))
TOOL = Path(gm.BUILD_TOOL)

maze, deep = gm.shadowlands_maze, gm.deep_maze
new = {mid: gm.make(mid) for mid in MAPS}
gm.shadowlands_maze = gm.deep_maze = lambda m, ev: None
old = {mid: gm.make(mid) for mid in MAPS}
gm.shadowlands_maze, gm.deep_maze = maze, deep

jobs = []
for mid in MAPS:
    for tag, src in (("old", old), ("new", new)):
        row = src[mid][0].write()
        kept = row["cells"].replace("_cells.png", "_%s_cells.png" % tag)
        os.replace(TOOL / row["cells"], TOOL / kept)
        row["cells"] = kept
        row["out"] = "tmp/rt_mapgen/%s_%s.bw" % (mid, tag)
        jobs.append(row)
job = TOOL / "tmp/rt_mapgen/job.json"
log = S / "mapgen.log"
engine_lock.wait_free()
job.write_text(json.dumps({"maps": jobs}), encoding="utf8")
try:
    proc = engine_lock.launch([str(TOOL / "rpgcobo.exe"), "-testplay", "-map", MAPS[0], "[25,2,10,0]"], cwd=str(TOOL), log=str(log))
    t0 = time.time()
    while proc.poll() is None and time.time() - t0 < 150 and "RTMAPGEN done" not in log.read_text(errors="replace"):
        time.sleep(.3)
    engine_lock.stop(proc)
finally:
    job.unlink(missing_ok=True)
txt = log.read_text(errors="replace")
assert "RTMAPGEN done" in txt and "RTMAPGEN error" not in txt, txt[-2000:]
mapdata = TOOL / "project/data/mapdata"
for mid in MAPS:
    same = (TOOL / "tmp/rt_mapgen" / (mid + "_old.bw")).read_bytes() == base("data/mapdata/%s.bw" % mid)
    print(mid, "old rebuild matches shipped:", same)
if "dry" in sys.argv:
    sys.exit()

# ---- terrain meshes, under new names
stage = S / "stage"; (stage / "tex").mkdir(parents=True, exist_ok=True)
export_coast.STAGE = stage
index = json.loads((ENV / "index.json").read_text(encoding="utf-8"))
for mid in MAPS:
    index[mid] = json.loads(json.dumps(BASEIX[mid]))
    pm = read("resource/native_environment/%s.pm" % BASEIX[mid]["terrain"]).decode()
    table = {n: (t[4:], float(r)) for n, r, t in re.findall(r'name = "(\w+)".*?rough = ([\d.]+).*?"(tex/[^"]+)"', pm, re.S)}
    for tex, _ in table.values():
        (stage / "tex" / tex).touch()
    m = new[mid][0]
    mesh = surface(gm, m)
    if "kaiu_redwood" in mesh.materials and "kaiu_redwood" not in table:
        ix = [i for i, k in enumerate(mesh.materials) if k != "kaiu_redwood"]     # (the old ground mesh had none)
        cut = Geometry()
        for i in ix:
            cut.quad([mesh.vertices[v] for v in mesh.faces[i]], mesh.uvs[i], mesh.materials[i])
        print("   dropped", len(mesh.materials) - len(ix), "redwood quads")
        mesh = cut
    missing = set(mesh.materials) - set(table)
    for k in missing:                                   # a material this map did not use before
        for other in MAPS:
            p2 = read("resource/native_environment/%s.pm" % BASEIX[other]["terrain"]).decode()
            hit = {n: (t[4:], float(r)) for n, r, t in re.findall(r'name = "(\w+)".*?rough = ([\d.]+).*?"(tex/[^"]+)"', p2, re.S)}
            if k in hit:
                table[k] = hit[k]; (stage / "tex" / hit[k][0]).touch(); break
        else:
            raise SystemExit("no material %s for %s" % (k, mid))
    name = "%s_%s_maze" % (mid.lower(), "march" if mid < "M400" else "deep")
    export_coast.export(name, mesh, table)
    for ext in (".pm", ".mdl"):
        shutil.copyfile(stage / (name + ext), ENV / (name + ext))
    print(mid, name, len(mesh.faces), "quads", "added", missing or "")

    # placements: stand them on the new ground
    o = old[mid][0]
    row = index[mid]
    wall = np.zeros((m.d, m.w), bool)
    wall[gm.PAD_BOTTOM:gm.PAD_BOTTOM + m.sl_wall.shape[0], gm.PAD_X:gm.PAD_X + m.sl_wall.shape[1]] = m.sl_wall
    wz, wx = np.nonzero(wall)
    keep = []
    for p in row["placements"]:
        model, px, py, pz = p[0], p[1], p[2], p[3]
        cx, cz = int(px * 2), int(pz * 2)
        if any(k in model for k in ("bridge", "lava")) or not (0 <= cx < o.w and 0 <= cz < o.d):
            keep.append(p); continue
        if "poppy" in model and m.blk[cz, cx] != gm.POPPYF:
            continue
        nx, nz = cx, cz
        if any(k in model for k in ("tree", "cedar", "shards", "stump", "bones", "standard", "signal")) and not wall[cz, cx]:
            k = int(np.argmin((wx - cx) ** 2 + (wz - cz) ** 2))
            if (wx[k] - cx) ** 2 + (wz[k] - cz) ** 2 <= 64:
                nx, nz = int(wx[k]), int(wz[k])
        nxw, nzw = (nx * .5 + .25, nz * .5 + .25) if (nx, nz) != (cx, cz) else (px, pz)
        dy = (int(m.hgt[nz, nx]) - int(o.hgt[cz, cx])) * .5
        for key in ("watchfires", "poolLights"):
            for f in row.get(key, []):
                if "signal" in model and abs(f[0] - px) < .1 and abs(f[2] - pz) < .1:
                    f[0], f[1], f[2] = nxw, round(f[1] + dy, 4), nzw
        keep.append([model, round(nxw, 4), round(py + dy, 4), round(nzw, 4)] + p[4:])
    print("   placements", len(row["placements"]), "->", len(keep))
    row["placements"] = keep
    row["terrain"] = name
    if mid in ("M174", "M175", "M177"):
        from field_march import create
        terrain = ENV / (name + ".mdl")
        group = list(dict.fromkeys(mesh.materials)).index("kaiu_stone")
        rebuilt, trim = create(mid, terrain.read_bytes(), group)
        terrain.write_bytes(rebuilt)
        for key, payload in trim.items():
            (ENV / key).write_bytes(payload)
        row["placements"].append(["field_" + mid.lower() + "_ruins", 0., 0., 0., 1., 0.])
raw = (ENV / "index.json").read_bytes()
out = json.dumps(index, indent=2, ensure_ascii=b"\\u" in raw).encode("utf-8")
if raw.endswith(b"\n"):
    out += b"\n"
(ENV / "index.json").write_bytes(out)

for mid in MAPS:
    shutil.copyfile(TOOL / "tmp/rt_mapgen" / (mid + "_new.bw"), mapdata / (mid + ".bw"))
mjp = TOOL / "project/data/map.json"
raw = mjp.read_bytes()
mj = json.loads(raw)
def dump(o):
    b = json.dumps(o, indent=2, ensure_ascii=b"\\u" in raw).encode("utf-8")
    if b"\r\n" in raw: b = b.replace(b"\n", b"\r\n")
    return b + (b"\n" if raw.endswith(b"\n") else b"")
assert dump(mj) == raw, "map.json format differs"
for mid in MAPS:
    m, ev = new[mid]
    mj[mid]["size"] = [m.w, 64, m.d]
    assert set(ev.ev) == set(mj[mid]["event"])
    n = 0
    for k, e in ev.ev.items():
        if mj[mid]["event"][k]["pos"] != e["pos"]:
            mj[mid]["event"][k]["pos"] = e["pos"]; n += 1
    print(mid, "size", mj[mid]["size"], "events repositioned", n)
mjp.write_bytes(dump(mj))
