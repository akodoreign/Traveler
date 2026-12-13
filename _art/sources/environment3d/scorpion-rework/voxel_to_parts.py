"""Replace a map's engine voxels with meshes: a smooth vivid ground, existing Comfy buildings on the voxel buildings'
footprints, Comfy props for the stock trees/lamps/rocks/shrines, Comfy rock along tall cliffs (user 2026-12-06:
"we have plenty of 3d parts that can be used where voxels were"; bright vibrant colours, never faded/washed out).

The .bw collision is untouched; the engine's voxel drawing is hidden (hideStockScenery) and the row's own props,
lights, gates and water are kept. Generated building fronts face +z in their sources, so they are placed at yaw pi
(gen_maps puts every front door on the low-z side, facing the camera).

python -E voxel_to_parts.py M348 [M349 ...] [--clan scorpion] [--stage-only] [--preview]
"""
from collections import defaultdict
from copy import deepcopy
import json
from math import pi
from pathlib import Path
import sys

import numpy as np
from PIL import Image

import scorpion_kit as kit
from scorpion_kit import Geometry, box, export, export_comfy, scan_material
import parts
import build_mask_market  # noqa: F401  (mesh_source for every Comfy generator)
import voxelize_coast
import env_io
import gen_maps as gm  # noqa: E402

ROWS_OUT = kit.HERE / "rows"
ROWS_OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------- clan by map
def clan_of(mid, name):
    n = name.lower()
    if any(k in n for k in ("tamori", "furnace", "crater", "lava")):
        return "volcanic"
    if any(k in n for k in ("togashi", "dragon", "mountain", "mirumoto")):
        return "dragon"
    if any(k in n for k in ("iuchi", "star field", "jade mine", "wind tunnel", "yotomo", "horsefair")):
        return "unicorn"
    if any(k in n for k in ("buried leaves", "ojatara", "autumn", "hafuna", "motobu", "miyahana", "soshi",
                            "refugee", "valley", "shioden", "perfume", "grave path", "bell hill")):
        return "autumn"
    if "kamen" in n or "kensu" in n:
        return "kamen"
    return "scorpion"


# ---------------------------------------------------------------- ground materials (vivid)
GROUND = {   # family -> (scan, tint, contrast)
    "grass": ("ambientcg_Grass004_1K_Color.jpg", (78, 172, 44), .24),
    "grass2": ("bayushi_garden_moss.png", (70, 156, 72), .22),
    "hedge": ("bayushi_garden_moss.png", (40, 150, 62), .34),
    "grass_b": ("bayushi_garden_moss.png", (150, 196, 70), .24),
    "dirt_b": ("bayushi_garden_moss.png", (104, 140, 56), .22),
    "grass_m": ("ambientcg_Grass004_1K_Color.jpg", (122, 186, 66), .24),
    "dirt_m": ("ambientcg_Rock051_1K_Color.jpg", (150, 128, 64), .20),
    "road": ("ambientcg_PavingStones119_1K_Color.jpg", (214, 150, 86), .22),
    "dirt": ("ambientcg_Rock051_1K_Color.jpg", (200, 112, 46), .20),
    "sand": ("ambientcg_PavingStones006_1K_Color.jpg", (240, 206, 140), .12),
    "stone": ("ambientcg_PavingStones127_1K_Color.jpg", (176, 160, 176), .20),
    "plank": ("ambientcg_WoodFloor043_1K_Color.jpg", (186, 104, 56), .18),
    "snow": ("ambientcg_Plaster001_1K_Color.jpg", (240, 246, 255), .08),
    "cliff": ("ambientcg_Rock001_1K_Color.jpg", (176, 118, 86), .26),
    "wall": ("ambientcg_Plaster001_1K_Color.jpg", (244, 226, 196), .08),
    "darkwood": ("ambientcg_Wood051_1K_Color.jpg", (96, 34, 30), .18),
    "roof": ("ambientcg_RoofingTiles013A_1K_Color.jpg", (176, 36, 46), .22),
    "torii": ("ambientcg_Wood051_1K_Color.jpg", (226, 52, 34), .14),
    "tatami": ("ambientcg_WoodFloor034_1K_Color.jpg", (206, 188, 110), .14),
    "bed": ("rock_01_diff_1k.jpg", (40, 82, 96), .18),
    "shadow": ("rock_01_diff_1k.jpg", (92, 40, 104), .22),
    "mud": ("bayushi_garden_moss.png", (92, 122, 34), .30),
}
CLAN_GROUND = {           # per-clan overrides
    "unicorn": {"roof": ("ambientcg_RoofingTiles013A_1K_Color.jpg", (118, 50, 176), .22),
                "grass": ("ambientcg_Grass004_1K_Color.jpg", (126, 186, 64), .24)},
    "dragon": {"roof": ("ambientcg_RoofingTiles013A_1K_Color.jpg", (30, 146, 98), .22),
               "cliff": ("ambientcg_Rock001_1K_Color.jpg", (124, 140, 176), .26)},
    "autumn": {"grass": ("autumn_valley_leaf_litter.png", (214, 120, 40), .26),
               "roof": ("ambientcg_RoofingTiles013A_1K_Color.jpg", (186, 70, 28), .22)},
    "kamen": {"roof": ("ambientcg_RoofingTiles013A_1K_Color.jpg", (120, 36, 140), .22)},
    "volcanic": {"cliff": ("ambientcg_Rock001_1K_Color.jpg", (150, 62, 38), .28),
                 "stone": ("ambientcg_Rock051_1K_Color.jpg", (176, 84, 44), .26),
                 "dirt": ("ambientcg_Rock051_1K_Color.jpg", (214, 110, 42), .24),
                 "roof": ("ambientcg_RoofingTiles013A_1K_Color.jpg", (30, 146, 98), .22)},
}


