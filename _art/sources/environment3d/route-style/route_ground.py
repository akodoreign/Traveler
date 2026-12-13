"""Traveler route style: one ground treatment for every path, matched to the reference routes.

Reference look (user 2026-12-12: "Good ones: Crab route (Hida castle, Hida village...), Tortoise Cove, coastline
caves; meh to the rest"): Kyuden Hida's town and Maw gate (isawa-mountain/hida-overland), the Tortoise Cove tide
cave (isawa-mountain/tortoise-cove-interior) and the Yasuki sea and smugglers' caves.  What those share:

  * deep, rich, saturated mid-to-dark values (never neon, never washed out: memories vibrant-3d-parts and
    clan-colors-deep), one coherent palette per region;
  * scanned detail normalised about its median at low contrast (the Hida recipe), so the relief reads but the
    colour stays clean; a normal map on stone;
  * smooth colour fields: sand runs into turf, rock into floor, with no cell-sized squares;
  * depth: darker feet under cliffs and walls, grounded buildings.

The weaker routes were all converted by scorpion-rework/voxel_to_parts.py (`mNNN_scorp2_ground`, 139 maps): one
material per tile family, so grass, dirt and road meet in hard squares, with neon tints and no shading.  This
module rebuilds only that ground mesh: the same geometry (the .bw collision is untouched), surfaced with a few
shared neutral detail textures tinted per vertex (the engine's COLOR1 stream, multiplied in pbr.basic), from a
blurred, weathered, occluded colour field.  Every other part of the row (buildings, props, lights, water, gates)
is kept as it is.

Run with the Comfy 3D Python:  C:/AI/comfy-3d/venv/Scripts/python.exe -E route_ground.py M390 [M347 ...]
    [--stage-only]   build into route-style/stage without touching the live index
    [--all]          every row whose terrain is still an mNNN_scorp2_ground
"""
from hashlib import sha256
import json
from math import pi
import os
from pathlib import Path
import shutil
import struct
import sys
import time

import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter

HERE = Path(__file__).resolve().parent
ART = HERE.parent
SCORP = ART / "scorpion-rework"
sys.path[:0] = [str(SCORP)]
os.chdir(SCORP)                         # gen_maps and the kit resolve some paths relative to the working folder

import scorpion_kit as kit              # noqa: E402
import voxel_to_parts as v2p            # noqa: E402
from export_coast import Geometry, quad_tangents  # noqa: E402

gm = v2p.gm
LIVE_ENV = kit.LIVE_ENV
STAGE = HERE / "stage/resource/native_environment"
(STAGE / "tex").mkdir(parents=True, exist_ok=True)
SURFACES = kit.SURFACES
VERSION = "rs1"                          # asset names: mNNN_rs1_ground, rs1_* shared textures

# ------------------------------------------------------------------ palettes
# Target surface colours (sRGB, what the eye should see in daylight), per region.  Anchors: Hida turf (67,110,42),
# Hida slate gravel (134,141,163), Isawa indigo granite (56,79,126), Yasuki clear aqua shallows.
BASE = {
    "meadow": (60, 114, 38), "meadow_lit": (96, 144, 44), "earth": (128, 86, 50), "path": (160, 112, 64),
    "mud": (54, 84, 36), "sand": (198, 164, 108), "snow": (226, 236, 250), "rock": (128, 86, 72),
    "bed": (30, 74, 96), "taint": (70, 30, 72), "paving": (150, 132, 114),
}
REGION = {
    # Scorpion: crimson and lacquer architecture over a deep green country, warm ochre roads.
    "scorpion": {"paving": (152, 124, 110)},
    # City of Masks / Kensu plains: the same country, roads a little paler where the masks are sold.
    "kamen": {"path": (162, 120, 74), "paving": (158, 134, 112)},
    # Autumn valley (Buried Leaves, Ojatara, Hafuna): russet leaf litter with green under it.
    "autumn": {"meadow": (78, 106, 36), "meadow_lit": (176, 88, 30), "earth": (112, 70, 42),
               "path": (164, 116, 66), "rock": (134, 92, 66), "paving": (150, 128, 108)},
    # Dragon mountains: alpine turf, indigo-slate rock (the Isawa granite), slate trails.
    "dragon": {"meadow": (54, 104, 58), "meadow_lit": (78, 128, 62), "earth": (112, 86, 64),
               "path": (120, 124, 142), "rock": (70, 86, 124), "paving": (142, 130, 114)},
    # Unicorn plains: golden steppe grass, pale dust roads.
    "unicorn": {"meadow": (92, 126, 44), "meadow_lit": (136, 150, 58), "earth": (138, 100, 58),
                "path": (172, 128, 76), "rock": (146, 112, 74), "paving": (160, 140, 112)},
    # Lion lands: golden plains turf, warm ochre roads, sandstone rock, honey paving.
    "lion": {"meadow": (88, 122, 40), "meadow_lit": (160, 146, 52), "earth": (136, 96, 54),
             "path": (176, 128, 70), "rock": (150, 108, 70), "paving": (164, 136, 98)},
    # Tamori's volcano: burnt umber ground, oxblood basalt.
    "volcanic": {"meadow": (84, 60, 40), "meadow_lit": (108, 74, 44), "earth": (92, 52, 40),
                 "path": (152, 90, 52), "rock": (84, 48, 48), "mud": (60, 40, 34), "paving": (120, 96, 88)},
    # homogenize_route.py (user 2026-12-12: "look for non homogenized maps and do what we have been doing"):
    # Crane coast: blue-green turf, silvered gravel, blue-grey granite, pale shore sand, cool dressed paving.
    "crane": {"meadow": (52, 108, 62), "meadow_lit": (84, 136, 70), "earth": (116, 90, 70),
              "path": (150, 144, 136), "rock": (84, 98, 126), "sand": (206, 186, 140), "paving": (146, 144, 150)},
    # Phoenix: green turf going gold, red-ochre roads, rust sandstone, warm vermilion-grey paving.
    "phoenix": {"meadow": (66, 110, 38), "meadow_lit": (152, 122, 42), "earth": (130, 76, 46),
                "path": (172, 104, 58), "rock": (122, 72, 58), "paving": (156, 122, 102)},
    # Mantis isles: deep tropical green, coral-sand roads, dark green-black basalt, bright shore sand.
    "mantis": {"meadow": (40, 112, 50), "meadow_lit": (92, 148, 44), "earth": (116, 82, 52),
               "path": (180, 150, 98), "rock": (70, 84, 74), "sand": (214, 188, 128), "paving": (148, 138, 110)},
    # Crab (Yasuki, Hoshi-no-Ichi): Hida's turf, slate gravel, dark granite.
    "crab": {"meadow": (67, 110, 42), "meadow_lit": (92, 132, 48), "earth": (104, 82, 62),
             "path": (134, 141, 163), "rock": (60, 72, 100), "paving": (122, 128, 148)},
    # Otosan Uchi and the year-400 houses: imperial gold-green lawns, honey roads, warm grey stone.
    "imperial": {"meadow": (58, 108, 42), "meadow_lit": (112, 140, 50), "earth": (126, 88, 54),
                 "path": (176, 138, 88), "rock": (116, 98, 90), "paving": (168, 146, 116)},
    # Ronin roads (Cakon, the eta quarters, Floating Flowers, the Wounded Lion): river green, umber mud lanes.
    "ronin": {"meadow": (58, 102, 44), "meadow_lit": (100, 124, 50), "earth": (110, 78, 54),
              "path": (148, 112, 76), "rock": (92, 84, 80), "mud": (56, 76, 40), "paving": (136, 122, 108)},
}
FAMILY_COLOUR = {"paving": "paving", "stone": "paving", "grass": "meadow", "grass2": "meadow", "grass3": "meadow", "dirt": "earth", "road": "path",
                 "mud": "mud", "sand": "sand", "snow": "snow", "cliff": "rock", "bed": "bed", "shadow": "taint"}
