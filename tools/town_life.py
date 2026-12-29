"""Plans the life of the towns: who lives there, what they do at which hour, where they walk, what stands about.

    python -X utf8 tools/town_life.py [M210 ...] [--posts] [--picture]

Reads (never writes) data/map.json, tools/borders/blocks.npz, native_environment/index.json and the quest lists. Writes
    plugin/rokugan/townlife/<map>.json   one town (read by RokuganTownLife.sk when the map is entered)
    remaster/townlife_posts.json         --posts: everybody whom story, quests, shops, inns or markers need, and why

Everybody who already stands in a town (map events) keeps the place: this only adds residents. Rules for them, checked here:
nobody stops within 1.5 m of an event (person, marker, chest, story trigger), in front of a door or near a map edge; every
stop and every solid thing leaves a way at least 1.5 m wide between all doors, exits and events; walks keep off the walls.
Cells are half metres; positions are written in metres. h: 0 looks away from the player's camera, pi towards it.
"""
import heapq
import json
import math
from pathlib import Path
import random
import re
import sys
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from borders import world as W                                              # noqa: E402
import town_life_words as T                                                 # noqa: E402

PRJ = HERE.parent / "_tools/rpgcobo-tool/project"
PLUG = PRJ / "plugin/rokugan"
OUT = PLUG / "townlife"
STAGE = Path("E:/TravelerStage/remaster")
KIT = "/resource/native_environment/"
TOWN = "/resource/town/"
PX = 71.111                                                                 # model units in a metre on the field

TOWNS = ("M103 M141 M151 M202 M205 M210 M213 M220 M223 M228 M241 M252 M255 M267 M282 M285 M288 M297 M304 M315 M343 M347 M349 M351 M360 "
         "M362 M365 M369 M387 M372 M375 M379 M396 M415 M416 M417 M418 M424 M430 M438 M439 M445").split() + ["M%d" % k for k in range(630, 653)]
SNOW = {"M141", "M282", "M285", "M430", "M650"}
ETA = {"M418", "M439", "M648", "M652"}                                      # poorer: no cloth stand, no banners
TEMPLE = {"M223", "M297", "M365", "M438", "M445", "M638", "M643", "M651", "M288"}
CASTLE = {"M141", "M151", "M228", "M241", "M252", "M255", "M288", "M347", "M343", "M213", "M282", "M349"}

COLORS = {"crab": ("blue", "red"), "crane": ("sky", "gold"), "dragon": ("green", "gold"), "lion": ("gold", "red"), "mantis": ("green", "blue"),
          "phoenix": ("red", "gold"), "scorpion": ("red", "violet"), "unicorn": ("violet", "gold")}
GUARD = {"crab": "EP347", "crane": "EP551", "dragon": "EP686", "lion": "EP555", "mantis": "EP617", "phoenix": "EP612", "scorpion": "EP623", "unicorn": "EP668"}
GUARD2 = {"crab": "EP552", "lion": "EP1148"}
PEOPLE = {                                                                  # townsfolk who are nobody in particular in the story
    "m": "EP341 EP463 EP495 EP550 EP607 EP613 EP680 EP1109 EP1116 EP1118 EP1135 EP577 EP553".split(),
    "f": "EP332 EP339 EP492 EP576 EP682 EP1105 EP1115 EP1121 EP493 EP462".split(),
    "old_f": "EP1130 EP462".split(), "old_m": "EP685 EP613".split(),
    "k": "EP333 EP345 EP696 EP541 EP684".split(), "monk": "EP1123 EP626 EP685 EP1159".split(),
}


