"""Heavy bodies, ragged rushes and hand-weapon flurries.

    python -X utf8 -E tools/pressure_effects.py [wall ...]

The engine supplies the movement, attack clock and result. One normal-blend
plane carries the pressure edge and the material torn away from each hit.
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import pressure, star
from mask_effects import gilt, rock, thread
from recovery_effects import bead, open_center, trail
from wild_effects import droplet, facet, point

DEST = EFX / "pressure"
BRASS = 0x38142B, 0xEF941F, 0xFFF6AA
CLAY = 0x2B1425, 0xAC4924, 0xFFB55C
SHALE = 0x161433, 0x675F7B, 0xD4EBE6
PINE = 0x280E21, 0xB86B29, 0xFFE6A2
WINE = 0x301135, 0xB51246, 0xFF7D56
SAKE = 0x401129, 0xED670C, 0xFFF9CE
INDIGO = 0x130E30, 0x3B2074, 0xB771FF
GRAVE = 0x101731, 0x237D78, 0x9BFFBD
TEAL = 0x0F1742, 0x006B9D, 0x5DF9F5
SKY = 0x191A46, 0x438BCC, 0xD3FFFF
SNOW = 0x101F4E, 0x87B5DB, 0xFFFFFF
BONE = 0x331229, 0xD4A871, 0xFFFFCE
EGG = 0x20112A, 0x88802D, 0xE6FF67
STEEL = 0x121034, 0x4C6187, 0xC1FAFF
INKRED = 0x340C2F, 0xDD1038, 0xFFBD67


def debris(b, t, c, material, count=10, turn=0., sector=5.7, size=21):
    """A fan of broken stone, wood grain, liquid or dry flecks under gravity."""
    for j in range(count):
        u = t - .018*(j%4)
        a = pressure(u, -.01, .11, .42, .91)
        if a < .02:
            continue
        theta = turn + sector*(j/(count-1)-.5) + .10*sin(j*7.1)
        r = 23+(53+17*cos(j*3.8))*ease(u/.78)
        x, y = polar(r, theta)
        y += 55*u*u - 29*u
        k = size*(.76+.25*cos(j*5.1))*(.38+.62*a)
        if material == "stone":
            rock(b, x, y, theta+u*(3+j%4), k, c, a)
        elif material == "splash":
            droplet(b, x, y, k*.34, theta+.7*u, c, a)
        elif material == "wood":
            p = point(x, y, theta+u*(j%3-1)*1.34)
            facet(b, [p(-k*.68, 0), p(.28*k, -k*.17), p(.6*k, -.09*k),
                      p(.46*k, k*.10), p(-.27*k, k*.08)], c, a)
        else:
            gilt(b, x, y, theta, k, c, a)


def ripple(b, t, c, y, tilt, radius, w, aspect=.34):
    """Stagger the front and rear edges of one compressed air ring."""
    a = pressure(t, -.05, .14, .38, .79)
    r = radius*(.32+.68*ease(t/.7))
    for j in (0, 1):
        start = j*pi - .55 + .86*t
        thread(b, arc(0, y, r, r*aspect, start, start+2.74, tilt), w*a, c, a)


def stone(b, x, y, turn, radius, a):
    """Round basalt. Lit planes under a pale weathered crust."""
    p = point(x, y, turn)
    hull = [p(*polar(r*radius, j*pi/4+.11)) for j, r in enumerate(
        (1.01, .85, .98, .94, 1.04, .92, .87, .91))]
    if radius > 22:
        # Scalloped sections of the rolling silhouette catch the sun.
        for j in range(8):
            q = (j+.42)*pi/4+.11
            tip = p(*polar(radius*(1+.087*sin(j*2.8)), q))
            b.paint([hull[j], tip, hull[(j+1)%8]], (0x554A61, 0x786573, 0x352635)[j%3], a)
            edge = [hull[j], tip, hull[(j+1)%8]]
            b.stroke(edge, .064*radius, INK, a)
            b.stroke(edge, .024*radius, 0xD5A67A, a)
    for j, color in enumerate((0x5B4960, 0x4A3F58, 0x372A48, 0x775768,
                               0xB2948C, 0xF2D5A0, 0x817383, 0x40354E)):
        b.paint([hull[j], hull[(j+1)%8], p(-.13*radius, .07*radius)], color, a)
    b.paint([p(-.65*radius, .05*radius), p(-.36*radius, -.57*radius),
             p(.26*radius, -.41*radius), p(.46*radius, .31*radius),
             p(-.21*radius, .56*radius)], 0x786573, a)
    if radius > 22:
        # A broken, undercut shoulder and an uneven vein in the large stone.
        def scale(u, v):
            return p(u*radius, v*radius)
        facet(b, [hull[6], scale(.25, -.85), hull[7],
                  scale(.63, -.33), scale(.08, -.41)], SHALE, a)
        b.paint([hull[3], scale(-.52, .14), scale(-.10, .44),
                 scale(.34, .31), hull[2]], 0x584958, a)
        for j in range(15):
            q = j*2.38
            x, y = scale(*polar(.23+.08*(j%6), q))
            b.shard(x, y, turn+q, 3.4+j%6, 2+j%2,
                    (0x211733, 0xB59482, 0xE8CAB1)[j%3], .94*a)
    thread(b, hull+hull[:2], .113*radius, SHALE, a)
    b.stroke(hull[4:8], .072*radius, 0xFBD8A4, a)
    b.stroke([hull[5], p(-.13*radius, -.35*radius), p(-.25*radius, -.15*radius),
              p(.13*radius, .29*radius)], .073*radius, INK, a)


def hurled(b, name, t):
    # shortSpellFlight aligns the negative X axis along the real trajectory.
    for s in (-1, 1):
        thread(b, quad((-66, s*16), (-35, s*63), (99, s*23)), 9, PINE, .83)
        thread(b, quad((-42, s*28), (4, s*65), (76, s*51)), 5, SHALE, .75)
    for j in range(9):
        u = (t+j*.39)%1
        rock(b, 21+78*u, sin(7*j+.4)*43, j+5*t, 24-12*u, PINE, 1-u*u)
    stone(b, -20, -2+2*sin(t*5), 3.74*t, 44+6*t, 1)


def heavy(b, name, t):
    a, v = pressure(t, -.04, .12, .43, .85), ease(t/.44)
    if name == "wall":
        # A descending knuckle wall breaks on a low skirt of light.
        for j in range(4):
            x = -49+32*j
            y = -86+72*ease((t+.12-j*.019)/.39)
            trail(b, quad((x+27, -102), (x+4, y-37), (x, y+64)), t, 18, CLAY, a, .27)
            gilt(b, x, y+18, 1.79, (70-7*j)*a, BRASS, a, .35)
        ripple(b, t, BRASS, 34+10*v, .09, 101, 20)
        debris(b, t, CLAY, "stone", 11, -1.54, 4.07, 25)
    elif name == "tumble":
        # A skewed spiral sheds chips on different tangents.
        t = min(t*1.17, .945)
        for j in range(3):
            q = -5*t + j*tau/3
            r = 45+51*ease(t/.55)
            path = arc(0, 0, r, r*.76, q, q+2.02, .8)
            thread(b, path, 23*a, CLAY, a)
            b.stroke(path, 5*a, 0xFFF2B2, a)
            stone(b, *path[11], q, 14*a, a)
        debris(b, t, BRASS, "flake", 11, .5)
    elif name == "ram":
        # Two compressed iron hoops burst apart into splinters.
        for i in range(2):
            u = t-.085*i
            ripple(b, u, STEEL, -9+19*i, 1.41, 92-14*i, 20, .54)
        for j in range(3):
            y = 27*j-32
            trail(b, quad((99, y+9), (16, y-4), (-84, y+24)), t, 12, PINE, a, .27)
        debris(b, t, PINE, "wood", 16, 3.08, 4.05, 34)
    else:
        # Follow the projectile's facet colors through the split.
        ripple(b, t, BRASS, 2, .37, 96, 12, .85)
        for i in range(6):
            q = tau*i/6+.29*t
            x, y = polar(25+(31+9*sin(i*5))*v, q)
            stone(b, x, y+39*t*t-11*t, q+3*t, (12+6*sin(i*4.2))*a, a)
        debris(b, t, SHALE, "stone", 14, .43, 5.85, 23)
        debris(b, t, BRASS, "flake", 7, .73, 5.9, 33)


def jaws(b, t, side, count, c, lift, lean, scale=1.):
    a = pressure(t, -.04, .14, .45, .91)
    if a < .02:
        return
    # The root stalls and the tip closes first, a hooked grasp.
    p = point(side*(68-22*ease(t/.32)+19*ease((t-.4)/.54))*scale, lift, lean)
    for j in range(count):
        y = (j-.5*(count-1))*27*scale
        tip = -side*scale*(3+38*ease(t/.29))
        path = quad(p(side*33*scale, y-19), p(-side*4, y-35), p(tip, y+22))
        trail(b, path, t, 17*scale, c, a, .24)
        x, y = path[29]
        gilt(b, x, y, side*.7, 27*a*scale, c, a, .48)


def crush(b, name, t):
    a, v = pressure(t, -.04, .12, .42, .84), ease(t/.52)
    if name == "grip":
        jaws(b, t, 1, 4, GRAVE, -4, .19)
        jaws(b, t-.058, -1, 3, BONE, 7, -.3)
        for j in range(7):
            y = 63 - (91+38*sin(j*4.2))*ease(t/.9)
            x = (17+9*j)*(1 if j%2 else -1)+sin(j+t*6)*8
            trail(b, quad((x+6, y+32), (x-20, y+15), (x, y)), t, 9, GRAVE, a, .26)
    elif name == "nightmare":
        # Two skewed horseshoes claw through a pool of violet shadow.
        ripple(b, t, INDIGO, 35, -.13, 100, 22)
        for s in (-1, 1):
            u = t-.07*s
            x, y = s*(29+21*v), 25*s-35+33*ease(u/.31)
            q = -.97+.21*s
            path = arc(x, y, 33, 39, .86, 5.42, q)
            trail(b, path, u, 19, INDIGO, a, .24)
            for i in (8, 18, 32, 42):
                bead(b, *path[i], 3.4, SKY, a)
        debris(b, t, INDIGO, "flake", 13, -.71, 3.53, 32)
    elif name == "squeeze":
        for s in (-1, 1):
            jaws(b, t, s, 3, SNOW, s*9, -.14*s)
            thread(b, arc(s*21, -7, 63-21*v, 77, -.95, .88, (s-1)*pi/2), 14, SKY, a)
        debris(b, t, SNOW, "flake", 12, .48, 5.92)
    else:
        for j in range(3):
            s = 1 if j%2 else -1
            jaws(b, t-.058*j, s, 3, (EGG, BONE, CLAY)[j], 39*j-34, .38*j-.31, .72+.15*j)
        debris(b, t, EGG, "stone", 11, .9)


def brush(b, t, path, width, c, a=1., speed=.24):
    trail(b, path, t, width, c, a, speed)
    j = int((len(path)-1)*ease(t/.45))
    star(b, *path[j], width*.65, c[2], a*pressure(t, 0, .11, .2, .42), .23+t)


def hand(b, name, t):
    a, v = pressure(t, -.045, .14, .32, .86), ease(t/.73)
    if name == "cliff":
        # A salt curl breaks and throws its foam over the shoulder.
        for i in range(3):
            path = arc(-12+i*10, 5+i*12, 81-i*14, 78-i*12, .05, 4.51, -.18)
            brush(b, t-i*.04, path, 23-3*i, TEAL if i != 1 else SNOW, a)
        debris(b, t, SKY, "splash", 16, -1.86, 3.92, 22)
    elif name == "paint":
        # Two brush loads leave separated bristle lines and flung pigment.
        for i in range(5):
            path = quad((94-3*i, 41+i*7), (22, -82+i*9), (-99, 3-4*i))
            brush(b, t-.014*i, path, 27 if i==1 else 7, INKRED if i!=4 else WINE, a)
        brush(b, t-.11, quad((26, -92), (52, 11), (-45, 89)), 24, WINE, a)
        debris(b, t, INKRED, "splash", 14, 3.32, 4.82, 26)
    elif name == "palm":
        # Shifting air frames the monk's open hand.
        for i in range(2):
            ripple(b, t-i*.112, (PINE, SNOW)[i], 0, -.74+i*.38, 100-26*i, 15-4*i, .89)
        for i in range(5):
            q = -2.61+i*.52
            x, y = polar((48+17*v)*(1-.17*abs(i-2)), q)
            gilt(b, x, y, q+.25, 58*a, BRASS, a, .31)
    else:
        # Thin walking staff, then a small hard ferrule peal.
        for j in range(3):
            path = quad((82, -74+11*j), (-13, -51+15*j), (-78, 62+9*j))
            brush(b, t-.021*j, path, 8 if j!=1 else 19, PINE if j!=1 else WINE, a)
        ripple(b, t-.11, BRASS, 22, .39, 92, 14)
        debris(b, t, BRASS, "flake", 8, 2.62, 3.38, 32)


def road(b, name, t):
    a, v = pressure(t, -.05, .13, .34, .9), ease(t/.54)
    if name == "hunger":
        for j in range(5):
            x, y = polar(91-5*j, -2.1+.45*j)
            brush(b, t-.021*j, quad((78, 61-14*j), (-4, 39-18*j), (x, y)), 14, CLAY, a)
        for i in range(7):
            q = 2.12+i*.29
            gilt(b, *polar(25+39*v, q), q, (68-7*i)*a, BONE, a)
    elif name == "heel":
        brush(b, t, quad((102, 9), (-22, 68), (-76, -54)), 29, PINE, a)
        ripple(b, t, CLAY, 39, -.09, 96, 11, .23)
        debris(b, t, PINE, "stone", 15, -1.98, 3.6, 21)
    elif name == "banner":
        # Two standards fold the long way over the shoulders as he charges.
        for i in range(2):
            s = -1 if i else 1
            path = [(x, 46*s+sin(x*.053+6*t)*13-.25*x) for x in range(98, -89, -3)]
            brush(b, t-.065*i, path, 22, WINE if i else STEEL, a, .34)
            trail(b, [(x, y-14*s) for x, y in path], t-.05, 6, BRASS, a, .41)
        debris(b, t, BRASS, "flake", 10, 3.15, 3.46, 26)
    else:
        for i in range(2):
            path = arc(0, 12, 89-26*i, 50-16*i, -1.04, 4.01, -.69+.32*i)
            brush(b, t-.066*i, path, 21-5*i, SAKE if not i else WINE, a, .36)
        debris(b, t, SAKE, "splash", 16, -1.35, 5.63, 25)


def drum(b, name, t):
    a, v = pressure(t, -.045, .15, .38, .84), ease(t/.61)
    if name == "faces":
        for s in (-1, 1):
            y = (72-34*v)*s
            path = quad((64, -s*17), (51, y*1.74), (-69, y*.74))
            brush(b, t, path, 19, WINE, a)
            for i in (12, 21, 29, 34):
                x, y = path[i]
                facet(b, [(x+8, y+s*4), (x-10, y+s*5), (x-11, y-s*26)], BONE, a)
        debris(b, t, WINE, "flake", 8, 2.97, 3.64)
    elif name == "oar":
        for j in range(3):
            brush(b, t-j*.045, quad((91, 6+13*j), (-19, 98+5*j), (-82, -68+12*j)),
                  24-6*j, (TEAL, SNOW, SKY)[j], a)
        debris(b, t, TEAL, "splash", 13, 3.89, 3.42, 24)
    elif name in ("flail", "links", "staff"):
        path = arc(0, 0, 94, 49, -.82, 3.62, .72 if name == "flail" else -.83)
        if name == "links":
            for j in range(8):
                x, y = path[7+5*j]
                ring = arc(x, y, 16, 7+3*sin(j+t*5), 0, tau+.2, .64-.47*j)
                thread(b, ring, 8, STEEL, a)
            debris(b, t, SKY, "flake", 11)
        else:
            brush(b, t, path, 18, INKRED if name == "flail" else PINE, a)
            x, y = path[30]
            gilt(b, x, y, .82 if name == "flail" else -.77, 96*a, BRASS, a, .21)
            if name == "staff":
                ripple(b, t, STEEL, 0, -.47, 92, 13, .7)
            debris(b, t, BRASS, "flake", 11, 2.59, 4.53, 29)
    elif name == "cage":
        # The links follow the arcing rebound. The command changes hands,
        # even when several bounces land on the same taunting opponent.
        path = quad((71, -76), (51, 109), (-88, 38))
        brush(b, t, path, 19, STEEL, a)
        for j in range(7):
            x, y = path[4+5*j]
            ring = arc(x, y, 17, 10-4*cos(j+4*t), 0, tau+.2, 1.49+.41*j)
            thread(b, ring, 9, BONE if j%2 else STEEL, a)
        debris(b, t, BRASS, "flake", 10, 3.57, 3.85, 26)
    else:
        beat = ("froth", "froth2", "froth3").index(name)
        for i in range(3):
            q = point(0, 0, (.55, -.63, 1.07)[beat])
            path = quad(q(88, i*14-33), q(6, -48+i*47), q(-76, i*21+11))
            brush(b, t-.028*i, path, 15+i*3, (EGG, BONE, GRAVE)[i], a)
        debris(b, t, EGG, "splash", 9+2*beat, 2.26+beat, 4.83, 25)


CUES = {
    "wall": (heavy, 457, 3.09),
    "tumble": (heavy, 486, 3.04),
    "ram": (heavy, 429, 3.07),
    "boulder": (heavy, 477, 3.13),
    "hurled": (hurled, 495, 2.47),
    "grip": (crush, 453, 2.88),
    "nightmare": (crush, 460, 3.08),
    "squeeze": (crush, 468, 3.02),
    "mob": (crush, 425, 2.96),
    "cliff": (hand, 439, 3.14),
    "paint": (hand, 405, 3.09),
    "palm": (hand, 421, 2.92),
    "cane": (hand, 377, 2.99),
    "hunger": (road, 373, 2.91),
    "heel": (road, 386, 3.05),
    "banner": (road, 426, 3.01),
    "sake": (road, 463, 3.02),
    "faces": (drum, 323, 2.86),
    "oar": (drum, 346, 3.14),
    "flail": (drum, 296, 2.93),
    "links": (drum, 283, 2.87),
    "staff": (drum, 367, 3.06),
    "froth": (drum, 269, 2.79),
    "froth2": (drum, 269, 2.79),
    "froth3": (drum, 353, 2.96),
    "cage": (drum, 237, 2.86),
}


def specs():
    for key, (draw, ms, width) in CUES.items():
        n = 8 if key == "hurled" else (10 if ms < 330 else 14)
        yield key, draw, ms, width, n, 128


def paint(name, t, size):
    b = Brush(size)
    if name == "hurled" or t < .95:
        CUES[name][0](b, name, t)
        if name != "hurled":
            # Opening the center keeps chest, chin and status icons legible.
            mask = open_center(b.sheet.width).point(lambda a: max(0, a-(255-a)*.17))
            b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), mask))
    return b.finish()


if __name__ == "__main__":
    for key, _, ms, width, frames, size in specs():
        if len(sys.argv) == 1 or key in sys.argv[1:]:
            flipbook(DEST, key, paint, ms, width, frames, size, generator="pressure_effects")
