"""Arrows, rockfalls and spirits for Traveler's formations.

python -X utf8 -E tools/volley_effects.py [archer faces scouting_flight ...]
One animated tile per contact. In a four-target burst each figure keeps a
clear space through its centre and the original event times remain in charge.
"""
from math import cos, pi, sin
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, arc, ease, flipbook, polar, quad
from kami_effects import crystal, embers, flame, fragments, ground, pressure, star
from mask_effects import GOLD, TAU, gilt, leaf, rock, thread
from recovery_effects import FIRE, GHOST, IRON, JADE, RED, SKY, SOIL, WATER, glints, open_center, ripple
from element_effects import JADE as GEM
from ring_effects import BRONZE, MIST, NIGHT, plume, spin
from kata_effects import AIR, AMBER, BOLT, CROW, TEAL, spray, sweep

DEST = EFX / "volley"
SHAFTS = {
    "archer": GOLD, "scouting": JADE, "cliff": AMBER, "river": TEAL,
    "centipede": RED, "horse": SKY, "outrider": FIRE, "legion": CROW,
}
SLIDES = ("collapse", "gonta", "boulders", "stones")
WINDS = ("double", "silence", "memory", "crater", "thunder", "smoke")
GEMS = ("jadebolt", "prayer", "dust")
SPIRITS = ("roll", "faces", "faces2", "faces3", "faces4", "faces5")
FLIGHTS = ("jadebolt", "archer", "gonta", "scouting", "double", "prayer", "centipede",
           "horse", "outrider", "memory", "dust", "crater", "thunder")
FEET = set(SLIDES) | {"archer", "cliff", "scouting"}
FAST = {"double", "legion", "horse", "outrider", "centipede", "cliff"}
BUFF = 0x361A27, 0xB96035, 0xFFF3AC
SALT = 0x0D2537, 0x6989A7, 0xF1FFFF
GOLDEN = 0x743512, 0xF4B433, 0xFFF3A6


def specs():
    for group, draw in [(SHAFTS, shafts), (SLIDES, slide), (WINDS, wind),
                        (GEMS, gem), (SPIRITS, apparition)]:
        for name in group:
            width = 2.81 if name in SHAFTS else 2.55 if name in SPIRITS else 2.68
            ms = 450 if name in FAST else 610 if name in SPIRITS else 548
            yield name, draw, ms, width, 14, 120
    for name in FLIGHTS:
        yield name+"_flight", projectile, 530, 2.46 if name in SHAFTS else 2.20, 12, 96


def paint(name, t, size):
    b = Brush(size)
    # A travelling sprite remains lit until the engine removes it on contact.
    if t < .95 or name.endswith("_flight"):
        draw = next(row[1] for row in specs() if row[0] == name)
        draw(b, name.removesuffix("_flight"), t)
        if draw != projectile:
            b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), open_center(b.sheet.width)))
    return b.finish()


def shaft(b, tip, angle, length, c, a, yari=False):
    """A lacquer shaft with split fletching or a broad bound spear blade."""
    def pt(x, y=0):
        return tip[0]-x*cos(angle)+y*sin(angle), tip[1]-x*sin(angle)-y*cos(angle)
    if a < .02:
        return
    end = 33 if yari else 22
    line = [pt(x) for x in (8, end, length*.73, length)]
    b.stroke(line, 10, INK, a*.84, .08)
    b.stroke(line, 6, c[1], a, .08)
    b.stroke(line, 2, c[2], a, .09)
    width = .57 if yari else .81
    p, q = pt(0), pt(end)
    left, right = pt(.90*end, end*width*.5), pt(.90*end, -end*width*.5)
    b.paint([p, left, q, right], INK, a)
    b.paint([pt(2), pt(.82*end, end*width*.33), q], c[1], a)
    b.paint([pt(2), pt(.82*end, -end*width*.33), q], c[2], a)
    b.shard(*pt(end), angle+pi/2, 15, 7, GOLD[1], a, GOLD[2])
    for s in (-1, 1):
        if yari:
            thread(b, quad(pt(33), pt(51, 25*s), pt(75, s*12)), 8, RED, a)
        else:
            tail = [pt(length-31, s), pt(length-18, 12*s), pt(length, 12*s), pt(length-8, 0)]
            b.paint(tail, c[0], a)
            b.paint([tail[0], pt(length-16, 8*s), pt(length-3, 7*s)], c[2], a)


