"""Hooks, spear points, missiles and thrown grit in Traveler's battle camera.

    python -X utf8 -E tools/reach_effects.py [gaff ...]

Orient a negative X travel axis toward the goal. One normal-blend sprite per
phase. Keep the hero visible through open gaps in the impact brushwork.
"""
from math import atan2, cos, pi, sin, tau
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import pressure, star
from mask_effects import gilt, leaf, rock, thread
from pressure_effects import debris, ripple
from recovery_effects import bead, open_center, trail
from wild_effects import facet, point

DEST = EFX / "reach"
IRON = 0x09152F, 0x39547E, 0xD1FFFF
BRASS = 0x411324, 0xD9760D, 0xFFF4A2
ROPE = 0x321324, 0x9F4D19, 0xFFD590
CORD = 0x36103B, 0xD61B55, 0xFFC674
JADE = 0x101F2F, 0x338150, 0xDBFF88
FROST = 0x191445, 0x529AD9, 0xF0FFFF
PEARL = 0x231845, 0x9970B3, 0xFFEDFF
WAVE = 0x101346, 0x007FA3, 0x8EFFF1
SILT = 0x36192B, 0xAA572A, 0xFFE099
SMOKE = 0x172543, 0x969FB7, 0xFFFAE7
POISON = 0x171134, 0x347F54, 0xBFFF37


def braid(b, path, t, c, width=13, speed=.29):
    """A living coil. Bound fibres follow the tangent as the rope tightens."""
    a = pressure(t, -.04, .13, .49, .89)
    n = len(path)-1
    front = int(n*(.13+.87*ease((t+.01)/speed)))
    back = int((n-2)*ease((t-.19)/.7))
    thread(b, path[back:front+1], width*a, c, a)
    for i in range(4, n-3, 4):
        if back+2 < i < front-1:
            dx, dy = (path[i+1][j]-path[i][j] for j in (0, 1))
            gilt(b, *path[i], atan2(dy, dx)+.84, width*a, c, a, .29)
    return path[front]


def barb(b, center, angle, r, c, a):
    """Sweeping shank and a cut-back steel point."""
    p = point(*center, angle)
    line = [p(r*x, r*y) for x, y in arc(0, 0, .84, 1., -.64, 3.46)]
    thread(b, line, r*.51, c, a)
    facet(b, [p(-1.06*r, -.14*r), p(-.65*r, -.94*r), p(-.28*r, -.15*r),
              p(-.65*r, -.33*r)], c, a)
    b.stroke(line[6:37], r*.1, PAPER, a)


def hooks(b, name, t):
    a, v = pressure(t, -.05, .12, .45, .87), ease(t/.58)
    if name == "grapple":
        # The coil opens from the pirate's hand and two prongs turn over.
        path = arc(11, -6, 68, 61, -1.13, 4.22, -.41, 75)
        x, y = braid(b, path, t, ROPE, 13, .43)
        turn = .22+3.12*ease(t/.51)
        p = point(x, y, turn)
        for i in (-1, 1):
            barb(b, p(1, i*12), turn+i*1.45, 16, IRON, a)
        bead(b, x, y, 7, BRASS, a)
        trail(b, arc(10, -6, 82, 75, -.1, 4.18, -.46), t-.07, 8, BRASS, a, .41)
        debris(b, t-.03, IRON, "flake", 9, pi, 3.75, 23)
    else:
        # A single long hook pulls low and up, scattering seawater.
        path = quad((93, -12), (32, 82), (-38, 38))
        x, y = trail(b, path, t, 18, IRON, a, .25)
        barb(b, (x-5, y-25*v), .9-.8*v, 40-11*v, FROST, a)
        trail(b, arc(0, 2, 86, 64, .18, 3.48, .24), t-.08, 14, WAVE, a, .41)
        debris(b, t, WAVE, "splash", 13, -1.56, 4.49, 26)


def spike(b, t, p, h, w, c, length=100):
    """Push a narrow polished point through, and let a thin bevel linger."""
    a = pressure(t, -.04, .12, .34, .76)
    x = 87-(87+length)*ease((t+.035)/.33)
    u = min(97, x+71)
    end = p(x, h)
    path = quad(p(94, h), p((x+94)/2, h), end)
    thread(b, path, w*.4*a, c, a)
    if u-x > 12:
        shoulder = x+.69*(u-x)
        facet(b, [end, p(shoulder, h-w*.56), p(u, h),
                  p(shoulder, h+w*.56)], c, a)
        b.stroke(quad(end, p(shoulder, h), p(u, h)), 3*a, PAPER, a)
    return end


