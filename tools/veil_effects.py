"""Ink animation for the nine remaining spirit and curse attacks.

    python -X utf8 -E tools/veil_effects.py [coal ...]

All projectiles point toward negative X before the live camera rotation.
Keep the recipient visible as the brushwork opens, catches and recedes.
"""
from math import atan2, cos, pi, sin, tau
import sys

from PIL import ImageChops

from ink_effects import Brush, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import pressure, star
from mask_effects import fold, gilt, leaf, thread
from pressure_effects import debris
from reach_effects import DEST
from recovery_effects import bead, open_center, trail
from wild_effects import droplet, facet, point

EMBER = 0x4F0C19, 0xEF4216, 0xFFE565
CINDER = 0x17132C, 0x443341, 0xF78A41
AMBER = 0x50182E, 0xDC7226, 0xFFE395
BRINE = 0x171747, 0x167797, 0x97FFFF
FROST = 0x302457, 0x838EDC, 0xFAFFFF
ROSE = 0x4D0E38, 0xCF2D59, 0xFFDFB2
BLUSH = 0x692339, 0xFE8C83, 0xFFFAF0
SHADE = 0x100C22, 0x312044, 0x8876E9
DUSK = 0x0D1127, 0x263250, 0x78CFDD
JADE = 0x10263B, 0x13985E, 0xC6FF97
GOLD = 0x401322, 0xCA781A, 0xFFF69A
CHALK = 0x2B132B, 0xCDA082, 0xFFFCDE
VERMILION = 0x370F29, 0xC60E28, 0xFF7751


def flake(b, x, y, turn, size, a):
    """One hot edge on a turning chip of charcoal."""
    p = point(x, y, turn)
    edge = [p(-size*.56, 0), p(-size*.17, -size*.31),
            p(size*.48, -size*.16), p(size*.26, size*.31)]
    b.paint(edge, INK, a)
    b.paint([edge[0], edge[1], edge[2], p(0, 0)], CINDER[1], a)
    b.stroke(edge[:3], size*.29, EMBER[1], a)
    b.stroke(edge[:3], size*.11, EMBER[2], a)


def ash(b, t):
    # Dry, uneven spokes fragment out of the impact. Never fill the frame
    # with fog or flash a bright sheet over the actor.
    for i in range(22):
        u = t-.027*(i % 4)
        a = pressure(u, -.06, .14, .43, .86)
        if a < .014:
            continue
        theta = 2.4*i+.84*u
        v = ease(u/.73)
        r = 24+(56+17*sin(i*7.7))*v
        x, y = polar(r, theta)
        x = .84*x+8
        y += 63*u*u-38*u
        size = (24+15*cos(i*5))*(.38+.62*a)
        if i % 3 != 0:
            line = quad((13, 0), (.85*x+24, .7*y-32), (x, y))
            thread(b, line[int(29*v):], 14*a, CINDER, a)
        flake(b, x, y, theta+u*(2+i % 5), size, a)
        if i % 3 == 1:
            star(b, x+4, y-4, 11*a, EMBER[2], a, theta)
    for i in (-1, 0, 1):
        path = quad((83, i*23), (36, -91+i*22), (-43+i*12, -50+i*54))
        trail(b, path, t-.043*i, 16-4*abs(i), EMBER, .93, .3)
    debris(b, t, EMBER, "flake", 12, -.84, 4.44, 17)


def nails(b, p, coords, c, a, w):
    """Angular knuckles reaching for a point. A hooked tip folds inward."""
    pts = [p(x, y) for x, y in coords]
    thread(b, pts, w, c, a)
    x, y = pts[-1]
    turn = atan2(y-pts[-2][1], x-pts[-2][0])
    gilt(b, x, y, turn, w*1.43, c, a, .35)


