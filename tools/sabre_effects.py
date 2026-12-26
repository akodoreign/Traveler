"""Hostile sword draws, heavy blades and enchanted edges.

    python -X utf8 -E tools/sabre_effects.py [draw ...]

One normal-blend flipbook per contact. The reflected light, edge and falling
debris share a clock and a single draw. All motion is baked before play.
"""

from math import cos, sin, pi, tau
import sys

from PIL import Image, ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import crystal, flame, pressure, star
from mask_effects import gilt, leaf
from recovery_effects import bead, open_center, trail
from ring_effects import plume

DEST = EFX / "sabre"
STEEL = 0x101733, 0x507DA6, 0xD3FFFF
CRANE = 0x10244F, 0x008FD6, 0xBAFAFF
EGRET = 0x172152, 0x88BCFF, 0xFAFFFF
PLUM = 0x2D1147, 0xC43286, 0xFFD1EC
IVORY = 0x261B43, 0xD5C5BB, 0xFFFDF9
GOLD = 0x431423, 0xEF8B0B, 0xFFFAA4
RUST = 0x301029, 0xC23D08, 0xFFB643
PINE = 0x0E213B, 0x008773, 0xA5FFE0
RUBY = 0x2A0C2B, 0xDD1843, 0xFFAA63
FLAME = 0x5D091B, 0xFF5700, 0xFFF248
SEA = 0x121138, 0x0767B0, 0x42F7EB
CROW = 0x0A0B1A, 0x261744, 0x987FE1
LIME = 0x14253D, 0x468B35, 0xC7FF47
RIME = 0x19154F, 0x3D74F0, 0x93FFFF


def edge(b, t, path, w, c, speed=.245, power=1):
    """The body of the stroke is overtaken by a narrow, moving reflection."""
    if t < 0 or t >= .84:
        return
    a = power*pressure(t, -.065, .072, .35, .84)
    n = len(path)-1
    end = int(n*(.15+.85*ease((t+.022)/speed)))
    start = int(n*ease((t-.19)/.72))
    if end-start < 3:
        return
    body = path[start:end+1]
    width = w*(.47+.53*a)
    for scale, ink, alpha in ((1.22, INK, .8), (1., c[0], .99), (.78, c[1], 1), (.47, c[2], .96)):
        b.stroke(body, scale*width, ink, a*alpha, .72)
    p = ease((t+.01)/(.35+speed))
    lo, hi = max(start, int(n*(p-.27))), min(end, int(n*(p+.27)))
    b.stroke(path[lo:hi+1], .33*width, PAPER, a, .4)
    if power >= .85:
        b.highlight = body, c, a
    if t < speed and power >= .85:
        star(b, *path[end], min(13, width*.74), c[2], a, .3+t*2)


def polish(b, t):
    """A narrow steel edge remains continuous through the translucent center."""
    if not hasattr(b, "highlight"):
        return
    body, c, a = b.highlight
    shine = Brush(b.size)
    alpha = a*pressure(t, -.03, .09, .36, .69)
    shine.stroke(body, 5.7, c[0], alpha*.49)
    shine.stroke(body, 3.7, PAPER, alpha)
    # A few short flying sparks appear on either side of the actual cut.
    for j in range(9):
        u = t-.022*(j%4)
        a = pressure(u, .015, .14, .29, .67)
        theta = 2.394*j-.5+.08*sin(6*u)
        x, y = polar(29+(37+13*sin(j*4.3))*ease(u/.55), theta)
        size = (9+7*cos(4*j))*a
        if size > 1:
            shine.shard(x, y, theta, size+4, 6, c[0], a*.84)
            shine.shard(x, y, theta, size+2, 4, c[2], a)
            shine.shard(x, y, theta, size, 2, PAPER, a)
    b.sheet = Image.alpha_composite(b.sheet, shine.sheet)


def chip(b, t, angle, c, count=8, spread=1.4):
    """Cut steel sheds fast, narrow flakes with individual trajectories."""
    for i in range(count):
        u = t-.023*(i%4)
        a = pressure(u, -.01, .08, .32, .74)
        heading = angle+spread*(i*2/(count-1)-1)+.12*sin(i*7)
        speed = 52+21*cos(2.8*i)
        x, y = polar(20+speed*ease(u/.64), heading)
        y += 36*u*u
        if a > .03 and abs(y) < 103:
            gilt(b, x, y, heading+u*.56, a*(20+10*cos(i*1.57)), c, a, .218)


