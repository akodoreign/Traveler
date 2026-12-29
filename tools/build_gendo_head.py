"""Build Kitsuki Gendo's head: a modelled face, layered hair clumps and wire spectacles, with painted 4096 atlases.

    python tools/build_gendo_head.py OUT_FOLDER [--mesh]   # see tools/head_model.py, the shared workshop
    python tools/build_gendo_head.py --install

Drawn after the dialogue portrait bust/gendo/neutral.png. The eyes sit at y 107.7, the nose tip at x 10.2 and the neck on the
shared body's neck, as on his former head, so that masks, hats and the glasses fidget keep their places.
"""
import numpy as np

import head_model
from head_model import AXIS, SIZE, Canvas, Hair, Head, Lie, bezier, bump, oval, smooth

SKIN = np.array((209., 181., 159.))                     # the skin of the body (trav_gendo.pm, basecol a5785a)
SHADE = np.array((160., 113., 95.))
INK = (30, 34, 36)
METAL_BOX = (.26, .74, .60, .80)                        # atlas place of the spectacles

EYE = (2.72, 107.72)                                    # z and y of the middle of an eye
RING = (2.86, 107.35, 2.05)                             # z, y and radius of a lens
LENS_X, LENS_TURN = 9.98, np.radians(17)


def tube(part, path, radius, **more):
    head_model.tube(part, path, radius, METAL_BOX, **more)


def on_lens(side, across, up):
    """A point in the plane of one lens; across runs outward from the lens middle."""
    return np.stack((LENS_X - across * np.sin(LENS_TURN) - .0 * up, RING[1] + up, side * (RING[0] + across * np.cos(LENS_TURN))), -1)


def add_glasses(part):
    turn = np.linspace(0, 2 * np.pi, 73)[:-1]
    for side in (1, -1):
        tube(part, on_lens(side, RING[2] * np.cos(turn), RING[2] * np.sin(turn)), .10, closed=True)
        a = np.radians(14)
        hinge = on_lens(side, np.array(RING[2] * np.cos(a) + .02), np.array(RING[2] * np.sin(a)))
        corner = hinge + (-.35, .02, side * .42)
        ear = np.array((.9, 108.12, side * 6.28))
        tube(part, np.concatenate((bezier((hinge, hinge + (.02, 0, side * .32), corner), 8),
                                   bezier((corner, corner + (-3.2, .05, side * .45), ear + (1.5, 0, 0), ear), 18)[1:],
                                   bezier((ear, ear + (-.9, -.05, 0), ear + (-1.35, -.9, -side * .1), ear + (-1.4, -1.7, -side * .25)), 9)[1:])), .09)
        tube(part, hinge + np.array(((0., -.17, 0), (0, .17, 0))) + (.05, 0, side * .06), .12, sides=8)     # hinge
    a = np.radians(24)
    ends = [on_lens(s, np.array(-RING[2] * np.cos(a)), np.array(RING[2] * np.sin(a))) for s in (1, -1)]
    tube(part, bezier((ends[0], ends[0] + (.45, .55, -.2), ends[1] + (.45, .55, .2), ends[1]), 17), .10)


