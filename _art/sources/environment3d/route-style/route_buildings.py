"""Traveler route style: clan-themed towns built the way Kyuden Hida's town is (user 2026-12-12: "the buildings look
great in crab lands, they should be similar but clan themed in other routes").

The Hida recipe (isawa-mountain/hida-overland/build_hida_overland.py):
  * the map's own building volumes, drawn from the voxel world (world_mesh), so every footprint, wall and door cut
    matches the collision exactly;
  * one small palette of scanned finishes, median-normalised: masonry, dark cedar, plaster, shoji paper, kawara,
    deck boards and a lacquer accent;
  * fitted kawara roofs with tile courses, eaves, rafters and ridge caps, porch posts and rails (fitting_strip);
  * clan porch cloths at the shop doors and fitted door leaves on the real entrances (find_facades).

The routes converted by voxel_to_parts.py instead stood a generic Comfy house (scorp2_b_*) on each footprint.  This
pass draws the real buildings in a clan version of the Hida palette and removes those houses.  Each map's additions
are recorded in rows/<MID>.town.json and replaced exactly on a rebuild; receipts record what was removed.

C:/AI/comfy-3d/venv/Scripts/python.exe -E route_buildings.py M347 [M351 ...] [--all] [--stage-only]
"""
from copy import deepcopy
from hashlib import sha256
import json
from math import pi, sin
import re
import os
from pathlib import Path
import shutil
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import route_ground as rg                         # sets up paths, gen_maps, the scorpion kit

v2p, gm, kit = rg.v2p, rg.gm, rg.kit
from build_clan_castles import fitting_strip, roof as kawara_roof  # noqa: E402
from build_kaiu_kit import world_mesh             # noqa: E402
from build_hoshi_stall import box                 # noqa: E402
from build_town_doors import find_facades         # noqa: E402
import export_coast                               # noqa: E402

HERE = rg.HERE
STAGE = rg.STAGE
LIVE_ENV = rg.LIVE_ENV
SURFACES = rg.SURFACES
GENERIC = ("scorp2_b_", "env_white_snow_inner_pagoda_4k", "crane_lantern_garden_daidoji_dinner_hall",
           "hiruto_courtyard_hall")

# Hida's finishes (source scan, contrast); every clan uses the same recipe with its own deep colours.
FINISH = {"stone": ("kaiu_masonry.png", .15), "wood": ("kaiu_cedar.png", .16),
          "plaster": ("ambientcg_Plaster001_1K_Color.jpg", .052), "roof": ("kawara_bluegrey.png", .19),
          "paper": ("kaiu_plaster.png", .085), "floor": ("cakon_cedar_deck_scan.png", .12),
          "accent": ("kaiu_cedar.png", .09)}