def wake(b, t, c, kind, count=5, lean=0.):
    """Loose cloth, petals and flight feathers fall on a slower clock."""
    for i in range(count):
        u = t-.048*(i%3)
        a = pressure(u, .01, .18, .51, .86)
        if a < .03:
            continue
        s = 1 if i%2 else -1
        theta = (i+.3)*2.17+lean
        x = s*(20+(44+16*cos(theta))*ease(u/.69))+8*sin(11*u+theta)
        y = (14+49*sin(theta))*sin(u*pi)+34*u*u+lean*x
        if abs(y) > 91:
            continue
        tilt = theta+s*(u*3.9+.62*sin(9*u))
        size = (36 if kind == plume else 24)*(1+.16*sin(theta))*min(1., 1.6*a)
        kind(b, x, y, tilt, size, c, a)


def school(b, name, t):
    """Yasurugi clears a horizontal line. Masanori draws on the rise."""
    if name == "draw":
        for s in (-1, 1):
            trail(b, quad((91, -8), (0, s*60), (-91, 8)), t-.045, 8, CRANE, .89, .32, .10)
        wake(b, t, EGRET, plume, 4, -.04)
        edge(b, t, quad((101, -7), (4, -5), (-103, 8)), 20, CRANE, .18)
        chip(b, t, pi-.11, EGRET, 7, .47)
    elif name == "heir":
        for i in range(2):
            trail(b, quad((73-i*32, 70), (33, -58-i*13), (-88, -57+i*35)), t-.04*i, 10, EGRET, .86, .27, .12)
        edge(b, t, quad((82, 67), (-11, 23), (-92, -62)), 19, STEEL, .184)
        chip(b, t, pi+.74, EGRET, 7, .84)
        wake(b, t, IVORY, leaf, 5, .33)
    elif name == "stance":
        for i in range(3):
            trail(b, arc(0, -3, 40+15*i, 83-7*i, .62*pi, 1.95*pi, -.61), t-i*.05,
                  13-i*3, CRANE, .82, .31, .10)
        edge(b, t, quad((53, -86), (42, 35), (-78, 81)), 22, EGRET)
        chip(b, t, 2.12, CRANE)
    elif name == "master":
        for i in (-1, 1):
            trail(b, quad((69*i, 58), (-26*i, -5), (-37*i, -88)), t-.03, 11, STEEL, .9, .29, .17)
        edge(b, t, quad((96, -32), (2, 33), (-97, 27)), 24, CRANE, .24)
        chip(b, t, pi, EGRET, 10, .71)
        wake(b, t, EGRET, plume, 3)
    elif name == "doji":
        trail(b, arc(0, 0, 79, 30, 1.78*pi, .02*pi, .59), t-.051, 16, PLUM, .78, .35, .11)
        edge(b, t, quad((94, 55), (-36, 16), (-66, -85)), 20, EGRET, .23)
        wake(b, t, PLUM, leaf, 8)
        chip(b, t, 3.86, IVORY, 5, .5)


def court(b, name, t):
    """The palace guards turn an attack aside. Ushimo leaves a gold wake."""
    if name == "sentry":
        for side in (-1, 1):
            trail(b, quad((71*side, -31), (41*side, 61), (0, 74)), t-.022, 16, PINE, .89, .32, .19)
        edge(b, t, quad((78, -77), (-18, -17), (-69, 83)), 22, GOLD)
        chip(b, t, 2.25, STEEL, 7, 1.05)
    elif name == "seppun":
        trail(b, arc(0, -3, 84, 64, .04*pi, -1.31*pi, .43), t-.07, 12, GOLD, .99, .34, .19)
        edge(b, t, quad((104, 33), (-17, 29), (-91, -47)), 19, IVORY, .19)
        chip(b, t, pi+.32, GOLD, 8, .78)
    else:
        for i in range(3):
            start = (70-12*i, -73+10*i)
            finish = (-79+i*13, 63+11*i)
            trail(b, quad(start, (-84, -67), finish), t-.038*i, 14-i*3, RUST, .86, .26, .12)
        edge(b, t, quad((86, -62), (18, 17), (-95, 51)), 28, GOLD, .20)
        chip(b, t, 2.57, GOLD, 9, .57)
        wake(b, t, GOLD, leaf, 4, -.15)