# Which shared detail texture a top surface uses (the pattern), independent of its colour.
FAMILY_DETAIL = {"paving": "paving", "stone": "paving", "grass": "meadow", "grass2": "meadow", "dirt": "earth", "road": "earth", "mud": "earth",
                 "sand": "earth", "bed": "earth", "shadow": "earth", "snow": "snow", "cliff": "rock"}

# Shared detail textures: (scan, mean brightness, contrast, blur, metres per repeat, roughness, normal map).
# Grey, so the vertex colour carries the hue; vertex colour = target / mean.
DETAIL = {
    "meadow": ("ambientcg_Grass004_1K_Color.jpg", .78, .26, .40, 2.6, .93, None),
    "earth": ("ambientcg_Rock051_1K_Color.jpg", .78, .20, .50, 3.0, .92, None),
    "rock": ("rock_01_diff_1k.jpg", .76, .22, .45, 3.6, .90, "rock_01_nor_gl_1k.jpg"),
    "snow": ("ambientcg_Rock001_1K_Color.jpg", .96, .03, .70, 4.0, .88, None),
    "paving": ("ambientcg_PavingStones127_1K_Color.jpg", .76, .30, .40, 2.4, .86, "ambientcg_PavingStones127_1K_NormalGL.jpg"),
}
CLAN_FINISH = {"stone": "stone", "wall": "plaster", "plank": "floor", "darkwood": "wood", "roof": "roof",
               "torii": "accent"}
TOWN_WORDS = ("kyuden", "shiro", "castle", "town", "city", "village", "district", "market", "quarter", "ward")


# Story surfaces carried over from the Unicorn-route ground overlays this replaces (rebuild_unicorn_route.py).
MAP_COLOUR = {
    "M390": {"taint": (62, 47, 43)},                                   # the burned fields, not missing houses
    "M392": {"meadow": (170, 156, 118), "meadow_lit": (190, 178, 136)},  # Hafuna's salted fields
}
OVERLAY = "_unicorn_route_v1_ground"


def palette(region, mid=None):
    return {**BASE, **REGION.get(region, {}), **MAP_COLOUR.get(mid, {})}


# ------------------------------------------------------------------ shared textures
def detail_textures():
    made = {}
    for key, (scan, mean, contrast, blur, _rep, rough, normal) in DETAIL.items():
        name = f"{VERSION}_detail_{key}"
        grey = Image.open(SURFACES / scan).convert("L").resize((512, 512), Image.LANCZOS)
        a = np.asarray(grey.filter(ImageFilter.GaussianBlur(blur)), dtype=float)
        detail = np.clip((a - np.median(a)) / max(4., a.std()), -1.8, 1.8)
        v = np.clip(255 * mean * (1 + contrast * detail), 0, 255).astype(np.uint8)
        Image.fromarray(np.dstack([v, v, v])).save(STAGE / "tex" / f"{name}.png")
        n_name = None
        if normal:
            n_name = f"{VERSION}_detail_{key}_n"
            im = Image.open(SURFACES / normal).convert("RGB").resize((512, 512), Image.LANCZOS)
            n = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), dtype=float) / 127.5 - 1.
            n[..., :2] *= .45
            n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
            Image.fromarray(np.uint8(np.clip(127.5 * (n + 1), 0, 255))).save(STAGE / "tex" / f"{n_name}.png")
            n_name += ".png"
        made[f"{VERSION}_{key}"] = (f"{name}.png", rough, n_name, mean)
    return made


# ------------------------------------------------------------------ the colour field
def colour_field(world, region, families, row, clusters, sub=4):
    """RGB target colour at every 1/sub of a cell (0.5 m / sub), plus the field's grid scale."""
    pal = palette(region, world.mid)
    D, Wd = world.blk.shape
    cols = np.zeros((D, Wd, 3))
    known = np.zeros((D, Wd))
    for z in range(D):
        for x in range(Wd):
            key = FAMILY_COLOUR.get(families[z][x])
            if key:
                cols[z, x] = pal[key]
                known[z, x] = 1.
    up = lambda a: np.repeat(np.repeat(a, sub, 0), sub, 1)
    C, M = up(cols), up(known)
    # Broad soft transitions (about 0.7 m), never bleeding non-ground surfaces in.
    sigma = .7 / (.5 / sub)
    num = np.stack([gaussian_filter(C[..., k] * M, sigma) for k in range(3)], -1)
    den = gaussian_filter(M, sigma)[..., None]
    field = np.where(den > 1e-3, num / np.maximum(den, 1e-3), C)
    h, w = field.shape[:2]
    zz, xx = np.indices((h, w), dtype=float) * (.5 / sub)            # metres
    rng = np.random.default_rng(int(world.mid[1:]) if world.mid[1:].isdigit() else 7)

    def octave(scale, n=4):
        out = np.zeros((h, w))
        for _ in range(n):
            a, b, ph = rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0, 2 * pi)
            k = 2 * pi / scale / max(np.hypot(a, b), .3)
            out += np.sin((xx * a + zz * b) * k + ph + .6 * np.sin(zz * k * .7 - xx * k * .4))
        return out / n

    # Weathering: broad sunlit drifts in the turf, a little value change everywhere.
    meadowish = np.clip(1 - np.abs(field - np.asarray(pal["meadow"])).sum(-1) / 90., 0, 1)[..., None]
    drift = np.clip(octave(11.) * 1.7 + .2, 0, 1)[..., None] * .7
    field = field + meadowish * drift * (np.asarray(pal["meadow_lit"]) - field)
    muddy = np.clip(1 - np.abs(field - np.asarray(pal["mud"])).sum(-1) / 60., 0, 1)[..., None]
    field *= 1 - muddy * np.clip(octave(5.5) * 1.5, 0, 1)[..., None] * .35        # standing wet in the marsh
    field *= (1 + .10 * octave(4.2) + .05 * octave(1.7))[..., None]
    grey = field.mean(-1, keepdims=True)
    field = grey + (field - grey) * 1.2

    # Ambient occlusion: the foot of every rise within ~1.5 m darkens (cliffs, walls, terraces).
    top = (world.hgt.astype(float) + 1) * .5
    rise = maximum_filter(top, size=7) - top
    rise = gaussian_filter(np.clip(rise, 0, 3.), 1.0)
    ao = 1 - .30 * np.clip(up(rise) / 2.0, 0, 1)
    # Contact shade: buildings and trees sit in their own shadow.
    contact = np.zeros((h, w))
    for x0, z0, x1, z1, *_ in clusters:
        a0, b0, a1, b1 = x0 * .5, z0 * .5, x1 * .5, z1 * .5
        dx = np.maximum(np.maximum(a0 - xx, xx - a1), 0)
        dz = np.maximum(np.maximum(b0 - zz, zz - b1), 0)
        contact = np.maximum(contact, np.clip(1 - np.hypot(dx, dz) / .9, 0, 1) * .38)
    veg = ("cedar", "pine", "matsu", "maple", "birch", "willow", "tree", "conifer")
    for p in row.get("placements", []):
        if any(k in p[0] for k in veg) and "reed" not in p[0]:
            r = 1.1 * float(p[4])
            d = np.hypot(xx - p[1], zz - p[3])
            contact = np.maximum(contact, np.clip(1 - d / r, 0, 1) ** 1.5 * .26)
    field *= (ao * (1 - contact))[..., None]
    return np.clip(field, 0, 255), (.5 / sub)


