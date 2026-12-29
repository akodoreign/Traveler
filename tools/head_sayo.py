"""Build Sayo's head (see head_model.py): a sunburnt young woman with freckles over the nose, calm brown eyes, a full straight fringe
and long dark-brown hair, two shorter locks turning in at the jaw, after bust/sayo/neutral.png and bath_neutral.png."""
import numpy as np

from head_model import AXIS, Canvas, Hair, Hang, Head, bezier, bump, oval, skin_of, smooth


class Sayo(Head):
    KEY, NAME = "trav_sayo", "trav_sayo_modelled_portrait_face"
    SKIN = skin_of("d36627")
    SHADE = np.array((188., 104., 62.))
    INK = (38, 20, 14)
    SCALP = (36, 22, 14)
    EAR_LINE = (124, 58, 34)
    NECK = Head.FEMALE_NECK
    SKULL = (
        (96.7,   1.6,  .30,  .6, 1.9),
        (99.6,   2.0,  .40,  .3, 1.9),
        (100.3,  3.6,  .75, -.2, 1.85),
        (100.75, 5.5, 1.15, -.7, 1.8),
        (101.1,  7.2, 1.55, -1.2, 1.75),
        (101.4,  7.98, 1.86, -1.6, 1.72),
        (101.8,  8.46, 2.34, -2.1, 1.70),
        (102.3,  8.70, 3.02, -2.6, 1.73),
        (102.9,  8.78, 3.80, -3.3, 1.80),
        (103.7,  8.86, 4.66, -4.1, 1.90),
        (104.7,  8.90, 5.32, -4.9, 2.00),
        (105.7,  8.88, 5.72, -5.5, 2.08),
        (106.6,  8.82, 5.92, -6.0, 2.13),
        (107.7,  8.78, 6.02, -6.3, 2.15),
        (109.0,  9.0, 6.06, -6.4, 2.15),
        (110.0,  9.06, 6.08, -6.4, 2.15))
    FORM = {"bridge": .40, "tip": .56, "tip y": 105.4, "nose wide": .52, "wings": .06, "mouth y": 103.6, "cheek": .20, "cheek y": 105.2, "socket": .30}
    EYE_LINE = 107.25
    EAR = {"x": -.75, "y": 106.6, "z": 5.95, "turn": 34, "size": 1.04}
    HAIRLINE = ((0, 113.6), (30, 113.2), (50, 111.6), (66, 109.4), (80, 108.4), (92, 107.8), (110, 104.6), (125, 103.0), (180, 102.4))
    HAIR = {"light": (86, 53, 31), "plain": (76, 46, 27), "mid": (58, 35, 21), "dark": (36, 22, 14), "under": (26, 16, 11)}
    HAIR_INK = (18, 9, 6)
    SHINE = {"light": ((184, 118, 72), .80)}
    LINES = 4
    PAINT_SEED = 14
    lie = Hang((AXIS, 109.6, 0.), front=9.45, back=9.25, top=9.25, right=7.55, left=7.55,
               fall=((82, .9, 1.20, .90), (92, .95, 1.14, .92), (99, 1.0, 1.06, .97), (104, 1.0, 1.02, 1.0)))

    def make_hair(self):
        on, W = self.lie.on, np.array((-.5, 118.65, 0.))
        hair = Hair(self.lie, W, self.TONES, seed=31)
        hair.cap(self, 118.3, sink=.18)
        long = dict(rows=46, taper=1.0, waist=.70, steps=(.10, .22, .34, .5, .66))

        # The long back: a dark inner curtain and two outer layers to the shoulder blades.
        for i, turn in enumerate(range(-176, 180, 22)):
            if abs(turn) > 100:
                hair.fall(on(turn, 87.0 + 1.2 * np.sin(i * 1.9), -.5), .84, 1.9, .5, off=.02, tone="mid", strands=0, root=.55, **long)
        for i, turn in enumerate(range(-180, 180, 17)):
            if abs(turn) > 118:
                hair.fall(on(turn + np.sin(i * 2.) * 2, 85.0 + 1.9 * np.sin(i * 2.7), .1), .86, 1.8, .66, off=.34 + .14 * (i % 2), tone="light" if i % 2 else "plain",
                          strands=1, root=.6, **long)
        for s in (1, -1):
            # Over the side of the head and behind the shoulder.
            for turn, to, y, wide, off, tone in ((96, 126, 87.4, 1.7, .42, "plain"), (106, 135, 86.0, 1.8, .60, "light"), (118, 143, 85.0, 1.8, .44, "plain")):
                hair.sweep(((s * turn, 118.3, -.1), (s * turn, 115.4, off), (s * turn, 110.0, off), (s * turn, 104.0, off), (s * (turn * .45 + to * .55), 99.0, off), (s * to, 94.0, off), (s * to, y, .1)),
                           wide, .62, tone, strands=1, rows=48, root=.5, taper=1.0, waist=.70)
            # In front of the shoulder, down to the breast; on her right the ear looks out before it.
            near = 74 if s > 0 else 62
            for turn, y, wide, off, tone in ((near, 88.6 + (s < 0) * .8, 1.45, .40, "light"), (near + 11, 87.0, 1.6, .54, "plain"), (near + 21, 88.0, 1.4, .36, "light")):
                hair.sweep(((s * 14, 118.4, .0), (s * turn * .72, 116.0, .38), (s * turn, 112.0, off), (s * turn, 107.5, off + .1), (s * turn * .98, 101.5, off), (s * (50 + turn * .14), 95.5, off + .1),
                            (s * (48 + turn * .12), y, off)), wide, .60, tone, strands=1, rows=48, root=.22, taper=1.0, waist=.72)
            # The shorter lock beside the cheek, turning in under the jaw.
            low = 101.0 if s > 0 else 100.6
            hair.sweep(((s * 8, 118.1, .1), (s * 34, 115.4, .42), (s * 50, 111.8, .50), (s * 55, 107.2, .45), (s * 55, 103.6, .50), (s * 50, 101.8, .35), (s * 43, low, .1)), 1.35, .52, "plain",
                       strands=1, rows=40, root=.22, taper=1.0, waist=.62)
            hair.sweep(((s * 6, 117.8, .0), (s * 28, 115.0, .30), (s * 43, 111.8, .34), (s * 48.5, 108.0, .22), (s * 48.5, 104.8, .25), (s * 44, 103.0, .1)), .85, .40, "light",
                       strands=0, rows=36, root=.22, taper=1.0, waist=.60)

        # The fringe: heavy pointed pieces down to the brows, parted a little left of the middle.
        for i, (turn, y, wide, off, side) in enumerate(((41, 108.0, 1.2, .22, .05), (32, 108.9, 1.3, .38, .04), (23, 108.6, 1.3, .24, .03), (14, 108.9, 1.35, .40, .02), (5, 108.4, 1.35, .26, -.02),
                                                        (-4, 109.1, 1.15, .38, .03), (-15, 109.7, 1.1, .22, -.05), (-24, 109.0, 1.3, .38, -.05), (-33, 108.7, 1.25, .24, -.05), (-42, 107.9, 1.2, .36, -.05))):
            hair.fall(on(turn, y, .28), .74, wide, .50, off=off, tone="light" if i % 2 else "plain", side=side, strands=1, taper=.80, waist=.62, root=.5)
        for turn, y in ((-9, 107.9), (18, 107.6), (37, 107.2)):         # thin ends between them
            hair.fall(on(turn, y, .30), .74, .42, .26, off=.34, tone="plain", side=.02, strands=0, taper=1.0, waist=.5)

        # Strands of every length that lie loose on the others and swing out over the shoulders.
        for turn, y, wide, off, swing, tone in ((58, 93.5, .95, .80, 5, "light"), (-54, 95.0, .90, .78, -6, "light"), (70, 90.6, 1.0, .92, -5, "plain"), (-72, 91.8, 1.05, .95, 6, "light"),
                                                (88, 96.2, .95, .86, 6, "light"), (-90, 94.4, 1.0, .90, -7, "plain"), (106, 91.0, 1.1, .92, -6, "light"), (-108, 97.0, 1.0, .88, 6, "light"),
                                                (126, 94.0, 1.1, .90, 5, "plain"), (-128, 91.4, 1.1, .92, -5, "light"), (148, 97.2, 1.1, .86, -5, "light"), (-150, 94.8, 1.1, .90, 5, "plain"), (172, 92.6, 1.1, .92, 5, "light")):
            hair.sweep(((turn * .5, 118.2, .05), (turn * .9, 115.8, off * .8), (turn, 111.5, off), (turn + swing * .3, 106.5, off), (turn + swing, 102.0, off + .1), (turn - swing * .4, (y + 101) / 2, off + .05),
                        (turn + swing * .8, y, off + .55)), wide, .50, tone, strands=1, rows=44, root=.2, taper=1.0, waist=.55)

        # Pieces that close the crown.
        for i, turn in enumerate((56, -56, 80, -80, 104, -104, 130, -130, 156, -156, 180)):
            hair.fall(on(turn, 111.4, .16), .8, 1.8, .40, off=.38 + .10 * (i % 2), tone="light" if i % 2 else "plain", strands=0, rows=26, root=.65, taper=1.2, waist=.55)
        for turn, y in ((-116, 88), (120, 90), (-70, 90)):              # single hairs that stand off
            hair.sweep(((turn, 110, .8), (turn, 102, 1.2), (turn, 95, 1.6), (turn, y, 1.5)), .15, .10, "plain", rows=34)
        return hair

    def paint_face(self):
        c = Canvas(self.SKIN)
        SHADE = self.SHADE
        for s in (1, -1):
            c.fill(oval(s * 3.5, 105.4, 1.4, .7), (240, 130, 84), .40, .42)
        z = np.linspace(-7, 7, 240)
        shade = 109.5 + .6 * np.abs(((z * .42 + .2) % 1) - .5) * 2 - .035 * z * z
        c.fill(np.concatenate((np.stack((z, shade), 1), ((7, 113), (-7, 113)))), SHADE, .03, .55)
        brown = (52, 24, 14), (146, 78, 36), (72, 34, 18), (222, 146, 80)
        for s in (1, -1):
            c.eye(s, {
                "at": (2.72, self.EYE_LINE), "size": 1.15, "ink": self.INK, "colors": brown, "hollow": SHADE, "white": (248, 244, 238), "white shade": (194, 172, 162), "lid": .38,
                "upper": ((-1.42, -.20), (-.98, .52), (.35, .86), (1.55, .38)),
                "lower": ((1.52, .34), (1.15, -1.05), (-.45, -1.36), (-1.42, -.20)),
                "iris": (.0, -.10, .88, 1.0), "pupil": (0, .10, .26, .32), "pupil color": (24, 10, 8), "lights": ((.30, .34, .18, .20), (-.34, -.42, .11, .13)),
                "lash": ((-1.48, -.30), (-1.02, .50), (.35, .92), (1.68, .40)), "wing": ((1.92, .34), (2.12, .40)),
                "lash wide": (.05, .20, .28, .32, .38, .32, .02),
                "lashes": ((((1.46, .24), (1.76, .12), (1.94, .16)), (.14, .09, .01)), (((1.16, .72), (1.52, .88), (1.76, 1.08)), (.12, .08, .01)), (((.72, .94), (.98, 1.18), (1.12, 1.36)), (.10, .06, .01)),
                           (((1.36, -.12), (1.60, -.28), (1.76, -.32)), (.09, .06, .01))),
                "lines": ((((1.46, .10), (1.10, -1.00), (.0, -1.30), (-.72, -1.08)), (.05, .09, .08, .01), (110, 50, 28)),
                          (((-1.15, .82), (-.5, 1.28), (.5, 1.42), (1.50, .98)), (.02, .06, .06, .02), (140, 72, 40)))})
            brow = np.array(((.98, 109.45), (2.1, 109.95), (3.5, 109.9), (4.75, 109.15)))
            c.stroke(brow * (s, 1), (.08, .24, .28, .20, .02), (62, 34, 22))
            # Freckles over the cheeks and across the nose.
        dice = np.random.default_rng(9)
        for i in range(120):
            fz = dice.normal(0, 2.1)
            fy = 105.45 - .30 * bump(abs(fz), 3.2, 1.4) + dice.normal(0, .30)
            if abs(fz) > 4.4 or fy > 105.95 or .0 < abs(fz) < .35:
                continue
            c.fill(oval(fz, fy, *dice.uniform(.045, .075, 2), 14), (170, 82, 42), .008, dice.uniform(.55, .9))
        c.fill(bezier(((.42, 105.72), (.0, 106.02), (-.46, 105.72), (.0, 105.36), (.42, 105.72)), 40), (255, 226, 176), .025, .9)                  # the light on the nose
        c.stroke(np.array(((.02, 105.02), (-.06, 104.86), (-.02, 104.70))), (.02, .11, .02), (110, 48, 28))
        c.stroke(np.array(((1.10, 103.74), (.55, 103.48), (-.45, 103.48), (-1.10, 103.80))), (.04, .10, .11, .10, .02), (116, 46, 30))
        c.stroke(np.array(((.34, 102.92), (0, 102.82), (-.34, 102.92))), (.01, .07, .01), (186, 100, 62))
        return c


if __name__ == "__main__":
    Sayo().main()