def foam(b, t, c):
    """A curling breaker in two depths. The bubbles coast past its crest."""
    for i in range(2):
        u = t-.044*i
        trail(b, quad((89, 17+i*17), (33, 101), (-72, 33-i*22)), u, 18-i*5, c, .94, .36, .09)
        trail(b, arc(-53, 11-i*6, 30-i*6, 32, .92*pi, 1.94*pi), u-.17, 13-i*4, c, .94, .36, .09)
    for i in range(7):
        u = t-.026*i
        a = pressure(u, .08, .27, .37, .78)
        x = -83+24*i+10*sin(7*u-i)
        y = 24-(32+9*(i%4))*sin(4*u)+67*u*u
        if a > .02 and y < 94:
            bead(b, x, y, 4+2*cos(i*2.6), IVORY, a)


def deck(b, name, t):
    """A heavy blade turns down. Spray or steel continues past the edge."""
    if name == "captain":
        foam(b, t, SEA)
        edge(b, t, quad((15, -108), (46, -3), (-35, 101)), 34, GOLD, .32)
        chip(b, t, 1.73, SEA, 9, 1.53)
    elif name == "cleave":
        for s in (-1, 1):
            trail(b, quad((0, 14), (54*s, 67), (92*s, 4)), t-.08, 17, RUST, .85, .29, .11)
        edge(b, t, quad((62, -95), (-16, 13), (-63, 93)), 35, STEEL, .317)
        chip(b, t, 1.74, GOLD, 11, 1.51)
    elif name == "axes":
        trail(b, quad((86, 62), (-18, 70), (-79, -59)), t, 19, PINE, .9, .27, .11)
        trail(b, quad((93, 32), (-22, 48), (-85, -75)), t-.03, 9, PINE, .8, .28, .11)
        edge(b, t, quad((79, -64), (5, -34), (-78, 81)), 26, RUST, .275)
        chip(b, t, pi, GOLD, 8, 1.2)
    else:
        for i in range(3):
            path = quad((68, -71-i*6), (96-i*16, 46-i*11), (-74+i*11, 79+i*9))
            trail(b, path, t-.026*i, 22-i*5, RUBY, .86, .31, .21)
        edge(b, t, quad((85, -74), (8, 28), (-93, 48)), 36, GOLD, .33)
        chip(b, t, pi-.42, RUBY, 9, .94)


def fire(b, name, t):
    if name == "ancestor":
        # Reflection by reflection, the same sword in other hands.
        for i in range(4):
            path = quad((87-17*i, -26-20*i), (7-14*i, -48+31*i), (-77-5*i, -42+38*i))
            edge(b, t-.047*i, path, 12, PINE, .3, .73)
        edge(b, t, quad((85, -58), (28, 8), (-98, 53)), 28, STEEL, .28)
        wake(b, t, PINE, leaf, 5, -.24)
    elif name == "matsu":
        # Mane streaming from the back of the sword.
        for i in range(7):
            u = t-.011*i
            path = quad((64-12*i, -77+10*i), (-21-i*6, -3+i*13), (-70-24*cos(4*i), -81+23*i))
            trail(b, path, u, 15-i, GOLD if i%2 else RUST, .98, .32, .21)
        edge(b, t, quad((61, -87), (22, 11), (-81, 82)), 33, RUBY, .284)
        chip(b, t, 2.46, GOLD, 9, 1.24)
    elif name == "furnace":
        # Keep the tongues of fire inside the two bodies' contact plane.
        # A wide halo here can appear to set the next party member alight.
        for i in range(5):
            u = t-.024*abs(2-i)
            a = pressure(u, -.03, .20, .46, .83)
            x, y = 28-16*i, 45+6*cos(i*2)
            crest = (77+20*sin(i*2.4))*ease((u+.08)/.45)
            path = []
            for j in range(36):
                f = j/35
                path.append((x+f*(11*sin(7*f-9*u+i)-5), y-crest*f))
            flame(b, path[int(34*ease((u-.38)/.47)):], a*(21+5*cos(i)), a)
        edge(b, t, quad((88, -62), (34, 61), (-102, 35)), 24, FLAME, .275)
        chip(b, t, -2.22, GOLD, 9, .8)
    else:
        # The blade leaves an angled row of crystalline facets.
        for i in range(8):
            u = t-.025*(i%4)
            a = pressure(u, .008, .21, .39, .863)
            theta = -.41+i*.82
            x, y = polar(15+48*ease(u/.68), theta)
            height = a*(35+11*cos(i*3.84))
            if height > 1:
                crystal(b, x, y, theta+pi*.5+.27*sin(4*u), height, .25*height, (*RIME, PAPER), a)
        edge(b, t, quad((90, 59), (-10, -12), (-93, -55)), 21, RIME)
        chip(b, t, 3.8, IVORY, 6, .84)