SHADOWLANDS = False                    # set per map: SL_GROUND is purple only in the Shadowlands, marsh mud elsewhere


def tile_family(t):
    T = gm
    if t in (T.ROAD,):
        return "road"
    if t in (T.GRASS, T.GRASS3):
        return "grass"
    if t in (T.GRASS2,):
        return "grass2"
    if t in (T.SAND, getattr(T, "SAND2", -1)):
        return "sand"
    if t in (T.STONEW, T.KAIU):
        return "stone"
    if t in (T.PLANK, T.WOOD):
        return "plank"
    if t == getattr(T, "SNOW", -1):
        return "snow"
    if t in (T.STONE,):
        return "cliff"
    if t in (T.PLASTER, T.SHOJI):
        return "wall"
    if t in (T.DARKWOOD,):
        return "darkwood"
    if t == T.ROOF:
        return "roof"
    if t == T.TORII:
        return "torii"
    if t == getattr(T, "TATAMI", -2) or t == getattr(T, "MATTING", -2) or (t & 31) == 9:     # mats, carpets
        return "tatami"
    if t == getattr(T, "SL_GROUND", -3):
        return "shadow" if SHADOWLANDS else "mud"
    if t in (T.WATER,):
        return "bed"
    return "dirt"


class Mats:
    def __init__(self, clan):
        self.clan, self.made = clan, {}

    def __call__(self, fam):
        name = f"scorp2_g_{self.clan}_{fam}"
        if name not in self.made:
            scan, tint, contrast = {**GROUND, **CLAN_GROUND.get(self.clan, {})}[fam]
            file = scan_material(name, scan, tint, contrast, size=256)
            if not scan.startswith("ambientcg_"):                         # mirror-tile scans that don't repeat
                a = np.asarray(Image.open(kit.STAGE / "tex" / file))
                top = np.concatenate([a, a[:, ::-1]], 1)
                Image.fromarray(np.concatenate([top, top[::-1]], 0)).save(kit.STAGE / "tex" / file)
            self.made[name] = (file, .9)
        return name


# ---------------------------------------------------------------- Comfy parts
BUILDINGS = {
    "scorpion": ["traveler_shutai_ward_toll_house", "traveler_kamatori_robe_house", "overland_merchant_porch_shop",
                 "traveler_pleasant_eaves_lantern_makers_workshop", "overland_white_plaster_storehouse",
                 "overland_retainer_courtyard_house"],
    "kamen": ["hisatu_maskmaker_workshop", "hisatu_maskmaker_teashop", "overland_merchant_porch_shop",
              "traveler_pleasant_eaves_lantern_makers_workshop"],
    "autumn": ["traveler_buried_leaves_market_store", "traveler_snowmelt_row_rice_house", "overland_fisher_cottage",
               "shioden_bellmakers_wood_shop", "overland_paper_lantern_tea_house"],
    "dragon": ["traveler_dragon_mountain_spring_tea_house", "traveler_snowmelt_row_rice_house",
               "overland_snow_cedar_house", "overland_white_plaster_storehouse"],
    "volcanic": ["traveler_dragon_mountain_spring_tea_house", "overland_snow_cedar_house"],
    "unicorn": ["traveler_kudo_caravan_storehouse", "overland_retainer_courtyard_house", "traveler_kamatori_robe_house",
                "overland_white_plaster_storehouse"],
}
# footprints 12 m wide or more (keeps, great halls) get a grand piece
GRAND = ["env_white_snow_inner_pagoda_4k", "crane_lantern_garden_daidoji_dinner_hall", "hiruto_courtyard_hall"]
PROPS = {   # stock fb (type, param) -> per clan (model, size); model names are existing packed/loose props
    "tree_l": {"scorpion": ("tortoise_prop_cedar", 1.0), "autumn": ("traveler_diorama_maple", 1.1),
               "dragon": ("castle_snow_pine_clear_root", 1.0), "unicorn": ("iuchi_diorama_birch", 1.0),
               "kamen": ("tortoise_prop_cedar", .9)},
    "tree_m": {"scorpion": ("castle_diorama_matsu", .95), "autumn": ("iuchi_diorama_autumn_maple", .95),
               "dragon": ("akodo_winter_pass_pine", .95), "unicorn": ("iuchi_diorama_birch", .85),
               "kamen": ("castle_diorama_matsu", .9)},
    "tree_s": {"scorpion": ("shutai_ward_willow", .8), "autumn": ("iuchi_diorama_autumn_maple", .7),
               "dragon": ("castle_diorama_matsu", .7), "unicorn": ("iuchi_brook_reeds", 1.2),
               "kamen": ("castle_diorama_matsu", .7)},
    "rock": {"*": ("river_cave_water_polished_boulder", .8)},
    "lamp": {"scorpion": ("bayushi_scarlet_lantern", .95), "kamen": ("kamen_hospitality_lantern", .95),
             "*": ("snake_den_stone_lantern", .9)},
    "statue": {"*": ("iuchi_deep_stone_shrine", .7)},
    "post": {"*": ("ojatara_stone_waypost", 1.0)},
}
LIGHT = {"lamp": (1.0, 4.4, 1.7, 0xff6a3aff)}
# interior furniture (gen_maps.furnish, recorded on MapSpec.furniture) -> the Comfy source drawn in its place
FURNITURE_PARTS = {"table": "kamen_scriptorium_desk", "lowchest": "castle_lacquer_supply_chest",
                   "box": "castle_lacquer_supply_chest", "box2": "castle_lacquer_supply_chest",
                   "bench": "cedar_bench", "counter": "kamen_sweet_cup_counter", "highchest": "castle_kitsuki_archive",
                   "shelf": "castle_kitsuki_archive", "ricebag": "ojatara_field_sacks"}


