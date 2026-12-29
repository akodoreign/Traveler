"""Which maps live with the clock, which keep an hour of their own, and which lines of the story name an hour.
Writes plugin/rokugan/RokuganDayNightData.sk (read by RokuganDayNight.sk).   --list prints the table of fixed times.

  DN_IN      rooms, caves, the Shadowlands and other places with a light of their own: the clock runs, the light stays
  DN_FIXED   maps that are always at one hour of the story: their light stays, the clock stands at that hour, and it runs
             on from there when the party leaves
  DN_AT      maps with the plain daylight whose name says an hour: they stand at that hour, in the hour's light
  DN_SCENES  a line of narration that names an hour (its first 60 characters) -> the hour the world turns to
  DN_ARENAS  battle maps that take the light of the hour ("day" / "dusk" = how they are lit without it)
  DN_WATER   maps with water near the paths (fireflies)          DN_SNOW   winter maps (none)
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = HERE.parent / "_tools/rpgcobo-tool/project"
OUT = P / "plugin/rokugan/RokuganDayNightData.sk"

# (maps whose light belongs to the story; the hour is what their name, their scenes and their light say)
FIXED = {"M099": 22, "M100": 23, "M105": 22.5, "M152": 22, "M158": 23, "M203": 22, "M204": 22, "M214": 22, "M224": 23, "M240": 22,
         "M260": 22, "M268": 21, "M274": 22, "M275": 23, "M286": 22, "M319": 18, "M320": 18, "M355": 22, "M378": 18.3, "M412": 22, "M421": 22,
         "M423": 23, "M440": 23, "M441": 0, "M442": 4.8, "M443": 6.3, "M451": 22, "M453": 23, "M456": 23, "M464": 22}
AT = {"M215": 5.9}
# places with a light and a mood of their own, without an hour
STILL = {"M184", "M461", "M301", "M310", "M311", "M312", "M321", "M414"}
# battle maps of a story hour, or of a place without a sky
ARENA_KEEP = {"M804", "M805", "M806", "M807", "M808", "M817", "M842", "M845", "M851", "M852", "M871", "M873", "M874"}

HOURS = [(r"Night is coming\b", 19), (r"(It is |At |By )?[Mm]idnight\b", 0), (r"Before dawn\b", 4.7), (r"(Grey |By |At )?[Dd]awn\b|First light\b|Sunrise\b", 6), (r"(The next |By |In the |Next )?[Mm]orning\b|(The )?[Nn]ext day\b", 8.3),
         (r"(By )?[Nn]oon\b", 12), (r"(An |That )?[Aa]fternoon\b", 15), (r"(By )?[Dd]usk\b|Sunset\b", 18.2), (r"(That )?[Ee]vening\b", 19), (r"(That |The |The second )?[Nn]ight\b", 22), (r"Tonight:", 19), (r"A blue star\b", 22)]
SKIP = re.compile(r"^(Night in the siege|That evening Kumpei|The night before|\(|The morning star|Before Shizue|After )")

INFO = {}


def tables():
    maps = json.loads((P / "data/map.json").read_text("utf-8"))
    maps.pop("_meta", None)
    s = (P / "plugin/rokugan/RokuganMarkerData.sk").read_text("utf-8")
    i = s.index("MK_INTERIORS")
    rooms = set(re.findall(r"M\d+", s[i:s.index("}", i)]))
    b = (HERE / "build_borders.py").read_text("utf-8")
    pick = lambda n: eval(re.search(r"^%s = (.*)$" % n, b, re.M).group(1), {"set": set, "range": range})
    caves, shadow, winter = pick("CAVES"), pick("SHADOW"), pick("WINTER")
    env = {}
    try:
        sys.path.insert(0, str(HERE))
        import human_fit as hf
        env = json.loads(hf.read("resource/native_environment/index.json"))
        env = env.get("maps", env)
    except Exception as e:
        print("no environment index:", e)
    inside, water, snow, arenas = [], [], [], {}
    preset = lambda k: (env.get(k) or {}).get("renderPreset") or maps[k].get("rsetid") or ""
    for k, m in sorted(maps.items()):
        n = int(k[1:])
        rs = preset(k)
        if k[:2] == "M8" or 793 <= n <= 799:
            if k in ARENA_KEEP or re.search("cave|hall|night|moon|m815|sunset|snake|oracle", rs):
                continue
            arenas[k] = "dusk" if "dusk" in rs else "day"
            continue
        if n < 97 or 980 <= n <= 985 or n == 995 or k in rooms or n in caves | shadow or k in STILL or re.search("cave|shadow", rs) or n in (185, 186, 364, 436, 462, 463):
            inside.append(k)
            continue
        if n in winter or "snow" in rs:
            snow.append(k)
        elif (env.get(k) or {}).get("water") or re.search(r"river|marsh|coast|garden|harbou?r|port\b|ferry|canal|paddy|mill|pond|forest|mori|lantern", m["name"], re.I):
            water.append(k)
    inside = [k for k in inside if k not in FIXED and k not in AT]
    scenes, where = {}, {}

    def walk(o, k):
        if isinstance(o, dict):
            t = o.get("text")
            if o.get("cmd") == "cmd_showmsg" and isinstance(t, str) and not o.get("name") and not SKIP.match(t):
                for r, h in HOURS:
                    if re.match(r, t):
                        if len(t) < 9 or re.match(r"[^.]{0,40}\.|[^.]{0,60}(,| falls| the| an| a| Mitsue| Shizue| Kumpei| two)", t):
                            scenes[t[:60]] = h
                            where.setdefault(t[:60], []).append(k)
                        break
            for v in o.values():
                walk(v, k)
        elif isinstance(o, list):
            for v in o:
                walk(v, k)
    for k, m in sorted(maps.items()):
        walk(m["event"], k)
    INFO.update(maps=maps, where=where)
    return inside, water, snow, arenas, scenes


def q(s):
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"')


def rows(items, per=16):
    items = list(items)
    return ",\n".join("\t" + ", ".join(items[i:i + per]) for i in range(0, len(items), per))


def main():
    inside, water, snow, arenas, scenes = tables()
    L = ["//\tmade by tools/daynight_maps.py: what the clock touches and what it leaves alone (RokuganDayNight.sk)"]
    flag = lambda n, a: L.append("::Rokugan.%s <- {\n%s\n};" % (n, rows("%s = 1" % k for k in a)))
    flag("DN_IN", inside)
    L.append("::Rokugan.DN_FIXED <- {\n%s\n};" % rows("%s = %.1f" % x for x in sorted(FIXED.items())))
    L.append("::Rokugan.DN_AT <- {\n%s\n};" % rows("%s = %.1f" % x for x in sorted(AT.items())))
    flag("DN_WATER", water)
    flag("DN_SNOW", snow)
    L.append("::Rokugan.DN_ARENAS <- {\n%s\n};" % rows('%s = "%s"' % x for x in sorted(arenas.items())))
    L.append("::Rokugan.DN_SCENES <- {\n%s\n};" % ",\n".join("\t[%s] = %.1f" % (q(k), v) for k, v in sorted(scenes.items())))
    OUT.write_text("\n".join(L) + "\n", "utf-8", newline="\n")
    live = [k for k in INFO["maps"] if k not in inside and k not in FIXED and k not in AT and k[:2] != "M8"]
    print("%d live, %d with their own light, %d at a fixed hour, %d arenas, %d lines that name an hour" % (len(live), len(inside), len(FIXED) + len(AT), len(arenas), len(scenes)))
    if "--list" in sys.argv:
        for k, h in sorted({**FIXED, **AT}.items()):
            print("%s  %04.1f  %s" % (k, h, INFO["maps"][k]["name"]))
        for t, h in sorted(scenes.items(), key=lambda x: INFO["where"][x[0]]):
            print("%s  %04.1f  %s" % (",".join(sorted(set(INFO["where"][t]))), h, t))


if __name__ == "__main__":
    main()