# Hida reference: stone (41,61,93) wood (43,34,43) plaster (215,173,116) roof (17,46,93) paper (226,177,106)
# floor (107,58,43) accent (155,29,43); porch cloth navy (24,62,131) edged red (159,29,47).
THEMES = {
    # Bayushi: oxblood kawara, black lacquer, gold.
    "scorpion": dict(stone=(62, 46, 58), wood=(34, 24, 30), plaster=(214, 170, 128), roof=(104, 18, 28),
                     paper=(226, 182, 112), floor=(107, 58, 43), accent=(176, 132, 44),
                     cloth=((120, 14, 22), (196, 150, 54)), mon="scorpion"),
    # City of Masks: plum kawara and gold.
    "kamen": dict(stone=(70, 52, 66), wood=(36, 24, 34), plaster=(216, 176, 132), roof=(80, 24, 88),
                  paper=(228, 186, 118), floor=(107, 58, 43), accent=(190, 146, 52),
                  cloth=((84, 20, 90), (210, 162, 60)), mon="mask"),
    # The autumn valley (Soshi and Bayushi lands): violet kawara against warm wood, crimson accents.
    "autumn": dict(stone=(90, 74, 70), wood=(56, 34, 26), plaster=(216, 178, 124), roof=(62, 36, 84),
                   paper=(228, 184, 112), floor=(112, 62, 40), accent=(158, 30, 40),
                   cloth=((128, 20, 30), (226, 170, 80)), mon="leaf"),
    # Iuchi / Unicorn: royal purple kawara, pale plaster, white and gold.
    "unicorn": dict(stone=(72, 62, 98), wood=(50, 36, 40), plaster=(226, 212, 186), roof=(64, 30, 104),
                    paper=(230, 200, 140), floor=(110, 66, 46), accent=(204, 170, 80),
                    cloth=((70, 32, 112), (232, 222, 198)), mon="moon"),
    # Togashi / Dragon: jade kawara over indigo stone, gold.
    "dragon": dict(stone=(60, 74, 104), wood=(44, 36, 32), plaster=(214, 198, 162), roof=(20, 82, 60),
                   paper=(226, 196, 132), floor=(104, 62, 44), accent=(196, 150, 48),
                   cloth=((24, 92, 64), (214, 172, 72)), mon="tomoe"),
    # Lion (Akodo, Matsu, Hiruto): deep bronze kawara over warm sandstone, dark cedar, gold.
    "lion": dict(stone=(112, 88, 60), wood=(52, 34, 22), plaster=(222, 196, 146), roof=(92, 54, 18),
                 paper=(230, 196, 128), floor=(116, 70, 40), accent=(198, 146, 42),
                 cloth=((150, 98, 22), (64, 34, 14)), mon="lion"),
    # Tamori's volcano: dark jade roofs, ember accents, basalt.
    "volcanic": dict(stone=(72, 48, 46), wood=(40, 28, 26), plaster=(204, 172, 132), roof=(26, 60, 48),
                     paper=(222, 186, 120), floor=(100, 56, 40), accent=(186, 70, 32),
                     cloth=((30, 70, 52), (206, 96, 42)), mon="tomoe"),
    # homogenize_route.py clans.  Crane (Doji, Kakita, Daidoji): blue-black kawara, silver-grey stone, white plaster.
    "crane": dict(stone=(78, 90, 112), wood=(40, 38, 46), plaster=(230, 228, 220), roof=(26, 50, 92),
                  paper=(232, 222, 196), floor=(108, 70, 52), accent=(176, 186, 204),
                  cloth=((30, 72, 136), (232, 234, 240)), mon="crane"),
    # Phoenix (Isawa, Shiba, Kamatori): vermilion kawara, dark cedar, gold.
    "phoenix": dict(stone=(104, 72, 60), wood=(48, 28, 22), plaster=(226, 196, 150), roof=(142, 42, 22),
                    paper=(232, 196, 128), floor=(116, 64, 40), accent=(214, 158, 40),
                    cloth=((168, 48, 18), (230, 182, 60)), mon="phoenix"),
    # Mantis (Yoritomo, the Isle of Silk, Tortoise Island): deep green kawara, dark teak, gold.
    "mantis": dict(stone=(66, 78, 68), wood=(46, 32, 22), plaster=(220, 200, 156), roof=(22, 84, 44),
                   paper=(228, 200, 136), floor=(110, 70, 42), accent=(206, 162, 44),
                   cloth=((26, 96, 50), (214, 176, 60)), mon="mantis"),
    # Crab (Hida reference): navy kawara, granite, dark cedar, red lacquer.
    "crab": dict(stone=(41, 61, 93), wood=(43, 34, 43), plaster=(215, 173, 116), roof=(17, 46, 93),
                 paper=(226, 177, 106), floor=(107, 58, 43), accent=(155, 29, 43),
                 cloth=((24, 62, 131), (159, 29, 47)), mon="crab"),
    # Otosan Uchi (the Imperial city, the year 400): gold-bronze kawara, vermilion lacquer, cream plaster.
    "imperial": dict(stone=(112, 98, 84), wood=(58, 30, 24), plaster=(232, 212, 168), roof=(96, 70, 26),
                     paper=(234, 208, 148), floor=(118, 70, 44), accent=(176, 40, 30),
                     cloth=((126, 24, 34), (226, 186, 72)), mon="chrysanthemum"),
    # Ronin roads (Cakon, the eta quarters, river villages): weathered slate kawara, umber cedar, indigo cloth.
    "ronin": dict(stone=(84, 80, 78), wood=(54, 38, 28), plaster=(210, 188, 150), roof=(46, 52, 72),
                  paper=(226, 196, 140), floor=(108, 68, 44), accent=(150, 46, 36),
                  cloth=((34, 50, 96), (220, 200, 160)), mon="wave"),
}


