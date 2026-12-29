"""Water staves, living coils and hungry spirits for the native reach path.

    python -X utf8 -E tools/snare_effects.py [locks ...]

One moving sheet per contact. Two spirits have a separate travelling phase.
The negative X axis faces the target before the engine mirrors a strike.
"""
from math import atan2, cos, pi, sin, tau
import sys

from PIL import ImageChops

from ink_effects import Brush, PAPER, arc, ease, flipbook, quad
from kami_effects import pressure, star
from mask_effects import gilt, thread
from pressure_effects import debris, ripple
from reach_effects import DEST
from recovery_effects import bead, open_center, trail
from wild_effects import droplet, facet, point

SURF = 0x0A1F4E, 0x1186B3, 0xABFFF6
GLASS = 0x142548, 0x209878, 0xDEFFCB
DEEP = 0x180E39, 0x423183, 0xBA91FF
RUST = 0x3A0B36, 0xA71440, 0xFF9972
CORAL = 0x460D30, 0xE53051, 0xFFD0A0
BONE = 0x2A1028, 0xBE733C, 0xFFF4BB
KELP = 0x15172F, 0x33804F, 0xD7FC6F
EEL = 0x081634, 0x176773, 0x72EACE
VOLT = 0x462B32, 0xFFA416, 0xFFFF9F
OIL = 0x531421, 0xE7400B, 0xFFD755
FLAME = 0x9C2607, 0xFFA50E, 0xFFFFB9
HAIR = 0x100B20, 0x281632, 0x956196
GHOST = 0x171539, 0x337796, 0xBDFFF8


def bubbles(b, t, c, count=10, size=9):
    """Two staggered streams with a little reflected light on the near rim."""
    for i in range(count):
        u = t-.027*(i % 4)
        a = pressure(u, -.03, .17, .42, .86)
        x = (-1 if i % 2 else 1)*(42+27*ease(u/.58)+14*sin(9*i+6*u))
        y = 38+32*sin(i*3.4)-127*ease(u/.98)
        r = size*(.6+.41*cos(i*7.42))*(.38+.62*a)
        if a > .045:
            q = cos(i+u*6)*.45
            thread(b, arc(x, y, r, r, .56+q, 6.3+q), 5*a, c, a)
            b.stroke(arc(x, y, .74*r, .74*r, 2.88, 4.85), 3*a, PAPER, a)


def staff(b, name, t):
    """Haruki's stolen shadow falls in a crook. Kurosho's bo rises rigidly."""
    stolen = name == "shadowbo"
    a = pressure(t, -.04, .11, .43, .8)
    v = ease((t+.05)/.48)
    c, glint = (DEEP, RUST) if stolen else (SURF, GLASS)
    turn = .42-1.05*v if stolen else -.49+1.05*v
    p = point(6-12*v, -3, turn)
    # Run a ribbon of sea water along an axis. The cuff on either end
    # splits apart as the shaft breaks up into spray.
    extent = 29+49*ease((t+.04)/.22)
    stroke = quad(p(extent, 0), p(0, 28*stolen*(1-v)), p(-extent, 0))
    thread(b, stroke, 22*a, c, a)
    b.stroke(stroke[3:-4], 2.7*a, PAPER, a)
    for i in (-1, 1):
        x, y = p(i*(extent-16), 0)
        thread(b, arc(x, y, 9, 14, .2, 6.01, turn), 7*a, glint, a)
        star(b, x, y-5, 15-5*i, glint[2], a, turn)
        if stolen:
            # Black water folds in on itself, with scarlet reflected light.
            q = .36+2.03*v+(pi if i == 1 else 0)
            path = arc(i*29, 0, 42, 61, q, q+3.5, turn*.45)
            trail(b, path, t, 19, c, a, .36)
            thread(b, [(x, y+6*i) for x, y in path[6:42]], 8*a, glint, a)
        else:
            path = quad(p(73, 0), p(-18, -i*(72+39*v)), p(-73, i*6))
            x, y = trail(b, path, t-.03*i, 16, c, a, .29)
            droplet(b, x, y, 7*a, -i*1.82, glint, a)
    debris(b, t, c, "splash", 11, turn+pi, 4.35, 20)


