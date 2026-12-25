"""The living landscape: every tree, bush, fern, reed and flower grown anew (C++: tools/cpp/nature_forge.cpp; build: tools/cpp/build.bat).

    python -X utf8 -E tools/nature_forge.py paint [ATLAS ...]        leaf pictures and bark -> remaster/nature_tmp and remaster/out
    python -X utf8 -E tools/nature_forge.py grow  [MODEL ...]        meshes and .pm -> remaster/out (then human_remaster.py try nf_ / native_environment)
    python -X utf8 -E tools/nature_forge.py sheet NAME MODEL,MODEL [--turn 90] [--tilt 12] [--size 480] [--cols 4]   pictures without the game: _art/preview/studio/NAME.png
    python -X utf8 -E tools/nature_forge.py earth                    torn rims for the patches and roads of the battle grounds (mini_arena_*): leaf.earth
    python -X utf8 -E tools/nature_forge.py pictures                 only the leaf pictures side by side: _art/preview/studio/nf_leaves.png

A plant keeps the name, the footprint and the height of the old model; twins in other colours share one mesh.
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
WORK = Path("E:/TravelerStage/remaster")
TMP, OUT, ENV = WORK / "nature_tmp", WORK / "out", "resource/native_environment"
EXE = HERE / "cpp/bin/nature_forge.exe"
SHOTS = HERE.parent / "_art/preview/studio"
LEAF_TEC = "leaf.basic"       # plugin/rokugan/leaf.skfx (RokuganWind.sk)

# ---------------------------------------------------------------- leaves: picture kind, colours dark to light, now and then another tone, twig, flower heart and rim, snow
LEAVES = {
    "matsu":        dict(kind="pine", leaf="#2f5e2a,#569a40,#a8d45c", accent="#b9b552:.05", bark="#5a3420,#a2683e"),
    "matsu_bright": dict(kind="pine", leaf="#386a26,#68ac40,#bede60", accent="#d8c85a:.06", bark="#5a3420,#a2683e"),
    "pine":         dict(kind="pine", leaf="#466a26,#7aa83a,#c4d65c", accent="#d4b44a:.07", bark="#52382a,#9a6e4c"),
    "pine_bright":  dict(kind="pine", leaf="#527622,#92b834,#dce45c", accent="#ecc850:.08", bark="#52382a,#9a6e4c"),
    "pine_coast":   dict(kind="pine", leaf="#2a6a40,#48a860,#9cd880", accent="#cfd070:.05", bark="#52382a,#9a6e4c"),
    "pine_snow":    dict(kind="pine", leaf="#30583a,#528a4c,#98b860", accent="#a8b060:.04", bark="#4a3426,#8a6448", snow=".80"),
    "sugi":         dict(kind="sugi", leaf="#2c5e32,#529a4a,#a6d062", accent="#c8a040:.02", bark="#5a3020,#a0603c"),
    "sugi_blue":    dict(kind="sugi", leaf="#22584a,#3c9070,#86c898", bark="#4a2c20,#8a5438"),
    "sugi_gold":    dict(kind="sugi", leaf="#66681e,#a8a432,#e4d25a", accent="#dc9c3a:.05", bark="#6a4630,#b08058"),
    "sugi_goldv":   dict(kind="sugi", leaf="#747418,#bcb42a,#f4e050", accent="#eca832:.06", bark="#6a4630,#b08058"),
    "juniper":      dict(kind="juniper", leaf="#36682e,#639f4a,#b2d472", accent="#7a94b8:.04", bark="#5e3422,#a86a48"),
    "ancient":      dict(kind="juniper", leaf="#3e6624,#82a83c,#d0dc6c", accent="#e8c860:.04", bark="#5e3422,#a86a48"),
    "lichen":       dict(kind="juniper", leaf="#4c5254,#868e90,#c4cac6", accent="#b87a58:.05", bark="#6a625c,#b8b0a6"),
    "maple_red":    dict(kind="maple", leaf="#b03a22,#e4663a,#f8a070", accent="#f4c050:.10", bark="#5a4030,#94745a"),
    "maple_flame":  dict(kind="maple", leaf="#b8300f,#ee5e1e,#ffa24c", accent="#ffd048:.12", bark="#5a4030,#94745a"),
    "maple_gold":   dict(kind="maple", leaf="#cc7410,#f4ae1c,#ffdc50", accent="#d8341e:.13", bark="#6a3a20,#a8683c"),
    "birch_amber":  dict(kind="birch", leaf="#8a6418,#d09c2e,#f2d266", accent="#a8b04a:.14", bark="#6a5a48,#d8d0c4"),
    "willow":       dict(kind="willow", leaf="#4a7a30,#86b448,#c8de7a", accent="#e8e08a:.05", bark="#5e4a32,#98804e"),
    "willow_deep":  dict(kind="willow", leaf="#2e6a3c,#5ca45a,#a4d088", accent="#d8e090:.04", bark="#5e4a32,#98804e"),
    "cherry":       dict(kind="cherry", leaf="#a8583c,#c88a50,#d8b870", bark="#4a2c26,#7a5046", bloom="#f47ba4,#ffe2ec"),
    "cherry_snow":  dict(kind="cherry", leaf="#8a4a30,#b87a48,#c8a868", bark="#4a2c26,#7a5046", bloom="#f49cb6,#fff0f4", snow=".28"),
    "twig_snow":    dict(kind="twig", leaf="#6a5a50,#8a7868,#a89888", bark="#4a3630,#8a6e60", snow=".55"),
    "mulberry":     dict(kind="mulberry", leaf="#4c7a22,#8cb838,#d2e068", accent="#f0e27a:.06", bark="#5e4430,#9a7850"),
    "camellia_red": dict(kind="camellia", leaf="#16401e,#2c6c30,#6a9c4a", bark="#4a3426,#86684e", bloom="#a80e1c,#f0383a"),
    "camellia_white": dict(kind="camellia", leaf="#1a4426,#347440,#74a45a", bark="#4a3426,#86684e", bloom="#e8dccc,#ffffff"),
    "fern":         dict(kind="fern", leaf="#3c7424,#74b23a,#c8e664", bark="#4a3a20,#7a6438"),
    "fern_bright":  dict(kind="fern", leaf="#467e20,#84c036,#d8f060", bark="#4a3a20,#7a6438"),
    "grass":        dict(kind="blade", leaf="#4c8430,#8cc048,#d0e47a", bloom="#e8b8c4,#ffffff"),
    "grass_coast":  dict(kind="blade", leaf="#2c8848,#5cc868,#b4ec8c", bloom="#f0b4c4,#ffffff"),
    "grass_bright": dict(kind="blade", leaf="#5c9422,#a8d03a,#e8f070", bloom="#ecbcc6,#ffffff"),
    "iris":         dict(kind="blade", leaf="#3c7238,#7cb054,#b8d888", bloom="#5a34b0,#b090f0"),
    "poppy":        dict(kind="blade", leaf="#44707c,#74a0a8,#aed0cc", bloom="#7a0814,#f03028"),
    "herb":         dict(kind="blade", leaf="#2e6420,#64a432,#acd450", bloom="#b81018,#f8482e"),
    "reed_green":   dict(kind="blade", leaf="#4c8038,#8cb04c,#ccd884", bloom="#a89868,#e0d4a4"),
    "reed_coast":   dict(kind="blade", leaf="#28804a,#54bc64,#acdc84", bloom="#b8a870,#ece0b0"),
    "reed_gold":    dict(kind="reed", leaf="#7a5a20,#c0963a,#ecd078", bloom="#d8ac6c,#fff0cc"),
    "reed_brown":   dict(kind="reed", leaf="#7a5430,#b88a52,#e4c48c", bloom="#b88860,#f6e4cc"),
    "reed_pink":    dict(kind="blade", leaf="#24704c,#48a472,#98d09c", bloom="#e8604c,#ffc4b4"),
    "cattail":      dict(kind="cattail", leaf="#2e6a34,#58a052,#a4d080", bloom="#6e3c1c,#c08048"),
    "rice":         dict(kind="blade", leaf="#4c9828,#8cd040,#d8f070", bloom="#d8c870,#f4eab0"),
    "thorn":        dict(kind="twig", leaf="#3a2c34,#5c4650,#7a6070", bark="#241a22,#5c4854"),
}
BARKS = {
    "pine": ("pine", "#4a2a1c,#b26c40"), "pine_grey": ("pine", "#4a382c,#a8866a"), "cedar": ("cedar", "#6a3420,#c07a4c"), "cedar_pale": ("cedar", "#6a4c38,#bc9468"), "juniper": ("juniper", "#5e3020,#b86e48"),
    "maple": ("smooth", "#5c4638,#a08a72"), "maple_warm": ("smooth", "#6e3c20,#b87444"), "birch": ("birch", "#3a3430,#f2ece2"), "willow": ("willow", "#5c4830,#b49c6a"), "cherry": ("cherry", "#5c382e,#b88268"),
    "zelkova": ("zelkova", "#4c3c38,#9a8478"), "mulberry": ("willow", "#5a3c26,#a87c50"), "dead": ("dead", "#5c5450,#d0c8be"), "dead_dark": ("dead", "#3c3638,#a89c98"), "thorn": ("dead", "#1c141c,#6a5260"), "glass": ("dead", "#14101c,#3e3450"),
    "ancient": ("cedar", "#6e4c34,#c8a07c"), "rock": ("stone", "#5c5e62,#c2c0b4"), "rock_blue": ("stone", "#283c5c,#8cb0d8"), "rock_bluev": ("stone", "#22447c,#86bcf0"), "basalt": ("stone", "#4a3650,#a08aa8"), "basalt_v": ("stone", "#5a3468,#c48cd0"), "burnt": ("dead", "#241c20,#76666a"),
    "bone": ("bone", "#8a7458,#f4e8cc"), "clay": ("clay", "#9c6a48,#e8c8a0"), "lava": ("lava", "#e8400c,#ffe060"), "hide": ("bone", "#c8ac80,#fbf0d4"), "lacquer": ("stalk", "#b89890,#ffffff"),
    "stalk": ("stalk", "#5c9034,#a8cc64"), "stalk_dry": ("stalk", "#a07840,#dcb878"),
}

# ---------------------------------------------------------------- plants: habit, leaves, bark; the box is the old one's unless w h d are given
def plant(habit, leaves, bark, seed=1, **more):
    return dict(habit=habit, leaves=leaves, bark=bark, seed=seed, **more)


M, S_ = "matsu", dict(w=3.1, h=3.55, d=2.9)
PLANTS = {
    "castle_diorama_matsu": plant(M, "matsu", "pine", 3), "scorp2_v_castle_diorama_matsu": plant(M, "matsu_bright", "pine", 3), "smi_prop_matsu": plant(M, "matsu", "pine", 8), "kitsuki_grounded_matsu": plant(M, "matsu", "pine", 5, w=2.8, d=2.5), "thunder_prop_pine": plant(M, "matsu", "pine", 12),
    "traveler_diorama_pine": plant(M, "pine", "pine_grey", 21), "traveler_diorama_pine_coastal_daylight": plant(M, "pine_coast", "pine_grey", 21), "scorp2_v_traveler_diorama_pine": plant(M, "pine_bright", "pine_grey", 21), "coast_pine": plant(M, "pine", "pine_grey", 27, lean=2.2), "coast_pine_coastal_daylight": plant(M, "pine_coast", "pine_grey", 27, lean=2.2),
    "yr400_prop_pine": plant(M, "pine_snow", "pine_grey", 31, w=2.7, d=2.6), "wls_prop_pine": plant(M, "pine_snow", "pine_grey", 33, w=2.9, d=2.8), "wkeep_prop_pine": plant(M, "pine_snow", "pine_grey", 33, w=2.9, d=2.8), "castle_snow_pine": plant(M, "pine_snow", "pine_grey", 36, **S_), "castle_snow_pine_clear_root": plant(M, "pine_snow", "pine_grey", 36, **S_), "scorp2_v_castle_snow_pine_clear_root": plant(M, "pine_snow", "pine_grey", 36, **S_), "akodo_winter_pass_pine": plant(M, "pine_snow", "pine_grey", 39), "scorp2_v_akodo_winter_pass_pine": plant(M, "pine_snow", "pine_grey", 39),
    "smi_prop_cedar": plant("sugi", "sugi", "cedar", 2), "thunder_prop_cedar": plant("sugi", "sugi", "cedar", 6), "wls_prop_cedar": plant("sugi", "sugi", "cedar", 9), "wkeep_prop_cedar": plant("sugi", "sugi", "cedar", 9), "fever_mori_cedar": plant("sugi", "sugi", "cedar", 11), "fever_mori_cedar_clear_root": plant("sugi", "sugi", "cedar", 11), "phoenix_east_cedar_clear_root": plant("sugi", "sugi", "cedar", 14), "phoenix_east_cedar_rooted": plant("sugi", "sugi", "cedar", 14), "tortoise_prop_cedar": plant("sugi", "sugi_gold", "cedar_pale", 17), "scorp2_v_tortoise_prop_cedar": plant("sugi", "sugi_goldv", "cedar_pale", 17), "cakon_paddy_cedar_mesh": plant("sugi", "sugi_gold", "cedar_pale", 19), "scorpion_grove_cedar_v2": plant("sugi", "sugi_blue", "cedar", 23),
    "phoenix_east_dead_cedar_rooted": plant("dead", "lichen", "dead", 4, w=1.9, d=1.8), "scorp2_v_phoenix_east_dead_cedar_rooted": plant("dead", "lichen", "dead", 4, w=1.9, d=1.8), "shadowlands_dead_cedar": plant("dead", "lichen", "dead_dark", 7), "scorp2_m_shadowlands_dead_cedar": plant("dead", "lichen", "dead_dark", 7),
    "shadowlands_obsidian_tree": plant("crystal", "thorn", "glass", 3), "shadowlands_obsidian_tree_story_palette": plant("crystal", "thorn", "glass", 3),
    "traveler_diorama_maple": plant("broad", "maple_red", "maple", 5), "scorp2_v_traveler_diorama_maple": plant("broad", "maple_flame", "maple", 5), "iuchi_caravan_maple": plant("broad", "maple_red", "maple", 9), "iuchi_diorama_autumn_maple": plant("broad", "maple_gold", "maple_warm", 13), "scorp2_v_iuchi_diorama_autumn_maple": plant("broad", "maple_gold", "maple_warm", 13), "autumn_valley_maple": plant("broad", "maple_gold", "maple_warm", 16),
    "iuchi_diorama_birch": plant("broad", "birch_amber", "birch", 4), "scorp2_v_iuchi_diorama_birch": plant("broad", "birch_amber", "birch", 4), "iuchi_mountain_birch": plant("broad", "birch_amber", "birch", 8),
    "shutai_ward_willow": plant("willow", "willow", "willow", 3), "scorp2_v_shutai_ward_willow": plant("willow", "willow", "willow", 3), "kudo_sap_willow": plant("willow", "willow_deep", "willow", 7), "scorp2_m_kudo_sap_willow": plant("willow", "willow_deep", "willow", 7),
    "capital_cherry": plant("broad", "cherry", "cherry", 6), "yr400_prop_cherry": plant("broad", "cherry", "cherry", 10), "wls_prop_zelkova": plant("broad", "twig_snow", "zelkova", 5), "mantis_silk_mulberry": plant("broad", "mulberry", "mulberry", 7),
    "smi_prop_ancient": plant("ancient", "ancient", "ancient", 4, lean=2.0, w=4.4, d=3.6), "thunder_prop_ancient": plant("ancient", "ancient", "ancient", 9, lean=1.7),
    "smi_prop_juniper": plant("juniper", "juniper", "juniper", 2), "tortoise_prop_juniper": plant("juniper", "juniper", "juniper", 2), "thunder_prop_juniper": plant("juniper", "juniper", "juniper", 5), "phoenix_east_juniper_rooted": plant("juniper", "juniper", "juniper", 8, w=1.9, d=1.8), "phx_coast_juniper_rooted": plant("juniper", "juniper", "juniper", 11, w=2.1, d=2.0), "tide_shrine_juniper_clear_root": plant("juniper", "juniper", "juniper", 14),
    "treaty_camellia_red": plant("bush", "camellia_red", "cherry", 3), "treaty_camellia_white": plant("bush", "camellia_white", "cherry", 5), "yr400_prop_camellia": plant("bush", "camellia_red", "cherry", 3),
    "smi_prop_bracken": plant("fern", "fern_bright", "stalk", 2),
    "wind_grass": plant("grass", "grass", "stalk", 1), "wind_grass_coastal_daylight": plant("grass", "grass_coast", "stalk", 1), "scorp2_v_wind_grass": plant("grass", "grass_bright", "stalk", 1),
    "coast_flowers": plant("flowers", "grass", "stalk", 2), "coast_flowers_coastal_daylight": plant("flowers", "grass_coast", "stalk", 2), "scorp2_v_coast_flowers": plant("flowers", "grass_bright", "stalk", 2),
    "castle_iris_clump": plant("iris", "iris", "stalk", 2), "scorp2_v_castle_iris_clump": plant("iris", "iris", "stalk", 2), "tainted_poppy_clump": plant("poppy", "poppy", "stalk", 3), "scorp2_m_tainted_poppy_clump": plant("poppy", "poppy", "stalk", 3), "cakon_herb_cluster": plant("herb", "herb", "stalk", 2), "scorp2_m_cakon_herb_cluster": plant("herb", "herb", "stalk", 2),
    "iuchi_brook_reeds": plant("grass", "reed_green", "stalk", 4, density=1.6), "iuchi_brook_reeds_coastal_daylight": plant("grass", "reed_coast", "stalk", 4, density=1.6), "scorp2_m_iuchi_brook_reeds": plant("grass", "reed_green", "stalk", 4, density=1.6),
    "kudo_reed_bank": plant("reeds", "reed_gold", "stalk_dry", 5), "scorp2_m_kudo_reed_bank": plant("reeds", "reed_gold", "stalk_dry", 5), "winter_river_frost_reed": plant("reeds", "reed_brown", "stalk_dry", 8), "thunder_prop_reed": plant("reeds", "reed_brown", "stalk_dry", 9), "wls_prop_reeds": plant("reeds", "reed_brown", "stalk_dry", 9), "yr400_prop_reed": plant("reeds", "reed_brown", "stalk_dry", 11), "sgf_prop_reed": plant("flowers", "reed_pink", "stalk", 7),
    "kensu_rice_seedlings": plant("grass", "rice", "stalk", 6, density=1.3), "scorp2_m_kensu_rice_seedlings": plant("grass", "rice", "stalk", 6, density=1.3),
    "cakon_rice_seedlings": plant("rice", "rice", "stalk", 4, fork=6, h=.61), "cav_rice_shoots": plant("grass", "rice", "stalk", 9, density=.7, h=.48), "whk_tide_reeds": plant("reeds", "cattail", "stalk", 6, h=1.08),
    "shore_talus": plant("talus", None, "rock", 3), "basalt_spires": plant("columns", None, "basalt", 4), "scorp2_v_basalt_spires": plant("columns", None, "basalt_v", 4), "basalt_organ": plant("columns", None, "basalt", 9), "shadowlands_shards": plant("shards", None, "rock_blue", 5), "scorp2_v_shadowlands_shards": plant("shards", None, "rock_bluev", 5),
    "lava_crust_shelf": plant("lava", None, "basalt", 3, second="lava"), "scorp2_v_lava_crust_shelf": plant("lava", None, "basalt_v", 3, second="lava"), "shadowlands_oni_bones": plant("bones", None, "bone", 3), "hoshi_storage_jar": plant("jar", None, "clay", 2), "shinomen_watch_drum": plant("drum", None, "lacquer", 2, second="hide"), "shadowlands_burnt_stump": plant("stump", None, "burnt", 5),
    "shadowlands_thorns": plant("thorns", "thorn", "thorn", 3), "scorp2_m_shadowlands_thorns": plant("thorns", "thorn", "thorn", 3),
}

# the trees beyond the edges of the maps (RokuganBorders.sk): the same kinds, lighter
for _n, _p in {"matsu_own": "castle_diorama_matsu", "matsu_scorp2v": "scorp2_v_castle_diorama_matsu", "smimatsu_own": "smi_prop_matsu", "pine_own": "traveler_diorama_pine", "pine_scorp2v": "scorp2_v_traveler_diorama_pine", "pine_coastaldayli": "traveler_diorama_pine_coastal_daylight",
               "snowpine_own": "castle_snow_pine", "snowpine_scorp2v": "castle_snow_pine", "smicedar_own": "smi_prop_cedar", "cedar_own": "tortoise_prop_cedar", "cedar_scorp2v": "scorp2_v_tortoise_prop_cedar", "deadcedar_own": "phoenix_east_dead_cedar_rooted", "deadcedar_scorp2v": "phoenix_east_dead_cedar_rooted", "darkcedar_scorp2m": "shadowlands_dead_cedar",
               "maple_own": "traveler_diorama_maple", "maple_scorp2v": "scorp2_v_traveler_diorama_maple", "autumn_own": "iuchi_diorama_autumn_maple", "autumn_scorp2v": "scorp2_v_iuchi_diorama_autumn_maple", "birch_own": "iuchi_diorama_birch", "birch_scorp2v": "iuchi_diorama_birch", "willow_own": "shutai_ward_willow", "willow_scorp2v": "shutai_ward_willow", "cherry_own": "capital_cherry"}.items():
    PLANTS["bdt_" + _n] = dict(PLANTS[_p], seed=PLANTS[_p]["seed"] + 40, lite=1)


def old(name):
    global _OLD
    try:
        _OLD
    except NameError:
        _OLD = {e[0]: e for e in json.loads((TMP / "list.json").read_text(encoding="utf-8"))}
    return _OLD.get(name)


def run(*a):
    r = subprocess.run([str(EXE), *map(str, a)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"{a[:3]}: {r.stderr.strip()}")
    return r.stdout.strip()


def args(p):
    return [f"{k}={v}" for k, v in p.items() if k != "kind"]


def paint(only=()):
    TMP.mkdir(exist_ok=True)
    jobs = [("atlas", f"nf_{k}", v["kind"], 2048 if v["kind"] in ("pine", "sugi", "juniper", "maple") else 1024, *args(v)) for k, v in LEAVES.items() if not only or k in only]
    jobs += [("bark", f"nf_bark_{k}", v[0], f"bark={v[1]}") for k, v in BARKS.items() if not only or k in only]
    def one(j):
        s = run(j[0], TMP / j[1], *j[2:])
        tex = OUT / ENV / "tex"
        tex.mkdir(parents=True, exist_ok=True)
        for part in ("srgb", "normal", "matter"):
            if (f := TMP / f"{j[1]}_{part}.png").exists():
                Image.open(f).save(tex / f"{j[1]}_{part}.webp", quality=92 if part == "normal" else 90, method=4, exact=True)
        return f"{j[1]} {s}"
    with ThreadPoolExecutor(4) as pool:
        for s in pool.map(one, jobs):
            print(s, flush=True)


def box(name, p):
    e = old(name)
    lo, hi = e[2], e[3]
    w, d, h = p.get("w", hi[0] - lo[0]), p.get("d", hi[2] - lo[2]), p.get("h", hi[1])          # (some old trunks began in the air)
    return [f"w={w:.3f}", f"h={h:.3f}", f"d={d:.3f}"]


def grow_args(name, p):
    look = LEAVES[p["leaves"] or "grass"]
    a = [f"habit={p['habit']}", f"kind={look['kind']}", f"seed={p['seed']}", *(p["box"] if "box" in p else box(name, p))]
    a += [f"{k}={p[k]}" for k in ("density", "size", "fork", "lean", "lite") if k in p]
    return a + ([f"snow={look['snow']}"] if "snow" in look else [])


def material(name, tec, tex, extra):
    keys = [f'name = "{name}"', f'tec = "{tec}"', "mtype = 0", "basecol = 0xffffffff"] + extra
    keys += [f'texture{i} = "tex/{t}"' for i, t in enumerate(tex)]
    return "  {\n" + "\n".join("    " + k for k in keys) + "\n  }"


def grow(only=(), plants=None, into=None):
    plants = plants or PLANTS
    into = into or OUT / ENV
    into.mkdir(parents=True, exist_ok=True)
    made, count = {}, {}
    def one(name):
        p = plants[name]
        return name, grow_args(name, p)
    for name in [n for n in plants if not only or n in only]:
        _, a = one(name)
        key = tuple(a)
        if key not in made:
            s = run("tree", into / f"{name}.mdl", *a).split()
            made[key] = name
            count[name] = ([int(x) for x in s[:3]], [float(x) for x in s[3:]])
        host = made[key]
        tri, b = count[host]
        p = plants[name]
        mats = []
        if tri[0]:
            k = f"nf_bark_{p['bark']}"
            mats.append(material("wood", "leaf.wood" if p["leaves"] else "pbr.basic", [f"{k}_srgb.webp", f"{k}_normal.webp", f"{k}_matter.webp"], ["rough = 1.0", "metal = 1.0", "mparam = 0xff000000", "texmap = 0x02030000"]))
        if tri[1] and "second" in p:
            k = f"nf_bark_{p['second']}"
            glow = ["rough = 0.8", "metal = 0.0", "mparam = 0x00ff30ff"] if p["second"] == "lava" else ["rough = 0.75", "metal = 0.0", "mparam = 0xff000000"]
            mats.append(material(p["second"], "pbr.basic", [f"{k}_srgb.webp", f"{k}_normal.webp"], glow + ["texmap = 0"]))
        elif tri[1]:
            k = f"nf_{p['leaves']}"
            mats.append(material("leaf", LEAF_TEC, [f"{k}_srgb.webp", f"{k}_normal.webp"], ["rough = 0.95", "metal = 0.0", "mparam = 0xff000000", "texmap = 0x00030000", "cullface = SK_OFF", "alphatest = 1"]))
        if tri[2]:
            if p["habit"] == "crystal":
                mats.append("  {\n" + "\n".join("    " + k for k in ['name = "glass"', 'tec = "pbr.basic"', "mtype = 0", "basecol = 0x4a3866ff", "rough = 0.16", "metal = 0.35"]) + "\n  }")
            else:
                mats.append("  {\n" + "\n".join("    " + k for k in ['name = "snow"', 'tec = "pbr.basic"', "mtype = 0", "basecol = 0xf2f6ffff", "rough = 0.85", "metal = 0.0"]) + "\n  }")
        lo, hi = b[:3], b[3:]
        bnd = [round((x + y) / 2, 3) for x, y in zip(lo, hi)] + [round((y - x) / 2, 3) for x, y in zip(lo, hi)]
        (into / f"{name}.pm").write_text(f'return {{\nmodeldata = "{host}.mdl"\nbnd = [{", ".join(map(str, bnd))}]\nmaterial = [\n' + "\n".join(mats) + "\n]\n}", encoding="utf-8", newline="\n")
        print(f"{name:44s} {sum(tri):6d} triangles (wood {tri[0]}, leaves {tri[1]}, other {tri[2]})" + ("" if host == name else f"  = {host}"), flush=True)


def earth(only=()):
    """The battle grounds: moss, roads and wet places lie on the land as flat pieces with a sharp rim; the rim gets torn."""
    import human_fit as hf
    hard = re.compile(r"sea|water|surf|wood|deck|plank|floor|tatami|carpet|roof|cloth|wall|cliff|lava|magma|rug|mat\b|lacquer|gold|crimson", re.I)
    names = sorted({p.stem for p in (hf.PROJECT / ENV).glob("mini_arena_*.pm")} | {n.rsplit("/", 1)[1].split(".")[0] for n in hf.packs()[1] if n.startswith(ENV + "/mini_arena_")})
    for name in [n for n in names if not only or n in only]:
        pm = OUT / ENV / f"{name}.pm"
        text = pm.read_text(encoding="utf-8") if pm.exists() else hf.read(f"{ENV}/{name}.pm").decode("utf-8")
        blocks = re.findall(r"  \{\n.*?\n  \}", text, re.S)
        can = [i for i, b in enumerate(blocks) if re.search(r'tec = "(pbr\.(basic|ground)|leaf\.earth)"', b) and not hard.search(re.search(r'name = "([^"]*)"', b)[1]) and "blend" not in b]
        model = re.search(r'modeldata = "([^"]+)"', text)[1]
        raw = WORK / "nature_in" / ENV / model
        if not raw.exists():
            raw.write_bytes(hf.read(f"{ENV}/{model}"))
        got = [int(x) for x in run("earth", OUT / ENV / model, raw, ",".join(map(str, can)) or "99").split()]
        for i, b in enumerate(blocks):
            if i not in got and "leaf.earth" in b:
                text = text.replace(b, b.replace("leaf.earth", "pbr.basic"))
        for i in got:
            new = re.sub(r'tec = "[^"]+"', 'tec = "leaf.earth"', blocks[i])
            text = text.replace(blocks[i], new)
        if got or pm.exists():
            pm.write_text(text, encoding="utf-8", newline="\n")
        else:
            (OUT / ENV / model).unlink()
        print(name, [re.search(r'name = "([^"]*)"', blocks[i])[1] for i in got], "of", [re.search(r'name = "([^"]*)"', b)[1] for b in blocks], flush=True)


def view(name, out, w, h, turn, tilt, tall=0, plants=None):
    p = (plants or PLANTS)[name]
    mdl = TMP / f"v_{name}.mdl"
    tri = [int(x) for x in run("tree", mdl, *grow_args(name, p)).split()[:3]]
    a = []
    if tri[0]:
        a.append(f"{TMP}/nf_bark_{p['bark']}_srgb.png,{TMP}/nf_bark_{p['bark']}_normal.png,wood")
    if tri[1] and "second" in p:
        a.append(f"{TMP}/nf_bark_{p['second']}_srgb.png,{TMP}/nf_bark_{p['second']}_normal.png,wood")
    elif tri[1]:
        a.append(f"{TMP}/nf_{p['leaves']}_srgb.png,{TMP}/nf_{p['leaves']}_normal.png,leaf")
    if tri[2]:
        a.append(",,glass" if p["habit"] == "crystal" else ",,snow")
    run("view", out, w, h, turn, tilt, tall, mdl, *a)
    mdl.unlink()
    return tri


def sheet(title, names, turn=90, tilt=12, size=480, cols=4, tall=0, plants=None):
    rows = (len(names) + cols - 1) // cols
    page = Image.new("RGB", (cols * size, rows * size))
    def one(n):
        out = TMP / f"v_{n}.png"
        return n, view(n, out, size, size, turn, tilt, tall, plants), out
    with ThreadPoolExecutor(4) as pool:
        for i, (n, tri, out) in enumerate(pool.map(one, names)):
            page.paste(Image.open(out), (i % cols * size, i // cols * size))
            ImageDraw.Draw(page).text((i % cols * size + 4, i // cols * size + 3), f"{n}  {sum(tri)}", fill=(255, 255, 120))
            out.unlink()
    page.save(SHOTS / f"{title}.png")
    print(SHOTS / f"{title}.png")


def pictures(names=(), size=460, cols=4):
    names = names or list(LEAVES)
    page = Image.new("RGB", (cols * size, (len(names) + cols - 1) // cols * size), (70, 80, 90))
    for i, n in enumerate(names):
        im = Image.open(TMP / f"nf_{n}_srgb.png").resize((size, size), Image.LANCZOS)
        page.paste(im, (i % cols * size, i // cols * size), im)
        ImageDraw.Draw(page).text((i % cols * size + 4, i // cols * size + 3), n, fill=(255, 255, 120))
    page.save(SHOTS / "nf_leaves.png")


def main(a):
    opt = {}
    while any(x.startswith("--") for x in a):
        i = next(i for i, x in enumerate(a) if x.startswith("--"))
        opt[a[i][2:]] = float(a[i + 1]) if "." in a[i + 1] else int(a[i + 1])
        a = a[:i] + a[i + 2:]
    if not a:
        print(__doc__)
    elif a[0] == "paint":
        paint(a[1:])
    elif a[0] == "grow":
        grow(a[1:])
    elif a[0] == "earth":
        earth(a[1:])
    elif a[0] == "sheet":
        sheet(a[1], a[2].split(","), **opt)
    elif a[0] == "pictures":
        pictures(a[1:])
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
