"""Every weapon in the game, forged by tools/cpp/weapon_forge.cpp (build: tools/cpp/build.bat). No other program is involved.

    venv/Scripts/python -X utf8 -E tools/weapon_forge.py            everything -> E:/TravelerStage/remaster/out
    venv/Scripts/python -X utf8 -E tools/weapon_forge.py W1 _yari   only models whose path or kind holds a word
    venv/Scripts/python -X utf8 -E tools/weapon_forge.py --list     which weapon is made of what

Each item (W100 ...) has its own recipe in ITEMS, made after its name and story. Everybody else's weapon is told apart by the
number of points of the old model (OLD) and keeps the colour that was its owner's (sheath and cord, tassel, fan).
All weapons share three pictures, resource/native_weapons/tex/arms_*.png and wear_*.png (tools/cpp/craft_paint.h).
Run tools/weapon_tips.py after the results are in the game: clean hits read the ends of every weapon from the models.
"""
import colorsys
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

WORK = Path("E:/TravelerStage/remaster")
SOURCE, OUT = WORK / "weapons_in", WORK / "out"
TEX = "/resource/native_weapons/tex/"

K, Y, N, B, C, F = "sword", "yari", "staff", "bow", "club", "sickle"
JADE = {"jade": 1}
ITEMS = {
    # Pale facets and plum cord distinguish Kudo's ritual edges from steel and jade.
    "W162": (K, dict(size="tanto", len=12.2, wide=1.82, thick=.55, point=3.6, guard="mokko",
                     temper="suguha", steel="99e5ff", fit="silver", wrap="572746", paint="272037",
                     cord="ab4972", collar="silver", glow=1)),
    "W163": (F, dict(wood="42233c", accent="b35d7d", fit="silver", steel="98eaff", glow=1)),
    # katana
    "W100": (K, dict(temper="suguha", fit="iron", wrap="2a2622", paint="1d1713", cord="4a3a2c", guard="round", collar="copper", sheathfit="iron")),
    "W110": (K, dict(temper="notare", fit="brass", wrap="1f2a4a", paint="141824", cord="27386a", guard="mokko")),
    "W121": (K, dict(temper="gunome", fit="copper", wrap="4a3a26", paint="33241a", cord="7a5a34", guard="mokko", bands=1, cover="lacquer")),
    "W130": (K, dict(temper="choji", fit="silver", wrap="dfe6ee", paint="dfe5ea", cord="9ec4e6", guard="flower", guardmetal="silver", open="petal", menuki="silver", len=35.5, sori=2.5, steel="f4f8ff", tails=8)),
    "W131": (K, dict(temper="suguha", fit="silver", wrap="2c4f7c", paint="1b3350", cord="bcd4ea", guard="round", guardmetal="silver", open="wave", menuki="silver", len=35.5, sori=2.4)),
    "W134": (K, dict(temper="choji", fit="gold", wrap="1c2433", paint="0f1218", cord="2f4a78", guard="mokko", open="petal", menuki="gold")),
    "W139": (K, dict(temper="notare", fit="gold", wrap="7a1f1a", paint="5a1712", cord="a8842f", guard="aoi", guardmetal="gold", len=36.5, sori=4.0, menuki="gold", bands=1, tails=8)),
    "W141": (K, dict(temper="choji", fit="silver", wrap="8fb8dc", paint="eef3f6", cord="5f93c8", guard="flower", guardmetal="silver", open="petal", menuki="gold", len=35, sori=2.3, steel="eef6ff", groove=1, tails=8)),
    "W143": (K, dict(temper="suguha", fit="gold", wrap="26324a", paint="101420", cord="a8842f", guard="aoi", guardmetal="shakudo", len=37, sori=1.3, groove=1, menuki="gold", steel="f6faff")),
    "W148": (K, dict(temper="notare", fit="gold", wrap="1f4a34", paint="153524", cord="c2a14a", guard="mokko", guardmetal="shakudo", menuki="gold", **JADE)),
    "W151": (K, dict(temper="choji", fit="shakudo", wrap="22242c", cover="makieblack", cord="c9a24a", guard="mokko", guardmetal="shakudo", open="wave", menuki="gold", steel="dce8ff", groove=1)),
    "W156": (K, dict(temper="choji", fit="gold", wrap="1c4030", cover="makieblack", cord="2f8a5c", guard="mokko", guardmetal="shakudo", open="wave", menuki="gold", steel="dce8ff", **JADE)),
    "W157": (K, dict(temper="gunome", fit="gold", wrap="8c2f1c", paint="b8431f", cord="e8dcc0", guard="round", guardmetal="shakudo", open="hare", menuki="gold")),
    "W158": (K, dict(temper="gunome", fit="iron", wrap="1c2740", paint="1a2036", cord="5a6f9a", guard="square", guardmetal="iron", steel="6d7480", wide=2.2, thick=.58, collar="shakudo", guardsize=2.7)),
    # tanto and other short blades
    "W102": (K, dict(size="tanto", len=10.6, wide=1.25, guard="bare", grip="leather", wrap="5a3a26", fit="copper", cover="oak", paint="9a7a5a", cord="5a3a26", pommel=-4.2, tails=4)),
    "W107": (K, dict(size="tanto", guard="mokko", guardmetal="gold", wrap="e9e2cf", fit="gold", paint="e4dcc6", cord="c49a3a", menuki="gold", temper="tanto", tails=5)),
    "W112": (K, dict(size="tanto", guard="bare", grip="wood", wrap="d9b98c", fit="copper", cover="oak", paint="d9b98c", cord="3a2a20", len=13.4, tails=4)),
    "W124": (K, dict(size="tanto", wrap="27354f", fit="iron", paint="1d2a44", cord="7d8fae", guard="mokko", **JADE)),
    "W133": (K, dict(size="tanto", len=20.5, wide=1.85, sori=.9, point=2.4, temper="choji", ridge=1, wrap="dfe6ee", fit="silver", paint="244a78", cord="cfe0ee", guard="flower", guardmetal="silver", open="petal", menuki="silver")),
    "W137": (K, dict(size="tanto", temper="tanto", steel="4fd08a", wrap="7a1f1a", fit="gold", cover="makiered", cord="c9a24a", guard="flower", guardmetal="gold", menuki="gold", len=12)),
    "W140": (K, dict(size="tanto", len=13.8, wide=1.15, thick=.28, guard="bare", grip="blackray", wrap="5c1420", fit="shakudo", paint="16090d", cord="7a1a26", steel="b8bccb", tails=4)),
    "W145": (K, dict(size="tanto", len=9.6, wide=1.1, thick=.28, guard="bare", grip="lacquer", wrap="4a1230", fit="gold", paint="2c0a1c", cord="8a2a4a", pommel=-3.9, tails=4)),
    "W147": (K, dict(size="tanto", grip="leather", wrap="3f5a3c", fit="brass", cover="oak", paint="7a5a3c", cord="3f7a4c", guard="round", temper="notare", wide=1.95, point=3.6)),
    "W150": (K, dict(size="tanto", len=11.4, guard="bare", grip="jade", fit="brass", cover="oak", paint="a0623a", cord="8a4a2a", tails=4)),
    "W155": (K, dict(size="tanto", len=15.2, wide=1.05, thick=.14, guard="round", guardmetal="silver", guardsize=1.35, wrap="8a8f9c", fit="silver", paint="c9ced8", cord="6a6f7c", steel="e8f0ff", sori=.15)),
    # spears
    "W101": (Y, dict(shaft="oak", wood="b88a5c", accent="8c2a22", fit="iron", wrap="4a3428", head="straight", wrapping="rope", plume=3.6, len=12.4)),
    "W111": (Y, dict(wood="17120f", accent="27406f", fit="iron", wrap="2a3450", head="leaf", bands=1)),
    "W116": (Y, dict(wood="17120f", accent="1f7a50", fit="brass", wrap="1f4a38", head="leaf", bands=1, **JADE)),
    "W122": (Y, dict(wood="1c2740", accent="8c2a22", fit="iron", wrap="1a1c22", head="cross", len=15.6, wings=5.4)),
    "W123": (Y, dict(wood="1c2740", accent="1f8a58", fit="brass", wrap="1a3a2c", head="cross", len=15.6, wings=5.4, **JADE)),
    "W127": (Y, dict(wood="221a18", accent="3a5a8c", fit="blacksteel", wrap="14161c", head="horns", len=16.2, wings=7.2, steel="aab2c0", socket="blacksteel")),
    "W128": (Y, dict(wood="221a18", accent="1f8a58", fit="blacksteel", wrap="14261c", head="horns", len=16.2, wings=7.2, steel="aab2c0", socket="blacksteel", **JADE)),
    "W138": (Y, dict(wood="8a3a14", accent="d9962c", fit="gold", wrap="5a2410", head="leaf", len=15.8, plume=9.5)),
    "W152": (Y, dict(wood="3f2352", accent="e9e2ee", fit="gold", wrap="5a3a78", head="cavalry", len=17.4, plume=8.0, bands=1)),
    "W161": ("naginata", dict(wood="9a2c16", accent="e08a2a", fit="gold", wrap="5a1a12")),
    # staffs
    "W105": (N, dict(wood="b98652", accent="8c4a2a", fit="iron", wrap="5a3c28")),
    "W115": (N, dict(wood="5a3a30", accent="2c2622", fit="iron", wrap="241c1a", shoe=2.6)),
    "W144": (N, dict(wood="8a6a44", accent="1f6f4c", fit="brass", wrap="24402f", style="tattoo", carved=1)),
    "W154": (N, dict(wood="4a3a36", accent="c9a24a", fit="iron", wrap="2a2a34", style="thunder", shoe=6.4)),
    # clubs
    "W103": (C, dict(wood="8a5a38", accent="7a2a22", fit="iron", rows=8)),
    "W113": (C, dict(wood="6a4028", accent="8c2f26", fit="iron", rows=10, straps=1, studsize=.78)),
    "W117": (C, dict(wood="6a4028", accent="1f7a50", fit="iron", rows=11, straps=1, stud="jade", studsize=.80)),
    "W120": (C, dict(body="iron", accent="3a4a6c", fit="blacksteel", rows=10, spikes=1, studsize=.75, carved=1, r1=3.8)),
    "W125": (C, dict(body="iron", accent="27406f", fit="iron", rows=9, straps=1, studsize=.95, r1=4.1)),
    "W126": (C, dict(body="iron", accent="8a6a2a", fit="brass", rows=7, spikes=1, studsize=1.15, r0=2.9, r1=4.6, sides=6, carved=1)),
    "W164": (C, dict(body="iron", accent="244370", fit="brass", rows=10, straps=1,
                     stud="jade", studsize=1.03, r0=2.85, r1=4.55, sides=8, carved=1)),
    "W129": (C, dict(body="iron", accent="6a1a1a", fit="iron", rows=6, studsize=.7, r1=3.5, ribs=1)),
    # bows
    "W104": (B, dict(wood="d9b070", accent="7a5a34", fit="copper", bands=7, wrap="4a3424")),
    "W114": (B, dict(wood="a8662e", accent="8c2a22", fit="brass", bands=17, wrap="3a2418")),
    "W132": (B, dict(face="oak", wood="8a2a1c", accent="c9a24a", fit="gold", bands=11, lo=-30, hi=52, deep=7.2, tassel=1)),
    "W135": (B, dict(face="oak", wood="5a4a26", accent="d6a83a", fit="gold", bands=12, lo=-30, hi=54, deep=7.6, wrap="2a3a2c", tassel=1)),
    "W149": (B, dict(wood="c89a5c", accent="1f7a50", fit="gold", bands=9, wrap="4a2f5c", tassel=1, **JADE)),
    "W153": (B, dict(face="oak", wood="dfe4ec", accent="8fa8d8", fit="silver", bands=8, wrap="5a6a94", lo=-29, hi=50, glow=1, tassel=1)),
    # the rest
    "W136": ("bokken", dict(wood="a8693a", accent="b8862a", wrap="4a2f1c")),
    "W142": ("musket", dict(wood="5a321e", accent="7a2a22")),
    "W146": (F, dict(wood="6a4630", accent="2f7a54", fit="brass")),
    "W159": ("claws", dict(wrap="4a2c1c", plate="iron")),
    "W160": ("claws", dict(wrap="2a2434", plate="gold", hot=1)),
}
# the old simple models: points -> what they are; an owner's own colour is found in the material that is none of these
OLD = {1385: "katana", 1657: "tanto", 1457: "nodachi", 597: "yari", 438: "naginata", 340: "staff", 878: "bow", 9652: "club",
       516: "sickle", 348: "flail", 540: "fan", 90: "stick", 405: "musket", 13459: "bokken"}
