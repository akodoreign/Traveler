"""Build Akodo Shizue's head (see head_model.py): a brown bob with a straight-cut fringe, wide eyes that glow from red to gold,
a fair face with a little warmth in it, after bust/shizue/neutral.png. The red headband with its bow on her left is a model of its
own, so that it makes way for a hat."""
import numpy as np

from head_model import AXIS, Canvas, Hair, Hang, Head, Part, bezier, oval, skin_of


class Shizue(Head):
    KEY, NAME = "trav_shizue", "trav_shizue_modelled_portrait_face"
    SKIN = skin_of("fbc7a8")
    SHADE = np.array((226., 176., 158.))
    INK = (36, 24, 22)
    SCALP = (50, 36, 32)
    EAR_LINE = (150, 96, 84)
    NECK = Head.FEMALE_NECK
    SKULL = (
        (96.7,   1.6,  .30,  .6, 1.9),
        (99.6,   2.0,  .40,  .3, 1.9),
        (100.4,  3.6,  .75, -.2, 1.85),
        (100.85, 5.4, 1.15, -.7, 1.8),
        (101.2,  7.1, 1.55, -1.2, 1.75),
        (101.5,  7.9, 1.90, -1.6, 1.72),
        (101.9,  8.40, 2.40, -2.1, 1.70),
        (102.4,  8.62, 3.05, -2.6, 1.72),
        (103.0,  8.72, 3.85, -3.3, 1.80),
        (103.8,  8.80, 4.68, -4.1, 1.90),
        (104.8,  8.85, 5.32, -4.9, 2.00),
        (105.8,  8.85, 5.70, -5.5, 2.08),
        (106.8,  8.80, 5.90, -6.0, 2.13),
        (107.8,  8.78, 6.00, -6.3, 2.15),
        (109.0,  8.95, 6.04, -6.4, 2.15),
        (110.0,  9.0, 6.06, -6.4, 2.15))
    FORM = {"bridge": .34, "tip": .50, "tip y": 105.55, "nose wide": .50, "wings": .05, "mouth y": 103.75, "cheek": .20, "cheek y": 105.0, "socket": .26, "brow": .05}
    EYE_LINE = 107.4
    EAR = {"x": -.8, "y": 106.6, "z": 5.95, "turn": 34, "size": .92}
    HAIRLINE = ((0, 113.4), (40, 113.0), (58, 111.2), (76, 109.0), (92, 107.0), (112, 104.4), (180, 102.8))
    SWATCHES = {"cloth": ("cloth", (236, 22, 20))}
    HAIR = {"light": (126, 84, 66), "plain": (116, 77, 61), "mid": (94, 62, 50), "dark": (56, 37, 32), "under": (40, 27, 25)}
    HAIR_INK = (30, 19, 18)
    SHINE = {"light": ((240, 168, 134), .88)}
    LINES = 4
    HEADBAND = "trav_shizue_modelled_hachimaki"
    lie = Hang((AXIS, 109.6, 0.), front=9.4, back=8.8, top=9.15, right=7.45, left=7.45,
               fall=((99.5, .99, 1.06, .90), (102, 1.0, 1.10, .97), (105, 1.0, 1.08, 1.02)))

    def make_hair(self):
        on, W = self.lie.on, np.array((-.4, 118.8, 0.))
        hair = Hair(self.lie, W, self.TONES, seed=3)
        hair.cap(self, 118.4)
        cut = dict(blunt=.24, waist=.74, taper=1.2)          # hair that was cut, not grown to a point

        # Inside of the bob: a lower, darker layer, then the outer one, all to one even line that tips inward.
        for turn in range(-172, 181, 22):
            if abs(turn) > 66:
                hair.fall(on(turn, 101.0 + .35 * np.sin(turn), -.35), .86, 1.75, .5, off=.10, tone="mid", strands=0, rows=30, root=.6, **cut)
        for i, turn in enumerate(range(-170, 181, 19)):
            if abs(turn) < 62:
                continue
            y = 99.9 + .45 * np.sin(i * 2.4) - .4 * np.cos(np.radians(turn)) + (.9 if abs(turn) > 140 else 0)
            hair.fall(on(turn + 2 * np.sin(i), y, .05), .84, 1.75, .66, off=.42 + .13 * (i % 2), tone="light" if i % 2 else "plain", strands=1, rows=34, root=.62, **cut)

        # The long side locks before the ears; the one on her left lies over a headband.
        for s in (1, -1):
            over = 5 if s < 0 else 0
            hair.sweep(((s * 6, 118.35, .0), (s * 40, 116.2, .35), (s * 56, 111.4, .62), (s * 62, 107.0, .60), (s * 64, 103.2, .55), (s * 62, 99.4, .15)), 1.75, .66,
                       "light" if s < 0 else "plain", strands=1, rows=36, root=.25, tag=over, **cut)
            hair.sweep(((s * 14, 118.2, .0), (s * 56, 115.8, .50), (s * 74, 111.2, .82), (s * 78, 106.8, .66), (s * 79, 103.0, .60), (s * 78, 99.6, .15)), 1.7, .66,
                       "plain" if s < 0 else "light", strands=1, rows=36, root=.25, tag=over, **cut)
            hair.sweep(((s * 30, 115.0, .0), (s * 45, 111.8, .25), (s * 50, 108.0, .30), (s * 50.5, 104.6, .28), (s * 48, 101.6, .05)), .85, .42, "plain", strands=0, rows=30, root=.3, taper=1.1, waist=.6, tag=over)
        # Two or three fine hairs that never lie down.
        hair.sweep(((70, 108.5, 1.1), (73, 104.0, 1.2), (69, 100.6, 1.0), (64, 98.2, .5)), .26, .16, "plain")
        hair.sweep(((-86, 107.5, 1.2), (-89, 103.0, 1.4), (-88, 99.3, 1.3)), .24, .16, "plain")

        # The fringe: broad pieces side by side, cut straight just above the eyes, with small gaps between them.
        for i, (turn, y, wide) in enumerate(((-37, 108.75, 1.12), (-24.5, 109.0, 1.08), (-12.5, 109.15, 1.10), (0, 108.95, 1.12), (12.5, 109.2, 1.10), (24.5, 108.95, 1.08), (37, 108.7, 1.12))):
            hair.sweep(((turn * .10, 118.5, -.05), (turn * .55, 116.9, .15), (turn * .85, 114.3, .24 + .10 * (i % 2)), (turn, 111.2, .28 + .10 * (i % 2)), (turn * 1.01, y, .10)),
                       wide, .46, "light", strands=1 if i in (1, 5) else 0, rows=30, root=.25, blunt=.50, waist=.62, taper=1.3)
        for turn, y in ((-31, 109.3), (-6, 109.7), (18.5, 109.5), (31, 109.2)):                     # slivers behind the gaps
            hair.sweep(((turn * .6, 115.6, -.05), (turn, 112.0, .06), (turn * 1.03, y, .02)), .5, .3, "plain", rows=22, root=.3, taper=1.1)
        # The crown: two curved locks at the parting.
        for s in (1, -1):
            hair.sweep(((s * -3, 118.65, .1), (s * 14, 118.0, .42), (s * 34, 116.2, .52), (s * 46, 113.4, .42)), 1.15, .42, "plain", rows=24, root=.2, taper=1.2, waist=.5)
        # Broad pieces from the whorl close the crown; their ends run under the band.
        for turn, y in ((22, 115.2), (-22, 115.2), (44, 114.6), (-44, 114.6)):
            hair.fall(on(turn, y, .12), .8, 1.8, .34, off=.22, tone="plain", strands=0, rows=24, root=.65, taper=1.3, waist=.55)
        for i, turn in enumerate((58, -58, 84, -84, 112, -112, 142, -142, 172)):
            hair.fall(on(turn, 111.6, .15), .8, 1.7, .42, off=.40 + .10 * (i % 2), tone="light" if i % 3 else "plain", strands=0, rows=26, root=.62, taper=1.3, waist=.55)
        return hair

    def paint_face(self):
        c = Canvas(self.SKIN)
        SHADE = self.SHADE
        for s in (1, -1):
            c.fill(oval(s * 3.55, 105.35, 1.25, .62), (250, 176, 160), .34, .60)
            for k in range(3):                                                                    # drawn blush
                x = 3.05 + .42 * k
                c.stroke(np.array(((s * x, 105.15), (s * (x + .18), 105.55))), (.01, .045, .01), (226, 128, 112))
        z = np.linspace(-7, 7, 240)
        shade = 109.0 + .30 * np.abs(((z * .46 + .5) % 1) - .5) * 2 - .012 * z * z
        c.fill(np.concatenate((np.stack((z, shade), 1), ((7, 113), (-7, 113)))), SHADE, .03, .70)
        for s in (1, -1):
            c.fill(np.array(((s * 7, 113), (s * 4.5, 113), (s * 4.75, 107.5), (s * 4.7, 103.0), (s * 7, 103.0))), SHADE, .07, .55)
        gold = (96, 22, 8), (240, 122, 10), (196, 28, 8), (255, 232, 40)
        for s in (1, -1):
            c.eye(s, {
                "at": (2.70, self.EYE_LINE), "ink": self.INK, "colors": gold, "hollow": SHADE, "white shade": (204, 190, 196),
                "upper": ((-1.36, -.42), (-1.05, .86), (.35, 1.40), (1.52, .42)),
                "lower": ((1.50, .30), (1.20, -1.18), (-.50, -1.50), (-1.36, -.44)),
                "iris": (.06, -.08, .92, 1.08), "pupil": (0, .16, .22, .30), "pupil color": (44, 8, 8),
                "lights": ((.26, .36, .15, .18), (-.52, -.46, .15, .13)),
                "lash": ((-1.44, -.62), (-1.10, .86), (.35, 1.52), (1.66, .46)), "wing": ((1.92, .40), (2.16, .62)),
                "lash wide": (.04, .16, .26, .33, .42, .40, .02),
                "lashes": (((( 1.44, .20), (1.80, .20), (2.02, .32)), (.14, .10, .01)), (((1.36, .02), (1.68, -.08), (1.84, -.02)), (.10, .07, .01)),
                           (((1.05, -.72), (1.20, -.92), (1.30, -.94)), (.08, .05, .01)), (((.70, -.98), (.78, -1.16), (.84, -1.20)), (.07, .05, .01))),
                "lines": ((((1.42, .02), (1.12, -1.10), (.0, -1.38), (-.60, -1.10)), (.05, .09, .07, .01), (120, 62, 52)),
                          (((-1.05, .92), (-.45, 1.56), (.55, 1.76), (1.45, 1.20)), (.02, .06, .06, .02), (170, 104, 88)))})
            # Thin, calm brows, seen through the ends of the fringe.
            c.stroke(np.array(((1.35, 109.55), (2.4, 110.05), (3.6, 110.0), (4.55, 109.45))) * (s, 1), (.10, .20, .16, .02), (72, 46, 40))
        c.fill(oval(.12, 105.75, .34, .30), (250, 190, 172), .09, .7)
        c.stroke(np.array(((-.06, 105.42), (-.12, 105.25), (-.20, 105.12))), (.02, .10, .02), (116, 66, 58))
        c.stroke(np.array(((.95, 103.88), (.45, 103.72), (-.45, 103.72), (-1.0, 103.94))), (.04, .11, .10, .11, .04), (134, 62, 56))       # a small smile
        c.fill(oval(0, 103.35, .34, .09), (246, 178, 160), .04, .8)
        return c

    def accessory(self, folder):
        """The headband: over the fringe, under the lock on her left, tied there in a bow with long ends."""
        part, cloth = Part(), self.box["cloth"]
        hair = self.make_hair()
        height = lambda t: 112.75 - .25 * (1 - np.cos(np.radians(t)))
        turns, path, up = self.band(part, hair, height, 1.75, cloth, off=.16, thick=.24)
        i = int(np.argmin(np.abs(turns + 118)))
        out = self.lie.out(path[i])
        self.bow(part, path[i] + out / np.linalg.norm(out) * .1, out, (0, 1, 0), cloth, loops=1.05, tails=((.25, 8.2), (-.55, 6.8)), wide=2.0)
        self.save_accessory(folder, self.HEADBAND, part, self.pictures()[0])

    def person_entry(self, record):
        record.pop("headband", None)
        record["portraitAccessories"] = [{"mesh": self.HEADBAND, "headwear": True, "replacesHeadband": True}]


if __name__ == "__main__":
    Shizue().main()
