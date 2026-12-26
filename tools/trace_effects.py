"""Brushwork for theft, the stolen face, Deduce, and Evidence.

    python -X utf8 -E tools/trace_effects.py

The original command resolves the outcome. One moving quad carries a
successful theft home. All other gestures stay around their subject.
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import pressure, star
from mask_effects import fold, gilt, thread
from recovery_effects import bead, open_center, trail

DEST = EFX / "trace"
BRASS = 0x421128, 0xFF9D1D, 0xFFF79F
SILK = 0x3F0932, 0xDE183E, 0xFFBE63
WATER = 0x19143A, 0x136DA9, 0x99F8FF
GHOST = 0x220F37, 0x9C2277, 0xFFD4F1
JASPER = 0x05213C, 0x098370, 0xBDFFE5
SLATE = 0x160E26, 0x62677A, 0xE2EAF8
RICE = 0x5A2530, 0xFFC57D, 0xFFF6DF


def pivot(x, y, tilt, scale=1.):
    c, s = scale*cos(tilt), scale*sin(tilt)
    return lambda u, v: (x+u*c-v*s, y+u*s+v*c)


def coin(b, x, y, roll, r, a):
    """Square-cut cash, catching the light as it turns on edge."""
    w = (.31+.69*abs(cos(roll)))*r
    for i, color in enumerate((INK, BRASS[1], BRASS[2], BRASS[1])):
        k = 1.1-i*.17
        b.paint(arc(x, y, k*w, k*r, 0, tau, -.35), color, a)
    p = pivot(x, y, -.35)
    b.paint([p(i*w*.33, j*r*.33) for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))], INK, a)


def purse(b, x, y, tilt, a, fabric, light):
    p = pivot(x, y, tilt)
    outline = [(-22, -36), (-7, -33), (5, -37), (23, -34), (14, -19),
               (29, 1), (33, 19), (24, 29), (10, 34), (-13, 34), (-27, 27),
               (-32, 16), (-29, 0), (-15, -19)]
    for k, color in ((1.15, INK), (1.05, light[2]), (1., fabric[0]), (.84, fabric[1])):
        b.paint([p(u*k, v*k) for u, v in outline], color, a)
    for i in (-1, 1):
        b.stroke(quad(p(i*9, -14), p(i*30, 7), p(i*16, 23)), 6,
                 fabric[2] if i < 0 else fabric[0], a)
        thread(b, arc(*p(23*i, -20), 12, 7, 0, tau, tilt-i*.57), 6, light, a)
    thread(b, quad(p(-22, -20), p(0, -15), p(24, -19)), 9, light, a)
    bead(b, *p(1, -18), 6, light, a)


def box(b, x, y, tilt, a):
    p = pivot(x, y, tilt)
    shape = [(-44, -21), (20, -31), (43, -21), (43, 20), (-21, 32), (-44, 20)]
    for k, color in ((1.14, INK), (1.04, BRASS[2]), (.99, SLATE[0])):
        b.paint([p(u*k, v*k) for u, v in shape], color, a)
    b.paint([p(-39, -21), p(19, -28), p(38, -20), p(-20, -10)], SLATE[2], a)
    b.paint([p(-18, -7), p(40, -17), p(40, 17), p(-18, 29)], SLATE[1], a)
    for u in (-12, 32):
        thread(b, [p(u-23, -23-u*.15), p(u, -5-u*.17), p(u, 30-u*.17)], 13, BRASS, a)
    for v in (-7, 18):
        b.stroke(quad(p(-20, v+9), p(5, v+3), p(42, v-5)), 6, INK, a, .1)
    bead(b, *p(9, 1), 9, BRASS, a)
    b.shard(*p(9, 4), tilt+pi/2, 12, 6, INK, a)


def mask(b, x, y, tilt, a, tint):
    """Ivory Noh face with a central ridge, ink eyes and vermilion lip."""
    p = pivot(x, y, tilt)
    outline = [(-33, -10), (-29, -30), (-14, -40), (11, -42), (29, -31),
               (34, -13), (32, 10), (20, 33), (9, 42), (-4, 42), (-22, 30), (-31, 10)]
    for k, color in ((1.18, INK), (1.08, tint[1]), (.98, tint[2]), (.84, PAPER)):
        b.paint([p(k*u, k*v) for u, v in outline], color, a)
    for s in (-1, 1):
        b.stroke(quad(p(5*s, -14), p(12*s, -26), p(26*s, -23)), 6, INK, a)
        b.stroke(quad(p(4*s, -2), p(13*s, 0), p(28*s, -12)), 10, INK, a, .32)
        b.stroke(quad(p(14*s, 5), p(27*s, 2), p(26*s, -5)), 5, SILK[1], a)
    b.paint([p(0, -7), p(8, 14), p(-4, 13)], tint[1], a)
    b.stroke(quad(p(-12, 22), p(1, 18), p(14, 21)), 8, SILK[1], a)


def carry(b, name, t):
    """The ties stream back towards the pocket. The arc itself is in 3D."""
    a = pressure(t, -.04, .18, .76, .954)
    x, y = 20, 4*sin(tau*t)
    color = {"purse": JASPER, "sleeve": SILK, "hook": WATER, "box": SLATE, "face": GHOST}[name]
    for i in (-1, 0, 1):
        line = []
        for j in range(35):
            u = j/34
            line.append((x-u*(125-12*abs(i)), y+u*(i*28+22*sin(8*u-12*t+2*i))))
        thread(b, line, 13 if i else 9, color if i else BRASS, a)
    tilt = -.36+.64*sin(6*t)
    if name in ("purse", "sleeve"):
        purse(b, x, y, tilt, a, color, BRASS)
        coin(b, x, y+7, tilt, 13, a)
        if name == "sleeve":
            for j in range(7):
                fold(b, x-18, y+18, -1.94-j*.24+tilt*.6, 23, 59, .134,
                     SILK if j % 2 else BRASS, .93*a)
    elif name == "hook":
        thread(b, arc(x, y, 37, 33, pi, 2.84*pi, tilt), 21, WATER, a)
        gilt(b, *pivot(x, y, tilt)(-35, 14), tilt+.4, 28, RICE, a, .6)
        coin(b, x, y, 6*t, 27, a)
    elif name == "box":
        box(b, x, y, tilt*.62, a)
    else:
        mask(b, x, y, tilt*.72, a, GHOST)
    for j in range(4):
        s = 1 if j % 2 else -1
        u = (t*1.2+.27*j) % 1
        px, py = x-18-u*77, y+s*(32+sin(pi*u)*(16+8*j))
        if j < 2 and name in ("purse", "sleeve", "hook"):
            coin(b, px, py, 6*u, 12, a*sin(u*pi))
        else:
            gilt(b, px, py, u*5+j, 19, color, a*sin(u*pi), .6)
    star(b, x+29, y-25, 13, color[-1], a, t*4)

def thwarted(b, name, t):
    """A trapped face, a snapped line, a bare pouch, or a loose old knot."""
    a = pressure(t, -.05, .21, .59, .93)
    tug = ease(t/.38)
    slip = ease((t-.4)/.47)
    x = 52-12*tug+29*slip
    if name == "cling":
        mask(b, x, 5+15*slip, .18-.34*tug+.56*slip, a, GHOST)
        for j in (-1, 1):
            thread(b, quad((x-54, 58*j), (x, 18*j*(1-tug)), (x+42, -60*j)), 14, GHOST, a)
            trail(b, arc(12, 2, 87, 68, 0, j*2.32), t, 10, SILK, .9)
        bead(b, x, 3, 9, SILK, a)
    elif name == "denied":
        for j in (-1, 1):
            dx = (1-tug)*29-25*slip
            x0 = 42+dx
            trail(b, quad((102, 61*j), (x0, -5*j), (x0-55, -59*j)), t, 17, SILK, 1, .41, .43)
            thread(b, arc(x0+15, j*28, 21, 29, j*-.4, j*4.15, j*dx*.036), 9, WATER, a)
        for i in range(7):
            u = (t-.25)/.61
            if 0 < u < 1:
                dx, dy = polar(19+52*ease(u), -1.25+.68*i)
                gilt(b, 37+dx, dy, i*.68-1.2, 19, BRASS if i % 2 else SILK, a, .43)
    else:
        if name == "empty":
            purse(b, x, -17+23*slip, .82+1.85*tug+.28*slip, a, SLATE, RICE)
        else:
            for s in (-1, 1):
                thread(b, arc(x+s*18, -14, 25, 13, 0, tau*(1-slip*.83),
                              -.43*s-.45*tug), 11, SLATE, a)
            bead(b, x, -12, 9, WATER, a)
        for j in (-1, 1):
            trail(b, quad((x-7*j, -12), (x+(57-22*tug)*j, 39),
                          (x-19*j+9*sin(j*5+t*9), 87)), t, 8, SLATE if j < 0 else WATER)
        for i in range(3):
            u = t-.05*i
            gilt(b, x+14*(i-1), 27+65*u, 4*u+i, 10, SLATE, pressure(u, .14, .4, .63, .85), .52)


def slip(b, x, y, tilt, a, color):
    """A curled, stamped washi strip. The writing travels with the paper."""
    p = pivot(x, y, tilt)
    for k, c in ((1.17, INK), (1.04, color[1]), (.9, RICE[2])):
        b.paint([p(u*k, v*k) for u, v in [(-15, -30), (16, -33), (13, 19),
                                           (7, 31), (-18, 29), (-13, 18)]], c, a)
    for i in range(3):
        y0 = -19+8*i
        b.stroke(quad(p(-10, y0+2), p(1, y0-3), p(11-i*3, y0-2)), 4.5, INK, a)
    b.shard(*p(-2, 15), tilt+.77, 20, 19, SILK[1], a)
    b.shard(*p(-2, 15), tilt+.77, 8, 7, PAPER, a)


def read(b, name, t):
    """Turn a broken lens or paired pages inward, leaving the figure open."""
    deduce = name == "deduce"
    queued = name == "forecast"
    c = JASPER if deduce else WATER if queued else BRASS
    for s in (-1, 1):
        u = t-.055*(s < 0)
        a = pressure(u, -.06, .21, .64, .89)
        lock = ease(u/.36)
        out = ease((u-.44)/.51)
        tilt = (1-lock)*1.13-.7*out
        r = 79-17*lock+12*out
        x = s*(r-4)
        y = s*(26-41*lock)-31*out
        if deduce:
            for j in range(2):
                angle = (pi if s < 0 else 0)+tilt+j*.39
                path = arc(0, 0, r+17*j, r+16*j, angle-.99, angle+.92)
                trail(b, path, u, 15-7*j, c if not j else BRASS, 1, .36, .44)
                for w in (-1, 1):
                    dx, dy = polar(r+17*j, angle+w*.96)
                    gilt(b, dx, dy, angle+w*.96, 18, c if j else BRASS, a, .52)
            for j in (-1, 0, 1):
                angle = (pi if s < 0 else 0)+tilt+.23*j
                dx, dy = polar(r+22, angle)
                gilt(b, dx, dy, angle, 15 if j else 32, c, a, .4)
            if s > 0:
                slip(b, x+1, y+34, .16+tilt, a, BRASS)
        else:
            trail(b, quad((96*s, 68), (22*s, -12), (81*s, -74)), u, 13, c, .92)
            for j in (-1, 1):
                trail(b, quad((85*s, j*16), (76*s, 76*j), (7*s, 67*j)), u, 7, BRASS, .9)
            if s > 0:
                slip(b, x, y, s*(.31+tilt), a, c)
            else:
                gilt(b, x, y, tilt+pi/2, 34, c, a, .52)
            if queued and s > 0:
                for j in range(2):
                    yy = -32-21*j-29*out
                    thread(b, [(s*24, yy+14), (s*39, yy-6), (s*67, yy+3)], 12, WATER, a)
        for i in range(3):
            dx, dy = polar(56+41*out+i*3, (pi if s < 0 else 0)-1.22+i*.28+u)
            gilt(b, dx, dy, i+u*7, 15, c, a*sin(pi*min(1, .26+out)), .5)
        star(b, x, y-19, 15, c[2], pressure(u, .17, .32, .43, .6), u*3)


# Lifetime in ms, world width, atlas count and pixels per square.
CUES = {
    **{k: (carry, 476, 2.02, 14, 128) for k in ("purse", "sleeve", "hook", "box", "face")},
    **{k: (thwarted, 477, 2.18, 14, 128) for k in ("cling", "denied", "empty", "spent")},
    "deduce": (read, 730, 2.94, 16, 128),
    "evidence": (read, 640, 2.42, 14, 128),
    "forecast": (read, 640, 2.42, 14, 128),
}


def paint(name, t, size):
    b = Brush(size)
    if t < .95:
        painter = CUES[name][0]
        painter(b, name, t)
        if painter != carry:
            b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), open_center(b.sheet.width)))
    return b.finish()


if __name__ == "__main__":
    for key, (_, ms, width, frames, size) in CUES.items():
        if len(sys.argv) == 1 or key in sys.argv[1:]:
            flipbook(DEST, key, paint, ms, width, frames, size, generator="trace_effects")
