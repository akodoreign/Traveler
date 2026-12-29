"""Round the floors of a clan castle: the floor's own tiled eaves on every wall, and below them the lower roofs, yards and turrets
of the castle, stepping away. One shape for the ground floor, one for the floors above it; every clan has its own colours."""
import numpy as np

from .kit import coped_wall, eave_roof, fish, gable, hall, horn, lantern, ridge, slope, walls
from .mesh import Mesh

# the floors are all alike (gen_maps clan_castle_floor): outer walls, metres; tops of the south, side and north walls; the floor
X0, X1, Z0, Z1, YS, YW, YN, FLOOR = 2., 50., 2., 34., 5.5, 7.5, 8., 5.


PINES = [(-3.4, 17.6, 1.2, 20), (55.4, 16.6, 1.2, 140), (-3.2, 1.6, 1.0, 75), (55.4, -1., 1.0, 220), (-8., -2.6, 1.1, 300), (60.2, -4., 1.1, 10)]


def ground(g, y, col, x0, x1, z0, z1, mat="gravel", s=2.4, holes=()):
    g.quad(mat, [(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)], [(x0 / s, -z0 / s), (x0 / s, -z1 / s), (x1 / s, -z1 / s), (x1 / s, -z0 / s)], col)


def own_eaves(g):
    """on top of the four walls: a ridge along each, its tiles running outward; the north wall's face the hall"""
    # west and east
    for x, w in ((X0 + .25, -1), (X1 - .25, 1)):
        a, b = (x, YW + .30, Z0), (x, YW + .30, Z1 + .4)
        q = x + w * 2.7
        if w < 0:
            slope(g, b, a, (q, YW - 1.15, Z0 - 1.6), (q, YW - 1.15, Z1 + 1.2))
        else:
            slope(g, a, b, (q, YW - 1.15, Z1 + 1.2), (q, YW - 1.15, Z0 - 1.6))
        i = x - w * .62                                                     # a short inner fall over the wall's own top
        if w < 0:
            slope(g, a, b, (i, YW + .02, Z1), (i, YW + .02, Z0), n=1)
        else:
            slope(g, b, a, (i, YW + .02, Z0), (i, YW + .02, Z1), n=1)
        ridge(g, (x, YW + .34, Z0 - .15), (x, YW + .34, Z1 + .5), .17)
    # north: the front face looks into the hall
    zr = Z1 + .55
    slope(g, (X0 - .4, YN + 1.25, zr), (X1 + .4, YN + 1.25, zr), (X1 + .4, YN - .02, Z1 - .85), (X0 - .4, YN - .02, Z1 - .85), n=3)
    slope(g, (X1 + .4, YN + 1.25, zr), (X0 - .4, YN + 1.25, zr), (X0 - .4, YN - .6, zr + 2.6), (X1 + .4, YN - .6, zr + 2.6), n=3)
    ridge(g, (X0 - .6, YN + 1.32, zr), (X1 + .6, YN + 1.32, zr), .24, gold=True)
    # south: from the low front wall down toward the viewer
    slope(g, (X1 + 2.2, YS + .06, Z0 - .12), (X0 - 2.2, YS + .06, Z0 - .12), (X0 - 3.6, YS - 1.15, Z0 - 2.3), (X1 + 3.6, YS - 1.15, Z0 - 2.3))
    slope(g, (X0 + .2, YS + .06, Z0 - .12), (X1 - .2, YS + .06, Z0 - .12), (X1 - .2, YS + .015, Z0 + .5), (X0 + .2, YS + .015, Z0 + .5), n=1)
    ridge(g, (X0, YS + .07, Z0 - .12), (X1, YS + .07, Z0 - .12), .1)       # (low and outside: whoever stands in the front row stays in view)
    for x, w in ((X0, -1), (X1, 1)):                                        # the hips at the two front corners
        a, b = np.array((x + w * 2.2, YS + .16, Z0 - .12)), np.array((x + w * 3.6, YS - 1.0, Z0 - 2.3))
        ridge(g, a, b, .13, ends=False)
        horn(g, b + (0, .16, 0), np.array((w * .6, 0, -.8)), .13, "ridge")


