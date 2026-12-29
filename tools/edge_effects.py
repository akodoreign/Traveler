"""Guest and hireling blades. Rebuild with python -X utf8 -E tools/edge_effects.py.

Each cut has its own timing and composition on a single normal-blend quad.
The hand paint lives for the existing gesture. Multi-hit calls each use one
hand motif, then a new cutting direction at each successive landing.
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from caller_effects import DEST, GOLD, JADE, SILK
from ink_effects import Brush, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import pressure, star
from mask_effects import gilt, leaf, thread
from recovery_effects import bead, open_center, trail
from wild_effects import facet, point

IRON = 0x2D1641, 0x709CB8, 0xFFFCE3
RUST = 0x4E1022, 0xDB3524, 0xFFD179
VERMILION = 0x571A32, 0xF56336, 0xFFF3AF
MIST = 0x192548, 0x30C0C4, 0xF2FFE4
COBALT = 0x1B0D3E, 0x2773CF, 0xE0FDFB
SOOT = 0x160F25, 0x552F71, 0xC38FC9
CORD = 0x480F35, 0xC82C55, 0xFFB599
LACQUER = 0x170F33, 0x12617C, 0xBDF1E4


def knife(b, center, turn, scale, c, a):
    """Short thrusting blade with a curved point, corded grip and brass collar."""
    place = point(*center, turn)
    p = lambda x, y: place(scale*x, scale*y)
    face = [p(-84, -3), p(-58, -15), p(-2, -11), p(22, -8), p(22, 10), p(-50, 8)]
    facet(b, face, c, a)
    b.stroke(quad(p(-78, -3), p(-55, 5), p(17, 6)), scale*5, PAPER, a)
    thread(b, quad(p(18, 1), p(50, 4), p(80, 1)), scale*24, LACQUER, a)
    for x in (37, 50, 63):
        gilt(b, *p(x, 2), turn+.95, 16*scale, c, a, .52)
    gilt(b, *p(21, 1), turn+pi/2, 47*scale, GOLD, a, .34)


def stroke(b, path, t, w, c):
    """Drive the tip forward first and release the edge in a retreating taper."""
    end = int((len(path)-1)*(.15+.85*ease((t+.03)/.28)))
    start = int((len(path)-3)*ease((t-.17)/.6))
    a = pressure(t, -.05, .09, .32, .73)
    if end-start >= 2 and a > 0:
        part = path[start:end+1]
        thread(b, part, w*(.64+.36*a), c, a)
        b.stroke(part[len(part)//3:], w*.15, PAPER, a)
        x, y = part[-1]
        if .10 < t < .41:
            star(b, x, y, 11*a, c[-1], a, 2*t)


def scattering(b, t, c, heading, width, n=8):
    for i in range(n):
        q = heading+width*((i*.618) % 1 - .5)
        a = pressure(t, .03*(i % 4), .21, .45+.03*(i % 2), .82+.03*(i % 5))
        r = 31+(46+(i*11)%25)*ease(t/(.53+.06*(i % 4)))
        x, y = polar(r, q)
        gilt(b, x, y+12*t*t, q+.16*t, a*(34-i*2), c, a)


def hunger(b, t):
    # The ronin puts everything into a falling, ragged cut.
    for i in range(4):
        u = t-.044*i
        line = quad((77-22*i, -78), (1-22*i, 31-9*i), (-84-4*i, 62-24*i))
        trail(b, line, u, 17-2*i, RUST, .87, .28, .23)
    path = quad((100, -65), (34, 35), (-78, 90))
    stroke(b, path, t, 29, VERMILION)
    stroke(b, quad((89, -67), (22, 28), (-89, 79)), t-.03, 11, IRON)
    scattering(b, t, GOLD, 2.84, 1.63)
    scattering(b, t, RUST, -.48, 1.36, 5)


def feather(b, p, q, w, c, a):
    line = quad(p, ((p[0]+q[0])/2, (p[1]+q[1])/2+15), q)
    thread(b, line, w, c, a)
    b.stroke(line[7:], .17*w, GOLD[-1], a)


def cover(b, t):
    # Ashimita opens a guarding wing before the countercut.
    a = pressure(t, -.06, .12, .32, .76)
    lift = ease(t/.42)
    for i in range(5):
        q = -.95+(.12+.24*lift)*i
        x, y = 17+84*cos(q), 65*sin(q)-19*lift
        feather(b, (24+6*i, 49-i*8), (x, y), 27-2*i, VERMILION if i%2 else GOLD, a)
    trail(b, arc(5, -4, 68, 69, -.67, 2.24, .31), t, 16, RUST, .95, .33)
    stroke(b, quad((80, 55), (-27, 56), (-69, -79)), t-.08, 23, SILK)
    scattering(b, t, GOLD, -2.48, 1.62, 6)


def soot(b, t):
    # The nick scatters soot. The condition callback alone owns Blind.
    a = pressure(t, -.04, .16, .42, .86)
    drift = ease(t/.76)
    for i in range(3):
        x, y = -29-i*14-15*drift, 19-i*12-38*drift
        line = arc(x, y, 14+9*drift, 17+9*drift, 1.44, -3.34, 2.2*t+i)
        trail(b, line, t-.018*i, 24-2*i, SOOT, .92, .38)
    for i in range(13):
        q = 2.34*i+t
        x = -44-21*drift+29*cos(q)
        y = 27-(46+(i*11)%44)*drift+22*sin(q)
        b.paint(arc(x, y, 3+i%5, 5+i%5, 0, tau, q, 11), SOOT[i%2], .89*a)
    stroke(b, quad((102, 16), (8, 40), (-71, -48)), t, 21, MIST)
    trail(b, quad((-81, -33), (-13, 42), (92, 5)), t-.083, 16, SOOT, 1, .31)
    scattering(b, t, MIST, .23, 1.33, 5)


def summit(b, t, short=False):
    # The two blades take different paths over the same mountain silhouette.
    a = pressure(t, -.04, .14, .41, .84)
    v = ease(t/.53)
    for i in (-1, 1):
        x = (37+21*v)*i
        line = [(x+40*i, 32+15*v), (x+23*i, 13), (x+11*i, 4),
                (x, -9-33*v), (x-9*i, -2), (x-21*i, 15), (x-33*i, 37)]
        thread(b, line, 16, MIST if short else COBALT, a)
        b.stroke(line[2:5], 6, GOLD[2] if short else PAPER, a)
    if short:
        stroke(b, quad((-78, 31), (21, 56), (67, -84)), t, 24, GOLD)
        trail(b, quad((-51, 65), (39, 56), (47, -59)), t-.1, 13, VERMILION, .95, .27)
    else:
        stroke(b, quad((100, -49), (-5, 58), (-100, -2)), t, 27, MIST)
        trail(b, quad((72, -79), (12, 16), (-96, -21)), t-.08, 13, COBALT, 1, .35)
    scattering(b, t, GOLD if short else SILK, -.81 if short else 2.95, 1.62, 6)


def laces(b, t):
    # Two lacquered plates slide apart. The lacing springs back in curls.
    v = ease((t-.09)/.41)
    a = pressure(t, -.02, .1, .44, .86)
    for i in (-1, 1):
        x, y = i*(29+35*v), i*(-7+24*v)
        p = point(x, y, -.31+i*.71*v)
        for j in (-1, 0, 1):
            facet(b, [p(-13, j*28-13), p(17, j*28-11),
                      p(14, j*28+9), p(-17, j*28+12)], LACQUER, a)
            bead(b, *p(-6*i, j*28), 5, GOLD, a)
        for j in (-1, 1):
            line = quad(p(-6*i, j*27), (x-i*(29+58*v), y+.5*j), p(-6*i, 0))
            thread(b, line, 14, CORD, a)
        trail(b, arc(x, y+37*i, 28, 18, -2.9, 1.93, i+t*4), t-.1, 10, CORD, a, .41)
    stroke(b, quad((41, -97), (3, 8), (-44, 94)), t, 21, GOLD)
    scattering(b, t, CORD, -.84, 2.23, 6)


def hurricane(b, t, step):
    # Each attack advances a quarter turn. The fourth resolves in a spiral.
    a = pressure(t, -.05, .1, .45, .8)
    v = ease(t/.57)
    angle = [.12, -1.24, -2.42, -3.94][step]
    tone = [MIST, SILK, JADE, GOLD][step]
    for i in (-1, 1):
        turn = angle+.39+.54*v + (pi if i == 1 else 0)
        line = arc(0, -3, 63+30*v, 28+21*v, -.71, 2.35+.33*step, turn)
        trail(b, line, t-.03*i, 17, tone, a, .36)
        trail(b, arc(0, -3, 77, 63, .13, 2.42, turn+.45), t-.13, 8, MIST)
    if step == 3:
        points = [polar(23+74*k/80, .04+7.1*k/80) for k in range(81)]
        stroke(b, points, t-.03, 22, GOLD)
    else:
        p = point(0, 0, angle)
        stroke(b, quad(p(92, -34), p(8, 46), p(-102, -3)), t-.018, 21, SILK)
    for i in range(6):
        q = 2.34*i+angle+1.79*v
        x, y = polar(41+(33+4*i)*v, q)
        leaf(b, x, y, q+1.4+2*t, (33-i*2)*a, GOLD if i%2 else JADE, a)


def heirloom(b, t):
    # A jade tanto slips through and leaves chips along its cutting edge.
    v = ease(t/.45)
    a = pressure(t, -.05, .12, .4, .85)
    for i in (-1, 1):
        trail(b, quad((83, -43*i), (26, 51*i), (-85, 42*i)), t-.047*i, 10, GOLD, .92, .37)
    knife(b, (48-95*v, 8-43*v), .09+.54*v, .79+.09*sin(t*pi), JADE, a)
    stroke(b, quad((97, 36), (-17, 12), (-78, -69)), t-.047, 22, JADE)
    for i in range(8):
        q = 2.45*i+.42*v
        x, y = polar(26+v*(38+(13*i)%28), q)
        gilt(b, x, y+21*t*t, q-3*t, (39-i*2)*a, JADE, a, .58)
    star(b, 48, -36, 15*a, JADE[2], a, t)


def charge(b, name, t):
    f = ease(t/.41)
    a = pressure(t, -.1, .28, .85, 1.29)
    u = sin(6*t)
    if name == "hunger":
        for i in range(3):
            p = point(-9*i, -17*i+15, -.56-.48*f)
            thread(b, quad(p(79-8*i, 9*i), p(0, -26), p(-97+12*i, 10)), 32-6*i, RUST, a)
    elif name == "cover":
        for i in range(5):
            q = -1.26+i*(.2+.36*f)-.4*f
            feather(b, (-28, 49), (92*cos(q)-19, 77*sin(q)), 26-3*i, GOLD if i%2 else RUST, a)
        thread(b, arc(8, 3, 72, 73, 1.51, 3.41+.56*f, -.13), 17, SILK, a)
    elif name == "soot":
        for i in (-1, 1):
            thread(b, arc(16*i, 0, 48, 52, -.6, 3.29, 2.5*t+i*1.57), 28, SOOT, a)
        knife(b, (0, 0), .98+.29*u, .81, MIST, a)
    elif name == "guide":
        for i in (-1, 1):
            p = point(i*16, 2, i*(.27+.59*f))
            thread(b, quad(p(-8, 87), p(9, 3), p(-12, -83)), 31, GOLD if i==1 else MIST, a)
        thread(b, [(-72, 48), (-31, -5), (-12, 8), (21, -37), (70, 45)], 12, SILK, a)
    elif name == "laces":
        for j in (-1, 1):
            p = point(j*28, 0, .23*u)
            thread(b, [p(-36, -57), p(28, -25), p(-28, 14), p(32, 53)], 23, CORD, a)
        thread(b, quad((-40, 91), (12, 8), (25, -81)), 18, GOLD, a)
    elif name == "cyclone":
        for i in range(3):
            q = i*tau/3+3*t
            line = arc(0, 0, 86, 53, -.72, 1.91, q)
            thread(b, line, 22, MIST, a)
            leaf(b, *line[-1], q+2.8, 42, GOLD, a)
    elif name == "heirloom":
        for j in (-1, 1):
            gilt(b, j*48, -31*j, -.37+t, 71, JADE, a, .42)
        knife(b, (0, 0), .66+.24*u, 1.04, JADE, a)
    star(b, 39+15*u, 26-49*f, 18*a, GOLD[2], a, -t)


# Only the opening cut of a sequence needs hand art.
CONTACTS = {
    "hunger": (hunger, 432, 3.16),
    "cover": (cover, 412, 2.91),
    "soot": (soot, 421, 2.82),
    "guide": (summit, 391, 3.09),
    "wakizashi": (lambda b, t: summit(b, t, True), 359, 2.82),
    "laces": (laces, 444, 2.88),
    "cyclone": (lambda b, t: hurricane(b, t, 0), 366, 2.85),
    "updraft": (lambda b, t: hurricane(b, t, 1), 374, 2.95),
    "crosswind": (lambda b, t: hurricane(b, t, 2), 379, 3.03),
    "spiral": (lambda b, t: hurricane(b, t, 3), 409, 3.14),
    "heirloom": (heirloom, 412, 2.94),
}
OPENERS = {"hunger", "cover", "soot", "guide", "laces", "cyclone", "heirloom"}


def paint(key, t, size):
    b = Brush(size)
    if key.endswith("_hand"):
        charge(b, key[:-5], t)
    elif t < .95:
        CONTACTS[key][0](b, t)
        # Preserve a thin reflection across the torso. Keep the body visible.
        mask = open_center(b.sheet.width).point(lambda a: max(0, a-(255-a)*.22))
        b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), mask))
    return b.finish()


def specs():
    for name, (_, ms, width) in CONTACTS.items():
        yield name, ms, width, 14, 128, False
        if name in OPENERS:
            yield name+"_hand", 763, 1.37, 12, 80, True


if __name__ == "__main__":
    only = set(sys.argv[1:])
    if only - {name for name, *_ in specs()}:
        raise SystemExit("Unknown effect name")
    for key, ms, width, n, size, hand in specs():
        if not only or key in only:
            flipbook(DEST, key, paint, ms, width, n, size, billboard=hand, generator="edge_effects")