def paint_eye(c, s):
    """One eye; s = +1 his right. Local coordinates run outward from the nose, so both eyes match."""
    ez, ey = EYE
    at = lambda points: np.stack((s * (ez + np.asarray(points, float)[:, 0]), ey + np.asarray(points, float)[:, 1]), 1)
    upper = bezier(((-1.42, -.20), (-.95, .40), (.35, .76), (1.58, .46)), 50)
    lower = bezier(((1.55, .42), (1.18, -.62), (-.35, -1.12), (-1.42, -.18)), 50)
    white = c.mask(at(np.concatenate((upper, lower))))
    c.fill(at(np.concatenate((upper, lower)) * (1.10, 1.25)), SHADE, .10, .45)             # the hollow of the eye
    c.paint(white, (238, 241, 238))
    c.fill(at(np.concatenate((upper, upper[::-1] - (0, .34)))), (168, 178, 184), .02, .9, white)
    iz, iy, ia, ib = .02, .02, .80, .86                                                    # iris
    iris = c.mask(at(oval(iz, iy, ia, ib))) * white
    c.paint(iris, (20, 62, 34))
    inner = c.mask(at(oval(iz, iy, ia * .87, ib * .87))) * white
    c.paint(inner, (56, 158, 62))
    c.paint(c.mask(at(oval(iz, iy + .62, .80, .52)), soft=.05) * inner, (24, 84, 42), .92)
    c.paint(c.mask(at(oval(iz, iy - .46, .48, .30)), soft=.05) * inner, (150, 226, 92), .95)
    c.paint(c.mask(at(oval(iz, iy, .33, .40))) * white, (10, 30, 22))
    c.paint(c.mask(oval(s * ez + iz * s + .27, ey + .30, .19, .22)) * white, (252, 255, 250))       # the light falls from one side
    c.paint(c.mask(oval(s * ez + iz * s - .28, ey - .36, .09, .10)) * white, (225, 250, 215))
    # Lids: a heavy flat upper lash line with a wing, and a light lower one.
    lash = np.concatenate((bezier(((-1.50, -.30), (-1.0, .36), (.35, .80), (1.65, .48)), 40),
                           bezier(((1.65, .48), (1.88, .32), (2.05, .24)), 10)[1:]))
    c.stroke(at(lash), (.07, .22, .30, .33, .36, .28, .02), INK)
    c.stroke(at(((1.42, .20), (1.70, .10), (1.86, -.08))), (.14, .10, .01), INK)
    c.stroke(at(((1.50, .30), (1.15, -.62), (-.05, -1.00), (-.75, -.72))), (.13, .09, .06, .01), (70, 48, 44))
    c.stroke(at(((-1.18, .42), (-.6, .98), (.5, 1.22), (1.50, .88))), (.02, .07, .07, .02), (120, 78, 66))
    c.stroke(at(((-.75, -1.30), (-.05, -1.50), (.65, -1.30))), (.01, .055, .01), (164, 116, 98))    # tired line below


