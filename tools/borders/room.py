"""The roof over a cut-away room: the house's own eaves on its four walls, fitted to the room's size. All else round a room (lane,
garden, the neighbours' houses) is made of the shared pieces."""
import numpy as np

from .kit import ridge, slope
from .mesh import Mesh


def frame(w, d, hn, hw, he, hs, floor, tier, door=None, historical=False):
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

    # M208, M217 and M218 share this cutaway plan. The floor slopes down
    # to y=.75 at the inside edge of the south wall. The wall starts at y=1.
    # Back the joint with a recessed plinth and sill facing into the room.
    study = (w, d, hn, hw, he, hs, floor, tier, door) == (16, 7.5, 4, 3.5, 3.5, 1.5, 1, False, None)
    if study:
        g.box("stone", .27, w - .27, .4, 1.018, .305, .491, s=1.8)
        g.box("wood", .30, w - .30, .742, .829, .483, .538, s=1.5)
        g.box("wood", .30, w - .30, .984, 1.070, .485, .549, s=1.5)
        g.box("wood", .30, w - .30, 1.390, 1.457, .485, .539, s=1.5)
        for x in np.linspace(2.33, w - .49, 9)[1:]:
            g.box("wood", x - .042, x + .042, .725, 1.477, .474, .565, s=1.5)

    hall = (not historical and (hn, hw, he, hs, floor, tier, door) == (4, 3.5, 3.5, 1.5, 1, False, None)
            and (w, d) in ((20, 9), (13, 6.5), (8, 5.5), (12, 6), (15, 6.5), (10, 5), (9, 5),
                           (11, 5.5), (9, 4.5)))
    # Emit the hall foundation before its added trim to keep the original
    # stone courses when the C++ builder varies adjacent blocks.
    if hall:
        g.box("stone", -.25, w + .25, -.3, floor - .55, -.3, .1, s=2., faces="swet")
    if study or hall:
        # Match both faces of the entry to the west-side lanterns.
        c = 1.75
        # Show the base of the paired shutters beneath the existing eave.
        g.box("wood", c - .92, c + .92, .735, 1.009, .525, 1.003, s=1.5)
        for x in (c - .83, c + .83):
            g.box("wood", x - .078, x + .078, .718, 1.488, .49, .591, s=1.5)
            g.box("ridge", x - .088, x + .088, 1.31, 1.382, .518, .603, s=.66)
        for a, b in ((c - .735, c - .02), (c + .02, c + .735)):
            g.box("plaster", a, b, 1.063, 1.399, .527, .558, s=1.)
            for x in (a, (a + b) / 2, b):
                g.box("wood", x - .017, x + .017, 1.037, 1.429, .55, .59, s=1.)
            g.box("wood", a, b, 1.214, 1.247, .553, .592, s=1.)
    if tier:                                                                # the roof of the floor below
        y = floor - 1.1
        slope(g, (w + .2, y, 0), (-.2, y, 0), (-3.4, y - 1.6, -3.6), (w + 3.4, y - 1.6, -3.6))
        slope(g, (0, y, d + 1.5), (0, y, 0), (-3.4, y - 1.6, -3.6), (-3.4, y - 1.6, d + 2.5))
        slope(g, (w, y, 0), (w, y, d + 1.5), (w + 3.4, y - 1.6, d + 2.5), (w + 3.4, y - 1.6, -3.6))
        for s, x in ((-1, 0), (1, w)):
            ridge(g, (x, y + .1, 0), (x + s * 3.4, y - 1.45, -3.6), .12)
    else:                                                                   # a stone footing and a boarded step
        if not hall:
            g.box("stone", -.25, w + .25, -.3, floor - .55, -.3, .1, s=2., faces="swet")
        if study or hall:
            # A boarded landing and three shallow steps at the same west entrance.
            g.box("wood", c - 1.18, c + 1.18, -.18, .49, -.67, -.1, s=1.5)
            for i in range(3):
                z, y = -1.50 + i * .28, .103 + i * .128
                g.box("stone", c - 1.21, c + 1.21, -.09, y, z + .035, z + .28, s=1.8)
                g.box("wood", c - 1.235, c + 1.235, y, y + .048, z, z + .291, s=1.5)
            for x in (c - 1.10, c + 1.10):
                g.box("wood", x - .054, x + .054, .461, 1.303, -.38, -.245, s=1.5)
        elif (door and door[1] - door[0] == 1 and floor == 1 and hs == 1.5):
            # Boarded shop steps. The outside lane sits 2 cm below the origin,
            # and the lintel skirts only leave 1.24 m between the eaves.
            # Keep the top at the original sill, the lower landing wider.
            c = sum(door) / 2
            for i in range(6):
                z = -1.50 + i * .25
                y = -.02 + (i + 1) * .98 / 6
                half = (1.49, 1.40, 1.31, .598, .598, .598)[i]
                # Extend each stone to the next riser. The third riser
                # carries both sides of the landing on one solid base.
                back = -.30 if i == 2 else min(0., z + .286)
                bottom = .42 if i >= 3 else -.15
                g.box("stone", c - half + .036, c + half - .036,
                      bottom, y - .05, z + .036, back, s=1.8, faces="nsew")
                g.box("wood", c - half, c + half, y - .05, y,
                      z, z + .25 if i == 2 else back, s=1.5)
                # Capped pegs, inset from either end and below ankle height.
                for side in (-1, 1):
                    x = c + side * (half - .093)
                    g.box("ridge", x - .012, x + .012, y, y + .002,
                          z + .086, z + .11, s=.57)
            # Back the first narrow riser at the corner between the
            # landing and the stairs so no light passes through the mitre.
            g.box("wood", c - .598, c + .598, .42, .47, -.75, -.68, s=1.5)
            for a, b in ((c - 1.31, c - .598), (c + .598, c + 1.31)):
                for z in (-.75, -.525):
                    g.box("wood", a, b, .42, .47, z, z + .225, s=1.5)
        else:
            c = w * .5 if door is None else sum(door) / 2
            g.box("wood", c - 1.6, c + 1.6, -.2, floor - .5, -1.5, -.3, s=1.5)
            if door:
                g.box("wood", door[0] - .1, door[1] + .1, -.2, floor - .04, -.75, 0, s=1.5)

    # The ground along the southern edge slopes 25 cm below the
    # bottom of these rooms' cut wall. Set the support behind the
    # inner face so the original floor and approach remain visible.
    if ((hn, hw, he, hs, floor) == (4, 3.5, 3.5, 1.5, 1) and door is None
            and (w, d) in (
                (20, 9), (20, 8.5), (23, 9.5), (21, 9.5),
                (13, 6.5), (16, 6.5), (19, 7.5), (8, 5.5),
                (10, 6.5), (11, 5.5), (12, 6), (15, 6.5),
                (10, 5), (9, 5), (9, 4.5), (13, 5.5))):
        skirt = True
    else:
        # Rooms opening on the lane use two short panels. Stop 1 cm
        # shy of each jamb and leave the entire doorway clear.
        skirt = ((hn, hw, he, hs, floor) == (3.5, 3, 3, 1.5, 1)
                 and door is not None and not tier
                 and (w, d) in (
                     (23, 8.5), (10, 6), (14, 8.5), (15, 8.5), (12, 8.5), (17, 8.5),
                     (13, 8.5), (11, 8.5), (15, 9.5)))
    if skirt:
        for a, b in parts:
            left, right = (.28 if a == 0 else a + .01), (w - .28 if b == w else b - .01)
            g.box("wood", left, right, .57, 1.019, .39, .485, s=1.6)
            g.box("wood", left + .01, right - .01, .89, .954, .461, .504, s=1.5)
            for x in np.linspace(a + .51, b - .51, max(2, round((b - a) / 1.74))):
                g.box("wood", x - .047, x + .047, .671, 1.022, .465, .51, s=1.5)

    # Back the inside of the raised shop threshold. The top board has
    # bevelled edges, so it needs a return behind the cut stone face.
    if door and door[1] - door[0] == 1 and not tier and floor == 1 and hs == 1.5:
        c = sum(door) / 2
        g.box("wood", c - .620, c + .620, .39, .953, .006, .981, s=1.5)
        # The field floor is level here. Cover its sloping cutaway mesh
        # with a flush sill between the existing jambs and interior planks.
        for i in range(4):
            z = i * .25
            g.box("wood", c - .617, c + .617, .953, 1.005, z, z + .25, s=1.5)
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
