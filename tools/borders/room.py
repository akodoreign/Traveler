"""The roof over a cut-away room: the house's own eaves on its four walls, fitted to the room's size. All else round a room (lane,
garden, the neighbours' houses) is made of the shared pieces."""
import numpy as np

from .kit import ridge, slope
from .mesh import Mesh


def frame(w, d, hn, hw, he, hs, floor, tier, door=None):
    """w x d metres, wall tops, origin at the room's south-west outer corner; tier: an upper floor, with a roof below it instead of a lane"""
    g = Mesh()
    out, dn = 1.7, .85
    # west and east walls: ridge on the wall, tiles falling outward, a short lip inward
    for x, s, h in ((.22, -1, hw), (w - .22, 1, he)):
        a, b = (x, h + .26, .05), (x, h + .26, d + .3)
        e0, e1 = (x + s * out, h - dn, -.75), (x + s * out, h - dn, d + .8)
        slope(g, *((b, a, e0, e1) if s < 0 else (a, b, e1, e0)), n=3)
        i = x - s * .42
        slope(g, *((a, b, (i, h + .03, d), (i, h + .03, .05)) if s < 0 else (b, a, (i, h + .03, .05), (i, h + .03, d))), n=1)
        ridge(g, (x, h + .29, -.05), (x, h + .29, d + .4), .13)
    # north: the front face looks into the room
    z = d + .55
    slope(g, (-.35, hn + .95, z), (w + .35, hn + .95, z), (w + .35, hn - .02, d - .62), (-.35, hn - .02, d - .62), n=3)
    slope(g, (w + .35, hn + .95, z), (-.35, hn + .95, z), (-.35, hn - .4, z + 1.9), (w + .35, hn - .4, z + 1.9), n=3)
    ridge(g, (-.5, hn + 1., z), (w + .5, hn + 1., z), .16)
    # south: a low eave in front of the cut wall
    # (low and outside: whoever stands in the front row stays in view; open where the door is)
    parts = [(0, w)] if door is None or tier else [(0, door[0] - .12), (door[1] + .12, w)]
    for a, b in parts:
        l, r = 1. * (a == 0), 1. * (b == w)
        slope(g, (b + 1.1 * r, hs + .05, -.08), (a - 1.1 * l, hs + .05, -.08), (a - 1.7 * l, hs - .62, -1.35), (b + 1.7 * r, hs - .62, -1.35), n=3)
        slope(g, (a + .1 * l, hs + .05, -.08), (b - .1 * r, hs + .05, -.08), (b - .1 * r, hs + .015, .36), (a + .1 * l, hs + .015, .36), n=1)
        ridge(g, (a, hs + .05, -.08), (b, hs + .05, -.08), .08)
    base = -5.5 if tier else -.2
    for x0, x1, z0, z1, h, f in ((0, .3, 0, d, hw - .1, "w"), (w - .3, w, 0, d, he - .1, "e"), *((a, b, 0, .3, hs - .05, "sew") for a, b in parts), *([] if len(parts) < 2 else [(parts[0][1], parts[1][0], 0, .3, floor - .04, "s")])):
        g.box("plaster", x0 - .02, x1 + .02, base, h, z0 - .02, z1, s=2., faces=f)
    for x in np.linspace(.1, w - .1, max(2, round(w / 2.2))):
        if len(parts) > 1 and parts[0][1] - .1 < x < parts[1][0] + .1:
            continue
        g.box("wood", x - .09, x + .09, base, hs - .1, -.12, 0, s=1.5, faces="swe")
    if tier:                                                                # the roof of the floor below
        y = floor - 1.1
        slope(g, (w + .2, y, 0), (-.2, y, 0), (-3.4, y - 1.6, -3.6), (w + 3.4, y - 1.6, -3.6))
        slope(g, (0, y, d + 1.5), (0, y, 0), (-3.4, y - 1.6, -3.6), (-3.4, y - 1.6, d + 2.5))
        slope(g, (w, y, 0), (w, y, d + 1.5), (w + 3.4, y - 1.6, d + 2.5), (w + 3.4, y - 1.6, -3.6))
        for s, x in ((-1, 0), (1, w)):
            ridge(g, (x, y + .1, 0), (x + s * 3.4, y - 1.45, -3.6), .12)
    else:                                                                   # a stone footing and a boarded step
        g.box("stone", -.25, w + .25, -.3, floor - .55, -.3, .1, s=2., faces="swet")
        c = w * .5 if door is None else sum(door) / 2
        g.box("wood", c - 1.6, c + 1.6, -.2, floor - .5, -1.5, -.3, s=1.5)
        if door:
            g.box("wood", door[0] - .1, door[1] + .1, -.2, floor - .04, -.75, 0, s=1.5)
    return g


def lot(look):
    """the ground round a house, 90 x 70 metres, a little uneven in colour"""
    from .land import noise
    g = Mesh()
    mat, col, lane = look
    X, Z = np.meshgrid(np.linspace(-45, 45, 46), np.linspace(-35, 35, 36))
    n = noise(X, Z, 77, 5.)[..., None] - .5 + .5 * (noise(X, Z, 78, 2.2)[..., None] - .5)
    C = np.asarray(col, float) * (1 + .30 * n)
    pos = np.stack((X, np.zeros_like(X), Z), -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(35), np.arange(45), indexing="ij")
    q = (i * 46 + j).ravel()
    g.tris(mat, pos, np.concatenate((np.c_[q, q + 46, q + 47], np.c_[q, q + 47, q + 1])), pos[:, [0, 2]] * (.3, -.3), C.reshape(-1, 3))
    return g
