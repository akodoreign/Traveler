"""What lies beyond the edges of the maps (user 2026-12-23: "better map backgrounds ... inside castles. I guess the map boarders
should look like roofing? ... but there are other places as well"). Makes the models, the few pictures and the list
resource/native_environment/borders.json that RokuganBorders.sk reads. Nothing here touches the maps, their blocks or their events.

../venv/Scripts/python -X utf8 -E tools/build_borders.py            builds everything
../venv/Scripts/python -X utf8 -E tools/build_borders.py --check    builds in memory and compares with the files on disk"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from borders import castle, paint                                          # noqa: E402
from borders.mesh import pm, smdl                                          # noqa: E402

ENV = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/resource/native_environment"
FILES, ROWS = {}, {}


def pictures(clan):
    """material -> (picture, roughness) for a clan"""
    k = {"togashi": "dragon", "clay": "ronin", "thatch": "ronin", "hiruma": "crab", "mantis": "mantis"}.get(clan, clan)
    p = "mantis" if k == "mantis" else k
    return {"roof": ("bdr_roof_%s.png" % clan, .95), "ridge": ("bdr_ridge_%s.png" % clan, .92), "gold": ("bdr_gold.png", .35), "plaster": ("castle_rs1_%s_plaster.png" % p, .9),
            "wood": ("castle_rs1_%s_wood.png" % p, .8), "stone": ("castle_rs1_%s_stone.png" % p, .9), "accent": ("castle_rs1_%s_accent.png" % p, .7),
            "paper": ("castle_rs1_%s_paper.png" % ("crane" if p in ("mantis", "imperial") else p), .9), "gravel": ("rs1_detail_snow.png", .95),
            "meadow": ("rs1_detail_meadow.png", .95), "rock": ("rs1_detail_rock.png", .92), "earth": ("rs1_detail_earth.png", .95), "paving": ("rs1_detail_paving.png", .9)}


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
                                         + ([] if k else [["castle_diorama_matsu", x, -.3, z, h, yaw] for x, z, h, yaw in castle.PINES]), "c": 0}


FAMILIES = [castle_floors]


def main():
    for f in FAMILIES:
        print(f.__name__)
        f()
    FILES["borders.json"] = json.dumps(ROWS, separators=(",", ":"), sort_keys=True).encode()
    if "--check" in sys.argv:
        bad = [n for n, b in FILES.items() if not (ENV / n).is_file() or (ENV / n).read_bytes() != b]
        have = {p.name for p in ENV.glob("bdr_*") if p.is_file()}
        print("%d files, %d maps, %.1f MB; different or missing: %s; left over: %s" % (len(FILES), len(ROWS), sum(map(len, FILES.values())) / 1e6, bad[:9], sorted(have - set(FILES))[:9]))
        sys.exit(bool(bad))
    for p in ENV.glob("bdr_*"):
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