def thrust(b, name, t):
    a, v = pressure(t, -.03, .14, .41, .84), ease(t/.61)
    if name == "line":
        # Three separate lines arrive in close succession. Only one impact.
        p = point(0, 0, -.29)
        for j in (-1, 1, 0):
            u = t-(j+1)*.044
            tip = spike(b, u, p, j*34, 23 if j else 30, FROST if j else IRON, 94-13*abs(j))
            if u > .18:
                star(b, *tip, 11, FROST[2], pressure(u, .17, .3, .38, .56), .55)
        for j in (-1, 1):
            path = quad(p(84, j*54), p(19, j*74), p(-44, j*52))
            trail(b, path, t-.028, 12, CORD, a, .27)
        debris(b, t, FROST, "flake", 9, 2.97, 3.4, 24)
    elif name == "pearl":
        # A pearl separates from a deep-water spear and skims its wake.
        p = point(0, 0, .33)
        spike(b, t, p, -3, 32, WAVE, 96)
        for j in (0, 1):
            q = j*pi+2.9*v
            path = arc(7, 0, 71, 49+v*7, q, q+2.74, .35)
            thread(b, path, 18*a, WAVE, a)
            thread(b, [(x, y+8) for x, y in path], 6*a, PEARL, a)
            x, y = path[-4]
            bead(b, x, y, (16-6*j)*a, PEARL, a)
            star(b, x-5, y-4, 17-6*j, PAPER, a, .16+t)
        debris(b, t, WAVE, "splash", 10, -.61, 5.61, 18)
    elif name == "fork":
        # Parallel iron teeth against dry stalks and broken tines of straw.
        p = point(0, 3, -.53)
        for j in (-1, 0, 1):
            path = quad(p(86, 0), p(57, j*47), p(-64, 42*j))
            x, y = trail(b, path, t, 19, IRON, a, .23)
            tip = point(x, y, -.53)
            facet(b, [tip(-27*a, 0), tip(8*a, -9*a), tip(26*a, 0),
                      tip(8*a, 9*a)], BRASS, a)
            thread(b, quad(tip(3, -10), tip(5, 1), tip(6, 12)), 8, CORD, a)
            gilt(b, x, y, -.53, 39*a, FROST, a, .22)
        for j in range(8):
            q = -.5-2.8*j/7
            x, y = polar(31+v*(52+14*cos(j*2.3)), q)
            leaf(b, x, y+42*t*t, q+3*t, 32*a, ROPE, a)
        debris(b, t, BRASS, "wood", 13, 2.7, 4.04, 28)
    else:
        p = point(0, 0, -.14)
        spike(b, t, p, 0, 26, ROPE, 73)
        for j in (-1, 1):
            path = quad((67, 0), (27, 68*j), (-68, 51*j))
            trail(b, path, t, 18, JADE, a, .25)
            twine = quad((73, -6+j*16), (22, j*94), (-48, j*28))
            trail(b, twine, t-.03, 13, CORD, a, .34)
            x, y = path[int(40*ease(t/.48))]
            leaf(b, x, y, j*2.84+t, 42*a, JADE, a)
            gilt(b, x, y, j*2.84+t, 26*a, FROST, a, .26)
        debris(b, t, ROPE, "wood", 15, 3.1, 4.11, 46)
        debris(b, t, CORD, "flake", 7, .6, 3.22, 18)


def hidden(b, name, t):
    a, v = pressure(t, -.045, .14, .44, .84), ease(t/.65)
    if name == "silk":
        # Tighten the cord before the knife crosses it.
        for j in (0, 1):
            y = (j-.5)*(83-26*v)
            path = arc(9, y, 81-24*v, 26+9*j, 3.5*j-.98, 3.5*j+3.86, -.37)
            braid(b, path, t+.055-j*.025, CORD, 10, .23)
        blade = quad((41, -99), (-81, -41), (-33, 92))
        trail(b, blade, t-.11, 23, IRON, a, .22)
        trail(b, blade, t-.116, 8, FROST, a, .29)
        debris(b, t-.06, CORD, "flake", 11, 2.1, 4.5, 29)
    elif name == "needle":
        # A sleeve needle parts a film of green liquid. The condition check
        # follows later and owns the actual poison icon.
        for j in (-1, 1):
            path = arc(0, 0, 69, 54, j*.42, j*2.6, -.47)
            trail(b, path, t+.02, 15, POISON, a, .33)
            bead(b, *path[31], 8*a, POISON, a)
        p = point(0, 0, .31)
        spike(b, t, p, 2, 15, FROST, 97)
        star(b, *p(-43, 1), 24, FROST[2], a, .11)
        debris(b, t, POISON, "splash", 12, 3.29, 4.45, 21)
    elif name == "sand":
        # Fine, short fans and heavier clumps, falling clear below the brow.
        for j in range(5):
            h = 21*(j-2)
            path = quad((80-3*j, 20), (12, h-32+13*sin(j*3.55)),
                        (-72+14*sin(j*3.7), h-13+51*t*t))
            u = t-.021*j
            trail(b, path, u, 6, SILT if j%2 else BRASS, a*.71, .26)
            for k in range(6):
                z = u-.023*k
                p = int(40*ease(z/.51))
                x, y = path[p]
                ink = BRASS if (j+k)%2 else SILT
                rock(b, x+sin(k*2)*9, y+cos(k*3+j)*8, .27*k, 8+4*sin(k+j),
                     ink, pressure(z, .01, .14, .23, .57))
        for j in range(51):
            u = t-.034*(j%5)
            q = j*2.39
            x, y = polar(22+(51+21*sin(j*6.1))*ease(u/.61), q)
            y += 54*u*u-32*u
            if u > 0 and y < 101:
                rock(b, x, y, q-u*5, 5+8*sin(2*j)**2, SILT if j%3 else BRASS,
                     pressure(u, -.04, .11, .45, .83))
    else:
        # Restrained smoke tongues fold back off a single burst of lead.
        for j in range(4):
            q = j*pi/2+.31
            x, y = polar(33+36*v, q)
            path = arc(x, y, 15+11*v, 9+5*v, -.17, 4.77, q+t)
            thread(b, path, 14*a, SMOKE, a*.78)
        ripple(b, t, BRASS, 0, 1.49, 79, 14, .73)
        for j in range(5):
            q = 2.14+j*.53
            x, y = polar(21+42*v, q)
            gilt(b, x, y, q, 53*a, CORD, a, .24)
            star(b, x, y, 12*a, BRASS[2], a, q)
        debris(b, t, BRASS, "flake", 13, 2.99, 5.63, 34)
        debris(b, t, IRON, "stone", 8, -.35, 5.52, 17)