def shafts(b, name, t):
    c = SHAFTS[name]
    a = pressure(t, -.04, .14, .43, .88)
    if name in ("archer", "scouting", "cliff"):
        # Alternating shafts anchor in the dirt on opposite sides of the feet.
        for j in range(3):
            u = t-j*.063
            v = pressure(u, 0, .08, .43, .76)
            p = ease(u/.24)
            x = (-75, -29, 35)[j]+(1-p)*(26-7*j)
            y = 39+16*(j%2)-(1-p)*26
            w = 1.79+.15*j if name == "cliff" else 2.02+.12*j
            shaft(b, (x, y), w+.03*sin(43*u)*v, 120 if j == 0 else 104-j*8, c, v)
            star(b, x, y, 16*v, c[2], pressure(u, .08, .21, .29, .47), w)
            if name == "scouting":
                crystal(b, x, y, w-1.57, 34*v, 9*v, GEM, v)
            if name == "cliff":
                rock(b, x-13, y-39*p, -t+.52*j, 22*v, SOIL, v)
        ground(b, t, *c, floor=49, radius=92)
        fragments(b, t, 529, c, 12, (0, 43), .63, .92)
        return
    if name == "legion":
        # Weapons materialise in successive ranks below the damage numbers.
        for j in range(4):
            u = t-.055*j
            x, y = -59+94*(1-ease(u/.35)), -52+j*34
            v = pressure(u, .01, .11, .41, .76)
            w = pi+.09*(j-1.5)
            shaft(b, (x, y), w, 85+45*ease(u/.31), c if j%2 else SALT, v, True)
        spray(b, t, GOLD, pi, 7, .92)
        return
    for j in range(3):
        u = t-.062*j
        v = pressure(u, -.02, .11, .41, .78)
        x, y = -79+121*(1-ease(u/.45)), (j-1)*39
        w = pi+(-.24 if name == "horse" else .11)
        if name == "centipede":
            w = pi+(j-1)*.42
            y = (1-j)*46
        if name == "river":
            y += 12*sin(u*TAU+j)
        shaft(b, (x, y), w, 67+77*ease(u/.39), c, v)
        gilt(b, x-11, y, w, 19*v, c, v)
    if name == "river":
        ripple(b, t, WATER, 42, 89)
        sweep(b, quad((87, -17), (-8, 64), (-96, 11)), t, AIR, 11)
    elif name == "horse":
        sweep(b, arc(-5, 0, 74, 79, .3, -2.8, -.27), t, GOLDEN, 12)
        fragments(b, t, 510, SKY, 12, (0, 43), .82, .90)
    elif name == "outrider":
        embers(b, t, 55, 9)
        for s in (-1, 1):
            flame(b, quad((71, 54*s), (-15, 91*s), (-86, 33*s)), 14*a, a)
    else:
        for j in range(4):
            x = -8+22*j-32*t
            gilt(b, x, -68+11*j, -.39, 26*a, GOLDEN, a, .54)
        spray(b, t, RED, pi, 6, 1.34)


def slide(b, name, t):
    a, p = pressure(t, -.05, .14, .52, .90), ease(t/.55)
    c = BRONZE
    if name == "stones":
        for j in range(10):
            u = t-.034*j
            q = ease(u/.39)
            x, y = 74-(96+54*sin(j*3.9))*q, 24-j*4-49*sin(pi*q+j*.24)
            rock(b, x, y, u*6+j, (18+10*(j%2))*pressure(u, -.04, .13, .32, .68), SOIL, a)
        fragments(b, t, 54, BUFF, 10, (0, 34), .7)
        ground(b, t, *BUFF, 44)
        return
    for i in range(6):
        j = (i+1)//2
        s = (-1)**i
        u = t-.035*(i%3)
        v = pressure(u, -.03, .14, .52, .85)
        if name == "boulders":
            x = (i-2.5)*32
            y = -85+130*ease(u/.32)-31*sin(pi*ease((u-.33)/.38))
            if u < .32:
                thread(b, quad((x+11, max(y-55, -99)), (x+9, y-24), (x, y)), 9, BUFF, v)
            rock(b, x, y, 3*t+j, (31+i*4)*v, SOIL, v)
        else:
            x = (32+18*j)*s
            y = 49-17*(i%2)
            h = (41+19*j)*ease(u/.38)
            if name == "collapse":
                x *= .76+.25*p
                rock(b, x, y-h+16, s*.5+t, 45*v, SOIL, v)
                gilt(b, x-8, y-h+14, -.56, 27*v, GOLD, v, .55)
                sweep(b, quad((13*s, 31), (x*.65, 12), (x, 47-h)), u, BUFF, 8)
            else:
                crystal(b, x*.94, y, -.23*s, h, 23*v, c, v)
                rock(b, x-12*s, y-h-54*sin(pi*p)*.6, u+1.15*j, 23*v, BUFF, v)
    ground(b, t, *SOIL, 52)
    fragments(b, t, 84+len(name), BUFF, 19, (0, 38), 1.12, .95)