def tide(b, name, t):
    a, v = pressure(t, -.04, .14, .48, .89), ease(t/.58)
    if name == "undertow":
        # Hand, fingernails and palm slide beneath a tilted breaking wave.
        ripple(b, t, SURF, 16, -.05, 102, 14, .28)
        ripple(b, t-.1, GLASS, 9, -.04, 78, 10, .28)
        wrist = point(81-24*v, -18+50*v, -.38-.87*v)
        for j in range(4):
            end = wrist(-46+14*j, -31+8*abs(j-1.5))
            path = quad(wrist(22, 8), wrist(-25+12*j, -79+9*j), end)
            thread(b, path, 15*a, KELP, a)
            gilt(b, *end, 1.54-v, 18*a, BONE, a, .45)
        for i in (-1, 1):
            q = i*pi+4*v
            thread(b, arc(0, -9, 60-19*v, 21, q, q+3.53, -.18), 16*a, SURF, a)
        debris(b, t-.04, SURF, "splash", 11, -1.53, 3.08, 20)
    else:
        # Two turbulent columns close around the ribcage. The bubbles
        # keep rising after the upper foam crests collapse.
        for i in (-1, 1):
            x = i*(18+41*v)
            for j in (0, 1):
                path = quad((i*22, 74-j*9), (x*1.65, 38-64*v), (i*(16+15*j), -85+18*j))
                xh, yh = trail(b, path, t-.067*j-.065*i, 25-14*j, SURF if not j else GLASS, a, .49)
                thread(b, arc(xh-i*11, yh+2, 13, 15, .05, 4.51, i*.65), 8*a, SURF, a)
        ripple(b, t, SURF, 48, -.05, 86, 13)
        bubbles(b, t, GLASS, 10)
        debris(b, t-.09, SURF, "splash", 8, -1.7, 1.7, 20)

def current(b, t, a):
    # Forked sparks jump from the eel. Keep a gap over the near shoulder.
    for j, q in enumerate((-.85, .71, 2.58, 4.44)):
        p = point(0, 0, q+.38*t)
        u = (19+5*j)*ease(t/.62)
        path = [p(25, -7), p(43+u*.4, 7), p(41+u*.5, -5),
                p(62+u, 14), p(56+u, 1), p(73+u, 11)]
        thread(b, path, 12*a, VOLT, a)
        b.stroke(path, 4*a, PAPER, a)
        thread(b, [path[2], p(46+u*.4, -18), p(54+u*.5, -11),
                   p(56+u*.8, -33)], 7*a, VOLT, a)
        star(b, *path[3], 12, VOLT[2], a, q)


def beast(b, name, t):
    a, v = pressure(t, -.05, .16, .41, .85), ease(t/.62)
    if name == "eel":
        # A sea eel tightens its coil and a single discharge runs down it.
        q = -.7+3.65*v
        path = arc(0, 0, 65-13*v, 39, q, q+5.57, -.34)
        thread(b, path, 22*a, EEL, a)
        for j in range(7, 46, 6):
            x, y = path[j]
            gilt(b, x, y, atan2(y, x), 15*a, GLASS, a, .25)
        x, y = path[-4]
        turn = atan2(y-path[-5][1], x-path[-5][0])
        p = point(x, y, turn)
        facet(b, [p(19, 3), p(-7, -12), p(-26, 0), p(0, 9)], EEL, a)
        bead(b, *p(7, -2), 4, VOLT, a)
        current(b, t, pressure(t, .02, .19, .36, .78))
        debris(b, t, VOLT, "flake", 8, .35, 5.48, 17)
    elif name == "tongue":
        # A slick curling tip and a single trail of droplets, then recoil.
        p = point(67, 35, -.38)
        curl = arc(-11, -12, 26+8*v, 44, .11, -3.85-v, .31)
        path = quad(p(35, 3), (4, 71), curl[0])+curl[1:]
        front = int((len(path)-1)*(.17+.83*ease(t/.32)))
        front -= int((front-4)*ease((t-.43)/.46))
        stroke = path[:front]
        thread(b, stroke, 26*a, RUST, a)
        b.stroke(stroke[7:], 15*a, CORAL[1], a)
        x, y = path[front-1]
        bead(b, x, y, 10*a, CORAL, a)
        b.stroke([(x-2, y-3) for x, y in stroke[8:]], 3*a, PAPER, a)
        debris(b, t-.05, CORAL, "splash", 8, -2.66, 2.91, 19)
        debris(b, t, SURF, "splash", 6, -1.07, 2.83, 15)
    else:
        # An oil splash throws up a crown of flame with hot pale centres.
        for i in range(6):
            side = 1 if i % 2 else -1
            u = t-.028*i
            h = pressure(u, -.06, .16, .4, .77)
            if h <= .004:
                continue
            rise = ease(u/.63)
            p = point(side*(40+8*rise-2*i), 46-52*rise+8*sin(i), .23*side)
            height = 53+46*rise-16*(i % 3)
            path = []
            for j in range(47):
                m = j/46
                dx = side*(8-3*i+15*sin(m*7.7+6*u+1.71*i))
                path.append(p(dx, 24-height*m))
            part = path[int(34*ease((u-.19)/.49)):]
            b.stroke(part, 28*h, OIL[0], .82*h)
            b.stroke(part, 23*h, OIL[1], h)
            b.stroke(part[3:], 14*h, FLAME[1], h)
            b.stroke(part[7:], 7*h, FLAME[2], h)
            x, y = part[-1]
            gilt(b, x, y, 1.73-.43*side, 18*h, FLAME, h, .45)
        debris(b, t, FLAME, "flake", 12, -1.52, 3.66, 21)
        debris(b, t, OIL, "splash", 7, 1.59, 3.04, 21)