class Gendo(Head):
    KEY, NAME = "trav_gendo", "trav_gendo_modelled_portrait_face"
    SKIN, SHADE, INK = SKIN, SHADE, INK
    #    y      front  side  back   roundness of the cross-section (2 = ellipse, less = more pointed)
    SKULL = (

        (96.7,   1.6,  .30,  .6, 1.9),
        (99.6,   2.0,  .40,  .3, 1.9),
        (100.2,  3.6,  .75, -.2, 1.85),
        (100.55, 5.3, 1.25, -.7, 1.8),
        (100.85, 7.0, 1.70, -1.2, 1.8),
        (101.1,  8.05, 1.95, -1.6, 1.75),
        (101.4,  8.6, 2.3, -2.1, 1.7),
        (101.9,  8.88, 2.75, -2.6, 1.7),
        (102.6,  8.92, 3.35, -3.3, 1.72),
        (103.4,  8.97, 4.05, -4.1, 1.78),
        (104.4,  9.0, 4.78, -4.9, 1.88),
        (105.4,  8.95, 5.35, -5.5, 2.0),
        (106.5,  8.85, 5.77, -6.0, 2.1),
        (107.7,  8.80, 5.98, -6.3, 2.15),
        (109.0,  9.0, 6.08, -6.4, 2.15),
        (110.0,  9.05, 6.10, -6.4, 2.15))
    HAIRLINE = tuple(zip((0, 38, 60, 82, 100, 122, 180), (113.2, 113.0, 111.4, 109.8, 107.2, 103.7, 102.8)))
    HAIRLINE_CAP = tuple(zip((0, 38, 60, 82, 100, 122, 180), (113.3, 113.1, 111.5, 109.9, 107.0, 103.3, 102.3)))
    # (2026-12-23) half as light again and greener: the game's own light made him look black-haired
    HAIR = {"light": (66, 106, 94), "plain": (62, 99, 88), "mid": (52, 83, 75), "dark": (32, 50, 47), "under": (20, 30, 29)}
    FINE = False
    lie = Lie((AXIS, 109.8, 0.), front=9.15, back=8.35, top=8.0, low=10.6, right=6.95, left=7.05)

    def neck(self, c, s, y):
        wide = 3.05 + .22 * smooth(101.5, 99.3, y)           # just outside the body's own neck, which ends at 99.2
        return 1 / np.sqrt((c / (wide - .06 * (c > 0))) ** 2 + (s / wide) ** 2)

    def features(self, z, y):
        """How far the face stands forward of the plain skull."""
        u = np.abs(z)
        nose = .62 * bump(z, 0, .62) * smooth(108.6, 105.6, y) * smooth(104.5, 104.95, y)
        nose += .72 * bump(z, 0, .60) * bump(y, 105.15, .62) * smooth(104.5, 104.95, y)
        nose += .16 * bump(u, .55, .32) * bump(y, 104.95, .35)
        socket = -.32 * bump(u, 2.75, 1.45) * bump(y, 107.75, .95)
        lid = .10 * bump(u, 2.75, 1.2) * bump(y, 107.75, .75)
        brow = .14 * bump(u, 2.6, 1.9) * bump(y, 109.3, .7)
        lips = (.12 * bump(y, 103.75, .22) + .14 * bump(y, 103.2, .24) - .10 * bump(y, 103.47, .10)) * bump(z, 0, 1.0)
        chin = .14 * bump(y, 101.9, .5) * bump(z, 0, 1.1) - .12 * bump(y, 102.6, .35) * bump(z, 0, 1.3)
        cheek = .12 * bump(u, 3.6, 1.4) * bump(y, 105.6, 1.1)
        return nose + socket + lid + brow + lips + chin + cheek

    def add_things(self, part):
        add_glasses(part)

    def make_hair(self):
        WHORL = np.array((-.4, 117.9, -1.5))
        hair = Hair(self.lie, WHORL, self.TONES)
        hair.cap(self, 117.795, side=7.0)

        def L(y, z, off=0., back=False):
            """The point of the hair's lie at a height and a place sideways, in front or behind."""
            deep, high = (8.35 if back else 9.15), (8.0 if y > 109.8 else 10.6)
            rest = max(1 - ((y - 109.8) / high) ** 2 - (z / 6.95) ** 2, .02)
            p = np.array((AXIS + (-1 if back else 1) * deep * rest ** .5, y, z))
            v = p - self.lie.middle
            return p + v / np.linalg.norm(v) * off

        # Nape: short pointed locks under everything, the tips turned out, no two alike.
        nape = ((-4.9, 103.3, 1.0), (-4.0, 101.9, .9), (-2.9, 102.6, .95), (-1.8, 101.4, 1.05), (-.6, 102.3, .9), (.5, 101.2, 1.05),
                (1.7, 102.4, .95), (2.7, 101.5, 1.0), (3.8, 102.7, .9), (4.7, 102.1, .95))
        for i, (z, y, wide) in enumerate(nape):
            out = .8 + .35 * (i % 3)
            hair.lock((L(y=109.0, z=z * 1.1, back=True), L(y=105.4, z=z, back=True, off=.2), L(y=y + 1.4, z=z * .96, back=True, off=.25),
                       L(y=y, z=z * 1.10, back=True, off=out)), wide, .5, "mid", rows=20, root=.7)
        # Lower layer of the back, then the broad upper one.
        low = ((-5.6, 104.6, 1.25), (-4.0, 103.8, 1.3), (-2.3, 104.9, 1.35), (-.6, 103.6, 1.35), (1.1, 104.8, 1.35), (2.7, 103.8, 1.3), (4.4, 104.7, 1.25))
        for i, (z, y, wide) in enumerate(low):
            hair.fall(L(y=y, z=z * 1.06, back=True, off=1.35 - .3 * (i % 2)), .70, wide, .6, off=.32, tone="mid", side=.05 * (1 if z > 0 else -1), strands=1,
                      start=WHORL + (-1.3, -.3, z * .15))
        high = ((-5.9, 107.0, 1.5), (-4.3, 106.2, 1.55), (-2.5, 107.4, 1.6), (-.7, 106.0, 1.6), (1.2, 107.2, 1.6), (3.0, 106.1, 1.55), (4.7, 107.3, 1.5), (6.0, 106.4, 1.3))
        for i, (z, y, wide) in enumerate(high):
            hair.fall(L(y=y, z=z * 1.05, back=True, off=1.5 - .35 * (i % 2)), .70, wide, .7, off=.62 + .16 * (i % 2), tone="light" if i in (2, 5) else "plain",
                      side=.07 * (1 if z > 0 else -1), strands=1, start=WHORL + (-.8, -.1, z * .14))

        # His right side (+z). Behind the ear the hair flicks out in a wing of falling steps.
        wing = (((-1.7, 110.6, 11.0), (-.6, 109.9, 8.0), 1.55, "plain"), ((-2.6, 108.7, 9.9), (-1.7, 108.3, 7.7), 1.45, "plain"),
                ((-3.2, 106.7, 8.9), (-2.6, 106.6, 7.0), 1.25, "plain"), ((-3.4, 104.7, 7.7), (-3.0, 105.0, 6.2), 1.1, "mid"),
                ((-3.3, 102.9, 6.4), (-3.2, 103.7, 5.3), .95, "mid"))
        for tip, knee, wide, tone in wing:
            hair.fall(tip, .66, wide, .8, off=.42, tone=tone, flick=knee, side=-.05, strands=1, blade=(.93, .3, .1), taper=1.1, waist=.55)
        hair.fall((1.4, 109.0, 7.75), .72, 1.5, .55, off=.40, tone="plain", side=.02, strands=1)                    # over the ear
        hair.fall((2.9, 107.4, 7.1), .72, 1.6, .55, off=.60, tone="light", side=.03, strands=1)
        hair.fall((3.3, 105.6, 6.35), .72, 1.35, .5, off=.22, tone="plain", side=.03, strands=0)                      # before the ear
        hair.fall((4.7, 104.5, 5.6), .72, 1.35, .5, off=.45, tone="light", side=.05, strands=1)

        # His left side (-z): the hair covers the ear and ends in outturned points at the jaw.
        for tip, wide, off, tone in (((4.4, 103.9, -6.0), 1.4, .45, "light"), ((3.6, 106.4, -6.9), 1.5, .25, "plain"), ((2.7, 102.5, -7.2), 1.3, .35, "plain"), ((.6, 103.6, -8.2), 1.3, .55, "plain"),
                                     ((-1.3, 102.2, -7.8), 1.25, .35, "mid"), ((-3.0, 103.5, -7.9), 1.2, .5, "plain"), ((-3.6, 101.9, -6.1), 1.0, .3, "mid"),
                                     ((1.7, 106.3, -8.7), 1.5, .85, "light"), ((-1.2, 105.6, -9.0), 1.5, .85, "plain")):
            hair.fall(tip, .70, wide, .65, off=off, tone=tone, side=.03, strands=1)

        # Fringe, from his right to his left: broad wedges that hang free in front of the forehead.
        fringe = ((5.45, 106.9, 1.45, .10, "plain"), (4.35, 108.2, 1.45, .12, "light"), (3.1, 108.9, 1.4, .11, "light"), (1.75, 109.2, 1.35, .10, "light"),
                  (-1.7, 109.3, 1.35, .0, "plain"), (-2.95, 108.8, 1.4, -.03, "plain"), (-4.15, 108.0, 1.4, -.05, "plain"), (-5.2, 106.3, 1.5, -.05, "plain"))
        for i, (z, y, wide, side, tone) in enumerate(fringe):
            hair.fall(L(y=y, z=z, off=.35), .74, wide, .50, off=.26 + .16 * (i % 2), tone=tone, side=side, strands=1, taper=1.05)
        hair.fall(L(y=107.7, z=.05, off=.05), .74, 1.6, .42, off=.36, tone="light", side=.04, strands=0, taper=1.05)

        # The antenna: one curl that springs from the whorl and hangs over to his left.
        root = WHORL + (.3, -.3, 0)
        curl = (root, root + (.2, 1.3, -.8), root + (.5, 2.5, -2.7), root + (.8, 2.4, -5.1), root + (1.0, .7, -7.2), root + (1.0, -2.6, -8.35))
        hair.lock(curl, .66, .30, "plain", rows=36, root=.5, waist=.38, taper=1.15, tag=9, bare=True, blade=(.9, .5, 0))
        return hair

    def paint_face(self):
        c = Canvas(SKIN)
        # Soft colour: a little warmth on cheeks and nose, and the shadow of the fringe.
        for s in (1, -1):
            c.fill(oval(s * 3.5, 105.3, 1.1, .55), (216, 160, 140), .35, .38)
        c.fill(oval(0, 105.2, .6, .35), (216, 160, 140), .22, .30)
        z = np.linspace(-7, 7, 200)
        shadow = 109.75 + .28 * np.abs(((z * .78 + .3) % 1) - .5) * 2 - .035 * z * z
        c.fill(np.concatenate((np.stack((z, shadow), 1), ((7, 113), (-7, 113)))), SHADE, .02, .62)
        for s in (1, -1):
            paint_eye(c, s)
            # Brows drawn down towards the nose; his right one is raised: he does not believe you.
            lift = .20 if s > 0 else 0.
            brow = np.array(((.62, 109.02), (1.7, 109.62), (3.2, 110.12), (4.75, 109.55)))
            brow[:, 1] += lift * np.array((.2, .8, 1.2, 1.0))
            c.stroke(brow * (s, 1), (.20, .40, .40, .27, .02), INK)
            if s > 0:
                c.stroke(np.array(((.50, 109.25), (.62, 108.9), (.52, 108.5))), (.01, .06, .01), (150, 102, 86))
        # Nose: one small shadow at its side and the line under the tip.
        c.fill(bezier(((-.02, 104.72), (-.62, 104.70), (-.70, 105.25), (-.20, 105.75), (-.30, 105.1), (-.02, 104.72)), 40), SHADE, .02, .75)
        c.stroke(np.array(((.30, 104.70), (.10, 104.55), (-.18, 104.60), (-.42, 104.80))), (.01, .10, .10, .01), (96, 58, 50))
        # Mouth: closed, straight, the corners a little down.
        c.stroke(np.array(((1.02, 103.34), (.5, 103.60), (-.5, 103.60), (-1.02, 103.34))), (.06, .12, .10, .12, .05), (88, 44, 42))
        c.stroke(np.array(((.36, 102.86), (0, 102.78), (-.36, 102.86))), (.01, .07, .01), (166, 118, 100))
        return c

    def paint_swatches(self, sheet):
        # Metal: a pale wire between two dark edges, as the portraits draw it.
        u0, v0, u1, v1 = [int(x * SIZE) for x in METAL_BOX]
        turn = (np.arange(v1 - v0) + .5) / (v1 - v0) * 2 * np.pi
        light = np.clip(.5 + .5 * np.cos(2 * turn), 0, 1)[:, None, None] ** 2
        pad = 30
        metal = np.array((50, 52, 56)) * (1 - light) + np.array((168, 172, 172)) * light
        sheet[v0 - pad:v1 + pad, u0 - pad:u1 + pad] = np.pad(metal, ((pad, pad), (0, 0), (0, 0)), "wrap")


if __name__ == "__main__":
    Gendo().main()