def flight(b, name, t):
    # shortSpellFlight scales a 495 ms source to the live 100 ms delay.
    if name == "shot":
        for j in (-1, 1):
            path = quad((-72, 0), (10, j*32), (96, j*15))
            thread(b, path, 7, SMOKE, .76)
        thread(b, quad((-87, 0), (-48, 2), (109, 0)), 15, BRASS)
        bead(b, -61, 0, 11, IRON, 1)
        star(b, -71, -4, 17-6*t, BRASS[2], .95, t)
        for j in range(5):
            x = 24+(j*37+49*t)%73
            y = sin(j*5.64+t)*23
            thread(b, arc(x, y, 12, 9, .36, 5.4, j+3*t), 8, SMOKE, .65)
    elif name == "shaft":
        thread(b, quad((-98, 0), (0, 0), (105, 0)), 17, JADE)
        facet(b, [(-107, 0), (-53, -15), (-40, 0), (-53, 15)], ROPE, 1)
        b.stroke(quad((-100, 0), (-61, 2), (-40, 0)), 4, PAPER)
        for j in range(5):
            gilt(b, -48+27*j, 0, 1.68, 20, ROPE, 1, .31)
        for j in (-1, 1):
            path = quad((-37, 0), (4, j*41), (48, j*22+sin(8*t)*10))
            thread(b, path, 9, CORD)
    elif name == "pin":
        for j in (-1, 1):
            path = quad((-50, 0), (22, j*18), (98, j*4))
            thread(b, path, 6, POISON, .76)
        gilt(b, -11, 0, 0, 163, FROST, 1, .077)
        bead(b, -62, 0, 7+2*cos(t*6), POISON, 1)
        star(b, -44, -3, 14, PAPER, .96, .31+2*t)
    else:
        # A loose fan of fast grains, softer than the slower clods falling
        # out of its wake. No opaque dust plane across the victim's face.
        for j in range(116):
            q = 2.39996*j
            r = (j+.5)/116
            span = (83*cos(q)+14*sin(4*q))*r**.55
            x = -15+span*(.78+.22*t)
            y = (19+51*t)*sin(q)*r**.44 + .13*span + 22*(t-.4)**2
            k = 2.7+4.7*sin(j*4.13)**2
            if j%8 == 0:
                rock(b, x, y, q+t*4, k*1.83, BRASS if j%3 else SILT)
            else:
                b.shard(x, y, q*.07, k*1.77, k*1.35, 0x482334, .77)
                b.shard(x, y-1, q*.07, k*1.37, k, (0xF8AA39, 0xFFDB84, 0xC96027)[j%3],
                        .98, 0xFFECAB)


CUES = {
    "grapple": (hooks, 446, 3.02),
    "gaff": (hooks, 402, 2.92),
    "line": (thrust, 398, 3.15),
    "pearl": (thrust, 471, 3.08),
    "fork": (thrust, 414, 3.13),
    "bamboo": (thrust, 385, 3.05),
    "silk": (hidden, 411, 3.02),
    "needle": (hidden, 378, 2.86),
    "sand": (hidden, 415, 2.59),
    "lead": (hidden, 354, 2.91),
}
FLIGHTS = {"shot": 2.30, "shaft": 2.93, "pin": 2.21, "grit": 2.16}


def specs():
    for key, (draw, ms, width) in CUES.items():
        yield key, draw, ms, width, 14, 128
    for key, width in FLIGHTS.items():
        yield key, flight, 495, width, 8, 96


def paint(name, t, size):
    b = Brush(size)
    if name in FLIGHTS:
        flight(b, name, t)
    elif t < .95:
        CUES[name][0](b, name, t)
        mask = open_center(b.sheet.width).point(lambda a: max(0, a-(255-a)*.18))
        b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), mask))
    return b.finish()


if __name__ == "__main__":
    for key, _, ms, width, frames, size in specs():
        if len(sys.argv) == 1 or key in sys.argv[1:]:
            flipbook(DEST, key, paint, ms, width, frames, size, generator="reach_effects")