COMMON = {"c2c242c", "cced6e2", "c8c5e36", "c383d42", "cece8de"}
FANS = ("3c60aa", "d4aa46", "967850", "a4362c", "467048", "f6ce5c", "c0cbdb", "f4efe2")        # (FANCOLORS in craft_paint.h)
# sheath, grip and guard of a swordsman follow the clan of the person (gear.json, palettes)
CLAN = {
    "crab": dict(paint="1b2338", wrap="27355a", cord="5a6f9a", fit="iron", guard="square", temper="gunome"),
    "crane": dict(paint="24507e", wrap="e4ebf2", cord="a9cbe8", fit="silver", guard="flower", guardmetal="silver", open="petal", temper="choji"),
    "dragon": dict(paint="1d3f2c", wrap="2c5a3c", cord="c2a14a", fit="brass", guard="mokko", temper="notare"),
    "lion": dict(paint="6a3a14", wrap="8a5a1c", cord="d9a63a", fit="gold", guard="mokko", temper="gunome"),
    "mantis": dict(paint="17403c", wrap="1f5a52", cord="d6b84a", fit="brass", guard="round", open="wave", temper="notare"),
    "phoenix": dict(paint="8a2413", wrap="a8421c", cord="ecb040", fit="gold", guard="flower", temper="choji"),
    "scorpion": dict(paint="3a0a10", wrap="16090d", cord="8c1c28", fit="shakudo", guard="round", guardmetal="shakudo", temper="suguha"),
    "unicorn": dict(paint="3d2458", wrap="5a3a80", cord="d8c79a", fit="gold", guard="aoi", temper="notare", sori=3.0),
    "imperial": dict(cover="makieblack", wrap="e6dcc0", cord="c9a24a", fit="gold", guard="mokko", guardmetal="gold", menuki="gold", temper="suguha"),
    "ronin": dict(paint="1c1713", wrap="2c2824", cord="5a4632", fit="iron", guard="round", temper="suguha", collar="copper"),
}