def floor(high):
    """high: 2F to 4F, with one more roof below and the yards farther down"""
    g, top = Mesh(), Mesh()
    own_eaves(top)
    y = -7. if high else -.3
    # the storey under this one: a band of plaster, then its roof, wider than the one above
    if high:
        walls(g, X0 + .4, X1 - .4, Z0 + .4, Z1 - .4, 1.6, 4.6, "sew", post=2.4)
        eave_roof(g, X0 + .4, X1 - .4, Z0 + .4, Z1 + 1.5, 2.6, 4.6, .55, sides="sew")
        walls(g, X0 - 2., X1 + 2., Z0 - 2., Z1 + 2., y + 3., 1.2, "sew", post=2.4)
        eave_roof(g, X0 - 2., X1 + 2., Z0 - 2., Z1 + 2., y + 4.4, 4.2, y + 2.4, sides="sew")
    else:
        walls(g, X0 + .4, X1 - .4, Z0 + .4, Z1 - .4, 1.6, 4.6, "sew", post=2.4)
        g.box("stone", X0 - .3, X1 + .3, y - .2, 1.6, Z0 - .3, Z1 + .3, s=2.8, faces="sewt")
    # the yards below: raked gravel, garden beds, a wall with its own tiles
    ground(g, y, (246, 236, 208), -13., 65., -9., 50.)
    wing = [(-11.5, -4.2, 3., 13.), (-12., -4.6, 20., 32.), (56.2, 63.5, 1., 11.), (56.6, 64., 18., 30.)]
    h = 5.2 if high else 2.7
    for x0, x1, z0, z1 in wing:
        hall(g, x0, x1, z0, z1, y, h, 2.0, "z", stone=.5, windows=True)
    for x in (-5.4, 57.4):                                              # a corner turret on each side of the north wall
        hall(g, x - 2.9, x + 2.9, 36.6, 41.6, y, 4.3 - y, 1.2, "x", stone=1.2)
        walls(g, x - 1.9, x + 1.9, 37.6, 40.6, 5.6, 7.4, "nsew", post=1.3)
        eave_roof(g, x - 1.9, x + 1.9, 37.6, 40.6, 8.2, 1.2, 7.2, inset=.8)
        gable(g, x - 1.3, x + 1.3, 38.2, 40., 8.1, .9, "x", over=.2, gold=True)
    if high:                                                                # turrets that reach up to this floor
        for x, z in ((-9.0, 16.2), (61., 14.)):
            walls(g, x - 2., x + 2., z - 2., z + 2., y, .6, "nsew", post=2.)
            eave_roof(g, x - 2., x + 2., z - 2., z + 2., .9, 1.3, .1)
            walls(g, x - 1.5, x + 1.5, z - 1.5, z + 1.5, .8, 2.7, "nsew", post=1.5)
            eave_roof(g, x - 1.5, x + 1.5, z - 1.5, z + 1.5, 3.4, 1.2, 2.5, inset=.7)
            gable(g, x - 1., x + 1., z - .8, z + .8, 3.2, .9, "x", over=.2, gold=True)
        hall(g, 6., 24., 39.5, 45., y, 9., 2.6, "x", gold=True)
        hall(g, 29., 46., 41., 47., y, 7.6, 2.6, "x")
    else:
        coped_wall(g, (-3., 15.2), (-12.8, 15.2), y)
        coped_wall(g, (55., 14.6), (64.8, 14.6), y)
        coped_wall(g, (-12.8, 34.5), (64.8, 34.5), y)
        hall(g, 4., 21., 39., 45., y, 3.6, 2.4, "x", gold=True)
        hall(g, 27., 47., 40.5, 47., y, 4.2, 2.8, "x", gold=True, fishes=True)
        for x, z in ((-2.6, 14.), (-3., 24.), (54.8, 12.6), (55., 24.), (12., -2.6), (22., -2.6), (31., -2.6), (41., -2.6)):
            lantern(g, x, y, z, 1.15)
        coped_wall(g, (-12.8, -5.2), (22.6, -5.2), y)
        coped_wall(g, (29.4, -5.2), (64.8, -5.2), y)
    return top, g
