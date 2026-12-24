"""Finds trees, rocks and props that are sunk into houses, walls or each other on every map (user 2026-12-23: "i see a treee
inbedded in the house in shiro ikkomo . do a quick scan for other things like this with it.").

    python -E tools/check_placement.py --dump        # ask the game for every map's blocks and free blocks (one game window)
    python -E tools/check_placement.py [MAP ...]     # report
    python -E tools/check_placement.py --json F      # also write the findings

What counts as solid: the drawn building and wall models of a map (their true triangles, turned and scaled as the game
does it) and, where the block map is drawn, its blocks. A thing is reported when
  house   part of its foot (the lowest third: trunk or body) lies under a building's roof or inside a wall
  crown   its foot is free but much of the whole thing is inside a building (leaves at a roof edge are not reported)
  blocks  its foot stands in a column of drawn blocks that rises well above it
  twin    two trees / two props whose feet share most of the same ground
A report is not yet a fault: lanterns, jars and planters stand against walls and under eaves on purpose, groves overlap, a chest
on a shelf or a lamp on a table shares its ground, and leaves may brush a wall. Look at the picture before moving anything.
"""
import json
import os
import re
import sys
import zlib
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parent.parent
PROJ = REPO / "_tools/rpgcobo-tool/project"
ENVD = PROJ / "resource/native_environment"
DUMP = REPO / "_art/preview/place_dump.bin"
sys.path.insert(0, str(REPO / "_art/sources/environment3d/scorpion-rework"))
import env_io  # noqa: E402

CELL = .25                                                                  # metres per cell of the solid grid

# ------------------------------------------------------------------------------------------------- what a model is
TREE = re.compile(r"pine|maple|birch|willow|cherry|juniper|mulberry|persimmon|matsu|zelkova|cedar|smi_prop_(ancient|carved)|"
                  r"thunder_prop_ancient")
NOT_TREE = re.compile(r"machiya|torii|bench|home|hamlet|shelter|sign|_cav|log|stump|gate|table|lantern|cargo")
BUILDING = re.compile(r"_town$|gatehouse|cottage|minka|machiya|courtyard_hall|storehouse|shrine_hall|_shop$|porch_shop|teashop|"
                      r"tea_house|workshop|_hut|kura$|_shed|granary|memorial_hall|judges_pavilion|plaster_wall|forge$|"
                      r"market_house|silk_exchange|curtain|service_buildings|market_buildings|joinery|_home$|observatory|"
                      r"^mini_yard_|palisade|_wall$|watchtower$|outpost|barbican|rest_shelter|boatmans_shelter|"
                      r"drop_soup|kamen_street_gateway|village_hokora|sea_shrine|spirit_shrine|^bdp_(house|shop|wing|turret|low|wall)_")
# drawn ground, rooms round their own floor, water, far things: never a solid a thing can be sunk into
IGNORE = re.compile(r"_ground|^mini_room_|^mini_castle_|^cm_|gravel_floor|porchtail|_banner|pennon|_sign$|_board$|foundation|"
                    r"flame|spatter|_water|_surf|ensign|boardwalk|pier_|wharf|quay|banks|deck|tent_flap|_trim$|curtain_gate|^bd[rh]|^bdt_cliff|"
                    r"^bdp_(lot|lamp)")
# plants and dressing meant to grow against walls, lie flat, or stand in water
SOFT = re.compile(r"grass|flowers|reed|iris|seedling|rice_shoots|herb|poppy|lilies|moss|bracken|_mat$|bedding|pebbles|lava|"
                  r"crust|shore_talus|cliff|rock_folds|fractured_crag|cave_|calcite|buttress|vault|slab|hatch|stair|"
                  r"ladder|bridge|rope|net$|drain|curb|doors?_|bracket|finial|ridge_end|hearth|brazier|incense|bowl|kettle|"
                  r"scroll|council_table|_lamp$|iron_lamp|mask|shoji|screen|curtain|hanging|cloth")
ROCK = re.compile(r"boulder|stones?$|_stones|cut_rock|garden_stone|spires|organ|outcrop|rocks|cairn")


def kind(name):
    if IGNORE.search(name):
        return None
    if BUILDING.search(name):
        return "building"
    if TREE.search(name) and not NOT_TREE.search(name):
        return "tree"
    if SOFT.search(name):
        return None
    return "rock" if ROCK.search(name) else "prop"


