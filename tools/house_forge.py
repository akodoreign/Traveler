"""The carpenter of the border houses: takes the plans of tools/build_borders.py (town houses, shops, halls, walls, gates, turrets, the
eaves of the cut-away rooms bdh_*, the castles' roofs bdr_keep_*) and builds them anew with tools/cpp/house_forge.exe: round tiles
in columns, rafters, layered ridges with ogre tiles, timber frames, lattice windows, sliding doors, verandas on their stones.
Names, outlines, surfaces and pictures stay as build_borders made them. Results: remaster/out.

    python -X utf8 -E tools/house_forge.py paint             the tiles: bdr_roof_*, bdr_ridge_*, bdr_gold with relief and shine
    python -X utf8 -E tools/house_forge.py build [pieces|rooms|castles]
    python -X utf8 -E tools/house_forge.py sheet NAME m1,m2 [--turn 60 --tilt 20]"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

import build_borders as bb
from borders import castle, kit, paint, pieces, room, world

HERE = Path(__file__).resolve().parent
EXE = HERE / "cpp/bin/house_forge.exe"
WORK = Path("E:/TravelerStage/remaster")
ENV = "resource/native_environment"
OUT, TMP = WORK / "out" / ENV, WORK / "house_tmp"
JOBS = []


def run(*a):
    r = subprocess.run([str(EXE), *map(str, a)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr or "house_forge failed")
    return r.stdout


# ------------------------------------------------------------------------------------------------ plans instead of meshes
class Plan:
    def __init__(self):
        self.lines, self.parts = [], {}

    def say(self, word, *a):
        flat = []
        for v in a:
            flat += list(v) if isinstance(v, (tuple, list, np.ndarray)) else [v]
        self.lines.append(" ".join([word] + [v if isinstance(v, str) else "%.4f" % float(v) if not isinstance(v, bool) else str(int(v)) for v in flat]))

    def box(self, mat, x0, x1, y0, y1, z0, z1, s=2., col=None, faces="nsewt"):
        self.say("box", mat, x0, x1, y0, y1, z0, z1, s, faces)

    def quad(self, mat, p, uv=None, col=(255, 255, 255)):                   # (only the yards' ground is laid this way)
        p = np.asarray(p, float)
        self.say("ground", mat, p[:, 0].min(), p[:, 0].max(), p[:, 2].min(), p[:, 2].max(), p[0, 1], 2.4, col)


def slope(g, p0, p1, q1, q0, sag=.10, n=4, mat="roof", col=None):
    g.say("slope", p0, p1, q1, q0, sag, n)


def ridge(g, a, b, r=.16, ends=True, gold=False):
    g.say("ridge", a, b, r, bool(ends), bool(gold))


def horn(g, p, d, r, mat):
    g.say("horn", p, d, r, mat)


def fish(g, p, d, h=.9):
    g.say("fish", p, d, h)


def gable(g, x0, x1, z0, z1, y0, rise, axis="x", over=.45, gold=False, ends=True, fishes=False):
    g.say("gable", x0, x1, z0, z1, y0, rise, axis, over, bool(gold), bool(ends), bool(fishes))


def walls(g, x0, x1, z0, z1, y0, y1, faces="nsew", post=2., windows=True, skirt=.0, front=False):
    g.say("walls", x0, x1, z0, z1, y0, y1, faces, post, bool(windows), skirt, bool(front))


def hall(g, x0, x1, z0, z1, y0, h, rise, axis=None, stone=0., faces="nsew", gold=False, fishes=False, over=.6, windows=True, deck=.62):
    """as kit.hall, with a sliding door in the middle of its south side and a veranda before it"""
    axis = axis or ("x" if x1 - x0 >= z1 - z0 else "z")
    door = bool(stone) and "s" in faces and windows and h < 5
    if stone:
        g.box("stone", x0 - .25, x1 + .25, y0 - .2, y0 + stone, z0 - .25, z1 + .25, s=2.6, faces=faces + "t")
    walls(g, x0, x1, z0, z1, y0 + stone, y0 + stone + h, faces, windows=windows, front=door)
    if door and stone < .8:
        n = max(1, round((x1 - x0) / 2.))
        mid = n // 2 if n % 2 else n // 2 - 1
        g.say("veranda", x0 - .05, x1 + .05, z0, y0, stone + .035, deck, x0 + (x1 - x0) * (mid + .5) / n)
    gable(g, x0, x1, z0, z1, y0 + stone + h, rise, axis, over=over, gold=gold, fishes=fishes)


def lantern(g, x, y, z, s=1.):
    g.say("lantern", x, y, z, s)


def house():
    g = Plan()
    hall(g, -2.8, 2.8, -2., 2., 0, 2.2, 1.6, "x", stone=.25, over=.55)
    g.say("noren", -.86, .86, 1.52, 1.96, -2.17)
    return g


def shop():
    g = Plan()
    hall(g, -3.8, 3.8, -1.9, 1.9, 0, 2.7, 1.7, "x", stone=.25, over=.5, deck=1.0)
    slope(g, (3.9, 2.15, -1.9), (-3.9, 2.15, -1.9), (-4.1, 1.62, -3.1), (4.1, 1.62, -3.1), n=2, sag=.02)
    for x in (-3.7, -1.25, 1.25, 3.7):
        g.box("wood", x - .06, x + .06, .28, 1.62, -2.99, -2.87, s=1.5)
    g.box("wood", -3.8, 3.8, 1.54, 1.64, -2.98, -2.88, s=1.5)
    for a, b in ((-3.55, -1.4), (1.4, 3.55)):
        g.say("noren", a, b, 1.10, 1.5, -2.93)
    return g


OURS = dict(slope=slope, ridge=ridge, horn=horn, fish=fish, gable=gable, walls=walls, hall=hall, lantern=lantern, Mesh=Plan)
for part in (kit, castle, pieces, room):
    for k, f in OURS.items():
        if hasattr(part, k):
            setattr(part, k, f)
pieces.ALL.update(house=house, shop=shop)


# ------------------------------------------------------------------------------------------------ what they wear
def dress():
    """the relief and shine that tools/surface_forge.py gives these pictures"""
    import surface_forge as sf
    out = {}
    for t, p in sf.plan().items():
        name = t.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        a = (f"tex/{name}_sfn.png", f"tex/{name}_sfs.png") if p[0] == "relief" else tuple(f"tex/sf_{p[0]}{p[1]}{'t' * p[2]}_{q}.png" for q in "ns")
        out[t] = a if all((WORK / "out" / ENV / x).exists() for x in a) else None
    return out


def pm(mdl, box, order, look, maps):
    lo, hi = np.array(box[:3]), np.array(box[3:])
    b = [round(float(v), 4) for v in np.concatenate(((lo + hi) / 2, np.maximum((hi - lo) / 2, .02)))]
    rows = []
    for m in order:
        t, rough = look[m]
        if m in ("roof", "ridge", "gold"):
            two = (f"tex/hf_{m}_n.webp", f"tex/hf_{m}_s.webp")
        else:
            two = maps.get("tex/" + t)
        keys = [f'name = "{m}"', 'tec = "pbr.basic"', "mtype = 0", "basecol = 0xffffffff", f"rough = {1.0 if two else rough}", f"metal = {1.0 if two else 0.0}", "mparam = 0xff000000",
                f"texmap = {'0x00020300' if two else 0}", f'texture0 = "tex/{t}"', f'texture1 = "{two[0]}"' if two else "texture1 = null", f'texture2 = "{two[1]}"' if two else "texture2 = null"]
        rows.append("  {\n" + "\n".join("    " + k for k in keys) + "\n  }")
    return "return {\nmodeldata = \"%s.mdl\"\nbnd = %s\nmaterial = [\n%s\n]\n}\n" % (mdl, b, "\n".join(rows))


def shipped():
    """number -> name of the rooms' frames as they are in the game (borders.json knows them by name)"""
    import human_fit as hf
    names = {n.rsplit("/", 1)[1][:-4] for n in hf.packs()[1] if "/bdh_" in n and n.endswith(".mdl")} | {p.stem for p in (hf.PROJECT / ENV).glob("bdh_*.mdl")}
    return {int(n.rsplit("_", 1)[1]): n for n in names}