def pluck(b, t):
    # The existing battle state and message alone signal a successful pull.
    # Keep this grasp low and to the side, clear of the text above the ear.
    a = pressure(t, -.06, .12, .48, .88)
    v = ease(t/.32)
    back = ease((t-.33)/.53)
    joint = point(70-32*v+37*back, 9-8*v+26*back, -.2+.38*back)
    for i in (-1, 1):
        reach = 44-32*v+19*back
        nails(b, joint, [(36, 9*i), (20, 12*i), (4, 25*i),
                         (-21, i*(reach+7)), (-34, i*reach), (-30, i*(reach-7))],
              AMBER, a, 16*a)
        line = quad(joint(33, 30*i), joint(-9, 57*i), joint(-45, 9*i))
        trail(b, line, t-.043*i, 8, BRINE, a, .39)
    for j in (0, 1, 2):
        path = arc(15, -1, 45+13*j, 37+11*j, 1.91, 4.26, .16)
        trail(b, path, t-.08*j, 10-j*2, BRINE, a, .48)
    star(b, *joint(-26, -2), 18*a, AMBER[2], pressure(t, .13, .26, .32, .5), .35)


def pick(b, p, scale, a):
    """A single worn iron point, blunt hammer and a bound shaft."""
    def at(x, y):
        return p(x*scale, y*scale)
    thread(b, quad(at(0, -13), at(3, 33), at(0, 81)), 16*scale, AMBER, a)
    facet(b, [at(-52, 28), at(-28, -2), at(-7, -11), at(37, -9),
              at(42, 11), at(7, 7), at(-17, 8)], DUSK, a)
    b.stroke(quad(at(-52, 28), at(-30, -9), at(11, -9)), 5*scale, PAPER, a)
    gilt(b, *at(24, 1), -.5, scale*18, BRINE, a, .45)
    for j in (-4, 5, 14):
        gilt(b, *at(0, j), .05, 25*scale, GOLD, a, .28)


def iron(b, t):
    a = pressure(t, -.07, .14, .34, .68)
    v = ease(t/.32)
    turn = .93-2.33*v+.79*ease((t-.36)/.53)
    p = point(54-23*v, -41+34*v, turn)
    pick(b, p, 1.02, a)
    trail(b, arc(16, -1, 66, 84, 4.93, 1.57, .14), t, 12, BRINE, a, .34)
    star(b, *p(-47, 25), 25, EMBER[2], pressure(t, .1, .3, .34, .52), turn)
    debris(b, t-.08, AMBER, "stone", 12, -1.47, 3.94, 28)
    debris(b, t-.03, BRINE, "flake", 10, 1.61, 3.82, 24)


def salt(b, t):
    # The rounded tear fractures into long, translucent edged crystals.
    a, v = pressure(t, -.06, .11, .34, .79), ease((t+.04)/.57)
    for j in range(9):
        q = .41+tau*j/9+.19*cos(j*4.37)+.13*v
        p = point(0, 2, q)
        d = (39+19*sin(j*2.4))*v
        w = (10+4*cos(j*4))*(1-.41*v)
        r = 21+d
        facet(b, [p(r+29, -4), p(r, -w), p(d-12, 0), p(r, w)], FROST if j % 2 else BRINE, a)
        b.stroke(quad(p(d, 0), p(r, -3), p(r+29, -4)), 3*a, PAPER, a)
        if j % 3 == 0:
            star(b, *p(r+10, 0), 13*a, FROST[2], a, q+2*t)
    debris(b, t-.035, BRINE, "splash", 11, -.35, 5.62, 21)

