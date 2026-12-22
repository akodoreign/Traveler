"""Foe variants: the higher-level clones of a foe look different from the original (user 2026-12-19: "diffrentiate
higher level critters by changing their color or using a resize"; "just using x,y,z scaling ... maybe some recolors").

The levelling ladders (tools/ladders.py) re-level a chapter's foes as clones (E619+) that used the base foe's look
unchanged. Each clone gets a tier from how far it sits above its base foe, and the tier picks a size, a build (x/y/z
proportions) and a colour. No new art. Human foes only grow a little and darken: a hue shift would turn their skin.
RokuganFoeLook.sk applies the fields rt_scale / rt_hsv when the battle body is made.

gen_data.py calls apply() before it saves enemy.json. To patch the built enemy.json alone:
python -E tools/foe_looks.py [--check]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project"))
ENEMY = os.path.join(PROJECT, "data", "enemy.json")

GROW = (1.10, 1.22, 1.36)                                # overall size by tier: veteran, elder, dread
GROW_HUMAN = (1.03, 1.06, 1.10)
HSV_HUMAN = ((0, 10, -10), (0, 18, -20), (0, 25, -30))

# model -> (build [x, y, z] at full strength, hue shift by tier). z is the body's length, nose to tail.
BUILD = {
    "EP102": ((1.20, 1.00, 1.05), (-40, 150, 95)),       # Cave Beetle: broad
    "EP103": ((1.05, 1.00, 1.30), (40, -60, 160)),       # Mamushi Viper: long
    "EP104": ((1.25, 0.95, 1.05), (-30, 170, 80)),       # Tide Crab: wide
    "EP106": ((1.12, 0.95, 1.10), (-35, 60, 130)),       # Goblin: squat
    "EP110": ((1.12, 1.02, 1.10), (-30, 60, 140)),       # Goblin Warmonger
    "EP111": ((1.15, 1.00, 1.00), (40, -70, 150)),       # Cave Bat Swarm
    "EP112": ((0.92, 1.12, 0.92), (30, 70, -60)),        # Yurei, Frost Spirit: tall and thin
    "EP160": ((0.92, 1.12, 0.95), (35, 90, -45)),        # Gaki: gaunt
    "EP161": ((1.20, 0.95, 1.15), (-40, 90, 180)),       # Tsuchigumo: sprawling
    "EP163": ((1.10, 1.10, 1.10), (35, 90, 180)),        # Blood Leech: bloated
    "EP164": ((1.05, 1.00, 1.30), (45, -70, 160)),       # Paddy Python: long
    "EP165": ((1.05, 1.05, 1.15), (-25, -50, 170)),      # Giant Hornet
    "EP166": ((1.12, 1.04, 1.08), (25, 180, -30)),       # Snow Bear: broad
    "EP167": ((1.00, 1.10, 1.00), (40, 120, -60)),       # Tengu Crow-Warrior: tall
    "EP168": ((1.05, 1.14, 1.05), (20, -30, 180)),       # Fire Elemental: a taller flame
    "EP169": ((0.95, 1.10, 0.95), (40, 90, -60)),        # Ash Ghoul
    "EP170": ((1.02, 1.00, 1.15), (30, 100, -60)),       # Wolf-Spirit: long
    "EP171": ((1.10, 1.00, 1.05), (40, 120, -60)),       # Pigeon Swarm
    "EP175": ((1.02, 1.00, 1.30), (40, 90, -60)),        # Shadow-Snake: long
    "EP437": ((1.15, 1.00, 1.05), (40, 180, -60)),       # Carrion Crow: wide wings
    "EP438": ((1.05, 1.10, 1.05), (45, 120, -90)),       # Will-o'-wisp, Kansen Wisp
    "EP439": ((1.15, 1.02, 1.10), (-20, 25, 180)),       # Wild Boar: heavy
    "EP440": ((1.02, 1.02, 1.12), (20, 180, -30)),       # Wolves: long
    "EP441": ((1.05, 1.00, 1.25), (40, 100, -70)),       # Sea Serpent Eel: long
    "EP442": ((1.10, 1.10, 1.05), (30, 90, -60)),        # Umibozu Shade
    "EP443": ((1.00, 1.12, 1.00), (40, 120, -60)),       # Paper-spirit: tall
    "EP444": ((1.15, 0.98, 1.15), (60, 140, -60)),       # Ink-pot Spirit: round
    "EP445": ((1.05, 1.12, 1.05), (40, 120, -60)),       # Lantern Spirit
    "EP446": ((0.95, 1.14, 0.95), (40, 100, -60)),       # Fear Shade: looming
    "EP449": ((0.98, 1.08, 0.98), (40, 120, -60)),       # Fever Spirit
    "EP459": ((1.12, 0.98, 1.08), (-35, 50, 130)),       # Kappa: stocky
}
OTHER = ((1.0, 1.0, 1.0), (30, 90, 180))


def tier(base_lv, lv):
    """0 veteran (up to 5 levels above the base foe), 1 elder (6-10), 2 dread (11 or more)."""
    up = lv - base_lv
    return 0 if up <= 5 else 1 if up <= 10 else 2


def look(model, human, t):
    """-> (rt_scale, rt_hsv) for a model at tier t."""
    if human:
        g = GROW_HUMAN[t]
        return [round(g * (1 + 0.02 * t), 3), g, round(g * (1 + 0.02 * t), 3)], list(HSV_HUMAN[t])
    build, hues = BUILD.get(model, OTHER)
    k = (0.5, 0.8, 1.0)[t]                               # the build shows more with each tier
    return ([round(GROW[t] * (1 + (b - 1) * k), 3) for b in build], [hues[t], (8, 15, 20)[t], (0, -8, -16)[t]])


def apply(e):
    """Sets rt_scale / rt_hsv on every ladder clone in the enemy table e. Returns how many."""
    lad = json.load(open(os.path.join(HERE, "_ladder_foes.json"), encoding="utf-8"))
    spec = json.load(open(os.path.join(PROJECT, "resource", "native_foe", "index.json"), encoding="utf-8"))
    n = 0
    for nid, (base, lv) in sorted(lad.items()):
        x, b = e.get(nid), e.get(base)
        if not isinstance(x, dict) or not isinstance(b, dict) or x.get("mdlid") not in spec:
            continue
        x["rt_scale"], x["rt_hsv"] = look(x["mdlid"], bool(spec[x["mdlid"]].get("human")), tier(b["LV"], lv))
        n += 1
    return n


def main():
    raw = open(ENEMY, encoding="utf-8", newline="").read()
    e = json.loads(raw)

    def dump(d):
        return json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    if dump(e) != raw:
        sys.exit("enemy.json is not in the built compact format: run gen_data.py instead")
    n = apply(e)
    out = dump(e)
    print("foe looks: %d clones%s" % (n, "" if out != raw else " (already up to date)"))
    if "--check" not in sys.argv and out != raw:
        with open(ENEMY, "w", encoding="utf-8", newline="") as f:
            f.write(out)


if __name__ == "__main__":
    main()