# ------------------------------------------------------------------------------------------------- what the map is
class Town:
    def __init__(self, mid, maps, index, blocks, region, marks):
        self.id, self.map, self.env = mid, maps[mid], index.get(mid) or {}
        a = blocks[mid]
        self.d, self.w = a.shape[1:]
        self.top, self.any, self.walk = a[0].astype(int), a[1].astype(int), a[3] == 1
        self.wet = self.any > self.top
        self.region = region
        self.rng = random.Random(zlib.crc32(mid.encode()))
        self.props, self.taken, self.notes, self.groups = [], [], [], []
        self.events, self.doors, self.exits, self.people = [], [], [], []
        for k, e in self.map["event"].items():
            if e.get("moveaction") == "rt_follow":
                continue
            x, z = e["pos"][0] + .5, e["pos"][2] + .5
            person = e.get("mdlid") not in (None, "", "CE000") and e["role"] in ("villager", "clerk", "hotel", "custom")
            self.events.append((x, z))
            if person:
                self.people.append((x, z, e["mdlid"]))
            if e["role"] == "portal" and (x < 6 or z < 6 or x > self.w - 6 or z > self.d - 6):
                self.exits.append((x, z))
        self.events += [(x * 2, z * 2) for x, z in marks]
        for r in self.env.get("doors") or []:
            self.doors.append(dict(r, x=r["x"] * 2 + 1, z=r["z"] * 2))      # (the row gives the hinge: the middle is half a metre on)
        # ground one can walk on: the town's own level(s), not the paddies, not the props
        free = self.walk & ~self.wet
        solid = np.zeros_like(free)
        for p in self.env.get("placements") or []:
            b = box(p[0])
            if b is None:
                continue
            r = max(b[0], b[1]) * p[4]
            if r > 2.6 or b[2] * p[4] < .22:                                # houses (no-entry cells already) and what lies flat
                continue
            solid |= self.disc(p[1] * 2, p[3] * 2, max(.7, r * 2 * .8))
        for x, z, _ in self.people:
            solid |= self.disc(x, z, .9)
        self.solid0, self.free0 = solid, free
        self.solid = solid.copy()
        self.refresh()
        self.pois = self.points()
        self.reach = self.flood()                                           # only the piece of ground with the most doors and events counts
        n = [self.reach[c[1], c[0]] for c in self.pois]
        self.reach = np.where(self.reach == max(set(n), key=n.count), 1, 0) if n else self.reach
        self.zone = np.zeros_like(free)                                     # nobody stops here, nothing stands here
        for x, z in self.events:
            self.zone |= self.disc(x, z, 3.0)
        for x, z in self.exits:
            self.zone |= self.disc(x, z, 7.0)
        for r in self.doors:
            self.zone |= self.rect(r["x"] - 2.2, r["z"] - 5.5, r["x"] + 2.2, r["z"] + 1)
            if not self.walk[max(0, int(r["z"]) - 3):int(r["z"]), int(r["x"])].all():  # a railing before the door: the gap behind it stays free
                self.zone |= self.rect(r["x"] - 7, r["z"] - 3, r["x"] + 7, r["z"] + 1)
        self.zone[:, :6] = self.zone[:, -6:] = True
        self.zone[:5] = self.zone[-6:] = True
        self.stood = np.zeros_like(free)                                    # where people of this plan stand still
        self.ways = self.network()

    def disc(self, x, z, r):
        zz, xx = np.mgrid[0:self.d, 0:self.w]
        return (xx + .5 - x) ** 2 + (zz + .5 - z) ** 2 <= r * r

    def rect(self, x0, z0, x1, z1):
        m = np.zeros((self.d, self.w), bool)
        m[max(0, int(math.floor(z0))):max(0, int(math.ceil(z1))), max(0, int(math.floor(x0))):max(0, int(math.ceil(x1)))] = True
        return m

    def refresh(self):
        self.free = self.free0 & ~self.solid
        self.clear = distance(self.free)

    def points(self):
        """cells that must stay joined: doors, exits, events (the nearest free cell of each)"""
        out = []
        for x, z in self.events + [(r["x"], r["z"] - 1.6) for r in self.doors]:
            c = self.snap(x, z, 3)
            if c:
                out.append(c)
        return sorted(set(out))

    def snap(self, x, z, r=4, need=1.0):
        """the nearest free cell (of the town's own ground)"""
        best, bd = None, 1e9
        reach = getattr(self, "reach", None)
        for j in range(max(0, int(z) - r), min(self.d, int(z) + r + 1)):
            for i in range(max(0, int(x) - r), min(self.w, int(x) + r + 1)):
                if self.clear[j, i] >= need and (reach is None or reach[j, i]):
                    q = (i + .5 - x) ** 2 + (j + .5 - z) ** 2
                    if q < bd:
                        best, bd = (i, j), q
        return best

    def flood(self, need=1.0, clear=None):
        """number of the piece of ground each cell belongs to (steps of up to one block)"""
        ok = (self.clear if clear is None else clear) >= need
        lab = np.zeros((self.d, self.w), int)
        n = 0
        for j0, i0 in zip(*np.nonzero(ok)):
            if lab[j0, i0]:
                continue
            n += 1
            lab[j0, i0] = n
            st = [(j0, i0)]
            while st:
                j, i = st.pop()
                for dj, di in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                    a, b = j + dj, i + di
                    if 0 <= a < self.d and 0 <= b < self.w and ok[a, b] and not lab[a, b] and abs(self.top[a, b] - self.top[j, i]) <= 1:
                        lab[a, b] = n
                        st.append((a, b))
        return lab

    def joined(self, extra):
        """does a way 1.5 m wide still join everything that was joined, when EXTRA stands there too?"""
        clear = distance(self.free & ~extra)
        lab, old = self.flood(1.5, clear), getattr(self, "_wide", None)
        if old is None:
            old = self._wide = self.flood(1.5, distance(self.free0 & ~self.solid0))
            self._near = [p for p in ((self.near(old, c), c) for c in self.pois) if p[0]]
        seen = {}
        for a, c in self._near:                                             # (a pocket behind a stand is no way: the piece must be common to all)
            k = old[a[1], a[0]]
            here = set(np.unique(lab[max(0, c[1] - 4):c[1] + 5, max(0, c[0] - 4):c[0] + 5])) - {0}
            seen[k] = seen[k] & here if k in seen else here
            if not seen[k]:
                return False
        return True

    def stand(self, x, z):
        """may somebody stand here for hours? then it is taken"""
        m = self.stood | self.disc(x, z, .7)
        if not self.joined(m):
            return False
        self.stood = m
        self.used |= self.disc(x, z, 1.8)
        return True

    def near(self, lab, c, r=4):
        best, bd = None, 1e9
        for j in range(max(0, c[1] - r), min(self.d, c[1] + r + 1)):
            for i in range(max(0, c[0] - r), min(self.w, c[0] + r + 1)):
                if lab[j, i]:
                    q = (i - c[0]) ** 2 + (j - c[1]) ** 2
                    if q < bd:
                        best, bd = (i, j), q
        return best

    # --------------------------------------------------------------------------------------------- walking
    def route(self, a, b, soft=None, need=1.0):
        """cells from a to b; keeps off walls, doors and events"""
        if a is None or b is None:
            return None
        ok, clear, top, w = self.clear >= need, self.clear, self.top, self.w
        cost = 1 + 1.6 * np.clip(2.6 - clear, 0, 2)
        if soft is not None:
            cost = cost + .6 * soft
        cost = cost + 1.5 * (np.arange(self.d)[:, None] > getattr(self, "behind", 1e9))
        gx, gz = b
        dist, prev, heap = {a: 0}, {}, [(0, a)]
        while heap:
            _, c = heapq.heappop(heap)
            if c == b:
                out = [c]
                while c in prev:
                    c = prev[c]
                    out.append(c)
                return out[::-1]
            x, z = c
            g = dist[c]
            for dx, dz, l in ((1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
                n = (x + dx, z + dz)
                if not (0 <= n[0] < w and 0 <= n[1] < self.d) or not ok[n[1], n[0]] or abs(top[n[1], n[0]] - top[z, x]) > 1:
                    continue
                if dx and dz and not (ok[z, x + dx] and ok[z + dz, x]):
                    continue
                q = g + l * cost[n[1], n[0]]
                if q < dist.get(n, 1e9) - 1e-6:
                    dist[n], prev[n] = q, c
                    heapq.heappush(heap, (q + math.hypot(n[0] - gx, n[1] - gz), n))
        return None

    def network(self):
        """the player's ways: door to door, exit to exit"""
        m = np.zeros((self.d, self.w), bool)
        pts = [c for c in self.pois if c]
        pts.sort()
        for a, b in zip(pts, pts[1:]):
            for c in self.route(a, b) or []:
                m[c[1], c[0]] = True
        return m

    def tidy(self, cells):
        """a cell path pulled straight: [[x, z, room to the sides], ...] in metres"""
        if not cells:
            return []

        def sees(a, b):
            n = int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) * 3) + 1
            for k in range(n + 1):
                x, z = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
                if self.clear[int(round(z)), int(round(x))] < 1.4 or abs(self.top[int(round(z)), int(round(x))] - self.top[a[1], a[0]]) > 0:
                    return False
            return True
        out, i = [cells[0]], 0
        while i < len(cells) - 1:
            j = min(len(cells) - 1, i + 24)
            while j > i + 1 and not sees(cells[i], cells[j]):
                j -= 1
            out.append(cells[j])
            i = j
        return [[round(x * .5 + .25, 2), round(z * .5 + .25, 2), round(min(1.2, max(0, self.clear[z, x] - 1) * .5), 1)] for x, z in out]

    def path(self, a, b, include_approach=False):
        """from point a to point b (cells, may be fractional); None when there is no way"""
        s, t = self.snap(a[0], a[1]), self.snap(b[0], b[1])
        if s and t and not (self.reach[s[1], s[0]] and self.reach[t[1], t[0]]):
            return None
        c = self.route(s, t, self.zone)
        if c is None:
            return None
        p = self.tidy(c)
        if include_approach:
            return p
        return p[1:-1] if len(p) > 2 else []

    # --------------------------------------------------------------------------------------------- places
    def footprint(self, spec, x, z, h):
        """Occupied cells for a group of props at an arbitrary heading."""
        fill = np.zeros((self.d, self.w), bool)
        f, r = (math.sin(h), math.cos(h)), (math.cos(h), -math.sin(h))

        def at(u, v):
            return x + (r[0] * u + f[0] * v) * 2, z + (r[1] * u + f[1] * v) * 2
        for p in spec["props"]:
            if len(p) > 4 and p[4]:
                hw, hd = p[4]
                cs = [at(p[1] + a, p[2] + b) for a in (-hw, hw) for b in (-hd, hd)]
                xs, zs = [c[0] for c in cs], [c[1] for c in cs]
                fill |= self.rect(min(xs) + .3, min(zs) + .3, max(xs) - .3, max(zs) - .3)
        return fill

    def fits(self, spec, x, z, h, stand=True):
        """can this place be set up with its middle at x, z? -> (cells it fills, the stops) or None"""
        fill = self.footprint(spec, x, z, h)
        f, r = (math.sin(h), math.cos(h)), (math.cos(h), -math.sin(h))

        def at(u, v):
            return x + (r[0] * u + f[0] * v) * 2, z + (r[1] * u + f[1] * v) * 2
        if (fill & (~self.free | self.zone | self.used)).any():
            return None
        for k in np.argwhere(fill):
            if self.ways[k[0], k[1]]:
                return None
        lv = {int(self.top[k[0], k[1]]) for k in np.argwhere(fill)}
        if len(lv) > 1:
            return None
        stops = []
        clear = distance(self.free & ~fill)
        for s in spec["stops"]:
            sx, sz = at(s[0], s[1])
            i, j = int(sx), int(sz)
            if not (0 <= i < self.w and 0 <= j < self.d) or (self.zone | self.used)[j, i] or not self.free0[j, i]:
                return None
            if not (len(s) > 3 and s[3]) and (fill[j, i] or self.solid[j, i] or clear[j, i] < 1 or not self.near(np.where(clear >= 1, self.reach, 0), (i, j), 1)):
                return None
            if lv and self.top[j, i] not in lv:
                return None
            stops.append((sx, sz, (h + s[2]) % (2 * math.pi)))
        return fill, stops

    def place(self, spec, spots, tries=60):
        """the first of the candidate middles where it fits and still leaves the ways open"""
        for x, z, h in spots[:900]:
            got = self.fits(spec, x, z, h)
            if not got:
                continue
            tries -= 1
            if tries < 0:
                return None
            fill, stops = got
            stood = self.stood.copy()
            for s in stops:
                stood |= self.disc(s[0], s[1], .7)
            block = fill | stood
            if not self.joined(block):
                continue
            self.solid |= fill
            self.stood = stood
            self.refresh()
            f, r = (math.sin(h), math.cos(h)), (math.cos(h), -math.sin(h))
            gy = self.height(x, z)
            if spec["props"]:
                self.groups.append((len(self.props), spec, x, z, h, stops))
            for p in spec["props"]:
                u, v = p[1], p[2]
                self.add(p[0], x * .5 + r[0] * u + f[0] * v, z * .5 + r[1] * u + f[1] * v, h + (p[5] if len(p) > 5 else 0), p[3], y=gy)
            self.fills |= fill
            m = self.disc(x, z, 3)
            for s in stops:
                m |= self.disc(s[0], s[1], 1.8)
            self.used |= m
            return stops
        return None

    def height(self, x, z):
        return (int(self.top[min(self.d - 1, int(z)), min(self.w - 1, int(x))])) * .5

    def add(self, name, x, z, h=math.pi, dy=0.0, y=None, size=None):
        path = name if name.startswith("/") else TOWN + name
        gy = self.height(x * 2, z * 2) if y is None else y
        self.props.append([path, round(x, 3), round(gy + dy, 3), round(z, 3), round((h + math.pi) % (2 * math.pi) - math.pi, 3)] + ([size] if size else []))


