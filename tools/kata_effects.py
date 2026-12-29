"""Native single-quad strokes for Traveler's weapon kata, kiho and tattoos.

python -X utf8 -E tools/kata_effects.py [falcon freeze ...]
Coordinates face left, matching the party's side in the battle camera.
"""
from math import atan2, cos, pi, sin
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, arc, ease, flipbook, mix, polar, quad
from kami_effects import crystal, embers, flame, fragments, ground, pressure, star
from mask_effects import GOLD, TAU, gilt, leaf, rock, thread
from recovery_effects import (FIRE, GHOST, IRON, JADE, RED, SKY, SOIL, WATER, bead,
                              glints, open_center, ripple, trail)
from element_effects import FROST, RIME, tongue
from ring_effects import BRONZE, MIST, NIGHT, plume, spin

DEST = EFX / "kata"
ARTS = {
    "mountain": "stamp shell wall shards quake undercut basalt fault",
    "wind": "gust draw wheel crane heaven feint snare swift rush",
    "edge": "dawn pierce truth thunder scissors brother breath rend comet",
    "surf": "breakers river stream winter sweep surf freeze mirror",
    "flame": "sear wildfire roar vengeance torch cinder sun",
    "shadow": "barbed blind night karma voidfist centipede infinity",
    "wing": "falcon tiger raven phoenix pinions",
    "stance": "self heart ebb part sky_dragon coil",
}
WIDE = {"shell", "draw", "scissors", "falcon", "undercut", "breakers", "tiger", "phoenix", "sun"}
FAST = {"pierce", "draw", "truth", "sear", "snare", "swift", "cinder", "surf", "rush", "pinions"}
AMBER = 0x561422, 0xEC7721, 0xFFF784
BOLT = 0x27133F, 0x8657E4, 0xFFF9AB
AIR = 0x103742, 0x40BF9A, 0xE2FFEA
TEAL = 0x053455, 0x06BEC9, 0xC3FCFF
CROW = 0x100B30, 0x58318B, 0xE2BBFF


def specs():
    for group, names in ARTS.items():
        for name in names.split():
            if group == "stance":
                yield name, group, 715, 2.41, 16, 112
            else:
                ms = 461 if name in FAST else 554 if group in ("mountain", "wing") else 521
                yield name, group, ms, 3.06 if name in WIDE else 2.76, 14, 120


def paint(name, t, size):
    b = Brush(size)
    if t < .96:
        group = next(spec[1] for spec in specs() if spec[0] == name)
        PAINTERS[group](b, name, t)
        # Feather the centre over the face and torso. Leave the edge
        # highlights dark enough to hold their shape on sunlit grass.
        alpha = ImageChops.multiply(b.sheet.getchannel("A"), open_center(b.sheet.width))
        b.sheet.putalpha(alpha)
    return b.finish()


def sweep(b, path, t, c, w=19, opacity=1):
    """Edge arrives quickly, then rolls off the end of a slower ribbon."""
    if t < 0:
        return
    trail(b, path, t, w, c, opacity, .29, .12)
    p = ease((t+.02)/.32)
    x, y = path[int((len(path)-1)*p)]
    a = pressure(t, -.02, .10, .25, .57)*opacity
    if a > .03:
        star(b, x, y, min(w, 14)*a, c[2], a, t)


def spray(b, t, c, angle, amount=7, width=1.22):
    """Pressure follows a strike out of the frame without filling the torso."""
    for j in range(amount):
        u = t-.026*(j%4)
        a = pressure(u, -.05, .09, .34, .81)
        w = angle+width*(2*j/(amount-1)-1)
        x, y = polar(24+(56+17*sin(j*2.14))*ease(u/.62), w)
        gilt(b, x, y, w, a*(22+11*cos(j*2.74)), c, a)


