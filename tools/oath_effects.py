"""The four calls against the Empress. Draw once offline, one quad per gesture.

    python -X utf8 -E tools/oath_effects.py
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import pressure, star
from mask_effects import fold, gilt, thread
from recovery_effects import bead, open_center, trail

DEST = EFX / "oath"
GOLD = 0x431B21, 0xEE922B, 0xFFF4A1
ROUGE = 0x340E39, 0xB3173B, 0xFFAA67
LAKE = 0x242046, 0x137FAD, 0xBAFCFF
PLUM = 0x3E0C3D, 0xD8287A, 0xFFF1C7
JADE = 0x06233E, 0x159E80, 0xC9FFDF
IVORY = 0x4D2229, 0xF6BB6B, 0xFFFAD4
SLATE = 0x19192B, 0x6F7388, 0xD2D6DB


def royal(b, name, t):
    """An imperial folding fan springs apart, or lists to one side intact."""
    full = name == "bait"
    spread = ease(t/.32)
    collapse = ease((t-.35)/.6)
    a = pressure(t, -.03, .15, .62, .94)
    for side in (-1, 1):
        # Narrow gold silk catches the air a moment before the ribs follow.
        tip = side*(91-49*collapse)
        trail(b, quad((side*29, 26), (side*124, 12), (tip, -74+112*collapse)),
              t, 13, ROUGE, .86)
        if not full and side < 0:
            continue
        x = side*(36+15*collapse)
        y = 2+58*collapse
        for j in range(5):
            angle = -1.41 + (j-2)*.398*spread + 1.07*collapse
            if side < 0:
                angle = -pi-angle
            dx = side*collapse*(8+j)
            dy = (4-j)*5*collapse
            shift = (j-2)*collapse*.61 if full else 0
            fold(b, x+dx, y+dy, angle+shift, 16, 61-j*1.4, .212*spread,
                 ROUGE if j%2 == 0 else GOLD, a)
            u, v = polar(56-j, angle+shift)
            bead(b, x+dx+u, y+dy+v, 3.5, GOLD, a)
        bead(b, x, y, 7, GOLD, a)
        for j in range(3):
            u = (t-.024*j)
            thread(b, quad((x, y), (x+side*26, y+14),
                           (x+side*(j*9+9+12*sin(u*9)), y+38-3*j)), 5-j, ROUGE if j != 1 else GOLD, a)
    if full:
        for j in range(18):
            u = (t-.24-.045*(j%4))/.59
            if not 0 < u < 1:
                continue
            d = 1 if j%2 else -1
            x = d*(43+(37+(j*23)%34)*ease(u))
            y = -40+22*cos(j*2)-42*u+(98+(j*19)%69)*u*u
            if max(abs(x), abs(y)) < 103:
                gilt(b, x, y, 9*u+d*j, 10+9*sin(u*pi), ROUGE if j%3 else GOLD,
                     pressure(u, 0, .12, .64, .93), .45)


def voices(b, name, t):
    """A pair of opposing voices close around the ears and unravel upward."""
    for side, c in ((-1, LAKE), (1, PLUM)):
        v = t-.061*(side == 1)
        rise = ease((v-.26)/.61)
        x, y = side*(68-19*ease(v/.4)+22*rise), -25+11*cos(8*v)-38*rise
        a = pressure(v, -.04, .16, .52, .87)
        for i in range(3):
            u = v-.058*i
            ox = x+side*i*15
            oy = y+4*i
            curve = quad((ox, oy-30), (ox+side*25, oy), (ox+side*2, oy+32))
            trail(b, curve, u, 14-3*i, c)
        for i in (-1, 1):
            path = []
            for j in range(39):
                w = j/38
                path.append((x+side*(8+6*w)*i*sin(8*w+7*v), y+7+w*(81-28*rise)))
            trail(b, path, v, 9, c if i == 1 else GOLD, .98, .42, .32)
        bead(b, x, y, 11, c, a)
        star(b, x, y, 12, c[-1], a, v*pi*.83)
        for j in range(3):
            n = pressure(v-.06*j, .06, .21, .58, .83)
            gilt(b, x+side*(13+j*9), y-42+14*j, 4*v+j, 13, c, n, .5)


def pebble(b, x, y, r, tilt, a):
    """A smooth slate oval and a single pale seam."""
    for i, color in enumerate((INK, SLATE[0], SLATE[1])):
        b.paint(arc(x, y-i*.035*r, (1.12-i*.11)*r, (.8-i*.105)*r, 0, tau, tilt), color, a)
    b.stroke(arc(x, y, .73*r, .48*r, 3.05, 5.25, tilt), r*.25, SLATE[2], a)
    b.stroke(quad((x-.49*r, y+.32*r), (x, y+.09*r), (x+.47*r, y-.45*r)), r*.11, PAPER, .8*a)


def stone(b, name, t):
    if name == "flight":
        for j in (-1, 0, 1):
            thread(b, quad((0, 0), (52, j*22+17*sin(10*t+j)), (112, j*30)),
                   8 if j else 15, SLATE if j else IVORY, .83)
        pebble(b, 0, 0, 35, .6*sin(t*tau), 1)
        return
    # The pebble stays grey inside an imagined gold setting.
    u = ease(t/.47)
    a = pressure(t, -.2, .05, .55, .94)
    for j in range(8):
        angle = tau*j/8+.85*u
        dx, dy = polar(28+44*u, angle)
        gilt(b, dx, dy, angle, 28-10*u, GOLD if j%2 else IVORY, a, .35)
    for d in (-1, 1):
        trail(b, arc(0, 0, 54, 41, t*pi+d*.5*pi, t*pi+d*.5*pi+2.57, d*.38), t, 10, GOLD)
    pebble(b, 0, 0, 25-3*u, -.42, a)
    star(b, -11, -14, 27*sin(t*pi), GOLD[2], pressure(t, .08, .26, .42, .76), -.2)


def hand(b, name, t):
    """A raised palm turns forward. Prayer beads hold, then lift away."""
    a = pressure(t, -.02, .22, .69, .94)
    settle = ease(t/.43)
    drift = ease((t-.57)/.4)
    for j in (-1, 1):
        path = arc(0, 5, 72+22*drift, 72, j*.5*pi-1.62, j*.5*pi+1.3, .08)
        trail(b, path, t, 10, JADE, 1, .5, .44)
    for j in range(19):
        h = tau*j/19+.61*(1-settle)+.24*drift
        x, y = polar(77+11*drift, h)
        bead(b, x, y-9*drift, 4.65, JADE if j%3 else GOLD,
             pressure(t-.006*j, -.03, .18, .58, .84))
    x, y = 65+15*(1-settle), 3+41*(1-settle)-20*drift
    turn = 0.32*(1-settle)-.09

    def pt(u, v):
        u *= .43+.48*settle
        return x+u*cos(turn)-v*sin(turn), y+u*sin(turn)+v*cos(turn)

    # The thumb folds toward the figure. Fingertips are offset in length.
    sign = [(-13, 41), (-13, 24), (-27, 5), (-32, -4), (-31, -9), (-26, -10),
            (-21, -6), (-16, 0), (-18, -36), (-15, -42), (-10, -41), (-8, -38),
            (-7, -16), (-6, -49), (-3, -53), (2, -53), (4, -49), (4, -18),
            (5, -43), (9, -48), (13, -46), (15, -42), (14, -16), (16, -32),
            (20, -36), (23, -32), (23, -7), (21, 10), (15, 24), (14, 41)]
    for color, r in ((INK, 1.13), (GOLD[1], 1.04), (JADE[0], .96), (JADE[1], .83)):
        b.paint([pt(r*u, r*v) for u, v in sign], color, a)
    # Thin rim lighting follows each finger. The palm carries a lotus seal.
    for u, h in [(-13, -38), (-2, -49), (9, -43), (18, -31)]:
        b.stroke(quad(pt(u, h), pt(u-2, h+4), pt(u-1, -5)), 4.2, JADE[2], a, .32)
    b.stroke(quad(pt(-29, -5), pt(-18, 4), pt(-4, 9)), 4.2, JADE[2], a)
    for h in (23, 30, 37):
        thread(b, quad(pt(-17, h), pt(0, h+4), pt(16, h)), 6, JADE if h == 30 else GOLD, a)
    for i in range(3):
        u = -8+i*10
        b.stroke(quad(pt(u, -17), pt(u-1, -24), pt(u, -39+abs(i-1)*6)), 2.6, JADE[0], .93*a, .25)
    thread(b, quad(pt(-17, 0), pt(-4, 2), pt(-3, 15)), 3, GOLD, a)
    for j in range(-2, 3):
        u, v = polar(8, j*.72-pi/2)
        gilt(b, *pt(4+u, 10+v), j*.72-pi/2, 14, IVORY, a, .50)
    star(b, *pt(4, 6), 6, PAPER, a, .1)


# Duration in ms, world width in metres, frames and cell size.
CUES = {
    "bait": (royal, 675, 3.38, 14, 144),
    "slip": (royal, 675, 3.38, 14, 144),
    "voices": (voices, 705, 3.26, 14, 144),
    "hand": (hand, 705, 3.26, 14, 144),
    "flight": (stone, 332, 1.16, 10, 96),
    "stone": (stone, 460, 1.96, 14, 128),
}


def paint(name, t, size):
    b = Brush(size)
    if t < .95 or name == "flight":
        CUES[name][0](b, name, t)
        if name not in ("flight", "stone"):
            b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), open_center(b.sheet.width)))
    return b.finish()


if __name__ == "__main__":
    for key, (_, ms, width, frames, size) in CUES.items():
        if len(sys.argv) == 1 or key in sys.argv[1:]:
            flipbook(DEST, key, paint, ms, width, frames, size, generator="oath_effects")
