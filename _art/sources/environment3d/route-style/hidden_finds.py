"""Hidden finds along every traveler path (user 2026-12-12: "spread out on various vendor shelves, various barrels,
under some rocks, etc some helpful items such as a heal item, etc. one or two weapons or armor per route").

Picks spots from the props the player actually sees (native environment index placements: shelves, racks, stalls,
barrels, crates, sacks, jars, stone groups), on open walkable cells clear of every event, one per map, per traveler
path (tools/gen_maps.py MAP_PATH).  Writes tools/hidden_finds.json, which gen_maps.make() turns into one-time
"Check" spots (examine, Z): the find, then "nothing else here".  Flags G2400-G2499 are reserved for these.

C:/AI/comfy-3d/venv/Scripts/python.exe -E hidden_finds.py
"""
import json
from pathlib import Path
import re
import sys

import numpy as np

import route_ground as rg

gm, v2p = rg.gm, rg.v2p
OUT = rg.HERE.parents[3] / "tools" / "hidden_finds.json"
FLAG0 = 2400

KINDS = [  # (pattern, where-text)
    (r"shelf|shelves|rack|racks|archive|stall|counter|display", "on the back of a shelf"),
    (r"barrel|barrels|cask|keg", "inside a barrel"),
    (r"crate|crates|chest|box", "behind a crate"),
    (r"sack|sacks|bale|bales|basket|rice", "between the sacks"),
    (r"crock|jar|jars|pot|pots|urn", "in an old jar"),
    (r"stones|stone|boulder|boulders", "under a loose stone"),
]
HEAL = [("I001", "Healing Herbs", 2), ("I010", "a Tonic", 1), ("I100", "Rice Balls", 2),
        ("I018", "an Antidote", 1), ("I011", "a Strong Tonic", 1), ("I019", "a Panacea", 1)]
GEAR = {   # traveler path -> (weapon, armour): mid-tier, in the path's own style
    "P100": [("W113", "an Iron-studded Tetsubo"), ("A173", "Crab Scout Light Armor")],
    "P101": [("W110", "a Clan Katana"), ("A110", "a Kabuto")],
    "P102": [("W115", "an Ironwood Bo"), ("A125", "a Sailor's Oilskin")],
    "P103": [("W111", "a Lacquered Yari"), ("A101", "Ashigaru Lamellar")],
    "P104": [("W161", "a Shiba Naginata"), ("A111", "a Shugenja's Haori")],
    "P105": [("W112", "an Aiguchi"), ("A174", "a Scorpion Cloth Mask")],
    "P106": [("W114", "a Rattan Yumi"), ("A155", "Unicorn Riding Armour")],
    "P107": [("W105", "an Oak Bo"), ("A172", "a Hachimaki")],
}
OPEN = {"grass", "grass2", "dirt", "road", "sand", "snow", "mud", "plank", "tatami", "stone", "cliff"}


def spots_on(mid, row, mp):
    try:
        world, _ = gm.make(mid)
    except Exception:
        return []
    events = mp.get(mid, {}).get("event", {}) or {}
    taken = [(e["pos"][0], e["pos"][2]) for e in events.values() if isinstance(e, dict) and "pos" in e]
    blocked = np.zeros(world.blk.shape, bool)
    for o in world.objs:
        if o["t"] == "fill" and o["blk"] != gm.VOID and o["h"] >= 2:
            blocked[max(o["z"], 0):o["z"] + o["d"], max(o["x"], 0):o["x"] + o["w"]] = True
    ground = int(np.bincount(world.hgt.astype(int).ravel()).argmax())
    out = []
    for p in row.get("placements", []):
        name = p[0].lower()
        if name.startswith("scorp2_r_") or "cliff" in name:
            continue
        tokens = set(re.split(r"[_\W]+", name))                          # whole name parts: "burnt" is no urn
        if tokens & {"lantern", "andon", "waypost", "stele", "torii", "shrine", "seedlings", "sprouts", "statue"}:
            continue                                                       # not somewhere to tuck a find
        kind = next((w for pat, w in KINDS if tokens & set(re.findall(r"[a-z]+", pat))), None)
        if not kind:
            continue
        x, z = int(p[1] * 2), int(p[3] * 2)
        if not (1 <= x < world.w - 1 and 1 <= z < world.d - 1) or blocked[z, x]:
            continue
        if v2p.tile_family(int(world.blk[z, x])) not in OPEN or abs(int(world.hgt[z, x]) - ground) > 2:
            continue
        if any(abs(x - tx) <= 2 and abs(z - tz) <= 2 for tx, tz in taken):
            continue
        out.append((x, z, kind, p[0]))
    return out


def main():
    index = json.loads((rg.LIVE_ENV / "index.json").read_bytes())
    mp = json.load(open(gm.PROJ + "/data/map.json", encoding="utf-8"))
    paths = {}
    marker = (Path(gm.PROJ) / "plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf-8")
    i = marker.index("::Rokugan.MK_PATH <- {")
    map_path = dict(re.findall(r'(M\d+) = "(P\d+)"', marker[i:marker.index("}", i)]))
    for mid, path in map_path.items():
        if mid in index and isinstance(index[mid], dict) and isinstance(path, str) and path in GEAR:
            paths.setdefault(path, []).append(mid)
    table, flag = {}, FLAG0
    rng = np.random.default_rng(1122)
    for path in sorted(paths):
        cands = []
        for mid in sorted(paths[path]):
            s = spots_on(mid, index[mid], mp)
            if s:
                order = [w for _, w in KINDS]                              # shelves first, loose stones last
                best = min(order.index(c[2]) for c in s)
                pool = [c for c in s if order.index(c[2]) == best]
                cands.append((mid, pool[int(rng.integers(len(pool)))]))
        rng.shuffle(cands)
        loot = HEAL[:]
        gear = GEAR[path]
        picks = cands[:len(HEAL) + len(gear)]
        for k, (mid, (x, z, where, model)) in enumerate(picks):
            if k < len(gear):
                item, label = gear[k]
                num = 1
            else:
                item, label, num = loot[(k - len(gear)) % len(loot)]
            table.setdefault(mid, []).append({"x": x, "z": z, "item": item, "label": label, "num": num,
                                              "where": where, "flag": "G%d" % flag, "prop": model, "path": path})
            flag += 1
        print(path, len(picks), "finds on", [m for m, _ in picks])
    assert flag < 2500, "out of reserved flags"
    OUT.write_text(json.dumps(table, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", OUT, sum(len(v) for v in table.values()), "finds on", len(table), "maps")


if __name__ == "__main__":
    main()