def allure(b, t):
    # A lacquer fan unfurls on the source side. Pearly petals follow the
    # shifting angle of its ribs and clear out before Confuse can start.
    a, v = pressure(t, -.04, .16, .42, .81), ease(t/.34)
    open_angle = .08+.21*v-.17*ease((t-.36)/.5)
    center = .06-.97*v+.63*ease((t-.31)/.54)
    x, y = 19+29*ease((t-.37)/.46), 48-13*v
    for i in range(-3, 4):
        q = center+i*open_angle
        length = 79-8*abs(i)
        fold(b, x, y, q, 25, length, open_angle*.52, ROSE if i % 2 else BLUSH, a)
    bead(b, x, y, 9, GOLD, a)
    for i in range(8):
        u = t-.023*i
        q = -.73-3.74*ease(u/.62)-.55*i
        p = pressure(u, -.08, .15, .5, .8)
        r = 52+21*sin(3.35*i)+14*u
        leaf(b, *polar(r, q), q+8*u, (26+8*sin(i))*p, BLUSH if i % 2 else ROSE, p)
    trail(b, arc(0, 0, 63, 66, -.54, -4.22, .24), t, 9, GOLD, a, .53)


def night(b, t):
    # A single dark hand. Fingers converge at different rates and peel
    # away from the target in the same direction as the wrist.
    a, v = pressure(t, -.06, .13, .44, .88), ease(t/.48)
    # A little blue edge light separates the four bent claws. The thumb
    # folds across the lower edge as the fingertips reach down from above.
    wrist = 63-19*v+17*ease((t-.43)/.51)
    p = point(wrist, 14-7*v, -.14+.36*v)
    for j in range(4):
        q = j/3
        curl = ease((t-.027*j)/.39)
        dist = 26+35*j-17*curl
        tip = p(-dist, -50+54*curl+19*sin(pi*q))
        root = p(31, 9+3*j)
        joint = p(20-12*j, -56-8*j)
        knuckle = p(-dist+8, -95+7*j+13*curl)
        path = quad(root, joint, knuckle)+quad(knuckle, p(-dist-20, -67), tip)[1:]
        thread(b, path, (22-2*q)*a, SHADE, a)
        x, y = tip
        u = 1 if j<2 else -1
        facet(b, [(x-8, y-18), (x+3, y-21), (x+u*9, y+9), (x-4, y-6)], DUSK, a)
    path = quad(p(24, -2), p(13, 63), p(-44, 54))
    thread(b, path, 24*a, SHADE, a)
    trail(b, arc(-6, 12, 51, 49, .09, 3.27, -.36), t, 13, DUSK, a, .38)
    # Scattered light is drawn into the dark rather than sprayed outward.
    for j in range(9):
        x, y = polar(96-51*ease((t-.029*j)/.7), j*2.48-1.59*t)
        star(b, x, y, (11-7*v)*a, FROST[2], a, .41+j)


def seal(b, p, radius, a):
    """A split jade token. Bright ridges catch light on the broken edge."""
    r = radius
    facet(b, [p(-r, 0), p(-.54*r, -.91*r), p(.44*r, -.96*r), p(r, 0),
              p(.52*r, .92*r), p(-.46*r, .94*r)], JADE, a)
    b.paint([p(-r*.53, 0), p(0, -r*.51), p(r*.51, 0), p(0, r*.48)], INK, a)
    b.stroke([p(-r*.62, 0), p(0, -r*.59), p(r*.59, 0), p(0, r*.56), p(-r*.62, 0)], 4, GOLD[2], a)


def name_cut(b, t):
    # Brush cuts through a champion's seal. Two jagged halves shear off,
    # the binding unravels and green chips trail the cut.
    a, v = pressure(t, -.05, .16, .44, .88), ease(t/.61)
    p = point(0, 0, -.67)
    for j in (-1, 1):
        h = j*(13+43*v)
        q = point(*p(-j*17*v, h), -.67+.48*j*v)
        facet(b, [q(-42, 5*j), q(-24, -9*j), q(-5, 1*j), q(7, -7*j),
                  q(41, -4*j), q(17, 24*j), q(-24, 21*j)], JADE, a)
        thread(b, quad(q(-27, 12*j), q(0, 16*j), q(29, 9*j)), 6*a, GOLD, a)
        path = quad(q(-16, 17*j), p(-j*36, j*107), p(-75*j, 44*j))
        trail(b, path, t-.05, 9, JADE, a, .52)
    trail(b, quad(p(96, -7), p(6, 12), p(-102, -9)), t, 27, JADE, a, .26)
    trail(b, quad(p(84, 8), p(12, 18), p(-78, 7)), t-.052, 9, GOLD, a, .28)
    debris(b, t, JADE, "flake", 12, .66, 5.76, 24)