def sample(field, step, x, z):
    """Bilinear field colour at metres x, z (field samples sit at the centres of their sub-cells)."""
    fx, fz = np.asarray(x) / step - .5, np.asarray(z) / step - .5
    return np.stack([map_coordinates(field[..., k], [fz, fx], order=1, mode="nearest") for k in range(3)], -1)


# ------------------------------------------------------------------ the ground
class FamilyMats:
    """Stands in for voxel_to_parts.Mats: records the tile family of every quad instead of making a material."""
    def __call__(self, fam):
        return "fam:" + fam


def build_ground(mid):
    world, events = gm.make(mid)
    catalog = json.load(open(gm.PROJ + "/data/map.json", encoding="utf-8"))
    name = catalog[mid]["name"]
    region = v2p.clan_of(mid, name)
    v2p.SHADOWLANDS = any(k in name.lower() for k in ("shadowland", "festering", "blight"))
    live = json.loads((LIVE_ENV / "index.json").read_bytes())
    row = live[mid]
    assert row.get("terrain") in (f"{mid.lower()}_scorp2_ground", f"{mid.lower()}_{VERSION}_ground"), row.get("terrain")
    clusters = v2p.building_clusters(world)
    skip = {id(o) for c in clusters for o in c[5]}
    for _, _, fills in getattr(world, "furniture", []):
        skip.update(id(o) for o in fills)
    import route_buildings as rb
    import re
    for h, posts in ([] if re.search(r"\b\dF\b", name) else rb.hall_blocks(world, clusters)):   # drawn by route_buildings
        skip.update(id(o) for o in [h, *posts])
    skip.update(id(o) for o in rb.stray_caps(world, clusters))   # caps over a Comfy-replaced stall: not drawn
    sculpt, _boxes = backdrop_cliffs(world)
    if mid in getattr(gm, "INTERIORS", {}) or mid in getattr(gm, "ROOM_OFS", {}):
        sculpt = []                                    # indoors, thick walls are walls: no rock, no tree line
    skip.update(id(o) for o in sculpt)                 # drawn by sculpted_cliff instead
    # walls meet the floor: tops are seated under every standing wall and step faces reach the real floor corners
    # (wall_floor_audit.py); furniture and sculpted cliffs do not seat the ground
    no_seat = {id(o) for o in sculpt} | {id(o) for _, _, fills in getattr(world, "furniture", []) for o in fills}
    geom = v2p.ground_mesh(world, FamilyMats(), skip, seat_walls=True, no_seat=no_seat)
    families = [[v2p.tile_family(int(world.blk[z, x])) for x in range(world.blk.shape[1])]
                for z in range(world.blk.shape[0])]
    if mid in MAP_COLOUR and "taint" in MAP_COLOUR[mid]:
        families = [["shadow" if f == "mud" else f for f in r] for r in families]
    town = len(clusters) >= 4 or any(k in name.lower() for k in TOWN_WORDS)
    ground_h = int(np.bincount(world.hgt.astype(int).ravel()).argmax())
    if town:                                  # castle towns keep a dressed, paved road (Hida: slate gravel)
        # stone laid flat at ground level in a town or castle yard is a paved court, not bare rock
        families = [["paving" if f == "road" or (f == "cliff" and int(world.hgt[z, x]) == ground_h) else f
                     for x, f in enumerate(r)] for z, r in enumerate(families)]
    field, step = colour_field(world, region, families, row, clusters)
    details = detail_textures()
    kit_mats = v2p.Mats(region)                      # the existing tiled materials (tatami, hedges, ...)
    import route_buildings as rb                     # the clan finishes (Hida recipe) for walls, floors, roofs
    clan_mats, clan_normals = rb.theme_materials(region)

    pts = np.asarray(geom.vertices, dtype=np.float64)             # (x, z, y) per vertex, 4 per quad
    nq = len(geom.faces)
    quads = pts.reshape(nq, 4, 3)
    out_mat, colours, uvs = [], np.full((nq, 4, 3), 255.), np.asarray(geom.uvs, dtype=np.float64).reshape(nq, 4, 2)
    maps = {}
    pal = palette(region, mid)
    rock_faces, hedge_quads = [], []
    for i, raw in enumerate(geom.materials):
        fam = raw[4:]
        base = fam.split("_")[0] if fam.startswith(("grass_", "dirt_")) else fam
        q = quads[i]
        if town and base == "road":
            base = "paving"
        if town and base == "cliff" and abs(q[:, 2].mean() - (ground_h + 1) * .5) < .2:
            base = "paving"
        nv = np.cross(q[1] - q[0], q[2] - q[0])
        flat = abs(nv[2]) > .3 * max(np.linalg.norm(nv), 1e-12)        # a top (any gentle slope), not a face
        if base in FAMILY_DETAIL and flat:
            # a top: colour from the field, pattern from the shared detail texture
            key = f"{VERSION}_{FAMILY_DETAIL[base]}"
            tex, rough, nmap, mean = details[key]
            rep = DETAIL[FAMILY_DETAIL[base]][4]
            c = sample(field, step, q[:, 0], q[:, 1])
            colours[i] = c / mean
            uvs[i] = q[:, :2] / rep
            out_mat.append(key)
            maps[key] = (tex, rough, nmap)
        elif fam == "hedge":
            hedge_quads.append(i)                                    # Bayushi's clipped boxwood: rebuilt below
            out_mat.append("DROP")
        elif not flat and fam in CLAN_FINISH:
            key = f"castle_rs1_{region}_{CLAN_FINISH[fam]}"       # masonry walls and steps keep the clan finish
            out_mat.append(key)
            maps[key] = (clan_mats[key][0], clan_mats[key][1], clan_normals.get(key))
        elif not flat and (fam == "cliff" or base in FAMILY_DETAIL) and np.ptp(q[:, 2]) >= .45:
            # a rock face of a real step: sculpted below, after every face is known
            rock_faces.append(i)
            out_mat.append("DROP")
        elif not flat and (fam == "cliff" or base in FAMILY_DETAIL):
            # a low face down to a lower neighbour: rock, darker toward its foot
            key = f"{VERSION}_rock"
            tex, rough, nmap, mean = details[key]
            lo, hi = q[:, 2].min(), q[:, 2].max()
            t = (q[:, 2] - lo) / max(hi - lo, 1e-3)
            rock = np.asarray(pal["rock"], dtype=float)
            lip = sample(field, step, q[:, 0], q[:, 1])
            c = rock[None] * (.58 + .42 * t[:, None])
            c = c * .8 + lip * .2 * (.6 + .4 * t[:, None])
            colours[i] = c / mean
            uvs[i] = np.stack([(q[:, 0] + q[:, 1]) / DETAIL["rock"][4], q[:, 2] / DETAIL["rock"][4]], -1)
            out_mat.append(key)
            maps[key] = (tex, rough, nmap)
        elif fam in CLAN_FINISH:
            key = f"castle_rs1_{region}_{CLAN_FINISH[fam]}"
            out_mat.append(key)
            maps[key] = (clan_mats[key][0], clan_mats[key][1], clan_normals.get(key))
        else:
            key = kit_mats(base if base != fam and base in v2p.GROUND else fam)
            out_mat.append(key)
            maps[key] = (kit_mats.made[key][0], kit_mats.made[key][1], None)
    if rock_faces or hedge_quads:
        keep = np.asarray([m != "DROP" for m in out_mat])
        add_q, add_u, add_c, add_m = [], [], [], []
        if rock_faces:
            fq, fu, fc, fm = sculpt_faces(quads[rock_faces], pal, field, step, int(mid[1:]))
            d = details[f"{VERSION}_rock"]
            add_q.append(fq); add_u.append(fu); add_c.append(fc / d[3]); add_m += fm
            maps[f"{VERSION}_rock_s"] = (d[0], d[1], d[2])
        if hedge_quads:
            import hedge_texture
            tex, ntex, _ = hedge_texture.make(STAGE / "tex")
            hq, hu, hc, hm = sculpt_hedges(quads[hedge_quads], int(mid[1:]))
            add_q.append(hq); add_u.append(hu); add_c.append(hc); add_m += hm
            for key in set(hm):
                maps[key] = (tex, .95, ntex)
        quads = np.concatenate([quads[keep], *add_q]); uvs = np.concatenate([uvs[keep], *add_u])
        colours = np.concatenate([colours[keep], *add_c])
        out_mat = [m for m in out_mat if m != "DROP"] + add_m
    rng = np.random.default_rng(int(mid[1:]))
    dressing = cliff_dressing(sculpt, region, events, np.random.default_rng(int(mid[1:]) + 1))
    for o in sculpt:
        sq, su, sc, sm = sculpted_cliff(o, pal, rng)
        quads = np.concatenate([quads, sq]); uvs = np.concatenate([uvs, su]); colours = np.concatenate([colours, sc])
        out_mat += sm
        for key in set(sm):
            d = details[f"{VERSION}_{key.split('_')[1]}"]
            colours[-len(sm):][np.asarray(sm) == key] /= d[3]
            maps[key] = (d[0], d[1], d[2])
    if mid in getattr(gm, "CAVE_MAPS", set()):
        # Carved dungeons (gen_maps.cave_map: floor top 1.5 m, solid mass around it).  Converted like a field, the
        # mass tops read as a blank pale plain (M269/M270/M334/M335, 2026-12-12).  As in the coast caves the user
        # likes, the light stays on the floor: every surface darkens with height above it, down to ~0.22 from
        # 3 m up, so the mass reads as dark rock or shadowed hall and the low cut-away rims stay readable.
        # The halls of Shiro Izumida (M334/M335) are solid 7 m walls with no cut-away rim: drawn at full height they
        # hide the player from the gameplay camera.  The drawn mass stops 3.5 m over the floor (M269's working rim
        # height); collision stays the voxel world's.
        # Walls with floor within 4.5 m on their +z side stand between the room and the camera: gen_maps.cave_map
        # cuts those to a low rim, but the sprawl pass rebuilt them full height in these halls - draw them as the rim
        # again (1.25 m).  A vertex takes the lowest cap of the cells around it; floor cells are not capped.
        floor = world.hgt == 2
        D_, W_ = floor.shape
        front = np.zeros_like(floor)
        for k in range(1, 10):
            front[:D_ - k] |= floor[k:]
        cap = np.where(floor, 1e9, np.where(front, 1.5 + 1.25, 1.5 + 3.5))
        capp = np.pad(cap, 1, constant_values=1.5 + 3.5)
        vx = np.clip(np.rint(quads[:, :, 0] / .5).astype(int), 0, W_)
        vz = np.clip(np.rint(quads[:, :, 1] / .5).astype(int), 0, D_)
        vcap = np.minimum.reduce([capp[vz + a, vx + b] for a in (0, 1) for b in (0, 1)])
        quads = quads.copy()
        quads[:, :, 2] = np.minimum(quads[:, :, 2], vcap)
        keep = np.ptp(quads[:, :, 2], axis=1) > 1e-4
        keep |= np.abs(np.cross(quads[:, 1] - quads[:, 0], quads[:, 2] - quads[:, 0])[:, 2]) > 1e-6   # flat tops
        quads, uvs, colours = quads[keep], uvs[keep], colours[keep]
        out_mat = [m for m, k in zip(out_mat, keep) if k]
        above = np.clip((quads[:, :, 2] - 1.5) / 3.0, 0, 1)
        colours = colours * (1 - .78 * above)[..., None]
    terrain = f"{mid.lower()}_{VERSION}_ground"
    soft = [k for k in maps if k in (f"{VERSION}_meadow", f"{VERSION}_earth", f"{VERSION}_snow", f"{VERSION}_rock_s",
                                     f"{VERSION}_meadow_s", f"{VERSION}_hedge", f"{VERSION}_hedge_s")]
    write_model(terrain, quads, uvs, colours, out_mat, maps, smooth=soft)
    return terrain, row, region, name, maps, dressing, maze_strays(world, row)


