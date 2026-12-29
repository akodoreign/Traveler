"""What lies beyond the edges of the maps (user 2026-12-23: "better map backgrounds ... inside castles. I guess the map boarders
should look like roofing? ... but there are other places as well"). Makes the models, the few pictures and the list
resource/native_environment/borders.json that RokuganBorders.sk reads. Nothing here touches the maps, their blocks or their events.

../venv/Scripts/python -X utf8 -E tools/build_borders.py            builds everything
../venv/Scripts/python -X utf8 -E tools/build_borders.py --check    builds in memory and compares with the files on disk"""
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from math import pi
import re

import numpy as np

from borders import castle, clearance, paint, pieces, room, world                         # noqa: E402
from borders.land import Land, hollow                                              # noqa: E402
from borders.mesh import pm, smdl                                          # noqa: E402

ENV = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/resource/native_environment"
FILES, ROWS, HOLLOW = {}, {}, {}


def pictures(clan):
    """material -> (picture, roughness) for a clan"""
    k = {"togashi": "dragon", "clay": "ronin", "thatch": "ronin", "hiruma": "crab", "mantis": "mantis"}.get(clan, clan)
    p = "mantis" if k == "mantis" else k
    return {"roof": ("bdr_roof_%s.png" % clan, .95), "ridge": ("bdr_ridge_%s.png" % clan, .92), "gold": ("bdr_gold.png", .35), "plaster": ("castle_rs1_%s_plaster.png" % p, .9),
            "wood": ("castle_rs1_%s_wood.png" % p, .8), "stone": ("castle_rs1_%s_stone.png" % p, .9), "accent": ("castle_rs1_%s_accent.png" % p, .7),
            "paper": ("castle_rs1_%s_paper.png" % ("crane" if p in ("mantis", "imperial") else p), .9), "gravel": ("rs1_detail_snow.png", .95),
            "snow": ("rs1_detail_snow.png", .95), "meadow": ("rs1_detail_meadow.png", .95), "rock": ("rs1_detail_rock.png", .92), "earth": ("rs1_detail_earth.png", .95), "paving": ("rs1_detail_paving.png", .9)}


