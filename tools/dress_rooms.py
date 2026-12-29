"""Shops, inns and the other cut-away rooms (gen_maps interior()). The door frame at the front edge stood seven blocks
high, so from the camera it hid the counter and the shopkeeper; some inns had lost their back wall and showed the sky;
and every room was the same bare box. For each room: the frame is taken out of the mesh (NAME_rs1_room, the old one stays
in the packs), a paper lamp stands where its posts still block the way, a missing back wall is put back, and shops and
inns get wall shelves of goods, chests, sake barrels, hanging scrolls, lanterns, and a crest rug in the town's clan
colours. All of it hugs the walls or lies flat; nothing blocks a step.

../venv/Scripts/python -X utf8 -E tools/dress_rooms.py            (needs _art/sources/environment3d)"""
import json
from math import sin
from pathlib import Path
import re
import shutil
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brighten_dungeons as Packs                                           # noqa: E402  (read(): loose file or pack)
import build_mini3d as B                                                    # noqa: E402
import dress_castles as D                                                   # noqa: E402
import gen_maps as gm                                                       # noqa: E402

ENV = B.ENV
def finish_floor(pm):
    # In the two Crane studies the only accent faces are the two
    # half-metre blocks on the entry ramp. The old lacquer strips
    # read as disconnected white bars once the gate was removed.
    start = pm.index('name = "castle_rs1_crane_accent"')
    end = pm.index("}", start)
    floor = pm.index('name = "castle_rs1_crane_floor"')
    finish = pm[pm.index("texture0 =", floor):pm.index("}", floor)]
    return pm[:pm.index("texture0 =", start)] + finish + pm[end:]


FRAMES = {}                                                                 # map -> (left post, right post, z) in cells
TOWNS = {"crab": "Hoshi-no-Ichi|Yasuki", "crane": "Pleasant Eaves|Garden Under|Crane Port|Temples of the Sun|Kyuden Doji", "lion": "Hiruto|Shiro Akodo|Honored Treaty|Wounded Lion",
         "phoenix": "Coast Temple|Kamatori|Kyuden Isawa", "scorpion": "Shutai|Kudo|Hisatu Kensu|Bayushi", "dragon": "Zumiki|Shioden|Dragon Mountain|Shiro Kitsuki",
         "unicorn": "Buried Leaves|Perfume Petal|Yotomo|Shiro Iuchi", "mantis": "Isle of Silk|Tortoise Island"}      # the others belong to no clan


def watch_doorways():
    old = gm.doorway

    def doorway(m, x, z, floor=1):
        FRAMES[m.mid] = (max(1, x - 3), min(m.w - 2, x + 3), z, floor)
        return old(m, x, z, floor)
    gm.doorway = doorway


def cut_frame(raw, x0, x1, z, floor):
    """sink every quad of the frame (cells x0..x1, row z, above the floor) below the ground"""
    b = bytearray(raw)
    n, p = b[9], 14
    role, kind, _, width, _, _, _, count = struct.unpack(">6BII", b[p:p + 14])
    assert (role, kind, width) == (0, 1, 3)
    p += 14
    v = np.frombuffer(bytes(b[p:p + 12 * count]), ">f4").reshape(-1, 3).copy()
    if count % 4:
        return None, 0, v
    q = v.reshape(-1, 4, 3)
    e = .02
    inside = (q[..., 0] > x0 / 2 - e) & (q[..., 0] < (x1 + 1) / 2 + e) & (q[..., 2] > z / 2 - e) & (q[..., 2] < (z + 1) / 2 + e) & (q[..., 1] > (floor + 1) / 2 - e)
    gone = inside.all(1) & (q[..., 1].max(1) > (floor + 1) / 2 + .1)
    before = v.copy()
    q[gone, :, 1] = .3
    b[p:p + 12 * count] = v.astype(">f4").tobytes()
    return bytes(b), int(gone.sum()), before


