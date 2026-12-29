"""Set the market and workshops beside the road without rerolling the town.

The regular planner chooses each resident, location, day's activities and looks.
Before export, move whole groups (including props, worker and visiting stops)
together, then reroute walks which meet the new obstacles.
"""
from functools import lru_cache
from itertools import pairwise
import json
import math
import re

import numpy as np

from borders import world
from borders.land import ROAD

PI = math.pi
DIRECTIONS = ((0, 1), (0, -1), (1, 0), (-1, 0))
MEADOW = (34, 66)


def streets(t, tiles):
    """Keep a continuous lane across changes in paving, bridges and plazas."""
    roads = np.isin(tiles, list(ROAD))
    if t.id == "M417":  # the whole square uses road tiles, except the central alley
        roads[:] = False
        roads[14:20] = True
    elif t.id == "M416":  # half the town is paved. The street passes the shops at z=10m.
        roads[24:] = False
    elif not roads.any():  # M365: cliffside temple with an unmarked pedestrian path
        return t.ways.copy()
    else:
        # A through street can turn into unmarked dirt the entire way across
        # the town (M267), and change back to stone at the other end.
        sides = roads[:, 0] & roads[:, -1]
        # Some roads end at the lawn. Keep the actual edge of the grass.
        if t.id == "M315":  # door-to-exit route across the island's grassy back lane
            roads[sides] = True
        else:
            roads[sides] |= ~np.isin(tiles[sides], MEADOW)
        if t.id in ("M202", "M297"):
            roads[18:22] = True
    return roads & t.free0


def shoulder(t, street):
    """One extra half-metre for the blended edge of the road and tall props."""
    edge = street.copy()
    if t.id != "M365":
        for dx, dz in DIRECTIONS:
            edge |= np.roll(street, (dz, dx), axis=(0, 1))
    return edge


@lru_cache(None)
def bounds(path):
    """Use the full model bounds including the awning, flags and goods."""
    raw = world.read(path.lstrip("/") + ".pm").decode("utf8")
    x, _, z, w, _, d = json.loads(re.search(r"bnd\s*=\s*(\[.*?\])", raw).group(1))
    scale = .0140625 if path.startswith("/resource/town/") else 1.0
    return (abs(x) + w)*scale, (abs(z) + d)*scale


def outline(t, props):
    area = np.zeros_like(t.free)
    for name, x, _, z, yaw, *_ in props:
        a, b = bounds(name)
        c, s = abs(math.cos(yaw)), abs(math.sin(yaw))
        w, d = a*c + b*s, b*c + a*s
        area |= t.rect(2*(x-w), 2*(z-d), 2*(x+w), 2*(z+d))
    return area


def clearance(t, street):
    # At the normal field camera angle a line of washing can hide the road
    # despite standing just outside it. Keep tall furnishings further back.
    edge = shoulder(t, street)
    tall = edge.copy()
    if t.id != "M365":
        for d in range(2, 5):
            tall[:-d] |= street[d:]
    return edge, tall


def groups(t, folk, edge, tall):
    """Select provisional groups to move. Retain the actual props and all their visitors."""
    points = {}
    for person in folk:
        for loop in person["loops"][1:]:
            for stop in loop:
                points.setdefault(tuple(stop["p"][:2]), {})[id(stop)] = stop
    for i, layout, x, z, h, stops in t.groups:
        props = t.props[i:i+len(layout["props"])]
        stall = props[0][0].startswith("/resource/town/stand_")
        keep_clear = tall if props[0][0].split("/")[-1].startswith(("dryline_", "lanterns_", "rack_", "nobori_")) else edge
        if not stall and not (outline(t, props) & keep_clear).any():
            continue
        if props[0][0].endswith("lanterns_poles"):
            stops = [(x, z-1.6, 0)]
            layout = dict(layout, stops=[(0, .8, PI)])
        visits = [list(points.pop((round(sx*.5, 2), round(sz*.5, 2)), {}).values())
                  for sx, sz, _ in stops]
        if stall:
            assert len(visits[0]) == 1 and visits[1], (t.id, props)
            layout = dict(layout, stops=[(0, -1, 0), (0, 1, PI)])
        yield i, layout, x, z, h, visits, stall, keep_clear


def ward_lawn(t, tiles):
    return "M631" <= t.id <= "M652" and tiles[36, 74] in MEADOW


