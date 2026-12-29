"""Check market scenery, its active runtime mesh and six walk-in entrances.

Run with --engine for in-game Z interactions and walking across the thresholds.
The broader town checks live in test_market_week.py.
"""
from pathlib import Path
import json
import math
import sys

import numpy as np
import human_fit as hf


ENV = "resource/native_environment/"
DOORS = (
    ("M396", 118, 52, 19, "M683"),
    ("M396", 117, 94, 19, "M682"),
    ("M362", 92, 92, 20, "M671"),
    ("M375", 131, 107, 20, "M677"),
    ("M379", 139, 119, 21, "M680"),
    ("M457", 79, 40, 16, "M991"),
)
# The fourth merchant stands above a projection from the south wall.
SHOPS = ((70.5, 23.5, 70), (79.5, 23.5, 79), (88.5, 23.5, 88), (96.25, 24.5, 97))


def support(faces, x, z, ceiling):
    """Highest triangle beneath a prop at (x,z), ignoring vertical faces."""
    a, b, c = faces.transpose(1, 0, 2)
    u, v = b-a, c-a
    det = u[:, 0]*v[:, 2] - u[:, 2]*v[:, 0]
    ok = abs(det) > 1e-9
    det[~ok] = 1
    dx, dz = x-a[:, 0], z-a[:, 2]
    s = (dx*v[:, 2] - dz*v[:, 0])/det
    t = (dz*u[:, 0] - dx*u[:, 2])/det
    y = a[:, 1] + s*u[:, 1] + t*v[:, 1]
    return y[ok & (s >= 0) & (t >= 0) & (s+t <= 1) & (y <= ceiling)].max()


def check():
    maps = json.loads((hf.PROJECT / "data/map.json").read_bytes())
    scenery = hf.table("native_environment/index.json")
    grid = np.load(Path(__file__).parent / "borders/blocks.npz")
    town = hf.PROJECT / "plugin/rokugan/townlife"
    for mid, event, x, z, dest in DOORS:
        portal = maps[mid]["event"][f"#{event}#"]
        px, _, pz, _ = portal["pos"]
        assert px == x and dest in str(portal)
        assert pz > z and grid[mid][3, z:pz+1, x].all(), (mid, dest)
        row = town / (mid + ".json")
        if row.exists():
            solid = json.loads(row.read_bytes())["solid"]
            assert not any(bx == x and z <= bz <= pz for bx, bz in solid), (mid, dest)
    tree = scenery["M396"]["placements"][10]
    assert "maple" in tree[0]
    ground = grid["M396"][:, int(2*tree[3]), int(2*tree[1])]
    assert ground[3] and abs(ground[0]*.5-tree[2]) < .05
    footing = next(p for p in scenery["M365"]["placements"] if p[0] == "kamen_temple_footing")
    base = hf.Mesh(hf.read(ENV + footing[0] + ".mdl")).points[:, 1] + footing[2]
    assert base.min() <= 1.5 and base.max() >= 2
    assert grid["M365"][3, 17:25, int(2*footing[1])].all()

    # Use the live pack resolver. A stale packed border must fail even when
    # the correctly baked file exists as a loose overlay.
    mesh = hf.Mesh(hf.read(ENV + "bdr_M364.mdl"))
    assert np.isfinite(mesh.points).all() and len(mesh.faces) == 2
    rock = mesh.points[np.unique(mesh.faces[0])]
    paving = mesh.points[np.unique(mesh.faces[1])]
    market = scenery["M364"]["placements"]
    for n, (x, z, sx) in enumerate(SHOPS):
        event = maps["M364"]["event"][f"#{4+n}#"]
        assert event["pos"][::2] == [sx, 25] and grid["M364"][3, int(z), int(x)]
        canopy = market[12+2*n]
        assert "merchant_awning" in canopy[0] and abs(canopy[1] - (sx+.5)*.5) < .1
        stand = market[13+2*n if n < 3 else 27]
        assert "mask_" in stand[0] and math.cos(stand[5]) < -.97
        assert abs(stand[1]-canopy[1]) < .6 and 13.7 <= stand[3] <= 15
    floors = mesh.points[mesh.faces[1]]
    for i in (39, 42, 45, 48, 51, 56):
        name, x, y, z, scale, _ = market[i]
        prop = hf.Mesh(hf.read(ENV + name + ".mdl")).points
        bottom = y + prop[:, 1].min()*scale
        assert abs(support(floors, x, z, 2.1) - bottom) < .005, name
        centre = rock[(abs(rock[:, 0]-x) < .95) & (abs(rock[:, 2]-z) < .9)]
        assert len(centre) and centre[:, 1].max() < bottom, name
    for i in (152, 153, 154, 155):
        _, x, y, z, *_ = market[i]
        distance = np.linalg.norm(paving-[x, y, z], axis=1)
        assert distance.min() < .16, i
    for i in (19, 24, 25, 27, 28):
        _, x, y, z, *_ = market[i]
        assert abs(support(floors, x, z, 3.0) - y) < .005, i
    print("Market stands, shop bases, banner fixtures, maple, temple stairs and six door approaches passed.")


def engine():
    import playbot
    steps = ["wait 1800", "goto 54.5 31.5 5000", "pos"]
    for x, z, sx in SHOPS:
        steps += [f"goto {x} {z} 10000", f"face {sx+.5} 25.5", "wait 220", "tap z",
                  "wait 125", "pos", "wait 2800", "pos"]
    steps += ["goto 104.5 33.5 8600", "pos", "goto 126.5 37.5 14500", "pos"]
    for mid, _, x, z, dest in DOORS:
        steps += [f"warp {mid} {x} {z}", "wait 2250", "hold up 1100",
                  f"untilmap {dest} 9000", "wait 900", "pos"]
    name = "market_clearance"
    _, late = playbot.launch(name, "M364", 54, 30, steps, lead="P105", vars_="G861", lv="20",
                             choice="1,1,1,1,1,1", secs=255, quiet=True, hidden=True)
    log = (Path(__file__).resolve().parents[1] / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log
    for bad in ("BOT STUCK", "BOT NOT", "Exception in thread", "Throwed", " threw "):
        assert bad not in log, bad
    for seller in ("Ichiro Itami", "Togashi Sumi", "Bayushi Shiruko", "Yasuki Kasamashi"):
        assert "[RT] MSG " + seller in log, seller
    for *_, dest in DOORS:
        assert "BOT reached " + dest in log, dest
    print("Spoke to all four market sellers, reached the shrine and walked through six doors.")


if __name__ == "__main__":
    check()
    if "--engine" in sys.argv:
        engine()
