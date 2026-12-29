"""Opens closed houses in the towns (user 2026-12-24: "there are also plenty of houses you can use that are unoccupied.
feel free to open them up").

    venv/Scripts/python -X utf8 -E tools/town_houses.py            all of it (safe to run again: nothing changes twice)
    ... tools/town_houses.py --check                               only says what it would do

A closed door (row in native_environment/index.json with event null) gets a portal and a small home behind it. The home is
the room of an inn of the same clan (its blocks and its walls, borrowed under a new map number) with furniture of its own
(resource/town, tools/town_forge.py), people who are in at the hours people are in, and things to look at.
Writes: data/map.json (the portal, the new map), data/mapdata/<home>.bw, native_environment/rows/<home>.json,
native_environment/index.json (that door only), plugin/rokugan/townlife/<home>.json, plugin/rokugan/RokuganTownHouses.sk.
Which door leads where is kept in townlife/houses.json, so a second run (or a rebuilt index.json) gives the same homes.
Afterwards: tools/town_life.py (the towns: the new doors have to stay free).
"""
import json
import math
import random
import re
import shutil
import sys
import zlib
from pathlib import Path

import numpy as np

import atomic_io
import town_life as L
import town_life_words as T

HERE = Path(__file__).resolve().parent
PRJ, PLUG, OUT = L.PRJ, L.PLUG, L.OUT
PI = math.pi
CHECK = "--check" in sys.argv
#   doors with a person, a shrine, a chest or a scene of the story in front belong to those and stay shut; the rest of these towns opens
WHERE = L.TOWNS + ["M101", "M374"]
FREE = [f"M{n}" for n in (*range(654, 700), *range(723, 750), *range(761, 793))]
INNS = "M900 M902 M905 M909 M912 M917 M921 M924 M928 M932 M935 M938 M940 M945 M948 M953 M955 M958 M962 M967 M975 M979".split()
SAFE_M = [1, 2, 3, 4, 6, 7, 11, 13, 14, 17, 19, 20, 21, 22]                     # words anybody of the house can say
U = .0140625


def th(name, u=0, v=0, size=1.0, solid=None, turn=0.0, y=0.0):
    return (name, u, v, size, solid, turn, y)


def groups(rng, c):
    """what stands together: things (to the left, in front, size, half width and depth of what blocks), seats, what one sees there"""
    z = lambda: "zabuton_" + rng.choice(["blue", "red", "green", "gold", "violet"])  # noqa: E731
    fu = "futon_" + rng.choice(["blue", "red", "green"])
    return {
        "scroll": dict(at="back", things=[th("tokonoma_" + rng.choice(["blue", "red", "green"]), size=1.5, solid=(.68, .22))], see="scroll", half=(.75, .3)),
        "altar": dict(at="wall", things=[th("altar", size=1.35, solid=(.58, .22)), th(z(), 0, .62)], see="altar", half=(.65, .3)),
        "chest": dict(at="wall", things=[th(rng.choice(["tansu", "tansu", "tansu_dark"]), size=1.45, solid=(.46, .23))], see="chest", half=(.5, .3)),
        "shelf": dict(at="wall", things=[th(rng.choice(["crockery", "crockery_b"]), size=1.5, solid=(.54, .18))], see="shelf", half=(.6, .3)),
        "screen": dict(at="wall", things=[th("byobu_" + rng.choice(["gold", "waves"]), 0, .1, 1.3, (.85, .1)), th("futon_rolled", -.3, -.28, 1.1)], see="screen", half=(.95, .45)),
        "loom": dict(at="wall", things=[th(rng.choice(["loom", "loom_red"]), 0, .2, 1.35, (.38, .62)), th(z(), 1.0, .35)], see="loom", half=(.5, .75), seats=[(1.0, .35, -.5)]),
        "desk": dict(at="wall", things=[th("desk", 0, .1, 1.35, (.40, .18)), th(z(), 0, .74)], see="desk", half=(.5, .3), seats=[(0, .74, PI)]),
        "hearth": dict(at="floor", things=[th("irori", size=1.3, solid=(.46, .46))] + [th(z(), a, b) for a, b in ((-.92, 0), (.92, 0), (0, .92))], see="hearth", half=(1.15, 1.1),
                       seats=[(-.92, 0, PI / 2), (.92, 0, -PI / 2), (0, .92, PI)]),
        "table": dict(at="floor", things=[th(rng.choice(["lowtable", "lowtable_dark"]), size=1.3, solid=(.44, .28))] + [th(z(), a, b) for a, b in ((-.82, 0), (.82, 0), (-.28, -.62), (.30, -.62))], see="table",
                      half=(1.05, .85), seats=[(-.82, 0, PI / 2), (.82, 0, -PI / 2), (.30, -.62, 0)]),
        "bed": dict(at="floor", things=[th(fu, size=1.3, solid=None), th("andon", .62, .45, 1.25, (.13, .13))], see="bed", half=(.75, .85)),
        "lamp": dict(at="floor", things=[th("andon", size=1.3, solid=(.13, .13))], see=None, half=(.2, .2)),
        "toys": dict(at="floor", things=[th("toys", size=1.2, solid=None)], see="toys", half=(.35, .3), stand=[(-.55, .1, PI / 2)]),
        "kitchen": dict(at="wall", things=[th("kamado", 0, 0, 1, (.28, .28)), th("jars", -.95, -.05, 1, (.35, .2)), th("firewood", .72, -.02, .9, (.18, .3))], see=None, half=(1.25, .35), stand=[(0, .68, PI)]),
        "nets": dict(at="wall", things=[th("rack_fish", 0, 0, 1, (.55, .12))], see=None, half=(.65, .2)),
        "stores": dict(at="wall", things=[th("bales", 0, 0, 1, (.3, .3)), th("crates_greens", .95, 0, 1, (.4, .2))], see=None, half=(1.2, .35)),
        "flowers": dict(at="wall", things=[th(rng.choice(["pot_chrysanthemum", "pot_camellia", "pot_iris", "pot_maple"]), size=1.1, solid=(.14, .14))], see=None, half=(.2, .2)),
    }