def around(old, key, kind, accent, scale=1.0):
    clan = hf.table("native_gear/gear.json")["palettes"].get(key)
    dress = CLAN.get(clan or "ronin", CLAN["ronin"])
    if kind in ("katana", "tanto", "nodachi"):
        spec = dict(dress, size=kind)
        if kind == "tanto":
            spec.pop("open", None)
            spec["temper"] = "tanto"
        if accent and accent not in ("d6bc58", "a28758"):               # (the usual gold knob says nothing about its owner)
            spec["cord"] = accent
        return K, spec
    if kind == "yari":
        return Y, dict(wood=mixed(accent, .30), accent=accent, fit="gold" if clan in ("lion", "imperial", "phoenix") else "iron", wrap=mixed(accent, .45),
                       head=("straight", "leaf", "leaf")[sum(map(ord, key)) % 3], bands=1 if sum(map(ord, key)) % 2 else None)
    if kind == "naginata":
        return "naginata", dict(wood=mixed(accent or "8a2a1c", .6), accent=accent or "8c2a22", fit="iron", wrap="2a2220")
    if kind == "staff":
        shrine = re.search(r"priest|monk|kuni|agasha|tamori|michio|mieko|hoju|karasu|hidden2", key)
        plain = accent in ("967850", None)
        return N, dict(wood="b48a58" if plain else "8a5c38", accent=accent or "967850", fit="iron" if plain else "brass", wrap="5a4028", style="shrine" if shrine else "plain",
                       shaft="bamboo" if plain and re.search(r"ferry|fisher|goat|pilgrim|suzume", key) else "oak")
    if kind == "bow":
        return B, dict(wood="b87838", accent=accent, fit="brass", bands=9, wrap=mixed(accent, .4))
    if kind == "club":
        return C, dict(wood="6a4028", accent=accent, fit="iron", rows=9, straps=1 if sum(map(ord, key)) % 2 else None)
    if kind == "sickle":
        return F, dict(wood="7a5232", accent=accent or "7a2a22")
    if kind == "flail":
        return "flail", dict(wood="5a3420")
    if kind == "bokken" or kind == "stick":
        return "bokken", dict(wood="a87444", accent="8c2a22", wrap="3a2a22", noguard=1 if kind == "stick" else None)
    if kind == "musket":
        return "musket", dict(wood="5a321e", accent="7a2a22")
    if kind == "fan":
        accent = accent or "f4efe2"
        want = rgb(accent)
        pick = min(range(7), key=lambda i: distance(want, rgb(FANS[i])))
        base = rgb(FANS[pick])
        tint = [min(1.0, max(.45, lin(a) / max(lin(b), .02))) for a, b in zip(want, base)]
        return "fan", dict(picture=pick, tr=round(tint[0], 3), tg=round(tint[1], 3), tb=round(tint[2], 3), cord=mixed(accent, .7), rib="2a1a14" if clan != "crane" else "7a8ca0")
    raise KeyError(kind)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lin(v):
    return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4


