"""New clothes for everybody, sewn and woven in C++ (tools/cpp/loom.cpp sews, tools/cpp/weave.cpp weaves).
    python -X utf8 -E tools/loom.py              everything -> E:/TravelerStage/remaster/out/resource/native_tailoring/ and the list "sewn" in index.json
    python -X utf8 -E tools/loom.py NAME ...     only these garments (the list is always written whole)
A garment has two cloths (main, second) and fixed things (sandals, socks, cords). "sewn" says for every old outfit which garments and
cloths a clan wears; the person picks one of them by name and keeps it.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import travellers                                                           # the travellers' own clothes
import armoury                                                              # the armours: recipes, colours, who wears them
WORK = Path("E:/TravelerStage/remaster")
OUT = WORK / "out/resource/native_tailoring"
INDEX = HERE.parent / "_tools/rpgcobo-tool/project/resource/native_tailoring/index.json"
BODIES = ["shared_male", "shared_female", "trav_rensei_body_hd", "trav_gendo_body_hd", "trav_mitsue_body_hd", "trav_sayo_body_hd",
          "side_yosai_body_hd", "side_grandmother_soft_body"]

TABI = "shoes grain=1.2 to=9.5"
STRAW = "cover from=6 to=23 bind=3.2 ease=.7 tint=#a08a62 | shoes to=8.5 tint=#b8a684 soletint=#8a6a30 thong=#6a4a20"
BOOT = "cover from=6 to=26 ease=.9 tint=#3a2416 | shoes to=9.5 tint=#3a2416 soletint=#1c120a thong=#3a2416"
STYLES = {
    # men of the clans
    "L_kamishimo": "robe hem=63 ease=.6 cuff=64 wide=1.5 bag=6 | trousers hem=6 full=3 pleat=1.6 split=24 | collar layers=3 | wings | sash from=64 to=69 | bow style=1 | crest | " + TABI,
    "L_haori": "robe grain=1.25 hem=63 ease=.5 cuff=66 wide=1.1 bag=3 | trousers hem=6 full=2.6 pleat=1.4 split=26 | collar layers=2 | sash from=63 to=68 | robe open=17 hem=33 ease=.8 waist=.15 cuff=65 wide=1.6 bag=7 neck=84 fold=1 | crest | " + TABI,
    "L_scholar": "robe hem=7 ease=.9 flare=.08 fold=1.4 cuff=64 wide=1.8 bag=9 border=4 cuffband=2.6 | collar layers=3 | sash from=63 to=69 cloth=1 | bow style=1 | crest | " + TABI,
    "L_vest": "robe hem=8 ease=.6 flare=.05 fold=1.2 cuff=65 wide=1.4 bag=6 cloth=1 | collar layers=2 cloth=0 | sash from=63 to=69 | robe vest=1 open=13 hem=14 ease=.9 waist=.2 neck=84 fold=1.2 flare=.06 cloth=0 border=3 | crest | " + TABI,
    "L_shugenja": "robe hem=6 ease=1 flare=.09 fold=1.6 cuff=63.5 wide=2.2 bag=11 border=5 cuffband=4 | collar layers=4 | sash from=62 to=70 cord=1 | apron half=4.2 hem=15 | bow style=1 ends=10 | crest | " + TABI,
    "L_ward": "robe hem=7 ease=.8 flare=.07 fold=1.3 cuff=64.5 wide=1.7 bag=7 cuffband=3 | collar layers=3 | sash from=62 to=69 cord=1 | kesa half=3.2 | bow style=1 | " + TABI,
    "L_rider": "trousers top=65 hem=16 full=2.2 gather=21 cloth=1 | robe hem=37 ease=.6 flare=.05 fold=1.1 cuff=67 wide=.5 border=3 cuffband=2.5 | collar layers=2 | sash from=62 to=69 cord=1 | " + BOOT,
    "L_grand": "robe grain=1.5 hem=5 ease=.9 flare=.09 fold=1.6 cuff=63 wide=2.2 bag=12 border=5 | collar layers=5 | sash from=63 to=70 cord=1 | robe open=16 hem=8 ease=1 waist=.1 cuff=64 wide=2.6 bag=12 neck=85 fold=1.4 flare=.10 cloth=1 border=3 | crest | " + TABI,
    # women of the clans
    "L_kimono": "robe hem=6 ease=.6 flare=.045 fold=.9 cuff=65 wide=1.4 bag=8 border=6 | collar layers=3 | sash from=61.5 to=71.5 cord=1 | bow style=2 | crest | " + TABI,
    "L_furisode": "robe hem=5 ease=.6 flare=.055 fold=1 cuff=61 wide=1.5 bag=12 border=8 cuffband=5 | collar layers=4 half=1.35 | sash from=61 to=72 cord=1 cordtint=#e0b24a | bow style=2 | " + TABI,
    "L_kimonohaori": "robe hem=6 ease=.5 flare=.045 fold=.9 cuff=66 wide=1.1 bag=6 | collar layers=3 | sash from=62 to=71 cord=1 | robe open=15 hem=36 ease=.7 waist=.3 cuff=65 wide=1.6 bag=9 neck=84 cloth=1 border=3 | crest | " + TABI,
    # the road, the fields, the street
    "L_road": "trousers top=65 hem=17 full=1.8 gather=21 cloth=1 | robe hem=38 ease=.5 flare=.05 fold=1.1 cuff=67 wide=.8 bag=2 | collar layers=2 | sash from=62 to=67 | robe vest=1 open=12 hem=44 ease=.7 waist=.3 neck=84 cloth=1 | bow style=1 | " + STRAW,
    "L_ronin": "robe hem=63 ease=.5 cuff=68 wide=1 bag=2 neck=75 | trousers hem=8 full=2.4 pleat=1.2 split=27 | collar layers=1 | sash from=63.5 to=67.5 | bow style=1 | " + "shoes to=8 tint=#9a8a6a soletint=#7a5a28 thong=#3a2a18",
    "L_farmer": "trousers top=65 hem=17 full=1.3 gather=21 cloth=1 | robe hem=43 ease=.4 flare=.04 fold=.9 cuff=70 wide=.9 | collar layers=1 | sash from=62.5 to=66 | bow style=3 ends=9 | " + STRAW,
    "L_merchant": "robe hem=9 ease=.6 flare=.04 fold=1 cuff=66 wide=1.1 bag=3 | collar layers=2 | sash from=63 to=67 | bow style=3 ends=8 | robe open=15 hem=39 ease=.7 waist=.15 cuff=66 wide=1.5 bag=4 neck=84 cloth=1 | " + TABI,
    "L_craft": "trousers top=65 hem=6 full=1.2 gather=0 pleat=.3 cloth=1 | robe hem=47 ease=.5 flare=.03 fold=.8 cuff=71 wide=1 | collar layers=1 | sash from=62 to=66.5 | apron half=6 hem=33 | " + "shoes to=8 tint=#b8a684 soletint=#7a5a28 thong=#3a2a18",
    "L_wife": "robe hem=10 ease=.5 flare=.035 fold=.8 cuff=67 wide=1 bag=3 | collar layers=2 | sash from=62 to=68.5 | bow style=1 | " + TABI,
    "L_maid": "robe hem=12 ease=.5 flare=.035 fold=.8 cuff=69 wide=1 bag=1 | collar layers=2 | sash from=62 to=68 | apron half=7.4 hem=20 | bow style=2 | " + "shoes to=8 tint=#d8cbb0 soletint=#8a6a34 thong=#7a2a20",
    "L_poor": "trousers top=65 hem=14 full=.8 pleat=.3 cloth=1 | robe hem=22 ease=.4 flare=.02 fold=.9 cuff=69 wide=.8 neck=76 | collar layers=1 half=1 | sash from=63 to=65.5 thick=.3 | " + "shoes to=5 tint=#9a7a4a soletint=#6a4a20 thong=#4a3418",
}
JUBAN = "trousers grain=1.6 hem=%s full=.45 ease=.25 pleat=.22 cloth=2 tint=%s | "     # the under-robe: it follows the legs, a wide stance shows cloth and never skin
for _n, _t in {"L_kamishimo": "#d8d4c8", "L_haori": "#d8d4c8", "L_scholar": "#e0dace", "L_vest": "#e0dace", "L_shugenja": "#ece6da", "L_ward": "#e0dace", "L_grand": "#ece6da", "L_kimono": "#f0e8dc",
               "L_furisode": "#f0e4dc", "L_kimonohaori": "#ece6da", "L_ronin": "#a89a80", "L_merchant": "#d0c4ac", "L_wife": "#d8ccb8", "L_maid": "#e0d6c4"}.items():
    _j = JUBAN % (9 if "to=9.5" in STYLES[_n] else 7, _t)
    if _n in ("L_kamishimo", "L_haori", "L_ronin"):                             # under a hakama: of the same cloth
        _j = _j.replace(f"cloth=2 tint={_t}", "cloth=1")
    else:
        _j = _j.replace(" | ", f" upper=17 overcloth={1 if _n == 'L_vest' else 0} | ")
    STYLES[_n] = _j + STYLES[_n]

# colour: the ground, the pattern, a second colour, gold thread 0..1
CLAN = {
    "crab": dict(ground="142a66", line="3f66b8", second="b3202a", light="c9d2e2", dark="0c1636", bright="a81e28", gold="d8c08a", pats=("shell", "scale", "wave")),
    "crane": dict(ground="3f86cc", line="f2f8ff", second="cfe4f8", light="e8f3fc", dark="1c4680", bright="9cd0f4", gold="dfe6ee", pats=("wave", "cloud", "vine")),
    "dragon": dict(ground="17663c", line="d9b24a", second="8fd09a", light="e6ecd0", dark="0b3420", bright="2f9a56", gold="e0b24a", pats=("cloud", "scale", "linked")),
    "lion": dict(ground="b9791a", line="f3d98a", second="6e2a10", light="f1e2ba", dark="5a2a12", bright="e0a02a", gold="ecc65a", pats=("lattice", "leaf", "arrow")),
    "mantis": dict(ground="0c6464", line="6fd0c0", second="e0b24a", light="d8f0e6", dark="083a40", bright="1fa08a", gold="e0b24a", pats=("wave", "scale", "lattice")),
    "phoenix": dict(ground="c2350f", line="ffc247", second="ffe39a", light="ffe9c8", dark="7a1a0c", bright="ef7d1a", gold="ffc64a", pats=("flame", "leaf", "vine")),
    "scorpion": dict(ground="8c0e1e", line="d9a544", second="f0c8c0", light="e9d6d0", dark="1b0d14", bright="c01a2c", gold="d9a544", pats=("leaf", "scale", "lattice")),
    "unicorn": dict(ground="5a2496", line="e8d8ff", second="e0b24a", light="f0e8fb", dark="2c0f52", bright="8a48c8", gold="e0b24a", pats=("linked", "vine", "arrow")),
    "imperial": dict(ground="1f7a56", line="f0cf6a", second="ffffff", light="f7efd8", dark="0f3f34", bright="d8a838", gold="f0c850", pats=("vine", "shell", "linked")),
}
FOLK = [("2d5291", "a9c6e6"), ("b4552a", "f2c79a"), ("4f7f35", "cfe0a0"), ("8a3a6e", "f0c0dc"), ("c08a2a", "fbe6ae"), ("1f7480", "b0e4e2"), ("7a4a2a", "dcb88a"), ("b03a3a", "f6cdbc")]
PLAIN = ["stripe", "arrow", "hemp", "check", "dot", "hemp", "stripe", "linked"]
RONIN = [("4d5f86", "9fb0d0"), ("7d5a3c", "c8a47c"), ("566a45", "a8b88c"), ("7a4048", "c89a98"), ("4a4a58", "a0a0b4"), ("8a7444", "d6c492")]
POOR = [("a08a68", "c4b08c"), ("8a7a6a", "b0a294"), ("7f8472", "a8ac98")]
REPEAT = {"stripe": 9, "arrow": 7, "hemp": 26, "check": 12, "dot": 9, "linked": 5, "wave": 4, "scale": 7, "shell": 5, "leaf": 4, "lattice": 5, "cloud": 2, "vine": 2, "flame": 4, "plain": 1}


def blend(a, b, t):
    return "".join("%02x" % round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4))


def cloths():
    """name -> (pattern, repeats, base, line, second, gold, silk, wear)"""
    c = {}
    for clan, k in CLAN.items():
        p, q, r = k["pats"]
        c[clan + "_1"] = (p, REPEAT[p], k["ground"], blend(k["ground"], k["line"], .42), blend(k["ground"], k["second"], .8), .0, 1, 0)
        c[clan + "_2"] = (q, REPEAT[q] + 1, k["dark"], blend(k["dark"], k["gold"], .55), k["bright"], .7, 1, 0)
        c[clan + "_3"] = (r, REPEAT[r], k["light"], blend(k["light"], k["ground"], .38), blend(k["light"], k["bright"], .6), .0, 1, 0)
        c[clan + "_4"] = ("stripe", 12, k["dark"], k["ground"], k["ground"], .0, 1, 0)                 # hakama
        c[clan + "_5"] = ("lattice", 6, k["bright"], k["gold"], k["light"], .9, 1, 0)                  # obi and borders
        c[clan + "_6"] = (p, REPEAT[p] + 1, k["bright"], blend(k["bright"], k["light"], .45), blend(k["bright"], k["gold"], .7), .2, 1, 0)
    for i, (a, b) in enumerate(FOLK):
        c[f"folk_{i}"] = (PLAIN[i], REPEAT[PLAIN[i]], a, blend(a, b, .5), blend(a, b, .8), 0, 0, .15)
        c[f"folkd_{i}"] = ("hemp", 26, "%02x%02x%02x" % tuple(int(int(a[j:j + 2], 16) * .52) for j in (0, 2, 4)), a, a, 0, 0, .2)
    for i, (a, b) in enumerate(RONIN):
        c[f"ronin_{i}"] = (("hemp", "stripe", "arrow")[i % 3], (26, 10, 7)[i % 3], a, blend(a, b, .45), b, 0, 0, .55)
        c[f"ronind_{i}"] = ("stripe", 13, "%02x%02x%02x" % tuple(int(int(a[j:j + 2], 16) * .5) for j in (0, 2, 4)), a, a, 0, 0, .5)
    for i, (a, b) in enumerate(POOR):
        c[f"poor_{i}"] = ("hemp", 24, a, b, b, 0, 0, .9)
    c.update(travellers.CLOTHS)
    return c


def relief(c):
    return "%s%d%s" % (c[0], c[1], "s" if c[6] else "w"), "%s%d%s%d" % (c[0], c[1], "s" if c[6] else "w", round(c[5] * 10))


def sewn():
    """old outfit -> clan -> {"m": [[garment, cloth, second cloth], ...], "f": [...]}"""
    w = {}
    for clan in CLAN:
        a = [f"{clan}_{i}" for i in range(1, 7)]
        w.setdefault("A127", {})[clan] = {"m": [["L_kamishimo", a[0], a[3]], ["L_haori", a[3], a[0]], ["L_kamishimo", a[1], a[3]], ["L_haori", a[2], a[1]]],
                                          "f": [["L_kimono", a[0], a[4]], ["L_kimonohaori", a[2], a[1]], ["L_kimono", a[1], a[4]], ["L_furisode", a[5], a[1]]]}
        w.setdefault("A124", {})[clan] = {"m": [["L_scholar", a[0], a[4]], ["L_vest", a[0], a[2]], ["L_scholar", a[2], a[0]], ["L_vest", a[1], a[5]]],
                                          "f": [["L_furisode", a[2], a[4]], ["L_furisode", a[0], a[4]], ["L_kimonohaori", a[5], a[0]], ["L_kimono", a[2], a[1]]]}
        w.setdefault("A140", {})[clan] = {"m": [["L_shugenja", a[0], a[4]], ["L_shugenja", a[5], a[1]], ["L_ward", a[2], a[0]], ["L_shugenja", a[1], a[4]]],
                                          "f": [["L_shugenja", a[5], a[4]], ["L_furisode", a[0], a[1]], ["L_shugenja", a[2], a[0]], ["L_kimono", a[5], a[1]]]}
        w.setdefault("A153", {})[clan] = {"m": [["L_ward", a[0], a[1]], ["L_vest", a[2], a[3]], ["L_ward", a[3], a[4]], ["L_rider", a[0], a[3]]],
                                          "f": [["L_ward", a[5], a[0]], ["L_kimonohaori", a[0], a[2]], ["L_ward", a[2], a[1]], ["L_kimono", a[0], a[2]]]}
        w.setdefault("A100", {})[clan] = {"m": [["L_road", a[0], a[3]]], "f": [["L_road", a[5], a[3]]]}
        w.setdefault("A111", {})[clan] = {"m": [["L_shugenja", a[5], a[4]], ["L_shugenja", a[0], a[1]]], "f": [["L_shugenja", a[0], a[4]]]}
        w.setdefault("A167", {})[clan] = {"m": [["L_grand", a[2], a[1]]], "f": [["L_grand", a[2], a[1]]]}
    folk = [f"folk_{i}" for i in range(8)]
    dark = [f"folkd_{i}" for i in range(8)]
    men = [["L_farmer", 0, 6], ["L_merchant", 1, 0], ["L_craft", 2, 6], ["L_farmer", 4, 2], ["L_merchant", 5, 7], ["L_craft", 0, 4], ["L_farmer", 6, 5], ["L_merchant", 2, 4],
           ["L_road", 3, 0], ["L_craft", 7, 0], ["L_road", 5, 6], ["L_farmer", 7, 0]]
    women = [["L_wife", 3, 4], ["L_maid", 0, 7], ["L_wife", 1, 5], ["L_maid", 4, 2], ["L_wife", 5, 3], ["L_maid", 7, 0], ["L_wife", 0, 1], ["L_maid", 2, 4],
             ["L_wife", 7, 2], ["L_maid", 3, 5], ["L_wife", 2, 7], ["L_maid", 5, 1]]
    m = [[g, folk[a], dark[b] if g in ("L_farmer", "L_craft", "L_road") else folk[b]] for g, a, b in men]
    f = [[g, folk[a], folk[b]] for g, a, b in women]
    r = [[g, f"ronin_{a}", f"ronind_{b}"] for g, a, b in (("L_ronin", 0, 1), ("L_road", 1, 0), ("L_ronin", 2, 4), ("L_ronin", 3, 0), ("L_road", 4, 1), ("L_ronin", 5, 2))]
    p = [["L_poor", f"poor_{i}", f"poor_{(i + 1) % 3}"] for i in range(3)]
    for mesh in ("A127", "A124", "A140", "A153", "A100"):
        k = ("A127", "A124", "A140", "A153", "A100").index(mesh) * 5
        w[mesh]["peasant"] = {"m": m[k % 12:] + m[:k % 12], "f": f[k % 12:] + f[:k % 12]}
        w[mesh]["ronin"] = {"m": r[k % 6:] + r[:k % 6], "f": r[k % 6:] + r[:k % 6]}
        w[mesh]["eta"] = {"m": p, "f": p}
    w["A111"]["ronin"] = {"m": [["L_ward", "ronin_4", "ronind_3"]], "f": [["L_ward", "ronin_3", "ronind_4"]]}
    w["A111"]["peasant"] = {"m": [["L_ward", "folk_2", "folkd_4"]], "f": [["L_ward", "folk_3", "folkd_0"]]}
    w["A167"]["ronin"] = w["A167"]["peasant"] = w["A167"]["imperial"]
    w.update(armoury.sewn())
    travellers.register(armoury)
    w.update(travellers.sewn())
    for old, new in (("A124_miyoshi", "A124"), ("A124_sono_kagemaro", "A127"), ("A167_kusada", "A124"), ("A167_yachiko", "A167"), ("shared_A124_4k_male", "A124"), ("shared_A167_4k_male", "A167")):
        w[old] = w[new]
    return w


MATERIAL = """	{
		name = "%s"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xffffffff
		rough = 1.000000
		metal = 1.000000
		mparam = 0xff000000
		texmap = 0x02030000
		texture0 = "cloth/%s_srgb.png"
		texture1 = "cloth/%s_n.png"
		texture2 = "cloth/%s_s.png"
	}