def wing(b, name, t):
    if name == "pinion":
        for i in range(2):
            trail(b, quad((55, -78+24*i), (2, 48), (-94, -44+i*27)), t-.035*i, 18, CROW, .95, .25, .15)
        edge(b, t, quad((96, -44), (24, 34), (-89, 45)), 24, PLUM, .196)
        wake(b, t, CROW, plume, 6, -.21)
    elif name == "current":
        foam(b, t, PINE)
        edge(b, t, quad((87, 72), (-43, 33), (-61, -82)), 28, SEA, .278)
        wake(b, t, CROW, plume, 5, .18)
    elif name == "serpent":
        path = [(96-192*i/48, 36*sin(i*pi/24)-10*cos(i*pi/48)) for i in range(49)]
        trail(b, path, t-.05, 21, LIME, .99, .33, .18)
        edge(b, t, quad((88, -39), (9, -16), (-91, 61)), 23, CROW, .24)
        for i in range(7):
            u = t-.031*i
            a = pressure(u, -.06, .16, .32, .69)
            x = (1 if i%2 else -1)*(17+54*ease(u/.55)+10*sin(4*i))
            y = 23-84*sin(4.1*u+i*.13)+63*u*u
            if a > .04 and y < 90:
                bead(b, x, y, (9+3*sin(i))*a, LIME, a)
    else:
        # Hammered brass, a square hole and an edge that turns in the light.
        for i in range(3):
            u = t-i*.043
            a = pressure(u, -.013, .13, .47, .81)
            x = (1 if i == 0 else -1)*(15+(47+9*i)*ease(u/.63))
            y = -sin(4*u)*(44+24*i) + 55*u*u if i != 1 else 6+67*ease(u/.65)
            if a > .01:
                angle = i+u*3
                w = 14*(.14+.86*abs(cos(i+u*9)))
                for size, color in ((1.19, INK), (1, GOLD[1]), (.79, GOLD[2]), (.44, GOLD[0])):
                    if size == .44:
                        points = arc(x, y, w*size, 13*size, 0, tau, angle, 5)
                    else:
                        points = arc(x, y, w*size, 13*size, 0, tau, angle)
                    b.paint(points, color, a)
        edge(b, t, quad((105, 19), (9, -2), (-103, -28)), 17, STEEL, .184)
        chip(b, t, 3.32, GOLD, 6, .37)


CUES = {
    "draw": (school, 337, 3.24),
    "stance": (school, 414, 3.05),
    "heir": (school, 354, 3.24),
    "master": (school, 394, 3.12),
    "ushimo": (court, 379, 3.17),
    "sentry": (court, 397, 3.0),
    "seppun": (court, 363, 3.16),
    "doji": (school, 419, 3.07),
    "captain": (deck, 457, 3.12),
    "cleave": (deck, 446, 3.18),
    "axes": (deck, 423, 3.0),
    "dai": (deck, 470, 3.14),
    "ancestor": (fire, 459, 3.1),
    "matsu": (fire, 420, 3.11),
    "furnace": (fire, 486, 3.17),
    "frozen": (fire, 453, 3.12),
    "pinion": (wing, 415, 3.19),
    "current": (wing, 469, 3.11),
    "serpent": (wing, 418, 3.12),
    "coin": (wing, 385, 3.15),
}


def specs():
    for key, (draw, ms, width) in CUES.items():
        yield key, draw, ms, width, 14, 128


def paint(name, t, size):
    b = Brush(size)
    if t < .95:
        CUES[name][0](b, name, t)
        # Leave the figure legible through the crossing point.
        mask = open_center(b.sheet.width)
        depth = .27 if name in ("cleave", "matsu", "furnace", "ancestor") else .13
        mask = mask.point(lambda a: max(0, a-(255-a)*depth))
        b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), mask))
        polish(b, t)
    return b.finish()


if __name__ == "__main__":
    for key, _, ms, width, frames, size in specs():
        if len(sys.argv) == 1 or key in sys.argv[1:]:
            flipbook(DEST, key, paint, ms, width, frames, size, generator="sabre_effects")