def distance(a, b):
    ha, hb = colorsys.rgb_to_hsv(*a), colorsys.rgb_to_hsv(*b)
    turn = abs(ha[0] - hb[0])
    return min(turn, 1 - turn) * 4 * min(ha[1], hb[1]) + abs(ha[1] - hb[1]) + .6 * abs(ha[2] - hb[2])


def mixed(h, k):
    return "%02x%02x%02x" % tuple(round(v * k * 255) for v in rgb(h or "967850"))


def recipes():
    """{model path without ending: (kind, spec)} for everything that is a weapon."""
    out = {f"resource/native_weapons/{k}": v for k, v in ITEMS.items()}
    for f in sorted((SOURCE / "resource/native_weapons/fitted").rglob("*.pm")):
        kind, spec = ITEMS[f.stem]
        out[f.relative_to(SOURCE).as_posix()[:-3]] = (kind, dict(spec))
    for folder in ("native_chara", "native_human", "native_gear"):
        for f in sorted((SOURCE / "resource" / folder).glob("*.pm")):
            if not re.search(r"(_weapon|weapon_\w+|_nodachi)$", f.stem):
                continue
            text = f.read_text(encoding="utf8", errors="replace")
            model = hf.Mesh((f.parent / re.search(r'modeldata = "([^"]+)"', text)[1]).read_bytes())
            points = len(model.stream[0])
            names = re.findall(r'name = "([^"]+)"', text)
            if f.stem == "ep417_wako_nodachi":
                kind, accent = "nodachi", "8c2a22"
            else:
                kind = OLD.get(points)
                own = [n[1:] for n in names if n not in COMMON and re.fullmatch("c[0-9a-f]{6}", n)]
                accent = own[0] if own else None
                if kind is None:
                    print("what is this?", f.stem, points, names)
                    continue
            key = f.stem.replace("_weapon", "").replace("weapon_", "").replace("ep417_wako_nodachi", "EP417")
            kind, spec = around(points, key, kind, accent)
            if f.stem == "weapon_kakita":
                spec = dict(CLAN["crane"], size="katana")
            out[f.relative_to(SOURCE).as_posix()[:-3]] = (kind, spec)
    return out