def wind(b, name, t):
    a, p = pressure(t, -.06, .14, .46, .85), ease(t/.65)
    if name == "thunder":
        for s in (-1, 1):
            pts = [(69*s, -88), (26*s, -33), (47*s, -36),
                   (14*s, 5), (48*s, -9), (36*s, 47), (79*s, 22)]
            thread(b, [(x*(.8+.2*p), y) for x, y in pts], 20*a, BOLT, a)
            star(b, 37*s, -31, 20*a, GOLD[2], a, .61)
        spin(b, t, GOLD, 40+61*p, 14, 2, -.1, .4, 10)
        return
    if name in ("memory", "double"):
        for j, s in enumerate((-1, 1)):
            if name == "double":
                sweep(b, quad((98, -27*s), (55, 103*s), (-104, 21*s)), t-.045*j, AIR, 22)
                sweep(b, quad((91, 4), (52, 143*s), (-82, 31*s)), t-.065*j, SALT, 7)
            else:
                sweep(b, arc(29*s, -14*s, 64, 68, t+1.18, 6.72+t, -.39*s), t-j*.09, TEAL, 18)
                for i in range(3):
                    x, y = polar(52+17*i, j*pi+t*3+i*.72)
                    leaf(b, x, y, 5*t+i, 36*a, AIR, a)
        if name == "double":
            spray(b, t, AIR, pi, 9, .97)
        else:
            glints(b, t, GOLD)
        return
    if name == "crater":
        for j in range(4):
            w = 2.4*t+j*.87
            y = 49-j*26-16*p
            sweep(b, arc(0, y, 62+j*12, 22, w, w+4.6, -.18), t-.023*j,
                  MIST if j%2 else SALT, 16)
        fragments(b, t, 53, SOIL, 13, (0, 27), 1.24, .91)
        embers(b, t, 326, 12)
        return
    if name == "silence":
        for i in range(3):
            s = -1 if i == 1 else 1
            sweep(b, quad((s*99, i*26-43), (0, -42+i*50), (-s*88, -31+i*29)),
                  t-.04*i, SKY if s < 0 else MIST, 19)
        spin(b, t, CROW, 42+58*p, 0, 2, -.4, .72, 13)
    else:
        for s in (-1, 1):
            for j in range(4):
                x, y = s*(48+j*13), 48-16*j-65*p
                plume(b, x, y, -1.61+.36*s, 44*a, NIGHT if j%2 else SALT, a)
            sweep(b, quad((11*s, 64), (60*s, 23), (88*s, -64)), t, CROW, 19)
        fragments(b, t, 71, SALT, 14, (0, 44), 1.21, .83)


def gem(b, name, t):
    a, p = pressure(t, -.06, .14, .53, .84), ease(t/.56)
    if name == "jadebolt":
        for j in range(7):
            w = (j-3)*.71+pi
            x, y = polar(37+11*p, w)
            crystal(b, x, y, w+pi/2, (43+14*(j%2))*a, 14*a, GEM, a)
        sweep(b, quad((87, -42), (-2, 11), (-93, 39)), t, JADE, 17)
    elif name == "prayer":
        for s in (-1, 1):
            x, y = (32+28*p)*s, s*(32-74*p)
            thread(b, arc(x, y, 37, 36, t*6, t*6+6.27), 22, JADE, a)
            thread(b, arc(x, y, 24, 24, -t*5, 4.97-t*5), 7, GOLD, a)
            gilt(b, x, y, 2.77*t, 28*a, JADE, a, .61)
        spin(b, t, GOLD, 93, 0, 2, -.26, .51, 7)
    else:
        for j in range(19):
            w = j*TAU/19+.14*p
            r = 29+(38+27*(j%2))*p
            x, y = polar(r, w)
            rock(b, x, y*.82, j+4*t, (9+8*(j%3))*a, JADE, a)
            star(b, x, y*.82, 11*a, GOLD[2], a, w)
        sweep(b, quad((84, 34), (-15, -83), (-92, -29)), t, JADE, 13)
    fragments(b, t, 68+len(name), JADE, 14, (1, 33), .92)


