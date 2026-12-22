"""Battle arenas are never too dark to read (user 2026-12-21: "battle arenas should never be that dark").

The cave / night / Shadowlands presets (gen_render.py) are shared by dungeon maps, where the gloom is wanted, and by
battle arenas, where it hid the foes. Each gets a brighter battle twin, "<preset>_battle": the same light colour and
haze colour, but a stronger key, more fill, thinner haze and a longer exposure (lower ev100). An arena keeps its mood;
the dungeon maps keep their own preset. BRIGHTER lists arenas whose near-black floor needs more than the twin gives.

Runs from gen_render.py after its presets are written. To patch the built files alone (safe to repeat):
python -E tools/arena_light.py [--check]          then measure with tools/arena_brightness.py"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project"))

TWINS = {
    "rt_hd2d_cave": dict(power=1130, iblspec=110, ibldiff=645, fog=0.014, ev100=8.85),       # (as rt_hd2d_snake_den)
    "rt_hd2d_night": dict(power=900, iblspec=140, ibldiff=640, fog=0.012, ev100=8.95),
    "rt_hd2d_shadow": dict(power=1250, iblspec=130, ibldiff=640, fog=0.014, ev100=9.1),
}
BRIGHTER = {"M815": 7.9}                                 # arena -> ev100 of its own (lower = brighter)


def twin(base, rid, name, spec, ev100=None):
    r = copy.deepcopy(base)
    r["id"] = rid
    r["name"] = {"en": name, "ja": name}
    r["envlights"][0]["power"] = spec["power"]
    r["ibl"]["iblspec"], r["ibl"]["ibldiff"] = spec["iblspec"], spec["ibldiff"]
    r["fog"]["density"] = spec["fog"]
    r["exposure"]["ev100"] = spec["ev100"] if ev100 is None else ev100
    return r


def apply(rs, m):
    """Adds the battle presets to the renderset table rs and points the arenas of the map table m at them."""
    by = {r["id"]: r for r in rs["rendersets"]}
    source = {k + "_battle": k for k in TWINS}
    source.update({"rt_arena_" + a.lower(): None for a in BRIGHTER})
    used = {g["mapid"] for x in m.values() if isinstance(x, dict) for g in x.get("encount") or []}
    new, moved = {}, {}
    for a in sorted(used):
        x = m.get(a)
        if not isinstance(x, dict) or not "M794" <= a <= "M899":              # (fights staged on a field map keep its light)
            continue
        cur = x.get("rsetid")
        own = "rt_arena_" + a.lower()
        base = cur if cur in TWINS else source.get(cur) if cur != own else by[own].get("rt_base", "rt_hd2d_cave")
        if base not in TWINS:
            continue
        if a in BRIGHTER:
            rid = own
            new[rid] = twin(by[base], rid, "%s battle arena (Rokugan)" % a, TWINS[base], BRIGHTER[a])
            new[rid]["rt_base"] = base
        else:
            rid = base + "_battle"
            new[rid] = twin(by[base], rid, by[base]["name"]["en"].replace(" (", " Battle (", 1), TWINS[base])
        if cur != rid:
            moved[a] = (cur, rid)
            x["rsetid"] = rid
    rows = [r for r in rs["rendersets"] if r["id"] not in new]
    rs["rendersets"] = rows + [new[k] for k in sorted(new)]
    return moved


def main():
    rp, mp = os.path.join(PROJECT, "resource", "renderset.json"), os.path.join(PROJECT, "data", "map.json")
    rraw, mraw = (open(p, encoding="utf-8", newline="").read() for p in (rp, mp))
    rs, m = json.loads(rraw), json.loads(mraw)

    def rdump(d):
        return json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n"

    def mdump(d):
        return json.dumps(d, ensure_ascii=False, indent=2)
    if rdump(rs) != rraw or mdump(m) != mraw:
        sys.exit("renderset.json / map.json are not in the built format: run gen_render.py instead")
    moved = apply(rs, m)
    print("arena light: %d arenas moved %s" % (len(moved), moved))
    if "--check" in sys.argv:
        return
    for p, old, new in ((rp, rraw, rdump(rs)), (mp, mraw, mdump(m))):
        if new != old:
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(new)


if __name__ == "__main__":
    main()