HOMES = {                                                                   # the first ones matter most: they get the best places
    "granny": ["scroll", "hearth", "altar", "toys", "chest", "screen", "flowers", "lamp"],
    "weaver": ["scroll", "loom", "table", "chest", "shelf", "lamp", "flowers"],
    "family": ["kitchen", "table", "toys", "scroll", "shelf", "bed", "chest", "flowers"],
    "clerk": ["scroll", "desk", "hearth", "screen", "chest", "lamp", "flowers"],
    "fisher": ["nets", "hearth", "stores", "altar", "shelf", "lamp"],
    "friends": ["scroll", "hearth", "screen", "shelf", "table", "flowers", "lamp"],
}


class Room:
    def __init__(self, mid, tpl, entry, row, blocks, region):
        e = {k: v for k, v in entry.items() if k != "event"}
        e["event"] = {"#1#": entry["event"]["#1#"]}
        self.t = t = L.Town(mid, {mid: e}, {mid: row}, {mid: blocks[tpl]}, region, ())
        self.door = (entry["event"]["#1#"]["pos"][0] + .5, entry["event"]["#1#"]["pos"][2] + .5)
        t.zone[:] = False
        t.free0 &= t.top == 2                                               # (not on the mats laid higher)
        t.refresh()
        t.reach = (t.flood() == t.flood()[int(self.door[1]) + 2, int(self.door[0])]).astype(int)
        t.ways[:] = False
        t.fills = np.zeros_like(t.free0)
        t.zone |= t.rect(self.door[0] - 2, self.door[1] - 2, self.door[0] + 2, self.door[1] + 4)
        jj, ii = np.nonzero(t.free0)
        self.x0, self.x1, self.z0, self.z1 = ii.min(), ii.max() + 1, jj.min(), jj.max() + 1
        self.kept = np.zeros_like(t.free0)                                  # seats and what lies flat: no thing on top of it
        self.props, self.seen, self.seats, self.stands = [], [], [], []
        ch, _, _ = L.W.model("mini_room_" + tpl.lower())                    # the chests along the walls that belong to the room's own model
        v = ch[0][(ch[0][:, 1] > 1.08) & (ch[0][:, 1] < 1.72)]
        for x, z in v[:, [0, 2]] * 2:
            i, j = int(x), int(z - .001)
            if 0 <= j < t.d and 0 <= i < t.w and j > self.z0 + 4:
                self.kept[max(0, j - 1):j + 1, max(0, i - 0):i + 1] = True

    def spots(self, at, half):
        w, d = half[0] * 2, half[1] * 2                                     # cells
        m = lambda a, b, s=.5: np.arange(a, b + .01, s)                     # noqa: E731
        back = [(x, self.z1 - .15 - d, PI) for x in m(self.x0 + w + .2, self.x1 - w - .2)]
        side = [(self.x0 + .15 + d, z, PI / 2) for z in m(self.z0 + 3 + w, self.z1 - 1.5 - w)] + [(self.x1 - .15 - d, z, -PI / 2) for z in m(self.z0 + 3 + w, self.z1 - 1.5 - w)]
        if at == "back":
            c = (self.x0 + self.x1) / 2
            return sorted(back, key=lambda s: abs(s[0] - c))
        if at == "wall":
            return side + back
        return [(x, z, PI) for x in m(self.x0 + w + 1, self.x1 - w - 1) for z in m(self.z0 + 3 + d, self.z1 - 3 - d)]

    def put(self, name, g, rng):
        t = self.t
        spots = self.spots(g["at"], g["half"])
        if g["at"] != "back":
            rng.shuffle(spots)
        for x, z, h in spots:
            f, r = (math.sin(h), math.cos(h)), (math.cos(h), -math.sin(h))
            at = lambda u, v: (x + (r[0] * u + f[0] * v) * 2, z + (r[1] * u + f[1] * v) * 2)  # noqa: E731
            hw, hd = g["half"]
            c = [at(a, b) for a in (-hw, hw) for b in (-hd, hd)]
            whole = t.rect(min(p[0] for p in c) + .2, min(p[1] for p in c) + .2, max(p[0] for p in c) - .2, max(p[1] for p in c) - .2)
            if (whole & (~t.free | t.zone | self.kept)).any():
                continue
            fill = np.zeros_like(t.free)
            for _, u, v, _, solid, *_ in g["things"]:
                if solid:
                    q = [at(u + a, v + b) for a in (-solid[0], solid[0]) for b in (-solid[1], solid[1])]
                    fill |= t.rect(min(p[0] for p in q) + .3, min(p[1] for p in q) + .3, max(p[0] for p in q) - .3, max(p[1] for p in q) - .3)
            places = [(*at(u, v), h + turn, True) for u, v, turn in g.get("seats", [])] + [(*at(u, v), h + turn, False) for u, v, turn in g.get("stand", [])]
            front = at(0, g["half"][1] + .45)
            if any(not t.free[int(p[1]), int(p[0])] or self.kept[int(p[1]), int(p[0])] or t.zone[int(p[1]), int(p[0])] for p in places) or not t.free[int(front[1]), int(front[0])]:
                continue
            # everything must stay within reach from the door
            clear = L.distance(t.free & ~fill)
            lab = t.flood(1.0, clear)
            here = lab[int(self.door[1]) + 2, int(self.door[0])]
            need = places + [(*front, 0, False)] + self.seats + self.stands + [(*s[0], 0, False) for s in self.seen]
            if not here or any(not (lab[max(0, int(p[1]) - 1):int(p[1]) + 2, max(0, int(p[0]) - 1):int(p[0]) + 2] == here).any() for p in need):
                continue
            if any(fill[int(p[1]), int(p[0])] for p in need):
                continue
            t.solid |= fill
            t.fills |= fill
            t.refresh()
            self.kept |= whole
            for p in places:
                self.kept |= t.disc(p[0], p[1], .7)
            for n, u, v, size, _, turn, y in g["things"]:
                px, pz = at(u, v)
                a = (h + turn + PI) % (2 * PI) - PI
                self.props.append([L.TOWN + n, round(px * .5, 3), round(1.0 + y, 3), round(pz * .5, 3), round(a, 3), size])
            self.seats += [p for p in places if p[3]]
            self.stands += [p for p in places if not p[3]]
            if g["see"]:
                self.seen.append((front, g["see"], (x, z)))
            return True
        return False