def guise(b, t):
    # Two slivers of glazed mask close about the cheekbones and separate.
    # The live face remains visible between their mismatched halves.
    v = ease(t/.39)
    a = pressure(t, -.03, .14, .48, .89)
    for j in (-1, 1):
        x = j*(72-28*v+24*ease((t-.38)/.56))
        p = point(x, 10*j*(1-v)+35*ease((t-.49)/.46), j*(.95*v-.8)+.19*t)

        def at(u, w):
            return p(j*u, w)

        face = [at(-11, -27), at(2, -49), at(26, -29), at(29, 5),
                at(7, 37), at(-17, 48), at(-11, 25), at(-4, 17), at(-8, 2)]
        facet(b, face, CHALK if j == 1 else DUSK, a)
        b.paint([at(-9, -16), at(1, -25), at(22, -24), at(7, -11)], INK, a)
        b.stroke(quad(at(-8, -8), at(7, 1), at(23, -17)), 7, INK, a)
        b.stroke(quad(at(-6, -8), at(7, -2), at(15, -11)), 4, ROSE[2], a)
        thread(b, quad(at(-8, 17), at(11, 19), at(20, 0)), 9, VERMILION, a)
        star(b, *at(4, -8), 11*a, ROSE[2], a, .29+j)
    debris(b, t, CHALK, "flake", 8, 3.1, 5.52, 16)


def coin(b, x, y, r, turn, phase, a):
    """A rotating copper coin with an open square for a string."""
    p = point(x, y, turn)
    scale = .27+.73*abs(cos(phase))
    for i in range(4):
        edge = arc(0, 0, r, r, i*pi/2-pi/4, i*pi/2+pi/4, n=14)
        rim = [p(u*scale, v) for u, v in edge]
        bore = [p(u*.44*scale, v*.44) for u, v in [edge[-1], edge[0]]]
        b.paint(rim+bore, GOLD[1] if i % 2 else GOLD[0], a)
        b.stroke(rim, 6, GOLD[2], a)
        b.stroke([rim[-1], *bore, rim[0]], 2, GOLD[2], a)


def price(b, t):
    a = pressure(t, -.06, .13, .34, .88)
    for s in (-1, 1):
        path = arc(0, 2, 68, 61, 1.62*s, -.94*s, -.77*s)
        trail(b, path, t+.025*s, 13, VERMILION, a, .31)
        x, y = path[-1]
        thread(b, quad((x, y), (63, s*43), (96, s*(13+39*t))), 8*a, GOLD, a)
    for i in range(6):
        u = t-.019*i
        q = i*tau/6+.37+1.16*ease(u/.64)
        x, y = polar(14+60*ease(u/.55), q)
        y += 46*u*u-28*u
        r = (15+6*cos(i*3.7))*(.54+.46*a)
        coin(b, x, y, r, q, u*8+.87*i, a)
        if i % 2:
            star(b, x-8, y-7, 11*a, GOLD[2], a, q)
    debris(b, t, VERMILION, "flake", 9, -1.33, 5.53, 15)