GOODS = {"g_red": (206, 48, 44), "g_blue": (44, 96, 190), "g_green": (52, 150, 84), "g_gold": (244, 190, 60), "g_violet": (134, 66, 178), "g_cream": (246, 232, 204), "g_teal": (30, 158, 160),
         "g_orange": (238, 122, 36)}


def pictures():
    B.pictures()
    for i, (k, c) in enumerate(GOODS.items()):
        B.save(k, B.tint(900 + i, tuple(int(x * .84) for x in c), tuple(min(255, int(x * 1.08)) for x in c)))
    s = Image.new("RGB", (512, 512), (232, 200, 140))                       # a straw-wrapped sake barrel's side
    d = ImageDraw.Draw(s)
    for x in range(0, 512, 8):
        d.line([(x, 0), (x, 511)], fill=(212, 176, 112), width=2)
    for y in (60, 440):
        for k in range(0, 512, 32):
            d.line([(k, y - 14), (k + 32, y + 14)], fill=(150, 108, 56), width=7)
            d.line([(k + 32, y - 14), (k, y + 14)], fill=(150, 108, 56), width=7)
    for cx, c in ((128, (200, 40, 40)), (384, (30, 90, 180))):
        d.ellipse((cx - 92, 158, cx + 92, 342), fill=c)
        d.ellipse((cx - 62, 188, cx + 62, 312), fill=(246, 236, 214))
        d.ellipse((cx - 34, 216, cx + 34, 284), fill=c)
    B.save("barrel", np.asarray(s, float))
    for i, (ink, sun) in enumerate((((60, 70, 90), (220, 60, 44)), ((40, 110, 90), (246, 190, 70)), ((150, 60, 50), (250, 240, 220)))):   # hanging scrolls
        s = Image.new("RGB", (256, 640), ((52, 74, 130), (120, 40, 60), (44, 100, 84))[i])
        d = ImageDraw.Draw(s)
        d.rectangle((26, 90, 229, 549), fill=(250, 240, 216))
        d.ellipse((130, 130, 200, 200), fill=sun)
        for k in range(3):
            f = .35 + .25 * k
            c = tuple(int(250 - (250 - x) * f) for x in ink)
            d.polygon([(26, 549)] + [(x, 330 + 60 * k + 44 * sin(x / 38. + k * 2 + i)) for x in range(26, 230, 6)] + [(229, 549)], fill=c)
        d.rectangle((0, 0, 255, 14), fill=(90, 60, 34))
        d.rectangle((0, 626, 255, 639), fill=(90, 60, 34))
        B.save("scroll%d" % i, np.asarray(s, float))
    s = Image.new("RGB", (512, 256), (250, 240, 214))                       # paper screens for the walls that were gone
    d = ImageDraw.Draw(s)
    for x in range(0, 512, 64):
        d.line([(x, 0), (x, 255)], fill=(150, 108, 66), width=6)
    for y in (0, 85, 170, 252):
        d.line([(0, y), (511, y)], fill=(150, 108, 66), width=6)
    B.save("shoji", np.asarray(s, float))


def jar(g, x, y, z, m, s=1.):
    B.lathe(g, [(.07 * s, 0), (.12 * s, .06 * s), (.13 * s, .15 * s), (.08 * s, .24 * s), (.06 * s, .27 * s), (.085 * s, .30 * s), (.001, .30 * s)], m, 10, at=(x, y, z))