def maze_strays(world, row):
    """Bayushi's Labyrinth: the old courtyard's trees, lanterns, tables and mask stands still stood at their
    courtyard spots, in corridors and on hedges (user 2026-12-12: "are those trees supposed to block the path?").
    Props have no collision, so they only looked like blocks.  Drop every castle decor piece inside the maze that
    is not on a building."""
    if not getattr(world, "labyrinth", False):
        return []
    hedge = (world.blk == gm.LABYRINTH_HEDGE) & (world.hgt >= np.median(world.hgt) + 4)
    zs, xs = np.nonzero(hedge)
    built = np.zeros_like(hedge)
    for o in world.objs:
        if o["t"] == "fill" and o["w"] * o["d"] >= 40:
            built[max(o["z"] - 1, 0):o["z"] + o["d"] + 1, max(o["x"] - 1, 0):o["x"] + o["w"] + 1] = True
    x0, x1, z0, z1 = xs.min() * .5, (xs.max() + 1) * .5, zs.min() * .5, (zs.max() + 1) * .5
    out = []
    for p in row.get("placements", []):
        if not p[0].startswith(("scorp2_v_castle_", "castle_")):
            continue
        bx, bz = int(p[1] * 2), int(p[3] * 2)
        if x0 <= p[1] <= x1 and z0 <= p[3] <= z1 and not built[min(bz, built.shape[0] - 1), min(bx, built.shape[1] - 1)]:
            out.append(p)
    return out