def slug(region):
    return f"rs1_{region}"


def theme_materials(region):
    """castle_rs1_<region>_<finish>.png, the Hida recipe in the clan's colours."""
    th = THEMES[region]
    mats = {}
    for key, (src, contrast) in FINISH.items():
        name = f"castle_{slug(region)}_{key}"
        image = Image.open(SURFACES / src).convert("L").resize((512, 512))
        amount = np.asarray(image.filter(ImageFilter.GaussianBlur(.48)), dtype=float)
        detail = np.clip((amount - np.median(amount)) / max(4., amount.std()), -1.7, 1.7)
        rgb = np.asarray(th[key], dtype=float) * (1 + contrast * detail[..., None])
        Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(STAGE / "tex" / f"{name}.png")
        mats[name] = (f"{name}.png", .87 if key in ("wood", "roof") else .91)
    normal = rg.DETAIL["rock"][6]
    nname = f"castle_{slug(region)}_stone_n"
    im = Image.open(SURFACES / normal).convert("RGB").resize((512, 512))
    n = np.asarray(im.filter(ImageFilter.GaussianBlur(.72)), dtype=float) / 127.5 - 1.
    n[..., :2] *= .42
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    Image.fromarray(np.uint8(np.clip(127.5 * (n + 1), 0, 255))).save(STAGE / "tex" / f"{nname}.png")
    return mats, {f"castle_{slug(region)}_stone": f"{nname}.png"}


