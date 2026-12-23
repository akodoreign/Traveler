"""The shifting waste after Shiro Hiruma: random foes for levels 76-96 (user 2026-12-19: "feel free to invent new
encounters"; "calibrate for level 80 and 99"). Before this nothing stood between the castle (Lv 72) and the Orochi (Lv 99).

Once the castle is cleared (G1218) the six maps of the waste (gen_maps MAZE) get deeper as you go: Lv 76, 80, 84, 88,
92, 96. The old groups there (Lv 62-67) switch off. The foes are the deep Shadowlands' own, grown: stats scaled from
the base foe by the level curve, then _foe_tuning.json has the last word; their size, build and colour are set here
(RokuganFoeLook.sk), and most carry a second ability (tools/foe_abilities.py has the new ones).

gen_data.py calls add(), gen_maps.py calls encounters(). To patch the built files alone:
python -E tools/deep_foes.py [--check]"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "data"))
DONE = "G1218"                                            # post-game: Shiro Hiruma cleared

# id: (base, name, level, ((skill, chance), ...), size x/y/z, colour (hue shift, saturation, value), description)
FOES = {
    "E961": ("E591", "Ash-Skin Goblin", 76, (("S166", 25), ("S664", 25)), (1.30, 1.12, 1.25), (-70, -45, 14),
             "It has eaten nothing but ash since the wall fell, and it has grown on it."),
    "E962": ("E593", "Crimson Onikage", 77, (("S153", 30), ("S694", 20)), (1.12, 1.14, 1.25), (0, 45, 0),
             "A demon horse, wet red from the hooves up. It isn't paint."),
    "E963": ("E595", "Drowned Kansen", 80, (("S180", 30), ("S677", 25)), (1.45, 1.60, 1.45), (170, 25, 10),
             "The spirit of a river that drowned a whole patrol, and liked it."),
    "E964": ("E592", "Quarry Ogre", 81, (("S676", 25), ("S671", 30)), (1.32, 1.18, 1.25), (150, 10, 6),
             "It wears the blocks it was chained to. It kept the chain, too."),
    "E965": ("E594", "Captain of the Dead", 84, (("S659", 30), ("S691", 25)), (1.10, 1.12, 1.10), (0, 20, -14),
             "He still calls the roll every night. Every night, more of them answer."),
    "E966": ("E057", "Grave-Fat Zombie", 84, (("S680", 30), ("S674", 25)), (1.50, 1.12, 1.40), (70, 25, 0),
             "Whatever it was in life, it has been well fed since."),
    "E967": ("E053", "Maho Matriarch", 88, (("S682", 30), ("S535", 25)), (1.14, 1.22, 1.14), (-70, 30, -4),
             "Nine daughters, nine bargains. She is on very good terms with something."),
    "E968": ("E054", "Tsuno Warcaller", 88, (("S683", 35), ("S654", 20)), (1.16, 1.20, 1.16), (140, 25, 4),
             "It carries a horn made from an ancestor, and it blows it as if it hated him."),
    "E969": ("E598", "Stone-Back Troll", 92, (("S684", 15), ("S137", 25), ("S678", 15)), (1.36, 1.20, 1.36), (95, -10, -6),
             "It slept so long that a hill grew on it. Then somebody walked on the hill."),
    "E970": ("E596", "Oni of the Black River", 92, (("S509", 25), ("S692", 25)), (1.30, 1.32, 1.30), (190, 30, -8),
             "It stands where the river should be."),
    "E971": ("E055", "Shadow of Nine Faces", 95, (("S681", 25), ("S693", 25)), (1.20, 1.45, 1.20), (-60, 40, 0),
             "It has worn better people than you."),
    "E972": ("E056", "Regiment of the Lost", 96, (("S685", 35), ("S691", 15)), (1.38, 1.22, 1.38), (-35, 30, 0),
             "Every banner that never came home, on one pair of shoulders."),
    "E973": ("E599", "The Orochi's Firstborn", 96, (("S686", 30), ("S669", 25)), (1.55, 1.55, 1.75), (-85, 45, 14),
             "The eldest, gold where its mother is green. It is waiting for her to die."),
}

# map: its groups (name, foes, rate)
GROUPS = {                                    # (2026-12-22: three foes, four with small ones: eight travelers stand opposite)
    "M459": [("Waste: ash-skin goblins", ["E961", "E961", "E961", "E961"], 40), ("Waste: crimson onikage", ["E962", "E962", "E962"], 35),
             ("Waste: a red rider's pack", ["E962", "E961", "E961", "E962"], 25)],
    "M465": [("Waste: drowned kansen", ["E963", "E963", "E963", "E963"], 35), ("Waste: quarry ogres", ["E964", "E964"], 35),
             ("Waste: the ogre and its herd", ["E964", "E961", "E961", "E961"], 30)],
    "M466": [("Waste: the captain's roll call", ["E965", "E966", "E966"], 40), ("Waste: grave-fat zombies", ["E966", "E966", "E966"], 35),
             ("Waste: two captains", ["E965", "E965", "E966"], 25)],
    "M467": [("Waste: a maho matriarch", ["E967", "E966", "E966"], 35), ("Waste: tsuno warcallers", ["E968", "E968", "E968"], 40),
             ("Waste: the matriarch's guest", ["E967", "E968", "E966"], 25)],
    "M468": [("Waste: a hill that woke up", ["E969", "E963", "E963"], 40), ("Waste: the black river", ["E970", "E963", "E963"], 35),
             ("Waste: the river and the horn", ["E970", "E968", "E968"], 25)],
    "M469": [("Waste: nine faces", ["E971", "E971", "E971"], 35), ("Waste: the lost regiment", ["E972", "E965", "E965"], 35),
             ("Waste: the Orochi's firstborn", ["E973", "E971"], 30)],
}


def need(lv):
    """EXP to reach a level (player.json expcurv [50, 40]; gen_data rebalance_random_foes)."""
    m, n, v = 50.0, 0.5 + 40 / 150.0, 0.0
    for _ in range(lv - 1):
        v += m
        m *= 1 + n
        n *= 0.91
    return v


def add(e, foe_stats):
    """Writes the foes into the enemy table e, scaled from their base foes by the level curve."""
    for fid, (base, name, lv, skills, size, hsv, desc) in FOES.items():
        b = e[base]
        f0, f1 = foe_stats(b["LV"]), foe_stats(lv)
        x = copy.deepcopy(b)
        x.update({"name": name, "LV": lv, "desc": desc, "rt_scale": list(size), "rt_hsv": list(hsv)})
        for k in ("MAXHP", "PATK", "PDEF", "MDEF", "AGI"):
            x[k] = max(1, int(round(b[k] * f1[k] / f0[k])))
        x["exp"] = int(round((need(lv + 1) - need(lv)) / (10 * 1.9)))              # (ten fights a level)
        x["money"] = int(round(b["money"] * lv / b["LV"]))
        plain = next(q for a in b["ai"] for q in a["cmds"] if not q["skillid"])
        x["ai"][0]["cmds"] = [dict(plain, rate=100 - sum(r for _, r in skills))]
        x["ai"][0]["cmds"] += [dict(plain, skillid=s, rate=r) for s, r in skills]
        e[fid] = x


def encounters(enc):
    """gen_maps ENCOUNTERS: the old groups of the waste end with the castle, the new ones start."""
    for mid, rows in GROUPS.items():
        bm, old = enc[mid]
        old = [(r[0], r[1], r[2], dict(r[3] if len(r) > 3 else {}, rt_ifnot=DONE)) for r in old]
        enc[mid] = (bm, old + [(n, list(f), rate, {"rt_if": DONE}) for n, f, rate in rows])


PLACES = [(-0.9, 1.5), (-1.6, -1.9), (0.5, -0.3), (-2.4, 0.25)]                # where gen_maps stands a group's foes


def patch_maps(m):
    for mid, rows in GROUPS.items():
        enc = m[mid]["encount"]
        keep = [g for g in enc if g.get("rt_if") != DONE]
        for g in keep:
            g["rt_ifnot"] = DONE
        gid = max(g["gid"] for g in keep)
        for i, (name, foes, rate) in enumerate(rows):
            g = copy.deepcopy(keep[0])
            g.pop("rt_ifnot")
            g.update({"gid": gid + 1 + i, "name": name, "rate": rate, "rt_if": DONE,
                      "enemies": [{"id": f, "x": p[0], "z": p[1]} for f, p in zip(foes, PLACES)]})
            keep.append(g)
        m[mid]["encount"] = keep


def main():
    sys.path.insert(0, HERE)
    import foe_abilities
    import foe_tuning
    from gen_data import foe_stats

    def load(name):
        raw = open(os.path.join(DATA, name + ".json"), encoding="utf-8", newline="").read()
        return raw, json.loads(raw)
    fmt = {"enemy": dict(separators=(",", ":")), "skill": dict(separators=(",", ":")), "map": dict(indent=2),
           "gvar": dict(indent=2)}

    def dump(name, d):
        return json.dumps(d, ensure_ascii=False, **fmt[name])
    raw, d = {}, {}
    for n in fmt:
        raw[n], d[n] = load(n)
        assert dump(n, d[n]) == raw[n], n + ".json is not in the format this tool writes"
    e, g = d["enemy"], d["gvar"]
    species = {x["name"]: x["rt_species"] for x in e.values() if isinstance(x, dict) and x.get("rt_species")}
    foe_abilities.add_skills(d["skill"])
    d["skill"] = {k: dict(sorted(v.items())) if k in foe_abilities.SKILLS else v for k, v in sorted(d["skill"].items())}
    add(e, foe_stats)
    for fid in FOES:                                      # its weakness-memory variable (gen_data gives one a name)
        name = e[fid]["name"]
        if name not in species:
            species[name] = "G%d" % (max(int(k[1:]) for k in g if k[1:].isdigit() and 2000 <= int(k[1:]) < 3000) + 1)
            g[species[name]] = {"defval": 0, "name": "weakness memory: %s (revealed weakness bits)" % name, "type": 2}
        e[fid] = dict(sorted(dict(e[fid], rt_species=species[name]).items()))
    foe_tuning.apply(e)
    d["enemy"] = dict(sorted(e.items()))
    patch_maps(d["map"])
    out = {n: dump(n, d[n]) for n in fmt}
    changed = [n for n in fmt if out[n] != raw[n]]
    print("the waste, Lv 76-96: %d foes; %s" % (len(FOES), "changed: " + " ".join(changed) if changed else "up to date"))
    if "--check" in sys.argv:
        sys.exit(1 if changed else 0)
    for n in changed:
        with open(os.path.join(DATA, n + ".json"), "w", encoding="utf-8", newline="") as f:
            f.write(out[n])


if __name__ == "__main__":
    main()
