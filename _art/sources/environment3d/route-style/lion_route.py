"""The Lion lands, homogenized (user 2026-12-12: "is that lion lands, they look like they need a remake as well" -
"homogonized" - "and the castle gate (yard?) area").

52 Lion-path maps (Akodo Shizue: Hiruto's castle town and castle, Goroso's castle, Shiro Akodo, the Lion roads and the
ford camp, their rooms, shops and inns) never had a native environment pass and drew raw engine voxels.  Each goes
through the same three steps as the other routes:
  1. scorpion-rework/voxel_to_parts.convert(clan="lion"): engine voxels hidden; Comfy props for the stock trees,
     lamps, rocks and furniture; Comfy rock on natural drops (the .bw collision is untouched);
  2. route_ground: the route-style ground (vertex-colour field in the Lion palette, sculpted rock, paved courts);
  3. route_buildings: towns and castle yards the Crab way in the Lion theme (bronze kawara, gold, sun-mane mon).

C:/AI/comfy-3d/venv/Scripts/python.exe -E lion_route.py [M241 ...]    (default: every map in LION)
"""
import sys

import route_ground as rg
import route_buildings as rb

v2p, parts = rg.v2p, sys.modules["parts"]
LION = ["M206", "M207", "M208", "M209", "M241", "M242", "M243", "M245", "M246", "M248", "M250", "M254", "M255",
        "M256", "M257", "M258", "M259", "M260", "M262", "M263", "M264", "M265", "M266", "M273", "M274", "M278",
        "M279", "M280", "M635", "M705", "M919", "M920", "M921", "M926", "M927", "M928"]

# the Lion as a clan in the conversion kit
parts.CLANS["lion"] = {"roof": ((40, 22, 6), (128, 76, 22), (222, 170, 80)),
                       "wood": ((36, 20, 10), (100, 58, 30), (190, 130, 70)),
                       "plaster": ((176, 150, 104), (240, 222, 180), (255, 248, 226)),
                       "gold": (232, 178, 56)}
v2p.BUILDINGS["lion"] = ["overland_retainer_courtyard_house", "traveler_snowmelt_row_rice_house",
                         "overland_white_plaster_storehouse", "overland_merchant_porch_shop",
                         "overland_paper_lantern_tea_house"]
v2p.CLAN_GROUND["lion"] = {"grass": ("ambientcg_Grass004_1K_Color.jpg", (110, 150, 52), .24),
                           "roof": ("ambientcg_RoofingTiles013A_1K_Color.jpg", (128, 76, 22), .22)}
for kind, choice in (("tree_l", ("castle_diorama_matsu", 1.0)), ("tree_m", ("castle_diorama_matsu", .9)),
                     ("tree_s", ("castle_diorama_matsu", .7))):
    v2p.PROPS[kind]["lion"] = choice
_clan_of = v2p.clan_of
v2p.clan_of = lambda mid, name: "lion" if mid in LION else _clan_of(mid, name)


def fix_missing(mids):
    """Every placed model must exist (a missing model crashes the map): use the converted copy
    (scorp2_m_ / scorp2_v_) when there is one, else drop the placement; record each change."""
    import json, os
    import env_io
    path = rg.LIVE_ENV / "index.json"
    index = json.loads(path.read_bytes())
    log = {}
    have = lambda n: env_io.exists(env_io.ENV + n + ".pm")
    for mid in mids:
        row = index.get(mid) or {}
        kept = []
        for p in row.get("placements", []):
            if have(p[0]):
                kept.append(p)
                continue
            alt = next((a for a in ("scorp2_m_" + p[0], "scorp2_v_" + p[0]) if have(a)), None)
            log.setdefault(mid, []).append([p[0], alt])
            if alt:
                kept.append([alt, *p[1:]])
        row["placements"] = kept
    tmp = path.with_suffix(".json.rstmp")
    tmp.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    (rg.HERE / "receipts").mkdir(exist_ok=True)
    (rg.HERE / "receipts" / "lion-missing-models.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    print("missing models:", {m: len(v) for m, v in log.items()})


GATEHOUSE = "scorp2_lion_gatehouse"


def gatehouses(mids):
    """The castle gates (a free-standing dark-wood gate panel up on the castle terrace) get Hida's granite
    gatehouse in Lion sandstone, bronze and gold, centred on the opening and set just forward of it."""
    import json, os
    from math import pi
    kit = rg.kit
    if not (kit.STAGE / f"{GATEHOUSE}.pm").exists():
        kit.export_comfy(GATEHOUSE, "hida_granite_gatehouse_open", (8.5, 8.15, 3.0),
                         recolor=parts.gradient([(0., (30, 18, 8)), (.22, (78, 50, 24)), (.44, (128, 92, 54)),
                                                 (.66, (176, 138, 88)), (.86, (214, 178, 112)),
                                                 (1., (236, 196, 92))]))
    path = rg.LIVE_ENV / "index.json"
    index = json.loads(path.read_bytes())
    placed = {}
    for mid in mids:
        world, _ = rg.gm.make(mid)
        claimed = {id(o) for c in v2p.building_clusters(world) for o in c[5]}
        gates = [o for o in world.objs if o["t"] == "fill" and id(o) not in claimed and o["blk"] == rg.gm.DARKWOOD
                 and o["h"] >= 6 and 6 <= o["w"] <= 10 and o["d"] <= 2]
        row = index[mid]
        state = rg.HERE / "rows" / f"{mid}.gate.json"
        old = json.loads(state.read_text()) if state.exists() else []
        row["placements"] = [p for p in row["placements"] if p not in old]
        new = []
        for o in gates:
            x = (o["x"] + o["w"] / 2) * .5
            new.append([GATEHOUSE, round(x, 3), round(o["y"] * .5 - .02, 3), round(o["z"] * .5 - .3, 3), 1.0, pi])
        row["placements"] += new
        state.write_text(json.dumps(new), encoding="utf-8")
        if new:
            placed[mid] = len(new)
    if placed:
        kit.install({}, [GATEHOUSE])
    tmp = path.with_suffix(".json.rstmp")
    tmp.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    print("gatehouses:", placed)


def main():
    mids = [a for a in sys.argv[1:] if a.startswith("M")] or LION
    done = []
    for mid in mids:
        try:
            v2p.convert(mid, "lion", install=True)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print("FAILED convert", mid, e)
            continue
        done.append(mid)
    fix_missing(done)
    sys.argv = [sys.argv[0], *done]
    rg.main()                                   # route-style ground over the converted rows
    sys.argv = [sys.argv[0], *done]
    rb.main()                                   # Crab-style Lion towns and castle yards
    gatehouses(done)
    print("lion route:", done)


if __name__ == "__main__":
    main()
