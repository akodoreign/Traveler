"""Build Kakita Rensei's head (see head_model.py): a white bob parted over a high forehead, a tied-up spray of hair, sleepy blue
eyes, two dots for brows and the small mole under his left eye, after bust/rensei/neutral.png."""
from pathlib import Path

import numpy as np

import human_fit as h
from head_model import AXIS, Canvas, Hair, Hang, Head, bezier, bump, oval, skin_of, smooth, tube


class Rensei(Head):
    KEY, NAME = "trav_rensei", "trav_rensei_modelled_portrait_face"
    SKIN = skin_of("f6cfc4")                              # paler and pinker than the body was painted: see BODY
    SHADE = np.array((206., 178., 200.))
    INK = (34, 36, 46)
    SCALP = (150, 166, 194)
    #    y      front  side  back   roundness
    SKULL = (
        (96.7,   1.6,  .30,  .6, 1.9),
        (99.6,   2.0,  .40,  .3, 1.9),
        (100.2,  3.6,  .75, -.2, 1.85),
        (100.6,  5.5, 1.20, -.7, 1.8),
        (100.95, 7.3, 1.55, -1.2, 1.75),
        (101.2,  7.95, 1.72, -1.6, 1.70),
        (101.55, 8.50, 2.10, -2.1, 1.66),
        (102.0,  8.92, 2.65, -2.6, 1.66),
        (102.7,  8.97, 3.40, -3.3, 1.72),
        (103.5,  8.98, 4.22, -4.1, 1.82),
        (104.5,  8.95, 5.05, -4.9, 1.93),
        (105.5,  8.90, 5.58, -5.5, 2.05),
        (106.5,  8.80, 5.86, -6.0, 2.12),
        (107.7,  8.78, 6.00, -6.3, 2.15),
        (109.0,  9.0, 6.06, -6.4, 2.15),
        (110.0,  9.08, 6.08, -6.4, 2.15))
    HAIRLINE = ((0, 115.0), (14, 114.6), (32, 113.2), (44, 111.4), (56, 108.6), (75, 107.4), (100, 105.5), (125, 103.6), (180, 102.6))
    HAIRLINE_CAP = ((0, 115.3), (14, 114.9), (32, 113.5), (44, 111.8), (56, 109.0), (75, 107.2), (100, 105.0), (125, 103.0), (180, 102.0))
    EYE_LINE = 107.25
    SWATCHES = {"cord": ("wrap", (206, 40, 46))}
    HAIR = {"light": (236, 241, 250), "plain": (224, 232, 246), "mid": (190, 205, 230), "dark": (128, 146, 180), "under": (138, 156, 190)}
    HAIR_INK = (138, 153, 184)
    RIM = .40
    SHINE = {"light": ((255, 255, 255), .95)}
    TIPS = ((178, 196, 226), .45)
    LINES = 4
    lie = Hang((AXIS, 109.4, 0.), front=9.35, back=8.5, top=8.3, right=7.15, left=7.15,
               fall=((100, 1.0, 1.10, .86), (103, 1.0, 1.10, .95), (106, 1.0, 1.05, 1.0)))

    def features(self, z, y):
        u = np.abs(z)
        nose = .48 * bump(z, 0, .60) * smooth(108.2, 105.7, y) * smooth(104.75, 105.15, y)
        nose += .62 * bump(z, 0, .52) * bump(y, 105.38, .55) * smooth(104.75, 105.15, y)
        socket = -.20 * bump(u, 2.72, 1.5) * bump(y, self.EYE_LINE, .95)
        lid = .10 * bump(u, 2.72, 1.2) * bump(y, self.EYE_LINE, .75)
        brow = .03 * bump(u, 2.4, 1.9) * bump(y, 109.4, .8)
        lips = (.10 * bump(y, 103.95, .22) + .12 * bump(y, 103.42, .24) - .08 * bump(y, 103.68, .10)) * bump(z, 0, .85)
        chin = .12 * bump(y, 102.0, .5) * bump(z, 0, 1.1) - .08 * bump(y, 102.75, .35) * bump(z, 0, 1.2)
        cheek = .16 * bump(u, 3.6, 1.5) * bump(y, 105.2, 1.2)
        return nose + socket + lid + brow + lips + chin + cheek

    KNOT = np.array((-1.1, 117.35, 0.))

    def add_things(self, part):
        up = np.array((-.16, 1., -.10))
        path = [self.KNOT + up * t for t in np.linspace(-.3, 2.05, 13)]
        wide = 1.06 + .16 * np.cos(np.linspace(0, 2 * np.pi, 13)) - .10 * np.linspace(-1, 1, 13)
        tube(part, path, wide, self.box["cord"], sides=20, tag=9)

    def make_hair(self):
        K = self.KNOT
        hair = Hair(self.lie, K + (0, .55, 0), self.TONES, seed=11)
        hair.cap(self, 117.5)
        on = self.lie.on

        # Back and sides, two layers, from the cord straight down to a ragged edge on the neck.
        for i, (turn, y, wide) in enumerate(((-168, 100.6, 1.25), (-146, 101.3, 1.25), (-124, 100.9, 1.2), (124, 101.2, 1.2), (146, 100.6, 1.25), (168, 101.4, 1.25))):
            hair.sweep(((turn, 108, -.1), (turn, 105, 0.), (turn, y + 1.6, .1), (turn * 1.01, y, .55)), wide, .5, "mid", strands=1, root=.8)
        low = (-172, 101.7), (-150, 102.4), (-129, 101.4), (-108, 102.0), (-88, 101.2), (88, 101.6), (107, 101.0), (128, 102.1), (150, 101.5), (172, 102.6)
        for i, (turn, y) in enumerate(low):
            hair.fall(on(turn * 1.03, y, .85 - .3 * (i % 2)), .84, 1.55, .6, off=.25, tone="mid", side=0., strands=0, taper=.95, waist=.66, rows=30)
        high = (-160, 103.4), (-138, 102.6), (-116, 103.3), (-95, 102.3), (-76, 102.9), (77, 103.2), (96, 102.2), (117, 103.0), (139, 103.6), (161, 102.8), (180, 103.7)
        for i, (turn, y) in enumerate(high):
            hair.fall(on(turn * (1.0 + .03 * (i % 2)), y, 1.05 - .35 * (i % 2)), .84, 1.7, .72, off=.60 + .16 * (i % 2), tone="light" if i % 3 == 1 else "plain",
                      strands=1, taper=.9, waist=.68, rows=30)

        # The parting: from the point over the forehead the hair falls to both sides and frames the face to the jaw.
        for s in (1, -1):
            long = .9 if s < 0 else 0.
            hair.sweep(((s * 3, 116.7, -.1), (s * 25, 114.4, .0), (s * 45, 110.9, .1), (s * 55, 107.0, .15), (s * 57, 103.6, .1), (s * 55, 101.3 - long, .25)),
                       1.75, .6, "plain", strands=2, root=.12, taper=1.05, waist=.6, rows=32)
            hair.sweep(((s * .5, 115.7, -.45), (s * 13, 114.1, -.35), (s * 29, 111.4, -.2), (s * 40, 108.2, .05), (s * 44, 105.6, .15), (s * 42.5, 102.8, .1)),
                       1.35, .5, "light", strands=1, root=.12, taper=1.05, waist=.55, rows=32)
            hair.sweep(((s * 10, 117.0, .2), (s * 38, 115.2, .45), (s * 60, 111.6, .65), (s * 70, 107.0, .65), (s * 73, 103.6, .6), (s * 74, 101.2 - long * .4, .95)),
                       1.75, .65, "light", strands=2, root=.12, taper=1.0, waist=.62, rows=32)
            hair.sweep(((s * 40, 116.9, .3), (s * 70, 114.6, .5), (s * 84, 110.6, .8), (s * 89, 106.4, .8), (s * 91, 103.2, .95), (s * 94, 102.0, 1.6)),
                       1.6, .6, "plain", strands=2, root=.12, taper=1.0, waist=.6, rows=32)
        # Fine loose hairs before the ears.
        hair.sweep(((-50, 108.5, .6), (-53, 105.0, .7), (-49, 102.0, .8), (-46, 99.9, .5)), .42, .22, "plain")
        hair.sweep(((47, 108.0, .6), (50, 105.0, .6), (47, 102.6, .6), (43, 101.2, .4)), .40, .22, "plain")

        # Hair drawn up to the cord: short tight locks over the crown.
        for i, turn in enumerate(range(-165, 181, 30)):
            a = on(turn * (1 if abs(turn) > 20 else .12), 113.4 if abs(turn) > 60 else 115.0, .12)
            b = K + (np.cos(np.radians(turn)) * .75, .75, np.sin(np.radians(turn)) * .75)
            m = on(turn, 116.4 if abs(turn) > 60 else 116.9, .34)
            hair.lock((a, m, (m + b) / 2 + (0, .30, 0), b), 1.35, .34, "light" if i % 3 == 0 else "plain", rows=20, root=.02, waist=.75, taper=1.6, shine=False)

        # The spray above the cord: it springs up and falls over to his left.
        T = K + np.array((-.16, 1., -.10)) * 1.75
        heart = T + (-.1, .5, -1.4)
        spray = (((.6, 3.0, .9), (1.0, 4.0, 2.3), 0.86, "plain"), ((-.6, 3.2, 1.1), (-1.6, 3.9, 2.7), 0.91, "plain"), ((-.3, 2.4, 1.6), (-.6, 2.2, 3.2), 0.69, "mid"),
                 ((1.2, 3.8, .0), (2.5, 4.6, -.7), 1.10, "light"), ((-1.3, 3.9, .1), (-3.0, 4.6, -.4), 1.10, "plain"), ((.2, 4.6, -.3), (.5, 5.2, -2.4), 1.31, "light"),
                 ((1.2, 4.2, -1.4), (2.5, 3.6, -3.9), 1.24, "light"), ((-1.2, 4.3, -1.3), (-2.8, 3.5, -3.7), 1.24, "light"), ((.1, 4.4, -1.8), (.2, 3.4, -5.0), 1.38, "light"),
                 ((1.0, 3.5, -2.3), (1.8, 1.7, -5.3), 1.24, "plain"), ((-1.0, 3.5, -2.3), (-1.9, 1.6, -5.2), 1.24, "plain"), ((.0, 3.3, -2.8), (-.1, .9, -5.7), 1.31, "light"),
                 ((.7, 2.4, -2.5), (1.1, .1, -4.6), 1.03, "mid"), ((-.7, 2.4, -2.5), (-1.0, -.1, -4.5), 1.03, "mid"), ((1.9, 2.9, -.9), (3.4, 2.0, -2.2), 0.97, "plain"),
                 ((-1.9, 2.9, -.9), (-3.7, 2.0, -2.0), 0.97, "plain"), ((.0, 1.9, -2.4), (.1, -.7, -3.7), 0.83, "mid"))
        for i, (knee, tip, wide, tone) in enumerate(spray):
            knee, tip = np.array(knee), np.array(tip)
            start = T + (knee[0] * .22, -.25, knee[2] * .22)
            hair.lock((start, T + knee * (.32, .36, .30), T + knee * (.72, .80, .72), T + (knee + tip) / 2 + (0, .35, 0), T + tip), wide, .5, tone,
                      rows=22, root=.40, waist=.58, taper=1.0, tag=9, body=heart, shine=False)
        for tip in ((.4, 2.6, 3.6), (-1.0, .4, -6.2), (2.9, 3.3, -3.6), (-3.4, 3.0, -3.0)):      # single flying hairs
            tip = np.array(tip)
            hair.lock((T, T + tip * (.3, .5, .25) + (0, 1.2, 0), T + tip * (.7, .85, .7) + (0, .8, 0), T + tip), .26, .16, "plain", rows=18, tag=9, body=heart, shine=False)
        return hair

    BODY = "trav_rensei_modelled_body"                  # the same body in the skin colour of this face ("skin" in native_human/index.json)

    def accessory(self, folder):
        text = h.read(f"resource/native_human/{self.KEY}.pm").decode("utf8")
        assert text.count("0x9c7258ff") == 4
        (Path(folder) / f"{self.BODY}.pm").write_bytes(text.replace("0x9c7258ff", "0xf6cfc4ff").encode())

    def person_entry(self, record):
        record["skin"] = self.BODY

    def paint_face(self):
        c = Canvas(self.SKIN, top=115.5)
        SHADE = self.SHADE
        for s in (1, -1):
            c.fill(oval(s * 3.7, 105.1, 1.2, .6), (255, 176, 176), .38, .40)
            shadow = ((s * .1, 114.6), (s * .1, 113.65), (s * 2.6, 112.0), (s * 4.1, 109.9), (s * 4.7, 107.2), (s * 4.75, 103.0), (s * 7, 103.0), (s * 7, 114.6))
            c.fill(np.array(shadow), SHADE, .10, .55)                              # what the hair throws on the skin
        c.fill(oval(1.15, 112.0, .22, .32), (248, 236, 226), .03, .75)             # the light on the high forehead
        blue = (22, 50, 104), (60, 146, 226), (30, 88, 170), (164, 226, 252)
        for s in (1, -1):
            c.eye(s, {
                "at": (2.74, self.EYE_LINE), "size": 1.12, "ink": self.INK, "colors": blue, "hollow": SHADE,
                "upper": ((-1.52, .02), (-.95, .50), (.45, .66), (1.62, .18)),
                "lower": ((1.60, .12), (1.15, -1.02), (-.45, -1.34), (-1.52, .0)),
                "iris": (-.02, -.18, .88, .95), "pupil": (0, .04, .20, .44), "pupil color": (14, 28, 62),
                "lash": ((-1.58, -.08), (-.98, .48), (.45, .70), (1.72, .20)), "wing": ((1.98, .08), (2.16, .10)),
                "lash wide": (.08, .18, .24, .27, .33, .30, .02),
                "lashes": (((( 1.40, .10), (1.72, -.04), (1.84, -.26)), (.14, .09, .01)), (((-1.40, .02), (-1.62, .02), (-1.72, -.10)), (.08, .05, .01))),
                "lines": ((((1.50, -.18), (1.08, -.98), (.0, -1.28), (-.72, -1.00)), (.03, .08, .07, .01), (92, 66, 66)),
                          (((-1.20, .62), (-.5, .98), (.5, 1.06), (1.50, .72)), (.02, .06, .06, .02), (120, 80, 72)),
                          (((-.75, 1.06), (-.1, 1.24), (.6, 1.22)), (.01, .045, .01), (140, 98, 88)))})
            # Two short white dots for brows, each with its drawn edge; the skin between eye and brow is in shade.
            lift, lean = (.0, .30) if s > 0 else (-.06, .02)
            c.fill(np.array(((s * 1.0, 109.35), (s * .75, 108.2), (s * 1.45, 108.9))), SHADE, .12, .35)
            a, b = np.array((s * 1.05, 109.45 + lift - lean * .5)), np.array((s * 2.65, 109.70 + lift + lean))
            over = np.array((a, (a + b) / 2 + (0, .62), b))
            below = np.array((b, (a + b) / 2 + (0, -.22), a))
            brow = np.concatenate((bezier(over, 30), bezier(below, 30)))
            c.fill(brow + (0, -.10), SHADE, .06, .4)
            c.fill(brow, (240, 245, 252))
            c.stroke(np.concatenate((brow, brow[:2])), (.05, .05), (74, 74, 92))
        c.fill(oval(-2.86, 105.36, .085, .085, 24), self.INK)                       # the mole under his left eye
        c.fill(oval(.10, 105.45, .42, .42), (226, 158, 140), .10, .65)
        c.stroke(np.array(((-.02, 105.30), (-.12, 105.05), (-.02, 104.92), (.10, 104.90))), (.01, .08, .07, .01), (112, 66, 60))
        c.stroke(np.array(((.88, 103.70), (.35, 103.74), (.02, 103.70))), (.04, .10, .06), (112, 60, 56))
        c.stroke(np.array(((-.12, 103.69), (-.45, 103.68), (-.80, 103.58))), (.06, .10, .04), (112, 60, 56))
        c.stroke(np.array(((.30, 103.05), (0, 102.98), (-.30, 103.05))), (.01, .06, .01), (178, 128, 112))
        return c


if __name__ == "__main__":
    Rensei().main()