def furniture_part(kind, dims):
    key = FURNITURE_PARTS[kind]
    dims = tuple(round(float(v), 2) for v in dims)
    name = f"scorp2_f_{kind}_{int(dims[0] * 100)}x{int(dims[1] * 100)}x{int(dims[2] * 100)}"
    if not (kit.STAGE / f"{name}.pm").exists():
        export_comfy(name, key, dims, recolor=lambda rgb: parts.vivid_soft(rgb), trim_white=True, drop_base=.02)
        tex = kit.STAGE / "tex" / f"{name}.png"
        im = Image.open(tex)
        if max(im.size) > 1024:
            im.resize((1024, 1024)).save(tex)
    return name


def fb_kind(o):
    t, p = o["fbtype"], o["fbparam"]
    if t == 20:
        return {gm.TREE_L: "tree_l", gm.TREE_M: "tree_m", gm.TREE_S: "tree_s"}.get(p, "rock")
    if t == 2:
        return "lamp"
    if t == 3 and p == 14:
        return "statue"
    if t == 3:
        return "post"
    return None


def comfy_aspect(key):
    file, mesh = voxelize_coast.mesh_source(key)
    e = mesh.bounds[1] - mesh.bounds[0]
    return e / e[0]


def building_part(key, clan):
    name = f"scorp2_b_{clan}_{key.replace('traveler_', '')}"[:60]
    if not (kit.STAGE / f"{name}.pm").exists():
        a = comfy_aspect(key)
        export_comfy(name, key, tuple(float(v) for v in a * 6.0), recolor=parts.clan_recolor(clan), trim_white=True,
                     drop_base=.035)
    a = comfy_aspect(key)
    return name, a * 6.0


# ---------------------------------------------------------------- cliff dressing
CLIFF_ROCKS = (("rokugan_cliff_fold_buttress", (5.0, 7.2, 4.0)), ("lion_west_road_rock_folds", None),
               ("quarry_cut_rock", (3.6, 1.3, 3.6)))


def rock_part(key, dims, palette):
    name = f"scorp2_r_{palette}_{key}"[:64]
    if not (kit.STAGE / f"{name}.pm").exists():
        if dims is None:
            a = comfy_aspect(key)
            dims = tuple(float(v) for v in a * 5.0)
        ramp = parts.ROCK_COOL if palette == "cool" else parts.ROCK_WARM
        export_comfy(name, key, dims, recolor=parts.gradient(ramp), trim_white=True)
    pos = np.concatenate([p for p, *_ in env_io.model(name)])
    return name, pos.max(0) - pos.min(0)


def cliff_rocks(world, clan, models, rng, keep_clear=()):
    """Comfy rock along every natural drop of 2 m or more, sized to the drop, faced outward."""
    hgt = world.hgt.astype(int)
    D, Wd = hgt.shape
    natural = {"grass", "grass2", "dirt", "sand", "snow", "cliff", "mud", "shadow"}
    palette = "cool" if clan == "dragon" else "warm"
    out = []
    taken = np.zeros_like(hgt, bool)
    for z in range(1, D - 1):
        for x in range(1, Wd - 1):
            if taken[z, x] or tile_family(int(world.blk[z, x])) not in natural:
                continue
            for dz, dx in ((-1, 0), (0, -1), (0, 1), (1, 0)):
                drop = (hgt[z, x] - hgt[z + dz, x + dx]) * .5
                if drop < 2.0:
                    continue
                key, dims = CLIFF_ROCKS[(x * 7 + z * 3) % 3 if drop > 3 else 2]
                name, size = rock_part(key, dims, palette)
                s = float(np.clip(drop * 1.08 / size[1], .45, 1.9))
                yaw = np.arctan2(dx, dz) + pi + rng.uniform(-.35, .35)        # face out over the drop
                back = size[2] * s * .2                                       # set into the cliff: its face shows
                bx, bz = x * .5 + .25 + dx * .25 - dx * back, z * .5 + .25 + dz * .25 - dz * back
                fx, fz = bx + dx * size[2] * s * .5, bz + dz * size[2] * s * .5   # the front of the rock
                if any(abs(fx - kx) < kr and abs(fz - kz) < kr for kx, kz, kr in keep_clear):
                    continue
                y = (hgt[z + dz, x + dx] + 1) * .5
                out.append([name, round(float(bx), 3), round(float(y) - .1, 3), round(float(bz), 3), round(s, 3),
                            round(float(yaw), 3)])
                if name not in models:
                    models.append(name)
                r = max(2, int(size[0] * s * 1.05))                             # one rock per stretch of cliff
                taken[max(z - r, 0):z + r + 1, max(x - r, 0):x + r + 1] = True
                break
    return out


