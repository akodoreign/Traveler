"""Homogenize every remaining raw-voxel traveler map (user 2026-12-12: "send an agent out to look for non homogenized
maps and do what we have been doing").

`--find` lists every map in data/map.json with no native environment row (it draws raw engine voxels) or a row still
on the old converter ground (`*_scorp2_ground`), with its traveler path (MK_PATH), region and the reason it is
converted or left alone, into homogenize-candidates.json.  Then each chosen map goes through the Lion recipe
(lion_route.py): voxel_to_parts.convert in its clan -> fix_missing -> route_ground -> route_buildings -> gatehouses.

New clans for the conversion kit and the route style: Crane, Phoenix, Mantis, Crab (Yasuki), Imperial (Otosan Uchi)
and the ronin roads (Cakon, the eta quarters).  Their REGION palettes are in route_ground.py, their THEMES and
original mon in route_buildings.py.

C:/AI/comfy-3d/venv/Scripts/python.exe -E homogenize_route.py --find
C:/AI/comfy-3d/venv/Scripts/python.exe -E homogenize_route.py [M210 ...]     (default: every "convert" candidate)
"""
import json
import os
import re
import sys
import time

import route_ground as rg
import route_buildings as rb
import lion_route                                         # the Lion clan (kit entries) and fix_missing

v2p, parts, gm = rg.v2p, sys.modules["parts"], rg.gm
HERE = rg.HERE
CANDIDATES = HERE / "homogenize-candidates.json"
PROJ = HERE.parents[3] / "_tools/rpgcobo-tool/project"

# ------------------------------------------------------------------ region per map (by name and path)
REGION_OF = {}
for mids, region in (
        # Crane path (P101): Garden Under Shadow, the border conference, the Crane coast and port, Kyuden Doji,
        # the archives, the Kakita dueling ground, Pleasant Eaves, the Crane islets
        ("M210 M211 M214 M215 M216 M217 M218 M220 M228 M232 M233 M235 M631 M633 M634 M701 M703 M704 M758 M759 "
         "M900 M902 M903 M907 M908 M909 M911 M912 M914 M915 M916 M917", "crane"),
        # Yasuki Yashiki (Crab merchants) and Hoshi-no-Ichi's ward inn
        ("M213 M219 M905 M700", "crab"),
        # Lion path (P103) beyond the Lion lands pass: the Magonojo, the Burned Bridge, the pass, Sorrow's Path
        ("M240 M267 M268 M269 M270 M271 M272 M275 M276 M277 M930", "lion"),
        # Phoenix path (P104): the shrine road, Shiro no Kamatori, Zumiki, the temple hospital, the sealed library,
        # the last shrine, Honored Treaty City, the coast temple town
        ("M251 M252 M253 M281 M282 M290 M296 M300 M636 M637 M638 M706 M707 M708 M923 M924 M932 M933 M935 M937 "
         "M938 M940 M941", "phoenix"),
        # Mantis path (P102): the Isle of Silk, Tortoise Island, the Mantis council
        ("M305 M306 M307 M308 M313 M316 M317 M339 M943 M945 M946", "mantis"),
        # Otosan Uchi in the year 400 and Shiro Izumida
        ("M324 M327 M328 M329 M330 M331 M332 M334 M335 M342", "imperial"),
        # Shiro Kitsuki's shop and inn (Dragon)
        ("M948 M949", "dragon"),
        # the Castle of the White Snow pagoda (its mountain neighbours are the White Snow keep pass)
        ("M435", "dragon"),
        # Ronin path (P107) and the road inns: Cakon, the eta village and quarter, Floating Flowers, the Wounded
        # Lion, the Oracle's shrine town, the Green Ronin's village, the Shrine of Osano-Wo
        ("M632 M702 M647 M648 M649 M650 M651 M652 M717 M718 M719 M720 M721 M722 M967 M968 M970 M971 M973 M975 "
         "M976 M978 M979 M986 M988 M989 M455", "ronin")):
    for m in mids.split():
        REGION_OF[m] = region

# ------------------------------------------------------------------ left alone, and why
HELD = {m: "Codex is rebuilding the Cove Fort / Temples of the Sun / Heavenly Sheen island towns (PACK-COORDINATION.md)"
        for m in ("M223", "M225", "M750", "M751", "M752")}