def sites(t, street, tiles, reserved, prefer, placed):
    """Rank sites with the nearest edge of the road directly ahead of the seller."""
    blocked = ~t.free | t.zone | reserved | ~t.reach.astype(bool)
    candidates = []
    grass = np.isin(tiles, MEADOW)
    zz, xx = np.nonzero(~blocked & ~street & ~t.ways)
    rz, rx = np.nonzero(street)
    for dx, dz in DIRECTIONS:
        x, z = xx, zz
        safe = np.ones(len(x), bool)
        for a, b in ((0, 1), (0, 2), (0, -1), (0, -2), (1, 0), (-1, 0)):
            u, v = x + a * dz + b * dx, z - a * dx + b * dz
            safe &= ~blocked[v, u] & (t.top[v, u] == t.top[z, x])
            if b < 2:
                safe &= ~street[v, u]
        x, z = x[safe], z[safe]
        for d in range(2, 8):
            u, v = x + d * dx, z + d * dz
            inside = (u >= 1) & (u < t.w - 1) & (v >= 1) & (v < t.d - 1)
            x, z, u, v = (a[inside] for a in (x, z, u, v))
            ok = t.free[v, u] & (t.top[v, u] == t.top[z, x])
            front = street[v, u]
            frontage = street[v - dx, u + dz] & street[v + dx, u - dz]
            for k in np.flatnonzero(ok & front):
                a, b = int(x[k]), int(z[k])
                sx, sz = a - 2*dx, b - 2*dz
                if ((rx-sx)**2 + (rz-sz)**2).min() < (d+2)**2:
                    continue
                cost = 3 * abs(d - 3) + (0 if frontage[k] else 12)
                cost += .15 * math.hypot(a + .5 - prefer[0], b + .5 - prefer[1])
                if dx:
                    # In grass plazas use both side roads to keep the torii visible.
                    cost += -25 if ward_lawn(t, tiles) and grass[b, a] else 25
                if not grass[sz, sx]:
                    cost += 100
                if not grass[b, a]:
                    cost += 20
                if placed:
                    cost += max(0, 15 - min(math.hypot(a - q, b - r) for q, r, _ in placed))
                    if all(dz == face for _, _, face in placed):
                        cost += 35
                candidates.append((cost, a, b, dx, dz))
            keep = ok & ~front
            x, z = x[keep], z[keep]
    for _, a, b, dx, dz in sorted(candidates):
        yield a+.5, b+.5, math.atan2(dx, dz)


def work_sites(t, street, reserved, oldx, oldz, heading):
    z, x = np.nonzero(t.free & t.reach.astype(bool) & ~(street | reserved | t.zone | t.ways))
    costs = np.hypot(x + .5 - oldx, z + .5 - oldz)
    for i in costs.argsort():
        yield float(x[i])+.5, float(z[i])+.5, heading
        yield float(x[i])+.5, float(z[i])+.5, heading - PI
        if t.id == "M365":
            yield float(x[i])+.5, float(z[i])+.5, heading - PI / 2


def turn_to(angle):
    return (angle + PI) % (2 * PI) - PI


def arrange(t, i, layout, ax, az, heading, stall):
    f, r = math.sin(heading), math.cos(heading)
    for j, (_, u, v, y, _, turn) in enumerate(layout["props"]):
        # The counter's skirt and low side of its awning are at local -Z.
        yaw = heading + turn + (PI if stall and j < 2 else 0)
        yield [t.props[i+j][0], round(ax*.5 + r*u + f*v, 3), round(t.height(ax, az) + y, 3),
               round(az*.5 - f*u + r*v, 3), round(turn_to(yaw), 3)]


def move(t, folk, tiles):
    street = streets(t, tiles)
    edge, tall = clearance(t, street)
    moving = list(groups(t, folk, edge, tall))
    old_stops, new_stops, furniture = set(), set(), set()
    for i, layout, x, z, h, visits, _, _ in moving:
        t.fills &= ~t.footprint(layout, x, z, h)
        furniture.update(range(i, i + len(layout["props"])))
        old_stops.update(id(s) for group in visits for s in group)
    t.solid = t.solid0 | t.fills
    t.refresh()
    t.stood[:] = False
    reserved = outline(t, [q for i, q in enumerate(t.props) if i not in furniture])
    for p in folk:
        for loop in p["loops"]:
            for s in loop:
                if id(s) in old_stops:
                    continue
                x, z, _ = s["p"]
                reserved |= t.disc(2*x, 2*z, 1.35)
                if len(loop) == 1 and loop is not p["loops"][0]:
                    t.stood |= t.disc(2*x, 2*z, .7)
    for beast in t.beasts:
        reserved |= t.disc(2*beast[1], 2*beast[2], 1.8)
        if beast[0].startswith("dog"):
            reserved |= t.disc(2*beast[3], 2*beast[4], 1.8)
    # Leave a walk-through in the middle of the torii on the ward lawns.
    if ward_lawn(t, tiles):
        reserved[24:50, 72:76] = True
        reserved[40:50, 69:79] = True
    placed = []
    obstacles = np.zeros_like(street)
    for i, layout, x, z, h, visits, stall, keep_clear in moving:
        t.used = reserved
        options = (sites(t, street, tiles, reserved, (x, z), placed) if stall
                   else work_sites(t, street, reserved, x, z, h))
        blocked = keep_clear | reserved | ~t.free | t.zone
        for ax, az, heading in options:
            props = list(arrange(t, i, layout, ax, az, heading, stall))
            area = outline(t, props)
            if (area & blocked).any():
                continue
            got = t.fits(layout, ax, az, heading)
            if not got:
                continue
            fill, stops = got
            if (fill & street).any():
                continue
            stood = t.stood.copy()
            for sx, sz, _ in stops:
                stood |= t.disc(sx, sz, .7)
            if not t.joined(fill | stood):
                continue
            if stall:
                placed.append((ax, az, round(math.cos(heading))))
            t.stood = stood
            t.fills |= fill
            t.solid |= fill
            t.refresh()
            obstacles |= fill
            reserved |= area
            t.props[i:i+len(props)] = props
            for group, (sx, sz, turn) in zip(visits, stops):
                reserved |= t.disc(sx, sz, 1.8)
                for s in group:
                    s["p"] = [round(sx*.5, 2), round(sz*.5, 2), round(turn_to(turn), 2)]
                    new_stops.add(tuple(s["p"]))
            break
        else:
            raise ValueError(f"{t.id}: no site for {t.props[i][0]}")
    if t.id == "M365":
        new_stops.update(tuple(s["p"]) for person in folk for loop in person["loops"] for s in loop)
    reroute(t, folk, new_stops, obstacles)



