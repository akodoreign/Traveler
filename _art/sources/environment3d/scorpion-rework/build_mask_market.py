"""M364 the Kamen mask market, moved under the streets (user 2026-12-05: "move the mask market into an rng free cave
and have a hatch in the ground to get down there"), and the hatch itself in M362's alley.

Reference: the Tortoise Cove tide chambers (a stone shell around eroded chambers on one gallery, lamps on the
floor, calcite drapery) with Scorpion flair: crimson lanterns, the scorp2 banners at each chamber mouth, mask stands.
(user 2026-12-06: "i would prefer the 3d generated building parts and bright vibrant colors".) The walls are the
existing Comfy rock meshes (cliff buttresses, the lava-tube vault, quarry and crust rock, calcite), the market is
existing Comfy buildings fitted to the chamber backs; all retinted saturated. The voxel shell is collision only and
renders flat. No new generations. The cave layout itself is gen_maps.MASK_MARKET_CHAMBERS; events keep their ids.

Order: python -E tools/gen_maps.py M362 M364, then this script (C:/AI/comfy-3d/venv/Scripts/python.exe -E), then
tools/apply_bust_emotions.py + tools/apply_dialog_fixes.py. (Not regen.py: gen_data re-registers every map and drops
the hand-made v171/v172 maps.)
"""
from copy import deepcopy
import json
from math import pi
import sys

import numpy as np
from PIL import Image

import scorpion_kit as kit
from scorpion_kit import (CRIMSON, GOLD, LACQUER, Geometry, box, export, export_comfy, gradient_map, normal_map,
                          scan_material)
import voxelize_coast  # noqa: E402

import gen_maps as gm  # noqa: E402
from build_kaiu_kit import world_mesh  # noqa: E402

MID = "M364"
TERRAIN = "m364_scorp2_mask_cave"
HATCH = "scorp2_cellar_hatch"
FLOOR_HGT = 3
PALETTE = {                                     # key: (scan, tint, contrast)
    "rock": ("rock_01_diff_1k.jpg", (112, 38, 92), .22),
    "paving": ("kamen_old_flagstones.png", (196, 112, 64), .18),
    "wood": ("castle_cedar_board_scan.png", (150, 62, 30), .16),
    "iron": ("rock_01_diff_1k.jpg", (40, 30, 44), .10),
}
MATS = {}


def style(key):
    return f"scorp2_cave_{key}"


def materials():
    for key, (scan, tint, contrast) in PALETTE.items():
        MATS[style(key)] = (scan_material(style(key), scan, tint, contrast), .9)
    Image.new("RGB", (16, 16), (6, 5, 7)).save(kit.STAGE / "tex" / "scorp2_cave_void.png")
    MATS[style("void")] = ("scorp2_cave_void.png", 1.)
    normal_map("scorp2_cave_rock_n")
    for alias, key in (("cliff", "rock"), ("path", "paving"), ("meadow", "paving"), ("kaiu_stone", "rock")):
        MATS[alias] = MATS[style(key)]


def hatch():
    """An open cellar hatch: a dark square hole in a cedar frame, the lid stood up on its back hinge, iron bands,
    and the ladder's rails showing above the hole. Origin: the hole's centre at ground level."""
    g = Geometry()
    h = .55                                                                   # half the opening
    g.quad([(-h, -h, .012), (h, -h, .012), (h, h, .012), (-h, h, .012)], [(0, 0), (1, 0), (1, 1), (0, 1)],
           style("void"))
    t = .13
    box(g, (-h - t, -h - t, 0.), (2 * h + 2 * t, t, .11), style("wood"), 1.)                 # the frame
    box(g, (-h - t, h, 0.), (2 * h + 2 * t, t, .11), style("wood"), 1.)
    box(g, (-h - t, -h, 0.), (t, 2 * h, .11), style("wood"), 1.)
    box(g, (h, -h, 0.), (t, 2 * h, .11), style("wood"), 1.)
    box(g, (-h, h + t, .11), (2 * h, .07, 1.12), style("wood"), 1.)                         # the lid, stood up
    for y in (.30, .85):
        box(g, (-h - .02, h + t - .02, .11 + y), (2 * h + .04, .03, .08), style("iron"), 1.)
    box(g, (-.06, h + t - .05, .55), (.12, .04, .14), style("iron"), 1.)                     # the ring
    for x in (-.30, .26):                                                                   # ladder rails
        box(g, (x, h - .14, -.9), (.05, .07, 1.32), style("wood"), 1.)
    box(g, (-.30, h - .13, .18), (.61, .05, .05), style("wood"), 1.)
    export(HATCH, g, {k: MATS[k] for k in (style("void"), style("wood"), style("iron"))})