FRAMES, SHIPPED = [0], {}
_frame = room.frame


def frame(w, d, *a):
    """(a room whose drawn ground was remade since measures a hand wider or narrower: the old measure counts)"""
    k = SHIPPED[FRAMES[0]].split("_")
    FRAMES[0] += 1
    w, d = (v if round(v * 10) == int(q) else int(q) / 10 for v, q in ((w, k[1]), (d, k[2])))
    return _frame(w, d, *a)


def put(name, plan, looks):
    if isinstance(plan, Plan):                                              # (a lot of ground is no carpenter's work)
        if name.startswith("bdh_"):
            name = SHIPPED[int(name.rsplit("_", 1)[1])]
        JOBS.append((name, plan, looks))


def build(what=()):
    TMP.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    bb.put = put
    bb.land = lambda m, *a, **k: bb.ROWS.setdefault(m, {})
    bb.light = lambda name: "bdt"
    SHIPPED.update(shipped())
    bb.room.frame = frame
    bb.room.lot = lambda look: None
    world.blocks("M099")
    bb.castle_floors()
    bb.castle_yards()
    if not what or "rooms" in what or "pieces" in what:
        bb.rooms()
    maps, total = dress(), 0
    kind = lambda n: "rooms" if n.startswith("bdh") else "castles" if n.startswith("bdr") else "pieces"

    def one(job):
        name, plan, looks = job
        (TMP / f"{name}.txt").write_text("\n".join(plan.lines), encoding="utf8")
        order, n, box = run("build", OUT / f"{name}.mdl", TMP / f"{name}.txt").split("|")
        for suffix, look in looks.items():
            (OUT / f"{name}{suffix}.pm").write_text(pm(name, [float(v) for v in box.split()], order.split(), look, maps), encoding="utf8", newline="\n")
        return name, int(n), len(looks)
    with ThreadPoolExecutor(4) as pool:
        for name, n, k in pool.map(one, [j for j in JOBS if not what or kind(j[0]) in what]):
            total += k
            print("%-24s %6d triangles, %d looks" % (name, n, k))
    print(total, "models")