# ------------------------------------------------------------------ sculpted step faces
def sculpt_faces(faces, pal, field, step, seed):
    """Every vertical rock face of a height step -> a subdivided face with inward strata relief (into the solid, so
    the collision and the walk line are unchanged), continuous between coplanar neighbours, zero at the foot, the lip
    and any exposed corner, so nothing cracks open.  Coloured as layered rock, darker in the recesses and the foot."""
    f = _fbm(np.random.default_rng(seed + 11))
    rock = np.asarray(pal["rock"], float)
    normals = []
    seen = {}
    for k, q in enumerate(faces):
        n = np.cross(q[1] - q[0], q[2] - q[0])[:2]
        n = n / max(np.linalg.norm(n), 1e-9)
        normals.append(n)
        for v in q:
            key = (round(float(v[0]), 2), round(float(v[1]), 2), round(float(n[0]), 1), round(float(n[1]), 1))
            seen.setdefault(key, set()).add(k)
    out_q, out_u, out_c = [], [], []
    for k, q in enumerate(faces):
        n = normals[k]
        e01, e03 = np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[3] - q[0])
        nu = max(1, min(4, int(round(e01 / (.3 if abs(q[1][2] - q[0][2]) > .2 else .25)))))
        nv = max(1, min(16, int(round(e03 / (.3 if abs(q[3][2] - q[0][2]) > .2 else .25)))))
        U, V = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
        P = (q[0] * ((1 - U) * (1 - V))[..., None] + q[1] * (U * (1 - V))[..., None]
             + q[2] * (U * V)[..., None] + q[3] * ((1 - U) * V)[..., None])
        lo, hi = q[:, 2].min(), q[:, 2].max()
        t = np.clip((P[..., 2] - lo) / max(hi - lo, 1e-3), 0, 1)
        border = (U == 0) | (U == 1) | (V == 0) | (V == 1)
        free = np.ones_like(U)
        for idx in zip(*np.nonzero(border)):
            v = P[idx]
            key = (round(float(v[0]), 2), round(float(v[1]), 2), round(float(n[0]), 1), round(float(n[1]), 1))
            if len(seen.get(key, ())) < 2 and 0 < t[idx] < 1:
                free[idx] = 0.                                   # an exposed corner: no relief
        wx, wz = P[..., 0], P[..., 1]
        along = wx * -n[1] + wz * n[0]
        d = (.12 + .07 * f(along, P[..., 2] * .8, 2.2) + .04 * f(along * 1.7 + 3, P[..., 2] * 1.9, .7))
        d = np.clip(d, 0, .24) * np.sin(np.pi * t) ** .6 * free
        P = P.copy()
        P[..., 0] -= n[0] * d
        P[..., 1] -= n[1] * d
        strata = 1 + .10 * np.sin(P[..., 2] * 5.1 + 2.0 * f(along, P[..., 2], 3.5)) + .05 * f(along * 1.4, P[..., 2], 1.0)
        C = rock * ((.56 + .44 * t) * strata * (1 - .9 * np.clip(d - .1, 0, .3)))[..., None]
        lip = sample(field, step, P[..., 0].ravel(), P[..., 1].ravel()).reshape(P.shape)
        C = C * .82 + lip * .18 * (.55 + .45 * t)[..., None]
        for j in range(nv):
            for i in range(nu):
                idx = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                out_q.append([P[a] for a in idx])
                out_c.append([C[a] for a in idx])
                out_u.append([((P[a][0] + P[a][1]) / 3.6, P[a][2] / 3.6) for a in idx])
    m = [f"{VERSION}_rock_s"] * len(out_q)
    return np.asarray(out_q, float), np.asarray(out_u, float), np.clip(np.asarray(out_c, float), 0, 255), m