def teeth(b, p, radius, c, a):
    for j in range(-2, 3):
        s = j*.37
        x, y = radius*s, radius*(.9-.37*s*s)
        w = radius*.18
        h = w*(2.7 if abs(j) == 1 else 1.68)
        facet(b, [p(x*.89, y-h), p(x-w, y), p(x, y+w*.47), p(x+w, y)], c, a)


def snare(b, name, t):
    a, v = pressure(t, -.05, .13, .46, .89), ease(t/.64)
    if name == "locks":
        # Two free ends rush in opposite directions. A red tie follows
        # the outside strand and frays into individual fibres.
        for j in (0, 1):
            q = pi*j+v*3.88
            for i in range(4):
                r = 65-18*v+3*i
                path = arc(0, 9*j, r, 23+7*i, q-.26*i, q+3.56+.14*i, .39-.79*j)
                x, y = trail(b, path, t-.012*i, 14-1.7*i, HAIR, a, .36)
                if i == 3:
                    trail(b, path[12:43], t-.066, 4, GHOST, .82*a, .36)
                if i == 1:
                    gilt(b, x, y, q+.81, 34*a, CORAL, a, .31)
                    star(b, x, y, 10*a, BONE[2], a, q)
            tail = quad(path[-1], (66-136*j, 42), (67-134*j, 32+53*v))
            thread(b, tail, 6*a, HAIR, a)
        debris(b, t, RUST, "flake", 9, -.3, tau-.53, 15)
    elif name == "famished":
        # Crooked jaws close once. The soul fire contracts between them,
        # breaks in two and spills in the direction of the attacker.
        for i in (0, 1):
            q = i*pi+.2
            h = 22*ease((t-.34)/.55)-38*ease(t/.32)
            jaw = point(0, (1-2*i)*h, q)

            def p(x, y):
                return jaw(.76*x, y)

            path = [p(x, y) for x, y in arc(0, -5, 76, 74, .03, 3.09)]
            thread(b, path, 21*a, DEEP, a)
            teeth(b, p, 72, BONE, a)
            x, y = trail(b, quad((-25, 15-30*i), (11, 88-176*i), (74, 22-44*i)),
                         t-.085, 12, GHOST, a, .62)
            bead(b, x, y, 8*a, GHOST, a)
        debris(b, t, DEEP, "flake", 10, 1.48, 5.4, 16)
    else:
        # A lacquer-dark whip rolls over itself, tip cracking in a fine spray.
        fold = quad((91, -65), (14, 105), (-52, 18))
        hook = quad(fold[-1], (-89, -68), (9, -51))
        path = fold+hook[1:]
        x, y = trail(b, path, t, 24, RUST, a, .37)
        trail(b, [(x, y+10) for x, y in path], t-.058, 10, CORAL, a, .42)
        star(b, x, y, 17*a, CORAL[2], a, -.56+t)
        debris(b, t, RUST, "splash", 12, 3.14, 4.67, 21)
        debris(b, t-.1, CORAL, "flake", 7, -.52, 2.61, 19)

def flight(b, name, t):
    if name == "tress":
        # Loose lengths stream behind a snapped hair tie.
        for i in range(5):
            path = [(x, (x+74)*(.04*i-.08+.15*sin(x*.048+5*t+i*1.35)))
                    for x in range(-75, 108, 3)]
            thread(b, path, 11-1.5*i, HAIR)
        gilt(b, -56, -1, 1.39-.42*t, 32, CORAL, 1, .52)
        star(b, -69, 1, 13, BONE[2], 1, t)
    else:
        for i in (-1, 1):
            path = quad((-72, 0), (-22, i*(73+14*t)), (94, i*(8-16*t)))
            thread(b, path, 17, DEEP)
            thread(b, [(x, .61*y) for x, y in path], 11, GHOST)
            gilt(b, -39, 23*i, -1.06*i, 34, BONE, 1, .34)
        bead(b, -18, 0, 15-4*t, GHOST, 1)


CUES = {
    "shadowbo": (staff, 432, 3.15),
    "clearbo": (staff, 415, 3.15),
    "undertow": (tide, 450, 3.12),
    "drown": (tide, 468, 3.04),
    "eel": (beast, 407, 2.84),
    "tongue": (beast, 398, 2.92),
    "torch": (beast, 422, 2.82),
    "locks": (snare, 425, 2.95),
    "famished": (snare, 437, 2.55),
    "lash": (snare, 381, 3.08),
}
FLIGHTS = {"tress": 2.13, "wisp": 1.94}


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
        mask = open_center(b.sheet.width).point(lambda a: max(0, a-(255-a)*.23))
        b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), mask))
    return b.finish()


if __name__ == "__main__":
    for key, _, ms, width, frames, size in specs():
        if len(sys.argv) == 1 or key in sys.argv[1:]:
            flipbook(DEST, key, paint, ms, width, frames, size, generator="snare_effects")