def distance(free):
    """how far each free cell is from the nearest one that is not (cells, up to 6)"""
    big = np.pad(free, 7, constant_values=False)
    out = np.full(free.shape, 6.5)
    H, Wd = free.shape
    for dz in range(-6, 7):
        for dx in range(-6, 7):
            r = math.hypot(dx, dz)
            if r > 6.2:
                continue
            m = ~big[7 + dz:7 + dz + H, 7 + dx:7 + dx + Wd]
            out[m & (out > r)] = r
    return out


_box = {}


def box(name):
    """half width, half depth, height of a placed model (metres at size 1); None: grass and the like"""
    if name not in _box:
        if re.search(r"grass|flower_patch|bracken|seedling|rice_shoots|reed|petal|moss|leaf_litter|decal|path|ripple|puddle|porchtail|stoop|waypost_shadow", name):
            _box[name] = None
        else:
            try:
                ch, _, _ = W.model(name)
                a, b = ch[0].min(0), ch[0].max(0)
                _box[name] = (max(abs(a[0]), abs(b[0])), max(abs(a[2]), abs(b[2])), b[1])
                if re.search(r"pine|willow|cedar|cypress|tree|matsu|maple|cherry|bamboo|sakura|plum", name):
                    _box[name] = (.55, .55, 3)
            except Exception:                                               # noqa: BLE001 - a model that is not there blocks nothing
                _box[name] = None
    return _box[name]


# ------------------------------------------------------------------------------------------------- the places of a town
PI = math.pi
S = lambda n, u=0, v=0, y=0, solid=None, turn=0: (n, u, v, y, solid, turn)   # noqa: E731


def spec(kind, c1, c2, rng):
    lay = {
        # stops: (to its left, in front, turned by, may stand among the props); 0 = looks where the place looks (at the street)
        "greens": dict(props=[S("stand_greens", 0, 0, 0, (.6, .25)), S("awning_" + c1.replace("sky", "blue").replace("violet", "red")), S("crates_greens", -1.05, -.1, 0, (.4, .2))], stops=[(0, -.75, 0), (.1, .95, PI)]),
        "fruit": dict(props=[S("stand_fruit", 0, 0, 0, (.6, .25)), S("awning_" + c2.replace("violet", "gold").replace("sky", "blue")), S("crates_fruit", -1.05, -.1, 0, (.4, .2))], stops=[(0, -.75, 0), (.1, .95, PI)]),
        "fishes": dict(props=[S("stand_fish", 0, 0, 0, (.6, .25)), S("awning_blue"), S("washtub", 1.0, -.1, 0, (.25, .25))], stops=[(0, -.75, 0), (.1, .95, PI)]),
        "cloth": dict(props=[S("stand_cloth", 0, 0, 0, (.6, .25)), S("awning_" + c2.replace("violet", "gold").replace("sky", "blue")), S("noren_" + c1, 0, .30, 1.62)], stops=[(0, -.75, 0), (.1, .95, PI)]),
        "buns": dict(props=[S("stand_buns", 0, 0, 0, (.6, .25)), S("awning_red"), S("steamer", -1.0, 0, 0, (.25, .25)), S("chochin_red", .62, .40, 1.62)], stops=[(0, -.75, 0), (.1, .95, PI)]),
        "well": dict(props=[S(KIT + "stone_well", 0, 0, 0, (.75, .7)), S("pail", 1.0, .35)], stops=[(0, 1.15, PI), (1.45, .1, -PI / 2)]),
        "forge": dict(props=[S("forge", -.55, -.35, 0, (.7, .25)), S("anvil", .55, .15, 0, (.3, .2), PI), S("jars_b", 1.35, -.35, 0, (.35, .2))], stops=[(.95, .15, -PI / 2)]),
        "wash": dict(props=[S("washtub", 0, .1, 0, (.3, .3)), S("pail", .6, .1)], stops=[(0, -.45, 0)]),
        "line": dict(props=[S(rng.choice(["dryline_a", "dryline_b", "dryline_c"]), 0, 0, 0, (.95, .1)), S("pail", .8, .4)], stops=[(-.3, .5, PI)]),
        "tea": dict(props=[S("bench", -.55, 0, 0, (.47, .17)), S("bench_blue", .62, 0, 0, (.47, .17)), S("parasol" + rng.choice(["", "_gold"]), 0, -.35, 0, (.1, .1))],
                    stops=[(-.55, .02, 0, 1), (.62, .02, 0, 1), (-.1, .95, PI)]),
        "pots": dict(props=[S("kamado", 0, 0, 0, (.28, .28)), S("jars", -.95, -.1, 0, (.35, .2)), S("firewood", .75, -.15, 0, (.2, .4))], stops=[(0, -.62, 0)]),
        "usu": dict(props=[S("usu", 0, 0, 0, (.2, .2)), S("bales", -1.0, -.3, 0, (.3, .3))], stops=[(.72, 0, -PI / 2), (-.05, -.62, 0)]),
        "shrine": dict(props=[S("shrine", 0, 0, 0, (.25, .25)), S("pot_chrysanthemum", -.5, 0), S("pot_chrysanthemum", .5, 0)], stops=[(0, 1.05, PI)]),
        "chat": dict(props=[], stops=[(-.45, 0, PI / 2), (.45, 0, -PI / 2)]),
        "chat3": dict(props=[], stops=[(-.45, 0, PI / 2), (.45, 0, -PI / 2), (0, .62, PI)]),
        "play": dict(props=[], stops=[(-.5, 0, PI / 2), (.5, 0, -PI / 2)]),
        "post": dict(props=[], stops=[(0, 0, 0), (.3, 1.0, PI)]),
        "one": dict(props=[], stops=[(0, 0, 0)]),
        "stock": dict(props=[S("barrels", 0, 0, 0, (.45, .22)), S("bales", 1.0, 0, 0, (.3, .35))], stops=[(.45, .8, PI)]),
        "stock2": dict(props=[S("crates_" + rng.choice(["fruit", "greens"]), 0, 0, 0, (.4, .2)), S("jars", 1.15, 0, 0, (.35, .2))], stops=[(.45, .8, PI)]),
        "rack": dict(props=[S("rack_" + rng.choice(["persimmon", "radish"]), 0, 0, 0, (.6, .15))], stops=[]),
        "rackfish": dict(props=[S("rack_fish", 0, 0, 0, (.6, .15))], stops=[]),
        "wood": dict(props=[S("firewood", 0, 0, 0, (.45, .2), PI / 2)], stops=[]),
        "lights": dict(props=[S("lanterns_poles", 0, 0, 0, None)], stops=[]),
        "banner": dict(props=[S("nobori_" + (c1 if c1 != "sky" else "blue"), 0, 0, 0, None)], stops=[]),
        "leaves": dict(props=[S("leaves")], stops=[(0, .55, PI)]),
    }
    return lay[kind]