def shelf(g, x0, x1, y, z, rng, keys):
    """a board on the back wall with goods standing on it (y = the wall's face, they stick out towards the camera)"""
    B.box(g, x0, x1, y - .36, y, z - .05, z, "wood")
    for x in (x0 + .12, x1 - .12):
        B.box(g, x - .03, x + .03, y - .30, y, z - .22, z - .05, "dark")
    x = x0 + .16
    while x < x1 - .14:
        m, k = keys[int(rng.integers(len(keys)))], int(rng.integers(4))
        if k == 0:
            jar(g, x, y - .18, z, m, float(rng.uniform(.9, 1.15)))
            x += .30
        elif k == 1:                                                        # bolts of cloth
            for j in range(3):
                B.box(g, x - .10, x + .24, y - .30, y - .06, z + j * .10, z + j * .10 + .09, keys[(keys.index(m) + j) % len(keys)])
            x += .44
        elif k == 2:                                                        # lacquer boxes
            B.box(g, x - .10, x + .12, y - .29, y - .07, z, z + .20, m)
            B.box(g, x - .11, x + .13, y - .30, y - .06, z + .20, z + .24, "gold")
            x += .32
        else:                                                               # a bowl of fruit or sweets
            B.lathe(g, [(.05, 0), (.13, .07), (.14, .10), (.001, .10)], "lacquer", 10, at=(x, y - .18, z))
            for a in range(4):
                B.lathe(g, [(.045, -.0), (.05, .04), (.03, .08), (.001, .09)], m, 7, at=(x + .055 * (1 if a % 2 else -1), y - .18 + .05 * (1 if a > 1 else -1), z + .09))
            x += .33


def tansu(g, x0, x1, y, h, facing=-1):
    """a chest of drawers against the back wall"""
    B.box(g, x0, x1, y - .42, y, 1., 1. + h, "wood")
    B.box(g, x0 - .03, x1 + .03, y - .45, y, 1. + h, 1. + h + .05, "dark")
    n = max(2, round((x1 - x0) / .5))
    for r in range(2):
        for i in range(n):
            a, b = x0 + (i + .06) * (x1 - x0) / n, x0 + (i + .94) * (x1 - x0) / n
            z0, z1 = 1. + (r + .08) * h / 2, 1. + (r + .92) * h / 2
            B.box(g, a, b, y - .445, y - .42, z0, z1, "dark")
            B.box(g, a + .02, b - .02, y - .46, y - .44, z0 + .02, z1 - .02, "wood")
            B.box(g, (a + b) / 2 - .05, (a + b) / 2 + .05, y - .485, y - .46, (z0 + z1) / 2 - .015, (z0 + z1) / 2 + .015, "gold")


def barrels(g, x, y):
    for dx, dz in ((0, 0), (.56, 0), (.28, .5)):
        B.lathe(g, [(.25, 0), (.27, .12), (.27, .38), (.25, .5), (.001, .5)], "barrel", 16, at=(x + dx, y, 1. + dz))


def lantern(g, x, y, z, m):
    B.box(g, x - .008, x + .008, y - .008, y + .008, z + .42, z + .62, "dark")
    B.lathe(g, [(.07, 0), (.17, .06), (.20, .19), (.17, .33), (.07, .39), (.001, .39)], m, 12, at=(x, y, z))
    B.lathe(g, [(.075, -.03), (.075, .0), (.001, .0)], "dark", 10, at=(x, y, z))
    B.lathe(g, [(.075, .39), (.075, .43), (.001, .43)], "dark", 10, at=(x, y, z))


def andon(g, x, y):
    """a standing paper lamp, on the cell where the door post still blocks the way"""
    B.box(g, x - .20, x + .20, y - .20, y + .20, 1., 1.07, "dark")
    B.box(g, x - .155, x + .155, y - .155, y + .155, 1.12, 1.74, "paper")
    for a in (-1, 1):
        for b in (-1, 1):
            B.box(g, x + a * .17 - .02, x + a * .17 + .02, y + b * .17 - .02, y + b * .17 + .02, 1.07, 1.82, "dark")
    B.box(g, x - .20, x + .20, y - .20, y + .20, 1.80, 1.84, "dark")