"""
FIXED = """	{
		name = "fixed"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xffffffff
		rough = 0.720000
		metal = 0.000000
		mparam = 0xff000000
		texmap = 0x00000000
		texture0 = null
		texture1 = null
		texture2 = null
	}
"""
CREST = """	{
		name = "gear"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xffffffff
		rough = 0.500000
		metal = 0.000000
		mparam = 0xff000000
		texmap = 0x00000000
		alphatest = 1
		alpharef = 1.000000
		texture0 = null
		texture1 = null
		texture2 = null
	}
"""


def pm(name, materials):
    return "/// tools/loom.py\nreturn {\nmodeldata = \"%s.mdl\"\nbnd = [0.000000,52.500000,0.000000,125.000000,112.500000,125.000000]\n\nmaterial = [\n%s]\n}\n" % (name, materials)


def surfaces(style):
    """how many surfaces the sewn model has: its .pm must name as many materials, or nobody who wears it loads"""
    from borders import world
    return len(world.smdl((OUT / f"{style}.mdl").read_bytes())[1])


def main(only):
    (OUT / "cloth").mkdir(parents=True, exist_ok=True)
    c, w = cloths(), sewn()
    STYLES.update(armoury.STYLES)
    looks = [look for clans in w.values() for v in clans.values() for part in v.values() for look in part]
    used = {x for look in looks for x in look[1:3]}
    jobs, seen = [], set()
    for n in sorted(used):
        v = c[n]
        a, b = relief(v)
        o = [f"{(OUT / 'cloth').as_posix()}/{n}_srgb.png"] + ["-" if ("n", a) in seen else f"{(OUT / 'cloth').as_posix()}/{a}_n.png", "-" if ("s", b) in seen else f"{(OUT / 'cloth').as_posix()}/{b}_s.png"]
        seen |= {("n", a), ("s", b)}
        jobs.append(" ".join(o) + " 512 " + " ".join(str(x) for x in v))
    (WORK / "loom").mkdir(exist_ok=True)
    (WORK / "loom/cloth.txt").write_text("\n".join(jobs), encoding="utf8")
    print(subprocess.run([str(HERE / "cpp/bin/weave.exe"), str(WORK / "loom/cloth.txt"), "6"], capture_output=True, text=True).stdout.strip())
    names = [n for n in STYLES if not only or n in only]
    if any(x[0] in armoury.LOOKS for x in looks) and not (OUT / "cloth/armour_color_srgb.png").exists():
        print(subprocess.run([str(HERE / "cpp/bin/smith.exe"), (OUT / "cloth").as_posix()], capture_output=True, text=True).stderr)
    bodies = [(WORK / f"out/resource/native_human/{b}.mdl").as_posix() for b in BODIES]
    (WORK / "loom/styles.txt").write_text("\n".join(n + " " + STYLES[n] for n in names), encoding="utf8")
    r = subprocess.run([str(HERE / "cpp/bin/loom.exe"), "wear", str(WORK / "loom/styles.txt"), "4", OUT.as_posix(), *bodies], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip())
    for n, (style, colours, _) in armoury.LOOKS.items():                       # one model, many colours: a .pm for each
        look = next((x for x in looks if x[0] == n), None)
        if not look:
            continue
        text = pm(style, "".join(MATERIAL % (k, x, *relief(c[x])) for k, x in zip(("main", "second"), look[1:])) + FIXED + (armoury.materials(colours) if surfaces(style) == 8 else ""))
        (OUT / f"{n}.pm").write_text(text, encoding="utf8", newline="\n")
        if (OUT / f"{style}_decal.mdl").exists():
            (OUT / f"{n}_decal.pm").write_text(pm(style + "_decal", CREST), encoding="utf8", newline="\n")
    for n in names:
        if n in armoury.STYLES:
            continue
        look = next(x for x in looks if x[0] == n)
        text = pm(n, "".join(MATERIAL % (k, x, *relief(c[x])) for k, x in zip(("main", "second"), look[1:])) + FIXED)
        (OUT / f"{n}.pm").write_text(text, encoding="utf8", newline="\n")
        if (OUT / f"{n}_decal.mdl").exists():
            (OUT / f"{n}_decal.pm").write_text(pm(n + "_decal", CREST), encoding="utf8", newline="\n")
    for f in sorted(OUT.glob("L_*.pm")):                                         # the check before the list goes out
        text = f.read_text(encoding="utf8")
        n, k = text.count("\ttec = "), surfaces(re.search(r'modeldata = "(.+)\.mdl"', text)[1])
        if n != k:
            raise SystemExit(f"{f.name}: {n} materials, {k} surfaces; index.json not written")
    d = json.loads(INDEX.read_text(encoding="utf8"))
    d["sewn"] = w
    travellers.records(d)
    d["cloths"] = {n: list(relief(c[n])) for n in sorted(used)}
    INDEX.write_text(json.dumps(d, separators=(",", ":"), ensure_ascii=False), encoding="utf8", newline="\n")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:])))