STUBS = ("M142 M143 M144 M145 M146 M152 M154 M155 M156 M229 M230 M231 M234 M344 M436 M454")   # gen_maps makes empty
STOCK = re.compile(r"^M(00\d|099|98\d|99\d)$")


# ------------------------------------------------------------------ the new clans in the conversion kit
CLANS = {
    "crane": {"roof": ((10, 18, 40), (30, 62, 118), (150, 176, 220)), "wood": ((20, 18, 24), (64, 58, 70), (150, 140, 150)),
              "plaster": ((170, 172, 176), (240, 240, 236), (255, 255, 252)), "gold": (200, 206, 220)},
    "phoenix": {"roof": ((50, 10, 4), (168, 50, 22), (246, 140, 70)), "wood": ((30, 14, 8), (96, 46, 26), (190, 110, 60)),
                "plaster": ((176, 140, 96), (244, 222, 180), (255, 248, 226)), "gold": (236, 176, 48)},
    "mantis": {"roof": ((6, 34, 16), (26, 110, 54), (120, 206, 120)), "wood": ((30, 18, 10), (92, 58, 32), (180, 126, 70)),
               "plaster": ((168, 150, 110), (240, 226, 186), (255, 250, 228)), "gold": (226, 178, 52)},
    "crab": {"roof": ((6, 16, 40), (24, 60, 120), (110, 150, 210)), "wood": ((20, 14, 20), (62, 48, 60), (140, 110, 110)),
             "plaster": ((160, 130, 90), (232, 200, 150), (252, 236, 204)), "gold": (176, 40, 50)},
    "imperial": {"roof": ((40, 26, 8), (130, 92, 30), (226, 186, 90)), "wood": ((40, 12, 8), (128, 34, 26), (220, 100, 70)),
                 "plaster": ((180, 160, 120), (246, 230, 194), (255, 250, 232)), "gold": (236, 186, 60)},
    "ronin": {"roof": ((14, 16, 26), (56, 64, 88), (150, 156, 176)), "wood": ((30, 20, 14), (92, 64, 44), (176, 136, 96)),
              "plaster": ((160, 140, 110), (230, 212, 176), (250, 240, 214)), "gold": (190, 70, 50)},
}
HOUSES = {
    "crane": ["overland_retainer_courtyard_house", "overland_white_plaster_storehouse",
              "overland_paper_lantern_tea_house", "overland_merchant_porch_shop"],
    "phoenix": ["overland_retainer_courtyard_house", "traveler_snowmelt_row_rice_house",
                "overland_paper_lantern_tea_house", "overland_merchant_porch_shop"],
    "mantis": ["overland_fisher_cottage", "overland_merchant_porch_shop", "overland_white_plaster_storehouse",
               "traveler_kudo_caravan_storehouse"],
    "crab": ["overland_white_plaster_storehouse", "overland_retainer_courtyard_house", "overland_merchant_porch_shop"],
    "imperial": ["overland_retainer_courtyard_house", "overland_paper_lantern_tea_house",
                 "overland_white_plaster_storehouse", "overland_merchant_porch_shop"],
    "ronin": ["overland_fisher_cottage", "traveler_snowmelt_row_rice_house", "overland_merchant_porch_shop",
              "traveler_pleasant_eaves_lantern_makers_workshop"],
}
GRASS = {"crane": (84, 160, 84), "phoenix": (104, 160, 52), "mantis": (60, 168, 64), "crab": (90, 150, 56),
         "imperial": (92, 160, 60), "ronin": (90, 148, 60)}
TREES = {"crane": (("castle_diorama_matsu", 1.0), ("castle_diorama_matsu", .9), ("shutai_ward_willow", .8)),
         "phoenix": (("traveler_diorama_maple", 1.1), ("castle_diorama_matsu", .95), ("traveler_diorama_maple", .75)),
         "mantis": (("tortoise_prop_cedar", 1.0), ("castle_diorama_matsu", .9), ("castle_diorama_matsu", .7)),
         "crab": (("tortoise_prop_cedar", 1.0), ("castle_diorama_matsu", .95), ("castle_diorama_matsu", .7)),
         "imperial": (("capital_cherry", 1.0), ("castle_diorama_matsu", .95), ("capital_cherry", .7)),
         "ronin": (("tortoise_prop_cedar", 1.0), ("shutai_ward_willow", .9), ("shutai_ward_willow", .75))}