# ------------------------------------------------------------------ porch cloths with an original mon per clan
def draw_mon(draw, kind, c, mark):
    cx, cy = 128, 238
    draw.ellipse((cx - 62, cy - 62, cx + 62, cy + 62), outline=mark, width=9)
    if kind == "scorpion":                       # a curled tail over a body: an arc and a sting
        draw.arc((cx - 40, cy - 46, cx + 30, cy + 24), 150, 420, fill=mark, width=11)
        draw.polygon([(cx + 22, cy - 30), (cx + 44, cy - 22), (cx + 26, cy - 10)], fill=mark)
        draw.ellipse((cx - 26, cy + 4, cx + 6, cy + 34), fill=mark)
    elif kind == "mask":                         # a mask face: oval and two eye slits
        draw.ellipse((cx - 34, cy - 44, cx + 34, cy + 40), fill=mark)
        for s in (-1, 1):
            draw.ellipse((cx + s * 16 - 9, cy - 14, cx + s * 16 + 9, cy - 4), fill=c)
    elif kind == "leaf":                         # a five-lobed leaf
        for k in range(5):
            a = -pi / 2 + k * 2 * pi / 5
            draw.ellipse((cx + 26 * np.cos(a) - 17, cy + 26 * np.sin(a) - 17,
                          cx + 26 * np.cos(a) + 17, cy + 26 * np.sin(a) + 17), fill=mark)
        draw.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=mark)
    elif kind == "moon":                         # a crescent over a ground line
        draw.ellipse((cx - 40, cy - 40, cx + 40, cy + 40), fill=mark)
        draw.ellipse((cx - 22, cy - 50, cx + 50, cy + 28), fill=c)
        draw.line((cx - 40, cy + 46, cx + 40, cy + 46), fill=mark, width=8)
    elif kind == "lion":                         # a sun-mane: a disc ringed by flame-like rays
        for k in range(12):
            a = k * 2 * pi / 12
            draw.polygon([(cx + 24 * np.cos(a - .2), cy + 24 * np.sin(a - .2)),
                          (cx + 46 * np.cos(a), cy + 46 * np.sin(a)),
                          (cx + 24 * np.cos(a + .2), cy + 24 * np.sin(a + .2))], fill=mark)
        draw.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=mark)
        draw.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=c)
    elif kind == "crane":                        # a crane in flight: body, two raised wings, a long neck
        draw.ellipse((cx - 14, cy - 4, cx + 14, cy + 22), fill=mark)
        draw.polygon([(cx - 8, cy + 2), (cx - 50, cy - 30), (cx - 38, cy + 4)], fill=mark)
        draw.polygon([(cx + 8, cy + 2), (cx + 50, cy - 30), (cx + 38, cy + 4)], fill=mark)
        draw.line((cx, cy, cx + 4, cy - 38), fill=mark, width=7)
        draw.ellipse((cx - 3, cy - 46, cx + 11, cy - 32), fill=mark)
    elif kind == "phoenix":                      # three rising flame feathers over a disc
        for dx, h in ((-22, 34), (0, 48), (22, 34)):
            draw.polygon([(cx + dx - 12, cy + 18), (cx + dx, cy + 18 - h - 10), (cx + dx + 12, cy + 18)], fill=mark)
        draw.ellipse((cx - 24, cy + 6, cx + 24, cy + 36), fill=mark)
    elif kind == "mantis":                       # two raised forelegs crossed over a triangular head
        draw.line((cx - 40, cy + 30, cx + 18, cy - 36), fill=mark, width=10)
        draw.line((cx + 40, cy + 30, cx - 18, cy - 36), fill=mark, width=10)
        draw.polygon([(cx - 20, cy - 6), (cx + 20, cy - 6), (cx, cy + 26)], fill=mark)
    elif kind == "crab":                         # a shell and two raised claws
        draw.ellipse((cx - 30, cy - 8, cx + 30, cy + 32), fill=mark)
        for s in (-1, 1):
            draw.arc((cx + s * 26 - 20, cy - 48, cx + s * 26 + 20, cy - 8), 0, 360, fill=mark, width=9)
    elif kind == "chrysanthemum":                # twelve rounded petals about a disc
        for k in range(12):
            a = k * 2 * pi / 12
            draw.ellipse((cx + 34 * np.cos(a) - 12, cy + 34 * np.sin(a) - 12,
                          cx + 34 * np.cos(a) + 12, cy + 34 * np.sin(a) + 12), fill=mark)
        draw.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=mark)
    elif kind == "wave":                         # three nested river arcs
        for r in (16, 30, 44):
            draw.arc((cx - r, cy - r + 14, cx + r, cy + r + 14), 180, 360, fill=mark, width=8)
    else:                                        # three commas (mitsudomoe-like)
        for k in range(3):
            a = -pi / 2 + k * 2 * pi / 3
            x, y = cx + 22 * np.cos(a), cy + 22 * np.sin(a)
            draw.ellipse((x - 17, y - 17, x + 17, y + 17), fill=mark)
            draw.arc((x - 34, y - 34, x + 34, y + 34), np.degrees(a) + 90, np.degrees(a) + 190, fill=mark, width=9)


def porch_cloth(region):
    name = f"rs1_porchtail_{region}"
    th = THEMES[region]
    main, edge = th["cloth"]
    im = Image.new("RGB", (256, 512), main)
    d = ImageDraw.Draw(im)
    d.rectangle((8, 5, 247, 502), outline=edge, width=16)
    d.rectangle((28, 34, 227, 479), outline=edge, width=3)
    draw_mon(d, th["mon"], main, (239, 214, 160) if th["mon"] != "moon" else edge)
    im.save(STAGE / "tex" / f"{name}.png")
    geom = export_coast.Geometry()
    for i in range(8):                            # Hida's cloth: eight rows that sway as one strip
        h0, h1 = -1.12 + i * .14, -1.12 + (i + 1) * .14
        s0, s1 = .026 * sin(i * .59), .026 * sin((i + 1) * .59)
        coords = [(-.247, s0, h0), (.247, s0, h0), (.247, s1, h1), (-.247, s1, h1)]
        uv = [(0, i / 8), (1, i / 8), (1, (i + 1) / 8), (0, (i + 1) / 8)]
        geom.quad(coords, uv, name)
        geom.quad(coords[::-1], uv[::-1], name)
    export_coast.STAGE = STAGE
    export_coast.export(name, geom, {name: (f"{name}.png", .96)})
    return name