def spots_front(t, depth):
    """middles along the house fronts, DEPTH cells before the wall, looking at the street (south)"""
    out = []
    for x in range(8, t.w - 8):
        for z in range(6, t.d - 6):
            if t.free0[z, x] and t.reach[z - 1:z + 1, x].any() and not t.walk[z + 1, x] and not t.wet[z + 1, x] and not t.walk[z + 1, x - 1] and not t.walk[z + 1, x + 1] and t.reach[z - 2, x]:
                out.append((x + .5, z + 1 - depth, PI))
    return out


def spots_open(t, room, heads=(PI,)):
    zz, xx = np.nonzero((t.clear >= room) & (t.reach > 0) & ~t.zone & ~t.used)
    return [(x + .5, z + .5, h) for x, z in zip(xx, zz) for h in heads]


def spots_water(t, salt):
    """by the water, looking at it: dry cells with a wet one in front"""
    out = []
    for z in range(5, t.d - 5):
        for x in range(8, t.w - 8):
            if not t.free0[z, x] or not t.reach[z, x]:
                continue
            for h, dx, dz in ((PI, 0, -1), (0, 0, 1), (PI / 2, 1, 0), (-PI / 2, -1, 0)):
                if all(t.wet[z + dz * k, x + dx * k] for k in ((1, 2, 3, 4) if salt else (1,))):
                    out.append((x + .5, z + .5, h))
    return out


def order(t, spots, by=None, spread=None, street=True):
    """nearest to the middle of the town's doors first, a little shuffled; SPREAD: points to keep away from"""
    mid = t.middle

    def key(s):
        q = abs(s[0] - (by[0] if by else mid[0])) * (1 if by else .35) + abs(s[1] - (by[1] if by else mid[1])) * 1.3
        if spread:
            q += 110 / (1 + min(math.hypot(s[0] - a, s[1] - b) for a, b in spread) / 5)
        if street and s[1] > t.behind:                                      # behind the houses nobody sees it
            q += 80
        return q + t.rng.random() * 6
    return sorted(spots, key=key)


# ------------------------------------------------------------------------------------------------- the people
def act(clip, secs, tool=None, **kw):
    return dict({"c": clip, "s": secs}, **({"t": tool} if tool else {}), **kw)