for clan in CLANS:
    parts.CLANS[clan] = CLANS[clan]
    v2p.BUILDINGS[clan] = HOUSES[clan]
    v2p.CLAN_GROUND[clan] = {"grass": ("ambientcg_Grass004_1K_Color.jpg", GRASS[clan], .24),
                             "roof": ("ambientcg_RoofingTiles013A_1K_Color.jpg", CLANS[clan]["roof"][1], .22)}
    for kind, choice in zip(("tree_l", "tree_m", "tree_s"), TREES[clan]):
        v2p.PROPS[kind][clan] = choice
_clan_of = v2p.clan_of
v2p.clan_of = lambda mid, name: REGION_OF.get(mid) or _clan_of(mid, name)


# ------------------------------------------------------------------ finding the candidates
def mk_paths():
    sk = (PROJ / "plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf-8")
    block = re.search(r"::Rokugan.MK_PATH <- \{(.*?)\};", sk, re.S).group(1)
    path = dict(re.findall(r"(M\d+)\s*=\s*\"(P\d+)\"", block))
    path.update(re.findall(r"MK_PATH\.(M\d+) <- \"(P\d+)\"", sk))
    return path


def find():
    catalog = json.loads((PROJ / "data/map.json").read_bytes())
    index = json.loads((rg.LIVE_ENV / "index.json").read_bytes())
    path = mk_paths()
    out = []
    for mid in sorted((m for m in catalog if re.match(r"^M\d+$", m)), key=lambda m: int(m[1:])):
        row = index.get(mid)
        terrain = row.get("terrain") if isinstance(row, dict) else None
        if terrain and "scorp2_ground" not in terrain:
            continue                                   # route-style, bespoke or reference pass: leave it
        why = ("old converter ground " + terrain if terrain else
               "row without terrain (props only) - raw voxels" if isinstance(row, dict) else "no row - raw voxels")
        name = catalog[mid].get("name", "")
        entry = dict(map=mid, name=name, path=path.get(mid), region=REGION_OF.get(mid), why=why)
        if STOCK.match(mid):
            entry["action"] = "skip: engine template / stock map"
        elif mid in HELD:
            entry["action"] = "skip: " + HELD[mid]
        elif mid in STUBS.split():
            entry["action"] = "skip: gen_maps stub (empty world; the content moved to the clan castle floors)"
        elif mid == "M653":
            entry["action"] = "skip: bespoke build_isawa_court.py placement pass"
        elif mid.startswith("M8"):
            entry["action"] = "later: battle backdrop (lowest priority)"
        elif mid in REGION_OF:
            entry["action"] = "convert"
        else:
            entry["action"] = "review: no region chosen"
        out.append(entry)
    CANDIDATES.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    from collections import Counter
    print(Counter(e["action"].split(":")[0] for e in out), "->", CANDIDATES)
    return out


# ------------------------------------------------------------------ steps
def seed_original_rows(mids):
    """convert() starts from rows/<MID>.orig.json (else the committed row).  Take it from the live index so a
    props-only retrofit (quarry tents) that is not committed yet is carried over."""
    index = json.loads((rg.LIVE_ENV / "index.json").read_bytes())
    for mid in mids:
        keep = v2p.ROWS_OUT / f"{mid}.orig.json"
        if not keep.exists():
            keep.write_text(json.dumps(index.get(mid) or {}, indent=1), encoding="utf-8")