def mountain(b, name, t):
    low = name in ("fault", "undercut", "quake")
    c = AMBER if name in ("quake", "fault") else SOIL
    a, p = pressure(t, -.03, .14, .47, .81), ease(t/.54)
    floor = 45 if low else 29
    b.halo((0, floor), 101, c[1], a*.54, .5)
    if name == "stamp":
        # A stone weight hits the earth, ejecting a fan of debris.
        for j in range(3):
            u = t-.023*j
            sweep(b, quad((57+j*14, -78+j*14), (8, 0), (-56+j*20, 49)), u, GOLD if j == 1 else c, 32-j*6)
        for s in (-1, 1):
            rock(b, s*(18+43*p), 34-56*sin(pi*p), .25+s*t, 35*a, c, a)
    elif name in ("basalt", "wall", "shell"):
        # Alternating courses of stone, a curling shell and thrusting pillars.
        for j in range(8):
            u = t-.032*(j%4)
            q = ease(u/.37)
            v = pressure(u, -.06, .11, .46, .77)
            s = (-1)**j
            if name == "wall":
                x = s*(38+18*q+15*(j%3))
                y = 56-(16+33*(j//2))*q
                rock(b, x, y, -.23*s, (21+8*q)*v, c, v)
            elif name == "shell":
                w = j*pi/4+1.87*q
                x, y = polar(33+52*q, w)
                rock(b, x, y*.76, 1.57+w, 42*v, c, v)
                thread(b, arc(0, 0, 102*q, 76*q, w-.55, w+.03), 6, GOLD, v)
            else:
                x, h = s*(32+14*(j//2)), (63+42*(j/8))*q
                crystal(b, x, 42, .22*s, h, 18*v, BRONZE, v)
    elif name == "shards":
        for i in range(9):
            w = pi+(i-4)*.39
            x, y = polar(26+25*p, w)
            crystal(b, x, y+9, w+pi/2, (35+17*cos(i*3))*a, 13*a, BRONZE, a)
        spray(b, t, GOLD, pi, 9, 2.77)
    elif name == "undercut":
        sweep(b, quad((101, -7), (-23, 84), (-96, -21)), t, IRON, 23)
        for j in range(6):
            rock(b, 52-j*23-23*p, 14-(35+45*(j%2))*sin(pi*p), j+t*2, (18+3*j)*a, c, a)
    else:
        # The two fault lines open under the blow and climb out to the sides.
        for s in (-1, 1):
            for j in range(2):
                path = [(0, 36), (20*s, 34-15*j), (41*s, 57-46*j),
                        (54*s, 37-28*j), (74*s, 41-76*j), (99*s, 8-67*j)]
                thread(b, [(x*p, y) for x, y in path], 13*a, c, a)
        if name == "quake":
            sweep(b, quad((-8, -95), (-32, -4), (14, 40)), t, FIRE, 27)
        else:
            spin(b, t, SOIL, 81, 8, 3, .35, .8, 16)
    ground(b, t, *c, floor=floor)
    fragments(b, t, 240+len(name), c, 17, (0, floor), 1.17 if low else .98, 1.02)


def wind(b, name, t):
    a, p = pressure(t, -.04, .15, .47, .87), ease(t/.64)
    c = IRON if name in ("draw", "feint") else AIR
    if name == "draw":
        sweep(b, quad((102, -60), (28, 19), (-104, 34)), t, c, 18)
        sweep(b, quad((103, -18), (24, 24), (-96, 33)), t-.05, SKY, 8)
        spray(b, t, GOLD, 2.89, 9, .61)
    elif name in ("wheel", "snare"):
        if name == "wheel":
            spin(b, t, c, 96, 0, 3, .24, .78, 22)
            spin(b, t, TEAL, 76, 0, 3, .48, .93, 9)
        else:
            for j in range(3):
                u = j*TAU/3-2*t
                sweep(b, arc(0, 30-j*29, 94-42*p, 25, u, u+5.54, .18), t-j*.049, c, 14)
        glints(b, t, GOLD, 7)
    elif name in ("crane", "heaven"):
        for s in (-1, 1):
            x = s*(52+46*p)
            y = -89 if name == "heaven" else -36-52*p
            line = quad((12*s, 70), (x*.23, -1 if name == "crane" else -84), (x, y))
            sweep(b, line, t-.04*s, c, 17)
            if name == "crane":
                sweep(b, quad((89*s, -63), (43*s, -9), (64*s, 37)), t-.08, GOLD, 13)
            for j in range(3):
                plume(b, x*(.56+.15*j), y*(.23+.27*j), .5*s-1.57+t, 34*a, MIST, a)
        if name == "crane":
            ripple(b, t, c, 65, 84)
        else:
            spray(b, t, SKY, -pi/2, 8, 1.55)
    else:
        paths = {
            "feint": ((86, 77), (53, -71), (-96, -21)),
            "gust": ((84, -50), (39, 80), (-100, -10)),
            "swift": ((101, -60), (-16, -28), (-83, 57)),
            "rush": ((85, 19), (-25, 30), (-94, -54)),
        }
        x, y, z = paths[name]
        for j in range(3):
            v = (j-1)*24
            line = quad((x[0], x[1]-v*.63), (y[0], y[1]+v*1.8), (z[0], z[1]+v))
            sweep(b, line, t-j*.05, c if j != 1 else JADE, 13 if j != 1 else 20)
        if name == "rush":
            spin(b, t, c, 74, 0, 2, -1.22, .53, 12)
        if name == "swift":
            for j in range(4):
                plume(b, 62-j*37-28*p, -52+j*19-27*p, -.6-t, 41*a, c, a)
        spray(b, t, c, atan2(z[1], z[0]))


def edge(b, name, t):
    a, p = pressure(t, -.05, .15, .44, .88), ease(t/.61)
    if name in ("dawn", "thunder", "comet"):
        if name == "dawn":
            # Cut the horizon as the gold half-disk comes up behind it.
            r = 24+55*p
            sweep(b, arc(0, 17, r, r, -.07, -pi), t, GOLD, 24)
            sweep(b, quad((103, 4), (0, 24), (-102, 6)), t, IRON, 15)
            spray(b, t, AMBER, -pi/2, 9, 1.38)
        elif name == "thunder":
            for s in (-1, 1):
                pts = [(49*s, -94), (17*s, -43), (45*s, -57), (22*s, -10),
                       (52*s, -23), (37*s, 41), (73*s, 17), (91*s, 53)]
                for j, c in enumerate([BOLT, GOLD]):
                    chain = [(x*(1 if not j else .86)+7*p*j, y) for x, y in pts]
                    thread(b, chain, 23 if not j else 8, c, a)
            spray(b, t, BOLT, pi/2, 9, 1.54)
        else:
            for i in range(3):
                sweep(b, quad((81-i*26, -88), (52-i*24, 17), (-67-i*13, 58-i*14)),
                      t-.06*i, GOLD if not i else BOLT, 24-6*i)
            star(b, 52-106*p, -70+112*p, 31*a, GOLD[2], a, 1.8*t)
            fragments(b, t, 27, GOLD, 14, (-44, 37), .99, .61)
    elif name in ("scissors", "brother", "rend"):
        for j, s in enumerate((-1, 1)):
            c = (GOLD, BOLT) if name == "scissors" else (JADE, AIR) if name == "brother" else (IRON, RED)
            y, v = (71*s, -65*s) if name != "brother" else (42+24*s, -46+24*s)
            sweep(b, quad((83, y), (16, s*(64 if name == "rend" else 12)), (-92, v)),
                  t-.07*j, c[j], 21)
            spray(b, t-.04*j, c[j], pi+.71*s, 5, .47)
    else:
        # A straight thrust, a needle and a held diagonal with falling leaf.
        y = 0 if name == "pierce" else 53 if name == "truth" else -62
        sweep(b, quad((106, -y), (4, -7), (-105, y)), t, IRON, 14 if name == "truth" else 22)
        if name == "pierce":
            for i in range(2):
                x = 39-54*p-31*i
                thread(b, arc(x, 0, 16, 37+i*30, -.91+t, 4.51+t, .11), 11, TEAL, a)
            spray(b, t, SKY, pi, 9, .42)
        elif name == "truth":
            for s in (-1, 1):
                gilt(b, s*76, -s*37, -.46, 65*a, GOLD, a)
            star(b, -52, 24, 21*a, GOLD[2], a, -.46)
            glints(b, t, GOLD, 6)
        else:
            for i in range(5):
                leaf(b, 74-i*33-12*p, 64*p-62+17*sin(i*3+t*3), .16+i+2*t, 28*a, MIST, a)
            ripple(b, t, JADE, 45, 89)


def surf(b, name, t):
    a, p = pressure(t, -.04, .12, .43, .83), ease(t/.58)
    if name in ("winter", "freeze"):
        if name == "winter":
            sweep(b, quad((91, -54), (37, 93), (-99, -11)), t, RIME, 19)
            for j in range(5):
                x = 69-34*j
                crystal(b, x, 41-abs(x)*.32, -.31, (31+12*(j%3))*a, 12*a, FROST, a)
        else:
            for j in range(8):
                w = j*pi/4
                x, y = polar(26+31*p, w)
                crystal(b, x, y, w+pi/2, (48 if j%2 else 57)*a, 15*a, FROST, a)
            spin(b, t, WATER, 60, 0, 4, .24, 1, 8)
        fragments(b, t, 34, RIME, 21, (0, 13), 1.16)
        return
    if name in ("breakers", "mirror"):
        for j, s in enumerate((-1, 1)):
            if name == "breakers":
                line = quad((85, 52*s), (3, 58*s), (-77, -62*s))
            else:
                line = quad((92, 3), (16, s*(148-76*p)), (-97, 1))
            sweep(b, line, t-.07*j, WATER if j else TEAL, 21)
        if name == "mirror":
            sweep(b, quad((94, -11), (0, 2), (-103, -10)), t+.05, MIST, 7)
            glints(b, t, TEAL)
    elif name in ("river", "surf"):
        if name == "surf":
            spin(b, t, WATER, 63, 0, 2, -.16, .93, 23)
            spray(b, t, TEAL, pi, 5, .79)
        else:
            sweep(b, quad((94, -73), (-35, 84), (-99, -37)), t, TEAL, 27)
            ripple(b, t, WATER, 42, 93)
        sweep(b, arc(-47, -6, 44, 53, 1.58, 6.12, .3), t-.14, TEAL, 17)
    else:
        for j in range(3):
            y = 20*j-18
            x = j*9
            if name == "sweep":
                line = arc(0, y, 96, 39, -.55, 3.8, .21)
            else:
                line = quad((97, y+31), (-27, y-114), (-94+x, y+12))
            sweep(b, line, t-j*.049, TEAL if j != 1 else WATER, 16)
    for i in range(9):
        w = pi*.66+i*.49
        x, y = polar(48+(38+18*(i%2))*p, w)
        bead(b, x, y*.76+16*t*t, (4+2*(i%3))*a, TEAL, a)


def flame_cut(b, name, t):
    a, p = pressure(t, -.05, .14, .47, .84), ease(t/.68)
    b.halo((-17, -6), 101, FIRE[1], .51*a, .82)
    if name in ("wildfire", "sun"):
        # Roiling flame rings versus the long crescent path of a naginata.
        if name == "sun":
            sweep(b, arc(1, -13, 98, 67, -1.11, 3.68, -.32), t, FIRE, 26)
            sweep(b, arc(1, -7, 101, 79, -.95, 3.47, -.32), t-.053, GOLD, 9)
            for i in range(8):
                w = i*.49-.47+p
                x, y = polar(86, w)
                gilt(b, x, y*.94, w, a*39, GOLD, a)
        else:
            for j in range(4):
                w = t*5+j*pi*.5
                flame(b, arc(0, 0, 81, 74, w, w+1.69), 27*a, a)
                flame(b, arc(0, 0, 62, 53, w, w-1.43), 12*a, a)
    elif name in ("sear", "vengeance"):
        line = quad((69, -83), (-37, -4), (-94, 37))
        sweep(b, line, t, FIRE, 21)
        if name == "vengeance":
            sweep(b, quad((61, -75), (25, 11), (-87, 61)), t-.07, RED, 18)
        for i in (7, 14, 21, 28, 35):
            x, y = line[i]
            tongue(b, x, y, 43*a, 19, t, a)
    elif name in ("cinder", "torch"):
        for j in range(5):
            if name == "torch":
                x = (j-2)*32
                tongue(b, x, 48, (72+26*(j%3))*a, -18, t, a)
            else:
                w = (j-2)*.7+pi
                x, y = polar(88, w)
                flame(b, quad((11, 9), (x*.83, y*.71+24), (x, y)), 25*a, a)
        if name == "torch":
            ground(b, t, *FIRE, floor=48)
        else:
            spin(b, t, RED, 72, 0, 3, 1.28, .75, 15)
    else:
        # The roar expands from two lines of hot teeth under a flared mane.
        for s in (-1, 1):
            for j in range(4):
                x = 36+j*14
                flame(b, quad((34*s, -27+j*17), (58*s, -78+j*24),
                              (x*s, -87+j*43-9*p)), 24*a, a)
            gilt(b, 43*s, 13+24*p, 1.15*s, 49*a, GOLD, a)
            thread(b, quad((21*s, -32), (48*s, -19), (61*s, -49)), 14, GOLD, a)
        spin(b, t, FIRE, 32+68*p, 0, 2, .22, .77, 8)
    embers(b, t, 87+len(name), 14)


def shadow(b, name, t):
    a, p = pressure(t, -.03, .17, .48, .92), ease(t/.64)
    b.halo((0, 1), 103, CROW[0], .74*a)
    if name in ("barbed", "centipede"):
        # A hooked scorpion tail. The other trail crawls on opposing leg pairs.
        if name == "barbed":
            line = arc(-6, 4, 84, 54, .46, -4.87, -.42)
        else:
            line = quad((93, 45), (-20, -127), (-84, 48))
        i = int(12+38*p) if name == "barbed" else int(9+31*p)
        for j in range(i, max(0, i-31), -3):
            x, y = line[j]
            angle = atan2(y-line[j-1][1], x-line[j-1][0])
            if name == "centipede":
                for s in (-1, 1):
                    w = angle+s*(1.85+.43*sin(17*t+j))
                    dx, dy = polar(23, w)
                    gilt(b, x+dx*.76, y+dy*.76, w, 24*a, RED, a)
            rock(b, x, y, angle, 21*a, NIGHT if name == "barbed" else SOIL, a)
        if name == "barbed":
            x, y = line[i]
            dx, dy = polar(17, angle)
            gilt(b, x-dx, y-dy, angle, 43*a, RED, a, .54)
            spray(b, t, RED, 2.47, 7, .67)
        else:
            ground(b, t, *SOIL)
    elif name in ("night", "voidfist"):
        for j in range(5):
            w = j*TAU/5+4*t
            r = (89-42*p) if name == "voidfist" else 39+49*p
            sweep(b, arc(0, 0, r+9, r*.87, w, w+1.17, -.24), t, CROW, 21)
            x, y = polar(r, w)
            gilt(b, x, y, w+.36, 28*a, GHOST, a)
        if name == "voidfist":
            sweep(b, quad((66, -29), (0, -33), (-94, 32)), t, GHOST, 19)
        else:
            spin(b, t, GOLD, 98, 0, 2, .3, .83, 6)
    elif name == "blind":
        for s in (-1, 1):
            sweep(b, quad((93, -23), (0, -21+110*s*(1-p)), (-91, -20)), t, CROW, 22)
        for i in range(5):
            u = t-i*.026
            x = 43-23*i
            sweep(b, quad((x+32, -85), (x, 6), (x-41, 49)), u, NIGHT, 10)
    else:
        for s in (-1, 1):
            c = GHOST if s == -1 else GOLD
            if name == "infinity":
                sweep(b, arc(44*s, 0, 46, 57, .3+3*t, 6.37+3*t, s*.42), t, c, 17)
            else:
                x = s*(42+25*p)
                y = 17+26*s*sin(TAU*t)
                sweep(b, quad((x-34, y-19), (x, y+49), (x+34, y-19)), t, c, 16)
                gilt(b, x, y-25, 1.57, 43*a, c, a, .53)
        glints(b, t, GHOST)


def wing(b, name, t):
    a, p = pressure(t, -.06, .17, .47, .88), ease(t/.65)
    if name == "tiger":
        for i in range(3):
            line = quad((48+i*20, -81+i*18), (-5, -42+i*37), (-92+i*19, 31+i*28))
            sweep(b, line, t-.04*i, RED if i != 1 else AMBER, 22)
            x, y = line[31]
            flame(b, quad((x, y), (x-23, y-21), (x+4, y-48)), 14*a, a)
        embers(b, t, 39, 15)
        return
    c = {"raven": CROW, "phoenix": FIRE, "falcon": AIR, "pinions": SKY}[name]
    # Open flight feathers from root to tip in staggered order.
    for s in (-1, 1):
        for j in range(5):
            u = t-.021*j
            v = pressure(u, -.04, .16, .42, .79)
            w = -.66+.34*j-1.2*p
            x, y = (42+j*11)*s, (42-90*p)*(j+1)*.19-9*j
            if name == "raven":
                y = 33-65*p+sin(1.7*j)*25*s
                w = .78-1.88*p+.19*j
            elif name == "pinions":
                y = j*19-51-23*p
                x = (16+j*16)*s
                w = -.83-p
            plume(b, x, y, w if s > 0 else pi-w, (29+11*p)*v, c, v)
        if name == "phoenix":
            flame(b, quad((2, 55), (s*84, -14), (s*53, -84)), 24*a, a)
        elif name == "falcon":
            sweep(b, quad((17*s, -23), (51*s, -13), (81*s, -39)), t, GOLD, 19)
            sweep(b, quad((89*s, -51), (36*s, -7), (18*s, 47)), t-.087, AIR, 17)
        else:
            sweep(b, quad((84*s, -55), (17*s, 68), (-61*s, 21)), t-.035*s, c, 17)
    if name == "phoenix":
        embers(b, t, 48, 14)
    elif name == "falcon":
        spray(b, t, GOLD, pi*.47, 5, .93)
    else:
        glints(b, t, c, 8)


def stance(b, name, t):
    """Six kiho stay with the user even when an enemy remains selected."""
    a, p = pressure(t, -.03, .21, .48, .9), ease(t/.72)
    if name == "self":
        # Two violet flows rising against one another. Leave the VP text clear.
        for j, s in enumerate((-1, 1)):
            sweep(b, quad((49*s, 72), (-117*s, 4), (-45*s, -81)), t-j*.07,
                  GHOST if j else GOLD, 17)
            x, y = s*(61+25*sin(4*t)), 65-134*p
            bead(b, x, y, 16*a, GHOST if j else GOLD, a)
        ripple(b, t, NIGHT, 61, 82)
        glints(b, t, GHOST, 6)
    elif name == "heart":
        for s in (-1, 1):
            for j in range(4):
                u = t-.039*j
                y = 53-(27+j*26)*ease(u/.45)
                x = s*(61+16*sin(j*1.47+u*3))
                v = pressure(u, -.03, .14, .51, .78)
                rock(b, x, y, .14*s+j*.28, 39*v, SOIL, v)
                gilt(b, x+11*s, y-12, .21*s, 32*v, GOLD, v)
        ground(b, t, *SOIL, floor=64)
        fragments(b, t, 77, SOIL, 16, (0, 63), 1.15)
    elif name in ("ebb", "part"):
        for s in (-1, 1):
            if name == "part":
                line = quad((0, 66), (132*s, 36), (76*s, -71))
                sweep(b, line, t, WATER, 29)
                sweep(b, arc(68*s, -28, 31, 37, .3, -4.39, .21*s), t-.14, TEAL, 13)
            else:
                sweep(b, arc(0, 34-51*p, 81, 53, s*1.57, s*1.57-4.14, .41), t, TEAL, 18)
            for j in range(4):
                bead(b, (45+18*sin(j+4*t)+6*j)*s, 43-(48+j*24)*p, 11*a, WATER, a)
        ripple(b, t, WATER, 66, 93)
    else:
        # A crested dragon head follows the coil, sweeping its whiskers along.
        c = CROW if name == "sky_dragon" else SOIL
        s = -1 if name == "sky_dragon" else 1
        line = []
        for i in range(68):
            u = i/67
            line.append((s*70*sin(u*6.5+1.14), 66-131*u+19*sin(4.5*u)))
        end = 10+int(57*p)
        thread(b, line[max(0, end-46):end+1], 24, c, a)
        x, y = line[end]
        for j in range(end-3, max(end-42, 0), -4):
            ox, oy = line[j]
            gilt(b, ox, oy, -.6*s, 23*a, GOLD, a, .56)
        for j in (-1, 1):
            thread(b, quad((x, y), (x-21*s, y+j*23), (x-42*s, y+j*15)), 7, c, a)
        rock(b, x, y, .2, 37*a, c, a)
        gilt(b, x-7*s, y-5, -.21*s, 17*a, GOLD, a, .54)
        if s < 0:
            glints(b, t, GHOST, 9)
        else:
            ground(b, t, *c, floor=61)


PAINTERS = dict(mountain=mountain, wind=wind, edge=edge, surf=surf, flame=flame_cut,
                shadow=shadow, wing=wing, stance=stance)


if __name__ == "__main__":
    requested = sys.argv[1:]
    for name, group, ms, width, frames, size in specs():
        if not requested or name in requested:
            flipbook(DEST, name, paint, ms, width, frames, size, generator="kata_effects")