# ------------------------------------------------------------------ clipped hedges (Bayushi's Labyrinth)
def sculpt_hedges(quads, seed):
    """The maze's hedge cells -> boxwood: the lumpy clipped tops (gen geometry) sunlit with new-growth highlights,
    the sides subdivided into soft leafy swells (into the hedge: the walk lines stay), shaded from a dark, bare foot
    to a bright shoulder.  Each hedge run varies a little in tone.  Vertex colour only shades the boxwood texture."""
    f = _fbm(np.random.default_rng(seed + 23))
    tops, sides = [], []
    for k, q in enumerate(quads):
        nv = np.cross(q[1] - q[0], q[2] - q[0])
        (tops if abs(nv[2]) > .3 * max(np.linalg.norm(nv), 1e-12) else sides).append(k)
    out_q, out_u, out_c, out_m = [], [], [], []
    for k in tops:
        q = quads[k]
        tone = .90 + .08 * f(q[:, 0] * .3, q[:, 1] * .3, 6.0) + .06 * f(q[:, 0], q[:, 1], 1.1)
        c = np.stack([255 * tone, 252 * tone, 226 * tone], -1)          # warm, sunlit new growth
        out_q.append(q); out_c.append(c); out_u.append(q[:, :2] / 1.3); out_m.append(f"{VERSION}_hedge")
    sq = quads[sides]
    seen = {}
    norms = []
    for k, q in enumerate(sq):
        n = np.cross(q[1] - q[0], q[2] - q[0])[:2]
        n = n / max(np.linalg.norm(n), 1e-9)
        norms.append(n)
        for v in q:
            seen.setdefault((round(float(v[0]), 2), round(float(v[1]), 2), round(float(n[0]), 1),
                             round(float(n[1]), 1)), set()).add(k)
    for k, q in enumerate(sq):
        n = norms[k]
        e01, e03 = np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[3] - q[0])
        nu = max(1, min(4, int(round(e01 / .25))))
        nv = max(1, min(12, int(round(e03 / .25))))
        U, V = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
        P = (q[0] * ((1 - U) * (1 - V))[..., None] + q[1] * (U * (1 - V))[..., None]
             + q[2] * (U * V)[..., None] + q[3] * ((1 - U) * V)[..., None])
        lo, hi = q[:, 2].min(), q[:, 2].max()
        t = np.clip((P[..., 2] - lo) / max(hi - lo, 1e-3), 0, 1)
        free = np.ones_like(U)
        for idx in zip(*np.nonzero((U == 0) | (U == 1))):
            v = P[idx]
            key = (round(float(v[0]), 2), round(float(v[1]), 2), round(float(n[0]), 1), round(float(n[1]), 1))
            if len(seen.get(key, ())) < 2:
                free[idx] = 0.
        along = P[..., 0] * -n[1] + P[..., 1] * n[0]
        swell = .5 + .5 * f(along, P[..., 2], .9) + .25 * f(along * 1.8 + 5, P[..., 2] * 1.6, .45)
        d = .07 * np.clip(swell, 0, 1.4) * np.sin(np.pi * t) ** .7 * free
        P = P.copy()
        P[..., 0] -= n[0] * d
        P[..., 1] -= n[1] * d
        shade = (.58 + .44 * t ** .8) * (1 - 1.6 * np.clip(.07 - d, 0, .07)) * (.94 + .08 * f(along * .3, 0, 6.0))
        C = np.stack([248 * shade, 246 * shade, 230 * shade], -1)
        for j in range(nv):
            for i in range(nu):
                idx = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                out_q.append(np.asarray([P[a] for a in idx])); out_c.append(np.asarray([C[a] for a in idx]))
                out_u.append(np.asarray([(along[a] / 1.3, P[a][2] / 1.3) for a in idx])); out_m.append(f"{VERSION}_hedge_s")
    return (np.asarray(out_q, float), np.asarray(out_u, float), np.clip(np.asarray(out_c, float), 0, 255), out_m)


# ------------------------------------------------------------------ sculpted backdrop cliffs
def backdrop_cliffs(world):
    """Large, free-standing rock-wall fills (the long cliff behind a road map): sculpted instead of boxed.
    Caves built from many small rock fills keep their boxes."""
    rock = [o for o in world.objs if o["t"] == "fill" and v2p.tile_family(o["blk"]) == "cliff" and o["h"] >= 4]
    if len(rock) > 4:
        return [], rock
    big = [o for o in rock if o["w"] * o["h"] >= 100 or o["d"] * o["h"] >= 100]
    return big, [o for o in rock if o not in big]


def _fbm(rng, n=3):
    waves = [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0, 2 * pi)) for _ in range(n * 3)]

    def f(a, b, scale):
        out = 0.
        for k, (p, q, ph) in enumerate(waves[:n]):
            m = 2 * pi / scale
            out = out + np.sin((a * p + b * q) * m + ph + .8 * np.sin(b * m * .6 + a * m * .3 + k))
        return out / n
    return f


def sculpted_cliff(o, pal, rng):
    """A fill box (blocks) -> displaced rock faces (front, ends), a rounded shoulder and a turf lip on top.
    Collision stays the box; relief only goes into it, except a 0.12 m flare at the foot."""
    x0, x1 = o["x"] * .5, (o["x"] + o["w"]) * .5
    z0, z1 = o["z"] * .5, (o["z"] + o["d"]) * .5
    y0, y1 = o["y"] * .5, (o["y"] + o["h"]) * .5
    H = y1 - y0
    f = _fbm(rng)
    rock = np.asarray(pal["rock"], float)
    turf = np.asarray(pal.get("meadow"), float)
    quads, uvs, cols, mats = [], [], [], []

    def relief(s, y, length):
        """Inward depth (m) at distance s along a face and height y; 0 at the face's ends."""
        t = (y - y0) / H
        d = .55 * f(s, y * .6, 4.2) + .26 * f(s + 7, y * 1.3, 1.6) + .09 * f(s * 2 + 3, y * 2, .6)
        d = .62 + d                                                       # mostly into the rock
        d = d * np.clip(t * 4, .25, 1)                                    # the foot stays near the box line
        d = d + .55 * np.clip((t - .78) / .22, 0, 1) ** 2                 # a rounded shoulder
        d = d - .12 * np.clip(1 - t * 5, 0, 1)                            # a little talus flare
        ends = np.clip(np.minimum(s, length - s) / .8, 0, 1)
        return d * ends

    def colour(s, y, d):
        t = (y - y0) / H
        strata = 1 + .09 * np.sin(y * 4.7 + 2.2 * f(s, y, 4.0)) + .05 * f(s * 1.7, y, 1.1)
        crevice = 1 - .45 * np.clip((d - .7) / .6, 0, 1)
        c = rock * ((.55 + .45 * t) * strata * crevice)[..., None]
        moss = (np.clip((t - .82) / .18, 0, 1) * np.clip(.6 + .5 * f(s, 0, 2.4), 0, 1))[..., None]
        return c * (1 - moss) + turf * .85 * moss

    def face(length, at, normal_out, mat_rock=f"{VERSION}_rock_s"):
        """at(s, y, d) -> (x, z, y) for a face of the given length; normal_out flips the column order."""
        ns, ny = max(2, int(length / .3)), max(2, int(H / .28))
        S = np.linspace(0, length, ns + 1); Y = np.linspace(y0, y1, ny + 1)
        SS, YY = np.meshgrid(S, Y)
        D = relief(SS, YY, length)
        P = np.stack(at(SS, YY, D), -1)
        C = colour(SS, YY, D)
        for j in range(ny):
            for i in range(ns):
                idx = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                if normal_out:
                    idx = [(j, i + 1), (j, i), (j + 1, i), (j + 1, i + 1)]
                quads.append([P[a] for a in idx]); cols.append([C[a] for a in idx])
                uvs.append([(SS[a] / 3.6, YY[a] / 3.6) for a in idx]); mats.append(mat_rock)
        return P

    # front (faces -z), ends (-x and +x); the back faces away from every game camera
    face(x1 - x0, lambda s, y, d: (x0 + s, z0 + d, y), False)
    face(z1 - z0, lambda s, y, d: (x0 + d, z0 + s, y), True)
    face(z1 - z0, lambda s, y, d: (x1 - d, z0 + s, y), False)
    # top: the turf lip, from the shoulder back to the rear edge
    nx, nz = max(2, int((x1 - x0) / .3)), max(2, int((z1 - z0) / .3))
    U, V = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, nz + 1))
    XX = x0 + U * (x1 - x0)
    start = z0 + relief(XX - x0, np.full_like(XX, y1), x1 - x0)           # meet the front's shoulder
    ZZ = start + V * (z1 - start)
    inset = np.minimum(np.minimum(XX - x0, x1 - XX), ZZ - start)
    YY = y1 - .06 + .08 * f(XX, ZZ, 1.9) * np.clip(inset / .8, 0, 1)
    edge = np.clip(1 - inset / .9, 0, 1)
    C = turf[None, None] * (.9 + .12 * f(XX * 1.3, ZZ, 2.6))[..., None]
    C = C * (1 - edge[..., None] * .5) + rock * .8 * edge[..., None] * .5
    for j in range(nz):
        for i in range(nx):
            idx = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            quads.append([(XX[a], ZZ[a], YY[a]) for a in idx]); cols.append([C[a] for a in idx])
            uvs.append([(XX[a] / 2.6, ZZ[a] / 2.6) for a in idx]); mats.append(f"{VERSION}_meadow_s")
    return (np.asarray(quads, float), np.asarray(uvs, float), np.clip(np.asarray(cols, float), 0, 255), mats)