# ------------------------------------------------------------------------------------------------- the data
def environment():
    return json.loads((ENVD / "index.json").read_text(encoding="utf-8"))


def borders():
    return json.loads((ENVD / "borders.json").read_text(encoding="utf-8"))


def dump():
    """every map's blocks (a 64-bit column per cell) and free blocks, read by the game itself"""
    sys.path.insert(0, str(REPO / "tools"))
    import playbot as pb
    sk = r'''
local bb = ByteBuffer(); bb.endian = 0;
foreach( mid, r in ::conf.map){
	if( mid.slice( 0, 1) != "M") continue;
	try{
		local ref = ::getResource( "/data/mapdata/%S.bw" % mid);
		if( !ref) continue;
		local bw = ObjectInput.decode( ref.loadData()), W = bw.w, D = bw.d, H = bw.h, rows = [];
		foreach( fb in bw.collectFreeBlocks( IRect3D( 0,0,0, W,H,D), [])){
			local br = fb["br"];
			rows.append( [fb.x, fb.y, fb.z, fb.rot, fb["fbtype"], fb["fbparam"], br.x, br.y, br.z, br.w, br.h, br.d]);
		}
		bb.putt( "@" .. mid);
		bb.puti( W); bb.puti( D); bb.puti( H);
		for( local z = 0; z < D; z++) for( local x = 0; x < W; x++){
			local lo = 0, hi = 0, id = 0;
			for( local y = 0; y < H && y < 64; y++){
				local b = bw.blockat( x, y, z) & 0xffff;
				if( !b) continue;
				id = b;
				if( y < 32) lo = lo | (1 << y); else hi = hi | (1 << (y - 32));
			}
			bb.puti( lo); bb.puti( hi); bb.putb( id & 255); bb.putb( (id >>> 8) & 255);
			bb.putb( bw.bmp && bw.bmp.get( x, z) ? 1 : 0);
		}
		local s = encodeJSON( rows);
		bb.puti( length( s));
		for( local i = 0; i < length( s); i += 30000) bb.putt( s.substring( i, Math.min( i + 30000, length( s))));
		suspend();
	}catch( ex){ printf( "[RT] BOT dump %S failed %S\n", mid, "" .. ex); }
}
bb.pos = 0;
::Rokugan.updWrite( skGetCodebase() .. "/tmp/bot/place_dump.bin", bb);
printf( "[RT] BOT dump done\n");
'''
    d = os.path.join(pb.TOOL, "tmp", "bot")
    os.makedirs(d, exist_ok=True)
    script = os.path.join(d, "placedump.sk")
    open(script, "w", newline="\n").write(sk)
    out = os.path.join(pb.TOOL, "project", "tmp", "bot", "place_dump.bin")
    if os.path.exists(out):
        os.remove(out)
    pb.launch("place_dump", "M472", 91, 28, ["wait 1200", "evalf tmp/bot/placedump.sk", "wait 1500"], "", secs=500)
    os.remove(script)
    DUMP.parent.mkdir(parents=True, exist_ok=True)
    os.replace(out, DUMP)
    print(DUMP, DUMP.stat().st_size)


def worlds():
    b = DUMP.read_bytes()
    p, out = 0, {}
    cell = np.dtype([("lo", "<u4"), ("hi", "<u4"), ("id", "<u2"), ("bmp", "u1")])

    def text():
        nonlocal p
        n = int.from_bytes(b[p:p + 2], "little")
        r = b[p + 2:p + 2 + n]
        p += 2 + n
        return r

    while p < len(b):
        mid = text().decode()[1:]
        W, D, H = np.frombuffer(b, "<i4", 3, p)
        p += 12
        c = np.frombuffer(b, cell, W * D, p).reshape(D, W)
        p += int(W * D) * cell.itemsize
        n = int.from_bytes(b[p:p + 4], "little")
        p += 4
        s = b""
        while len(s) < n:
            s += text()
        out[mid] = dict(W=int(W), D=int(D), H=int(H), bmp=c["bmp"], id=c["id"], fb=json.loads(s),
                        occ=c["lo"].astype(np.uint64) | (c["hi"].astype(np.uint64) << np.uint64(32)))
    return out


# ------------------------------------------------------------------------------------------------- shapes
_SHAPE = {}