def room(name, clan, kind, x0, x1, y0, y1, posts, front, wall, seed):
    """x0..x1, y0..y1 = the floor inside the walls in metres (y1 = the back wall's face)"""
    g, rng = B.Geometry(), np.random.default_rng(seed)
    if wall:                                                                # the back wall that was gone
        # The low window behind Miyako faces the garden. Leave a real
        # opening in the shoji and a clear landing on the sill for the bird.
        if name == "room_m218":
            for left, right, top in ((x0 - .5, 8., 3.), (8., 11., 1.68), (11., x1 + .5, 3.)):
                B.box(g, left, right, y1, y1 + .5, .5, top, "shoji", s=2.)
        else:
            B.box(g, x0 - .5, x1 + .5, y1, y1 + .5, .5, 3.0, "shoji", s=2.)
        for x in np.arange(x0 - .5, x1 + .51, 1.5):
            if name == "room_m218" and 8. < x < 11.:
                continue
            B.box(g, x - .12, x + .12, y1 - .04, y1 + .54, .5, 3.02, "dark")
        B.box(g, x0 - .5, x1 + .5, y1 - .05, y1 + .55, 3.0, 3.5, "dark")
        B.box(g, x0 - .5, x1 + .5, y1 - .05, y1, 1., 1.35, "wood")
    for x in posts:
        andon(g, x, front)
    if kind:
        keys = list(GOODS)
        rng.shuffle(keys)
        keys = keys[:5]
        w = x1 - x0
        cloth = "banner_" + clan
        for x in (x0 + w * .5 - .62, x0 + w * .5 + .62):                    # two banners behind the counter
            B.box(g, x - .54, x + .54, y1 - .10, y1 - .05, 2.92, 2.98, "dark")
            g.quad([(x - .48, y1 - .08, 1.55), (x + .48, y1 - .08, 1.55), (x + .48, y1 - .08, 2.94), (x - .48, y1 - .08, 2.94)], [(0, .1), (1, .1), (1, 1), (0, 1)], cloth)
        if kind == "shop":
            for a, b in ((x0 + .25, x0 + w * .5 - 1.4), (x0 + w * .5 + 1.4, x1 - .25)):
                shelf(g, a, b, y1, 2.05, rng, keys)
                shelf(g, a, b, y1, 2.62, rng, keys)
                m = (a + b) / 2
                tansu(g, a + .1, min(m + .3, b - 1.2), y1, .72)
                barrels(g, b - .78, y1 - .28)
        else:
            for i, x in enumerate((x0 + .8, x0 + w * .5 - 1.75, x0 + w * .5 + 1.75, x1 - .8)):
                g.quad([(x - .34, y1 - .06, 1.35), (x + .34, y1 - .06, 1.35), (x + .34, y1 - .06, 2.95), (x - .34, y1 - .06, 2.95)], [(0, 0), (1, 0), (1, 1), (0, 1)], "scroll%d" % ((i + seed) % 3))
            for x in (x0 + 1.25, x1 - 2.45):
                tansu(g, x, x + 1.2, y1, .62)
                jar(g, x + .3, y1 - .22, 1.67, keys[0], 1.2)
                jar(g, x + .85, y1 - .22, 1.67, keys[1], 1.0)
        for i, x in enumerate(np.linspace(x0 + .7, x1 - .7, 6)):
            lantern(g, float(x), y1 - .62, 2.95, ("g_red", "g_cream")[i % 2])
        s = min(2.3, (y1 - y0) * .42)                                       # crest rugs left and right of the counter
        for x in (x0 + w * .22, x0 + w * .78):
            D.F, keep = 1., D.F
            D.flat(g, x - s / 2, x + s / 2, y1 - .7 - s, y1 - .7, 1.03, "rug_" + clan, [(0, 0), (1, 0), (1, 1), (0, 1)])
            D.F = keep
    B.put(name, g)