def pictures():
    TMP.mkdir(exist_ok=True)
    (OUT / "tex").mkdir(parents=True, exist_ok=True)
    for c, rgb in paint.ROOFS.items():
        if c == "thatch":
            continue
        for k, f in (("roof", 1.04), ("ridge", .92)):
            run("paint", TMP / f"{k}_{c}", k, "#%02x%02x%02x" % tuple(int(min(255, v * f)) for v in rgb), 3)
            Image.open(TMP / f"{k}_{c}_srgb.png").convert("RGB").quantize(256, dither=Image.Dither.NONE).save(OUT / f"tex/bdr_{k}_{c}.png", optimize=True)
    run("paint", TMP / "gold_x", "gold", "#f6c248", 3)
    Image.open(TMP / "gold_x_srgb.png").convert("RGB").save(OUT / "tex/bdr_gold.png", optimize=True)
    for k, c in (("roof", "crane"), ("ridge", "crane"), ("gold", "x")):
        Image.open(TMP / f"{k}_{c}_normal.png").convert("RGB").save(OUT / f"tex/hf_{k}_n.webp", quality=92, method=5)
        Image.open(TMP / f"{k}_{c}_shine.png").convert("RGB").save(OUT / f"tex/hf_{k}_s.webp", quality=88, method=5)
    print("tiles painted")


def sheet(name, models, look="crane", turn=-60, tilt=18, w=640, h=520, per=3):
    """a look without the game (the viewer of nature_forge)"""
    import re
    shots = []
    for m in models:
        text = next(OUT.glob(f"{m}_{look}.pm"), None) or next(OUT.glob(f"{m}_*.pm"))
        wear = []
        for n, t in re.findall(r'name = "(\w+)".*?texture0 = "tex/([^"]+)"', text.read_text(encoding="utf8"), re.S):
            k = n if n in ("roof", "ridge", "gold") else None
            t = TMP / t if False else OUT / "tex" / t
            if not t.exists():
                import human_fit as hf
                t = TMP / t.name
                t.write_bytes(hf.read(f"{ENV}/tex/{t.name}"))
            wear.append(f"{t},{TMP / f'{k}_{dict(gold='x').get(k, 'crane')}_normal.png' if k else ''},wood")
        r = subprocess.run([HERE / "cpp/bin/nature_forge.exe", "view", TMP / f"v_{m}.png", str(w), str(h), str(turn), str(tilt), "0", OUT / re.search(r'modeldata = "([^"]+)"', text.read_text(encoding="utf8"))[1], *wear], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stderr)
        shots.append(Image.open(TMP / f"v_{m}.png").convert("RGB"))
    page = Image.new("RGB", (w * per, h * -(-len(shots) // per)))
    for i, s in enumerate(shots):
        page.paste(s, (i % per * w, i // per * h))
    page.save(HERE.parent / f"_art/preview/studio/{name}.png")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "paint":
        pictures()
    if not a or a[0] == "build":
        build(a[1:])
    if a and a[0] == "sheet":
        o = dict(zip(a[3::2], a[4::2]))
        sheet(a[1], a[2].split(","), o.get("--look", "crane"), float(o.get("--turn", -60)), float(o.get("--tilt", 18)), int(o.get("--w", 640)), int(o.get("--h", 520)), int(o.get("--per", 3)))