def shape(name):
    """(points on the model's surface, local metres, evenly by area; lowest y; height) or None if it can't be read"""
    if name not in _SHAPE:
        try:
            parts = env_io.model(name)
            v = parts[0][0].astype(float)
            t = np.concatenate([p[1] for p in parts])
        except (FileNotFoundError, KeyError, AssertionError, zlib.error):
            _SHAPE[name] = None
            return None
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        total = area.sum()
        if total <= 0:
            _SHAPE[name] = None
            return None
        big = kind(name) == "building"
        n = int(min(400000, max(4000, total / (CELL * CELL) * 6))) if big else 1500
        rng = np.random.default_rng(1)
        i = rng.choice(len(t), n, p=area / total)
        r1, r2 = np.sqrt(rng.random(n)), rng.random(n)
        pts = a[i] * (1 - r1)[:, None] + b[i] * (r1 * (1 - r2))[:, None] + c[i] * (r1 * r2)[:, None]
        used = v[np.unique(t)]
        _SHAPE[name] = (pts, float(used[:, 1].min()), float(np.ptp(used[:, 1])))
    return _SHAPE[name]


def turn(pts, x, y, z, size, yaw):
    c, s = np.cos(yaw), np.sin(yaw)
    q = pts * size
    return np.stack((q[:, 0] * c + q[:, 2] * s + x, q[:, 1] + y, -q[:, 0] * s + q[:, 2] * c + z), 1)


