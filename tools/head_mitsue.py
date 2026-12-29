"""Build Shosuro Mitsue's head (see head_model.py): long straight blue-black hair parted high on her right, that side drawn behind the
ear, the other half over the left brow; narrow red eyes under red paint, and a smile that knows something. After bust/mitsue/neutral.png."""
import numpy as np

from head_model import AXIS, Canvas, Hair, Hang, Head, bezier, oval, skin_of


class Mitsue(Head):
    KEY, NAME = "trav_mitsue", "trav_mitsue_modelled_portrait_face"
    SKIN = skin_of("f8ddc4")
    SHADE = np.array((214., 166., 152.))
    INK = (22, 16, 22)
    SCALP = (24, 34, 38)
    EAR_LINE = (120, 74, 70)
    NECK = Head.FEMALE_NECK
    SKULL = (
        (96.7,   1.6,  .30,  .6, 1.9),
        (99.6,   2.0,  .40,  .3, 1.9),
        (100.2,  3.6,  .75, -.2, 1.85),
        (100.6,  5.6, 1.15, -.7, 1.8),
        (100.95, 7.3, 1.45, -1.2, 1.72),
        (101.2,  8.0, 1.68, -1.6, 1.66),
        (101.55, 8.50, 2.00, -2.1, 1.62),
        (102.0,  8.80, 2.50, -2.6, 1.63),
        (102.7,  8.90, 3.22, -3.3, 1.70),
        (103.5,  8.95, 4.02, -4.1, 1.80),
        (104.5,  8.95, 4.82, -4.9, 1.92),
        (105.5,  8.90, 5.34, -5.5, 2.04),
        (106.5,  8.82, 5.68, -6.0, 2.12),
        (107.7,  8.78, 5.84, -6.3, 2.15),
        (109.0,  9.0, 5.92, -6.4, 2.15),
        (110.0,  9.08, 5.96, -6.4, 2.15))
    FORM = {"bridge": .56, "tip": .62, "tip y": 105.1, "nose wide": .50, "wings": .06, "mouth y": 103.3, "cheek": .10, "socket": .30, "chin": .16}
    EYE_LINE = 107.1
    EAR = {"x": -.75, "y": 106.8, "z": 5.75, "turn": 34, "size": 1.0}
    HAIRLINE = ((-180, 102.4), (-110, 104.2), (-92, 106.6), (-76, 109.0), (-58, 111.4), (-40, 113.2), (0, 114.2), (14, 114.6), (26, 113.0), (40, 111.1), (54, 109.7), (66, 108.8),
                (76, 108.3), (88, 109.2), (100, 108.4), (112, 104.6), (180, 102.4))
    HAIR = {"light": (41, 66, 72), "plain": (36, 58, 64), "mid": (30, 48, 54), "dark": (22, 35, 40), "under": (16, 25, 29)}
    HAIR_INK = (8, 14, 18)
    SHINE = {"light": ((126, 160, 178), .80)}
    LINES = 4
    PAINT_SEED = 4
    lie = Hang((AXIS, 109.6, 0.), front=9.45, back=9.2, top=9.4, right=7.35, left=7.65,
               fall=((82, .9, 1.18, .88), (92, .95, 1.12, .92), (99, 1.0, 1.05, .97), (104, 1.0, 1.02, 1.0)))

    def make_hair(self):
        on, W = self.lie.on, np.array((-.5, 118.8, .5))
        hair = Hair(self.lie, W, self.TONES, seed=12)
        hair.cap(self, 118.5, sink=.18)
        long = dict(rows=46, taper=1.0, waist=.72, steps=(.10, .22, .34, .5, .66))

        # Down her back to the shoulder blades: a dark inner curtain and two outer layers, straight, the ends thinning out.
        for i, turn in enumerate(range(-176, 180, 22)):
            if turn < -78 or turn > 118:
                hair.fall(on(turn, 86.0 + 1.2 * np.sin(i * 1.9), -.5), .84, 1.9, .5, off=.02, tone="mid", strands=0, root=.55, **long)
        for i, turn in enumerate(range(-172, 182, 17)):
            if abs(turn) > 122:
                hair.fall(on(turn + np.sin(i * 2.) * 2, 84.2 + 1.8 * np.sin(i * 2.7), .1), .86, 1.8, .66, off=.34 + .14 * (i % 2), tone="light" if i % 2 else "plain",
                          strands=1, root=.6, **long)

        # At the shoulders the hair parts: what lies over the side of the head goes behind them.
        for turn, to, y, wide, off, tone in ((-92, -124, 87.0, 1.7, .46, "plain"), (-104, -134, 85.4, 1.8, .60, "light"), (-117, -143, 84.6, 1.8, .44, "plain"), (126, 138, 85.6, 1.5, .40, "light"),):
            hair.sweep(((turn, 118.5, -.1), (turn, 115.6, off), (turn, 110.0, off), (turn, 104.0, off), ((turn * .45 + to * .55), 99.0, off), (to, 94.0, off), (to, y, .1)), wide, .62, tone,
                       strands=1, rows=48, root=.5, taper=1.0, waist=.72)
        # Her left: the hair hangs before the shoulder like a curtain, its inner edge along the cheek.
        for turn, y, wide, off, tone in ((-52, 88.5, 1.5, .40, "light"), (-64, 86.6, 1.7, .55, "plain"), (-77, 86.0, 1.7, .42, "light")):
            hair.sweep(((6, 118.7, .0), (turn * .62, 116.4, .38), (turn * .95, 112.2, off), (turn, 107.5, off), (turn, 101.0, off), (-46 + turn * .22, 95.0, off), (-46 + turn * .18, y, off - .1)),
                       wide, .62, tone, strands=1, rows=48, root=.22, taper=1.0, waist=.74)

        # Her right: drawn back over the ear, close to the head, and only then down.
        for a, b, y, wide, tone in (((24, 116.9), (62, 111.8), 109.2, 1.3, "light"), ((30, 117.4), (72, 112.6), 109.8, 1.4, "plain"), ((38, 117.8), (84, 113.4), 109.0, 1.5, "light"),
                                    ((20, 115.6), (50, 110.4), 108.6, 1.15, "plain"), ((21, 114.4), (46, 109.7), 108.2, .85, "light")):
            hair.sweep(((a[0] * .7, a[1] + .4, -.05), (a[0] + 12, a[1] - 1.4, .14), (b[0], b[1], .30), (b[0] + 24, y + 1.4, .36), (116, y - 1.4, .42), (121, y - 6.0, .55), (127, 95.0, .50), (129, 86.0 + wide, .2)),
                       wide, .46, tone, strands=0, rows=48, root=.22, taper=1.0, waist=.72)
        hair.sweep(((40, 113.4, .2), (52, 110.0, .5), (56, 105.8, .7), (55, 102.0, 1.0), (53, 98.8, .9)), .36, .22, "plain", rows=30, root=.4)        # a loose hair before the ear

        # The fringe from the parting over her left brow, in long overlapping wedges.
        P = (17, 116.7)
        for i, (turn, y, wide, off) in enumerate(((12, 109.7, 1.1, .22), (3, 106.6, 1.6, .42), (-8, 107.4, 1.65, .28), (-19, 107.0, 1.75, .46), (-31, 107.2, 1.8, .32), (-43, 105.9, 1.7, .48))):
            hair.sweep(((P[0], P[1] + .9, -.05), (P[0] * .55 + turn * .35, 116.2, .18), (turn * .82 + 2.5, 113.4, off), (turn * .96, 111.0, off), (turn * 1.02, y, .22)),
                       wide, .50, "light" if i % 2 else "plain", strands=1, rows=32, root=.22, taper=.95, waist=.58)
        # Two arched locks at the whorl, and pieces that close the crown.
        for s in (1, -1):
            hair.sweep(((s * 2, 118.85, .1), (8 + s * 16, 118.2, .40), (6 + s * 36, 115.8, .46), (6 + s * 48, 113.4, .36)), 1.1, .38, "plain", rows=24, root=.2, taper=1.1, waist=.55)
        for i, turn in enumerate((-70, 98, -96, 126, -124, 152, -152, 180)):
            hair.fall(on(turn, 111.0, .18), .8, 1.8, .40, off=.36 + .10 * (i % 2), tone="light" if i % 2 else "plain", strands=0, rows=26, root=.65, taper=1.2, waist=.55)
        for turn, y in ((52, 113.6), (68, 113.2), (82, 112.6)):
            hair.fall(on(turn, y, .10), .8, 1.7, .36, off=.20, tone="plain", strands=0, rows=26, root=.65, taper=1.2, waist=.55)
        # Single hairs that stand off at the sides.
        for turn, y in ((-128, 86), (132, 88)):
            hair.sweep(((turn, 110, .8), (turn, 102, 1.2), (turn, 95, 1.7), (turn, y, 1.5)), .15, .10, "plain", rows=34)
        return hair

    def paint_face(self):
        c = Canvas(self.SKIN, top=115.0)
        SHADE = self.SHADE
        # Shade under the fringe (her left half of the brow) and beside the drawn-back hair.
        c.fill(np.array(((1.6, 115), (1.2, 112.4), (.4, 110.0), (-1.0, 109.2), (-2.6, 108.9), (-4.4, 108.6), (-4.75, 105.5), (-4.6, 102), (-7, 102), (-7, 115))), SHADE, .04, .55)
        red = (74, 4, 10), (226, 22, 26), (120, 6, 14), (255, 92, 70)
        paint = (206, 26, 30)
        for s in (1, -1):
            c.eye(s, {
                "at": (2.78, self.EYE_LINE), "size": 1.27, "ink": self.INK, "colors": red, "hollow": SHADE, "white shade": (186, 170, 182), "lid": .30,
                # Red paint: along the upper lid, strongest at the outer corner, and a little under it.
                "shadow": ((paint, .13, .95, ((-.6, .30), (.4, .95), (1.6, 1.10), (2.25, .75), (2.0, .10), (1.2, .30), (.2, .55))),
                           (paint, .09, .90, ((.55, -.70), (1.3, -.62), (2.05, .02), (1.9, .35), (1.45, -.10), (1.0, -.45))),
                           ((224, 120, 110), .16, .55, ((-1.6, -.2), (-1.0, .75), (.3, 1.25), (1.6, 1.35), (1.4, .8), (-.8, .4)))),
                "upper": ((-1.46, -.42), (-.95, .10), (.40, .66), (1.58, .52)),
                "lower": ((1.56, .44), (1.15, -.60), (-.30, -1.02), (-1.46, -.42)),
                "iris": (.04, -.04, .74, .82), "pupil": (0, 0, .16, .20), "pupil color": (40, 2, 6), "lights": ((.22, .24, .10, .11),),
                "lash": ((-1.62, -.56), (-1.0, .08), (.40, .76), (1.70, .60)), "wing": ((2.02, .62), (2.32, .86)),
                "lash wide": (.03, .14, .20, .26, .34, .34, .02),
                "lashes": ((((1.30, .62), (1.62, .92), (1.72, 1.16)), (.13, .08, .01)), (((1.52, .52), (1.92, .68), (2.10, .92)), (.12, .08, .01)), (((.86, .72), (1.05, .98), (1.08, 1.16)), (.10, .06, .01)),
                           (((1.40, .02), (1.66, -.10), (1.80, -.28)), (.10, .06, .01)), (((1.08, -.34), (1.26, -.52), (1.34, -.68)), (.09, .06, .01)), (((.68, -.56), (.78, -.76), (.80, -.90)), (.08, .05, .01)),
                           (((.24, -.68), (.26, -.86), (.24, -.98)), (.07, .04, .01))),
                "lines": ((((1.50, .22), (1.10, -.52), (.10, -.84), (-.80, -.70)), (.10, .10, .08, .01), (60, 12, 20)),)})
            c.stroke(oval(s * 2.83, self.EYE_LINE - .04, .45, .54, 40), (.045, .045), (92, 4, 12), .9)                        # the ring round the pupil
            # Brows: thin, sharp, thrown up at the outer end.
            brow = np.array(((.78, 108.6), (1.7, 109.1), (3.0, 109.95), (4.70, 110.7)))
            c.stroke(brow * (s, 1), (.30, .27, .20, .12, .01), self.INK)
        c.fill(bezier(((-.10, 106.5), (-.72, 105.5), (-.80, 104.85), (-.16, 104.62), (-.24, 105.2), (-.10, 106.5)), 40), (216, 138, 122), .025, .8)
        c.stroke(np.array(((-.02, 104.74), (-.20, 104.60), (-.40, 104.66))), (.02, .09, .01), (104, 48, 48))
        c.stroke(np.array(((.38, 104.72), (.44, 104.74))), (.05, .05), (120, 66, 62))
        # The smile, drawn up further on her right.
        c.stroke(np.array(((1.42, 103.92), (1.0, 103.30), (-.2, 103.12), (-1.15, 103.46))), (.05, .12, .11, .10, .02), (96, 26, 32))
        c.stroke(np.array(((1.34, 104.06), (1.48, 103.94), (1.50, 103.78))), (.02, .08, .02), (120, 52, 50))
        c.fill(oval(.02, 102.70, .40, .10), (232, 152, 136), .04, .85)
        return c

    # ---- what else she wears on this head

    MASKS = ("A114", "A145", "A146", "A147", "A148", "A149", "A150", "A151", "A197")

    def person_entry(self, record):
        record["portraitMask"] = "trav_mitsue_modelled_shinobi_mask"

    def more_index(self, index, parts, names):
        import human_fit as h
        import human_fit_hats as hats
        lay = lambda folder, name, source: hats.write_model(folder, h.read(f"resource/{source}.pm"), name, self.lay_mask(source, (3.6, 7.6, .45), 2.98, .2))
        for item in self.MASKS:
            record = index["maskFits"][f"trav_mitsue:{item}"]
            record["mesh"] = lay("native_tailoring", f"trav_mitsue_modelled_{item.lower()}_eye_mask", f"native_tailoring/trav_mitsue_{item.lower()}_eye_mask")
        shinobi = "trav_mitsue_modelled_shinobi_mask"
        for folder in ("native_human", "native_tailoring"):
            lay(folder, shinobi, f"{folder}/trav_mitsue_shinobi_mask_4k")
        index["maskFits"]["trav_mitsue:A174"]["mesh"] = index["costumeAccessories"]["shinobi_mask"]["mesh"] = shinobi
        # The headgear of her disguises was cut for the former, larger head.
        old, new = {"eye": 107., "crown": 121., "wide": 8.893, "x": .466, "z": .301}, hats.measure(self.NAME)
        for kind, record in index["costumeHeads"].items():
            s = new["wide"] / old["wide"]
            tall = (new["crown"] - new["eye"]) / (old["crown"] - old["eye"])
            fit = np.array((s, tall, s, new["x"] - old["x"] * s, new["eye"] - old["eye"] * tall, new["z"] - old["z"] * s))
            if kind == "fox":                           # only a cord with ears: round the hair, the ears upright on the crown
                s = tall = .93
                fit = np.array((s, tall, s, new["x"] - old["x"] * s, new["crown"] + .7 - old["crown"] * tall, new["z"] - old["z"] * s))
            record["fit"] = [round(float(v), 3) for v in fit]
            if "face" in record:
                record["face"] = f"{self.NAME}_{kind}"
                self.save(h.PROJECT / "resource/native_human", record["face"], self.pressed(parts, [("native_tailoring/" + record["mesh"], kind == "soldier", fit)]), names)


if __name__ == "__main__":
    Mitsue().main()