CLIFF_TREES = {"lion": (("castle_diorama_matsu", 1.0), ("castle_snow_pine", .9)),"scorpion": (("tortoise_prop_cedar", 1.0), ("castle_diorama_matsu", 1.0)),
               "kamen": (("tortoise_prop_cedar", .95), ("castle_diorama_matsu", .95)),
               "autumn": (("traveler_diorama_maple", 1.1), ("iuchi_diorama_autumn_maple", 1.0)),
               "dragon": (("castle_snow_pine_clear_root", 1.0), ("akodo_winter_pass_pine", 1.0)),
               "unicorn": (("iuchi_diorama_birch", 1.0), ("castle_diorama_matsu", .9)),
               "volcanic": (("castle_diorama_matsu", .9),),
               "crane": (("castle_diorama_matsu", 1.0), ("shutai_ward_willow", .9)),
               "phoenix": (("traveler_diorama_maple", 1.05), ("castle_diorama_matsu", 1.0)),
               "mantis": (("tortoise_prop_cedar", 1.0), ("castle_diorama_matsu", .95)),
               "crab": (("castle_diorama_matsu", 1.0), ("tortoise_prop_cedar", .95)),
               "imperial": (("castle_diorama_matsu", 1.0), ("capital_cherry", .9)),
               "ronin": (("shutai_ward_willow", .9), ("tortoise_prop_cedar", .95))}
BUTTRESS = ("rokugan_cliff_fold_buttress", "lion_west_road_rock_folds", "rokugan_cliff_fold_buttress")


def cliff_dressing(boxes, region, events, rng):
    """Comfy rock buttresses set into the foot of each sculpted cliff and a broken tree line on its top."""
    import env_io
    tone = "cool" if region == "dragon" else "warm"
    clear = [(e["pos"][0] * .5 + .25, e["pos"][2] * .5 + .25) for e in events.ev.values() if "pos" in e]
    # (user 2026-12-12: "no walkway to castle door") nothing on a doorway's approach: 3.5 m either side of a portal
    # and 7 m in front of it (doors face the low-z camera side)
    doors = [(x, z) for (x, z), e in zip(clear, [e for e in events.ev.values() if "pos" in e])
             if e.get("role") == "portal"]
    on_approach = lambda x, z: any(abs(x - dx) < 3.5 and dz - 7. < z < dz + 1.5 for dx, dz in doors)
    out = []
    for o in boxes:
        x0, x1 = o["x"] * .5, (o["x"] + o["w"]) * .5
        z0, z1 = o["z"] * .5, (o["z"] + o["d"]) * .5
        y0, y1 = o["y"] * .5, (o["y"] + o["h"]) * .5
        H = y1 - y0
        x = x0 + rng.uniform(1.5, 4.)
        k = 0
        while x < x1 - 1.5:
            name = f"scorp2_r_{tone}_{BUTTRESS[k % 3]}"
            pos = np.concatenate([q for q, *_ in env_io.model(name)])
            size = pos.max(0) - pos.min(0)
            s_ = float(np.clip(H * rng.uniform(.55, .95) / float(size[1]), .4, 1.8))
            z = z0 + float(size[2]) * s_ * .32
            if all(abs(x - cx) > 2.2 or abs(z - cz) > 2.6 for cx, cz in clear) and not on_approach(x, z):
                out.append([name, round(x, 3), round(y0 - .08, 3), round(z, 3), round(s_, 3),
                            round(float(rng.uniform(-.4, .4)), 3)])
            x += rng.uniform(6.5, 11.)
            k += 1
        trees = CLIFF_TREES.get(region, CLIFF_TREES["scorpion"])
        x = x0 + rng.uniform(.8, 2.5)
        while x < x1 - .8:
            model, s_ = trees[int(rng.integers(len(trees)))]
            z = z0 + min(1.6, (z1 - z0) * .5) + rng.uniform(0, max(.1, (z1 - z0) - 2.2))
            tree = [model, round(x, 3), round(y1 - .05, 3), round(float(z), 3),
                    round(s_ * float(rng.uniform(.8, 1.25)), 3), round(float(rng.uniform(0, 2 * pi)), 3)]
            if not on_approach(x, z):
                out.append(tree)
            x += rng.uniform(2.6, 5.5)
    return out


