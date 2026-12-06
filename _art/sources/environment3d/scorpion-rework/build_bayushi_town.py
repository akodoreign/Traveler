"""M347 Kyuden Bayushi castle town, reworked on the Kyuden Hida model (user 2026-12-05).

The castle entrance moved off the road into its own gate: a recessed passage through the palace curtain wall at the
head of a short avenue (tools/gen_maps.py bayushi_town). Its gatehouse is the fitted Maw gatehouse mesh, recut in
plum-black granite, with crimson-lacquer leaves and a Scorpion mon where Hida hangs its skull. The town keeps every
event; shops, the inn and the theatre get fitted roofs, signs, porch cloth and live doors.

Order: python -E tools/gen_maps.py M347 M477 M520 (map data + world), then this script (scenery), then
gen_render / apply_bust_emotions / apply_dialog_fixes (tools/regen.py without --maps).
"""
from copy import deepcopy
import json
from math import pi, sin
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import scorpion_kit as kit
from scorpion_kit import (CRIMSON, GOLD, LACQUER, Geometry, box, export, export_comfy, gradient_map, hanging_cloth,
                          banner_texture, normal_map, scan_material, scorpion_emblem)

import gen_maps as gm  # noqa: E402  (tools/ is on the path through the kit)
from build_kaiu_kit import world_mesh  # noqa: E402
from build_clan_castles import fitting_strip, roof  # noqa: E402
from build_town_doors import find_facades  # noqa: E402

MID = "M347"
SLUG = "scorp2town"
TERRAIN = "m347_scorp2_bayushi_town"
PALETTE = {                                     # key: (scan, tint, contrast)
    "stone": ("castle_ishigaki_scan.png", (66, 56, 68), .17),
    "wood": ("bayushi_rain_dark_lacquer.png", (34, 22, 26), .16),
    "plaster": ("ambientcg_Plaster001_1K_Color.jpg", (214, 178, 136), .05),
    "darkplaster": ("ambientcg_Plaster001_1K_Color.jpg", (44, 32, 38), .08),
    "roof": ("kawara_bluegrey.png", (46, 38, 54), .19),
    "paper": ("kaiu_plaster.png", (234, 192, 128), .085),
    "floor": ("cakon_cedar_deck_scan.png", (104, 58, 44), .12),
    "accent": ("bayushi_rain_dark_lacquer.png", CRIMSON, .10),
    "paving": ("kamen_old_flagstones.png", (124, 112, 106), .14),
    "grass": ("bayushi_garden_moss.png", (50, 92, 44), .11),
    "bank": ("rock_01_diff_1k.jpg", (70, 62, 74), .14),
}
MATS = {}
SHOPS = {(18, 23): ("outfitter", "呉服"), (34, 23): ("apothecary", "薬"), (56, 23): ("theatre", "芝居"),
         (71, 23): ("inn", "宿")}
GATE_X = 38.0                       # world x of the passage centre (unpadded 50)
WALL_FACE = 21.0                    # world z of the curtain wall's town face (unpadded 38)
GATE_Z = WALL_FACE - .74            # the gatehouse sits forward of the wall, as at Hida
LEAF_Z = WALL_FACE - 1.42


def style(key):
    return f"castle_{SLUG}_{key}"


def materials():
    for key, (scan, tint, contrast) in PALETTE.items():
        MATS[style(key)] = (scan_material(f"scorp2_town_{key}", scan, tint, contrast), .89)
    MATS[style("roof")] = (MATS[style("roof")][0], .82)
    MATS[style("accent")] = (MATS[style("accent")][0], .55)          # lacquer shines
    normal_map("scorp2_town_stone_n")
    for alias, key in (("cliff", "stone"), ("path", "paving"), ("meadow", "grass"), ("kaiu_stone", "stone"),
                       ("kaiu_wood", "wood"), ("kaiu_plaster", "plaster"), ("kaiu_shoji", "paper"),
                       ("kaiu_roof", "roof"), ("kaiu_redwood", "accent")):
        MATS[alias] = MATS[style(key)]


NORMALS = {k: "scorp2_town_stone_n.png" for k in ("castle_scorp2town_stone", "castle_scorp2town_bank", "cliff",
                                                    "kaiu_stone")}


