"""Keep trees away from border buildings and root them on actual skirt triangles."""
from math import cos, sin, hypot, tau

import numpy as np


# Half extents and front/back bounds in the unrotated frame of pieces.py.
ROOF = {
    "house": (3.54, -3.05, 2.58), "shop": (4.50, -3.32, 2.43),
    "turret": (3., -3., 3.), "wing": (6.1, -4.1, 4.1),
    "gallery": (6.1, -2.7, 2.7), "gate": (3.79, -1.63, 1.85),
}
CROWN = {"birch": 1., "cedar": 1.67, "cherry": 1.44, "darkcedar": .85,
         "deadcedar": 1.08, "maple": 1.2, "matsu": 1.34, "pine": 1.18,
         "smicedar": 2.05, "smimatsu": 1.94, "autumn": 1.53,
         "snowpine": 1.72, "willow": 1.82}


def meshes(g):
    """Use the same 1/128 metre grid as the SMDL exporter."""
    for pos, _, _, _, tri, _ in g.parts.values():
        verts = np.rint(np.concatenate(pos)*128)/128
        yield verts[np.concatenate(tri)]


def soil_height(geometry):
    parts = list(geometry)
    if not parts:
        return lambda x, z: None
    tri = np.concatenate(parts).astype(float)
    p = tri[:, 0]
    a, b = tri[:, 1]-p, tri[:, 2]-p
    n = np.cross(a, b)
    # No cliff edges or skirts facing away from the sky.
    good = n[:, 1] > np.linalg.norm(n, axis=1)*.84
    p, a, b, d = p[good], a[good], b[good], -n[good, 1]
    lo, hi = tri[good].min(1), tri[good].max(1)

    def sample(x, z):
        k = np.flatnonzero((x >= lo[:, 0]) & (x <= hi[:, 0]) & (z >= lo[:, 2]) & (z <= hi[:, 2]))
        dx, dz = x-p[k, 0], z-p[k, 2]
        u = (dx*b[k, 2]-dz*b[k, 0])/d[k]
        v = (dz*a[k, 0]-dx*a[k, 2])/d[k]
        y = p[k, 1]+u*a[k, 1]+v*b[k, 1]
        hit = y[(u >= -1e-6) & (v >= -1e-6) & (u+v <= 1.000001)]
        if len(hit):
            return float(hit.max())

    return sample


def plant(buildings, trees, ground):
    """Try clear ground behind the same house. Never move buildings or query mutable game state."""
    bounds = []
    for name, x, y, z, scale, turn, *_ in buildings:
        if name.startswith("bdh_"):
            w, d = (float(u)/10 for u in name.split("_")[1:3])
            bounds.append((x+w/2, z, 1., 0., w/2+.65, -1.45, d+.65, "room"))
            continue
        if not name.startswith("bdp_"):
            continue
        key = name.split("_")[1]
        if key in ROOF:
            w, front, back = ROOF[key]
        elif key in ("wall", "low"):
            w, front, back = 3.02, -.55, .55
        else:
            continue
        bounds.append((x, z, cos(turn), sin(turn), w*scale, front*scale, back*scale, key))
    if not bounds:
        return trees

    def clear(x, z, r):
        for X, Z, c, s, w, front, back, key in bounds:
            u = (x-X)*c-(z-Z)*s
            v = (x-X)*s+(z-Z)*c
            gap = hypot(max(0., abs(u)-w), max(0., front-v, v-back))
            if gap < (.31 if key in ("wall", "low") else r):
                return False
        return True

    pending, kept = [], {}
    for i, row in enumerate(trees):
        parts = row[0].split("_")
        radius = CROWN.get(parts[1], 0.)*row[4] if parts[0] == "bdt" else 0.
        if radius and not clear(row[1], row[3], radius):
            pending.append((i, row, radius))
        else:
            kept[i] = row
    if not pending:
        return trees
    # The neighbours around cutaway rooms share one flat lot.
    lot = next((p for p in buildings if p[0].startswith("bdp_lot_")), None)
    sample = (lambda x, z: lot[2]+.1) if lot else soil_height(ground)
    offsets = [(r*cos(j*tau/18), r*sin(j*tau/18)) for r in (.4, .8, 1.2, 2.3, 3.4, 4.6, 5.8, 7.)
               for j in range(18)]
    for i, row, radius in pending:
        for dx, dz in offsets:
            x, z = round(row[1]+dx, 2), round(row[3]+dz, 2)
            if not clear(x, z, radius):
                continue
            if any((x-p[1])**2+(z-p[3])**2 < 2.1**2 for p in kept.values()):
                continue
            y = sample(x, z)
            if y is not None and abs(y-.1-row[2]) <= .65:
                kept[i] = [row[0], x, round(y-.1, 2), z, *row[4:]]
                break
    return [kept[i] for i in sorted(kept)]