def furnish(mid, tpl, entry, row, blocks, region, kind, rng):
    room = Room(mid, tpl, entry, row, blocks, region)
    g = groups(rng, None)
    got = [k for k in HOMES[kind] if room.put(k, g[k], rng)]
    t = room.t
    t.reach = (t.flood() == t.flood()[int(room.door[1]) + 2, int(room.door[0])]).astype(int)
    folk = []
    names = {k: rng.sample(v, len(v)) for k, v in T.NAMES.items()}
    home = rng.randrange(len(T.HOME)) if kind not in ("clerk", "fisher") else rng.choice(SAFE_M)
    room.home = home
    gift = T.GIFTS[zlib.crc32(mid.encode()) % len(T.GIFTS)] if rng.random() < .38 else None

    def spot(p):
        return dict(p=[round(p[0] * .5, 2), round(p[1] * .5, 2), round((p[2] + PI) % (2 * PI) - PI, 2)], g="t_go", **({"y": .055} if p[3] else {}))

    def person(trade, sex, pool, day, loops, words, w=None):
        """loops: name -> (place, what is done there); 'out' = not in the house"""
        if any(v[0] is None for v in loops.values()):
            return None
        d0 = room.door
        ll = [[dict(p=[round(d0[0] * .5, 2), round((d0[1] - 1.2) * .5, 2), 0.0], a=[], g="t_go")]]
        ids = {"out": 0}
        for k, (p, acts) in loops.items():
            ids[k] = len(ll)
            ll.append([dict(spot(p), a=acts)])
        dd = [[h, ids[k]] for h, k in day]
        links, seq = {}, [x[1] for x in dd]
        for a, b in zip(seq, seq[1:] + seq[:1]):
            if a != b:
                A, B = ([v * 2 for v in ll[i][0]["p"][:2]] for i in (a, b))
                q = t.path(A if a else (d0[0], d0[1] + 1), B if b else (d0[0], d0[1] + 1))
                if q is None:
                    return None
                links[f"{a}>{b}"] = q
        looks = [e for e in L.PEOPLE[pool] if e not in {p["mdl"] for p in folk}] or L.PEOPLE[pool]
        folk.append(dict(id=len(folk) + 1, k=trade, mdl=w or rng.choice(looks), name=names[sex].pop(), day=dd, loops=ll, links=links, **words))
        return folk[-1]

    seats, stands = room.seats, room.stands
    s = lambda i: seats[i] if len(seats) > i else None                      # noqa: E731
    A = L.act
    cup = [A("t_drink", 14, "h_cup"), A("t_drink", 9, "h_cup")]
    cup2 = [A("t_drink", 12, "h_cup_red"), A("t_drink", 13, "h_cup_red")]
    sew = [A("t_sew", 22), A("t_sew", 14)]
    doze = [A("t_doze", 30)]
    H = T.HOME[home]
    main = dict(say=[H[0]] + rng.sample(T.REGION[region], 1), late=[H[1]], night=[H[2]])
    if gift:
        main["gift"] = gift
    other = lambda k: dict(say=rng.sample(T.LINES[k][0], 2), late=T.LINES[k][1], night=["Zzz..."])  # noqa: E731
    if kind == "granny":
        person("granny", "f", "old_f", [[5.0, "sit"], [21.5, "night"]], {"sit": (s(0), cup + sew), "night": (s(0), doze)}, main)
        person("child", "k", "k", [[6.5, "play"], [9.0, "out"], [17.5, "play"], [20.0, "out"]], {"play": (stands[0] if stands else None, [A("t_play", 12), A("t_squat", 8), A("laugh", 2)])}, other("child"))
    elif kind == "weaver":
        person("weaver", "f", "f", [[5.5, "work"], [12.0, "eat"], [13.0, "work"], [18.0, "eat"], [21.8, "night"]], {"work": (s(0), sew), "eat": (s(1) or s(0), cup), "night": (s(1) or s(0), doze)}, main)
        person("porter", "m", "m", [[5.0, "eat"], [7.0, "out"], [18.2, "eat"], [21.0, "out"]], {"eat": (s(2), cup2)}, other("porter"))
    elif kind == "family":
        k = [p for p in stands]
        person("cook", "f", "f", [[5.2, "cook"], [8.0, "eat"], [10.0, "cook"], [13.0, "eat"], [16.5, "cook"], [18.8, "eat"], [21.6, "night"]],
               {"cook": (k[0] if k else s(0), [A("t_stir", 14, "h_ladle"), A("t_idle", 5), A("t_stir", 10, "h_ladle")]), "eat": (s(0), cup), "night": (s(0), doze)}, main)
        person("porter", "m", "m", [[5.5, "eat"], [7.4, "out"], [18.0, "eat"], [21.4, "out"]], {"eat": (s(1), cup2)}, other("porter"))
        person("child", "k", "k", [[6.0, "play"], [8.5, "out"], [16.8, "play"], [20.2, "out"]], {"play": (k[1] if len(k) > 1 else None, [A("t_play", 11), A("t_squat", 9), A("laugh", 2)])}, other("child"))
    elif kind == "clerk":
        person("neighbour", "m", "old_m", [[6.0, "desk"], [12.0, "sit"], [13.5, "desk"], [18.0, "sit"], [22.0, "night"]], {"desk": (s(0), [A("t_drink", 12, "h_cup"), A("t_doze", 10), A("t_drink", 9, "h_cup")]), "sit": (s(1) or s(0), cup), "night": (s(0), doze)}, main)
    elif kind == "fisher":
        person("fisher", "m", "old_m", [[4.6, "sit"], [6.2, "out"], [11.5, "sit"], [21.0, "night"]], {"sit": (s(0), cup), "night": (s(0), doze)}, main)
        person("granny", "f", "old_f", [[6.0, "sit"], [20.5, "out"]], {"sit": (s(1), sew)}, dict(main, night=["Shh. He's only just stopped snoring."]) if False else other("granny"))
    else:
        person("neighbour", "f", "f", [[6.0, "sit"], [21.6, "night"]], {"sit": (s(0), cup), "night": (s(0), doze)}, main)
        person("neighbour", "m", "m", [[14.0, "sit"], [16.5, "out"], [18.5, "sit"], [21.2, "out"]], {"sit": (s(1), cup2)}, other("granny") if False else other("lamp"))
    return room, folk, got