def mask(b, x, y, w, c, a):
    def pt(u, v):
        return x+u*w, y+v*w
    for k, color in ((1.12, INK), (1., c[1]), (.87, c[2])):
        b.paint([pt(k*u, k*v) for u, v in ((-.54, -.33), (0, -.56), (.54, -.33),
                                                  (.36, .31), (0, .61), (-.36, .31))], color, a)
    for s in (-1, 1):
        b.shard(*pt(.21*s, -.03), -.38*s, .44*w, .14*w, c[0], a)
        b.shard(*pt(.34*s, -.44), -1.3*s, .52*w, .17*w, c[0], a, c[1])
    b.shard(*pt(0, .28), 0, .32*w, .15*w, RED[1], a)


def apparition(b, name, t):
    a, p = pressure(t, -.04, .18, .43, .88), ease(t/.65)
    if name.startswith("faces"):
        # Distribute nine masks over one, two, three or four party members.
        count = int(name[5:] or "9")
        for j in range(count):
            u = t-.024*(j%4)
            v = pressure(u, -.06, .21, .49, .90)
            w = TAU*j/count+2.28*p-.56
            radius = 54+34*p
            x, y = polar(radius, w)
            thread(b, arc(0, 0, radius, radius*.87, w-1.22, w), 9, CROW, v)
            mask(b, x, y*.87, v*(38-count+7*sin(w)), (GHOST, GOLD, SALT)[j%3], v)
    else:
        # A death register opens on two rods. Gold writing lifts into sparks.
        for s in (-1, 1):
            x, y = s*(36+32*p), 32-55*p
            thread(b, quad((x-13, y-52), (x+21*s, y), (x+9, y+56)), 35, CROW, a)
            for j in range(4):
                gilt(b, x+4*sin(j), y-32+21*j, s*.38, 22*a, GOLD, a, .42)
            for h in (-1, 1):
                gilt(b, x+h*11, y+54*h, .09, 47*a, GOLD, a)
        glints(b, t, GHOST, 10)
        sweep(b, arc(0, 9, 95, 44, 4.3, -.46, .22), t, NIGHT, 12)


def projectile(b, name, t):
    a, p = pressure(t, -.12, .08, .86, 1.03), sin(t*TAU)
    c = SHAFTS.get(name, JADE if name in GEMS else SOIL if name == "gonta"
                   else BOLT if name == "thunder" else AIR)
    for s in (-1, 1):
        thread(b, quad((-48, s*3), (13, s*20+p*7), (96+9*cos(t*6+s), s*(5+8*p))), 8, c, .79*a)
    if name in SHAFTS:
        count = 3 if name == "centipede" else 2 if name == "archer" else 1
        for i in range(count):
            y = (i-(count-1)*.5)*24
            shaft(b, (-94+23*i, y), pi-.004*y, 164-11*i, c, a)
        if name == "scouting":
            crystal(b, -66, 0, -pi/2, 36, 15, GEM, a)
        if name == "horse":
            plume(b, 39, 18+9*p, -.46, 54, SKY, a)
        if name == "outrider":
            flame(b, quad((-49, -7), (-8, -34), (94, -18+10*p)), 20, a)
    elif name == "gonta":
        for i in range(4):
            rock(b, -53+i*32, (14+8*p)*(-1)**i, 3*t+i, 54-i*8, SOIL, a)
    elif name == "prayer":
        thread(b, arc(-39, 0, 41, 39, TAU*t, TAU*t+5.93), 21, c, a)
        gilt(b, -39, 0, t*5.5, 53, GOLD, a, .59)
    elif name == "dust":
        for j in range(11):
            x, y = polar(30+23*(j%2), .57*j+4*t)
            gilt(b, x-25, .71*y, .4*j+t, 19, JADE, a, .72)
    elif name == "jadebolt":
        crystal(b, 21, 0, -pi/2, 104, 25, GEM, a)
        star(b, -51, 4, 17+7*p, JADE[2], a, t)
    elif name == "thunder":
        thread(b, [(-91, 3), (-18, -27), (-27, -7), (24, 4), (15, 18), (88, 11)], 19, BOLT, a)
        star(b, -27, -12, 21+8*p, GOLD[2], a, t)
    elif name == "memory":
        for i in range(3):
            leaf(b, -49+i*37, 19*sin(i+TAU*t), 2.1*i+t, 48, AIR, a)
    else:
        for s in (-1, 1):
            thread(b, quad((-64, -47*s), (-99, 27*p), (33, 39*s)), 17, c, a)
        if name == "crater":
            for j in range(7):
                gilt(b, -36+16*j, 27*sin(6*t+j), 0, 19, FIRE, a)


if __name__ == "__main__":
    requested = sys.argv[1:]
    for name, _, ms, width, frames, size in specs():
        if not requested or name in requested:
            flipbook(DEST, name, paint, ms, width, frames, size, generator="volley_effects")