def hall_blocks(world, clusters):
    """Solid timber/plaster hall blocks no building cluster claimed (the castle districts' roofless halls, e.g.
    Kyuden Bayushi's 11 x 6 m lacquer block ringed by posts), with the posts standing around them."""
    claimed = {id(o) for c in clusters for o in c[5]}
    fills = [o for o in world.objs if o["t"] == "fill" and id(o) not in claimed]
    halls = [o for o in fills if o["blk"] in (gm.DARKWOOD, gm.PLASTER, gm.WOOD) and o["w"] * o["d"] >= 30
             and o["h"] >= 4]
    out = []
    for h in halls:
        posts = [o for o in fills if o is not h and o["w"] == 1 and o["d"] == 1 and o["blk"] == gm.DARKWOOD
                 and h["x"] - 1 <= o["x"] <= h["x"] + h["w"] and h["z"] - 1 <= o["z"] <= h["z"] + h["d"]]
        out.append((h, posts))
    return out


def stray_caps(world, clusters):
    """Ridge caps left floating: a one-voxel dark-wood or roof bar that no cluster claimed, resting on the top of a
    cluster with no kawara (a stall roofed in dark-wood slabs).  The conversion stands a Comfy piece on that cluster,
    lower than the voxel roof, so the cap hung in the air behind it (homogenize_route, Cakon's River Market)."""
    plain = [c for c in clusters if not any(o["blk"] == gm.ROOF for o in c[5])]
    tops = [o for c in plain for o in c[5] if o["t"] == "fill"]
    claimed = {id(o) for c in clusters for o in c[5]}
    out = []
    for o in world.objs:
        if (o["t"] != "fill" or id(o) in claimed or o["h"] != 1 or o["blk"] not in (gm.DARKWOOD, gm.ROOF)):
            continue
        if any(t["y"] + t["h"] == o["y"] and t["x"] - 2 <= o["x"] and o["x"] + o["w"] <= t["x"] + t["w"] + 2
               and t["z"] <= o["z"] < t["z"] + t["d"] for t in tops):
            out.append(o)
    return out


def crab_hall(geom, cluster, style):
    """A roofless castle hall or keep -> the Hida look: a dressed stone plinth, dark posts and a top beam over its
    plaster walls, a fitted kawara roof past the walls, and for a keep-sized footprint one or two set-back storeys
    with shoji windows under their own roofs (as fitting_strip's watch storey)."""
    x0, z0, x1, z1, base, fills = cluster
    X0, X1, Z0, Z1 = x0 * .5, x1 * .5, z0 * .5, z1 * .5
    w, d = X1 - X0, Z1 - Z0
    y0 = base * .5
    top = max(o["y"] + o["h"] for o in fills) * .5
    box(geom, (X0 - .12, Z0 - .12, y0 - .02), (w + .24, d + .24, .42), style("stone"), 1.3)          # plinth
    for zf, back in ((Z0, False), (Z1, True)):                                                 # front and back
        for x in np.arange(X0 + .02, X1 - .05, 1.5):
            box(geom, (x, zf - (.0 if back else .07), y0 + .4), (.13, .08, top - y0 - .4), style("wood"), 1.2)
        box(geom, (X0 - .05, zf - (.0 if back else .08), top - .34), (w + .1, .09, .2), style("wood"), 1.3)
        box(geom, (X0 - .05, zf - (.0 if back else .08), y0 + .38), (w + .1, .09, .1), style("wood"), 1.3)
    for xf in (X0, X1):                                                                         # the ends
        for z in np.arange(Z0 + .02, Z1 - .05, 1.5):
            box(geom, (xf - .07, z, y0 + .4), (.08, .13, top - y0 - .4), style("wood"), 1.2)
    rise = max(1.0, d * .3)
    kawara_roof(geom, X0 - .35, (Z0 + Z1) * .5, top + .02, w + .7, d + .75, rise, style("wood"), style("roof"))
    tiers = 2 if w >= 16 and d >= 8 else 1 if w >= 10 and d >= 6 else 0
    bx, bw, bz, bd, by = X0, w, Z0, d, top + rise * .55
    for _ in range(tiers):
        bw, bd = bw * .58, bd * .55
        bx, bz = (X0 + X1) * .5 - bw / 2, (Z0 + Z1) * .5 - bd / 2
        h = 1.9
        box(geom, (bx, bz, by), (bw, bd, h), style("plaster"), 1.8)
        box(geom, (bx - .05, bz - .1, by + h - .3), (bw + .1, .12, .2), style("wood"), 1.25)
        for col in np.arange(bx + .1, bx + bw - .1, 1.3):
            box(geom, (col, bz - .07, by), (.12, .1, h), style("wood"), 1.2)
            if col + .85 < bx + bw:
                box(geom, (col + .24, bz - .065, by + .55), (.7, .09, .6), style("paper"), 1.05)
        r2 = max(.9, bd * .34)
        kawara_roof(geom, bx - .4, bz + bd / 2, by + h, bw + .8, bd + 1.0, r2, style("wood"), style("roof"))
        by = by + h + r2 * .5