def put(name, mesh, looks):
    """one shape, and one description per look ({suffix: pictures})"""
    order = list(mesh.parts)
    data, lo, hi = smdl(mesh, order)
    FILES[name + ".mdl"] = data
    for suffix, pic in looks.items():
        FILES[name + suffix + ".pm"] = pm(name, lo, hi, [(m, pic[m][1], pic[m][0]) for m in order]).encode()
    print("  %-26s %6d triangles %5d kB" % (name, mesh.count(), len(data) // 1024))


# the castles: clan, the first of their four floors
CASTLES = {"crab": 501, "crane": 506, "lion": 511, "phoenix": 516, "scorpion": 521, "dragon": 526, "unicorn": 531, "togashi": 624}


def castle_floors():
    for high in (0, 1):
        top, below = castle.floor(high)
        put("bdr_keep_top_%d" % high, top, {"_" + c: pictures(c) for c in CASTLES}) if not high else None
        put("bdr_keep_below_%d" % high, below, {"_" + c: pictures(c) for c in CASTLES})
    for c, first in CASTLES.items():
        for k in range(4):
            ROWS["M%d" % (first + k)] = {"m": [["bdr_keep_top_0_" + c, 0, 0, 0, 1, 0], ["bdr_keep_below_%d_%s" % (k > 0, c), 0, 0, 0, 1, 0]]
                                         + ([] if k else [[light("castle_diorama_matsu"), x, -.3, z, h, yaw] for x, z, h, yaw in castle.PINES]), "c": 0}


# ------------------------------------------------------------------------------------------------ plants: light copies of the project's own
KINDS = {"castle_diorama_matsu": "matsu", "shutai_ward_willow": "willow", "tortoise_prop_cedar": "cedar", "traveler_diorama_pine": "pine", "traveler_diorama_maple": "maple",
         "iuchi_diorama_autumn_maple": "autumn", "iuchi_diorama_birch": "birch", "castle_snow_pine": "snowpine", "capital_cherry": "cherry", "phoenix_east_dead_cedar_rooted": "deadcedar",
         "smi_prop_cedar": "smicedar", "smi_prop_matsu": "smimatsu", "rokugan_cliff_fold_buttress": "cliff", "quarry_cut_rock": "cut", "river_cave_water_polished_boulder": "boulder",
         "shadowlands_dead_cedar": "darkcedar"}
PLANT = re.compile("|".join(sorted(KINDS, key=len, reverse=True)))
LIKE = (("snow_pine|winter_pass_pine", "castle_snow_pine_clear_root"), ("willow", "shutai_ward_willow"), ("cherry", "capital_cherry"), ("autumn_maple", "iuchi_diorama_autumn_maple"), ("maple", "traveler_diorama_maple"),
        ("birch", "iuchi_diorama_birch"), ("dead_cedar", "phoenix_east_dead_cedar_rooted"), ("cedar(?!_)|cedar_(?:clear|rooted|mesh)", "tortoise_prop_cedar"), ("matsu", "castle_diorama_matsu"), ("(?:prop|diorama|night)_pine", "traveler_diorama_pine"))


def light(name):
    """the light copy of a plant or rock of the maps, made on demand (one picture each); None when there is none"""
    k = PLANT.search(name)
    if not k:
        for pat, use in LIKE:
            if re.search(pat, name):
                return light(use)
        return None
    kind = KINDS[k.group(0)]
    try:
        pic = world.model(name)[2][0]
    except (OSError, KeyError, AttributeError):
        return None
    out = "bdt_%s_%s" % (kind, re.sub("[^a-z0-9]", "", pic.split("/")[-1][:-4].replace(k.group(0), ""))[:12] or "own")
    if out + ".pm" not in FILES:
        data = (ENV / ("bdt_%s.mdl" % kind)).read_bytes()
        FILES["bdt_%s.mdl" % kind] = data
        p = world.smdl(data)[0][0]
        FILES[out + ".pm"] = pm("bdt_" + kind, p.min(0), p.max(0), [("m", .95, pic[4:])]).encode()
    return out


def plants(m, spare):
    """what grows beyond a map: the kinds that grow on it"""
    n = {}
    for p in (world.INDEX.get(m) or {}).get("placements", []):
        if re.search("house|gate|inn_|shop|wall|lantern|sign|bench|stool|table|armor|torii|shelter|crock|service|tray|cover", p[0]):
            continue
        k = light(p[0])
        if k and not re.search("bdt_(cut|boulder)", k):
            c = n.setdefault(k, [0, []])
            c[0] += 1
            c[1].append(p[4])
    out = [(k, min(c, 14) * (.35 if "cliff" in k else 1), float(np.median(s))) for k, (c, s) in sorted(n.items()) if c > 1]
    if not [k for k in out if "cliff" not in k[0]]:
        out += [(light(k), 1., s) for k, s in spare]
    return out


# ------------------------------------------------------------------------------------------------ land beyond an outdoor map
def land(m, style, kinds=(), dense=1., extra=(), looks=None):
    """the skirt of one map with what grows on it; extra: placements that stand on it"""
    L = Land(m, style)
    g, sea = L.build()
    cut = hollow(g, m) + hollow(sea, m)
    if cut:
        HOLLOW[m] = cut
    row = {"m": [], "c": 0}
    pic = looks or {}
    if g.parts:
        order = list(g.parts)
        data, lo, hi = smdl(g, order)
        FILES["bdr_%s.mdl" % m] = data
        FILES["bdr_%s.pm" % m] = pm("bdr_" + m, lo, hi, [(re.sub(r"\W", "", k)[-20:], world.rough(m, k), k.replace("tex/", "", 1)) for k in order]).encode()
        row["m"].append(["bdr_" + m, 0, 0, 0, 1, 0])
    if sea.parts:
        order = list(sea.parts)
        data, lo, hi = smdl(sea, order)
        FILES["bdr_%s_w.mdl" % m] = data
        FILES["bdr_%s_w.pm" % m] = pm("bdr_%s_w" % m, lo, hi, [("water", .35, k.replace("tex/", "", 1) if k != "sea" else "bdr_sea.png") for k in order]).encode()
        (row.setdefault("s", []) if "sea" not in order else row["m"]).append(["bdr_%s_w" % m, 0, 0, 0, 1, 0])
    row["m"] += [list(p) for p in extra(L)] if callable(extra) else list(extra)
    # The underground market and its two temple galleries have bare rock rims.
    if m not in {"M364", "M365", "M366"}:
        row["m"] += clearance.plant(row["m"], L.grow(kinds, dense)[:64], clearance.meshes(g))
    ROWS[m] = row
    return L


def round_yard(clan, base=2., tall=True):
    """walls, gates and wings of the next courts round a castle yard"""
    def make(L):
        x0, x1, z0, z1 = L.rect
        y = float(np.median(L.b["top"][L.b["reach"]])) / 2 if base is None else base
        P = lambda n, x, z, yaw=0., s=1.: ["bdp_%s_%s" % (n, clan), round(x, 2), round(y, 2), round(z, 2), s, round(yaw, 4)]
        out = []

        def gaps(k):
            i = np.flatnonzero(L.side == k)
            r = L.road[i]
            c = (L.cx if k in (0, 2) else L.cz)[i]
            res, a = [], None
            for q in range(len(i) + 1):
                on = q < len(i) and r[q]
                if on and a is None:
                    a = q
                if not on and a is not None:
                    if q - a > 3:
                        res.append(float(c[a:q].mean()))
                    a = None
            return res

        def line(lo, hi, at, put, step=5.):
            """pieces of one step along a side, leaving the gates free"""
            cuts = [lo] + [v for g_ in sorted(at) for v in (g_ - 3.1, g_ + 3.1)] + [hi]
            for a, b in zip(cuts[::2], cuts[1::2]):
                n = int((b - a) / step + .35)
                for q in range(n):
                    put(a + (b - a) * (q + .5) / n, (b - a) / n / step)
        north, south = gaps(2), gaps(0)
        line(x0 - 13.5, x1 + 13.5, north, lambda x, s: out.append(P("wall", x, z1 + 3.4, 0, s)))
        out.extend(P("gate", x, z1 + 3.2) for x in north)
        for x in np.arange(x0 - 8, x1 + 10, 13.):
            if all(abs(x - g_) > 8 for g_ in north):
                out.append(P("wing" if tall else "gallery", x, z1 + 8.2))
        for x, w, k in ((x0 - 3.4, -1, 3), (x1 + 3.4, 1, 1)):
            at = gaps(k)
            line(z0 - .4, z1 + 3.4, at, lambda z, s: out.append(P("wall", x, z, pi / 2, s)))
            out.extend(P("gate", x + w * .2, z, pi / 2 if w < 0 else -pi / 2) for z in at)
            for z in np.arange(z0 + 2, z1 + 2, 12.5):
                if all(abs(z - g_) > 6.5 for g_ in at):
                    out.append(P("wing", x + w * 5.6, z, pi / 2))
            out.append(P("turret", x, z1 + 3.4, 0, .9))
        line(x0 - 3.4, x1 + 3.4, south, lambda x, s: out.append(P("low", x, z0 - 1.9, 0, s)))
        return out
    return make


YARDS = {"crab": [500] + list(range(535, 546)), "crane": [505] + list(range(546, 557)), "lion": [510] + list(range(557, 568)), "phoenix": [515] + list(range(568, 579)),
         "scorpion": [520] + list(range(579, 590)), "dragon": [525] + list(range(590, 601)), "unicorn": [530] + list(range(601, 612)), "togashi": [623] + list(range(612, 623))}


def castle_yards():
    for n, f in pieces.ALL.items():
        if n in ("house", "shop"):
            continue
        put("bdp_" + n, f(), {"_" + c: pictures(c) for c in CLANS})
    for c, maps in YARDS.items():
        for k in maps:
            land("M%d" % k, {"hill": 0., "crest": 13., "down": 2.}, extra=round_yard(c))


# ------------------------------------------------------------------------------------------------ whose land a map lies in
OWNER = ((99, "crab"), (200, "crane"), (240, "lion"), (282, "phoenix"), (303, "mantis"), (310, "imperial"), (313, "mantis"), (321, "imperial"), (343, "dragon"), (345, "scorpion"),
         (362, "kamen"), (368, "scorpion"), (369, "autumn"), (370, "autumn"), (371, "unicorn"), (372, "scorpion"), (379, "dragon"), (382, "togashi"), (387, "autumn"), (389, "scorpion"), (391, "unicorn"), (394, "scorpion"),
         (395, "unicorn"), (404, "dragon"), (408, "unicorn"), (414, "ronin"), (425, "ronin"), (429, "lion"), (437, "clay"), (444, "clay"), (446, "crab"), (454, "dragon"),
         (455, "clay"), (456, "imperial"), (457, "crab"), (461, "hiruma"), (464, "crab"), (471, "scorpion"), (472, "lion"), (473, "phoenix"), (474, "crane"), (475, "phoenix"), (476, "dragon"),
         (477, "lion"), (480, "crab"), (495, "crane"), (642, "autumn"), (643, "autumn"), (750, "crane"), (753, "mantis"), (755, "crane"))


SIGNS = {"crane": "Doji|Kakita|Crane port|Garden Under Shadow|Pleasant Eaves|Cove Fort|Goroso|Border Conference", "crab": "White Snow|Hida|Yasuki|Kaiu|Hoshi-no-Ichi|Garrison", "lion": "Akodo|Hiruto|Wounded Lion|Burned Bridge|Treaty City",
         "phoenix": "Isawa|Kamatori|Coast Temple|Mieko|fever road", "scorpion": "Bayushi|Shutai|Kudo|Kensu|Soshi", "dragon": "Kitsuki|Zumiki|Shioden|Dragon Mountain|Mirumoto|jade mines", "togashi": "Togashi|Tamori",
         "unicorn": "Buried Leaves|Perfume Petal|Yotomo|Iuchi|Motobu|Hafuna", "mantis": "Isle of Silk|Tortoise|Mantis", "imperial": "Otosan Uchi", "kamen": "Kamen no Toshi", "hiruma": "Shiro Hiruma",
         "clay": "Oracle|Osano-Wo|eta quarter", "ronin": "Cakon|Floating Flowers|eta village"}


def painting(m):
    bg = json.dumps(world.MAPS[m].get("bg") or {})
    k = re.search(r"/M(\d+)", bg)
    return int(k.group(1)) if k else None


def owner(m):
    n = int(m[1:])
    for c, names in SIGNS.items():                                          # (as tools/dress_rooms.py hangs their crests)
        if re.search(names, world.MAPS[m]["name"], re.I):
            return c
    if 184 <= n <= 186:
        return "hiruma"
    if n >= 690 and n not in range(750, 800):                              # inns and shops: the town they stand in, by its painting
        n = {700: 100}.get(painting(m), painting(m)) or 100
    return [c for a, c in OWNER if a <= n][-1]


# ------------------------------------------------------------------------------------------------ rooms: houses, inns, shops, halls
LOTS = {"earth": ("earth", (214, 176, 124), None), "green": ("meadow", (120, 190, 74), None), "snow": ("snow", (236, 242, 250), None), "paved": ("paving", (206, 198, 188), None), "sand": ("earth", (244, 214, 150), None)}
SNOWY = {161, 162, 163, 164, 165, 160, 706, 707, 932, 933, 935, 720, 975, 976, 296}
UPPER = {207, 243, 245, 246, 248, 278, 279, 280, 400, 401, 402, 411, 412, 232, 233, 394, 454}
WHOLE = {"crane": "green", "lion": "earth", "phoenix": "green", "scorpion": "earth", "mantis": "sand", "dragon": "green", "imperial": "paved", "ronin": "paved"}


def room_box(m):
    """the outer rectangle, wall tops (north west east south) and floor of a one-room map, in metres; None when it is not one"""
    b = world.blocks(m)
    e = np.concatenate((b["any"][0], b["any"][-1], b["any"][:, 0], b["any"][:, -1]))
    if (e == 0).mean() <= .5:
        return None
    zz, xx = np.nonzero(b["any"])
    x0, x1, z0, z1 = xx.min(), xx.max() + 1, zz.min(), zz.max() + 1
    if (x1 - x0, z1 - z0) == (12, 8):                                       # (the old castle rooms: doors lead to the new castles instead)
        return None
    t, fl = b["top"], float(np.median(b["top"][b["reach"]])) / 2
    kit = world.INDEX.get(m) or {}
    mid = lambda a: float(np.median(a[a > 0])) / 2 if (a > 0).any() else 0.
    h = [mid(t[z1 - 1, x0:x1]), mid(t[z0:z1, x0]), mid(t[z0:z1, x1 - 1]), mid(t[z0, x0:x1])]
    box = [x0 / 2, x1 / 2, z0 / 2, z1 / 2]
    if kit.get("hideStockScenery") and max(h) < fl + .6:                    # the walls are drawn, not built
        p = world.model(kit["terrain"])[0][0]
        q = p[(p[:, 1] > fl + 1.) & (p[:, 0] > -1)]
        box = [float(np.percentile(q[:, 0], .3)), float(np.percentile(q[:, 0], 99.7)), float(np.percentile(q[:, 2], .3)), float(np.percentile(q[:, 2], 99.7))]
        s = world.Surface(kit["terrain"], (0, b["W"] / 2, 0, b["D"] / 2), 99.)
        X, Z = np.linspace(box[0] + 1, box[1] - 1, 40), np.linspace(box[2] + 1, box[3] - 1, 40)
        f = lambda x, z: float(np.median(s.at(np.c_[np.broadcast_to(x, 40), np.broadcast_to(z, 40)])["y"]))
        h = [max(f(X, box[3] - i) for i in (.05, .12, .2)), max(f(box[0] + i, Z) for i in (.05, .12, .2)), max(f(box[1] - i, Z) for i in (.05, .12, .2)), max(f(X, box[2] + i) for i in (.05, .12, .2))]
    box = [round(v * 4) / 4 for v in box]
    on = np.flatnonzero(b["reach"][int(box[2] * 2)] & (t[int(box[2] * 2)] / 2 < min(h[3] - .2, fl + .3)))     # the way out through the front wall
    on = on[(on / 2 > box[0] + .4) & (on / 2 < box[1] - .9)]
    door = (on[0] / 2 - box[0], (on[-1] + 1) / 2 - box[0]) if 0 < len(on) < 9 and np.ptp(on) == len(on) - 1 else None
    return box, [round(v, 2) for v in h], fl, door


def rooms():
    for n in ("house", "shop"):
        put("bdp_" + n, pieces.ALL[n](), {"_" + c: pictures(c) for c in CLANS})
    for k, v in LOTS.items():
        put("bdp_lot_" + k, room.lot(v), {"": pictures("crane")})
    shapes = {}
    historical = {}
    for m in sorted(world._B.files if world._B else ()):
        if m in ROWS or int(m[1:]) in range(490, 495):
            continue
        r = room_box(m)
        if not r:
            continue
        (x0, x1, z0, z1), h, fl, door = r
        n, c, tier = int(m[1:]), owner(m), int(m[1:]) in UPPER
        w, d = x1 - x0, z1 - z0
        key = (w, d, *h, fl, tier, door)
        if key not in shapes:
            shapes[key] = ["bdh_%d_%d_%d" % (round(w * 10), round(d * 10), len(shapes)), room.frame(w, d, *h, fl, tier, door), {}]
        name, _, looks = shapes[key]
        if n in (339, 342):
            historical[m] = key, c
        else:
            looks["_" + c] = pictures(c)
        look = "snow" if n in SNOWY else WHOLE.get(c, "earth")
        if n in (164, 165, 161, 162, 163, 160):
            look = "snow"
        y = -5.6 if tier else -.02
        rnd = np.random.default_rng(n)
        P = lambda k, x, z, yaw=0., s=1.: ["bdp_%s_%s" % (k, c), round(float(x), 2), y, round(float(z), 2), s, round(float(yaw), 4)]
        out = [[name + "_" + c, x0, 0, z0, 1, 0], ["bdp_lot_" + look, round((x0 + x1) / 2, 2), y, round((z0 + z1) / 2, 2), 1, 0]]
        s = 1.25 if tier else 1.
        for sd, x in ((-1, x0), (1, x1)):                                   # the neighbours to the left and right, and a garden between
            for q, z in enumerate(np.arange(z0 - 1.5, z1 + 5, 7.2 * s)):
                out.append(P(("house", "shop")[int(rnd.integers(2))], x + sd * (6.1 * s + rnd.uniform(-.3, .5)), z + 1.4, -sd * pi / 2, s))
        for x in np.arange(x0 + 1.5, x1 + 2, 8.6 * s):
            out.append(P(("shop", "house")[int(rnd.integers(2))], x, z1 + 6.4 * s, 0, s))
        if not tier:
            for x in np.arange(x0 - 7.5, x1 + 9, 5.):                       # across the lane
                if abs(x - (x0 + x1) / 2) > 2.6:
                    out.append(P("low", x, z0 - 5.2))
            out += [P("lamp", x0 - 1.6, z0 - 2.6), P("lamp", x1 + 1.6, z0 - 2.6)]
        tree = {"snow": "castle_snow_pine_clear_root", "green": "traveler_diorama_maple", "sand": "castle_diorama_matsu"}.get(look, "iuchi_diorama_autumn_maple" if c == "autumn" else "castle_diorama_matsu")
        for x, z in ((x0 - 2.7, z0 + 4.3), (x1 + 2.7, z0 + 4.6), (x0 - 2.5, z1 + .6), (x1 + 2.6, z1 + .8), (x0 - 3.2, z0 - 3.2), (x1 + 3.1, z0 - 3.4)):
            out.append([light(tree), round(x, 2), y, round(z, 2), round(float(rnd.uniform(.72, .95)), 2), round(float(rnd.uniform(0, 6)), 2)])
        out[-6:] = clearance.plant(out[:-6], out[-6:], ())
        ROWS[m] = {"m": out, "c": 0}
    # The two historical rooms share dimensions with a west-side
    # lantern entrance. Their scripts and furnishing use other exits.
    # Append these distinct plans after all original numeric slots so
    # house_forge still resolves the original shapes in the same order.
    for m, (key, c) in historical.items():
        w, d = key[:2]
        name = "bdh_%d_%d_%d" % (round(w * 10), round(d * 10), len(shapes))
        shapes[m] = [name, room.frame(*key, True), {"_" + c: pictures(c)}]
        ROWS[m]["m"][0][0] = name + "_" + c
    for name, g, looks in shapes.values():
        put(name, g, looks)


# ------------------------------------------------------------------------------------------------ everything outdoors, and the caves
CAVES = {334, 335, 130, 131, 132, 133, 148, 149, 150, 153, 157, 170, 181, 183, 226, 227, 261, 295, 318, 319, 320, 340, 384, 385, 397, 398, 405, 406, 407, 409, 410, 425, 426, 427, 428} | set(range(480, 490))
SHADOW = set(range(171, 178)) | {458, 459, 460, 465, 466, 467, 468, 469}
WINTER = {140, 141, 147, 254, 268, 269, 270, 271, 282, 283, 284, 285, 286, 287, 322, 333, 392, 399, 422, 423, 429, 430, 431, 432, 433, 434, 435, 436, 473, 650, 795, 796}
TOWNS = {103, 141, 151, 202, 205, 210, 213, 220, 222, 228, 241, 252, 255, 267, 282, 285, 288, 297, 304, 323, 325, 326, 343, 347, 349, 351, 360, 362, 369, 372, 375, 379, 387, 396, 415, 416, 417, 418,
         424, 430, 438, 439, 440, 441} | set(range(630, 653)) | {750, 751, 752, 754}
CASTLES_ABOVE = {141, 151, 209, 210, 228, 241, 242, 252, 255}               # a castle stands over the town, on the terrace to the north
HALLS = {184, 185, 186, 461, 462, 463, 434, 435, 436, 653, 200, 209, 211, 242, 281, 326, 394}     # walled places: walls and roofs beyond, as in a castle yard
INDOORS = {185, 186, 462, 463}                                               # great buildings drawn whole, up to the map's edge
LEAVE = {99, 321, 490, 491, 492, 493, 494}
SPARE = {"crab": (("tortoise_prop_cedar", 1.), ("castle_diorama_matsu", 1.2)), "crane": (("castle_diorama_matsu", 1.2), ("traveler_diorama_maple", 1.1)), "lion": (("traveler_diorama_maple", 1.2), ("castle_diorama_matsu", 1.1)),
         "phoenix": (("tortoise_prop_cedar", .9), ("traveler_diorama_maple", 1.1)), "scorpion": (("traveler_diorama_maple", 1.2), ("tortoise_prop_cedar", .9)), "autumn": (("iuchi_diorama_autumn_maple", 1.1), ("iuchi_diorama_birch", 1.1)),
         "unicorn": (("iuchi_diorama_birch", 1.2), ("traveler_diorama_maple", 1.1)), "dragon": (("tortoise_prop_cedar", 1.), ("traveler_diorama_pine", 1.3)), "togashi": (("tortoise_prop_cedar", 1.), ("traveler_diorama_pine", 1.3)),
         "mantis": (("castle_diorama_matsu", 1.2), ("shutai_ward_willow", .8)), "imperial": (("capital_cherry", 1.1), ("castle_diorama_matsu", 1.2)), "ronin": (("shutai_ward_willow", .8), ("castle_diorama_matsu", 1.1)),
         "clay": (("castle_diorama_matsu", 1.2), ("traveler_diorama_maple", 1.)), "hiruma": (("scorp2_m_shadowlands_dead_cedar", 1.6), ("phoenix_east_dead_cedar_rooted", 1.1)), "kamen": (("traveler_diorama_maple", 1.2), ("castle_diorama_matsu", 1.1))}


def spot(L, x, z):
    """the ring cell nearest to a place outside, and the ground's height there"""
    c = int(np.argmin((L.cx - np.clip(x, .2, L.W - .2)) ** 2 + (L.cz - np.clip(z, .2, L.D - .2)) ** 2))
    x0, x1, z0, z1 = L.rect
    d = float(np.hypot(max(x0 - x, x - x1, 0), max(z0 - z, z - z1, 0)))
    i = min(int(np.searchsorted(L.OUT, d)), len(L.OUT) - 1)
    return c, float(L.height(np.array([x]), np.array([z]), np.array([L.blur[i][c] if d > 1 else L.y[c]]), np.array([L.amp[c]]), 0, L.seed)[0])


def free(L, c, w=7):
    """no road, no water and no ledge at the edge near this cell"""
    i = np.arange(c - w, c + w + 1) % L.n
    paved = L.road.mean() > .5                                              # (a paved town: the paving is no road out of it)
    return not (L.road[i].any() and not paved or L.water[i].any() or np.ptp(L.y[i]) > .7 or any(L.mat[k] is None for k in i))


def houses(clan, step=8.4):
    """the town goes on: a row of houses beyond each land edge"""
    def make(L):
        r = np.random.default_rng(int(L.m[1:]))
        x0, x1, z0, z1 = L.rect
        out = []

        def put_(x, z, yaw):
            c, y = spot(L, x, z)
            if free(L, c) and not (L.hump is not None and L.y[c] > np.median(L.y) + 1.5):
                out.append(["bdp_%s_%s" % (("house", "shop")[int(r.integers(2))], clan), round(x, 2), round(y - .12, 2), round(z, 2), 1, round(yaw, 4)])
        for x in np.arange(x0 - 7, x1 + 9, step):
            put_(x + r.uniform(-.5, .5), z1 + 4.7, 0.)
        for z in np.arange(z0 + 2.5, z1 - 1, step):
            put_(x0 - 4.9, z + r.uniform(-.4, .4), pi / 2)
            put_(x1 + 4.9, z + r.uniform(-.4, .4), -pi / 2)
        return out
    return make


def castle_above(clan):
    """a rampart with its own tiles along the terrace's front, and the castle's wings and turrets behind it"""
    def make(L):
        x0, x1, z0, z1 = L.rect
        out, b = [], L.b
        own = [(p[1], p[3]) for p in L.kit.get("placements", []) if p[2] > np.median(L.y) + 1 or re.search("gate|keep|castle|tower", p[0])]
        at = lambda n, x, y, z, s=1.: ["bdp_%s_%s" % (n, clan), round(float(x), 2), round(float(y), 2), round(float(z), 2), round(float(s), 3), 0]
        if L.hump is not None:
            m, far, H = L.hump
            front = [np.flatnonzero(m[:, i])[0] if m[-1, i] else None for i in range(b["W"])]
            i = 0
            while i < b["W"]:                                              # straight pieces of the terrace's rim
                j = i
                while j < b["W"] and front[j] is not None and front[j] == front[i]:
                    j += 1
                if front[i] is not None and j - i >= 6:
                    n = max(1, round((j - i) / 10))
                    for q in range(n):
                        x, z = (i + (j - i) * (q + .5) / n) / 2, front[i] / 2 + .55
                        if not any(abs(x - a) < 3.4 and abs(z - c) < 3 for a, c in own):
                            out.append(at("wall", x, b["top"][front[i], i] / 2, z, (j - i) / n / 10))
                i = max(j, i + 1)
            for q, x in enumerate(np.arange(5., L.W - 3, 12.)):
                f = front[int(min(x * 2, b["W"] - 1))]
                if f is None or any(abs(x - a) < 6 and abs(f / 2 + 4 - c) < 5 for a, c in own):
                    continue
                out.append(at(("wing", "turret", "wing")[q % 3], x, b["top"][min(f + 4, b["D"] - 1), int(x * 2)] / 2 - .1, f / 2 + 4.6))
        else:
            for x in np.arange(x0 - 10, x1 + 12, 5.):
                c, y = spot(L, x, z1 + 2.6)
                if free(L, c, 4):
                    out.append(at("wall", x, y - .05, z1 + 2.6))
            for q, x in enumerate(np.arange(x0 - 6, x1 + 8, 12.)):
                c, y = spot(L, x, z1 + 7)
                out.append(at(("wing", "turret")[q % 2], x, y - .1, z1 + 7))
        side = houses(clan)(L)
        return out + [p for p in side if p[3] < z1]
    return make


def towns():
    outdoors(lambda n: n in TOWNS | CASTLES_ABOVE | HALLS)


def country():
    outdoors(lambda n: n not in CAVES | SHADOW)


def caves():
    outdoors(lambda n: n in CAVES)


def shadowlands():
    outdoors(lambda n: n in SHADOW)


def outdoors(which):
    for m in sorted(world._B.files):
        n = int(m[1:])
        b = world.blocks(m)
        e = np.concatenate((b["id"][0], b["id"][-1], b["id"][:, 0], b["id"][:, -1]))
        if m in ROWS or n in LEAVE or (e == 0).mean() > .5 or n >= 800 or not which(n):
            continue
        c = owner(m)
        st = {"hill": 1.7, "mound": 1.5, "ceiling": 30., "off": {2: (707,), 0: (707,)}}
        spare = (("castle_snow_pine_clear_root", 1.2),) if n in WINTER else SPARE[c]
        kinds, dense, extra = plants(m, spare), 1., ()
        if n in CAVES:
            st.update(hill=1.5, mound=1.1, fade=8.5, crest=12.)
            kinds = []
        elif n in SHADOW:
            st.update(hill=2.2, mound=1.6, shown={2, 770, 1538})                # (their ground is drawn over the blocks)
            kinds, dense = [(light("scorp2_m_shadowlands_dead_cedar"), 1., 1.6)], .5
        elif n in HALLS and n not in CASTLES_ABOVE:
            st.update(hill=0., mound=0, crest=13., ends=True)
            extra, kinds = round_yard(c, None), []
            if n in INDOORS:
                st["level"] = float(np.median(b["top"][b["reach"]])) / 2
        elif n in CASTLES_ABOVE:
            st.update(hill=.5, ends=True, mound=.12 if n not in (255,) else 0)
            extra, dense = castle_above(c), .35
        elif n in TOWNS:
            st.update(hill=.5, ends=True)
            extra, dense = houses(c), .4
        land(m, st, kinds, dense, extra)


CLANS = ("crab", "crane", "lion", "phoenix", "scorpion", "dragon", "unicorn", "togashi", "mantis", "imperial", "kamen", "autumn", "ronin", "clay", "hiruma")
FAMILIES = [castle_floors, castle_yards, rooms, towns, country, caves, shadowlands]


def lighten():
    """remakes the light plants with Blender (their .mdl files are kept in the project; --check doesn't need Blender)"""
    blender = "C:/Users/akodo/AppData/Local/Programs/Blender/blender-5.3.0-windows-x64/blender.exe"
    tmp = Path(__file__).resolve().parents[1] / "_art/preview/borders"
    tmp.mkdir(parents=True, exist_ok=True)
    SRC = {"castle_snow_pine": "castle_snow_pine_clear_root", "rokugan_cliff_fold_buttress": "scorp2_r_warm_rokugan_cliff_fold_buttress", "quarry_cut_rock": "scorp2_r_warm_quarry_cut_rock",
           "shadowlands_dead_cedar": "scorp2_m_shadowlands_dead_cedar"}
    from borders.mesh import Mesh
    for name, kind in KINDS.items():
        ch, g, _, = world.model(SRC.get(name, name))[:3]
        np.savez(tmp / "in.npz", pos=ch[0], uv=ch[4], tri=np.concatenate(g))
        subprocess.run([blender, "-b", "--factory-startup", "-P", str(Path(__file__).parent / "borders/lighten.py"), "--", str(tmp / "in.npz"), str(tmp / "out.npz"),
                        "1600" if kind in ("cliff", "cut", "boulder") else "3000"], check=True, capture_output=True)
        d = np.load(tmp / "out.npz")
        k = Mesh()
        k.tris("m", d["pos"], d["tri"], d["uv"], nor=d["nor"])
        (ENV / ("bdt_%s.mdl" % kind)).write_bytes(smdl(k, ["m"])[0])
        print(kind, len(d["tri"]))


def main():
    if "--lighten" in sys.argv:
        return lighten()
    world.blocks("M099")
    for f in FAMILIES:
        print(f.__name__)
        f()
    FILES["borders.json"] = json.dumps(ROWS, separators=(",", ":"), sort_keys=True).encode()
    # Shiro Izumida has its own fitted envelope. Never restore its old plaster border.
    from field_izumida import edge_files
    for mid in ("M334", "M335"):
        FILES.pop("bdr_" + mid + ".mdl", None)
    FILES.update(edge_files())
    # every picture a model names is there
    own = {"bdr_%s_%s.png" % (k, c) for k in ("roof", "ridge") for c in paint.ROOFS} | {"bdr_gold.png", "bdr_sea.png"}
    lost = {}
    for n, b in FILES.items():
        if n.endswith(".pm"):
            for t in re.findall('texture0 = "tex/([^"]+)"', b.decode()):
                if t not in own and world.KIT + "tex/" + t not in world._A["entries"] and not (ENV / "tex" / t).is_file():
                    lost.setdefault(t, n)
    if lost:
        print("PICTURES MISSING:", lost)
    seen = {}                                                               # the same shape twice is kept once
    for n in sorted(n for n in FILES if n.endswith(".mdl")):
        o = seen.setdefault(FILES[n], n)
        if o != n:
            for k in [k for k in FILES if k.endswith(".pm") and k.startswith(n[:-4]) and b'"%s"' % n.encode() in FILES[k]]:
                FILES[k] = FILES[k].replace(b'"%s"' % n.encode(), b'"%s"' % o.encode())
            del FILES[n]
    if "--check" in sys.argv:
        bad = [n for n, b in FILES.items() if not (ENV / n).is_file() or (ENV / n).read_bytes() != b]
        have = {p.name for q in ("bdr_*", "bdp_*", "bdh_*", "bdt_*") for p in ENV.glob(q)}
        print("%d files, %d maps, %.1f MB; different or missing: %s; left over: %s" % (len(FILES), len(ROWS), sum(map(len, FILES.values())) / 1e6, bad[:9], sorted(have - set(FILES))[:9]))
        sys.exit(bool(bad))
    for p in [p for q in ("bdr_*", "bdp_*", "bdh_*") for p in ENV.glob(q)]:
        if p.name not in FILES:
            p.unlink()
    for n, b in FILES.items():
        if not (ENV / n).is_file() or (ENV / n).read_bytes() != b:
            (ENV / n).write_bytes(b)
    (ENV / "tex").mkdir(exist_ok=True)
    pics = paint.make(ENV / "tex")
    print("%d maps, %d files, %.1f MB, %d pictures %.1f MB" % (len(ROWS), len(FILES), sum(map(len, FILES.values())) / 1e6, len(pics), sum((ENV / "tex" / p).stat().st_size for p in pics) / 1e6))


if __name__ == "__main__":
    main()
