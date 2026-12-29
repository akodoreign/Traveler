"""Build Ide Tamotsu's head (see head_model.py): a rugged man of fifty: long face, square jaw, heavy brow ridge, a big straight
red nose, thick crooked brows, laugh lines, a full dark beard, and brown hair swept back into a small knot in a gold ring, after bust/tamotsu/neutral.png."""
import numpy as np

from head_model import AXIS, Canvas, Hair, Head, Lie, bezier, bump, oval, skin_of, smooth, tube


class Tamotsu(Head):
    KEY, NAME = "trav_tamotsu", "trav_tamotsu_modelled_portrait_face"
    SKIN = skin_of("f08141")
    SHADE = np.array((196., 116., 62.))
    INK = (36, 20, 14)
    SCALP = (72, 42, 24)
    EAR_LINE = (124, 58, 30)
    NECK = (1.0, 3.05, 3.05, .22, .9)
    SKULL = (
        (96.7,   1.6,  .30,  .6, 1.9),
        (99.6,   2.2,  .50,  .3, 1.9),
        (100.1,  4.4, 1.40, -.2, 2.0),
        (100.45, 6.7, 2.35, -.7, 2.10),
        (100.8,  8.35, 3.05, -1.2, 2.22),
        (101.1,  8.85, 3.50, -1.6, 2.28),
        (101.6,  9.10, 4.05, -2.1, 2.34),
        (102.2,  9.10, 4.62, -2.7, 2.36),
        (102.9,  9.00, 5.14, -3.4, 2.34),
        (103.7,  8.92, 5.62, -4.1, 2.32),
        (104.7,  8.86, 5.78, -4.9, 2.27),
        (105.7,  8.82, 5.96, -5.5, 2.24),
        (106.6,  8.78, 6.06, -6.0, 2.22),
        (107.7,  8.72, 6.02, -6.3, 2.22),
        (109.0,  8.95, 5.98, -6.4, 2.22),
        (110.0,  8.95, 6.02, -6.4, 2.20))
    FORM = {"mouth y": 102.95, "socket": .62, "brow": .10, "chin": .22, "cheek": .10, "cheek y": 105.9}
    EYE_LINE = 107.75
    LONG, BROAD = .115, .01                             # the finished head is drawn this much longer and broader above the throat
    EAR = {"x": -.95, "y": 106.5, "z": 6.05, "turn": 32, "size": 1.14}
    HAIRLINE = ((0, 113.5), (8, 113.3), (16, 113.9), (27, 114.4), (36, 113.6), (43, 112.0), (49, 110.7), (56, 110.2), (62, 109.3), (70, 107.6), (88, 107.8), (105, 105.2), (120, 103.4), (180, 102.6))
    HAIRLINE_CAP = ((0, 113.65), (8, 113.5), (16, 114.05), (27, 114.5), (36, 113.75), (43, 112.2), (49, 110.9), (56, 110.4), (62, 109.5), (70, 107.8), (88, 107.8), (105, 105.0), (120, 103.1), (180, 102.2))
    SWATCHES = {"gold": ("metal", (255, 196, 60))}
    HAIR = {"light": (118, 69, 34), "plain": (102, 59, 29), "mid": (80, 46, 24), "dark": (50, 28, 16), "under": (32, 19, 12)}
    HAIR_INK = (24, 11, 6)
    SHINE = {"light": ((222, 156, 98), .80)}
    PAINT_SEED = 6
    lie = Lie((AXIS, 109.6, 0.), front=9.05, back=8.1, top=7.5, low=9.6, right=6.75, left=6.75)
    KNOT, RISE = np.array((-1.9, 116.4, -.2)), np.array((-.22, .96, -.12))

    def features(self, z, y):
        """His own nose, straight, long and broad; under it all the bones: a ridge over the eyes, cheekbones, hollow cheeks."""
        u = np.abs(z)
        out = super().features(z, y)
        end = smooth(104.15, 104.70, y)
        out = out + (.42 * bump(z, 0, .80) * smooth(109.0, 106.2, y) + .44 * bump(z, 0, 1.0) * bump(y, 105.15, .85)) * end + .50 * bump(u, 1.02, .46) * bump(y, 104.95, .55) * smooth(104.1, 104.6, y)
        ridge = .62 * bump(u, 2.5, 2.0) * bump(y, 109.0 - .05 * u, .78) + .26 * bump(z, 0, 1.1) * bump(y, 108.9, .8)     # it casts a shade on the eyes
        bones = .46 * bump(u, 4.1, 1.15) * bump(y, 106.0, .85) - .34 * bump(u, 4.2, 1.1) * bump(y, 104.4, .9)
        return out + ridge + bones + .16 * bump(z, 0, 1.6) * bump(y, 101.7, .6)

    def build(self):
        parts = super().build()
        for part in parts:                                    # a long face on a big man; the throat stays on the body's
            for p in part.p:
                up = np.maximum(p[:, 1] - 100.2, 0)
                k = 1 + self.BROAD * smooth(0, 2.5, up)
                p[:, 0], p[:, 2] = AXIS + (p[:, 0] - AXIS) * k, p[:, 2] * k
                p[:, 1] += up * self.LONG
        return parts

    def face_at(self, turn, y, off=0.):
        """A point off units outside the skin, by its turn round the head."""
        t = np.radians(turn)
        r = float(self.skull(np.float64(t), np.float64(y))) + off
        x, z = AXIS + r * np.cos(t), r * np.sin(t)
        return np.array((x + float(self.features(np.float64(z), np.float64(y))) * float(smooth(.1, .6, np.cos(t))), y, z))

    # The upper edge of the beard, by the turn from the front.
    BEARD = (0, 101.75), (9, 101.9), (14, 102.6), (19, 103.7), (27, 103.9), (38, 103.9), (50, 104.7), (60, 106.0), (69, 108.2), (80, 109.0)

    def add_things(self, part):
        t = np.linspace(.35, 1.85, 13)
        tube(part, [self.KNOT + self.RISE * a for a in t], 1.22 + .07 * np.cos(np.linspace(0, 4 * np.pi, 13)), self.box["gold"], sides=28, tag=9)

    def make_hair(self):
        K, R, on = self.KNOT, self.RISE, self.lie.on
        hair = Hair(self.lie, K, self.TONES, seed=8)
        hair.cap(self, 116.7, sink=.10)
        # Swept back from an uneven edge in clumps of every width: each springs up from the forehead and runs back to the ring.
        line = lambda t: float(np.interp(abs(t), *np.array(self.HAIRLINE_CAP).T))
        dice = np.random.default_rng(5)
        ring = lambda turn: K + np.array((np.cos(np.radians(turn)), 0, np.sin(np.radians(turn)))) * .85 + R * .1
        middle = self.lie.middle
        def back(turn, y, off, wide, thick, tone, **more):
            """One clump from the hairline to the knot, lifted by off in the first third."""
            a, far = on(turn, min(y, 116.2), -.05), ring(turn)
            way = [a]
            for t, lift in ((.12, .72 * off), (.34, off), (.66, .75 * off + .10)):
                v = (a - middle) * (1 - t) + (far - middle) * t
                if v[1] < 0:
                    v[1] *= .4
                e = v / np.linalg.norm(v)
                way.append(middle + e * (self.lie.reach(e) + lift))
            hair.lock((*way, far), wide, thick, tone, **{**dict(rows=30, root=.10, waist=.55, taper=1.25), **more})
        for turn in range(-180, 180, 7):                       # what lies underneath: short points along the hairline
            back(turn, line(turn) + (.45 if abs(turn) > 112 else .22 * np.sin(turn * 1.7)), .16, 1.15, .24, "mid" if turn % 2 else "plain", root=.06)
        turn, i = -178., 0
        while turn < 180:
            front = abs(turn) < 62
            wide = (1.7, .9, 1.35, 2.0, .75)[i % 5] * (1 if front else 1.05)
            back(turn + dice.uniform(-2, 2), line(turn) + (dice.uniform(-.30, .35) if front else .4 + dice.uniform(0, 1.6)), (.60 if front else .28) + dice.uniform(-.10, .22), wide, .52 if front else .42,
                 ("light", "plain", "light", "plain", "mid")[(i * 3) % 5])
            turn += wide * (6.2 if front else 7.4)
            i += 1
        for turn, high in ((-48, 1.4), (-22, 1.8), (6, 1.5), (30, 1.7), (52, 1.5), (80, 2.2), (-82, 2.4), (112, 3.), (-114, 3.), (148, 3.4), (-150, 3.)):      # a few ridges on top
            back(turn, line(turn) + high, .74, 1.15, .42, "light", root=.12)

        # Two strands that got away over the forehead, wisps at the ears and on the nape.
        F = on(-8, 113.9, .05)
        hair.lock((F, on(-14, 113.3, .75), on(-25, 111.2, .95), on(-32, 109.0, .85), on(-37, 107.2, .95)), .55, .26, "light", rows=30, root=.4, waist=.5, taper=1.0, shine=False)
        hair.lock((F, on(-13, 113.0, .60), on(-22, 110.9, .75), on(-29, 108.6, .75), on(-30, 106.4, .85), on(-27, 105.6, .9)), .26, .16, "plain", rows=30, root=.4, waist=.5, taper=1.0, shine=False)
        for s, y in ((1, 103.6), (1, 105.0), (-1, 106.6)):
            hair.lock((on(s * 46, 112.2, .05), on(s * 52, 110.8, .6), on(s * 60, 108.4, 1.0 + (y < 104) * .5), on(s * 58, (108 + y) / 2, 1.2), on(s * 52, y, 1.0)),
                      .42 if y < 104 else .26, .22, "plain", rows=30, root=.4, waist=.5, taper=1.0, shine=False)
        for turn, y in ((118, 101.2), (138, 100.8), (160, 101.3), (-178, 100.7), (-156, 101.4), (-134, 100.8), (-116, 101.5)):
            hair.lock((on(turn, 104.2, .0), on(turn, 103.0, .12), on(turn * 1.01, y, .9)), .75, .34, "mid", rows=16, root=.7, waist=.4, taper=1.1, shine=False)

        # The knot: a small ragged tuft that springs from the ring and rolls over to his left.
        T = K + R * 1.75
        heart = T + (-.2, 1.2, -.7)
        for i in range(24):
            a = i * 2.39996
            r = (i / 23) ** .5
            u, w = r * np.cos(a), r * np.sin(a)
            hair.lock((T + (.5 * u, -.35, .5 * w), T + (1.35 * u, .9 + .1 * w, .35 + 1.15 * w), T + (1.75 * u - .1, 2.1 + .5 * w, -.2 + 1.35 * w), T + (1.8 * u - .2, 2.6 + .6 * w, -1.5 + .5 * w),
                       T + (1.6 * u - .3, 1.8 + .4 * w, -2.7 - .3 * w), T + (1.4 * u - .4, .7 + .8 * np.sin(i * 2.2), -2.5 - .8 * w)), 1.12 - .2 * r, .50, "light" if w > .35 else "plain" if w > -.5 else "mid",
                      rows=30, root=.36, waist=.62, taper=.95, tag=9, body=heart, shine=False)
        for knee, tip in (((.3, 1.0, 1.3), (.6, .4, 2.6)), ((-.6, 1.3, 1.2), (-1.2, 2.0, 2.3)), ((1.1, 1.0, .4), (2.0, -.1, 1.2)), ((-1.4, 1.2, -.4), (-2.6, .2, -.8)), ((.7, 1.1, -1.4), (1.5, -.6, -2.8)),
                          ((-.4, 1.9, -1.4), (-1.0, 1.4, -3.9)), ((.5, 2.2, -.9), (.9, 3.4, -2.6))):
            knee, tip = np.array(knee), np.array(tip)
            hair.lock((T + knee * (.25, -.1, .25), T + knee * (.6, .7, .6), T + knee, T + tip), .46, .28, "plain", rows=18, root=.45, waist=.5, taper=1.0, tag=9, body=heart, shine=False)

        # The beard: short curved locks in rows from the ears to the chin, each row over the one below.
        at, edge = np.array(self.BEARD, float).T
        top = lambda t: float(np.interp(abs(t), at, edge))
        for row, (down, long, off, step) in enumerate(((2.5, 2.1, .04, 6.4), (1.3, 2.5, .10, 6.6), (.12, 2.5, .13, 6.6))):
            for i, turn in enumerate(np.arange(-79 + 3.7 * (row % 2), 81, step)):
                y = top(turn) - down + .22 * np.sin(i * 2.4)
                low = 101.6 + .8 * float(smooth(35, 75, abs(turn)))
                if y < low:
                    if row > 1 or y < low - 1.8:
                        continue
                    y = low
                k = np.sign(turn) * float(smooth(4, 20, abs(turn)))
                p = [self.face_at(turn - lean * k, max(y - long * t, 100.7), up) for t, lean, up in ((0, 0, -.06), (.3, 1.2, off), (.6, 3.4, off + .06), (.85, 6.0, off + .05))]
                tip = p[-1] + (.05, -long * .22 - (.45 if y < 103 else 0), 0)
                hair.lock((*p, tip), .98, .22, "mid" if (i + row) % 3 else "plain", rows=18, root=.50, waist=.40, taper=1.0, tag=1, body=(AXIS - 1., y + .6, 0), shine=False)
        for i, z in enumerate((-1.7, -1.0, -.35, .35, 1.0, 1.7)):       # the chin's own tuft
            a = self.skin_at(z, 101.75, .05)
            hair.lock((a, a + (.14, -.6, 0), a + (-.08, -1.3, -z * .10), a + (-.60, -2.0 + .24 * abs(z), -z * .28)), .95, .40, "mid" if i % 2 else "plain", rows=16, root=.45, waist=.42, taper=1.1, tag=1,
                      body=(AXIS + 2, 102.6, 0), shine=False)
        # The moustache: from under the nose out and down over the corners of the mouth.
        for s in (1, -1):
            for y0, z1, y1, z2, y2, z3, y3, wide, off, tone in ((103.95, .9, 103.85, 1.75, 103.45, 2.35, 102.45, .86, .20, "mid"), (104.15, 1.0, 104.18, 2.0, 103.75, 2.85, 102.85, .88, .32, "plain"),
                                                                (104.30, .9, 104.40, 2.1, 104.10, 3.15, 103.45, .66, .26, "mid")):
                lift = 0. if s > 0 else .26
                hair.lock((self.skin_at(s * .10, y0, .10), self.skin_at(s * z1, y1, off + .10), self.skin_at(s * z2, y2 + lift, off + .08), self.skin_at(s * z3, y3 + lift, off + .06)),
                          wide, .52, tone, rows=20, root=.6, waist=.45, taper=1.0, tag=1, body=(AXIS + 1, 103.8, 0), shine=False)
        return hair

    def mark(self, skin, theta, y, z):
        """The beard's ground colour and short drawn hairs at its edge, all round the jaw."""
        turn = np.degrees(theta)[None]
        Y = np.asarray(y)[:, None]
        at, edge = np.array(self.BEARD, float).T
        ragged = .16 * np.abs((turn * .52 % 1) - .5) * 2 + .10 * np.abs((turn * .83 % 1) - .5) * 2
        line = np.interp(np.abs(turn), at, edge) + .25 - ragged
        beard = smooth(line + .03, line - .03, Y) * smooth(99.9, 101.2, Y) * smooth(86, 82, np.abs(turn))
        tache = np.interp(np.abs(z), (0, .5, 1.4, 2.4, 3.0), (104.35, 104.55, 104.50, 104.1, 103.5))
        under = np.interp(np.abs(z), (0, .8, 1.6, 2.2, 3.0), (103.72, 103.62, 103.30, 102.6, 102.4))
        beard = np.maximum(beard, smooth(tache + .05, tache - .05, Y) * smooth(under - .05, under + .05, Y) * (np.abs(z) < 3.0) * (np.abs(turn) < 60))
        color = np.array((70., 40., 22.)) * (1 + .22 * np.sin(turn * 3.1 + Y * 2.0))[..., None]
        return skin + beard[..., None] * .96 * (color - skin)

    def paint_face(self):
        c = Canvas(self.SKIN, top=114.4)
        SHADE = self.SHADE
        line = (142, 70, 34)
        for s in (1, -1):
            c.fill(oval(s * 3.7, 106.0, 1.0, .5), (238, 134, 92), .35, .4)
            # The hollow of the cheek and the fold beside the nose.
            c.fill(bezier(((s * 5.0, 106.6), (s * 4.35, 105.6), (s * 3.55, 104.9), (s * 3.45, 103.6), (s * 4.1, 104.2), (s * 4.9, 105.2), (s * 5.0, 106.6)), 50), SHADE, .05, .50)
            c.stroke(np.array(((s * 1.35, 105.35), (s * 2.0, 104.95), (s * 2.7, 104.75), (s * 3.2, 104.2))), (.02, .12, .10, .02), line)
        dark = (30, 16, 12), (92, 54, 32), (44, 24, 16), (168, 108, 62)
        for s in (1, -1):
            up = .22 if s < 0 else 0.                         # his left brow is the raised one
            c.eye(s, {
                "at": (2.62, self.EYE_LINE), "ink": self.INK, "colors": dark, "hollow": SHADE, "white": (246, 243, 236), "white shade": (196, 178, 164), "lid": .26,
                "shadow": ((SHADE, .08, .95, ((-1.75, -.3), (-1.5, .75), (-.6, .95), (.4, 1.1), (1.8, .75), (1.6, .3), (.2, .5), (-1.0, .1), (-1.4, -.5))),),
                "upper": ((-1.30, -.34), (-.70, .02), (.40, .32), (1.42, .10)),
                "lower": ((1.40, .06), (1.0, -.54), (-.30, -.76), (-1.30, -.36)),
                "iris": (.0, -.14, .56, .58), "pupil": (0, 0, .27, .29), "pupil color": (14, 8, 8), "lights": ((.18, .22, .11, .12),),
                "lash": ((-1.38, -.42), (-.74, .0), (.40, .37), (1.52, .12)), "wing": ((1.68, .02), (1.82, -.08)),
                "lash wide": (.05, .20, .25, .26, .27, .20, .02), "lashes": (),
                "lines": ((((1.30, -.08), (.95, -.58), (-.2, -.78), (-.95, -.52)), (.03, .08, .07, .01), (96, 46, 26)),
                          (((-1.20, .10), (-.6, .50), (.5, .74), (1.60, .42)), (.02, .09, .09, .02), line),
                          (((-.95, -.86), (-.1, -1.18), (.9, -.98), (1.35, -.62)), (.01, .09, .08, .01), line),
                          (((1.72, .02), (2.10, .16), (2.55, .20)), (.02, .08, .01), line), (((1.70, -.16), (2.10, -.22), (2.50, -.36)), (.02, .08, .01), line),
                          (((1.58, -.36), (1.90, -.60), (2.20, -.88)), (.02, .07, .01), line))})
            brow = np.array(((.80, 108.35 + up), (1.7, 109.00 + up * 1.4), (3.4, 109.75 + up * 1.8), (5.0, 108.75 + up)))
            c.stroke(brow * (s, 1), (.55, .92, .98, .80, .46, .05), (50, 27, 16))
            path = bezier(brow, 26)
            for i in range(1, 20):                             # drawn hairs on the brow
                a = path[i]
                c.stroke(np.array((a + (-.06, -.24), a + (.16, .10), a + (.34, .36 - .012 * i))) * (s, 1), (.03, .09, .01), (34, 18, 12) if i % 4 else (96, 58, 32))
            c.stroke(np.array(((.52, 109.5), (.42, 109.05), (.55, 108.6))) * (s, 1), (.02, .11, .02), line)
        for y, long, bend in ((112.1, 2.6, .18), (111.3, 3.2, .26), (110.75, 1.5, .16)):    # lines on the forehead
            c.stroke(np.array(((long, y - bend), (long * .4, y + bend), (-long * .4, y + bend * 1.3), (-long, y))), (.01, .09, .08, .10, .01), (188, 104, 56))
        c.fill(np.array(((-1.2, 113.3), (-1.9, 113.2), (-1.7, 111.6), (-1.1, 111.7))), (255, 222, 178), .05, .6)
        # The nose: red, with a light on it and dark wings.
        c.fill(bezier(((0, 107.3), (1.0, 106.6), (1.75, 105.2), (1.2, 104.45), (0, 104.5), (-1.2, 104.45), (-1.75, 105.2), (-1.0, 106.6), (0, 107.3)), 60), (236, 126, 88), .10, .62)
        c.fill(np.array(((.05, 106.6), (.22, 106.5), (.20, 105.5), (.06, 105.4))), (255, 214, 190), .03, .9)
        c.fill(oval(-.42, 105.6, .13, .18), (255, 214, 190), .03, .8)
        for s in (1, -1):
            c.stroke(np.array(((s * 1.10, 105.55), (s * 1.62, 105.25), (s * 1.38, 104.65), (s * .95, 104.62))), (.02, .11, .10, .02), (140, 50, 32))
            if s > 0:                                          # the side of the nose away from the light
                c.fill(bezier(((.42, 107.9), (.62, 106.8), (.95, 105.9), (1.55, 105.2), (1.2, 104.7), (1.0, 105.6), (.52, 106.6), (.42, 107.9)), 50), (190, 84, 54), .05, .62)
            c.stroke(np.array(((s * .72, 104.62), (s * .48, 104.72), (s * .24, 104.60))), (.03, .13, .03), (96, 36, 26))
        # The mouth, pulled up on his left.
        c.stroke(np.array(((1.45, 102.86), (.6, 103.02), (-.8, 103.00), (-1.95, 103.72))), (.04, .16, .17, .16, .04), (86, 30, 20))
        c.stroke(np.array(((.75, 102.42), (0, 102.28), (-.85, 102.44))), (.02, .13, .02), (196, 106, 66))
        return c


if __name__ == "__main__":
    Tamotsu().main()
