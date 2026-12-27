"""Seat the Egg Caves' calcite on the rendered rock instead of the block collision tops."""
import json
import re
import struct

import numpy as np

from cave_mouths import ENV, TYPES, read


def triangles(model):
    pm = read(model + ".pm").decode()
    b = read(re.search(r'modeldata = "([^"]+)"', pm)[1])
    off = 14
    for _ in range(b[9]):
        role, dt, _, width, _, _, _, count = struct.unpack_from(">6BII", b, off)
        off += 14
        if role == 0:
            xyz = np.frombuffer(b, TYPES[dt][0], count*width, off).reshape(count, width).astype(float)
        off += count * width * TYPES[dt][1]
    groups = b[off+4]
    off += 5
    for _ in range(groups):
        _, _, _, dt, size, count = struct.unpack_from(">4BII", b, off)
        yield xyz[np.frombuffer(b, TYPES[dt][0], count, off+12).reshape(-1, 3)]
        off += size + 16


def heights(mesh, pts):
    """Vertical intersections with all visible surfaces. Both windings count."""
    high = np.full(len(pts), -np.inf)
    for a, b, c in mesh:
        u, v = b-a, c-a
        det = u[0]*v[2] - u[2]*v[0]
        if abs(det) < 1e-9:
            continue
        x, z = pts[:, 0]-a[0], pts[:, 1]-a[2]
        s, t = (x*v[2]-z*v[0])/det, (z*u[0]-x*u[2])/det
        inside = (s >= -1.e-6) & (t >= -1.e-6) & (s+t <= 1.000001)
        np.maximum(high, a[1]+s*u[1]+t*v[1], out=high, where=inside)
    return high


def nearby(mesh, x, z, radius):
    return mesh[(mesh[:, :, 0].min(1) <= x+radius) & (mesh[:, :, 0].max(1) >= x-radius)
                & (mesh[:, :, 2].min(1) <= z+radius) & (mesh[:, :, 2].max(1) >= z-radius)]


def disk(radius):
    # The rim encloses the foot at every angle, including mirrored instances.
    a = np.arange(24) * (np.pi/12)
    ring = radius * np.stack([np.cos(a), np.sin(a)], axis=1)
    return np.vstack([[0., 0.], ring*.5, ring])


def seat(mesh, x, z, size, taken):
    t = nearby(mesh, x, z, 5)
    foot = disk(size*.76)
    moves = np.mgrid[-16:17, -16:17].reshape(2, -1).T * .25
    moves = moves[np.linalg.norm(moves, axis=1) <= 4.01]
    centers = moves + [x, z]
    samples = centers[:, None, :] + foot
    h = heights(t, samples.reshape(-1, 2)).reshape(len(moves), -1)
    orig = h[len(moves)//2, 0]
    lo, hi = h.min(1), h.max(1)
    # Prefer a level patch nearby. Stay on the same ridge, away from the path.
    cost = (hi-np.where(np.isfinite(lo), lo, 0.)) + .08*np.linalg.norm(moves, axis=1)
    cost[lo < orig-.5] = np.inf
    for px, pz, scale in taken:
        cost[np.linalg.norm(centers-[px, pz], axis=1) < .76*(scale+size)+.12] = np.inf
    best = cost.argmin()
    assert np.isfinite(cost[best]), (x, z)
    X, Z = centers[best]
    return float(X), round(float(lo[best])-.035, 3), float(Z), round(float(hi[best]-lo[best]), 3)



# Keep the authored anchors stable across repeated builds.
ANCHORS = {
    "M131": [(34.25, 1.25), (37.75, 11.75), (23.25, 15.25), (53.75, 24.25), (51.25, 24.75)],
    "M132": [(34.25, 1.25), (20.75, 7.75), (58.25, 10.25), (39.25, 16.25), (24.75, 19.75),
             (22.25, 20.25), (49.75, 20.25), (16.25, 21.75), (59.75, 22.75), (53.75, 24.25)],
    "M133": [(24.75, 19.75), (35.25, 31.75), (34.75, 11.25)],
}


def ridge_rows(d):
    return [r for r in d["placements"] if r[0] == "scorp2_m_egg_calcite" and r[1] < 64 and r[2] > 1.5]


def tremor_wall(room):
    """The painted cave's alcove is on the rock shelf west of event 10.

    Keep the approach bare. The shelf is at 2.15 m on the rendered mesh,
    far below its collision column. The lid and base share one bind pose.
    """
    sealed = [
        ["ryozo_slab", 20.44, 2.28, 12.76, 1.43, .28],
        ["ryozo_slab", 20.61, 2.66, 13.11, 1.06, -.61],
        ["ryozo_shard", 20.28, 2.55, 12.7, .91, .22],
    ]
    chest = [20.50, 2.158, 12.79, .68, -.13]
    open_ = [
        ["coffer_base", *chest], ["coffer_lid", *chest],
        ["ryozo_shard", 20.18, 2.12, 12.34, .42, -.57],
        ["ryozo_shard", 20.77, 2.115, 12.37, .31, .69],
    ]
    rows = [r for r in room.get("storyPlacements", [])
            if not any(test["lvar"] == "G056" for test in r["reqs"])]
    for claimed, poses in ((False, sealed), (True, open_)):
        for pose in poses:
            rows.append(dict(pose=pose, reqs=[dict(lvar="G056", op="==", rvar=claimed)]))
    room["storyPlacements"] = rows


def settle(maps):
    tremor_wall(maps["M131"])
    for mid, anchors in ANCHORS.items():
        d = maps[mid]
        mesh = np.concatenate(list(triangles(d["terrain"])))
        rows = ridge_rows(d)
        assert len(rows) == len(anchors), (mid, rows)
        taken = []
        for row, (x, z) in zip(rows, anchors):
            X, Y, Z, relief = seat(mesh, x, z, row[4], taken)
            assert (row[1], row[3]) in [(x, z), (X, Z)], (mid, row)
            row[1:4] = [X, Y, Z]
            taken.append((X, Z, row[4]))
            print(mid, x, z, X, Y, Z, relief)


if __name__ == "__main__":
    path = ENV / "index.json"
    maps = json.loads(path.read_bytes())
    settle(maps)
    path.write_bytes(json.dumps(maps, ensure_ascii=False, indent=2).encode())