# ------------------------------------------------------------------ one map
def build_town(mid):
    world, _ = gm.make(mid)
    catalog = json.load(open(gm.PROJ + "/data/map.json", encoding="utf-8"))
    name = catalog[mid]["name"]
    region = v2p.clan_of(mid, name)
    live = json.loads((LIVE_ENV / "index.json").read_bytes())
    row = live[mid]
    clusters = v2p.building_clusters(world)
    # Only roofed buildings are drawn the Crab way.  Roofless halls (castle yards strip their roofs) keep the
    # Comfy hall or keep that stood on them; a shell without its roof reads as a plain box.
    roofed = [c for c in clusters if any(o["blk"] == gm.ROOF for o in c[5])]
    own = {id(o) for c in roofed for o in c[5]}
    halls = [] if re.search(r"\b\dF\b", name) else hall_blocks(world, clusters)   # not inside keep floors
    own |= {id(o) for h, posts in halls for o in [h, *posts]}
    # (user 2026-12-12: the purple Comfy castle "looked like blurred shit") - in the castle districts the roofless
    # halls and keeps are built the Crab way too: stone plinth, plaster between dark posts, fitted kawara, and tiers
    # for a keep.  Keep floors, towers, stairs and rooms keep what they have.
    indoors = mid in getattr(gm, "INTERIORS", {}) or mid in getattr(gm, "ROOM_OFS", {})
    yard = ((name.startswith(("Shiro ", "Kyuden ")) or "castle" in name.lower()) and not indoors
            and not re.search(r"\b\dF\b", name) and not any(k in name.lower() for k in ("tower", "stair", "room")))
    # keep floors: the conversion stood a x5.8 Comfy pagoda inside the rooms; their walls are drawn instead (no roof)
    keep_floor = bool(re.search(r"\b\dF\b", name)) and name.startswith(("Shiro ", "Kyuden "))
    roofless = [c for c in clusters if c not in roofed] if (yard or keep_floor) else []
    own |= {id(o) for c in roofless for o in c[5]}
    if not own:                                    # nothing to draw: undo any earlier pass on this map exactly
        return dict(mid=mid, name=name, region=region, added=[], doors=None, files=[], boxes=[], restore=True)
    boxes = [(c[0] * .5 - .6, c[1] * .5 - .6, c[2] * .5 + .6, c[3] * .5 + .6) for c in roofed + roofless]
    volume = deepcopy(world)
    keep = {id(o) for o in world.objs if id(o) in own}
    volume.objs = [vo for o, vo in zip(world.objs, volume.objs) if id(o) in keep]
    volume.blk[:] = 0                              # the ground is drawn by route_ground; only buildings here
    hall_ids = {id(h) for h, _ in halls}
    for o, vo in zip(world.objs, volume.objs):
        if id(o) in hall_ids:
            vo["blk"] = gm.PLASTER                 # plaster walls between the dark posts, as in Hida's halls
    export_coast.STAGE = STAGE
    mats, normals = theme_materials(region)
    s = slug(region)
    style = lambda k: f"castle_{s}_{k}"
    geom = export_coast.Geometry()
    roofs = fitting_strip(geom, gm, volume, s)
    # smaller roofs (wall caps, stalls, narrow houses) get the same fitted kawara, chained by storey
    small = sorted((o for o in volume.objs if o["t"] == "fill" and o["blk"] == gm.ROOF and id(o) not in roofs),
                   key=lambda o: (o["x"], o["z"], o["w"], o["y"]))
    chains = []
    for o in small:
        last = chains[-1][-1] if chains else None
        if last and (o["x"], o["z"], o["w"]) == (last["x"], last["z"], last["w"]) and o["y"] == last["y"] + 1:
            chains[-1].append(o)
        else:
            chains.append([o])
    for chain in chains:
        low, high = chain[0], chain[-1]
        kawara_roof(geom, low["x"] * .5, (low["z"] + low["d"] * .5) * .5, (low["y"] + .2) * .5, low["w"] * .5,
                    low["d"] * .5 + .15, max(.4, (high["y"] - low["y"]) * .51 + .3), style("wood"), style("roof"))
        roofs.update(id(o) for o in chain)
    volume.objs = [o for o in volume.objs if id(o) not in roofs]
    for h, posts in halls:                         # a fitted kawara roof over each hall, a little past its posts
        x0, x1 = (h["x"] - 1) * .5, (h["x"] + h["w"] + 1) * .5
        z0, z1 = (h["z"] - 1) * .5, (h["z"] + h["d"] + 1) * .5
        top = (h["y"] + h["h"]) * .5
        kawara_roof(geom, x0 - .1, (z0 + z1) * .5, top + .05, x1 - x0 + .2, z1 - z0 + .3,
                    max(1.0, (z1 - z0) * .32), style("wood"), style("roof"))
        boxes.append((x0 - .6, z0 - .6, x1 + .6, z1 + .6))
    for c in (roofless if yard else []):
        crab_hall(geom, c, style)
    tiles = {gm.STONE: style("stone"), gm.KAIU: style("stone"), gm.STONEW: style("stone"),
             gm.WOOD: style("floor"), gm.PLANK: style("floor"), gm.DARKWOOD: style("wood"),
             gm.PLASTER: style("plaster"), gm.SHOJI: style("paper"), gm.ROOF: style("roof"),
             gm.TORII: style("accent"), gm.ROAD: style("stone")}
    body = world_mesh(gm, volume, tiles)
    for verts, uv, mat in zip(geom.faces, geom.uvs, geom.materials):
        body.quad([geom.vertices[i] for i in verts], uv, mat)
    # anything world_mesh still names by its generic styles takes the clan finish nearest in kind
    fallback = {"cliff": "stone", "path": "stone", "meadow": "floor", "kaiu_stone": "stone", "kaiu_wood": "wood",
                "kaiu_plaster": "plaster", "kaiu_shoji": "paper", "kaiu_roof": "roof", "kaiu_redwood": "accent"}
    body.materials = [style(fallback[m]) if m in fallback else m for m in body.materials]
    if not body.faces:
        return None
    model = f"{mid.lower()}_rs1_town"
    used = {m: mats[m] for m in dict.fromkeys(body.materials)}
    export_coast.export(model, body, used, normal_maps={k: v for k, v in normals.items() if k in used})
    # dressing: clan porch cloths flanking each real doorway, and the fitted door leaves
    cloth = porch_cloth(region)
    added = [[model, 0., 0., 0., 1., 0.]]
    for left, z, width, _ in getattr(world, "buildings", []):
        a, b = left + gm.PAD_X, z + gm.PAD_BOTTOM
        cx = a + width // 2
        cut = [o for o in world.objs if o["t"] == "fill" and o["blk"] == gm.VOID and o["x"] == cx - 1
               and o["z"] == b and o["w"] == 2 and o["h"] == 4]
        if not cut or b - 1 < 0:
            continue
        ground = (int(world.hgt[b - 1, min(cx, world.w - 1)]) + 1) * .5
        for x in (a * .5 + .75, (a + width) * .5 - .53):
            added.append([cloth, round(x, 3), round(ground + 2.72 + .022, 3), round(b * .5 - .32, 3), .85, 0., .062])
    try:
        doors = find_facades(gm, world, catalog[mid]["event"])
    except ValueError as e:                        # e.g. a doorway two portals claim: no fitted leaves, all else
        print("  doors skipped:", e)               # unchanged (the voxel doorway stays open as before)
        doors = []
    for door in doors:
        if door.get("event") is not None:
            door["swing"] = 47.0
    files = [f"{model}.mdl", f"{model}.pm", f"{cloth}.mdl", f"{cloth}.pm", f"tex/{cloth}.png"]
    files += [f"tex/{f}" for f, _ in used.values()] + [f"tex/{normals[k]}" for k in normals if k in used]
    return dict(mid=mid, name=name, region=region, added=added, doors=doors, files=sorted(set(files)), boxes=boxes)