def terrain(world):
    """Collision stays in the .bw; the drawn shell is flat at floor level (rock cells a rock-coloured floor) so the
    fitted rock meshes and buildings make the walls."""
    volume = deepcopy(world)
    volume.objs = [o for o in volume.objs if o["t"] in ("fill", "blk")]
    volume.hgt = np.minimum(volume.hgt, FLOOR_HGT).astype(volume.hgt.dtype)
    return world_mesh(gm, volume, {gm.STONE: style("rock"), gm.STONEW: style("paving")})


_mesh_source = voxelize_coast.mesh_source


def _any_source(key):
    """Comfy sources from every generator, not only the coast set (traveler_<key>_*.glb too)."""
    try:
        return _mesh_source(key)
    except FileNotFoundError:
        import trimesh
        files = sorted(voxelize_coast.MODELS.glob(f"traveler_{key}_*.glb"))
        if not files:
            raise
        return files[0], trimesh.load_scene(files[0], process=False).dump()[0]


voxelize_coast.mesh_source = _any_source


def vivid(sat=1.7, gain=1.08, warm=(1.06, 1.0, .94)):
    """Push a generated texture's colours: more saturation and light, a warm lamp cast."""
    def f(rgb):
        lum = rgb.mean(axis=-1, keepdims=True)
        return (lum + (rgb - lum) * sat) * gain * np.asarray(warm)
    return f


ROCK = [(0., (46, 12, 56)), (.22, (112, 28, 108)), (.45, (182, 44, 112)), (.68, (232, 98, 78)), (.86, (255, 174, 92)),
        (1., (255, 234, 164))]
CALCITE = [(0., (96, 34, 6)), (.4, (214, 120, 24)), (.75, (255, 196, 70)), (1., (255, 246, 190))]
# name: (Comfy key, (width, height, depth) metres, recolour); proportions follow the source meshes
PARTS = {
    "scorp2_cave_buttress": ("rokugan_cliff_fold_buttress", (5.0, 7.2, 4.0), ROCK),
    "scorp2_cave_vault": ("mouth_lava_tube_vesicular", (6.4, 4.6, 6.2), ROCK),
    "scorp2_cave_crust": ("volcano_red_crust_rock", (3.8, 2.7, 3.3), ROCK),
    "scorp2_cave_slab": ("quarry_cut_rock", (3.2, 1.15, 3.2), ROCK),
    "scorp2_cave_calcite": ("snake_den_calcite_cluster", (1.7, 1.55, 1.55), CALCITE),
    "scorp2_cave_calcite_egg": ("egg_calcite", (1.3, 1.4, 1.25), CALCITE),
    "scorp2_mask_workshop": ("hisatu_maskmaker_workshop", (6.6, 3.05, 3.45), None),
    "scorp2_mask_teashop": ("hisatu_maskmaker_teashop", (6.0, 4.3, 4.0), None),
    "scorp2_market_stall": ("honored_treaty_market_stall", (3.6, 3.7, 2.8), None),
    "scorp2_bell_forge": ("shioden_bellmakers_wood_shop", (5.6, 3.3, 3.75), None),
    "scorp2_porch_shop": ("overland_merchant_porch_shop", (5.6, 3.35, 3.65), None),
    "scorp2_grotto_hokora": ("mori_shrine_cypress_hokora", (1.8, 2.05, 1.8), None),
}


def comfy_parts():
    receipt = {}
    for name, (key, dims, ramp) in PARTS.items():
        import parts
        if ramp:
            receipt[name] = export_comfy(name, key, dims, recolor=lambda rgb, r=ramp: gradient_map(rgb, r))
        else:                                                    # buildings: the Kamen palette, base plate cut
            receipt[name] = export_comfy(name, key, dims, recolor=parts.clan_recolor("kamen"), trim_white=True,
                                         drop_base=.035)
    return receipt