def flight(b, name, t):
    if name == "flung":
        for i in range(13):
            x = -65+(i*43+78*t) % 138
            y = sin(5.34*i+t)*(14+.11*(x+65))
            if i % 3 == 1:
                thread(b, quad((x, y), (x+12, y+9), (x+38, y-6)), 9, EMBER)
            flake(b, x, y, i+3*t, 17+7*cos(i*4), 1)
    elif name == "fingers":
        for i in (-1, 1):
            p = point(3, 5*i, .1*i*t)
            h = 29-18*t
            nails(b, p, [(86, 3*i), (35, 9*i), (-9, 32*i), (-44, h*i),
                         (-61, h*i), (-68, (h-10)*i)], AMBER, 1, 17)
            thread(b, quad((-33, 38*i), (43, 53*i), (79, 21*i)), 7, BRINE)
    elif name == "mattock":
        pick(b, point(-32, -6, -1.09-.45*t), 1.08, 1)
        for i in (-1, 1):
            thread(b, quad((-22, 39*i), (51, 59*i), (93, (29-16*t)*i)), 7, BRINE)
    elif name == "tear":
        for i in (-1, 1):
            thread(b, quad((-28, i*4), (14, i*(39+14*t)), (82, i*12)), 12, BRINE)
        droplet(b, -37, 0, 24, .04-.11*t, BRINE, 1)
        star(b, -52, -13, 14, PAPER, .95, .4+1.7*t)
        for j in range(4):
            gilt(b, 21+j*19, 36*cos(j*9.13+t), .16*j-.46, 24, FROST, 1)
    elif name == "fan":
        for i in range(-3, 4):
            fold(b, 28, 0, pi+i*(.24-.095*t), 16, 83-6*abs(i), .124, ROSE if i % 2 else BLUSH)
        bead(b, 28, 0, 8, GOLD, 1)
        for j in range(5):
            leaf(b, 21+j*17, 31*cos(j*3.3+t), 3*t+j, 22, BLUSH)
    elif name == "grasp":
        for i in range(-2, 3):
            h = 21*i
            p = point(18, 0, -.065*i)
            nails(b, p, [(81, h*.23), (5, h*.47), (-29, h), (-52, h*.95),
                         (-79+5*abs(i), h*(.87-.52*t))], SHADE, 1, 19-2*abs(i))
        star(b, -22+15*t, 1, 18, DUSK[2], .85, t)
    elif name == "letter":
        for i in (-1, 1):
            thread(b, quad((-32, 0), (31, i*(64-38*t)), (92, i*9)), 10, JADE)
        seal(b, point(-39, 0, t*2.43), 33, 1)
        for j in range(4):
            gilt(b, 3+j*21, 31*cos(j*3.33+2*t), -.07, 25, GOLD, 1)
    elif name == "debt":
        for j in (-1, 1):
            thread(b, quad((-61, 2*j), (16, 31*j), (89, j*(23-33*t))), 13, VERMILION)
        for j in range(3):
            coin(b, -52+j*46, 15*cos(t*4+j*6.9), 25-j*5, t, 4*t+.9*j, 1)
        star(b, -53, -15, 11, GOLD[2], 1, .49+t)


CUES = {
    "coal": (ash, 406, 2.58),
    "pluck": (pluck, 385, 2.46),
    "ironpick": (iron, 429, 3.04),
    "salt": (salt, 391, 2.78),
    "veil": (allure, 429, 2.65),
    "starless": (night, 442, 2.94),
    "crest": (name_cut, 419, 2.94),
    "guise": (guise, 403, 2.43),
    "reckoning": (price, 441, 2.64),
}
FLIGHTS = {"flung": 1.92, "fingers": 1.64, "mattock": 1.74, "tear": 1.54,
           "fan": 1.77, "grasp": 1.91, "letter": 1.76, "debt": 1.75}


def specs():
    for key, (draw, ms, width) in CUES.items():
        yield key, draw, ms, width, 14, 128
    for key, width in FLIGHTS.items():
        yield key, flight, 495, width, 7, 96


def paint(name, t, size):
    b = Brush(size)
    if name in FLIGHTS:
        flight(b, name, t)
    elif t < .95:
        CUES[name][0](b, t)
        mask = open_center(b.sheet.width).point(lambda a: max(0, a-(255-a)*.2))
        b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), mask))
    return b.finish()


if __name__ == "__main__":
    for key, _, ms, width, frames, size in specs():
        if len(sys.argv) == 1 or key in sys.argv[1:]:
            flipbook(DEST, key, paint, ms, width, frames, size, generator="veil_effects")