def install(results):
    for r in results:
        for rel in r["files"]:
            dst = LIVE_ENV / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(STAGE / rel, dst)
    path = LIVE_ENV / "index.json"
    state = HERE / "rows"
    state.mkdir(exist_ok=True)
    for _ in range(20):
        try:
            index = json.loads(path.read_bytes())
            before = {}
            for r in results:
                mid = r["mid"]
                row = index[mid]
                prev = state / f"{mid}.town.json"
                old = json.loads(prev.read_text()) if prev.exists() else {"added": [], "removed": [], "doors": None}
                pl = [p for p in row.get("placements", []) if p not in old["added"]]
                # bring back any generic piece an earlier pass removed, then take away only those on roofed buildings
                pl += [p for p in old["removed"] if p not in pl]
                on = lambda p: p[0].startswith(GENERIC) and any(a <= p[1] <= c and b <= p[3] <= d for a, b, c, d in r["boxes"])
                removed = [p for p in pl if on(p)]
                pl = [p for p in pl if not on(p)] + r["added"]
                before[mid] = {"removed": removed,
                               "doors": old["doors"] if prev.exists() else row.get("doors")}
                row["placements"] = pl
                doors = before[mid]["doors"] if r.get("restore") else r["doors"]
                if doors is None:
                    row.pop("doors", None)
                else:
                    row["doors"] = doors
                prev.write_text(json.dumps({"added": r["added"], **before[mid]}), encoding="utf-8")
            tmp = path.with_suffix(".json.rstmp")
            tmp.write_bytes(json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
            os.replace(tmp, path)
            break
        except (OSError, PermissionError):
            time.sleep(.5)
    else:
        raise RuntimeError("index.json stayed locked")
    rec = HERE / "receipts"
    rec.mkdir(exist_ok=True)
    files = sorted({f for r in results for f in r["files"]})
    (rec / f"town-{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(json.dumps({
        "maps": [r["mid"] for r in results], "before": before, "files": files,
        "sha256": {f: sha256((LIVE_ENV / f).read_bytes()).hexdigest() for f in files}}, indent=1), encoding="utf-8")
    print(f"installed towns on {[r['mid'] for r in results]} ({len(files)} files)")


def generic_maps():
    index = json.loads((LIVE_ENV / "index.json").read_bytes())
    return sorted(m for m, r in index.items() if isinstance(r, dict)
                  and (any(p[0].startswith(GENERIC) or p[0] == f"{m.lower()}_rs1_town" for p in r.get("placements", []))
                       or r.get("terrain") == f"{m.lower()}_rs1_ground"))


def main():
    args = sys.argv[1:]
    mids = generic_maps() if "--all" in args else [a for a in args if a.startswith("M")]
    results = []
    for mid in mids:
        try:
            r = build_town(mid)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print("FAILED", mid, type(e).__name__, e)
            continue
        if r:
            print(mid, r["name"], r["region"], "restored" if r.get("restore") else
                  f'{len(r["added"]) - 1} cloths, {len(r["doors"])} doors', flush=True)
            results.append(r)
    if results and "--stage-only" not in args:
        install(results)


if __name__ == "__main__":
    main()