def build():
    world, events = gm.make(MID)
    catalog = json.load(open(gm.PROJ + "/data/map.json", encoding="utf-8"))
    live = catalog[MID]["event"]
    ladder = live["#1#"]
    assert ladder.get("dest", {}).get("mapid") == "M362", ladder
    up = catalog["M362"]["event"]["#3#"]
    assert up.get("dest") == {"mapid": "M364", "evid": 1}, up
    materials()
    hatch()
    receipt = comfy_parts()
    ground = terrain(world)
    export(TERRAIN, ground, MATS, normal_maps={style("rock"): "scorp2_cave_rock_n.png", "cliff":
                                               "scorp2_cave_rock_n.png"})
    floor = world.hgt == FLOOR_HGT
    row = {"terrain": TERRAIN, "placements": [], "poolLights": [], "doors": []}

    def w(ux, uz):                                    # gen_maps unpadded block -> world metres (block centre)
        return (ux + gm.PAD_X) * .5 + .25, (uz + gm.PAD_BOTTOM) * .5 + .25

    def ground_at(x, z):
        return (int(world.hgt[int(z * 2), int(x * 2)]) + 1) * .5

    open_cols = np.nonzero(floor.any(axis=0))[0]

    def column(ux):                                   # the floor cells of the nearest column that has floor
        c = int(round(ux)) + gm.PAD_X
        c = open_cols[np.abs(open_cols - c).argmin()]
        return np.nonzero(floor[:, c])[0]

    def back(ux):                                     # world z of the rock face behind the floor at this column
        return (column(ux).max() + 1) * .5

    def front(ux):
        return column(ux).min() * .5

    busy = {(e["pos"][0] + dx, e["pos"][2] + dz) for e in live.values() if "pos" in e and e["pos"][2] > 6
            for dx in (-1, 0, 1) for dz in (-1, 0, 1)}                            # people and triggers stay clear

    def snap(x, z):
        """A floor prop that missed the floor moves to the nearest free floor cell (within 4 blocks)."""
        bx, bz = int(x * 2), int(z * 2)
        if floor[bz, bx] and (bx, bz) not in busy:
            return x, z
        best = min(((abs(i) + abs(k), bx + i, bz + k) for i in range(-4, 5) for k in range(-4, 5)
                    if floor[bz + k, bx + i] and (bx + i, bz + k) not in busy), default=None)
        if best is None:
            raise ValueError((x, z))
        return best[1] * .5 + .25, best[2] * .5 + .25

    def put(name, ux, uz, size=1., yaw=0., sway=None, y=None, light=None, rim=False):
        x, z = w(ux, uz)
        if y is None and not rim:
            x, z = snap(x, z)
        yy = ground_at(x, z) if y is None else y
        row["placements"].append([name, round(x, 3), round(yy + .022, 3), round(z, 3), size, round(yaw, 3),
                                  *([sway] if sway else [])])
        if light:
            lift, radius, power, colour = light
            row["poolLights"].append([round(x, 3), round(yy + lift * size, 3), round(z, 3), radius, power, colour])
        return yy

    RED, AMBER, COOL, GOLDEN = 0xff3a2aff, 0xffa030ff, 0xbfd4ffff, 0xffd060ff
    on_wall = lambda ux, inset=.34: (back(ux) - inset - (gm.PAD_BOTTOM * .5 + .25)) * 2   # uz just off the back face

    # A: the foot of the ladder; daylight falls down the shaft from the hatch
    put("snake_den_boathouse_ladder", 2.6, 22, 1.0, pi / 2)
    x, z = w(4, 22)
    row["poolLights"].append([x, 6.2, z, 5.2, 1.9, COOL])
    put("hida_cell_iron_lamp", 9, 27.5, .9, light=(1.0, 3.4, 1.2, AMBER))
    put("yasuki_cave_covered_supply_bales", 13, 27.6, .85, .3)
    put("cakon_staved_barrel", 7.5, 17.4, .74)
    put("smooth_coast_salt_crate", 14, 17.2, .7, .4)
    # B: Naname's forge and the herb sellers
    put("shinomen_smith_anvil", 24.5, 29.5, .95, .2)
    put("shinomen_smith_anvil", 32, 30.5, .8, -.4)
    put("volcano_cave_bronze_lantern", 21.5, 26.5, .9, light=(1.1, 4.2, 1.6, AMBER))
    put("volcano_cave_bronze_lantern", 38, 27.5, .9, light=(1.1, 4.2, 1.6, AMBER))
    put("beiden_cave_bandit_sack_rack", 38.5, 18.5, .85, pi * .9)
    put("kudo_eel_basket", 33, 17.2, .8)
    put("kudo_eel_basket", 23, 17.6, .72, 1.1)
    # C: the main market under the vault
    for ux in (44, 53, 62):
        put("kamen_merchant_awning", ux, 24.6, 1.0)
        put("kamen_mask_display", ux + 2.4, 24.2, .9)
    put("kamen_merchant_awning", 71, 24.4, .9)
    put("smooth_hoshi_trade_chest", 73.5, 23.8, .8, -.3)
    for ux, uz in ((40, 26.5), (49, 27.5), (58.5, 28.5), (67, 27.5)):
        put("kamen_hospitality_lantern", ux, uz, .95, light=(1.15, 4.6, 1.5, RED))
    put("castle_bayushi_mask_stand", 50.5, 16.2, 1.05, pi)
    put("castle_bayushi_mask_stand", 60.5, 16.8, 1.0, pi + .25)
    # D: Hagane's fine art, Yuko's puppets, Hatomu's map
    put("kamen_mask_display", 77.5, 16.4, .95, pi)
    put("castle_bayushi_mask_stand", 90.8, 24.6, .95, -.3)
    put("castle_bayushi_mask_stand", 86.4, 25.4, .85, .4)
    put("yotomo_east_cave_board", 96.2, 24.2, .9, -.2)
    for ux, uz in ((75.5, 26), (92, 29)):
        put("bayushi_scarlet_lantern", ux, uz, .95, light=(.95, 4.6, 1.6, RED))
    # E/F: the shrine grotto, hung with calcite
    put("tortoise_cave_amber_column", 98, 29.5, .9, .2)
    put("tortoise_cave_amber_column", 106, 29.5, .8, -.6)
    put("tortoise_cave_amber_column", 96.5, 16.2, .75, 2.1)
    put("tortoise_cave_amber_column", 105.5, 16.8, .7, -1.0)
    put("kamen_shrine_offering_stand", 99.3, 36.2, .85, .2)
    for ux in (99.2, 105):
        put("tortoise_cave_pool_lamp", ux, 32.5, .85, light=(1.0, 3.6, 1.4, AMBER))
    def putw(name, x, z, size=1., yaw=0., y=2.0, light=None):
        row["placements"].append([name, round(x, 3), round(y + .022, 3), round(z, 3), round(size, 3), round(yaw, 3)])
        if light:
            lift, radius, power, colour = light
            row["poolLights"].append([round(x, 3), round(y + lift, 3), round(z, 3), radius, power, colour])

    rng = np.random.default_rng(364)
    # the market: Comfy buildings fitted into the chamber backs (front face just behind the floor's edge)
    shops = {"scorp2_bell_forge": 28, "scorp2_mask_workshop": 46, "scorp2_market_stall": 56,
             "scorp2_mask_teashop": 66, "scorp2_porch_shop": 85}
    spans = []
    for name, ux in shops.items():
        width, height, depth = PARTS[name][1]
        x, _ = w(ux, 0)
        zb = back(ux)
        putw(name, x, zb + depth / 2 - .45, yaw=pi)                # generated fronts face +z
        spans.append((x - width / 2, x + width / 2))
        for side in (-1, 1):                                       # a crimson lantern at each corner of the front
            putw("bayushi_scarlet_lantern", x + side * (width / 2 - .3), zb - .75, .8,
                 light=(1.0, 4.8, 2.2, RED))
    x, _ = w(28, 0)
    putw("kamen_forge_sign", x, back(28) - .62, 1.0, y=4.25)
    x, _ = w(56, 0)
    putw("kamen_masks_sign", x, back(56) - .7, 1.1, y=4.95)
    x, _ = w(102, 0)
    putw("scorp2_grotto_hokora", x, back(102) + .55, 1.0, light=(1.6, 3.0, 2.0, GOLDEN))
    # the walls: cliff buttresses and lava-tube vault rock along every back face, a taller row behind, so the
    # chambers read as one carved cave; the buildings stand in front of the back row
    xs = np.arange(0., 108.5, 4.6)
    for k, ux in enumerate(xs):
        x, _ = w(ux, 0)
        zb = back(min(max(ux, 0), 107))
        covered = any(a - .6 < x < b + .6 for a, b in spans)
        if not covered:
            name = ("scorp2_cave_buttress", "scorp2_cave_vault", "scorp2_cave_buttress", "scorp2_cave_crust")[k % 4]
            depth = PARTS[name][1][2]
            putw(name, x + rng.uniform(-.4, .4), zb + depth / 2 - .35, rng.uniform(.9, 1.15),
                 rng.uniform(-.25, .25) + (pi if k % 3 == 2 else 0.))
        putw("scorp2_cave_vault" if k % 2 else "scorp2_cave_buttress", x + 2.3, zb + 5.2, rng.uniform(1.25, 1.5),
             rng.uniform(-pi, pi))
    for ux in (-2.5, 108.5):                                       # the two ends of the gallery
        for uz in (14, 22, 30, 38):
            x, z = w(ux, uz)
            putw("scorp2_cave_buttress", x, z, 1.25, pi / 2 if ux < 0 else -pi / 2)
    # the camera-side lip: low slabs and crust rock, never above knee height so the floor stays in view
    for k, ux in enumerate(np.arange(1., 107., 3.4)):
        x, _ = w(ux, 0)
        zf = front(int(ux))
        name, size = (("scorp2_cave_slab", 1.0), ("scorp2_cave_crust", .5), ("scorp2_cave_slab", .85))[k % 3]
        putw(name, x + rng.uniform(-.3, .3), zf - 1.25, size, rng.uniform(-pi, pi))
        if k % 4 == 1:
            putw("scorp2_cave_slab", x + .8, zf - 3.4, 1.2, rng.uniform(-pi, pi))
    # glowing calcite at the chamber joints and in the grotto
    for ux, at_back in ((18, 1), (38.5, 1), (73.5, 1), (94, 1), (20, 0), (41, 0), (75, 0), (96, 0), (99, 1),
                        (106, 1), (8, 0), (60, 0)):
        x, _ = w(ux, 0)
        z = back(int(ux)) - .5 if at_back else front(int(ux)) - .4
        name = "scorp2_cave_calcite" if (ux * 10) % 3 else "scorp2_cave_calcite_egg"
        putw(name, x, z, rng.uniform(.8, 1.15), rng.uniform(-pi, pi), light=(1.0, 3.6, 1.8, GOLDEN))
    # the Scorpion clan's mark at each chamber mouth, hung on the rock
    for ux in (19.5, 38, 74.5, 95.5):
        x, _ = w(ux, 0)
        putw("scorp2_bayushi_banner", x, back(int(ux)) - .7, .82, 0., y=6.3)
        row["placements"][-1].append(.04)
    # brighter overall: warm fill over each chamber
    for cx, cz, rx, rz in gm.MASK_MARKET_CHAMBERS[:5]:
        x, z = w(cx, cz)
        row["poolLights"].append([round(x, 3), 6.5, round(z, 3), 2.4 * max(rx, rz) / 2 + 4, 2.2, AMBER])
        row["poolLights"].append([round(x, 3), 3.2, round(z - 2.5, 3), 6.0, 1.6, 0xffe0b0ff])

    # M362: the hatch in the alley, over event 3 (an extra the M362 conversion merges: voxel_to_parts)
    hx, _, hz, _ = up["pos"]
    gx, gz = hx * .5 + .25, hz * .5 + .25
    m362_world, _ = gm.make("M362")
    gy = (int(m362_world.hgt[hz, hx]) + 1) * .5
    extra = {"placements": [[HATCH, round(gx, 3), round(gy + .004, 3), round(gz, 3), 1.0, 0.0],
                            ["cakon_staved_barrel", round(gx + 1.15, 3), round(gy + .022, 3), round(gz + .7, 3),
                             .62, .3]],
             "poolLights": [[round(gx, 3), round(gy + .25, 3), round(gz, 3), 1.6, .9, 0x8fb0ffff]],
             "models": [HATCH]}
    (kit.HERE / "rows" / "M362.extra.json").write_text(json.dumps(extra, indent=1), encoding="utf-8")
    import voxel_to_parts as v2p
    models = [TERRAIN, *PARTS]
    row["hideStockScenery"] = True                 # the drawn shell is the cave; the engine's voxels stay hidden
    row["placements"] = v2p.smooth_placements(row["placements"], models)

    (kit.HERE / "m364-row.json").write_text(json.dumps(row, indent=1), encoding="utf-8")
    if "--stage-only" not in sys.argv:
        (kit.HERE / "m364-comfy-sources.json").write_text(json.dumps(receipt, indent=1), encoding="utf-8")
        kit.install({MID: row}, sorted(set(models)), receipt="m364-install-receipt.json")


if __name__ == "__main__":
    build()
