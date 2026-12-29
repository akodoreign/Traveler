"""Hostile sorcery, from flying wards to the moment a leech bites.

    python -X utf8 -E tools/bane_effects.py [forget ofuda_cast ...]

The short flights use the same tangent and speed convention as spell flights.
Each contact has one transparent tail cell and clears before the status cue.
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import flame, pressure, ribbon, star
from kata_effects import spray, sweep
from mask_effects import gilt, leaf, thread
from recovery_effects import bead, open_center, paper, trail
from wild_effects import droplet, facet, point

DEST = EFX / "bane"
BONE = 0x361833, 0xEDA968, 0xFFFAE0
BLOOD = 0x2C0826, 0xD70D31, 0xFFB062
CRIMSON = 0x220B3F, 0xAE1056, 0xFFA7C8
GILT = 0x3E142D, 0xF3850D, 0xFFF695
SEA = 0x191338, 0x087C9F, 0x91FFF4
RIME = 0x1F1241, 0x6271C6, 0xDEFDFF
SPIRIT = 0x0E1A46, 0x04A4A8, 0xD4FFB0
PITCH = 0x090C23, 0x34326B, 0x83E2FF
VOID = 0x18082F, 0x6928BB, 0xF1ABFF
MOON = 0x240D3E, 0x9779BD, 0xFFFFF2
SOUR = 0x2E1328, 0xA9940A, 0xFCFF6F
RICE = 0x21113B, 0xD5BCAC, 0xFFFFFF
POPPY = 0x2D0A37, 0xF30430, 0xFFAD4A


def fade(t):
    return pressure(t, -.07, .14, .46, .87)


def iris(b, x, y, r, c, a, t):
    """A many-lobed flower opens like a paper fan."""
    for j in range(5):
        theta = j*tau/5-.62*t
        p = point(x, y, theta)
        for k, tint in [(1.11, INK), (1., c[1])]:
            line = arc(*p(.57*r, 0), .49*k*r, .45*k*r, -pi, pi, theta+.26, n=18)
            b.paint(line, tint, a)
        b.stroke(quad(p(.75*r, -.34*r), p(1.18*r, 0), p(.9*r, .31*r)), .14*r, c[2], a)
        b.shard(*p(.41*r, 0), theta, r*.48, r*.21, c[0], a)
    bead(b, x, y, r*.31, PITCH, a)
    for j in range(6):
        dx, dy = polar(.28*r, j*tau/6+.34*t)
        b.shard(x+dx, y+dy, t, r*.17, r*.12, GILT[2], a)


def soul(b, x, y, r, turn, t, c, a):
    """Wisp with a separate wick and a curling tip."""
    p = point(x, y, turn)
    for s in [-1, 1]:
        line = quad(p(0, .38*r), p(s*1.15*r, -.6*r), p(r*.59*sin(t*6+s), -1.86*r))
        ribbon(b, line, .64*r, *c, a)
    bead(b, x, y, r*.67, c, a)
    star(b, x-.1*r, y-.12*r, r*.43, c[2], a, .3*t)


def script(b, name, t):
    """The name is cut from its cord. The librarian locks both shelves."""
    ward = name == "shelf"
    a, u = fade(t), ease(t/.3)
    for s in (-1, 1):
        h = 1 if ward else s
        x = s*(74-27*u+15*ease((t-.45)/.42))
        y = 0 if ward else 34*s-32*s*u
        tip = (x, y-27)
        ctrl = (82*s, -78+22*t)
        thread(b, quad(tip, ctrl, (s*34*t, 55*s*t-23)), 11, BLOOD, a)
        trail(b, quad((s*81, -37), (s*118, 56), (-41*s, 54)), t-.03*h, 10, GILT)
        if ward:
            for j in (-1, 1):
                paper(b, x+11*j*s, y+7, j*.36*s, 37, MOON, a)
            thread(b, quad((x-3, y+16), (s*104, -52), (s*56, -71)), 13, GILT, a)
        tilt = .12*s*(1-u) if ward else s*(.7-1.13*t)
        paper(b, x, y, tilt, 60 if ward else 71, BONE, a, ward)
        if ward:
            for j in (-1, 1):
                bead(b, x, y+j*25, 7, BLOOD, a)
        else:
            p = point(x, y, tilt)
            for j in range(3):
                departure = ease((t-.14-j*.064)/.51)
                q, v = p(departure*s*(36+8*j), -15+j*12-42*departure)
                gilt(b, q, v, tilt-.24+1.83*departure, 21-6*departure, PITCH, a, .34)
            thread(b, quad(p(-16, 14), p(4, -12), p(21, -7)), 9, BLOOD, a)
    if not ward:
        sweep(b, quad((92, -51), (-12, 13), (-89, 28)), t-.1, SEA, 13)
    else:
        sweep(b, arc(0, 0, 81, 66, .1, 3.4, -.1), t, GILT, 13)


def fabric(b, name, t):
    cloth = name == "veil"
    c = CRIMSON if cloth else RICE
    a = fade(t)
    if cloth:
        # The folded leading edge flips up as the second half draws tight.
        lift = 34*ease(t/.43)
        for j in (1, 0):
            line = quad((96, 28-lift-j*23), (-88, -78+lift*2), (-96, 31-lift*1.7+j*33))
            trail(b, line, t-j*.076, 23-j*13, MOON if j else c, .97, .24, .34)
        for s in (-1, 1):
            trail(b, quad((-69, -15), (-86, 46*s), (-34, 77*s)), t-.12, 12, BONE)
            leaf(b, -62, 27*s, 1.21*s+2*t, 45-10*t, c, a)
    else:
        for j in range(6):
            u = t-.03*(j%4)
            theta = j*tau/6+1.42*ease(u/.72)
            x, y = polar(70-20*ease(u/.28)+34*ease((u-.32)/.44), theta)
            p = point(x, y, theta+2*u)
            facet(b, [p(-26, 13), p(-10, -22), p(21, -18), p(23, 8)], c, fade(u))
            facet(b, [p(-26, 13), p(-2, -5), p(9, 11)], SEA, fade(u))
            gilt(b, *p(7, -8), theta+2*u, 15, BLOOD, fade(u), .42)
        for s in (-1, 1):
            sweep(b, quad((76, 66*s), (25, -27*s), (-81, -72*s)), t-.06*(s+1), c, 16)
    spray(b, t, c, 3.1, 6, 1.42)


def voice(b, name, t):
    """Ripples roll through in different planes. Cold rain falls out of grief."""
    wet = name == "wail"
    c = SEA if wet else GILT
    for j in range(3):
        u = t-.091*j
        a = pressure(u, -.08, .092, .34, .76)
        x = 56+11*j-121*ease(u/.7)
        h = 30+51*ease(u/.4)
        path = quad((x+24, -h), (x-51, 5), (x+17, h))
        thread(b, path, 13-j*2, c if j != 1 else RIME, a)
        for s in (-1, 1):
            if wet:
                y = 77*ease((u-.17)/.5)
                droplet(b, x-j*6, 28*s+y*.76, 8+j, -pi/2+.33*s, RIME, a)
                trail(b, quad((x+15, h*s), (85, s*93), (93, s*12)), u, 10, RIME)
            else:
                p = point(x, s*(h-13), .39*s)
                facet(b, [p(-28, -3*s), p(13, 16*s), p(2, 0), p(21, -15*s)], c, a)
    if not wet:
        spray(b, t, BONE, pi, 9, 2.1)


def garden(b, name, t):
    flower = name == "poppy"
    c = POPPY if flower else SPIRIT
    for side in (-1, 1):
        sweep(b, quad((75*side, 52), (99*side, -39), (-33*side, -68)), t, c, 13)
    for j in range(3):
        u = t-.067*j
        a = fade(u)
        theta = -2.81+1.63*j+(1.35 if flower else 3.81)*ease(u/.93)
        x, y = polar(59+8*sin(u*6+j), theta)
        if flower:
            iris(b, x, .87*y, (27+5*j)*(.43+.57*ease(u/.32)), POPPY, a, u)
        else:
            trail(b, arc(0, 0, 63, 63, theta-1.72, theta), u, 14, SEA)
            soul(b, x, y*.92, 23, theta, u, SPIRIT, a)
    for j in range(13):
        u = t-.029*(j%5)
        x, y = polar(32+59*ease(u/.61), j*2.61+u)
        a = pressure(u, .02, .29, .43, .82)
        if flower:
            bead(b, x, y+13*u, 5+j%4, GILT, a)
        else:
            star(b, x, y, 7+j%6, SPIRIT[2], a, u*3)


def ink(b, name, t):
    """Brush splits into bristles, a spout or the ridge of a swimming fish."""
    fish = name == "living"
    spill = name == "splash"
    c = SEA if fish else PITCH if spill else BLOOD
    for j in range(3):
        u = t-j*.058
        if spill:
            line = quad((59, 42), (57-61*j, -101), (-88, 53-j*37))
        elif fish:
            line = arc(2, 0, 75-j*9, 64-j*6, 1.9+j*.2, 7.24-j*.16, -.43, n=98)
        else:
            line = quad((79-j*13, -70-j*4), (27, 40), (-90, 31+j*18))
        trail(b, line, u, 27-j*8, c if j!=1 else MOON, 1, .35, .29)
    for j in range(11):
        u = t-.015*j
        a = pressure(u, -.03, .14, .45, .79)
        if fish:
            theta = 1.96+4.92*ease(u/.59)+.05*j
            x, y = polar(73+7*sin(j*2), theta)
            leaf(b, x, y*.91, theta+pi/2, 38-j, GILT if j==0 else SEA, a)
            if j==0:
                bead(b, x, y*.91, 9, PITCH, a)
        else:
            angle = 1.51+.44*j if spill else 2.1+.28*j
            x, y = polar(38+55*ease(u/.49), angle)
            y += 35*ease((u-.32)/.55)
            droplet(b, x, y*.79, 6+j%5, angle+pi, c, a)
            if j%3==1:
                thread(b, quad((x, y*.79), (x-12, y*.47), (.4*x, y*.13)), 10, c, a)
    if not fish:
        sweep(b, arc(-4, 0, 86, 62, 2.5, 5.98), t-.076, RIME if spill else CRIMSON, 16)


def bolt(b, name, t):
    cost = name == "sacrifice"
    c = CRIMSON if cost else BLOOD
    a = fade(t)
    p = point(27-46*ease(t/.31), -3, -.46 if cost else .27)
    for s in (-1, 1):
        if cost:
            trail(b, arc(0, 0, 78, 73, .34, 3.33, 0 if s<0 else pi), t, 18, c)
            for j in range(3):
                theta = j*.64+1.97*t+(pi if s>0 else 0)
                x, y = polar(59+21*ease((t-.45)/.5), theta)
                gilt(b, x, y, theta+1.08, 38, GILT, a, .51)
        else:
            sweep(b, quad(p(66, s*31), p(-16, s*69), p(-78, s*17)), t, c, 15)
        facet(b, [p(-77, 0), p(35, s*27), p(16, s*8), p(66, 0)], c, a)
        thread(b, quad(p(-65, 0), p(-7, s*13), p(49, s*17)), 6, GILT, a)
    star(b, *p(-51, 0), 24, c[2], a, t)
    spray(b, t, c, 3.1, 9, 1.81)


def breath(b, name, t):
    """A closing throat, a ragged coil of wool and yellow exhaled spirals."""
    fog, wool = name == "vapour", name == "choke"
    c = SOUR if fog else RICE if wool else VOID
    for j in range(4 if wool else 3):
        u = t-.046*j
        k = ease(u/.34)
        a = fade(u)
        tilt = (-.46 if j%2 else .46)*(1 if wool else .6)
        rx = 86-36*k+34*ease((u-.39)/.45)
        y = 23*j-27
        theta = 1.94*j+.82*u
        sweep(b, arc(0, y, rx, 39-14*k, theta, theta+5.6, tilt, n=78), u, c, 11 if wool else 17)
        for s in (-1, 1):
            x = s*(rx-5)
            if wool:
                thread(b, quad((x, y), (x-43*s, y+56*s), (x-6*s, y-12*s)), 7, MOON, a)
                if j==2:
                    for i in (-1, 1):
                        thread(b, arc(x, 0, 24, 13, 0, tau, i*.61), 9, c, a)
            elif fog:
                dx = 13*sin(8*u+j)
                thread(b, arc(x*.83, y, 26+dx*.5, 18, theta, theta+4.81), 11, c, a)
                bead(b, x*.83, y, 9, SOUR, a)
            else:
                gilt(b, x, y, 2.69*s+u, 37, CRIMSON, a, .53)
    if not wool:
        spray(b, t, c, 2.71, 11, 4.95)


def touch(b, name, t):
    """Jointed fingers close from two sides. The stolen face splits with them."""
    masks = name == "mask"
    heat = name == "fever"
    c = BLOOD if heat else VOID if masks else RIME
    a = fade(t)
    for s in [-1, 1]:
        u = t-.033*(s+1)
        curl = ease((u-.05)/.39)
        x = 79-26*ease(u/.32)+15*ease((u-.44)/.43)
        if heat:
            for j in range(3):
                theta = j*.91+t+(pi if s==1 else 0)
                xx, yy = polar(53+12*j, theta)
                p = point(xx, yy-12*t*t, .41*cos(2*j+5*t))
                flame(b, quad(p(0, 20), p(17, -3), p(-8, -30)), 25, a)
                bead(b, *p(.6, 12), 8, BLOOD, a)
            trail(b, quad((s*x, 68), (s*29, -14), (s*73, -91)), u, 19, GILT)
            continue
        y = 19*s+32-38*curl
        def p(v, w):
            return s*(x+v), y+w
        facet(b, [p(26, 8), p(-5, 27), p(-17, -12), p(4, -28), p(19, -21)], c, a)
        for j in range(4):
            v = 4+j*9
            line = quad(p(13, 15-v), p(-v-11, 23-v*2), p(-46+26*curl, 6-v+21*curl))
            thread(b, line, 11-j*.66, MOON if masks else SEA, a)
            gilt(b, *line[-1], s*.96, 12, BONE, a, .38)
        if masks:
            xx = s*(53+17*ease((t-.38)/.49))
            yy = -18*s-9
            shard_mask(b, xx, yy, s, .78, a)
            sweep(b, quad((s*96, 67), (s*111, -33), (s*9, -73)), t, CRIMSON, 12)
        else:
            sweep(b, quad((x*s, 47), (93*s, 12), (16*s, -83)), t, SEA, 15)
    if heat:
        spray(b, t, GILT, -pi/2, 12, 2.8)


def shard_mask(b, x, y, s, k, a):
    def at(u, v):
        return x+s*k*u, y+k*v
    facet(b, [at(-14, -48), at(16, -38), at(27, -5), at(15, 31),
              at(-14, 43), at(-6, 19), at(-17, 2), at(-9, -11)], RICE, a)
    b.stroke(quad(at(-9, -5), at(9, 0), at(22, -15)), 9*k, INK, a)
    b.stroke(quad(at(-11, 18), at(1, 26), at(12, 18)), 7*k, BLOOD[1], a)
    b.stroke(quad(at(-11, -17), at(9, -30), at(20, -21)), 7*k, INK, a)


def drain(b, name, t):
    """Thirst is shown at contact. Only the actual resource callback says it worked."""
    void, box = name == "eclipse", name == "box"
    eater = name == "eater"
    c = VOID if void else SEA if box else CRIMSON if eater else BLOOD
    a = fade(t)
    for j in (0, 1):
        u = t-.06*j
        theta = pi*j+.15+2.3*u
        r = 88-43*ease(u/.47)+18*ease((u-.44)/.42)
        s = 1-2*j
        line = arc(0, 0, r, r*.89, theta, theta+2.61)
        trail(b, line, u, 25 if void else 19, c, 1., .28, .36)
        if void:
            thread(b, arc(0, 0, r+6, .89*r+6, theta, theta+2.18), 7, GILT, a)
            for i in range(4):
                x, y = polar(r+7+i*3, theta+.37*i)
                gilt(b, x, y, theta+.37*i, 28, MOON, a, .58)
        elif box:
            x = 53*s
            soul(b, x, -54+78*ease(u/.52), 24, .52*s, u, SPIRIT, a)
        elif eater:
            thread(b, arc(0, 0, r+3, r+3, theta-.41, theta+2.42), 11, CRIMSON, a)
            for i in range(4):
                x, y = polar(r, theta+.59*i)
                p = point(x, y, theta+.59*i)
                path = quad(p(7, -11), p(-27, -9), p(-26+9*(i%2), 16))
                ribbon(b, path, 13, *CRIMSON, a)
                b.stroke(path, 5, BONE[2], a)
                gilt(b, x, y, theta+.59*i, 19, BLOOD, a, .53)
        else:
            for i in range(8):
                x, y = polar(r, theta+1.83-.25*i)
                bead(b, x, y, 15-i, BLOOD if i else BONE, a)
                if i==0:
                    bead(b, x, y, 10, PITCH, a)
    if box:
        lid = 24*sin(pi*ease(t/.76))
        for y in (52, 52-lid):
            facet(b, [(-36, y-14), (36, y-14), (42, y+11), (-40, y+10)], BONE, a)
            thread(b, quad((-37, y), (3, y+9), (39, y)), 17, PITCH, a)
            gilt(b, 0, y, pi*.5, 22, GILT, a, .62)
    else:
        for i in range(7):
            x, y = polar(92-47*ease(t), tau*i/7-2.83*t)
            star(b, x, y, 12, c[2], a, i-t*2)


CONTACTS = {
    "forget": (script, 426), "breath": (breath, 439), "veil": (fabric, 381),
    "shriek": (voice, 374), "wail": (voice, 444), "poppy": (garden, 447),
    "lure": (garden, 460), "bloodink": (ink, 412), "paper": (fabric, 382),
    "splash": (ink, 414), "shelf": (script, 440), "bolt": (bolt, 367),
    "eater": (drain, 425), "dread": (touch, 443), "sacrifice": (bolt, 403),
    "fever": (touch, 420), "eclipse": (drain, 454), "living": (ink, 449),
    "leech": (drain, 431), "vapour": (breath, 449), "choke": (breath, 419),
    "box": (drain, 466), "mask": (touch, 445),
}

FLIGHTS = {
    "ofuda": BONE, "smoke": MOON, "sound": GILT, "water": SEA, "pollen": POPPY,
    "ember": SPIRIT, "scarlet": BLOOD, "ink": PITCH, "crimson": CRIMSON,
    "void": VOID, "poison": SOUR, "face": RICE,
}


def flight(b, name, t):
    """The left point is the leading edge. The engine rotates to the trajectory."""
    c = FLIGHTS[name]
    a = pressure(t, -.29, .09, .73, .97)
    for s in [-1, 1]:
        thread(b, quad((-54, 0), (18, s*(43+26*sin(t*5))), (107, s*12)), 12, c, a)
        thread(b, quad((-40, 0), (55, s*9), (113, -s*12)), 8, c, a)
    if name == "ofuda":
        for i in [-1, 1]:
            paper(b, -21-23*i, 7*i, 1.2*i+t, 81, BONE, a)
    elif name == "face":
        for s in [-1, 1]:
            shard_mask(b, -33+21*s, s*11, s, .84, a)
    elif name == "pollen":
        iris(b, -35, 0, 43, POPPY, a, t)
        for i in range(5):
            bead(b, 13+15*i, sin(6*t+i)*25, 8, GILT, a)
    elif name in ("scarlet", "crimson"):
        for s in [-1, 1]:
            facet(b, [(-94, 0), (22, 32*s), (6, 8*s), (73, 0)], c, a)
            if name == "crimson":
                gilt(b, -3, 37*s, s*.4, 81, VOID, a, .23)
        star(b, -64, 0, 23, c[2], a, t*2)
    elif name == "sound":
        for j in range(3):
            x = -68+39*j
            v = 53-11*j
            thread(b, quad((x+24, -v), (x-39, 0), (x+24, v)), 17, c, a)
    elif name == "ember":
        soul(b, -41, 0, 52, 1.57, t, c, a)
    elif name in ("water", "ink"):
        for i in range(3):
            droplet(b, -43+i*27, 25*i-27, 18, 0, c, a)
    else:
        for j in range(3):
            theta = t*3+j
            x, y = -51+29*j, 14*cos(theta)
            bead(b, x, y, 16, c, a)
            thread(b, arc(x, y, 34, 33, theta, theta+4.6), 15, c, a)


def specs():
    for key, (_, ms) in CONTACTS.items():
        yield key, ms, 2.64, 14, 128
    for name in FLIGHTS:
        yield name+"_cast", 495, 2.33, 8, 96


def paint(key, t, size):
    b = Brush(size)
    if key.endswith("_cast"):
        flight(b, key[:-5], t)
    elif t < .95:
        CONTACTS[key][0](b, key, t)
        b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), open_center(b.sheet.width)))
    return b.finish()


if __name__ == "__main__":
    for key, ms, width, frames, size in specs():
        if len(sys.argv)==1 or key in sys.argv[1:]:
            flipbook(DEST, key, paint, ms, width, frames, size, generator="bane_effects")