def look(n, x, z, text):
    return {"col": 0, "flags": 1, "mdl": {"r": [0, 1.0, 0, 1.0, 1.0, 1.0]}, "mdlid": "CE000", "name": f"*custom-{n}", "page": [{
        "ani": {"id": "stand"}, "cmdblock": [{"cmd": "cmd_showmsg", "key": "message_talk", "name": "", "text": text, "uiclose": 2}], "memo": "", "moveaction": "stop", "movespd": 4, "pararun": False,
        "reqs": None, "standani": None, "trigger": 2}], "pos": [int(x), 2, int(z), 2], "reqs0": None, "role": "custom", "spawndist": 1}


def write(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_bytes(text.encode("utf8"))
    atomic_io._replace(str(tmp), str(path))


def edit(path, change):
    """read, change, write at once in the file's own style (indent 2): others work on the same files"""
    raw = path.read_bytes()
    data = json.loads(raw)
    for esc in (False, True):
        for tail in ("", "\n"):
            if (json.dumps(data, ensure_ascii=esc, indent=2) + tail).encode("utf8") == raw.replace(b"\r\n", b"\n"):
                change(data)
                out = json.dumps(data, ensure_ascii=esc, indent=2) + tail
                if b"\r\n" in raw:
                    out = out.replace("\n", "\r\n")
                if out.encode("utf8") != raw and not CHECK:
                    write(path, out)
                return data
    raise SystemExit(f"unknown JSON style: {path}")


def choose(maps, index, blocks):
    """the doors to open: free ground before them, nobody and nothing of the story in front"""
    book = OUT / "houses.json"
    kept = json.loads(book.read_text(encoding="utf8")) if book.exists() else []
    rows = [r for r in kept]
    left = [m for m in FREE if m not in {r["home"] for r in rows} and m not in maps]
    for town in WHERE:
        have = [r for r in rows if r["town"] == town]
        if not any(d.get("event") is None for d in index.get(town, {}).get("doors") or []):
            continue
        t = L.Town(town, maps, index, blocks, "crane", L.MARKS.get(town, ()))
        c = []
        for d in index[town].get("doors") or []:
            if d.get("event") is not None or any(abs(r["x"] - d["x"]) < .6 and abs(r["z"] - d["z"]) < .6 for r in have):
                continue
            px, pz = int(round(2 * d["x"] + 1)), int(round(2 * d["z"] - 1.8))
            # Returning from the house puts the actor two cells south.
            # Check both sides of that landing through to the threshold.
            lane = np.s_[pz - 3:pz + 1, px - 1:px + 1]
            if (not (3 <= pz < t.walk.shape[0] and 1 <= px < t.w)
                    or not t.walk[lane].all() or not t.reach[lane].all()
                    or np.max(np.abs(t.top[lane].astype(float) - (2 * d["y"] - 1))) > 1):
                print(town, "door", d["x"], d["z"], "no way to it")
                continue
            if abs(t.top[pz, px] - (2 * d["y"] - 1)) > 1:
                print(town, "door", d["x"], d["z"], "other level", t.top[pz, px], d["y"])
                continue
            near = min((math.hypot(x - px - .5, z - pz - .5) for x, z in t.events), default=99)
            if near < 3.3:
                print(town, "door", d["x"], d["z"], "something stands before it (%.1f)" % near)
                continue
            c.append((near, d, px, pz))
        c.sort(key=lambda q: -q[0])
        for near, d, px, pz in c:
            rows.append(dict(town=town, x=d["x"], z=d["z"], pos=[px, int(round(2 * d["y"] - 1)), pz, 0], home=left.pop(0)))
    return rows


def main():
    maps = json.loads((PRJ / "data/map.json").read_text(encoding="utf8"))
    index = json.loads((PRJ / "resource/native_environment/index.json").read_text(encoding="utf8"))
    blocks = np.load(HERE / "borders/blocks.npz")
    region = dict(re.findall(r'(M\d+) = "(\w+)"', (PLUG / "RokuganCommonerDyes.sk").read_text(encoding="utf8").split("DYE_MESHES")[0]))
    path = dict(re.findall(r'^\t(M\d+) = "(P\d+)"', (PLUG / "RokuganMarkerData.sk").read_text(encoding="utf8"), re.M))
    L.marks()
    rows = choose(maps, index, blocks)
    inn_of = {maps[i]["event"]["#1#"]["dest"]["mapid"]: i for i in INNS}
    by_clan = {}
    for i in INNS:
        by_clan.setdefault(region.get(maps[i]["event"]["#1#"]["dest"]["mapid"], "crane"), []).append(i)
    print({k: len(v) for k, v in by_clan.items()})
    new, envs, last = {}, {}, None
    kinds = {}
    for r in rows:
        town, mid = r["town"], r["home"]
        rng = random.Random(zlib.crc32((town + mid).encode()))
        clan = region.get(town, "crane")
        tpl = r.get("room") or inn_of.get(town) or rng.choice(by_clan.get(clan) or by_clan["crane"])
        used = kinds.setdefault(town, [])
        kind = r.get("kind") or rng.choice([k for k in HOMES if k not in used and k != last] or list(HOMES))
        if not r.get("kind") and kind == "fisher" and town not in ("M101", "M210", "M220", "M297", "M315", "M349", "M415", "M416", "M424", "M151", "M267"):
            kind = "friends" if "friends" not in used else "granny"
        used.append(kind)
        last = kind
        env0 = index[tpl]
        row = {k: v for k, v in env0.items() if k not in ("placements", "doors", "seats", "siege", "poolLights")}
        keep = [p for p in env0["placements"] if p[0].startswith("mini_room") or "counter" in p[0] or "shelf" in p[0] or "table" in p[0]]
        row["placements"] = keep
        room = None
        for k in range(60):                                                 # the best of several ways to set it up
            q = furnish(mid, tpl, maps[tpl], row, blocks, clan, kind, random.Random(zlib.crc32(f"{town}{mid}{k}".encode())))
            n = (len(q[1]) * 3 + len(q[2]), len(q[2]))
            if room is None or n > best:
                room, best = q, n
        rm, folk, got = room
        r.update(room=tpl, kind=kind)
        cx = maps[tpl]["event"]["#1#"]["pos"][0]
        lights = [[p[1], 1.75 if "andon" in p[0] else 1.6, p[3], 3.4 if "andon" in p[0] else 4.2, 1.5 if "andon" in p[0] else 1.9, 4285151999 if "andon" in p[0] else 4288236543] for p in rm.props if p[0].endswith(("andon", "irori", "kamado"))]
        row["poolLights"] = lights[:4]
        envs[mid] = row
        e = {k: json.loads(json.dumps(v)) for k, v in maps[tpl].items() if k != "event"}
        old = maps[town]["event"]
        key = next((k for k, v in old.items() if (v.get("dest") or {}).get("mapid") == mid), None)
        evid = int(key.strip("#")) if key else max([int(k.strip("#")) for k in old] + [q.get("evid", 0) for q in rows if q["town"] == town]) + 1
        r["evid"] = evid
        who = {"granny": "Grandmother's house", "weaver": "Weaver's house", "family": "Family house", "clerk": "Clerk's house", "fisher": "Fisherman's house", "friends": "Neighbor's house"}[kind]
        place = maps[town]["name"].split(" - ")[0]
        e["name"] = f"{place} - {who}"
        door = json.loads(json.dumps(maps[tpl]["event"]["#1#"]))
        door["dest"] = {"evid": evid, "mapid": town}
        e["event"] = {"#1#": door}
        rng2 = random.Random(zlib.crc32(mid.encode()) + 5)
        for i, (front, what, mid_) in enumerate(rm.seen):
            e["event"][f"#{i + 2}#"] = look(i + 2, mid_[0], mid_[1], rng2.choice(T.SEEN[what]))
        new[mid] = e
        beasts = []
        t = rm.t
        if rng2.random() < .45:                                             # a cat in a warm corner
            c = [(x, z) for z in range(int(rm.z0) + 4, int(rm.z1) - 1) for x in range(int(rm.x0) + 1, int(rm.x1) - 1) if t.free[z, x] and not rm.kept[z, x] and not t.zone[z, x]]
            if c:
                x, z = rng2.choice(c)
                beasts.append([rng2.choice(["cat", "catgrey"]), x * .5 + .25, z * .5 + .25, 0.0])
        cells = [[int(x), int(z)] for z, x in np.argwhere(t.fills)]
        if not CHECK:
            write(OUT / f"{mid}.json", json.dumps(dict(map=mid, region=clan, house=1, folk=folk, props=rm.props, solid=cells, beasts=beasts), ensure_ascii=False, separators=(",", ":")))
        print(town, maps[town]["name"], "->", mid, "room", tpl, kind, "|", " ".join(got), "|", " ".join(p["k"] for p in folk), "| gift" if any("gift" in p for p in folk) else "", "| cat" if beasts else "")
        if len(folk) < 1:
            print("   NOBODY AT HOME")
    if CHECK:
        return
    for mid, row in envs.items():
        d = PRJ / "resource/native_environment/rows"
        d.mkdir(exist_ok=True)
        write(d / f"{mid}.json", json.dumps(row, ensure_ascii=False, indent=1) + "\n")
        shutil.copyfile(PRJ / f"data/mapdata/{next(r for r in rows if r['home'] == mid)['room']}.bw", PRJ / f"data/mapdata/{mid}.bw")

    def doors(ix):
        for r in rows:
            d = min(ix[r["town"]]["doors"], key=lambda q: abs(q["x"] - r["x"]) + abs(q["z"] - r["z"]))
            assert abs(d["x"] - r["x"]) + abs(d["z"] - r["z"]) < 1.2, r
            d["event"], d["dest"], d["swing"] = r["evid"], r["home"], 47.0
    edit(PRJ / "resource/native_environment/index.json", doors)

    # The summer shops are installed after gen_maps. Across the
    # threshold are a wall and the sea. Face along the same lanes
    # as their winter counterparts, without rotating the door.
    directions = {"M657": 3, "M659": 1, "M656": 3, "M658": 1, "M661": 3}

    def events(mj):
        for r in rows:
            mj[r["town"]]["event"][f"#{r['evid']}#"] = {"back": False, "col": 0, "dest": {"evid": 1, "mapid": r["home"]}, "flags": 1, "mdl": {"r": [0, 1.0, 0, 1.4, 1.5, 0.8]},
                                                          "name": f"*portal-{r['evid']}", "pos": r["pos"], "remap": True, "role": "portal", "spawndist": 5, "wipe": 2}
            if r["town"] == "M151" and r["home"] in directions:
                mj[r["town"]]["event"][f"#{r['evid']}#"]["arrivalDir"] = directions[r["home"]]
            mj[r["home"]] = new[r["home"]]
    edit(PRJ / "data/map.json", events)
    write(OUT / "houses.json", json.dumps(rows, ensure_ascii=False, indent=1) + "\n")
    sk = ["//\tMade by tools/town_houses.py: the homes behind doors that used to be shut. Loaded after the marker, compass, day and night",
          "//\tand dye lists, which are made elsewhere and know nothing of these rooms. [home, town, the door in town (x, z), the way out (x, z), room of, clan, chapter]",
          "local HOUSES = ["]
    for r in rows:
        p = maps[r["room"]]["event"]["#1#"]["pos"]
        sk.append('\t["%s", "%s", %.1f, %.1f, %.1f, %.1f, "%s", "%s", %s],' % (r["home"], r["town"], r["pos"][0] * .5, r["pos"][2] * .5, p[0] * .5, p[2] * .5, r["room"], region.get(r["town"], "crane"), '"%s"' % path[r["town"]] if r["town"] in path else "null"))
    sk += ["];", "::Rokugan.TOWN_HOMES <- {};", "foreach( h in HOUSES){", "\tlocal R = ::Rokugan;", "\tR.TOWN_HOMES[h[0]] <- { town = h[1], room = h[6] };",
           '\tif( "MK_EXITS" in R){ if( !(h[1] in R.MK_EXITS)) R.MK_EXITS[h[1]] <- []; R.MK_EXITS[h[1]].append( [h[0], h[2], h[3], 1.4, 0.8]); R.MK_EXITS[h[0]] <- [[h[1], h[4], h[5], 1.4, 0.9]]; }',
           '\tif( "MK_LINKS" in R){ if( !(h[1] in R.MK_LINKS)) R.MK_LINKS[h[1]] <- []; R.MK_LINKS[h[1]].append( h[0]); R.MK_LINKS[h[0]] <- [h[1]]; }',
           '\tif( ("MK_PATH" in R) && h[8]) R.MK_PATH[h[0]] <- h[8];', '\tif( "MK_INTERIORS" in R) R.MK_INTERIORS[h[0]] <- true;', '\tif( "DN_IN" in R) R.DN_IN[h[0]] <- 1;', '\tif( "DYE_REGION" in R) R.DYE_REGION[h[0]] <- h[7];', "}",
           "//\troofs and yards round the room: those of the inn whose room it is (borders.json)",
           'if( "bordersBuild" in ::Rokugan){', "\t::Rokugan._homes_borders <- ::Rokugan.bordersBuild;", "\t::Rokugan.bordersBuild <- function( st){",
           "\t\tlocal h = this.TOWN_HOMES[st.mapid];", "\t\tif( !h) return this._homes_borders( st);", '\t\tthis._homes_borders( { mapid = h.room, scn = st["scn"] });', "\t\tthis.borders.stage = st;", "\t};", "}",
           'printf( "Rokugan homes loaded: %d\\n", length( HOUSES));']
    sk += """// Old outdoor saves may be standing where the two rear houses are now.
// Leave paths, roofs, arrivals through the doors and scripted travel alone.
::RPGMain.rtBeforeShutaiLoad <- ::RPGMain.moveMap;
::RPGMain.moveMap <- function(cmd){
    local d = cmd["dest"];
    if(cmd["isload"] && d && d["mapid"] == "M349" && d["pos"]){
        local p = d.pos;
        if(p[1] != null && p[1] < 3.2 && p[2] > 20.05 && p[2] < 22.90 &&
           (Math.abs(p[0] - 30.5) < 2.90 || Math.abs(p[0] - 57.5) < 2.90)){
            cmd = clone cmd;
            cmd.dest = clone d;
            cmd.dest.pos = (p[0], 2.4, 23.50, p[3]);
        }
    }
    return this.rtBeforeShutaiLoad(cmd);
};""".splitlines()
    write(PLUG / "RokuganTownHouses.sk", "\n".join(sk) + "\n")
    print(len(rows), "homes")


if __name__ == "__main__":
    main()