class Solid:
    """the tops of the building models, per cell of ground"""

    def __init__(self, W, D):
        self.W, self.D = int(W / 2 / CELL), int(D / 2 / CELL)
        self.top = np.full((self.D, self.W), -1e9)
        self.who = np.full((self.D, self.W), -1, np.int32)
        self.names = []

    def add(self, name, pts):
        k = len(self.names)
        self.names.append(name)
        ix, iz = (pts[:, 0] // CELL).astype(int), (pts[:, 2] // CELL).astype(int)
        m = (ix >= 0) & (iz >= 0) & (ix < self.W) & (iz < self.D)
        ix, iz, y = ix[m], iz[m], pts[m, 1]
        order = np.argsort(y)                                               # the highest point of a cell is written last
        ix, iz, y = ix[order], iz[order], y[order]
        higher = y > self.top[iz, ix]
        self.top[iz[higher], ix[higher]] = y[higher]
        self.who[iz[higher], ix[higher]] = k

    def inside(self, pts, base):
        """for each point: the index of the building it is inside (under its top, which stands 1 m or more above the
        thing's own base), else -1"""
        ix, iz = (pts[:, 0] // CELL).astype(int), (pts[:, 2] // CELL).astype(int)
        m = (ix >= 0) & (iz >= 0) & (ix < self.W) & (iz < self.D)
        out = np.full(len(pts), -1, np.int32)
        ix, iz, y = ix[m], iz[m], pts[m, 1]
        t = self.top[iz, ix]
        out[m] = np.where((t > base + 1.0) & (y < t - .08), self.who[iz, ix], -1)
        return out


def block_share(w, pts, base):
    """the share of the points that are inside a drawn block, counting only columns that rise 1.5 m or more above the base"""
    bx, by, bz = (pts[:, 0] * 2).astype(int), np.floor(pts[:, 1] * 2).astype(int), (pts[:, 2] * 2).astype(int)
    m = (bx >= 0) & (bz >= 0) & (bx < w["W"]) & (bz < w["D"]) & (by >= 0) & (by < 64)
    if not len(pts):
        return 0.0
    occ = w["occ"][bz[m], bx[m]]
    here = (occ >> by[m].astype(np.uint64)) & np.uint64(1)
    above = occ >> np.uint64(max(0, int(base * 2) + 3))
    return float(((here != 0) & (above != 0)).sum()) / len(pts)


# ------------------------------------------------------------------------------------------------- one map
FB_ROCK = {17, 18, 19}


def things(mid, row, w):
    """[(source, index, model, kind, world points, base y, height)]; also the solid grid of the map"""
    solid = Solid(w["W"], w["D"])
    out = []
    hidden = bool(row.get("hideStockScenery"))
    for src, rows in (("placements", row.get("placements", [])), ("borders", borders_rows.get(mid, {}).get("m", []))):
        for i, p in enumerate(rows):
            k = kind(p[0])
            if src == "borders" and k not in ("building", "tree"):
                continue
            sh = k and shape(p[0])
            if not sh:
                continue
            pts, lo, h = sh
            q = turn(pts, p[1], p[2], p[3], p[4], p[5])
            if k == "building":
                solid.add(p[0], q)
            else:
                out.append((src, i, p[0], k, q, p[2] + lo * p[4], h * p[4]))
    if not hidden:                                                          # the engine's own trees and rocks are drawn
        rng = np.random.default_rng(2)
        for i, f in enumerate(w["fb"]):
            if f[4] != 20:
                continue
            x, y, z, bw, bh, bd = f[6] / 2, f[7] / 2, f[8] / 2, f[9] / 2, f[10] / 2, f[11] / 2
            r = rng.random((600, 3))
            q = np.stack((x + bw * (.2 + .6 * r[:, 0]), y + bh * r[:, 1], z + bd * (.2 + .6 * r[:, 2])), 1)
            out.append(("fb", i, "fb20_%d" % f[5], "rock" if f[5] in FB_ROCK else "tree", q, y, bh))
    return out, solid, hidden


def foot(t):
    _, _, _, k, q, base, h = t
    low = q[:, 1] < base + max(.25, h * (.3 if k == "tree" else .6))
    return q[low] if low.any() else q


def scan(mid, row, w):
    out, solid, hidden = things(mid, row, w)
    found = []
    for t in out:
        src, i, name, k, q, base, h = t
        f = foot(t)
        c = f.mean(0)
        a, b = solid.inside(f, base), solid.inside(q, base)
        fa, fb = float((a >= 0).mean()), float((b >= 0).mean())
        bs = 0.0 if hidden else block_share(w, f, base)
        why = None
        if fa > (.25 if k == "tree" else .9) and (k == "tree" or fb > .8):
            why, share, who = "house", fa, a
        elif k == "tree" and fb > .3:
            why, share, who = "crown", fb, b
        elif bs > (.3 if k == "tree" else .45) and src == "placements":
            why, share, who = "blocks", bs, None
        if why:
            into = "blocks" if who is None else solid.names[np.bincount(who[who >= 0]).argmax()]
            found.append(dict(map=mid, src=src, i=i, model=name, kind=k, why=why, share=round(share, 2),
                              foot=round(fa, 2), body=round(fb, 2), at=[round(float(c[0]), 2), round(float(base), 2),
                                                                        round(float(c[2]), 2)], into=into))
    # feet sharing the same ground
    feet = []
    for t in out:
        if t[0] == "borders":
            continue
        f = foot(t)
        cells = set(zip((f[:, 0] // CELL).astype(int), (f[:, 2] // CELL).astype(int)))
        feet.append((t, cells, float(f[:, 0].mean()), float(f[:, 2].mean())))
    for n, (t, cells, x, z) in enumerate(feet):
        for u, other, x2, z2 in feet[n + 1:]:
            if abs(x - x2) > 2 or abs(z - z2) > 2 or abs(t[5] - u[5]) > 1.0:
                continue
            both = len(cells & other) / max(1, min(len(cells), len(other)))
            near = np.hypot(x - x2, z - z2)
            pair = {t[3], u[3]}
            if (pair == {"tree"} and near < .6) or (pair != {"tree"} and both > .7 and near < .25) \
                    or (pair in ({"tree", "prop"}, {"tree", "rock"}) and near < .35):
                found.append(dict(map=mid, src=t[0], i=t[1], model=t[2], kind=t[3], why="twin", share=round(both, 2),
                                  near=round(float(near), 2), at=[round(x, 2), round(float(t[5]), 2), round(z, 2)],
                                  into="%s#%s:%d" % (u[2], u[0], u[1])))
    return found


borders_rows = {}


def main():
    args = sys.argv[1:]
    if "--dump" in args:
        dump()
        return
    out_json = None
    if "--json" in args:
        j = args.index("--json")
        out_json = args[j + 1]
        del args[j:j + 2]
    if not DUMP.exists():
        dump()
    borders_rows.update(borders())
    env, ws = environment(), worlds()
    found = []
    maps = args or sorted(ws)
    for mid in maps:
        found += scan(mid, env.get(mid, {}), ws[mid])
    for f in found:
        print("%(map)s %(why)-6s %(src)s#%(i)d %(model)s -> %(into)s share %(share).2f at %(at)s" % f)
    print(len(maps), "maps scanned;", len(found), "findings")
    if out_json:
        Path(out_json).write_text(json.dumps(found))


if __name__ == "__main__":
    main()