# ------------------------------------------------------------------ SMDL with a colour stream
def write_model(name, quads, uvs, colours, materials, maps, smooth=()):
    """export_coast.export + write_model, with vertex colours (SMDL role 2 = SK_COLOR1, 4 x ubyte, normalised)."""
    nq = len(quads)
    native = quads.reshape(-1, 3)[:, [0, 2, 1]].astype(np.float32)
    s = quads
    nrm = np.cross(s[:, 1] - s[:, 0], s[:, 2] - s[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1)[:, None], 1e-12)
    face_normals = np.rint(nrm[:, [0, 2, 1]] * 32767)
    normals = np.repeat(face_normals, 4, axis=0)
    mats = np.asarray(materials)
    if smooth:
        sel = np.repeat(np.isin(mats, smooth), 4)
        _, weld = np.unique(np.round(native[sel], 4), axis=0, return_inverse=True)
        summed = np.zeros((weld.max() + 1, 3))
        np.add.at(summed, weld, normals[sel])
        mag = np.linalg.norm(summed[weld], axis=1, keepdims=True)
        normals[sel] = np.rint(np.divide(summed[weld] * 32767., mag, out=normals[sel].astype(float), where=mag > 1e-8))
        # welded vertices also share one colour, so no seam shows between neighbouring quads
        flat_c = colours.reshape(-1, 3)
        csum = np.zeros((weld.max() + 1, 3)); cnt = np.zeros(weld.max() + 1)
        np.add.at(csum, weld, flat_c[sel]); np.add.at(cnt, weld, 1)
        flat_c[sel] = csum[weld] / cnt[weld, None]
        colours = flat_c.reshape(nq, 4, 3)
    uv = uvs.reshape(-1, 2).astype(np.float32).copy()
    uv[:, 1] = 1. - uv[:, 1]
    tangents = np.rint(quad_tangents(native.reshape(-1, 4, 3), uv.reshape(-1, 4, 2), face_normals))
    rgba = np.concatenate([np.clip(np.rint(colours.reshape(-1, 3)), 0, 255), np.full((nq * 4, 1), 255)], 1)
    stride = 44
    channels = [(0, 1, 0, 3, 0, native, ">f4"), (1, 4, 1, 3, 12, normals, ">i2"), (4, 1, 0, 2, 24, uv, ">f4"),
                (8, 4, 1, 4, 32, tangents, ">i2"), (2, 5, 1, 4, 40, rgba, "u1")]
    data = bytearray(b"SMDL\x00\x01\x00\x00\x00")
    data += bytes([len(channels)]) + struct.pack(">I", len(native) * stride)
    for role, kind, norm, width, offset, values, dtype in channels:
        data += struct.pack(">6BII", role, kind, norm, width, stride, 0, offset, len(native))
        data += np.ascontiguousarray(values).astype(dtype).tobytes()
    groups = {}
    for key in dict.fromkeys(materials):
        first = 4 * np.flatnonzero(mats == key)
        groups[key] = (first[:, None] + [0, 2, 1, 0, 3, 2]).reshape(-1)
    data += bytes(4) + bytes([len(groups)])
    decl = []
    for key, ix in groups.items():
        kind, dtype = (7, ">u4") if ix.max() > 65535 or len(ix) > 65535 else (3, ">u2")
        raw = ix.astype(dtype).tobytes()
        data += struct.pack(">4BII", 4, 0, 0, kind, len(raw), len(ix)) + raw + bytes(4)
        tex, rough, nmap = maps[key]
        nref = f'"tex/{nmap}"' if nmap else "null"
        decl.append(f"""  {{
    name = "{key}"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = {rough:.4f}
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = "tex/{tex}"
    texture1 = {nref}
    texture2 = null
  }}""")
    data += bytes(14)
    (STAGE / f"{name}.mdl").write_bytes(data)
    lower, upper = native.min(0), native.max(0)
    bound = np.concatenate(((lower + upper) * .5, np.maximum((upper - lower) * .5, .015)))
    (STAGE / f"{name}.pm").write_text(
        f'return {{\nmodeldata = "{name}.mdl"\nbnd = {bound.tolist()}\nmaterial = [\n' + "\n".join(decl) + "\n]\n}\n",
        encoding="utf-8", newline="\n")
    print(f"{name}: {nq} quads, {len(groups)} materials")


# ------------------------------------------------------------------ install (loose, with an exact undo receipt)
def install(updates, files):
    """Copy staged files live and set only the terrain field of the given rows; record what was there before."""
    for rel in files:
        n = Path(rel).name
        assert n.startswith(VERSION + "_") or f"_{VERSION}_" in n or n.startswith(("scorp2_g_", "castle_rs1_")), rel
        src = STAGE / rel if (STAGE / rel).exists() else kit.STAGE / rel
        dst = LIVE_ENV / rel
        if n.startswith("scorp2_g_") and dst.exists():
            continue                                  # the existing tiled kit texture, already live
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    path = LIVE_ENV / "index.json"
    for _ in range(20):
        try:
            index = json.loads(path.read_bytes())
            before = {mid: index[mid].get("terrain") for mid in updates}
            dropped = {}
            added_dir = HERE / "rows"
            added_dir.mkdir(exist_ok=True)
            for mid, (terrain, dressing, strays) in updates.items():
                index[mid]["terrain"] = terrain
                prev = added_dir / f"{mid}.added.json"
                old = json.loads(prev.read_text()) if prev.exists() else []
                pl = [p for p in index[mid].get("placements", []) if p not in old]     # our earlier dressing
                pl += dressing
                prev.write_text(json.dumps(dressing), encoding="utf-8")
                if strays:
                    gone_file = added_dir / f"{mid}.strays.json"
                    kept = json.loads(gone_file.read_text()) if gone_file.exists() else []
                    gone_file.write_text(json.dumps(kept + [p for p in strays if p not in kept]), encoding="utf-8")
                    pl = [p for p in pl if p not in strays]
                index[mid]["placements"] = pl
                gone = [p for p in pl if p[0].endswith(OVERLAY)]
                if gone:
                    dropped[mid] = gone
                    index[mid]["placements"] = [p for p in pl if not p[0].endswith(OVERLAY)]
            tmp = path.with_suffix(".json.rstmp")
            tmp.write_bytes(json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
            os.replace(tmp, path)
            break
        except (OSError, PermissionError):
            time.sleep(.5)
    else:
        raise RuntimeError("index.json stayed locked")
    receipts = HERE / "receipts"
    receipts.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    (receipts / f"install-{stamp}.json").write_text(json.dumps({
        "terrain_before": before, "terrain_after": {m: t for m, (t, *_) in updates.items()}, "placements_dropped": dropped, "files": files,
        "sha256": {rel: sha256((LIVE_ENV / rel).read_bytes()).hexdigest() for rel in files}}, indent=1),
        encoding="utf-8")
    print(f"installed {len(files)} files; terrain of {sorted(updates)}")


def scorp2_maps():
    index = json.loads((LIVE_ENV / "index.json").read_bytes())
    return sorted(m for m, r in index.items() if isinstance(r, dict)
                  and r.get("terrain") in (f"{m.lower()}_scorp2_ground", f"{m.lower()}_{VERSION}_ground"))


def main():
    args = sys.argv[1:]
    mids = scorp2_maps() if "--all" in args else [a for a in args if a.startswith("M")]
    updates, files = {}, set()
    for mid in mids:
        try:
            terrain, row, region, name, maps, dressing, strays = build_ground(mid)
        except Exception as e:                       # keep going; report at the end
            print("FAILED", mid, type(e).__name__, e)
            continue
        print(mid, name, region)
        updates[mid] = (terrain, dressing, strays)
        files.update([f"{terrain}.mdl", f"{terrain}.pm"])
        for tex, _r, nmap in maps.values():
            files.add(f"tex/{tex}")
            if nmap:
                files.add(f"tex/{nmap}")
    if "--stage-only" not in args and updates:
        install(updates, sorted(files))


if __name__ == "__main__":
    main()