MATERIAL = """	{
		name = "%s"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xffffffff
		rough = 1.000000
		metal = 1.000000
		mparam = %s
		texmap = 0x02030400
		texture0 = "%s_color_srgb.png"
		texture1 = "%s_normal.png"
		texture2 = "%s_shine.png"%s
	}
"""


def pm(model, materials, bounds="0.000000,52.500000,0.000000,125.000000,112.500000,125.000000"):
    """materials: [(name, picture path without ending, glow 0-255, both sides seen)]"""
    body = "".join(MATERIAL % (name, "0xff%02x0000" % glow, tex, tex, tex, "\n\t\tcullface = SK_OFF" if both else "") for name, tex, glow, both in materials)
    return f'///  Forged by tools/weapon_forge.py (C++).\n///\nreturn {{\nmodeldata = "{model}"\nbnd = [{bounds}]\n\nmaterial = [\n{body}]\n}}\n'


def paint():
    folder = OUT / "resource/native_weapons/tex"
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(HERE / "cpp/bin/weapon_forge.exe"), "paint", str(folder)], check=True)


def main(words):
    todo = {n: v for n, v in recipes().items() if not words or any(w in n or w == v[0] for w in words)}
    lines, made = [], {}
    for name, (kind, spec) in todo.items():
        target = OUT / (name + ".mdl")
        target.parent.mkdir(parents=True, exist_ok=True)
        job = [kind] + [f"{k}={v}" for k, v in sorted(spec.items()) if v is not None]
        model = made.setdefault((target.parent, *job), target)         # (weapons that are alike share one model)
        if model == target:
            lines.append("\t".join([str(target)] + job))
        else:
            target.unlink(missing_ok=True)
        second = {"fan": ("fan_leaf", TEX + "wear", 0, True), "claws": ("inner_fire", TEX + "arms", 70, False)}.get(kind)
        if kind == "claws" and "hot" not in spec:
            second = None
        glow = 34 if "glow" in spec else 0
        target.with_suffix(".pm").write_text(pm(model.name, [("forged_" + kind, TEX + "arms", glow, False)] + ([second] if second else [])), encoding="utf8", newline="\n")
    if not words or "javelin" in " ".join(words):
        target = OUT / "resource/native_weapons/javelin_projectile.mdl"
        lines.append("\t".join([str(target), Y, "turn=1", "shaft=oak", "wood=b88a5c", "accent=8c2a22", "fit=iron", "wrap=4a3428", "head=straight", "wrapping=rope", "plume=3.6", "len=12.4"]))
        target.with_suffix(".pm").write_text(pm(target.name, [("forged_yari", TEX + "arms", 0, False)], "0,0,0,1.4,0.2,0.2"), encoding="utf8", newline="\n")
    jobs = WORK / "weapon_jobs.txt"
    jobs.write_text("\n".join(lines), encoding="utf8")
    r = subprocess.run([str(HERE / "cpp/bin/weapon_forge.exe"), str(jobs)], capture_output=True, text=True)
    (WORK / "weapon_report.txt").write_text(r.stdout, encoding="utf8")
    for ln in r.stdout.splitlines():
        if "FAILED" in ln or len(lines) < 30:
            print(ln.replace(str(OUT), ""))
    print(len(todo), "weapons,", len(lines), "models", r.stderr.strip())
    return r.returncode


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--list"]:
        for n, (k, s) in recipes().items():
            print(n[9:], k, s)
        sys.exit()
    if not args or "paint" in args:
        paint()
        args = [a for a in args if a != "paint"]
        if not args and len(sys.argv) > 1:
            sys.exit()
    sys.exit(main(args))