# ---------------------------------------------------------------- the world
def building_clusters(world):
    """Voxel buildings -> [(x0, z0, x1, z1, base_y, fills)] (blocks, padded). gen_maps' own footprints first
    (MapSpec.buildings, unpadded), then any other roofed group of fills."""
    fills = [o for o in world.objs if o["t"] == "fill"]
    building_tiles = {gm.ROOF, gm.PLASTER, gm.DARKWOOD, gm.SHOJI, gm.WOOD, gm.STONEW, gm.VOID, gm.PLANK}
    known = []
    taken = set()
    for bx, bz, bw, bd in getattr(world, "buildings", []):
        x0, z0 = bx + gm.PAD_X, bz + gm.PAD_BOTTOM
        x1, z1 = x0 + bw, z0 + bd
        own = [o for o in fills if o["blk"] in building_tiles and id(o) not in taken
               and o["x"] >= x0 - 2 and o["x"] + o["w"] <= x1 + 2 and o["z"] >= z0 - 2 and o["z"] + o["d"] <= z1 + 2]
        if not own:
            continue
        taken.update(id(o) for o in own)
        known.append((x0, z0, x1, z1, min(o["y"] for o in own), own))
    fills = [o for o in fills if id(o) not in taken]
    roofs = [o for o in fills if o["blk"] == gm.ROOF]
    # roofless voxel halls (the castle yards strip their roofs): a big tall wall box seeds a building too
    roofs += [o for o in fills if o["blk"] in (gm.PLASTER, gm.WOOD) and o["w"] * o["d"] >= 30 and o["h"] >= 4]
    groups = []
    for r in roofs:
        rect = [r["x"], r["z"], r["x"] + r["w"], r["z"] + r["d"]]
        for g in groups:
            if rect[0] <= g[2] + 1 and rect[2] >= g[0] - 1 and rect[1] <= g[3] + 1 and rect[3] >= g[1] - 1:
                g[:] = [min(g[0], rect[0]), min(g[1], rect[1]), max(g[2], rect[2]), max(g[3], rect[3])]
                break
        else:
            groups.append(rect)
    merged = True
    while merged:
        merged = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                a, b = groups[i], groups[j]
                if a[0] <= b[2] and a[2] >= b[0] and a[1] <= b[3] and a[3] >= b[1]:
                    groups[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                    del groups[j]
                    merged = True
                    break
            if merged:
                break
    out = known
    for g in groups:
        own = [o for o in fills if o["blk"] in building_tiles and o["x"] >= g[0] - 1 and o["x"] + o["w"] <= g[2] + 1
               and o["z"] >= g[1] - 1 and o["z"] + o["d"] <= g[3] + 1]
        walls = [o for o in own if o["blk"] in (gm.PLASTER, gm.DARKWOOD, gm.SHOJI, gm.WOOD)] or own
        x0, z0 = min(o["x"] for o in walls), min(o["z"] for o in walls)
        x1, z1 = max(o["x"] + o["w"] for o in walls), max(o["z"] + o["d"] for o in walls)
        base = min(o["y"] for o in own)
        out.append((x0, z0, x1, z1, base, own))
    return out


def seated_corners(world, top_draw, smooth, no_seat=()):
    """Corner heights of every cell top, smoothed as ground_mesh smooths them, then seated under walls.

    Smoothing averages a corner with neighbours up to a step away, so a floor dips by up to a quarter metre where it
    meets a lower cell. A wall standing on that floor then hovers over the dip (a slit of light under its foot). Rule:
    a wall (a solid fill column at least 1 m tall whose foot is at most a step above its cell, VOID carves removed)
    seats every corner it touches; any cell within a step of that foot lifts the shared corner to the foot. All cells
    sharing a corner agree on its height, so no crack opens between tops.
    """
    D, Wd = top_draw.shape
    pad = np.pad(top_draw, 1, mode="edge")
    C = np.empty((D, Wd, 4))
    for z in range(D):
        for x in range(Wd):
            own = top_draw[z, x]
            for k, (cz, cx) in enumerate(((0, 0), (0, 1), (1, 1), (1, 0))):
                nb = pad[z + cz:z + cz + 2, x + cx:x + cx + 2].ravel()
                near = nb[np.abs(nb - own) <= smooth]
                C[z, x, k] = near.mean() if len(near) else own
    ny = int(max(world.hgt.max(), max((o["y"] + o["h"] for o in world.objs if o["t"] == "fill"), default=0))) + 2
    solid = np.zeros((D, Wd, ny), bool)
    for carve in (False, True):
        for o in world.objs:
            if o["t"] != "fill" or id(o) in no_seat or (o["blk"] == gm.VOID) != carve:
                continue
            x0, z0, y0 = max(int(o["x"]), 0), max(int(o["z"]), 0), max(int(o["y"]), 0)
            solid[z0:int(o["z"] + o["d"]), x0:int(o["x"] + o["w"]), y0:int(o["y"] + o["h"])] = not carve
    seat = np.full((D + 1, Wd + 1), -np.inf)
    for z, x in zip(*np.nonzero(solid.any(2))):
        col = solid[z, x]
        lo = int(np.argmax(col))
        if not col[lo:lo + 2].all():
            continue                                           # thinner than 1 m: trim, sill, beam
        foot = lo * .5
        if not -.01 <= foot - top_draw[z, x] <= smooth + .01:
            continue                                           # a lintel or a raised piece, not standing here
        seat[z:z + 2, x:x + 2] = np.maximum(seat[z:z + 2, x:x + 2], foot)
    water = world.blk == gm.WATER                              # a pond bed never rises to a wall's foot
    for z in range(D):
        for x in range(Wd):
            for k, (cz, cx) in enumerate(((0, 0), (0, 1), (1, 1), (1, 0))):
                s_ = seat[z + cz, x + cx]
                if s_ > C[z, x, k] and s_ - top_draw[z, x] <= smooth + .01 and not water[z, x]:
                    C[z, x, k] = s_
    return C


# edge -> (own corner, neighbour's matching corner) for the four sides of a cell (corners 0..3 = x0z0, x1z0, x1z1, x0z1)
EDGE_MATCH = {(-1, 0): ((0, 3), (1, 2)), (1, 0): ((2, 1), (3, 0)), (0, -1): ((3, 2), (0, 1)), (0, 1): ((1, 0), (2, 3))}


def ground_mesh(world, mats, skip_fills, smooth=.55, seat_walls=False, no_seat=()):
    """Cell tops (smoothed where neighbours differ by a step or less), cliff faces, remaining fills as boxes.

    seat_walls: tops are seated under walls (seated_corners) and every face down to a neighbour reaches that
    neighbour's actual corner heights, so walls and step faces meet the floor with no slit.
    """
    g = Geometry()
    hgt = world.hgt.astype(float)
    top = (hgt + 1) * .5
    D, Wd = top.shape
    water = world.blk == gm.WATER
    top_draw = np.where(water, top - .55, top)
    pad = np.pad(top_draw, 1, mode="edge")
    zz, xx = np.indices(top.shape, dtype=float)
    rng = np.random.default_rng(hash(getattr(world, "mid", "")) & 0xffff)
    waves = rng.uniform(-.21, .21, (5, 3)) * [1, 1, 30]
    noise_at = lambda fx, fz: sum(np.sin(fx * f1 + fz * f2 + ph) for f1, f2, ph in waves) / 5
    # clipped hedges (Bayushi's Labyrinth): one lumpy leaf surface with rounded edges, never blocks
    hedge = ((world.blk == getattr(gm, "LABYRINTH_HEDGE", -1)) & (hgt >= np.median(hgt) + 4)
             & bool(getattr(world, "labyrinth", False)))
    hpad = np.pad(hedge, 1, mode="edge")
    bump = .09 * np.sin(xx * 1.7 + zz * .9) + .07 * np.cos(xx * .8 - zz * 1.9)
    bpad = np.pad(bump, 1, mode="edge")
    seated = seated_corners(world, top_draw, smooth, no_seat) if seat_walls else None
    for z in range(D):
        for x in range(Wd):
            if world.blk[z, x] == 0 and hgt[z, x] <= 0:
                continue
            own = top_draw[z, x]
            corners = []
            if hedge[z, x]:
                own = own + bump[z, x]
                for cz, cx in ((0, 0), (0, 1), (1, 1), (1, 0)):
                    nb = pad[z + cz:z + cz + 2, x + cx:x + cx + 2].ravel()
                    hb = hpad[z + cz:z + cz + 2, x + cx:x + cx + 2].ravel()
                    bb = bpad[z + cz:z + cz + 2, x + cx:x + cx + 2].ravel()
                    # shared by all four cells at the corner, so neighbouring hedge cells meet without cracks
                    hedge_top = max(v + b for v, h, b in zip(nb, hb, bb) if h)
                    vals = [v + b if h else hedge_top - .62 - b for v, h, b in zip(nb, hb, bb)]
                    corners.append(float(np.mean(vals)))
                x0, x1, z0, z1 = x * .5, x * .5 + .5, z * .5, z * .5 + .5
                pts = [(x0, z0, corners[0]), (x1, z0, corners[1]), (x1, z1, corners[2]), (x0, z1, corners[3])]
                g.quad(pts, [(p[0] / 1.6, p[1] / 1.6) for p in pts], mats("hedge"))
                for dz, dx, edge in ((-1, 0, (0, 1)), (1, 0, (2, 3)), (0, -1, (3, 0)), (0, 1, (1, 2))):
                    nz, nx = z + dz, x + dx
                    if 0 <= nz < D and 0 <= nx < Wd and hedge[nz, nx]:
                        continue
                    lower = top_draw[nz, nx] if 0 <= nz < D and 0 <= nx < Wd else 0.
                    a, b = pts[edge[0]], pts[edge[1]]
                    out = np.array([dx, dz]) * .06                      # the foot bulges a little
                    quad = [(a[0] + out[0], a[1] + out[1], lower), (b[0] + out[0], b[1] + out[1], lower),
                            (b[0], b[1], b[2]), (a[0], a[1], a[2])]
                    along = abs(b[0] - a[0]) + abs(b[1] - a[1])
                    g.quad(quad, [(a[0] / 1.6 + a[1] / 1.6, lower / 1.6), (b[0] / 1.6 + b[1] / 1.6, lower / 1.6),
                                  (b[0] / 1.6 + b[1] / 1.6, b[2] / 1.6), (a[0] / 1.6 + a[1] / 1.6, a[2] / 1.6)],
                           mats("hedge"))
                continue
            for cz, cx in ((0, 0), (0, 1), (1, 1), (1, 0)):
                nb = pad[z + cz:z + cz + 2, x + cx:x + cx + 2].ravel()
                near = nb[np.abs(nb - own) <= smooth]
                corners.append(near.mean() if len(near) else own)
            if seated is not None:
                corners = [float(v) for v in seated[z, x]]
            x0, x1, z0, z1 = x * .5, x * .5 + .5, z * .5, z * .5 + .5
            pts = [(x0, z0, corners[0]), (x1, z0, corners[1]), (x1, z1, corners[2]), (x0, z1, corners[3])]
            fam = tile_family(int(world.blk[z, x]))
            soft = ("grass", "grass2", "dirt", "mud", "sand", "snow")
            if fam in soft:
                # patches in quarter cells with a middle band, so a patch's edge fades and never steps by whole cells
                c = np.asarray(corners)
                for sz in (0, 1):
                    for sx in (0, 1):
                        u0, u1, v0, v1 = sx * .5, sx * .5 + .5, sz * .5, sz * .5 + .5
                        h = lambda u, v: (c[0] * (1 - u) * (1 - v) + c[1] * u * (1 - v) + c[2] * u * v +
                                          c[3] * (1 - u) * v)
                        sub = [(x0 + u0 * .5, z0 + v0 * .5, h(u0, v0)), (x0 + u1 * .5, z0 + v0 * .5, h(u1, v0)),
                               (x0 + u1 * .5, z0 + v1 * .5, h(u1, v1)), (x0 + u0 * .5, z0 + v1 * .5, h(u0, v1))]
                        n = noise_at(x + sx * .5 + .25, z + sz * .5 + .25)
                        f = fam
                        # ragged borders: a quarter cell may take its neighbour's ground (never across a step)
                        nz_, nx_ = z + (1 if sz else -1), x + (1 if sx else -1)
                        for az, ax in ((nz_, x), (z, nx_)):
                            if 0 <= az < D and 0 <= ax < Wd and abs(top_draw[az, ax] - own) <= smooth:
                                nf = tile_family(int(world.blk[az, ax]))
                                if nf != fam and nf in soft and (x * 13 + z * 7 + sx * 3 + sz * 5) % 3 == 0:
                                    f = nf
                                    break
                        if f in ("grass", "dirt"):
                            f = f + ("_b" if n > .36 else "_m" if n > .2 else "")
                        g.quad(sub, [(p[0] / 3.5, p[1] / 3.5) for p in sub], mats(f))
            else:
                g.quad(pts, [(p[0] / 3.5, p[1] / 3.5) for p in pts], mats(fam))
            # faces down to lower neighbours (cliffs, walls, terraces)
            for dz, dx, edge in ((-1, 0, (0, 1)), (1, 0, (2, 3)), (0, -1, (3, 0)), (0, 1, (1, 2))):
                nz, nx = z + dz, x + dx
                inside = 0 <= nz < D and 0 <= nx < Wd
                lower = top_draw[nz, nx] if inside else 0.
                la = lb = lower
                if seated is not None:
                    # reach the neighbour's real corners (smoothed or seated), never stop above them
                    (_, na), (_, nb_) = EDGE_MATCH[(dz, dx)]
                    if inside:
                        la, lb = min(lower, seated[nz, nx, na]), min(lower, seated[nz, nx, nb_])
                    a_, b_ = pts[edge[0]], pts[edge[1]]
                    if own - lower <= smooth and a_[2] - la <= .01 and b_[2] - lb <= .01:
                        continue
                    la, lb = min(la, a_[2]), min(lb, b_[2])
                elif own - lower <= smooth:
                    continue
                a, b = pts[edge[0]], pts[edge[1]]
                side = "cliff" if fam in ("grass", "grass2", "dirt", "sand", "snow", "road", "shadow", "mud") else fam
                quad = [(a[0], a[1], la), (b[0], b[1], lb), (b[0], b[1], b[2]), (a[0], a[1], a[2])]
                along = abs(b[0] - a[0]) + abs(b[1] - a[1])
                g.quad(quad, [(0, la / 2), (along / 2, lb / 2), (along / 2, b[2] / 2), (0, a[2] / 2)],
                       mats(side))
    for o in world.objs:
        if o["t"] != "fill" or id(o) in skip_fills or o["blk"] == gm.VOID:
            continue
        box(g, (o["x"] * .5, o["z"] * .5, o["y"] * .5), (o["w"] * .5, o["d"] * .5, o["h"] * .5),
            mats(tile_family(o["blk"])), 1.6)
    return g


def water_mesh(world, name):
    g = Geometry()
    top = (world.hgt.astype(float) + 1) * .5
    zs, xs = np.nonzero(world.blk == gm.WATER)
    for z, x in zip(zs, xs):
        y = top[z, x] - .12
        pts = [(x * .5, z * .5, y), (x * .5 + .5, z * .5, y), (x * .5 + .5, z * .5 + .5, y), (x * .5, z * .5 + .5, y)]
        g.quad(pts, [(p[0] / 4., p[1] / 4.) for p in pts], "scorp2_water")
    if not g.faces:
        return None
    tex = env_io.read(env_io.ENV + "tex/surf00.png")
    (kit.STAGE / "tex" / "scorp2_surf00.png").write_bytes(tex)
    export(name, g, {"scorp2_water": ("scorp2_surf00.png", .3)})
    return name


# ---------------------------------------------------------------- convert
_HEAD_INDEX = None


def original_row(mid):
    """The row as it was before any conversion (kept in rows/<mid>.orig.json; first taken from the committed index)."""
    global _HEAD_INDEX
    keep = ROWS_OUT / f"{mid}.orig.json"
    if keep.exists():
        return json.loads(keep.read_text(encoding="utf-8"))
    if _HEAD_INDEX is None:
        import subprocess
        raw = subprocess.run(["git", "show", "HEAD:_tools/rpgcobo-tool/project/resource/native_environment/index.json"],
                             capture_output=True, cwd=kit.REPO).stdout
        _HEAD_INDEX = json.loads(raw)
    row = _HEAD_INDEX.get(mid) or {}
    keep.write_text(json.dumps(row, indent=1), encoding="utf-8")
    return row



def convert(mid, clan=None, install=True):
    world, events = gm.make(mid)
    old = deepcopy(original_row(mid))
    catalog = json.load(open(gm.PROJ + "/data/map.json", encoding="utf-8"))
    name = catalog[mid]["name"]
    clan = clan or clan_of(mid, name)
    global SHADOWLANDS
    SHADOWLANDS = any(k in name.lower() for k in ("shadowland", "festering", "blight"))
    mats = Mats(clan)
    clusters = building_clusters(world)
    skip = {id(o) for c in clusters for o in c[5]}
    furniture = getattr(world, "furniture", [])
    for _, _, fills in furniture:
        skip.update(id(o) for o in fills)
    terrain = f"{mid.lower()}_scorp2_ground"
    geom = ground_mesh(world, mats, skip)
    export(terrain, geom, mats.made)
    models = [terrain]
    row = {k: v for k, v in old.items() if k not in ("terrain", "doors", "placements", "hideStockScenery")}
    row["terrain"] = terrain
    row["hideStockScenery"] = True
    if not old.get("water") and (world.blk == gm.WATER).any():
        w = water_mesh(world, f"{mid.lower()}_scorp2_water")
        if w:
            row["water"] = w
            models.append(w)
    boxes = [(c[0] * .5 - .5, c[1] * .5 - .5, c[2] * .5 + .5, c[3] * .5 + .5) for c in clusters]
    veg = ("cedar", "pine", "matsu", "maple", "birch", "willow", "reed", "grass", "flower", "cherry")
    row["placements"] = [p for p in old.get("placements", [])
                         if any(v in p[0] for v in veg)
                         or not any(a <= p[1] <= c and b <= p[3] <= d for a, b, c, d in boxes)]
    pick = BUILDINGS[clan]
    used = defaultdict(int)
    placed = []
    for x0, z0, x1, z1, base, _ in clusters:
        fw, fd = (x1 - x0) * .5, (z1 - z0) * .5
        inter = max((max(0, min(x1, b[2]) - max(x0, b[0])) * max(0, min(z1, b[3]) - max(z0, b[1])) for b in placed),
                    default=0)
        if inter > .3 * (x1 - x0) * (z1 - z0):                       # gen_maps overlaps a few; one house is enough
            continue
        placed.append((x0, z0, x1, z1))
        best = None
        for key in (GRAND[:1] if fw >= 12 and fd >= 7 else GRAND if fw >= 12 else pick):   # deep: the keep
            try:
                pname, dims = building_part(key, clan)
            except FileNotFoundError:
                continue
            s = min(fw / dims[0], fd / dims[2]) * 1.06
            score = abs(dims[0] / dims[2] - fw / max(fd, .5)) + .4 * used[key]
            if best is None or score < best[0]:
                best = (score, pname, s, key)
        if not best:
            continue
        _, pname, s, key = best
        used[key] += 1
        if pname not in models:
            models.append(pname)
        cx, cz = (x0 + x1) * .25, (z0 + z1) * .25
        row["placements"].append([pname, round(cx, 3), round(base * .5 + .02, 3), round(cz, 3), round(s, 3), pi])
    interior = world.w * world.d < 3000 or "interior" in (old.get("terrain") or "")
    castle = any(k in name for k in ("Kyuden", "Shiro ", "castle"))           # masonry walls are not cliffs
    if not interior and not castle and not getattr(world, "labyrinth", False):
        clear = [((a + c) * .25, (b + d) * .25, max(c - a, d - b) * .3 + 1.5) for a, b, c, d, *_ in clusters]
        clear += [(e["pos"][0] * .5 + .25, e["pos"][2] * .5 + .25, 1.6) for e in events.ev.values() if "pos" in e]
        row["placements"] += cliff_rocks(world, clan, models, np.random.default_rng(len(mid)), clear)
    for kind, rot, fills in furniture:
        if kind not in FURNITURE_PARTS or not fills:
            continue
        x0 = min(o["x"] for o in fills); z0 = min(o["z"] for o in fills)
        x1 = max(o["x"] + o["w"] for o in fills); z1 = max(o["z"] + o["d"] for o in fills)
        y0 = min(o["y"] for o in fills); y1 = max(o["y"] + o["h"] for o in fills)
        w_, d_, h_ = (x1 - x0) * .5, (z1 - z0) * .5, (y1 - y0) * .5
        if rot in (1, 3):
            w_, d_ = d_, w_
        try:
            name_ = furniture_part(kind, (w_, h_, d_))
        except (FileNotFoundError, ValueError) as e:
            print("  furniture", kind, e)
            continue
        if name_ not in models:
            models.append(name_)
        row["placements"].append([name_, round((x0 + x1) * .25, 3), round(y0 * .5 + .01, 3), round((z0 + z1) * .25, 3),
                                  1.0, round(pi + (rot or 0) * pi / 2, 3)])
    for o in world.objs:
        if o["t"] != "fb":
            continue
        kind = fb_kind(o)
        if not kind:
            continue
        if getattr(world, "labyrinth", False) and world.blk[o["z"], o["x"]] == gm.LABYRINTH_HEDGE                 and world.hgt[o["z"], o["x"]] >= np.median(world.hgt) + 4:
            continue                                                            # not inside a hedge
        table = PROPS[kind]
        model, size = table.get(clan) or table.get("*") or table.get("dragon" if clan == "volcanic" else "scorpion")
        x, z, y = o["x"] * .5 + .25, o["z"] * .5 + .25, o["y"] * .5
        yaw = (o.get("rot") or 0) * pi / 2 + (x * 1.7 % 1.0 if kind.startswith("tree") else 0)
        row["placements"].append([model, round(x, 3), round(y + .02, 3), round(z, 3), size, round(yaw, 3)])
        if kind in LIGHT:
            lift, rad, power, col = LIGHT[kind]
            row.setdefault("poolLights", []).append([round(x, 3), round(y + lift, 3), round(z, 3), rad, power, col])
    extra = ROWS_OUT / f"{mid}.extra.json"                          # hand-placed pieces from map builders
    if extra.exists():
        ex = json.loads(extra.read_text(encoding="utf-8"))
        row["placements"] += ex.get("placements", [])
        row.setdefault("poolLights", []).extend(ex.get("poolLights", []))
        models += [m for m in ex.get("models", []) if m not in models]
    row["placements"] = smooth_placements(row["placements"], models)
    (ROWS_OUT / f"{mid}.json").write_text(json.dumps(row, indent=1), encoding="utf-8")
    print(mid, name, clan, "buildings", len(clusters), "placements", len(row["placements"]))
    if install:
        own = [m for m in models]
        kit.install({mid: row}, own, receipt=f"rows/{mid}-receipt.json")
    return row


def main():
    args = sys.argv[1:]
    clan = args[args.index("--clan") + 1] if "--clan" in args else None
    mids = [a for a in args if a.startswith("M")]
    for mid in mids:
        convert(mid, clan, install="--stage-only" not in args)



# ---------------------------------------------------------------- voxel props -> their smooth Comfy sources
import re as _re
from functools import lru_cache as _cache

_GLB = None


def _glb_for(name):
    global _GLB
    if _GLB is None:
        _GLB = [f.name for f in voxelize_coast.MODELS.glob("*.glb")]
    base = _re.sub(r"_(story_palette|v2)$", "", name)
    for f in sorted(_GLB):
        m = _re.match(rf"^(traveler_env_coast_|traveler_)?({_re.escape(base)}(_v2)?)_\d+_?\.glb$", f)
        if m:
            return m.group(2) if f.startswith("traveler_env_coast_") else (
                f[len("traveler_"):].rsplit("_", 2)[0] if f.startswith("traveler_") else None)
    return None


@_cache(None)
def is_voxel(name):
    try:
        model_parts = env_io.model(name)
    except FileNotFoundError:
        return False
    al = tot = 0
    for pos, tri, uv, tex in model_parts:
        a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
        n = np.cross(b - a, c - a)
        ln = np.linalg.norm(n, axis=1)
        n = n[ln > 1e-9] / ln[ln > 1e-9, None]
        al += int((np.abs(n).max(1) > .999).sum())
        tot += len(n)
    return tot > 300 and al / max(tot, 1) > .93


# reviewed 2026-12-06 (contact sheet): sources that read worse than their voxel version stay voxel
SMOOTH_REJECT = {"scorpion_grove_cedar_v2", "coast_pine", "shadowlands_burnt_stump", "shadowlands_shards",
                 "bayushi_household_well", "dragon_forest_torii", "dragon_inn_hanging_screen"}


# voxel props whose own source is poor: an existing smooth model of the same thing instead
SUBSTITUTE = {"bayushi_household_well": "fever_village_well", "scorpion_grove_cedar_v2": "tortoise_prop_cedar",
              "coast_pine": "traveler_diorama_pine", "shadowlands_burnt_stump": "phoenix_east_dead_cedar_rooted",
              "dragon_forest_torii": "isawa_torii_vermilion_fitted"}


@_cache(None)
def smooth_prop(name):
    """-> (smooth model name, (dx, dy, dz) offset of the voxel bbox's base centre) or None."""
    if name in SMOOTH_REJECT or not is_voxel(name):
        return None
    key = _glb_for(name)
    if key is None:
        return None
    pos = np.concatenate([p for p, *_ in env_io.model(name)])
    lo, hi = pos.min(0), pos.max(0)
    dims = tuple(float(v) for v in np.maximum(hi - lo, .05))
    out = f"scorp2_m_{name}"[:64]
    if not (kit.STAGE / f"{out}.pm").exists():
        try:
            export_comfy(out, key, dims, recolor=lambda rgb: parts.vivid_soft(rgb), trim_white=True)
        except (FileNotFoundError, ValueError, AttributeError) as e:
            print("  no smooth source for", name, e)
            return None
        tex = kit.STAGE / "tex" / f"{out}.png"
        im = Image.open(tex)
        if max(im.size) > 1024:
            im.resize((1024, 1024)).save(tex)
    off = ((lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2)
    return out, tuple(float(v) for v in off)


def smooth_placements(placements, models):
    out = []
    for p in placements:
        if p[0] in SUBSTITUTE:
            p = [SUBSTITUTE[p[0]], *p[1:]]
        s = smooth_prop(p[0])
        if s:
            name, (ox, oy, oz) = s
            size, yaw = p[4], p[5] if len(p) > 5 else 0.
            c, sn = np.cos(yaw), np.sin(yaw)
            dx, dz = (ox * c + oz * sn) * size, (-ox * sn + oz * c) * size
            p = [name, round(p[1] + dx, 3), round(p[2] + oy * size, 3), round(p[3] + dz, 3), *p[4:]]
        else:
            p = [vivid_copy(p[0]), *p[1:]]
        if p[0].startswith("scorp2_") and p[0] not in models:
            models.append(p[0])
        out.append(p)
    return out


@_cache(None)
def vivid_copy(name):
    """A copy of an existing model whose textures are lifted (saturation and light), named scorp2_v_<name>."""
    if name.startswith("scorp2_") or "_scorp2_" in name:
        return name
    out = f"scorp2_v_{name}"[:64]
    if (kit.STAGE / f"{out}.pm").exists():
        return out
    try:
        pm = env_io.read(env_io.ENV + name + ".pm").decode("utf-8")
    except FileNotFoundError:
        return name
    model_file = _re.search(r'modeldata = "([^"]+)"', pm).group(1)
    (kit.STAGE / f"{out}.mdl").write_bytes(env_io.read(env_io.ENV + model_file))
    pm = pm.replace(f'modeldata = "{model_file}"', f'modeldata = "{out}.mdl"')
    for tex in set(_re.findall(r'texture0 = "tex/([^"]+)"', pm)):
        new = f"scorp2_v_{tex}"
        if not (kit.STAGE / "tex" / new).exists():
            try:
                im = Image.open(__import__("io").BytesIO(env_io.read(env_io.ENV + "tex/" + tex)))
            except FileNotFoundError:
                continue
            alpha = im.getchannel("A") if im.mode == "RGBA" else None
            rgb = np.clip(parts.vivid_soft(np.asarray(im.convert("RGB")), 1.45, 1.12), 0, 255).astype(np.uint8)
            res = Image.fromarray(rgb)
            if alpha is not None:
                res.putalpha(alpha)
            res.save(kit.STAGE / "tex" / new)
        pm = pm.replace(f'"tex/{tex}"', f'"tex/{new}"')
    for tex in set(_re.findall(r'"tex/([^"]+)"', pm)):                   # normal maps etc.: copied as they are
        if not tex.startswith("scorp2_"):
            new = f"scorp2_v_{tex}"
            try:
                (kit.STAGE / "tex" / new).write_bytes(env_io.read(env_io.ENV + "tex/" + tex))
            except FileNotFoundError:
                continue
            pm = pm.replace(f'"tex/{tex}"', f'"tex/{new}"')
    (kit.STAGE / f"{out}.pm").write_text(pm, encoding="utf-8")
    return out


if __name__ == "__main__":
    main()
