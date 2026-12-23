"""Pieces that stand beyond an edge, one small model each, used again and again: walls, gates, galleries, houses. Origin: the middle
of the piece on the ground; the long side runs west to east."""
from .kit import coped_wall, eave_roof, gable, gatehouse, hall, lantern, walls
from .mesh import Mesh


def wall():
    g = Mesh()
    coped_wall(g, (-2.5, 0), (2.5, 0), 0, h=1.9)
    return g


def low():
    g = Mesh()
    coped_wall(g, (-2.5, 0), (2.5, 0), 0, h=.72, stone=.3, posts=False)
    return g


def gate():
    g = Mesh()
    gatehouse(g, 0, 0, 0, w=5.6, deep=2.2, h=2.7)
    return g


def gallery():
    """a long low wing with a tiled roof"""
    g = Mesh()
    hall(g, -5., 5., -1.6, 1.6, 0, 1.55, 1.25, "x", stone=.3)
    return g


def wing():
    """a bigger hall with a roof below its roof"""
    g = Mesh()
    g.box("stone", -5.2, 5.2, -.2, .5, -3.2, 3.2, s=2.6)
    walls(g, -4.9, 4.9, -2.9, 2.9, .5, 2.7)
    eave_roof(g, -4.9, 4.9, -2.9, 2.9, 3.6, 1.0, 2.5, inset=1.)
    walls(g, -3.9, 3.9, -1.9, 1.9, 3.5, 4.3, windows=False)
    gable(g, -3.9, 3.9, -1.9, 1.9, 4.3, 1.5, "x", over=.6, gold=True)
    return g


def turret():
    g = Mesh()
    g.box("stone", -2.2, 2.2, -.2, 1.3, -2.2, 2.2, s=2.4)
    walls(g, -1.9, 1.9, -1.9, 1.9, 1.3, 3.2, post=1.3)
    eave_roof(g, -1.9, 1.9, -1.9, 1.9, 3.9, .9, 3.05, inset=.6)
    walls(g, -1.4, 1.4, -1.4, 1.4, 3.8, 5.1, post=1.3)
    gable(g, -1.4, 1.4, -1.2, 1.2, 5.1, 1.1, "x", over=.55, gold=True)
    return g


def house():
    """a town house: plaster and dark posts, tiled roof"""
    g = Mesh()
    hall(g, -2.8, 2.8, -2., 2., 0, 2.2, 1.6, "x", stone=.25, over=.55)
    g.box("accent", -1.1, 1.1, 1.55, 1.95, -2.2, -2.1, s=1.5, faces="sbtew")
    return g


def shop():
    """a longer town house with an eave over its front"""
    g = Mesh()
    hall(g, -3.8, 3.8, -1.9, 1.9, 0, 2.7, 1.7, "x", stone=.25, over=.5)
    from .kit import slope
    slope(g, (3.9, 2.15, -1.9), (-3.9, 2.15, -1.9), (-4.1, 1.62, -3.1), (4.1, 1.62, -3.1), n=1)
    for x in (-3.7, 0, 3.7):
        g.box("wood", x - .07, x + .07, 0, 1.65, -3.0, -2.86, s=1.5)
    g.box("accent", -3.4, 3.4, 1.0, 1.5, -2.86, -2.82, s=1.5, faces="snb")
    return g


def lamp():
    g = Mesh()
    lantern(g, 0, 0, 0, 1.1)
    return g


ALL = dict(wall=wall, low=low, gate=gate, gallery=gallery, wing=wing, turret=turret, house=house, shop=shop, lamp=lamp)
