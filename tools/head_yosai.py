"""Build Togashi Yosai's head (see head_model.py): shaven, broad in the jaw, eyes closed over a wide smile, big ears, and the blue
tattoos of the order over brow, temples, cheeks, chin and neck, after bust/yosai/neutral.png."""
import numpy as np

import cv2
from head_model import AXIS, Canvas, Hair, Head, Lie, bezier, bump, oval, skin_of, smooth


class Yosai(Head):
    KEY, NAME = "side_yosai", "side_yosai_modelled_portrait_face"
    SKIN = skin_of("a34921")
    SHADE = np.array((160., 84., 48.))
    INK = (34, 18, 14)
    BLUE = np.array((8., 126., 206.))
    EAR_LINE = (104, 44, 26)
    CROWN = 6.9
    NECK = (1.0, 3.05, 3.05, .22, .9)
    SKULL = (
        (96.7,   1.6,  .30,  .6, 1.9),
        (99.6,   2.2,  .50,  .3, 1.9),
        (100.1,  4.2, 1.10, -.2, 1.9),
        (100.5,  6.3, 1.95, -.7, 1.95),
        (100.85, 7.9, 2.60, -1.2, 2.0),
        (101.1,  8.42, 2.95, -1.6, 2.02),
        (101.5,  8.80, 3.45, -2.1, 2.04),
        (102.1,  8.98, 4.10, -2.7, 2.06),
        (102.9,  8.98, 4.78, -3.4, 2.08),
        (103.7,  8.92, 5.26, -4.1, 2.10),
        (104.7,  8.88, 5.62, -4.9, 2.12),
        (105.7,  8.84, 5.84, -5.5, 2.14),
        (106.6,  8.80, 5.98, -6.0, 2.15),
        (107.7,  8.78, 6.08, -6.4, 2.15),
        (109.0,  8.98, 6.18, -6.5, 2.14),
        (110.0,  9.00, 6.24, -6.55, 2.12))
    FORM = {"bridge": .58, "tip": .74, "tip y": 105.2, "nose wide": .66, "wings": .22, "mouth y": 103.45, "socket": .20, "brow": .26, "chin": .22, "cheek": .30, "cheek y": 105.7}
    EYE_LINE = 107.6
    HAIRLINE = None
    OWN_HATS = False                                    # those sat over the eyes; the shared ones are seated on this head
    EAR = {"x": -.95, "y": 106.6, "z": 6.05, "turn": 42, "size": 1.22}
    HAIR = {"light": (84, 48, 32), "plain": (72, 41, 28), "mid": (58, 33, 24), "dark": (30, 16, 12), "under": (24, 14, 10)}
    HAIR_INK = (20, 10, 8)
    SHINE = {}
    lie = Lie((AXIS, 109.6, 0.), front=9.05, back=8.1, top=7.5, low=9.6, right=6.75, left=6.75)

    def skull(self, theta, y):
        """Without hair the crown shows: it closes in a true dome (the common shape leaves a small flat there)."""
        front, side, back, power = self.outline(y)
        c, s = np.cos(theta), np.sin(theta)
        dome = (np.abs(c / np.maximum(np.where(c > 0, front - AXIS, AXIS - back), 1e-3)) ** power + np.abs(s / np.maximum(side, 1e-3)) ** power) ** (-1 / power)
        k = smooth(111, 113, y)
        return super().skull(theta, y) * (1 - k) + dome * k

    def features(self, z, y):
        u = np.abs(z)
        lids = .26 * bump(u, 2.7, 1.25) * bump(y, 107.75, .62)              # the eyes under closed lids
        laugh = .14 * bump(u, 2.75, .8) * bump(y, 104.9, .9) - .10 * bump(u, 2.45, .35) * bump(y, 103.9, .5)
        return super().features(z, y) + lids + laugh

    def make_hair(self):
        """Only the brows: short hairs that stand a little off the skin."""
        hair = Hair(self.lie, (0, 117, 0), self.TONES, seed=3)
        for s in (1, -1):
            path = bezier(((1.05, 109.0), (2.0, 109.95), (3.5, 110.1), (5.0, 109.0)), 24)
            for drop, wide, thick, start, tone in ((-.02, .62, .13, 0, "plain"), (.13, .34, .16, 1, "light"), (-.13, .30, .15, 2, "mid")):      # the brow itself
                way = [self.skin_at(s * z, y + drop * (1 - i / 5), .04) for i, (z, y) in enumerate(path[[start, 5, 10, 15, 20, 23]])]
                hair.lock(way, wide, thick, tone, rows=26, root=.62, waist=.38, taper=.9, tag=1, body=(AXIS, 109.0, s * 2.0), shine=False)
            for row, (drop, long) in enumerate(((.02, .95),)):            # hairs that rise out of it
                for i in range(0, 20, 3):
                    z, y = path[min(i + row, 23)] + (0, drop)
                    lean = .42 + .30 * i / 22
                    a, b, c = (self.skin_at(s * (z + lean * long * t), y + long * .42 * t * (1 - i / 17) - .1 * t * t, off) for t, off in ((0, .02), (.5, .12), (1., .10)))
                    hair.lock((a, b, c), .24 - .006 * i, .10, "plain" if i % 4 else "light", rows=9, root=.6, waist=.35, taper=1.1, tag=1, body=(AXIS, y - .3, 0), shine=False)
        return hair

    # ---- the tattoos, drawn on the unrolled head: a = way round the head from the middle of the face, in units

    def tattoo(self):
        class Sheet(Canvas):
            SCALE, LEFT, TOP, WIDE, HIGH = Canvas.SCALE * 3 // 8, -25., 118., 50., 22.
        sheet = Sheet((0, 0, 0))
        sheet.image = sheet.image[..., :1]
        on, off = (1.,), (0.,)

        def coil(middle, size, turns, start, wide, way=1, inner=.12):
            t = np.linspace(0, 1, 160)
            angle = np.radians(start) + way * turns * 2 * np.pi * t
            r = size * (inner + (1 - inner) * t)
            return np.stack((middle[0] + r * np.cos(angle), middle[1] + r * np.sin(angle)), 1), wide * np.interp(t, (0, .1, .7, 1), (.35, .8, 1, .9))
        for s in (1, -1):
            at = lambda points: np.asarray(points, float) * (s, 1)

            def line(points, widths, color=on):
                points = np.asarray(points, float)
                sheet.stroke(at(bezier(points, 60) if len(points) < 12 else points), widths, color)
            # Over the brow: an arm from the middle to the temple, with a coil sitting on it.
            line(((.1, 112.1), (1.5, 111.4), (3.6, 110.9), (5.4, 111.6), (6.6, 112.6)), (.9, .95, .85, .80, .5))
            line(((1.2, 111.6), (1.7, 113.2), (2.6, 114.7), (4.2, 114.6)), (.5, .75, .7, .25))
            points, widths = coil((3.5, 113.25), 1.25, 1.35, 100, .50, -1)
            line(points, widths)
            line(((4.6, 112.6), (5.1, 113.4), (5.5, 114.3)), (.5, .4, .02))
            # The great coil on the temple, its foot running to the end of the brow, its crest over the skull.
            points, widths = coil((9.1, 111.6), 2.5, 2.35, 200, .62, 1)
            line(points, widths)
            line(((5.4, 111.3), (6.0, 110.6), (6.5, 109.9), (6.3, 109.0)), (.9, 1.1, .8, .02))
            line(((6.6, 112.4), (6.9, 114.2), (8.4, 115.4), (10.6, 115.3)), (.6, .85, .75, .02))
            line(((11.4, 112.4), (12.6, 113.0), (13.9, 112.4), (14.9, 110.9)), (.9, .8, .55, .02))
            line(((11.0, 110.0), (12.2, 109.6), (13.6, 109.9), (14.4, 109.0)), (.7, .6, .45, .02))
            for a, y in ((6.9, 109.35), (7.5, 109.0), (8.2, 108.75)):              # small teeth under it
                line(((a, y + .15), (a + .10, y - .2), (a + .02, y - .5)), (.34, .26, .02))
            # The cheek: a coil below the corner of the eye with a horn towards the nose, and two long tails to the jaw.
            points, widths = coil((6.75, 106.15), 1.12, 1.45, 330, .46, 1)
            line(points, widths)
            line(((4.55, 106.55), (5.0, 106.2), (5.35, 105.9), (6.0, 105.0)), (.02, .55, .95, .8))
            line(((5.75, 106.4), (5.35, 105.2), (6.6, 104.2), (6.6, 101.9)), (.7, 1.25, 1.0, .02))
            line(((7.7, 106.4), (8.0, 104.8), (8.1, 103.4), (7.1, 101.4)), (.35, .60, .50, .02))
            line(((6.0, 104.9), (6.15, 104.2), (5.7, 103.3), (5.2, 102.3)), (.5, .55, .35, .02))
            # The neck.
            line(((5.2, 98.4), (6.0, 99.6), (7.6, 100.6), (9.8, 101.4)), (.75, .7, .6, .02))
            line(((7.2, 98.4), (8.2, 99.3), (9.6, 99.9), (11.6, 100.4)), (.42, .5, .42, .02))
            points, widths = coil((10.2, 99.7), .80, 1.2, 90, .32, -1)
            line(points, widths)
        # The mark in the middle: it stands on the root of the nose and leans to his left.
        sheet.stroke(bezier(((.62, 109.05), (.35, 110.6), (.12, 111.8), (-.35, 113.0), (-.95, 114.9)), 60), (.18, 1.15, .95, .85, 1.0, 1.35), on)
        # The chin: a neck under the lip and a half moon cut by two fine lines.
        sheet.fill(bezier(((-.85, 102.80), (0, 102.62), (.85, 102.80)), 20).tolist() + bezier(((.85, 102.80), (.35, 102.35), (1.3, 102.1), (2.1, 101.9)), 20).tolist()
                   + bezier(((2.1, 101.9), (1.9, 100.7), (0, 100.2), (-1.9, 100.7), (-2.1, 101.9)), 30).tolist() + bezier(((-2.1, 101.9), (-1.3, 102.1), (-.35, 102.35), (-.85, 102.80)), 20).tolist(), on)
        for z in (.55, .95, -.75):
            sheet.stroke(np.array(((z * .75, 102.7), (z * 1.05, 101.8), (z * 1.0, 100.2))), (.13, .13, .13), off)
        return sheet

    def mark(self, skin, theta, y, z):
        turn = np.linspace(0, np.pi, 721)                            # the way round the head, measured over the brow
        r = self.skull(turn, np.full(turn.shape, 109.0))
        x, w = r * np.cos(turn), r * np.sin(turn)
        far = np.concatenate(((0,), np.cumsum(np.hypot(np.diff(x), np.diff(w)))))
        a = np.sign(theta) * np.interp(np.abs(theta), turn, far)
        sheet = self.tattoo()
        k = sheet.SCALE
        Y = np.broadcast_to(np.asarray(y)[:, None], (len(y), len(theta))).astype(np.float32)
        A = np.broadcast_to(a[None], Y.shape).astype(np.float32)
        # At the chin the drawing follows what is seen from the front.
        A = np.where((Y < 103.2) & (np.abs(z) < 3.2) & (np.abs(theta)[None] < .55), np.asarray(z, np.float32), A).astype(np.float32)
        ink = cv2.remap(sheet.image.reshape(sheet.image.shape[:2]), (A - sheet.LEFT) * k - .5, (sheet.TOP - Y) * k - .5, cv2.INTER_LINEAR)
        dim = 1 - .40 * smooth(101.2, 100.2, Y)[..., None]
        shine = (bump(np.hypot(A + 1.5, (Y - 113.6) * 1.0), 0, .55) * .85 + bump(np.hypot(A - 1.9, Y - 113.9), 0, .9) * .18)[..., None]
        skin = skin + (np.clip(ink, 0, 1) * .96)[..., None] * (self.BLUE * dim - skin)
        return skin + shine * (np.array((255., 244., 226.)) - skin)

    def paint_face(self):
        c = Canvas(self.SKIN, top=114.5)
        SHADE = self.SHADE
        line = (112, 48, 26)
        for s in (1, -1):
            c.fill(oval(s * 3.3, 105.7, 1.0, .55), (240, 138, 92), .35, .45)
            # Shade between brow and lid, on the side of the nose and under the cheek.
            c.fill(bezier(((s * .75, 108.9), (s * 1.9, 109.45), (s * 3.6, 109.4), (s * 4.7, 108.5), (s * 4.4, 107.6), (s * 2.7, 108.3), (s * 1.3, 107.6), (s * .75, 108.9)), 60), SHADE, .10, .75)
            c.fill(bezier(((s * .55, 107.6), (s * .95, 106.6), (s * 1.0, 105.9), (s * .60, 106.2), (s * .55, 107.6)), 40), SHADE, .10, .6)
            # The closed eye: one strong curve, lashes at its end, lines of the lid above and of laughter beside it.
            at = lambda points: np.array(points) * (s, 1) + (0, 107.45)
            c.stroke(at(((-1.38 + 2.7, .16), (2.1, -.22), (3.3, -.30), (4.25, .02))), (.05, .20, .26, .28, .22, .03), self.INK)
            for a, b, d in (((3.55, -.16), (3.85, -.40), (4.05, -.46)), ((3.95, -.06), (4.25, -.22), (4.50, -.22))):
                c.stroke(at((a, b, d)), (.13, .09, .01), self.INK)
            c.stroke(at(((1.25, .42), (2.0, .52), (3.2, .50), (4.45, .16))), (.02, .08, .09, .02), line)
            c.stroke(at(((1.55, -.52), (2.4, -.86), (3.3, -.80), (3.9, -.52))), (.01, .08, .08, .01), line)
            for a, b, d in (((4.55, .12), (4.95, .30), (5.3, .34)), ((4.55, -.10), (4.95, -.12), (5.35, -.28))):
                c.stroke(at((a, b, d)), (.02, .08, .01), line)
            # From the nose round the corner of the mouth.
            c.stroke(np.array(((s * 1.30, 105.15), (s * 2.1, 104.95), (s * 2.75, 104.5), (s * 2.95, 103.7))), (.02, .13, .13, .02), line)
            c.stroke(np.array(((s * .98, 105.70), (s * 1.42, 105.35), (s * 1.20, 104.72), (s * .80, 104.72))), (.02, .13, .13, .03), line)
            c.stroke(np.array(((s * .80, 104.66), (s * .52, 104.80), (s * .24, 104.62))), (.04, .20, .04), (66, 24, 16))
            c.stroke(np.array(((s * .55, 109.3), (s * .38, 108.8), (s * .52, 108.3))), (.02, .12, .02), line)
        c.fill(np.array(((.02, 107.0), (.22, 106.9), (.22, 105.9), (.05, 105.8))), (255, 226, 194), .03, .85)
        c.fill(oval(-.05, 105.45, .22, .16), (255, 226, 194), .04, .8)
        c.fill(oval(.0, 104.72, .9, .16), SHADE, .10, .7)
        # A wide closed smile.
        c.stroke(np.array(((2.45, 104.30), (1.5, 103.32), (-1.5, 103.32), (-2.45, 104.30))), (.05, .17, .15, .13, .15, .17, .05), (92, 28, 20))
        for s in (1, -1):
            c.stroke(np.array(((s * 2.25, 104.48), (s * 2.52, 104.32), (s * 2.62, 104.02))), (.03, .16, .03), (92, 28, 20))
        c.fill(bezier(((1.6, 103.42), (.6, 103.02), (-.6, 103.02), (-1.6, 103.42), (-.6, 103.28), (.6, 103.28), (1.6, 103.42)), 50), (232, 128, 92), .05, .7)
        c.stroke(np.array(((.95, 102.98), (0, 102.80), (-.95, 102.98))), (.02, .12, .02), line)
        return c


if __name__ == "__main__":
    Yosai().main()
