"""Build Isawa Haruki's head (see head_model.py): a tanned boy with tired amber eyes and worried brows; messy dark-chocolate hair
whose crown is sun-bleached and sweeps over to his left, flicks at the sides and two curled sprigs, after bust/haruki/neutral.png."""
import numpy as np

from head_model import AXIS, Canvas, Hair, Head, Lie, bezier, bump, oval, skin_of, smooth


class Haruki(Head):
    KEY, NAME = "trav_haruki", "trav_haruki_modelled_portrait_face"
    SKIN = skin_of("b66734")
    SHADE = np.array((176., 116., 76.))
    INK = (34, 18, 16)
    SCALP = (44, 24, 22)
    NECK = (1.0, 3.05, 3.05, .22, .9)
    SKULL = (
        (96.7,   1.6,  .30,  .6, 1.9),
        (99.6,   2.0,  .40,  .3, 1.9),
        (100.3,  3.6,  .75, -.2, 1.85),
        (100.75, 5.5, 1.20, -.7, 1.8),
        (101.1,  7.2, 1.60, -1.2, 1.75),
        (101.4,  8.0, 1.92, -1.6, 1.72),
        (101.8,  8.48, 2.40, -2.1, 1.70),
        (102.3,  8.70, 3.05, -2.6, 1.72),
        (102.9,  8.78, 3.78, -3.3, 1.78),
        (103.7,  8.85, 4.60, -4.1, 1.88),
        (104.7,  8.88, 5.24, -4.9, 1.98),
        (105.7,  8.86, 5.64, -5.5, 2.07),
        (106.6,  8.80, 5.88, -6.0, 2.12),
        (107.7,  8.78, 6.00, -6.3, 2.15),
        (109.0,  9.0, 6.06, -6.4, 2.15),
        (110.0,  9.05, 6.08, -6.4, 2.15))
    FORM = {"bridge": .42, "tip": .60, "tip y": 105.5, "nose wide": .54, "wings": .08, "mouth y": 103.7, "cheek": .16, "socket": .30}
    EYE_LINE = 107.2
    EAR = {"x": -.75, "y": 106.55, "z": 6.0, "turn": 32, "size": 1.08}
    EAR_LINE = (112, 62, 38)
    HAIRLINE = ((0, 113.3), (40, 112.9), (60, 111.2), (80, 109.4), (98, 107.0), (120, 103.8), (180, 102.8))
    TONES = {"light": (0, 1, 2), "plain": (3, 4), "mid": (5, 6), "tan": (7, 8), "tan light": (9,), "dark": (10,), "under": (11,)}
    HAIR = {"light": (88, 54, 45), "plain": (80, 48, 40), "mid": (64, 38, 33), "tan": (224, 164, 118), "tan light": (232, 172, 124), "dark": (42, 24, 22), "under": (32, 18, 17)}
    HAIR_INK = (26, 12, 12)
    SHINE = {"light": ((170, 110, 98), .85), "tan light": ((255, 226, 176), .92)}
    PAINT_SEED = 8
    lie = Lie((AXIS, 109.6, 0.), front=9.25, back=8.6, top=8.3, low=10.6, right=7.15, left=7.15)

    def make_hair(self):
        on, W = self.lie.on, np.array((-.6, 117.8, 0.))
        hair = Hair(self.lie, W, self.TONES, seed=19, shine=("light", "tan light"))
        hair.cap(self, 117.6)

        # The nape: short points that turn out.
        for i, (turn, y) in enumerate(((-168, 101.7), (-150, 102.6), (-132, 101.8), (-114, 102.8), (114, 103.0), (132, 101.9), (150, 102.4), (168, 101.5), (180, 102.5))):
            hair.sweep(((turn, 109.0, .0), (turn, 105.6, .15), (turn * 1.01, y + 1.3, .2)), 1.05, .5, "mid", end=on(turn * 1.03, y, 1.0 + .35 * (i % 3)), rows=20, root=.7)
        # The back: a lower layer, then the upper one, ends flicking out.
        for i, (turn, y) in enumerate(((-166, 104.2), (-142, 103.6), (-118, 104.6), (118, 104.2), (142, 104.8), (166, 103.7))):
            hair.fall(on(turn, y, 1.5 - .3 * (i % 2)), .70, 1.8, .66, off=.30, tone="mid", side=.05 * np.sign(turn), strands=1)
        for i, (turn, y) in enumerate(((-174, 106.6), (-152, 107.4), (-130, 106.2), (-108, 107.2), (108, 106.6), (130, 107.6), (152, 106.4), (174, 107.8))):
            hair.fall(on(turn, y, 1.75 - .4 * (i % 2)), .68, 2.0, .80, off=.62 + .16 * (i % 2), tone="light" if i % 3 == 1 else "plain", side=.08 * np.sign(turn), strands=1, taper=1.0, waist=.6)

        # His right side: three flicks one above the other, then the hair before the ear.
        for tip, knee, wide in (((-.6, 112.6, 10.6), (.2, 112.3, 8.0), 1.9), ((-1.4, 109.2, 10.0), (-.6, 109.0, 7.9), 2.0), ((-.6, 105.7, 10.2), (-.4, 106.7, 7.7), 1.9),
                                ((.8, 104.0, 8.7), (.6, 105.3, 7.0), 1.5), ((2.6, 103.9, 7.4), (2.4, 105.6, 6.6), 1.3)):
            hair.fall(tip, .66, wide, .74, off=.42, tone="plain", flick=knee, side=-.04, strands=1, blade=(.85, .5, .1), taper=.85, waist=.62)
        hair.fall((3.7, 104.6, 6.35), .72, 1.4, .55, off=.40, tone="light", side=.03, strands=1)
        hair.fall((4.8, 105.4, 5.65), .72, 1.35, .5, off=.36, tone="plain", side=.04, strands=1)

        # His left side: dark hair behind and over the ear, ending in spikes.
        for tip, knee, wide in (((-.8, 109.0, -10.7), (.0, 109.4, -8.2), 2.0), ((-1.6, 107.2, -9.9), (-1.0, 107.8, -7.8), 1.9), ((-2.6, 105.2, -8.6), (-2.2, 106.1, -7.0), 1.6),
                                ((-3.0, 102.8, -7.0), (-2.9, 103.9, -5.9), 1.3)):
            hair.fall(tip, .66, wide, .74, off=.40, tone="plain", flick=knee, side=.04, strands=1, blade=(.85, .5, -.1), taper=.85, waist=.62)
        hair.fall((2.7, 108.6, -7.25), .72, 1.3, .5, off=.34, tone="plain", side=-.02, strands=1)
        hair.fall((4.2, 105.7, -6.05), .72, 1.3, .5, off=.38, tone="light", side=-.03, strands=1)
        hair.fall((5.2, 106.6, -5.5), .72, 1.2, .5, off=.30, tone="plain", side=-.04, strands=0)

        # The fringe: long dark wedges that end at eye height, crossing one another over the nose.
        for i, (turn, y, wide, side, off) in enumerate(((43, 106.5, 1.7, .06, .24), (29, 107.5, 1.85, .10, .44), (13, 108.9, 1.7, -.05, .26), (3, 106.5, 2.0, .13, .50),
                                                        (-14, 108.9, 1.75, -.08, .28), (-26, 109.0, 1.6, .06, .46), (-40, 107.2, 1.8, -.09, .36))):
            hair.fall(on(turn, y, .40), .74, wide, .60, off=off, tone="light" if i % 2 else "plain", side=side, strands=1, taper=.85, waist=.60, root=.62)

        # The bleached crown: it springs from the whorl, runs over to his left and ends in points on the dark hair.
        for i, (turn, y, wide, off) in enumerate(((-32, 112.6, 1.6, .84), (-49, 110.6, 1.9, .96), (-67, 109.5, 2.0, .88), (-85, 110.2, 2.0, 1.02), (-103, 109.8, 2.0, .94), (-121, 111.2, 1.9, 1.04),
                                                  (-138, 112.6, 1.5, .92), (-158, 113.8, 1.4, 1.0))):
            hair.fall(on(turn, y, off + .10), .70, wide, .6, off=off, tone="tan light" if i in (2, 3, 5) else "tan", side=-.07, strands=1, taper=1.0, waist=.5, root=.6)
        for turn, y, wide in ((-14, 114.8, .75), (6, 113.6, .60), (24, 114.9, .85), (44, 114.2, .95), (68, 115.0, 1.0), (96, 115.2, 1.0), (128, 115.4, 1.0), (164, 115.0, 1.1)):
            hair.fall(on(turn, y, .86), .70, wide, .42, off=.80, tone="tan", side=.05, strands=0, taper=1.0, waist=.45, root=.7)
        hair.fall((-.6, 114.6, -9.9), .62, 1.5, .5, off=.95, tone="tan light", flick=(.2, 114.2, -7.0), side=-.05, strands=0, blade=(.8, .6, -.2), taper=.85, waist=.6)
        hair.fall((.8, 109.7, -9.6), .64, 1.5, .5, off=.95, tone="tan", flick=(1.4, 110.7, -7.7), side=-.05, strands=0, blade=(.8, .6, -.2), taper=.85, waist=.6)

        # Two sprigs that curl away from the whorl, and a few hairs of their own mind.
        root = W + (.5, -.1, 0)
        for s, long, high in ((1, 4.4, 1.9), (-1, 4.0, 1.7)):
            hair.lock((root, root + (.1, high * .75, s * .55), root + (.3, high, s * long * .45), root + (.5, high * .62, s * long * .80), root + (.6, -.35 - .3 * (s > 0), s * long * 1.05)),
                      .85, .38, "tan", rows=28, root=.35, waist=.45, taper=1.0, tag=9, bare=True, blade=(.75, .65, 0), shine=False)
        for way in (((0, 1.5, 1.8), (.2, 1.4, 5.6), (.2, -1.6, 8.0)), ((0, 1.2, -2.8), (0, .2, -6.6), (-.2, -3.2, -8.2))):
            hair.lock((root, *(root + np.array(p) for p in way)), .09, .07, "plain", rows=26, tag=9, bare=True)
        return hair

    def paint_face(self):
        c = Canvas(self.SKIN)
        SHADE = self.SHADE
        for s in (1, -1):
            c.fill(oval(s * 3.6, 105.3, 1.1, .5), (222, 142, 104), .34, .35)
        z = np.linspace(-7, 7, 240)
        shade = 109.2 + .7 * np.abs(((z * .40 + .35) % 1) - .5) * 2 - .035 * z * z
        c.fill(np.concatenate((np.stack((z, shade), 1), ((7, 113), (-7, 113)))), SHADE, .03, .60)
        amber = (56, 22, 12), (196, 88, 32), (104, 40, 20), (250, 158, 62)
        for s in (1, -1):
            c.eye(s, {
                "at": (2.72, self.EYE_LINE), "size": 1.12, "ink": self.INK, "colors": amber, "hollow": SHADE, "white": (232, 233, 236), "white shade": (166, 164, 178), "lid": .42,
                "upper": ((-1.42, -.10), (-1.0, .62), (.35, .92), (1.55, .30)),
                "lower": ((1.52, .20), (1.15, -1.14), (-.45, -1.42), (-1.42, -.12)),
                "iris": (.0, -.12, .84, .96), "pupil": (0, .06, .32, .38), "pupil color": (18, 8, 8), "lights": ((-.40, -.36, .13, .13), (.24, .30, .11, .13)),
                "lash": ((-1.48, -.22), (-1.04, .60), (.35, 1.00), (1.68, .32)), "wing": ((1.84, .18), (1.96, .08)),
                "lash wide": (.05, .17, .22, .25, .30, .24, .02),
                "lashes": ((((1.44, .12), (1.66, .0), (1.72, -.18)), (.12, .08, .01)),),
                "lines": ((((1.46, -.02), (1.10, -1.08), (.0, -1.36), (-.72, -1.14)), (.05, .09, .08, .01), (90, 44, 30)),
                          (((-1.15, .78), (-.5, 1.22), (.5, 1.36), (1.55, .86)), (.02, .06, .06, .02), (120, 66, 42)),
                          (((-.85, -1.46), (-.05, -1.72), (.85, -1.42)), (.01, .07, .01), (150, 94, 62)))})
            # Brows that rise towards each other: he is sorry already.
            brow = np.array(((.95, 109.8), (2.1, 110.1), (3.5, 109.85), (4.85, 108.95)))
            c.stroke(brow * (s, 1), (.12, .34, .36, .24, .02), self.INK)
            c.stroke(np.array(((.55, 109.4), (.78, 109.75), (1.0, 109.9))) * (s, 1), (.01, .05, .01), (140, 84, 54))
        c.fill(np.array(((.50, 105.95), (-.42, 105.75), (.06, 105.15))), (255, 226, 184), .025, .85)                    # the light on the nose
        c.stroke(np.array(((-.06, 104.98), (-.16, 104.82), (-.28, 104.72))), (.02, .11, .02), (92, 44, 28))
        c.stroke(np.array(((.32, 104.84), (.42, 104.86))), (.05, .05), (120, 66, 42))
        c.stroke(np.array(((.88, 103.44), (.45, 103.70), (-.10, 103.78), (-.85, 103.60))), (.03, .11, .09, .05), (104, 46, 32))
        c.stroke(np.array(((.30, 103.05), (0, 102.97), (-.30, 103.05))), (.01, .06, .01), (168, 108, 70))
        return c


if __name__ == "__main__":
    Haruki().main()
