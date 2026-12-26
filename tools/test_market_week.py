"""Check stalls, customer and vendor routes, town access and the live weekly planner.

Run python tools/test_market_week.py, or add --static to skip the engine.
"""
from collections import Counter
from itertools import pairwise
import json
import math
from pathlib import Path
import random
import sys
import tempfile

import numpy as np

import town_life as life
import town_market as market


def walks(row):
    for p in row["folk"]:
        loops = p["loops"]
        for loop in loops:
            if len(loop) > 1:
                for a, b in pairwise(loop + loop[:1]):
                    yield [a["p"], *a["w"], b["p"]]
        for key, path in p["links"].items():
            a, b = map(int, key.split(">"))
            yield [loops[a][0]["p"], *path, loops[b][0]["p"]]
    for pet in row["beasts"]:
        if pet[0].startswith("dog"):
            yield [pet[1:3], *pet[5], pet[3:5]]


def check_market(t, row, tiles, stats):
    street = market.streets(t, tiles)
    solid = np.zeros_like(t.free)
    for x, z in row["solid"]:
        solid[z, x] = True
    stalls = np.zeros_like(t.free)
    occupied = np.zeros_like(t.free)
    # Door-mounted curtains and lanterns hang over the front step.
    ground_props = [p for p in row["props"] if not p[0].split("/")[-1].startswith(("noren_", "chochin"))]
    assert not (market.outline(t, ground_props) & street).any(), t.id
    edge, tall = market.clearance(t, street)
    racks = [p for p in ground_props if p[0].split("/")[-1].startswith(("dryline_", "rack_", "lanterns_", "nobori_"))]
    assert not (market.outline(t, racks) & tall).any(), t.id
    rz, rx = np.nonzero(street)
    vendors, buyers = [], []
    for p in row["folk"]:
        if p["k"].endswith("seller"):
            vendors.append(p["loops"][1][0]["p"])
        if p["k"] in ("sweeper", "porter", "weaver"):
            buyers.extend(s["p"] for loop in p["loops"][1:] for s in loop)
    assert len(vendors) == 3
    count = 0
    for i, (name, x, _, z, angle, *_) in enumerate(row["props"]):
        if not name.startswith("/resource/town/stand_"):
            continue
        kind = name.split("stand_")[-1]
        dx, dz = -round(math.sin(angle)), -round(math.cos(angle))
        layout = life.spec("fishes" if kind == "fish" else kind, "blue", "red", random.Random(0))
        cells = t.footprint(layout, 2*x, 2*z, math.atan2(dx, dz))
        assert not (cells & (~solid | stalls | street | t.zone | t.ways | ~t.free)).any(), (t.id, name)
        assert len(set(t.top[cells])) == 1
        stalls |= cells
        a, b = int(x*2), int(z*2)
        # The full group including the front curtain/lantern, not just the counter.
        assert not (market.outline(t, row["props"][i:i+len(layout["props"])]) & edge).any()
        road = next(n for n in range(2, 8) if street[b+dz*n, a+dx*n])
        sx, sz = a - 2*dx, b - 2*dz
        assert ((rx - sx)**2 + (rz - sz)**2).min() == (road+2)**2, (t.id, name)
        assert all(t.free[b+dz*n, a+dx*n] for n in range(1, road+1)), t.id
        if tiles[sz, sx] in market.MEADOW:
            stats["meadow sellers"] += 1
        else:
            # M285's only grass is a planted garden in the snow.
            assert t.id == "M285" or not np.isin(tiles[t.free0], market.MEADOW).any(), t.id
            stats["other verges"] += 1
        stats[f"facing ({dx}, {dz})"] += 1
        assert row["props"][i+1][1:5] == row["props"][i][1:5]
        sellers = [s for s in vendors if math.dist(s[:2], (x-dx, z-dz)) < .01]
        customers = [s for s in buyers if math.dist(s[:2], (x+dx, z+dz)) < .01]
        assert len(sellers) == 1 and customers, (t.id, name, sellers, customers)
        assert math.cos(sellers[0][2]-angle) < -.999
        assert all(math.cos(c[2]-angle) > .999 for c in customers)
        for sx, sz, _ in [*sellers, customers[0]]:
            mask = t.disc(2*sx, 2*sz, .7)
            assert not (mask & (occupied | solid | t.zone | ~t.free)).any()
            occupied |= mask
        stats["customer stops"] += len(customers)
        count += 1
    assert count == 3
    t.solid |= solid
    t.refresh()
    assert t.joined(occupied)
    assert not life.check(t, row["folk"]), (t.id, life.check(t, row["folk"]))
    if t.id == "M304":
        handlers = [p for p in row["folk"] if p["k"] == "farmer"]
        assert len(handlers) == 2
        for person in handlers:
            job = person["loops"][1][0]
            x, z, _ = job["p"]
            assert "edge" not in job and not street[int(2*z), int(2*x)]
            assert any(a.get("t") == "h_tray_rice" for a in job["a"])
            for link, path in person["links"].items():
                a, b = map(int, link.split(">"))
                assert not market.nearby([person["loops"][a][0]["p"], *path, person["loops"][b][0]["p"]], t.wet)
    for path in walks(row):
        assert not market.nearby(path, stalls), (t.id, path)
        stats["paths"] += 1
    stats["stalls"] += count


def engine():
    import playbot
    mids = sorted(f.stem for f in life.OUT.glob("M*.json"))
    script = Path(__file__).with_suffix(".sk").read_text(encoding="utf8")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "schedule.sk"
        path.write_text(script.replace("__MAP_IDS__", json.dumps(mids)), encoding="utf8")
        playbot.launch("market_week", "M511", *playbot.block("M511", 32, 32),
                       ["wait 1200", "evalf " + str(path), "wait 500"],
                       lead="P103", vars_="G000", quiet=True, hidden=True, secs=90)
    log = (life.HERE.parent / "_art/preview/bot/market_week/log.txt").read_text(errors="replace")
    for line in log.splitlines():
        if "[MARKET]" in line or "Exception in thread" in line or "Throwed" in line:
            print(line)
    assert "[MARKET] 103 maps, 1242 residents, 390 deliveries" in log
    assert "BOT finished" in log and "Exception in thread" not in log


def main():
    read = lambda p: json.loads(p.read_bytes())
    maps = read(life.PRJ / "data/map.json")
    index = read(life.PRJ / "resource/native_environment/index.json")
    for f in (life.PRJ / "resource/native_environment/rows").glob("M*.json"):
        index.setdefault(f.stem, read(f))
    blocks = np.load(life.HERE / "borders/blocks.npz")
    life.marks()
    stats = Counter()
    for mid in life.TOWNS:
        row = read(life.OUT / (mid + ".json"))
        t = life.Town(mid, maps, index, blocks, row["region"], life.MARKS.get(mid, ()))
        check_market(t, row, blocks[mid][2], stats)
    print(stats)
    assert stats["stalls"] == 195 and stats["customer stops"] == 324
    if "--static" not in sys.argv:
        engine()


if __name__ == "__main__":
    main()
