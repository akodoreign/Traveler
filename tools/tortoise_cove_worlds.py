"""Collision and event fittings for the Tortoise Cove environment."""

import numpy as np

POOLS = ((52.2, 26.8, 5.1, 3.2), (64.4, 14.6, 4.8, 2.7), (78.1, 32.0, 5.4, 3.1))
MAIN = ((28, 21), (49, 21), (49, 19), (63, 19), (63, 24), (83, 24),
        (83, 27), (100, 27), (100, 23), (112, 23), (112, 33), (131, 33))
SPURS = (((63, 24), (63, 34), (65, 34)), ((83, 24), (84, 24), (84, 26)),
         ((92, 27), (92, 34), (95, 34)), ((100, 23), (98, 23), (98, 22)))
CHAMBERS = ((43., 21., 13.8, 7.9), (59., 20., 13.9, 11.3),
            (79., 25.4, 16.7, 11.9), (99., 26.1, 14.3, 13.2), (117.8, 31.5, 8.1, 6.5))
BORES = {"M319": ((28, 49, 20, 24), (45, 78, 12, 32), (78, 102, 23, 28),
                   (86, 90, 14, 24), (97, 99, 21, 23)),
         "M320": ((28, 41, 16, 20),)}
CLAY_LOTS = {(59, 24): (47, 15), (62, 24): (47, 27),
             (59, 27): (77, 18), (62, 27): (77, 21)}


def fit_tide_cave(m, ev, gm):
    z, x = np.indices(m.hgt.shape, dtype=float)
    grade = np.zeros(m.hgt.shape, dtype=bool)
    for cx, cz, rx, rz in CHAMBERS:
        d = ((x-cx)/rx)**2 + ((z-cz)/rz)**2
        erosion = .042*np.sin(x*.53+z*.39) + .023*np.cos(x*.27-z*.73)
        grade |= d < 1. + erosion
    lane = np.zeros(m.hgt.shape, dtype=bool)
    for points in (MAIN, *SPURS):
        for (a, b), (c, d) in zip(points, points[1:]):
            assert a == c or b == d
            lane |= (x >= min(a,c)-2) & (x <= max(a,c)+2) & (z >= min(b,d)-2) & (z <= max(b,d)+2)
    grade |= lane
    for cx, cz, rx, rz in ((46., 30.5, 5.4, 8.1), (72., 14.5, 5.4, 8.1), (95., 39., 6.5, 7.3)):
        grade[((((x-cx)/rx)**2 + ((z-cz)/rz)**2) < 1.) & ~lane] = False
    grade[:, :35] = lane[:, :35]
    grade[:, 124:] = lane[:, 124:]
    m.hgt[:] = 16
    m.blk[:] = gm.STONE
    m.hgt[grade] = 2
    m.blk[grade] = gm.STONEW
    for cx, cz, rx, rz in POOLS:
        pool = ((((x-cx)/rx)**2 + ((z-cz)/rz)**2) < .83) & grade & ~lane
        m.hgt[pool] = 1
        m.blk[pool] = gm.WATER
    for key in ("#3#", "#4#", "#5#", "#6#", "#81#", "#82#"):
        cx, cy, cz, _ = ev.ev[key]["pos"]
        assert m.hgt[cz, cx] == cy-1, (key, cx, cz)
    m.objs = [o for o in m.objs if not (o.get("t") in ("fill", "blk") and o.get("blk") == gm.STONE)]
    m.walls = [(a, b) for a, b in m.walls if not (0 <= a < m.w and 0 <= b < m.d and grade[b, a])]
    m.walls.extend((int(a), int(b)) for b, a in np.argwhere(m.blk == gm.WATER))
    m.walls.extend((a, b) for a in range(28, 35) for b in (18, 24))
    m.walls.extend((a, b) for a in range(124, 132) for b in (30, 36))
    assert ev.ev["#2#"]["pos"] == [103, 3, 19, 1]
    ev.ev["#2#"]["pos"] = [128, 3, 33, 1]
    assert ev.ev["#83#"]["pos"] == [130, 3, 33, 1]
    ev.ev["#83#"]["mdl"]["r"][3:6] = [1.4, 1.5, .8]


def fit_painted_cave(m, gm):
    m.hgt[m.blk == gm.STONE] = 16
    for x0, x1, z0, z1 in BORES[m.mid]:
        m.rect(x0, z0, x1-x0+1, z1-z0+1, gm.SAND, 2)
        m.walls = [(x, z) for x, z in (m.walls or []) if not (x0 <= x <= x1 and z0 <= z <= z1)]
    if m.mid == "M319":
        for obj in m.objs:
            origin = (obj["x"], obj["z"])
            if obj["t"] == "fill" and origin in CLAY_LOTS:
                obj["x"], obj["z"] = CLAY_LOTS[origin]
            if obj["t"] == "fb" and obj["fbtype"] == 3 and origin == (98, 25):
                obj["z"] = 22
        m.objs = [obj for obj in m.objs if obj["t"] != "fb" or obj["fbtype"] != 20]