def gate_pieces():
    """The gatehouse and leaves from the existing Comfy sources; the mon plaque is built here."""
    receipt = {}
    receipt["scorp2_bayushi_gatehouse"] = export_comfy(
        "scorp2_bayushi_gatehouse", "hida_granite_gatehouse_open", (8.5, 8.15, 3.0),
        recolor=lambda rgb: gradient_map(rgb, [(0., (8, 5, 8)), (.22, (34, 25, 32)), (.42, (70, 56, 66)),
                                               (.66, (118, 100, 106)), (.86, (164, 130, 112)), (1., GOLD)]))
    for side in ("left", "right"):
        receipt[f"scorp2_bayushi_gate_{side}"] = export_comfy(
            f"scorp2_bayushi_gate_{side}", "hida_castle_steel_gate_leaf", (1.03, 2.95, .15), piece=side,
            recolor=lambda rgb: gradient_map(rgb, [(0., (10, 6, 8)), (.22, (26, 14, 18)), (.40, (84, 12, 22)),
                                                   (.62, (146, 20, 34)), (.84, (178, 40, 46)), (1., GOLD)]))
    # The mon: a black lacquer board, crimson frame, the gold scorpion in a ring.
    size = 512
    im = Image.new("RGB", (size, size), LACQUER)
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, size - 1, size - 1), outline=CRIMSON, width=34)
    draw.ellipse((70, 70, size - 70, size - 70), outline=GOLD, width=14)
    scorpion_emblem(draw, size // 2, size // 2 + 10, 250, GOLD)
    im.save(kit.STAGE / "tex/scorp2_bayushi_mon.png")
    geom = Geometry()
    box(geom, (-1.05, -.09, 0.), (2.10, .18, 2.0), "frame", 1.)
    box(geom, (-1.18, -.13, 1.94), (2.36, .26, .16), "beam", 1.)                    # a little roofed lintel
    order = [(-.92, -.095, .10), (.92, -.095, .10), (.92, -.095, 1.86), (-.92, -.095, 1.86)]
    geom.quad(order, [(0, 0), (1, 0), (1, 1), (0, 1)], "mon")
    export("scorp2_bayushi_mon", geom, {"frame": (MATS[style("wood")][0], .5),
                                        "beam": (MATS[style("accent")][0], .5),
                                        "mon": ("scorp2_bayushi_mon.png", .45)})
    banner_texture("scorp2_bayushi_banner")
    hanging_cloth("scorp2_bayushi_banner", "scorp2_bayushi_banner.png", width=.62, length=2.6)
    banner_texture("scorp2_porch_cloth", size=(256, 512))
    hanging_cloth("scorp2_porch_cloth", "scorp2_porch_cloth.png", width=.46, length=1.05, segments=8)
    for key in ("darkplaster", "accent", "wood"):
        pass
    return receipt


def shop_signs():
    font = ImageFont.truetype("C:/Windows/Fonts/msgothic.ttc", 104)
    for shop, label in SHOPS.values():
        name = f"scorp2_sign_{shop}"
        plate = Image.new("RGB", (320, 160), LACQUER)
        draw = ImageDraw.Draw(plate)
        draw.rounded_rectangle((8, 8, 312, 152), 12, outline=CRIMSON, width=7)
        draw.text((160, 78), label, fill=GOLD, font=font, anchor="mm")
        plate.save(kit.STAGE / "tex" / f"{name}.png")
        geom = Geometry()
        box(geom, (-.46, -.048, -.21), (.92, .079, .42), "board")
        geom.quad([(-.44, -.049, -.191), (.44, -.049, -.191), (.44, -.049, .191), (-.44, -.049, .191)],
                  [(0, 0), (1, 0), (1, 1), (0, 1)], name)
        export(name, geom, {"board": (MATS[style("wood")][0], .6), name: (name + ".png", .6)})


def terrain(world):
    volume = deepcopy(world)
    colors = {t: style(k) for t, k in (
        (gm.STONE, "stone"), (gm.STONEW, "stone"), (gm.WOOD, "floor"), (gm.PLANK, "floor"),
        (gm.DARKWOOD, "wood"), (gm.PLASTER, "plaster"), (gm.SHOJI, "paper"), (gm.ROAD, "paving"),
        (gm.ROOF, "roof"), (gm.GRASS, "grass"), (gm.GRASS2, "grass"), (gm.GRASS3, "grass"), (gm.DIRT, "bank"),
        (gm.TORII, "accent"))}
    roof_art = Geometry()
    roofs = fitting_strip(roof_art, gm, volume, SLUG)
    volume.objs = [o for o in volume.objs if id(o) not in roofs]
    ground = world_mesh(gm, volume, colors)
    for verts, uv, mat in zip(roof_art.faces, roof_art.uvs, roof_art.materials, strict=True):
        ground.quad([roof_art.vertices[i] for i in verts], uv, mat)
    # The curtain wall: stone courses to 5.6 m, a dark plaster band with crimson posts, a tiled coping on top.
    ground_y, top = 2.0, 7.5
    face = WALL_FACE - .044
    right_edge = world.w * .5
    for left, right in ((0., GATE_X - 4.35), (GATE_X + 4.35, right_edge)):
        for tier in range(7):
            y = ground_y + tier * .52
            for i in range(1, int((right - left) / 1.30) + 1):
                x = left + i * 1.30 - (tier % 2) * .65
                if x + .36 >= right or x < left:
                    continue
                span = .38 + .079 * sin(tier + i)
                box(ground, (x, face, y + .08), (span, .092, .33), style("stone"), 1.33)
        box(ground, (left, face - .02, 5.62), (right - left, .10, top - 5.62), style("darkplaster"), 2.2)
        box(ground, (left, face - .07, 5.50), (right - left, .16, .14), style("wood"), 1.6)
        for x in np.arange(left + .4, right - .2, 2.6):
            box(ground, (x, face - .08, 5.6), (.16, .12, top - 5.6), style("accent"), 1.2)
        roof(ground, left - .2, WALL_FACE + .45, top + .02, right - left + .4, 1.5, .48, style("wood"),
             style("roof"))
    return ground


def build():
    world, events = gm.make(MID)
    catalog = json.load(open(gm.PROJ + "/data/map.json", encoding="utf-8"))
    live_events = catalog[MID]["event"]
    gate_event = next(int(k.strip("#")) for k, e in live_events.items()
                      if e.get("role") == "portal" and (e.get("dest") or {}).get("mapid") == "M520")
    gx, _, gz, _ = live_events["#%d#" % gate_event]["pos"]
    assert (gx, gz) == (50 + gm.PAD_X, 37 + gm.PAD_BOTTOM), (gx, gz)          # the passage, not the old road gate
    materials()
    receipt = gate_pieces()
    shop_signs()
    ground = terrain(world)
    export(TERRAIN, ground, MATS, normal_maps=NORMALS)

    row = {"terrain": TERRAIN, "hideStockScenery": True, "placements": [], "poolLights": []}

    def ground_at(x, z):
        return (int(world.hgt[int(z * 2), int(x * 2)]) + 1) * .5

    def put(name, x, z, size=1., yaw=0., sway=None, y=None):
        yy = ground_at(x, z) if y is None else y
        row["placements"].append([name, round(x, 3), round(yy + .022, 3), round(z, 3), size, yaw,
                                  *([sway] if sway else [])])
        return yy

    def w(ux, uz):                                   # gen_maps unpadded block -> world metres (block centre)
        return (ux + gm.PAD_X) * .5 + .25, (uz + gm.PAD_BOTTOM) * .5 + .25

    def lantern(ux, uz, size=.92, model="bayushi_scarlet_lantern", lift=.95):
        x, z = w(ux, uz)
        y = put(model, x, z, size, .07 * ux)
        row["poolLights"].append([x, y + lift * size, z, 4.6, 1.6, 0xff5a3aff])

    # the gate
    put("scorp2_bayushi_gatehouse", GATE_X, GATE_Z, y=1.98 - .022)
    put("scorp2_bayushi_mon", GATE_X, GATE_Z - 1.59, y=5.35)
    row["portcullises"] = [{
        "event": gate_event, "blockX": 48 + gm.PAD_X, "blockZ": int(LEAF_Z * 2), "width": 4, "axis": "x",
        "y": 1.99, "z": round(LEAF_Z, 3),
        "leaves": [{"model": "scorp2_bayushi_gate_left", "x": GATE_X - 1.02, "angle": -105.0},
                   {"model": "scorp2_bayushi_gate_right", "x": GATE_X + 1.02, "angle": 105.0}]}]
    for x, s in ((GATE_X - 6.2, 1.0), (GATE_X + 6.2, 1.0), (8., .82), (20., .82), (56., .82), (68., .82)):
        put("scorp2_bayushi_banner", x, WALL_FACE - .12, s, 0., .045, y=7.35)
    for ux, uz in ((42, 33), (58, 33)):
        lantern(ux, uz, 1.05)
    x, z = w(55, 32)
    put("castle_bayushi_mask_stand", x, z, 1.25, pi)
    x, z = w(42.5, 30)
    put("castle_bayushi_mask_stand", x, z, 1.1, pi + .3)
    for ux in (44.5, 55.0):                                                   # stone lanterns up the avenue
        for uz in (24, 29):
            x, z = w(ux, uz)
            y = put("snake_den_stone_lantern", x, z, .86)
            row["poolLights"].append([x, y + .75, z, 3.0, 1.1, 0xffa44bff])
    # the street
    for ux in (2, 16, 31, 44, 56, 66, 84, 99):
        lantern(ux, 20.5)
    for (left, uz), (shop, _) in SHOPS.items():
        width = next(bw for bx, bz, bw, _ in world.buildings if (bx, bz) == (left, uz))
        a, b = left + gm.PAD_X, uz + gm.PAD_BOTTOM
        cx = (a + width // 2) * .5
        g = (int(world.hgt[b - 1, int(cx * 2)]) + 1) * .5
        put(f"scorp2_sign_{shop}", cx, b * .5 - .38, 1., y=g + 2.93)
        for px in (a * .5 + .75, (a + width) * .5 - .53):
            put("scorp2_porch_cloth", px, b * .5 - .32, .85, 0., .062, y=g + 2.72)
    x, z = w(42, 11.5)
    put("kamen_mask_display", x, z, .95, pi)                                  # the mask-maker's stock
    for i, ux in enumerate((14, 26, 66, 80)):                                # covered stalls on the south verge
        x, z = w(ux, 11)
        put(("floating_flowers_ribbon_stall", "floating_flowers_fish_stall")[i % 2], x, z, 1.05, pi)
        put("cakon_staved_barrel", x + 1.3, z - .2, .74)
        put("cakon_market_crock", x - .8, z + .5, .55)
    x, z = w(31, 8)
    put("bayushi_household_well", x, z, 1.0, .09)
    # pines: low on the camera side, taller in the strip behind the shops, under the wall
    for ux, uz, s in ((5, 6, .58), (22, 5, .52), (38, 7, .55), (60, 5, .58), (76, 6, .52), (94, 7, .58),
                      (9, 34, .86), (29, 35, .80), (70, 34, .84), (86, 33, .78), (100, 35, .82)):
        x, z = w(ux, uz)
        put("castle_diorama_matsu", x, z, s, ux * .37, .019)
    for ux, uz in ((7, 9), (35, 9), (71, 9), (97, 10)):
        x, z = w(ux, uz)
        put("castle_tamori_stones", x, z, .34, ux * .21)
    # shrine to the Fortune of Secrets: its lamps become red lanterns
    for ux in (86, 96):
        lantern(ux, 25, .8)
    row["doors"] = find_facades(gm, world, live_events)
    for door in row["doors"]:
        if door["event"] is not None:
            door["swing"] = 47.0
    models = [TERRAIN, "scorp2_bayushi_gatehouse", "scorp2_bayushi_gate_left", "scorp2_bayushi_gate_right",
              "scorp2_bayushi_mon", "scorp2_bayushi_banner", "scorp2_porch_cloth",
              *[f"scorp2_sign_{s}" for s, _ in SHOPS.values()]]
    (kit.HERE / "m347-comfy-sources.json").write_text(json.dumps(receipt, indent=1), encoding="utf-8")
    (kit.HERE / "m347-row.json").write_text(json.dumps(row, indent=1), encoding="utf-8")
    if "--stage-only" not in sys.argv:
        kit.install({MID: row}, models, receipt="m347-install-receipt.json")


if __name__ == "__main__":
    build()