def main():
    watch_doorways()
    pictures()
    for i, clan in enumerate(D.CLANS):
        D.pictures(clan, 700 + 10 * i)
    ip = ENV / "index.json"
    ix = json.loads(ip.read_text(encoding="utf8"))
    maps = json.loads((ENV.parents[1] / "data/map.json").read_text(encoding="utf8"))
    walls = []
    done = 0
    for mid, m in maps.items():
        row = ix.get(mid)
        if not isinstance(m, dict) or not isinstance(row, dict) or not re.fullmatch(r"m\d+_rs1_(ground|room)", row.get("terrain") or "") or max(m["size"][0], m["size"][2]) > 60:
            continue
        try:
            spec, _ = gm.make(mid)
        except (KeyError, SystemExit):
            continue
        if mid not in FRAMES or mid not in gm.ROOM_OFS:
            continue
        ox, oz = gm.ROOM_OFS[mid]
        left, right, z, floor = FRAMES[mid]
        base = row["terrain"].replace("_rs1_room", "_rs1_ground")
        raw = Packs.read(base + ".mdl")
        cut, n, v = cut_frame(raw, left + ox, right + ox, z + oz, floor)
        if n < 6:
            print("no frame in", mid, m["name"], n)
            continue
        zs, xs = np.nonzero(spec.hgt)                                       # the floor cells
        x0, x1, y0, y1 = xs.min() / 2, (xs.max() + 1) / 2, zs.min() / 2, (zs.max() + 1) / 2
        back = v[(v[:, 2] > y1 - .1) & (v[:, 0] > x0 + 1.2) & (v[:, 0] < x1 - 1.2)]
        gone = not len(back) or back[:, 1].max() < 2.5
        if gone:
            walls.append(mid)
        pm = Packs.read(base + ".pm").decode("utf8")
        new = base.replace("_ground", "_room")
        if mid == "M208":
            from field_court import open_cells
            cut = open_cells(cut)
        (ENV / (new + ".mdl")).write_bytes(cut)
        if mid in ("M217", "M218"):
            pm = finish_floor(pm)
        (ENV / (new + ".pm")).write_text(pm.replace(base + ".mdl", new + ".mdl"), encoding="utf8", newline="")
        row["terrain"] = new
        clan = next((c for c, names in TOWNS.items() if re.search(names, m["name"], re.I)), "ronin")
        last = m["name"].split(" - ")[-1]
        kind = "shop" if last == "Shop" else "inn" if last in ("Inn", "Ward Inn") else None
        name = "room_" + mid.lower()
        room(name, clan, kind, x0, x1, y0, y1, [(left + ox + .5) / 2, (right + ox + .5) / 2], (z + oz + .5) / 2, gone, int(mid[1:]))
        row["placements"] = [p for p in row.get("placements", []) if not p[0].startswith("mini_room_")] + [["mini_" + name, 0.0, 0.0, 0.0, 1.0, 0.0]]
        done += 1
    ip.write_text(json.dumps(ix, ensure_ascii=False, indent=2), encoding="utf8", newline="")
    (ENV / "tex").mkdir(exist_ok=True)
    used = set()
    for n in B.MADE:
        if n == "room_m218":
            # The packed room has no window and wins over a same-name loose model.
            # Keep the upgraded material table, binding the rebuilt mesh separately.
            shutil.copyfile(B.WORK / "mini_room_m218.mdl", ENV / "field_m218_open.mdl")
            pm = ENV / "mini_room_m218.pm"
            raw = pm.read_bytes() if pm.exists() else (B.WORK / pm.name).read_bytes()
            pm.write_bytes(raw.replace(b"mini_room_m218.mdl", b"field_m218_open.mdl"))
        else:
            for ext in (".pm", ".mdl"):
                shutil.copyfile(B.WORK / ("mini_%s%s" % (n, ext)), ENV / ("mini_%s%s" % (n, ext)))
        used |= set(re.findall(r'"tex/([^"]+)"', (ENV / ("mini_%s.pm" % n)).read_text(encoding="utf8")))
    for t in used:
        if (B.WORK / "tex" / t).exists():
            shutil.copyfile(B.WORK / "tex" / t, ENV / "tex" / t)
    print("%d rooms; back wall put back in %s" % (done, " ".join(walls)))


if __name__ == "__main__":
    main()