def plan(t):
    rng, r = t.rng, t.region
    c1, c2 = COLORS[r]
    if t.id in ETA:
        c1, c2 = "blue", "blue"
    t.used = np.zeros((t.d, t.w), bool)
    t.fills = np.zeros((t.d, t.w), bool)
    fronts = [(d["x"], d["z"]) for d in t.doors]
    xs = [x for x, _ in fronts] or [x for x, z in t.events if 8 < x < t.w - 8]
    zs = [z for _, z in fronts] or [z for x, z in t.events if 5 < z < t.d - 5 and 8 < x < t.w - 8]
    t.middle = (sorted(xs)[len(xs) // 2], sorted(zs)[len(zs) // 2] - 5)
    t.behind = max(zs) + 2 if fronts else t.middle[1] + 14
    done = []                                                               # the places made so far (their middles)

    def make(kind, spots, by=None, name=None):
        if "--why" in sys.argv:
            print(kind, len(spots), "joined before:", t.joined(t.stood))
        got = t.place(spec(kind, c1, c2, rng), order(t, spots, by, done))
        if got:
            done.append((got[0][0], got[0][1]))
        elif got is None:
            t.notes.append("no room: " + kind)
        return got
    eta, snow = t.id in ETA, t.id in SNOW
    fr = {d: spots_front(t, d) for d in (1.0, 1.6, 2.6, 3.4)}
    opened = spots_open(t, 3.0)
    wide = [s for s in fr[2.6] if rng.random() < .8] + opened
    salt = spots_water(t, True)
    wet = [s for s in spots_water(t, False) if s not in set(salt)]
    well0 = next(((p[1] * 2, p[3] * 2) for p in t.env.get("placements") or [] if "well" in p[0] and "stairwell" not in p[0]), None)

    P = {}
    P["post"] = make("post", [s for e in t.exits for s in spots_open(t, 2.2, (PI,)) if 9 < abs(s[0] - e[0]) + abs(s[1] - e[1]) < 24] or opened)
    P["s1"] = make("fishes" if salt and rng.random() < .75 else "greens", fr[3.4] + opened)
    P["s2"] = make("buns", fr[3.4] + opened)
    P["s3"] = make(rng.choice(["fruit"]) if eta or rng.random() < .5 else "cloth", fr[3.4] + opened)
    if well0:
        c = [(x, z, h) for x, z, h in spots_open(t, 1.0, (0, PI, PI / 2, -PI / 2)) if 2.0 < math.hypot(x - well0[0], z - well0[1]) < 3.2
             and math.cos(h - math.atan2(well0[0] - x, well0[1] - z)) > .9]
        P["well"] = make("one", c, well0)
        if P["well"]:
            P["well"] = P["well"] * 2
    else:
        P["well"] = make("well", opened)
    P["tea"] = make("tea", fr[2.6] + opened)
    P["forge"] = make("forge", fr[2.6] + opened) if t.id in CASTLE or rng.random() < .45 else None
    if not P["forge"]:
        P["usu"] = make("usu", fr[2.6] + opened)
    P["pots"] = make("pots", fr[2.6] + opened)
    P["wash"] = make("wash", wet + salt[::3] + opened if not snow else opened)
    P["line"] = make("line", opened + fr[2.6], P["wash"] and (P["wash"][0][0], P["wash"][0][1]))
    P["shrine"] = make("shrine", fr[2.6] + opened)
    P["stock"] = make(rng.choice(["stock", "stock2"]), fr[1.6] + opened)
    P["chat"] = make("chat3", opened)
    P["chat2"] = make("chat", opened)
    P["play"] = make("play", opened)
    P["leaves"] = make("leaves", [s for s in opened if s[1] < t.behind])
    P["fish"] = make("one", salt) if salt else None
    if P["fish"]:
        P["fish2"] = make("one", salt)
    grows_rice = any(p[0].endswith(("_rice_seedlings", "_rice_shoots")) for p in t.env.get("placements") or [])
    paddies = [(x + .5, z + .5, PI) for z in range(3, t.d - 3) for x in range(6, t.w - 6)
               if t.wet[z, x] and t.top[z, x] >= 1 and t.wet[z - 1:z + 2, x - 1:x + 2].all()] if grows_rice else []
    field = []
    if paddies:                                                             # up to the shins in the paddies, where the player cannot go
        rng.shuffle(paddies)
        for s in paddies:
            if all(math.hypot(s[0] - q[0], s[1] - q[1]) > 5 for q in field) and any(t.free0[max(0, int(s[1]) + k), int(s[0])] for k in range(-6, 7)) and \
                    min(abs(s[1] - t.middle[1]), 40) < 22:
                field.append(s)
            if len(field) == 4:
                break
    for k in range(2):
        make("rackfish" if salt and k == 0 else "rack", fr[1.6])
    make("wood", fr[1.6])
    if not eta:
        for e in t.exits:
            if 6 < e[1] < t.d - 4 or True:
                make("banner", [s for s in spots_open(t, 1.0) if 7 < math.hypot(s[0] - e[0], s[1] - e[1]) < 12], e)
        make("banner", spots_open(t, 1.0))
    for k in range(3 if not eta else 1):
        make("lights", [s for s in opened if s[1] < t.behind])
    dress(t, c1, c2, rng, eta, snow)

    # ---- homes: a door each (they step up to it and are gone), or a road out of town where the map has no doors of its own
    homes = [(d["x"], d["z"] - 1.1, 0.0) for d in t.doors if (lambda c: c and t.reach[c[1], c[0]])(t.snap(d["x"], d["z"] - 1.1, 2))]
    if len(homes) < 3:
        for x, z in t.exits:
            c = t.snap(x, z, 5)
            if c and t.reach[c[1], c[0]]:
                homes.append((c[0] + .5, c[1] + .5, math.atan2(x - t.w / 2, z - t.d / 2)))
    rng.shuffle(homes)
    if not homes:
        t.notes.append("no homes")
        return []
    folk, used_looks = [], {p[2] for p in t.people}
    names = {k: rng.sample(v, len(v)) for k, v in T.NAMES.items()}

    def look(pool, w=None):
        c = [e for e in PEOPLE[pool] if e not in used_looks] or PEOPLE[pool]
        e = w if w and w not in used_looks else rng.choice(c)
        used_looks.add(e)
        return e

    def stop(s, acts, go="t_go", tool=None, y=0.0, run=False):
        return dict(p=[round(s[0] * .5, 2), round(s[1] * .5, 2), round((s[2] + PI) % (2 * PI) - PI, 2)], a=acts, g=go, **({"t": tool} if tool else {}), **({"y": y} if y else {}),
                    **({"r": 1} if run else {}))

    def beside(d):
        """a place beside a door, out of the way of whoever goes in"""
        for u in (2.9, -2.9, 3.6, -3.6):
            c = t.snap(d["x"] + u, d["z"] - 1.6, 1)
            if c and t.reach[c[1], c[0]] and not any(math.hypot(c[0] + .5 - x, c[1] + .5 - z) < 2.4 for x, z in t.events):
                return (c[0] + .5, c[1] + .5, 0.0)
        return None
    sides = [s for s in (beside(d) for d in t.doors) if s]
    if not sides:
        sides = [(s[0], s[1], 0.0) for s in order(t, [q for q in spots_front(t, 1.5) if not t.zone[int(q[1]), int(q[0])]], None, done)[:4]]
    if not sides:
        sides = [s for s in order(t, spots_open(t, 2.0), None, done)[:5]]
    streets = [s for s in order(t, [s for s in spots_open(t, 2.0) if s[1] < t.behind], None, None)]

    def round_(n, start=None, gap=16, far=999):
        """stops for a round through the town, well apart, in the order they are met from west to east and back"""
        pts = [start] if start else []
        near = [s for s in streets if not start or math.hypot(s[0] - start[0], s[1] - start[1]) < far]
        for s in rng.sample(near, min(len(near), 400)):
            if all(math.hypot(s[0] - q[0], s[1] - q[1]) > gap for q in pts) and (not pts or t.path(pts[0], s) is not None):
                pts.append(s)
            if len(pts) == n:
                break
        rest = sorted(pts[1:] if start else pts)
        return ([start] if start else []) + rest

    idle = lambda s=8: act("t_idle", s)                                     # noqa: E731
    talk = [act("talk", 5), act("nod", 3), act("t_idle", 4), act("talk", 6), act("laugh", 3), act("t_idle", 5)]
    hear = [act("t_idle", 5), act("talk", 3), act("nod", 4), act("t_idle", 6), act("talk", 3), act("t_greet", 2), act("t_idle", 3)]

    def person(trade, sex, day, loops, w=None, key=None):
        """day: [[hour, loop], ...]; loops: name -> stops; -1 = at home"""
        if any(l is None for l in loops.values()):
            return
        nm = names[sex].pop() if sex in names and names[sex] else names["m"].pop()
        home = homes[len(folk) % len(homes)]
        L = [[dict(p=[round(home[0] * .5, 2), round(home[1] * .5, 2), round(home[2], 2)], a=[], g="t_go")]]
        ids = {"home": 0}
        for k, v in loops.items():
            ids[k] = len(L)
            L.append(v)
        for v in L[1:]:                                                     # the walks between the stops of each round
            n = len(v)
            if n < 2:
                continue
            for i, s in enumerate(v):
                e = v[(i + 1) % n]
                w_ = t.path((s["p"][0] * 2, s["p"][1] * 2), (e["p"][0] * 2, e["p"][1] * 2))
                if w_ is None:
                    t.notes.append(trade + ": no way between stops")
                    return
                s["w"] = w_
        D = [[h, ids[k]] for h, k in day]
        links = {}
        seq = [x[1] for x in D]
        for a, b in zip(seq, seq[1:] + seq[:1]):
            if a != b:
                q = t.path([v * 2 for v in L[a][0]["p"][:2]], [v * 2 for v in L[b][0]["p"][:2]])
                if q is None:
                    t.notes.append(trade + ": no way home")
                    return
                links["%d>%d" % (a, b)] = q
        by, late = T.LINES[trade]
        folk.append(dict(id=len(folk) + 1, k=trade, mdl=look({"m": "m", "f": "f", "k": "k"}.get(sex, sex), w), name=nm, day=D, loops=L, links=links,
                         say=rng.sample(by, min(4, len(by))) + rng.sample(T.REGION[r], 1), late=late))
        return folk[-1]

    # ---- who does what
    pan = lambda k: P.get(k)                                                # noqa: E731
    walk = lambda acts, sts, **kw: [stop(s, acts, **kw) for s in sts]       # noqa: E731
    seat = .44
    tea = pan("tea")
    if tea:
        bench = [(tea[0][0], tea[0][1], tea[0][2]), (tea[1][0], tea[1][1], tea[1][2])]
        rest = [[stop(b, [act("t_drink", 16, "h_cup" + ("_red" if i else "")), act("t_drink", 11, "h_cup" + ("_red" if i else ""))], y=seat - .06 * i)] for i, b in enumerate(bench)]
    elif pan("chat2"):
        rest = [[stop(s, talk if i else hear)] for i, s in enumerate(P["chat2"])]
    else:
        rest = [None, None]
    chat = pan("chat")
    gossip = [[stop(s, x)] for s, x in zip(chat, (talk, hear, [act("t_idle", 9), act("nod", 3), act("t_idle", 6), act("laugh", 3)]))] if chat else [None] * 3
    chatb = [[stop(s, x)] for s, x in zip(P["chat2"], (talk, hear))] if pan("chat2") else [None] * 2

    # the sweeper
    if pan("leaves"):
        sp = [P["leaves"][0]] + rng.sample(sides, min(2, len(sides)))
        person("sweeper", rng.choice("mf"), [[5.3, "sweep"], [10, "carry"], [12, "tea"], [13.2, "sweep"], [17.2, "home"]] if rest[0] and pan("s1") else [[5.3, "sweep"], [11.8, "home"], [13.2, "sweep"], [17.2, "home"]],
               dict({"sweep": walk([act("t_sweep", 21, "h_broom")], sp, tool="h_broom", go="t_spear")},
                    **({"carry": [stop(P["s1"][1], [act("talk", 4), act("nod", 3)]), stop(rng.choice(sides), [act("t_carry_stand", 5, "h_tray_greens")], go="t_go")], "tea": rest[0]} if rest[0] and pan("s1") else {})))
    # the water carrier: well, a door, well, another door
    if pan("well") and sides:
        a, b = P["well"][0], rng.sample(sides, min(2, len(sides)))
        fill = [act("t_yoke_stand", 7, "h_yoke_water")]
        loop = []
        for s in b:
            loop += [stop(a, fill, go="t_yoke", tool="h_yoke_water"), stop(s, [act("t_yoke_stand", 6, "h_yoke_water")], go="t_yoke", tool="h_yoke_water")]
        person("water", rng.choice("fm"), [[5.6, "water"], [11.7, "home"], [13.1, "water"], [16.4, "chat"], [18.4, "home"]] if gossip[0] else [[5.6, "water"], [11.7, "home"], [13.1, "water"], [17.6, "home"]],
               dict({"water": loop}, **({"chat": gossip[0]} if gossip[0] else {})))
    # the porter: from the store to the stands and doors
    if pan("stock"):
        what = rng.choice(["wood", "greens", "persimmon", "cloth"])
        to = [x[1] for x in (pan("s1"), pan("s3")) if x][:1] + rng.sample(sides, min(1, len(sides)))
        loop = []
        for s in to:
            loop += [stop(P["stock"][0], [act("t_squat", 4), act("t_load_stand", 3, "h_load_" + what)], go="t_load", tool="h_load_" + what), stop(s, [act("t_load_stand", 4, "h_load_" + what), act("nod", 2)], go="t_go")]
        person("porter", "m", [[6.2, "load"], [12.2, "tea"], [13.0, "load"], [18.2, "tea"], [21.6, "home"]] if rest[1] else [[6.2, "load"], [12.2, "home"], [13.0, "load"], [18.2, "home"]],
               dict({"load": loop}, **({"tea": rest[1]} if rest[1] else {})), w="EP495")
    # the sellers
    cry = [act("t_call", 8), act("t_idle", 7), act("talk", 5), act("nod", 3), act("t_idle", 6)]
    if pan("s1"):
        fishy = any("stand_fish" in p[0] for p in t.props)
        person("fishseller" if fishy else "seller", "f" if rng.random() < .6 else "m", [[6.4, "sell"], [17.8, "home"]], {"sell": [stop(P["s1"][0], cry)]}, w="EP1115" if fishy else None)
    if pan("s2"):
        person("bunseller", "f", [[8.2, "sell"], [22.4, "home"]], {"sell": [stop(P["s2"][0], [act("t_call", 8), act("t_fan", 0) if False else act("t_idle", 6), act("t_stir", 6, "h_ladle"), act("talk", 5)])]}, w="EP576")
    if pan("s3"):
        clothy = any("stand_cloth" in p[0] for p in t.props)
        person("clothseller" if clothy else "seller", "m", [[7.4, "sell"], [18.3, "home"]], {"sell": [stop(P["s3"][0], cry[2:] + cry[:2])]}, w="EP607")
    # someone who goes from stand to stand and bargains, then gossips
    buys = [x[1] for x in (pan("s1"), pan("s2"), pan("s3")) if x]
    if buys:
        b = [stop(s, [act("think", 4), act("talk", 5), act("shrug", 3), act("talk", 4), act("nod", 3)], go="t_carry", tool="h_tray_" + rng.choice(["cloth", "aubergine", "persimmon"])) for s in buys]
        b.append(stop(rng.choice(sides or streets), [act("t_carry_stand", 5, "h_tray_buns")]))
        person("weaver", "f", [[8.6, "shop"], [11.4, "chat"], [13.6, "shop"], [16.6, "chat"], [19.2, "home"]] if gossip[1] else [[8.6, "shop"], [18.2, "home"]],
               dict({"shop": b}, **({"chat": gossip[1]} if gossip[1] else {})))
    # the cook at the kettle
    if pan("pots"):
        person("cook", "f", [[6.0, "cook"], [14.2, "home"], [16.6, "cook"], [20.6, "home"]], {"cook": [stop(P["pots"][0], [act("t_stir", 14, "h_ladle"), act("t_idle", 4), act("t_stir", 9, "h_ladle"), act("nod", 3)])]}, w="EP339")
    # the laundress: tub, line, tub
    if pan("wash"):
        w_ = [stop(P["wash"][0], [act("t_wash", 26), act("t_idle", 4)], go="t_carry", tool="h_tray_cloth")]
        if pan("line"):
            w_.append(stop(P["line"][0], [act("t_hang", 13)]))
        person("laundress", "f", [[6.8, "wash"], [12.0, "home"], [13.6, "wash"], [16.9, "chat"], [18.8, "home"]] if gossip[2] else [[6.8, "wash"], [12.0, "home"], [13.6, "wash"], [18.0, "home"]],
               dict({"wash": w_}, **({"chat": gossip[2]} if gossip[2] else {})), w="EP492")
    # smith or rice-pounder
    if pan("forge"):
        person("smith", "m", [[7.0, "work"], [12.0, "home"], [13.0, "work"], [17.6, "tea"], [22.2, "home"]] if rest[0] else [[7.0, "work"], [12.0, "home"], [13.0, "work"], [17.6, "home"]],
               dict({"work": [stop(P["forge"][0], [act("t_hammer", 17, "h_hammer"), act("t_idle", 5), act("t_hammer", 12, "h_hammer")])]}, **({"tea": rest[0]} if rest[0] else {})), w="EP577")
    elif pan("usu"):
        person("pounder", "m", [[7.0, "work"], [11.8, "home"], [13.0, "work"], [17.6, "home"]], {"work": [stop(P["usu"][0], [act("t_hoe", 18, "h_mallet"), act("t_idle", 5)])]}, w="EP550")
    # Put the Isle of Silk farmers beside the rice cargo on the quay.
    if t.id == "M304":
        for k, (x, z, heading) in enumerate(((45.95, 7.9, -1.7), (49.25, 7.95, -2.92))):
            acts = [act("t_squat", 4), act("t_carry_stand", 8, "h_tray_rice"), act("nod", 2)]
            person("farmer", "mf"[k], [[5.1 + .2 * k, "quay"], [11.6, "home"], [12.8, "quay"], [17.3 + .3 * k, "home"]],
                   {"quay": [stop((x * 2, z * 2, heading), acts)]})
    # fields and water
    for k in range(min(2, len(field))):
        s = field[k::2] or [field[k]]
        a = [act("t_hoe", 18, "h_hoe"), act("t_idle", 4)] if k else [act("t_plant", 17, "h_sprouts"), act("t_plant", 12, "h_sprouts")]
        q = near_edge(t, s[0])
        if q:
            person("farmer", "mf"[k], [[5.1 + .2 * k, "field"], [11.6, "home"], [12.8, "field"], [17.3 + .3 * k, "home"]],
                   {"field": [stop((s[0][0], s[0][1], rng.choice([PI, PI / 2, -PI / 2])), a)]})
            if folk and folk[-1]["k"] == "farmer":
                folk[-1]["loops"][1][0]["edge"] = q
    for k, n in enumerate(("fish", "fish2")):
        if pan(n):
            rod = [act("t_fish", 25, "h_rod")]
            loop = [stop(P[n][0], rod, go="t_yoke" if False else "t_carry", tool="h_tray_fish")]
            person("fisher", "m", [[5.0 + 2 * k, "fish"], [11.5 + k, "home"], [13.4 + k, "fish"], [18.0 + k, "home"]], {"fish": loop}, w=("EP613", "EP1135")[k])
    # the grandmother, then the children
    if pan("play") or gossip[2]:
        where = (tea[2] if tea else None) or (P["play"][0] if pan("play") else None)
        see = next((s for s in order(t, spots_open(t, 2.0), P["play"][0] if pan("play") else None)[:300] if not t.used[int(s[1]), int(s[0])] and t.stand(s[0], s[1])), None)
        if see and pan("play"):
            px, pz = P["play"][0][:2]
            see = (see[0], see[1], math.atan2(px - see[0], pz - see[1]))
            person("granny", "f", [[8.4, "watch"], [12.0, "home"], [13.8, "watch"], [17.0, "home"]], {"watch": [stop(see, [act("t_idle", 10), act("laugh", 3), act("t_idle", 8), act("nod", 3), act("talk", 4)])]}, w="EP1130")
    if pan("play"):
        ring = round_(5, P["play"][0], 5.5, 20)
        ring = sorted(ring, key=lambda s: math.atan2(s[1] - P["play"][0][1], s[0] - P["play"][0][0])) if len(ring) > 2 else ring
        pts = [p for p in ring if math.hypot(p[0] - P["play"][0][0], p[1] - P["play"][0][1]) < 26] or ring
        kite = next((s for s in order(t, spots_open(t, 3.4), P["play"][0]) if s[1] < t.behind and not t.used[int(s[1]), int(s[0])] and t.stand(s[0], s[1])), None)
        for i in range(2):
            tag = [stop(p, [act("laugh", 2) if (j + i) % 2 else act("t_idle", 2)], go="t_chase", run=True) for j, p in enumerate(pts)]
            tag = tag[i * len(tag) // 2:] + tag[:i * len(tag) // 2]
            tops = [stop(P["play"][i], [act("t_play", 12, **({"o": "top_red" if i else "top_blue"})), act("t_squat", 7), act("laugh", 2)])]
            late = [stop((kite[0], kite[1], rng.choice([PI * .8, -PI * .8])), [act("t_kite", 30, "h_spool", o="kite_" + rng.choice(["red", "blue", "gold"]))])] if kite and i == 0 else tops
            person("child", "k", [[7.6, "tag"], [9.4, "tops"], [11.8, "home"], [13.3, "late"], [15.6, "tag"], [17.7, "home"]], {"tag": tag, "tops": tops, "late": late})
    # the monk: prayers at the small shrine morning, noon and evening, alms from door to door between
    if pan("shrine"):
        alms = [stop(s, [act("t_pray", 8), act("rei", 3)]) for s in rng.sample(sides, min(3, len(sides)))] or None
        person("monk" if t.id in TEMPLE or rng.random() < .6 else "pilgrim", "m", [[4.6, "pray"], [7.2, "alms"], [11.6, "pray"], [13.4, "alms"], [16.8, "pray"], [19.6, "home"]],
               {"pray": [stop(P["shrine"][0], [act("t_pray", 24), act("rei_full", 5), act("t_idle", 5)])], "alms": alms}, w="EP1123" if t.id in TEMPLE else "EP685")
        folk and folk[-1]["k"] in ("monk", "pilgrim") and folk[-1].update(mdl=folk[-1]["mdl"])
    # two guards, one post: the relief comes at the hour of the Rooster and at the hour of the Hare
    if pan("post") and not eta:
        a, b = P["post"]
        spear = "h_spear" + ("_blue" if r in ("crab", "crane", "mantis") else "")
        beat = round_(4, a, 14)
        rounds = [stop(s, [act("t_spear_stand", 9 if i else 26, spear)], go="t_spear", tool=spear) for i, s in enumerate(beat)]
        stand = [stop(a, [act("t_spear_stand", 60, spear)], go="t_spear", tool=spear)]
        come = [stop(b, [act("t_greet", 3), act("t_spear_stand", 40, spear)], go="t_spear", tool=spear)]
        for i in range(2):
            on, off = (5.9, 18.1) if i == 0 else (17.7, 6.1)
            p = person("guard", "m", [[on, "come"], [on + .55, "rounds"], [11.0 if i == 0 else 22.0, "stand"], [13.0 if i == 0 else 2.0, "rounds"], [(16.9 if i == 0 else 4.9), "stand"], [off, "home"]],
                       {"rounds": rounds_copy(rounds), "stand": rounds_copy(stand), "come": rounds_copy(come)}, w=GUARD[r] if i == 0 else GUARD2.get(r, GUARD[r]))
            if p:
                p["day"].sort()
                p["mdl"] = GUARD[r] if i == 0 else GUARD2.get(r, GUARD[r])
    # lamplighter and fire watch
    lamps = [s for s in sides] + [(x * 2, z * 2 - 1.6, 0.0) for n, x, _, z, *_ in t.props if "lanterns_poles" in n and not any(math.hypot(x * 2 - a, z * 2 - 1.6 - b) < 2.4 for a, b in t.events)
                                  and (lambda c: c and t.reach[c[1], c[0]])(t.snap(x * 2, z * 2 - 1.6, 1))]
    if lamps:
        ls = sorted(rng.sample(lamps, min(5, len(lamps))))
        beat = round_(3, None, 18) or ls
        person("lamp", "m", [[4.4, "light"], [6.2, "home"], [16.8, "light"], [19.4, "watch"], [23.8, "home"]],
               {"light": [stop(s, [act("t_lamp_stand", 7, "h_lamp"), act("point", 3, None)], go="t_lamp", tool="h_lamp") for s in ls],
                "watch": [stop(s, [act("t_lamp_stand", 10, "h_lamp")], go="t_lamp", tool="h_lamp") for s in beat]}, w="EP553")
    # a couple of night owls on the bench
    if rest[0] and rest[1] and not pan("forge"):
        person("fisher" if salt else "porter", "m", [[18.4, "tea"], [23.4, "home"]], {"tea": rest[0]})
    animals(t, P, rng, opened)
    return folk


def rounds_copy(v):
    return json.loads(json.dumps(v))


def near_edge(t, s):
    """the dry cell a farmer steps down from"""
    c = t.snap(s[0], s[1], 9)
    return [round(c[0] * .5 + .25, 2), round(c[1] * .5 + .25, 2)] if c else None


def dress(t, c1, c2, rng, eta, snow):
    """what makes a street pretty: noren, lanterns by the doors, flowers against the walls"""
    pots = ["pot_narcissus", "pot_camellia", "pot_camellia_white"] if snow else ["pot_chrysanthemum", "pot_camellia", "pot_iris", "pot_morning", "pot_maple"]
    for k, d in enumerate(t.doors):
        x, z = d["x"] * .5, d["z"] * .5
        y = d["y"]
        t.add(("noren_" + (c1 if k % 2 == 0 else c2)), x, z - .16, PI, 0, y=y + (2.3 if d.get("event") is not None else 1.52))   # (above a leaf that swings)
        t.add("chochin" + ("_red" if (k + len(t.id)) % 3 == 0 else ""), x + (.78 if k % 2 else -.78), z - .24, PI, 0, y=y + 1.74)
        porch = not t.walk[max(0, int(d["z"]) - 3):int(d["z"]), int(d["x"])].all()      # a railing before the door: a pot would shut the last gap
        for s in (-1, 1):
            if not porch and rng.random() < (.3 if eta else .72):
                px, pz = d["x"] + s * 2.7, d["z"] - .55
                i, j = int(px), int(pz)
                if t.free[j, i] and not t.used[j, i] and not any(math.hypot(px - a, pz - b) < 2.0 for a, b in t.events) and not t.ways[j, i]:
                    f = np.zeros_like(t.free)
                    f[j, i] = True
                    if t.joined(f):
                        t.solid |= f
                        t.fills |= f
                        t.used |= t.disc(px, pz, 1.2)
                        t.refresh()
                        t.add(rng.choice(pots), px * .5, pz * .5, rng.uniform(-3, 3))


def animals(t, P, rng, opened):
    """hens in a yard, a dog that trots about, a cat on its corner: [kind, look, home point, radius]"""
    t.beasts = []
    spots = [s for s in order(t, [s for s in opened if s[1] < t.behind], None) if not t.used[int(s[1]), int(s[0])]]
    if spots:
        s = spots[0]
        for k in range(rng.choice([3, 4])):
            t.beasts.append(["cock" if k == 0 else "hen", round(s[0] * .5 + rng.uniform(-.6, .6), 2), round(s[1] * .5 + rng.uniform(-.6, .6), 2), 1.5])
        t.used |= t.disc(s[0], s[1], 4)
    cat = [s for s in order(t, spots_front(t, 1.0), None) if not t.used[int(s[1]), int(s[0])] and not t.zone[int(s[1]), int(s[0])]]
    if cat:
        t.beasts.append([rng.choice(["cat", "catgrey"]), round(cat[0][0] * .5, 2), round(cat[0][1] * .5, 2), 0.0])
    dog = [s for s in spots if not t.used[int(s[1]), int(s[0])]]
    if dog:
        a = dog[0]
        b = next((s for s in rng.sample(dog, min(80, len(dog))) if 14 < math.hypot(s[0] - a[0], s[1] - a[1]) < 40 and t.path(a, s) is not None), None)
        if b:
            t.beasts.append([rng.choice(["dog", "dogwhite"]), round(a[0] * .5, 2), round(a[1] * .5, 2), round(b[0] * .5, 2), round(b[1] * .5, 2), t.path(a, b)])


# ------------------------------------------------------------------------------------------------- who must keep the post
def posts(maps):
    out = {}
    text = {n: (PLUG / n).read_text(encoding="utf8", errors="replace") for n in ("RokuganMarkerData.sk", "RokuganPeopleData.sk", "RokuganJournalData.sk", "RokuganQuestData.sk", "RokuganSeamstressData.sk")
            if (PLUG / n).exists()}
    calls = json.dumps([[c for p in e.get("page") or [] for c in p.get("cmdblock") or []] for m, v in maps.items() if m != "_meta" for e in v["event"].values()], ensure_ascii=False)
    for m in TOWNS:
        for k, e in (maps.get(m) or {"event": {}})["event"].items():
            if e.get("moveaction") == "rt_follow" or e["role"] not in ("villager", "clerk", "hotel", "custom") or e.get("mdlid") in (None, "", "CE000"):
                continue
            why = {"clerk": ["shop"], "hotel": ["inn"]}.get(e["role"], [])
            j = json.dumps(e, ensure_ascii=False)
            if '"rvar"' in j or "cmd_script" in j or "cmd_compute" in j:
                why.append("changes or asks the story")
            if e.get("reqs0") or any(p.get("reqs") for p in e.get("page") or []):
                why.append("appears by the story")
            if e.get("marker") or '"quest' in j:
                why.append("quest")
            n = re.findall(r'"name": "([^"*][^"]+)"', j)
            for f, s in text.items():
                if any(q in s for q in set(n) if len(q) > 3):
                    why.append(f[7:-3])
            x, z = e["pos"][0] * .5, e["pos"][2] * .5
            if any(abs(x - a) < 1.6 and abs(z - b) < 1.6 for a, b in MARKS.get(m, [])):
                why.append("marker")
            out.setdefault(m, []).append(dict(event=k.strip("#"), name=(n or [e["name"]])[0], at=[x, z], why=sorted(set(why)) or ["plain villager (keeps the place all the same)"]))
    del calls
    return out


MARKS = {}


def marks():
    """every point the quest lists send the player to"""
    for n in ("RokuganPeopleData.sk", "RokuganQuestData.sk", "RokuganMarkerData.sk", "RokuganSeamstressData.sk"):
        if not (PLUG / n).exists():
            continue
        s = (PLUG / n).read_text(encoding="utf8", errors="replace")
        for m, x, z in re.findall(r'\["(M\d+)", ([0-9.]+), ([0-9.]+), "', s):
            MARKS.setdefault(m, set()).add((float(x), float(z)))
        for m, row in re.findall(r"^\t(M\d+) = (\[\[.*)$", s, re.M):
            if n == "RokuganQuestData.sk" or "QM_NPC" in s[:300]:
                for x, z in re.findall(r"\[([0-9.]+), ([0-9.]+), \[\[", row):
                    MARKS.setdefault(m, set()).add((float(x), float(z)))


def check(t, folk):
    """the promises of the head of this file"""
    bad = []
    for p in folk:
        for i, l in enumerate(p["loops"]):
            if i == 0:
                continue
            for s in l:
                x, z = s["p"][0] * 2, s["p"][1] * 2
                if t.wet[int(z), int(x)]:
                    continue
                if any(math.hypot(x - a, z - b) < 2.2 for a, b in t.events):
                    bad.append("%s stops at an event %s" % (p["k"], s["p"]))
                if t.zone[int(z), int(x)] and p["k"] not in ("water", "porter", "monk", "pilgrim", "lamp", "sweeper", "weaver"):
                    bad.append("%s stops in a kept zone %s" % (p["k"], s["p"]))
    stands = np.zeros((t.d, t.w), bool)
    for p in folk:
        for l in p["loops"][1:]:
            if len(l) == 1 and not t.wet[int(l[0]["p"][1] * 2), int(l[0]["p"][0] * 2)]:
                stands |= t.disc(l[0]["p"][0] * 2, l[0]["p"][1] * 2, .7)
    if not t.joined(stands):
        bad.append("the ways are not 1.5 m wide any more")
    return bad


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    maps = json.loads((PRJ / "data/map.json").read_text(encoding="utf8"))
    index = json.loads((PRJ / "resource/native_environment/index.json").read_text(encoding="utf8"))
    for f in (PRJ / "resource/native_environment/rows").glob("M*.json"):
        index.setdefault(f.stem, json.loads(f.read_text(encoding="utf8")))
    blocks = np.load(HERE / "borders/blocks.npz")
    region = dict(re.findall(r'(M\d+) = "(\w+)"', (PLUG / "RokuganCommonerDyes.sk").read_text(encoding="utf8").split("DYE_MESHES")[0]))
    marks()
    if "--posts" in sys.argv:
        p = posts(maps)
        (STAGE / "townlife_posts.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf8")
        print(sum(map(len, p.values())), "people keep their posts in", len(p), "towns")
    OUT.mkdir(exist_ok=True)
    total = 0
    for m in args or TOWNS:
        if m not in maps or m not in blocks:
            print(m, "is not there")
            continue
        t = Town(m, maps, index, blocks, region.get(m, "crane"), MARKS.get(m, ()))
        t.beasts = []
        from town_market import move, temple_plan
        folk = temple_plan(t, index, blocks, MARKS.get(m, ())) if m == "M365" else plan(t)
        move(t, folk, blocks[m][2])
        cells = [[int(x), int(z)] for z, x in np.argwhere(t.fills)]
        (OUT / (m + ".json")).write_text(json.dumps(dict(map=m, region=t.region, folk=folk, props=t.props, solid=cells, beasts=t.beasts), ensure_ascii=False, separators=(",", ":")), encoding="utf8", newline="\n")
        total += len(folk)
        bad = check(t, folk)
        print(m, t.region, len(folk), "people:", " ".join(p["k"] for p in folk), "|", len(t.props), "things,", len(t.beasts), "animals", "|", "; ".join(t.notes), "| WRONG: " + "; ".join(bad) if bad else "", flush=True)
        if "--picture" in sys.argv:
            picture(t, folk)
    print(total, "people")


def picture(t, folk):
    from PIL import Image, ImageDraw
    K = 10
    im = Image.new("RGB", (t.w * K, t.d * K))
    d = ImageDraw.Draw(im)
    for z in range(t.d):
        for x in range(t.w):
            c = (40, 80, 150) if t.wet[z, x] else (60, 30, 30) if not t.walk[z, x] else (200, 160, 60) if t.fills[z, x] else (110, 70, 70) if t.solid0[z, x] else (100, 116, 100) if t.ways[z, x] else \
                (105, 105, 115) if t.zone[z, x] else (128, 128, 128)
            d.rectangle([x * K, (t.d - 1 - z) * K, x * K + K - 1, (t.d - 1 - z) * K + K - 1], fill=c)
    q = lambda p: (p[0] * 2 * K, (t.d - p[1] * 2) * K)                       # noqa: E731
    for x, z in t.events:
        d.ellipse([x * K - 4, (t.d - z) * K - 4, x * K + 4, (t.d - z) * K + 4], outline=(255, 255, 0))
    for p in t.props:
        x, y = q((p[1], p[3]))
        d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=(255, 200, 80))
    cols = [(255, 80, 80), (80, 255, 80), (90, 160, 255), (255, 120, 255), (120, 255, 255), (255, 255, 255), (255, 160, 60), (190, 255, 60)]
    for i, p in enumerate(folk):
        c = cols[i % 8]
        for l in p["loops"][1:]:
            for k, s in enumerate(l):
                if "w" in s:
                    d.line([q(s["p"])] + [q(w) for w in s["w"]] + [q(l[(k + 1) % len(l)]["p"])], fill=c)
                x, y = q(s["p"])
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=c)
                d.line([x, y, x + math.sin(s["p"][2]) * 12, y - math.cos(s["p"][2]) * 12], fill=c, width=2)
            d.text((q(l[0]["p"])[0] + 5, q(l[0]["p"])[1] - 6), p["k"], fill=c)
    im.save("E:/TravelerStage/scratch/town/shots/plan_%s.png" % t.id)


if __name__ == "__main__":
    main()