def gatehouses(mids):
    """Castle gates get Hida's granite gatehouse in the clan's stone (lion_route.gatehouses, per region)."""
    by = {}
    for mid in mids:
        by.setdefault(v2p.clan_of(mid, ""), []).append(mid)
    for region, ms in by.items():
        th = rb.THEMES[region]
        s, a = th["stone"], th["accent"]
        lion_route.GATEHOUSE = f"scorp2_{region}_gatehouse"
        if not (rg.kit.STAGE / f"{lion_route.GATEHOUSE}.pm").exists():
            import export_coast
            export_coast.STAGE = rg.kit.STAGE           # route_buildings points it at route-style/stage
            dark = tuple(int(c * .3) for c in s)
            rg.kit.export_comfy(lion_route.GATEHOUSE, "hida_granite_gatehouse_open", (8.5, 8.15, 3.0),
                                recolor=parts.gradient([(0., dark), (.3, tuple(int(c * .7) for c in s)), (.55, s),
                                                        (.8, tuple(min(255, int(c * 1.35)) for c in s)), (1., a)]))
        lion_route.gatehouses(ms)


GATE_CLEAR = ("scorp2_r_", "rock", "boulder", "buttress", "cedar", "pine", "matsu", "maple", "birch", "willow",
              "cherry", "quarry_cut")


def clear_gate_approaches(mids):
    """(user 2026-12-12: "no walkway to castle door here and blocked by house" - a converter rock fold stood beside
    M210's castle gate) no rock or tree on a doorway's approach: 3 m either side of every portal (6 m of a gatehouse), from
    7 m in front of it to just behind it.  The removed placements are kept in rows/<MID>.gateclear.json."""
    catalog = json.loads((PROJ / "data/map.json").read_bytes())
    path = rg.LIVE_ENV / "index.json"
    index = json.loads(path.read_bytes())
    cleared = {}
    for mid in mids:
        row = index[mid]
        doors = [(e["pos"][0] * .5 + .25, e["pos"][2] * .5 + .25, 3.) for e in catalog[mid]["event"].values()
                 if str(e.get("role")) == "portal" or str(e.get("name", "")).startswith("*portal")]
        doors += [(p[1], p[3] + 1.5, 6.) for p in row["placements"] if p[0].endswith("_gatehouse")]  # 8.5 m wide
        hit = lambda p: (any(k in p[0] for k in GATE_CLEAR) and not p[0].endswith("_gatehouse")
                         and any(abs(p[1] - x) < r and z - 7. < p[3] < z + 1.5 for x, z, r in doors))
        gone = [p for p in row["placements"] if hit(p)]
        row["placements"] = [p for p in row["placements"] if not hit(p)]
        keep = HERE / "rows" / f"{mid}.gateclear.json"
        kept = json.loads(keep.read_text()) if keep.exists() else []
        keep.write_text(json.dumps(kept + [p for p in gone if p not in kept]), encoding="utf-8")
        if gone:
            cleared[mid] = gone
    tmp = path.with_suffix(".json.hrtmp")
    tmp.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    (HERE / "receipts" / f"homogenize-gateclear-{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(
        json.dumps(cleared, indent=1), encoding="utf-8")
    print("gate approaches cleared:", {m: len(v) for m, v in cleared.items()})


def normalise_index():
    """The shared writers save compact JSON; put the committed layout back (indent 2, no trailing newline)."""
    path = rg.LIVE_ENV / "index.json"
    for _ in range(20):
        try:
            index = json.loads(path.read_bytes())
            tmp = path.with_suffix(".json.hrtmp")
            tmp.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
            os.replace(tmp, path)
            return
        except (OSError, PermissionError):
            time.sleep(.5)


def main():
    args = sys.argv[1:]
    if "--find" in args:
        find()
        return
    mids = [a for a in args if a.startswith("M")]
    if not mids:
        mids = [e["map"] for e in json.loads(CANDIDATES.read_text(encoding="utf-8")) if e["action"] == "convert"]
    seed_original_rows(mids)
    done = []
    for mid in mids:
        try:
            v2p.convert(mid, REGION_OF[mid], install=True)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print("FAILED convert", mid, e)
            continue
        done.append(mid)
    lion_route.fix_missing(done)
    os.replace(HERE / "receipts" / "lion-missing-models.json",
               HERE / "receipts" / f"homogenize-missing-models-{time.strftime('%Y%m%d-%H%M%S')}.json")
    sys.argv = [sys.argv[0], *done]
    rg.main()
    sys.argv = [sys.argv[0], *done]
    rb.main()
    gatehouses(done)
    clear_gate_approaches(done)
    normalise_index()
    print("homogenized:", {m: REGION_OF[m] for m in done})


if __name__ == "__main__":
    main()
