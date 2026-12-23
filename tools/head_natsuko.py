"""Build Hiruma Natsuko's head (see head_model.py): a tanned scout with heavy brows, red-brown eyes and a scar over the nose, hair
pulled up into a high tail and a low one behind the ear, a fringe swept over the left brow; after bust/natsuko/neutral.png. Her
red headband is a model of its own, so that it makes way for a helmet."""
import numpy as np

from head_model import AXIS, Canvas, Hair, Hang, Head, bezier, bump, h, oval, skin_of, tube


class Natsuko(Head):
    KEY, NAME = "trav_natsuko", "trav_natsuko_modelled_portrait_face"
    SKIN = skin_of("e55a14")
    SHADE = np.array((188., 100., 34.))
    INK = (30, 20, 18)
    SCALP = (40, 28, 22)
    NECK = Head.FEMALE_NECK
    SKULL = (
        (96.7,   1.6,  .30,  .6, 1.9),
        (99.6,   2.0,  .40,  .3, 1.9),
        (100.2,  3.6,  .75, -.2, 1.85),
        (100.6,  5.6, 1.25, -.7, 1.8),
        (100.95, 7.3, 1.62, -1.2, 1.75),
        (101.2,  8.0, 1.88, -1.6, 1.70),
        (101.55, 8.55, 2.25, -2.1, 1.66),
        (102.0,  8.85, 2.80, -2.6, 1.68),
        (102.7,  8.92, 3.55, -3.3, 1.74),
        (103.5,  8.95, 4.32, -4.1, 1.83),
        (104.5,  8.95, 5.02, -4.9, 1.93),
        (105.5,  8.90, 5.46, -5.5, 2.05),
        (106.5,  8.82, 5.76, -6.0, 2.12),
        (107.7,  8.78, 5.90, -6.3, 2.15),
        (109.0,  9.0, 5.96, -6.4, 2.15),
        (110.0,  9.08, 6.0, -6.4, 2.15))
    FORM = {"bridge": .60, "tip": .66, "tip y": 105.15, "wings": .12, "mouth y": 103.45, "brow": .16}
    EAR = {"x": -.75, "y": 107.35, "z": 5.85, "turn": 34, "size": 1.16}
    HAIRLINE = ((0, 113.6), (28, 113.3), (44, 112.0), (56, 109.9), (66, 107.8), (74, 106.9), (84, 107.6), (105, 105.2), (120, 103.4), (180, 102.6))
    HAIRLINE_CAP = ((0, 113.75), (28, 113.45), (44, 112.2), (56, 110.1), (66, 107.9), (74, 106.9), (84, 107.6), (105, 105.0), (120, 103.1), (180, 102.2))
    SWATCHES = {"cloth": ("cloth", (228, 24, 22)), "cord": ("wrap", (222, 28, 26)), "dark cord": ("wrap", (150, 22, 26))}
    HAIR = {"light": (104, 74, 54), "plain": (94, 67, 49), "mid": (76, 54, 41), "dark": (62, 44, 34), "under": (34, 24, 21)}
    HAIR_INK = (24, 16, 14)
    SHINE = {"light": ((236, 170, 124), .85)}
    HEADBAND = "trav_natsuko_modelled_hachimaki"
    lie = Hang((AXIS, 109.4, 0.), front=9.0, back=8.0, top=7.75, right=6.75, left=6.75,
               fall=((101, .9, .62, .60), (103, .95, .74, .72), (106, 1., .93, .92)))
    KNOT = np.array((-2.1, 116.55, 0.))                     # where the high tail is tied
    RISE = np.array((-.42, .90, .0))
    LOW = np.array((-3.6, 102.3, 4.6))                      # and the low one, behind her right ear

    def add_things(self, part):
        t = np.linspace(-.3, 1.85, 13)
        tube(part, [self.KNOT + self.RISE * a for a in t], 1.06 + .10 * np.cos(np.linspace(0, 2 * np.pi, 13)), self.box["cord"], sides=20, tag=9)
        down = np.array((-.10, -.95, .32))
        tube(part, [self.LOW + down * a for a in np.linspace(-.1, 1.5, 11)], .78 + .08 * np.cos(np.linspace(0, 2 * np.pi, 11)), self.box["dark cord"], sides=16)

    def make_hair(self):
        K, on = self.KNOT, self.lie.on
        hair = Hair(self.lie, K, self.TONES, seed=5)
        hair.cap(self, 117.0, sink=.10)

        # Everything is combed up tight to the cord: roots along the hairline, two layers.
        line = lambda t: float(np.interp(abs(t), *np.array(self.HAIRLINE_CAP).T))
        hair.comb(line, K, self.RISE)
        for turn in (112, 136, 160, -176, -150, -124):       # the hair of the nape goes to the low tail
            hair.lock((on(turn, 105.6, .10), on((turn % 360) * .82 + 24, 104.0, .14), on(142, 103.2, .20), self.LOW + (0, .1, 0)), 1.25, .34, "mid", rows=18, root=.6, waist=.75, taper=1.3)

        # The fringe: from the parting over her right brow it sweeps across the forehead and flicks out past the left temple.
        P = (17, 114.9)
        for mid, tip, wide, tone, off in (((-6, 112.6, .30), (-40, 108.7, .55), 1.15, "plain", .2), ((-14, 113.4, .42), (-54, 108.9, .75), 1.35, "light", .3),
                                          ((-22, 114.1, .40), (-64, 109.5, .75), 1.35, "light", .3), ((3, 111.5, .30), (-27, 108.8, .5), 1.05, "plain", .2),
                                          ((-31, 114.4, .30), (-73, 110.0, .5), 1.25, "plain", .2)):
            end = on(tip[0] - 13, tip[1] - .2, tip[2] + 1.7) + (0, .15 if tip[0] < -50 else -.3, 0)
            hair.sweep(((P[0], P[1], .0), (mid[0] * .35 + P[0] * .5, (mid[1] + P[1]) / 2 + .3, off), mid, ((mid[0] + tip[0]) / 2 - 2, (mid[1] + tip[1]) / 2 - .15, .42), tip),
                       wide, .5, tone, strands=2, end=end, shine=False, root=.25, taper=1.05, waist=.55, rows=30)
        hair.sweep(((P[0] + 2, P[1], .0), (30, 113.5, .2), (43, 111.6, .2), (52, 109.6, .15)), .8, .34, "plain", root=.3, taper=1.1)

        # One long thin lock before each ear.
        for s, y in ((1, 98.6), (-1, 99.2)):
            hair.sweep(((s * 50, 111.4, .1), (s * 60, 108.4, .35), (s * 61, 104.5, 1.0), (s * 58, 101.5, 1.7)), .55, .32, "plain", strands=1,
                       end=(5.0, y, s * 6.2), root=.5, taper=1.1, waist=.6, rows=30)

        # The high tail springs back from the cord, arches over and falls behind her right shoulder to the jaw.
        T = K + self.RISE * 1.7
        heart = T + (-3.4, -3.0, 2.4)
        for i in range(17):
            a = i * 2.39996
            r = (i / 16) ** .5
            u, w = r * np.cos(a), r * np.sin(a)             # place in the tail's cross-section: u outward, w to the side
            wide = 1.35 - .25 * r
            tip = T + (-5.2 - 1.5 * u + .35 * np.sin(i * 1.7), -12.6 + 1.4 * np.sin(i * 2.3) + .8 * u, 4.6 + 2.5 * w)
            way = (T + (.45 * u, -.5, .45 * w), T + (-1.0 - .5 * u, 1.55 + 1.0 * u, .7 + .9 * w), T + (-3.4 - 1.2 * u, 1.3 + 1.4 * u, 2.0 + 1.6 * w),
                   T + (-5.4 - 1.6 * u, -1.8 + 1.0 * u, 3.4 + 2.1 * w), T + (-5.9 - 1.7 * u, -6.5, 4.4 + 2.4 * w), tip)
            hair.lock(way, wide, .62, "light" if u > .25 else "plain" if u > -.4 else "mid", rows=34, root=.42, waist=.70, taper=.95, tag=9, body=heart + (0, -3.0, 0), shine=False)
        for i, end in enumerate(((-7.9, -9.8, 7.9), (-8.6, -11.6, 3.4), (-3.2, -10.4, 7.4))):
            end = np.array(end)
            hair.lock((T, T + end * (.35, 0, .3) + (0, 2.2, 0), T + end * (.85, .4, .8), T + end), .34, .2, "plain", rows=26, tag=9, body=heart, shine=False)

        # The low tail.
        L = self.LOW + np.array((-.10, -.95, .32)) * 1.4
        for i in range(8):
            a = i * 2.39996
            r = (i / 7) ** .5
            u, w = r * np.cos(a), r * np.sin(a)
            hair.lock((L + (.3 * u, .25, .3 * w), L + (.75 * u + .1, -1.3, .75 * w + .55), L + (.7 * u + .5, -3.0, .7 * w + 1.1), L + (.25 * u + .9, -4.7 + .5 * np.sin(i * 2.1), .3 * w + 1.35)),
                      .78, .42, "plain" if i % 3 else "light", rows=22, root=.45, waist=.55, taper=1.1, body=L + (-.0, -2.2, .4), shine=False)
        return hair

    def paint_face(self):
        c = Canvas(self.SKIN, top=114.5)
        SHADE = self.SHADE
        for s in (1, -1):
            c.fill(oval(s * 3.7, 105.2, 1.2, .55), (232, 122, 66), .35, .40)
        # The shadow the fringe throws on her left brow and temple.
        c.fill(np.array(((.7, 114.5), (.2, 111.4), (-1.6, 109.9), (-3.6, 108.95), (-7, 108.4), (-7, 114.5))), SHADE, .04, .60)
        c.fill(np.array(((6.0, 114.5), (3.9, 112.4), (4.9, 110.5), (5.3, 107), (7, 107), (7, 114.5))), SHADE, .05, .45)
        red = (52, 14, 10), (168, 56, 26), (92, 24, 14), (222, 104, 48)
        for s in (1, -1):
            c.eye(s, {
                "at": (2.62, self.EYE_LINE), "ink": self.INK, "colors": red, "hollow": SHADE, "white shade": (186, 178, 178),
                "upper": ((-1.34, -.32), (-.98, .56), (.30, 1.10), (1.62, .50)),
                "lower": ((1.60, .44), (1.10, -.92), (-.40, -1.36), (-1.34, -.32)),
                "iris": (-.10, -.04, .80, .90), "pupil": (.0, .14, .30, .36), "pupil color": (16, 6, 6), "lights": ((.24, .34, .15, .17), (-.26, -.34, .07, .08)),
                "lash": ((-1.40, -.42), (-1.02, .56), (.30, 1.16), (1.74, .54)), "wing": ((2.02, .44), (2.30, .52)),
                "lash wide": (.05, .16, .22, .26, .34, .34, .02),
                "lashes": (((( .50, .92), (.62, 1.18), (.62, 1.42)), (.10, .06, .01)), (((1.00, .82), (1.24, 1.06), (1.30, 1.28)), (.11, .07, .01)),
                           (((1.36, .68), (1.70, .86), (1.84, 1.02)), (.12, .08, .01)), (((1.42, -.20), (1.62, -.34), (1.68, -.50)), (.08, .05, .01)),
                           (((1.10, -.62), (1.24, -.80), (1.26, -.94)), (.07, .05, .01)), (((.66, -.88), (.72, -1.08), (.70, -1.20)), (.07, .04, .01))),
                "lines": ((((1.52, .10), (1.12, -.88), (.0, -1.22), (-.90, -.86)), (.10, .08, .07, .02), (84, 34, 18)),
                          (((-1.15, .70), (-.55, 1.30), (.5, 1.52), (1.66, 1.02)), (.02, .07, .07, .02), (142, 66, 22)))})
            # Heavy straight brows that come down hard on the nose.
            brow = np.array(((.62, 109.10), (1.35, 109.80), (2.7, 110.55), (4.75, 110.35)))
            c.stroke(brow * (s, 1), (.50, .86, .80, .60, .30, .02), self.INK)
            for k, x in enumerate((.72, .95, 1.2)):                                          # the hairs at its root
                c.stroke(np.array(((x, 109.02 + k * .22), (x + .02, 109.5 + k * .22), (x + .2, 109.95 + k * .2))) * (s, 1), (.05, .12, .10), self.INK)
        # The old cut across the bridge of the nose.
        scar = np.array(((1.75, 106.35), (.9, 106.62), (.1, 106.25), (-.7, 106.48), (-1.65, 105.95)))
        c.stroke(scar - (0, .07), (.02, .26, .30, .26, .02), (206, 116, 48))
        c.stroke(scar, (.01, .11, .13, .11, .01), (150, 66, 24))
        c.stroke(np.array(((.55, 106.46), (.2, 106.30), (-.4, 106.36))), (.01, .05, .01), (250, 196, 132))
        # Nose: the shaded side and the line under the tip.
        c.fill(bezier(((-.10, 107.3), (-.62, 106.6), (-.85, 105.2), (-.20, 104.72), (-.25, 105.7), (-.10, 107.3)), 50), SHADE, .03, .80)
        c.stroke(np.array(((.34, 104.72), (.05, 104.55), (-.30, 104.62), (-.58, 105.0))), (.01, .11, .11, .01), (92, 38, 16))
        c.fill(oval(.18, 105.35, .13, .10), (255, 214, 160), .02, .8)
        c.stroke(np.array(((1.0, 103.45), (.4, 103.62), (-.4, 103.56), (-1.02, 103.34))), (.05, .12, .10, .13, .05), (92, 34, 18))
        c.fill(oval(-.05, 102.88, .42, .13), SHADE, .04, .75)
        return c

    def accessory(self, folder):
        """The red headband over the brow, knotted at the back with two short ends."""
        from head_model import Part
        part, cloth = Part(), self.box["cloth"]
        height = lambda t: 113.05 - 1.5 * (1 - np.cos(np.radians(t))) / 2
        _, path, up = self.band(part, self.make_hair(), height, 2.7, cloth, off=.06, thick=.26)
        back = path[0]
        self.bow(part, back, (-1, .1, 0), (0, 1, 0), cloth, loops=.55, tails=((.5, 4.6), (-.4, 3.6)), wide=1.7)
        self.save_accessory(folder, self.HEADBAND, part, self.pictures()[0])

    def person_entry(self, record):
        record.pop("headband", None)
        record["portraitAccessories"] = [{"mesh": self.HEADBAND, "headwear": True, "replacesHeadband": True}]


if __name__ == "__main__":
    Natsuko().main()