def nearby(path, mask):
    """Sample all straight segments, including the first and last few steps."""
    for start, end in zip(path, path[1:]):
        n = int(math.dist(start[:2], end[:2]) * 10) + 1
        for k in range(n + 1):
            x = start[0] + (end[0] - start[0]) * k/n
            z = start[1] + (end[1] - start[1]) * k/n
            if mask[int(z*2), int(x*2)]:
                return True
    return False


def reroute(t, folk, moved, obstacles):
    mask = obstacles.copy()
    for dx, dz in DIRECTIONS:
        mask |= np.roll(obstacles, (dz, dx), axis=(0, 1))

    def walk(start, end, old):
        if tuple(start) not in moved and tuple(end) not in moved and not nearby([start, *old, end], mask):
            return old
        route = t.path([v*2 for v in start[:2]], [v*2 for v in end[:2]])
        if route is not None and nearby([start, *route, end], obstacles):
            route = t.path([v*2 for v in start[:2]], [v*2 for v in end[:2]], include_approach=True)
        # Bench seats are inside their own collision cells.
        check = obstacles.copy()
        for x, z, *_ in (start, end):
            check[int(z*2), int(x*2)] = False
        if route is None or nearby([start, *route, end], check):
            raise ValueError(f"{t.id}: obstructed path {start} to {end}")
        return route

    for p in folk:
        loops = p["loops"]
        for loop in loops:
            for a, b in pairwise(loop + loop[:1]):
                if "w" in a:
                    a["w"] = walk(a["p"], b["p"], a["w"])
        for key, path in p["links"].items():
            a, b = map(int, key.split(">"))
            p["links"][key] = walk(loops[a][0]["p"], loops[b][0]["p"], path)
    for beast in t.beasts:
        if beast[0].startswith("dog"):
            beast[5] = walk(beast[1:3], beast[3:5], beast[5])


def temple_plan(t, index, blocks, marks):
    # Keep the procedural cast and their existing day schedules when the
    # temple and its offering stand move down to the market.
    import copy
    import town_life as life
    env = copy.deepcopy(index[t.id])
    env["doors"][0]["z"] = 12.882
    for q in env["placements"]:
        if q[0].endswith("_shrine_offering_stand"):
            q[1], q[3] = 31.75, 12.25
    source = life.Town(t.id, {t.id: t.map}, {t.id: env}, blocks, t.region, marks)
    source.beasts = []
    folk = life.plan(source)
    t.groups, t.props, t.beasts = source.groups, source.props, source.beasts
    t.fills, t.behind = source.fills, source.behind
    dz = t.doors[0]["z"]*.5 - source.doors[0]["z"]*.5
    for p in t.props:
        if p[0].endswith(("noren_red", "chochin")) and p[3] > 12.5:
            p[3] = round(p[3] + dz, 3)
    # Move the relief guards and lamp stop off the new stoop and offering stand.
    for p in folk:
        p["loops"][0][0]["p"][1] = round(t.doors[0]["z"]*.5 - .85, 2)
        for loop in p["loops"][1:]:
            for s in loop:
                if p["k"] == "guard" and s["p"][:2] == [31.25, 9.75]:
                    s["p"] = [29.75, 9.25, -3.14]
                if p["k"] == "lamp" and s["p"][:2] == [32.25, 12.25]:
                    s["p"] = [31.75, 11.25, 0.0]
    return folk
