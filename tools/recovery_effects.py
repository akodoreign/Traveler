"""Paint the healing, revival and blessing motions in Traveler.

python -X utf8 -E tools/recovery_effects.py [wings bell ...]
Every motion fits one normally blended, camera-facing quad. Bright edges move
around the figure, leaving space for the head and the native recovery numbers.
"""
from functools import lru_cache
from math import atan2, cos, pi, sin
import sys

from PIL import Image, ImageChops, ImageDraw

from ink_effects import Brush, EFX, INK, SUN, arc, clamp, ease, flipbook, mix, polar, quad
from kami_effects import fragments, pressure, star
from mask_effects import GOLD, TAU, gilt, leaf, thread

DEST = EFX / "recovery"
WATER = 0x12376B, 0x278FE8, 0xC2FFFF
JADE = 0x063D50, 0x0DD1AA, 0xD7FFEA
GRASS = 0x15513E, 0x72CD36, 0xECFF9A
PETAL = 0x831444, 0xFB6596, 0xFFE5E8
SKY = 0x36286F, 0x819AF9, 0xD6F6FF
GHOST = 0x2D184C, 0xAF67EE, 0xFFE1FF
FIRE = 0x8C1620, 0xFF5925, 0xFFE987
IRON = 0x142141, 0x487995, 0xDEFFFF
RED = 0x65112D, 0xDB2344, 0xFFB364
SILK = 0x5B302C, 0xEBC18D, 0xFFFCF0
SOIL = 0x3E1926, 0xB96642, 0xF8CB81

# Width in metres and paint duration in ms, independent of action waits.
WAVES = {"well": (2.18, 673, JADE), "spring": (2.49, 780, WATER),
         "rain": (2.14, 763, JADE), "surge": (2.48, 653, WATER)}
CURES = {"cleanse": (2.2, 634, JADE), "purify": (2.35, 690, GOLD),
         "bell": (2.39, 697, GOLD), "antidote": (2.19, 648, GRASS)}
LIFTS = {"wings": (2.85, 854, SILK), "soul": (2.78, 860, WATER),
         "firebird": (2.76, 782, FIRE), "breath": (2.65, 757, JADE),
         "salt": (2.51, 640, SKY), "halo": (2.95, 846, GOLD)}
PLANTS = {"herb": (2.12, 621, GRASS), "blossom": (2.41, 750, PETAL),
          "tea": (2.22, 686, JADE), "meal": (2.1, 628, GOLD)}
DRAUGHTS = {"vial": (2.03, 615, WATER), "focus": (2.24, 660, GHOST),
            "vigor": (2.23, 632, FIRE), "blood": (2.39, 683, RED),
            "bandage": (2.27, 673, SILK)}
RITES = {"prayer": (2.32, 705, GOLD), "stick": (2.2, 638, JADE),
         "ward": (2.31, 686, RED), "scroll": (2.39, 694, SILK),
         "command": (2.46, 648, RED), "trance": (2.32, 702, GHOST)}
DEFENSE = {"guard": (2.36, 663, IRON), "pikes": (2.34, 660, IRON),
           "barricade": (2.37, 698, SOIL), "mountain": (2.52, 713, SOIL)}
SPIRITS = {"falcon": (2.54, 687, SKY), "chant": (2.4, 657, GOLD),
           "veil": (2.51, 740, GHOST), "hearth": (2.41, 691, FIRE)}
READY = {"gather": JADE, "invoke": GOLD, "rouse": FIRE, "temper": IRON}


def specs():
    for group, painter in ((WAVES, wave), (CURES, cure), (LIFTS, lift),
                           (PLANTS, plant), (DRAUGHTS, draught), (RITES, rite),
                           (DEFENSE, defense), (SPIRITS, spirit)):
        for name, (w, ms, c) in group.items():
            yield name, painter, ms, w, 16, 128 if group is LIFTS else 112, c
    for name, c in READY.items():
        yield name, prepare, 400, 2.18, 12, 112, c


@lru_cache(maxsize=2)
def open_center(size):
    # Feather only the narrow strip over the figure, leaving the outside
    # strokes solid. The center of the rising spiral still shows a trace.
    mask = Image.new("L", (size, size), 255)
    pen = ImageDraw.Draw(mask)
    for i in range(36, 0, -1):
        x, y, r = size*.5, size*.47, size*(.095+.124*i/36)
        pen.ellipse((x-r, y-1.54*r, x+r, y+1.54*r), fill=82+int(173*ease(i/36)))
    return mask


def animate(name, t, size):
    b = Brush(size)
    if t < .96:
        _, paint, _, _, _, _, c = next(row for row in specs() if row[0] == name)
        paint(b, name, t, c)
        if name in ("bell", "antidote", "salt", "halo", "bandage", "veil"):
            alpha = ImageChops.multiply(b.sheet.getchannel("A"), open_center(b.sheet.width))
            b.sheet.putalpha(alpha)
    return b.finish()


def glints(b, t, c, count=8, origin=59):
    """A few staggered edge accents continue after the gesture dissolves."""
    for k in range(count):
        u = (t-.04*(k % 5))/.83
        a = pressure(u, .04, .31, .54, .95)
        if a < .02:
            continue
        x = (-1 if k % 2 else 1)*(19+13*(k % 4)+27*sin(u*pi))
        y = origin-(106+(k*27)%65)*u
        star(b, x, y, (8+(k*5)%9)*a, c[-1], a, .17*sin(4*u+k))


def ripple(b, t, c, y=59, w=90, strength=1.):
    a, u = pressure(t, -.04, .16, .39, .77)*strength, ease(t/.77)
    for i in range(2):
        s = pi*i+3*t
        line = arc(0, y, w*(.35+.64*u), 9+9*u, s, s+2.79, -.07)
        thread(b, line, 7-3*u, c, a)


def trail(b, path, t, width, c, opacity=1., head=.52, tail=.21):
    end = int((len(path)-1)*(.14+.86*ease(t/head)))
    start = int((len(path)-2)*ease((t-tail)/(.93-tail)))
    a = pressure(t, -.05, .15, .61, .9)*opacity
    if end-start > 2:
        thread(b, path[start:end+1], width*(.5+.5*a), c, a)
    return path[end]


def bead(b, x, y, r, c, a):
    for i, color in enumerate((INK, c[0], c[1], c[2])):
        b.paint(arc(x-.085*i*r, y-.089*i*r, r*(1.18-.24*i), r*(1.18-.24*i), 0, TAU), color, a)


def prepare(b, name, t, c):
    """Transition from the moving hand into the original charge interval."""
    a = pressure(t, -.04, .19, .55, .93)
    p = ease(t/.95)
    for s in (-1, 1):
        base = s*pi/2+5*t
        path = arc(0, 51-86*p, 86-39*p, 18, base-1.72, base+1.08, -.18)
        thread(b, path, 9-4*p, c, a)
        x, y = path[-1]
        star(b, x, y, 13, c[2], a, t)
        if name == "gather":
            leaf(b, *path[11], base, 26*a, GRASS, a)
        elif name == "invoke":
            gilt(b, *path[15], pi*.5, 31*a, SILK, a, .43)
        elif name == "temper":
            for n in range(3):
                gilt(b, 65*s, 44-n*25-53*p, -.47*s, 40*a, c, a, .42)
        else:
            trail(b, quad((38*s, 47), (83*s, 0), (48*s, -73)), t, 12, c, a)
    glints(b, t, c, 5)


def wave(b, name, t, c):
    ripple(b, t, c)
    if name == "rain":
        for k in range(7):
            u = (t-(k*3 % 7)*.047)/.44
            if not 0 < u < 1:
                continue
            x, y = -81+26*k+9*u, -91+147*u
            a = pressure(u, 0, .14, .68, 1)
            thread(b, quad((x-4, y-34), (x-1, y-11), (x, y)), 7, WATER, a)
            bead(b, x, y, 6, c, a)
    for s in (-1, 1):
        u = t - (.08 if s < 0 else 0)
        a = pressure(u, -.06, .16, .59, .87)
        if name == "surge":
            path = quad((14*s, 62), (117*s, 21), (68*s, -43))
            path += arc(48*s, -31, 23*s, 19, -.55, -5.19)[1:]
        else:
            path = quad((-27*s, 52), (90*s, 50), (64*s, -24))
            path += quad(path[-1], (59*s, -50), (18*s, -86))[1:]
        if name == "rain":
            path = quad((0, 51), (49*s, 76), (81*s, -14))
            u -= .14
        tip = trail(b, path, u, 21 if name in ("spring", "surge") else 13, c)
        if name in ("spring", "surge"):
            trail(b, [(x+19*s, y+15) for x, y in path], u-.09, 10, JADE, .93)
            for j in range(4):
                z = int(len(path)*clamp(.92*u+.12-.05*j))
                if 1 <= z < len(path):
                    x, y = path[z]
                    bead(b, x+s*(14+4*j), y+16-12*j, 6-j, WATER, a)
        if name == "spring":
            leaf(b, *tip, -1.57-s*.73, 37*a, GOLD, a)
        else:
            bead(b, *tip, 9, c, a)
    glints(b, t, c)


def cure(b, name, t, c):
    a, p = pressure(t, -.03, .17, .58, .93), ease(t/.81)
    if name == "bell":
        for i in range(3):
            ripple(b, (t-i*.118)*1.25, GOLD if i == 0 else SKY, 35-37*i, 112-i*8)
        x, y = 50+9*sin(5*pi*t), 11-72*p
        bead(b, x, y+8, 8, RED, a)
        bead(b, x, y-27, 6, GOLD, a)
        bowl = quad((x-23,y+6), (x-18,y+2), (x-16,y-12))
        bowl += arc(x, y-12, 16, 12, pi, TAU)
        bowl += quad((x+16,y-12), (x+18,y+2), (x+23,y+6))
        b.paint(bowl, GOLD[0], a)
        thread(b, bowl, 7, GOLD, a)
        thread(b, quad((x-27,y+5), (x,y+11), (x+27,y+5)), 10, GOLD, a)
        star(b, x-7, y-13, 13, SUN, a)
    else:
        # A dark knot breaks outwards as the cleansing arc passes.
        for s in (-1, 1):
            for i in range(4):
                x = s*(21+(52+7*i)*p)
                y = 48-i*20-(39+12*i)*p
                gilt(b, x, y, (.59+i+p*4)*s, (26-9*p)*a, GHOST, a*(1-p), .53)
            path = quad((-36*s, 61), (85*s, 74), (79*s, -13))
            path += quad(path[-1], (88*s,-61), (3*s, -72))[1:]
            tip = trail(b, path, t, 17, c)
            star(b, *tip, 16, c[-1], a)
            if name == "antidote":
                leaf(b, *mix((12*s, 32), (70*s, -78), p), -1.7*s, 53*a, GRASS, a)
            if name == "purify":
                paper(b, 61*s, 38-111*p, s*(.46-p), 55*a, SILK, a)
        glints(b, t, c)


def pinions(b, t, c, fire=False):
    # Open at the shoulders, then draw out the longer flight feathers.
    for s in (-1, 1):
        for i in range(6):
            u = t-.024*i
            a, p = pressure(u, -.036, .19, .45, .8), ease(u/.58)
            if a < .02:
                continue
            x = s*(36+65*p-6*i)
            y = 39-(118-17*i)*p-26*u
            start = (s*(10+i*2+14*p), 52-43*p-6*i)
            mid = (s*(32+28*p), start[1]-39*p-3*i)
            path = quad(start, mid, (x, y))
            thread(b, path[int(34*ease((u-.43)/.39)):], 17-i*.99, c if i%2 == 0 else GOLD, a)
            if fire:
                leaf(b, x, y, -.68*s, 16*a, FIRE, a)
        trail(b, quad((14*s, 64), (43*s, -15), (74*s, -25)), t, 8, c)


def lift(b, name, t, c):
    ripple(b, t, c, 51, 98)
    if name in ("wings", "firebird"):
        pinions(b, t, c, name == "firebird")
        a, y = pressure(t, .03, .34, .53, .85), 45-130*ease(t/.82)
        b.halo((0, y), 32, c[1], a*.42)
        star(b, 0, y, 23, SUN, a, t/2)
        glints(b, t, c)
        return
    if name == "salt":
        fragments(b, t, 607, c, 26, (0, 46), 1.32, .88, 1.18, 1.32)
    for s in (-1, 1):
        u = t-(.048 if s < 0 else 0)
        a, p = pressure(u, -.036, .19, .57, .89), ease(u/.79)
        if name == "soul":
            # Swimming carp with a forked tail, following the same river bend.
            path = quad((-17*s, 59), (73*s, 71), (78*s, -17))
            path += quad(path[-1], (62*s, -72), (-5*s, -85))[1:]
            trail(b, path, u, 15, WATER, .94, .63)
            j = int(p*68+8)
            x, y = path[j]
            angle = atan2(y-path[j-2][1], x-path[j-2][0])
            leaf(b, x, y, angle, 53*a, SILK, a)
            for turn in (-.54, .54):
                dx, dy = polar(14*a, angle+turn)
                leaf(b, path[j-8][0]-dx, path[j-8][1]-dy, angle+turn, 29*a, GOLD, a)
            bead(b, x, y, 7, RED, a)
        elif name == "salt":
            trail(b, quad((s*6, 33), (s*51, 11), (s*80, -55)), u, 11, c)
        else:
            for k in range(4):
                v = u-k*.045
                a = pressure(v, 0, .19, .48, .8)
                w = -.37+3.77*v+k*.38
                x, y = (s*(41+32*sin(w)), 55-177*v-9*k)
                if name == "halo":
                    x = s*(25+54*sin(w))
                    y = 30+18*cos(w)-124*v
                    gilt(b, x, y, .4*s, 36*a, c, a, .57)
                else:
                    leaf(b, x, y, 3*v*s, 49*a, c, a)
            if name == "halo":
                ripple(b, (u-.21)*1.36, SILK, 51-133*p, 84)
            else:
                trail(b, quad((10*s, 43), (112*s, 24), (54*s, -70)), u, 10, c)
    glints(b, t, c, 10)


def plant(b, name, t, c):
    ripple(b, t, c, 61, 68, .84)
    for s in (-1, 1):
        u = t-(.065 if s == -1 else 0)
        a, p = pressure(u, -.02, .18, .54, .9), ease(u/.74)
        if name == "tea":
            for i in range(2):
                path = [(s*(43+24*sin(i*2+5*v+5*u)), 61-135*v) for v in (j/52 for j in range(53))]
                trail(b, path, u-.09*i, 10-i*4, SILK if i else JADE, .86)
            leaf(b, 59*s, 42-123*p, s*(p*3-2), 45*a, GRASS, a)
            continue
        bent = 21*sin(4*u)
        path = quad((1*s, 55), ((88+bent)*s, 55), ((50+bent)*s, -69))
        trail(b, path, u, 8, c, 1, .51, .5)
        count = 8 if name == "meal" else 5
        for k in range(count):
            v = u-.045*k
            a, f = pressure(v, .0, .16, .49, .76), ease((v-.34)/.43)
            x, y = path[int(16+k*23/(count-1))]
            x, y = x+s*17*f, y-51*f
            angle = s*(-.71+.89*(k%2)+2*f)
            if name == "meal":
                gilt(b, x, y, angle, 28*a, c, a, .49)
            elif name == "blossom" and k in (0, 2, 4):
                for j in range(5):
                    w = TAU*j/5+f*2
                    dx, dy = polar(11*a, w)
                    leaf(b, x+dx, y+dy, w, 24*a, c, a)
                bead(b, x, y, 6, GOLD, a)
            else:
                leaf(b, x, y, angle, 45*a, GRASS if name == "herb" else JADE, a)
    glints(b, t, c, 6)


def draught(b, name, t, c):
    for s in (-1, 1):
        u = t-(.07 if s < 0 else 0)
        a, p = pressure(u, -.02, .16, .57, .93), ease(u/.78)
        if name == "bandage":
            for k in range(2):
                w = pi*(.5*s+2.4*u)
                path = arc(0, 46-103*p+31*k, 65-18*p, 19, w-1.9, w+1.29, -.23)
                thread(b, path, 15, c, a)
                b.stroke(path[20:41], 4, RED[1], a)
        elif name == "vigor":
            for k in range(3):
                v = u-k*.085
                a = pressure(v, .0, .19, .47, .79)
                y = 48-147*ease(v/.78)+16*k
                thread(b, quad((70*s, y+41), (58*s, y), (16*s, y-7)), 17, c if k else GOLD, a)
        else:
            trail(b, quad((4*s, 51), (79*s, 46), (53*s, -73)), u, 9, c)
            for k in range(4):
                v = u-k*.065
                x = s*(51+22*sin(7*v+k*1.71))
                y = 65-173*v
                a = pressure(v, 0, .16, .44, .76)
                if name == "focus":
                    gilt(b, x, y, 1.57, (51-6*k)*a, c, a, .57)
                elif name == "blood":
                    thread(b, quad((x, y+45), (x+s*8, y+26), (x, y-15)), 18, RED, a)
                    bead(b, x, y, 9, RED, a)
                else:
                    bead(b, x, y, 15-2*k, c if k%2 else JADE, a)
    glints(b, t, c, 7)


def paper(b, x, y, angle, h, c, a, seal=True):
    """Folded ofuda, painted seal and contrasting upper free edge."""
    if h < 3:
        return
    def pt(u, v):
        return (x+h*(u*cos(angle)-v*sin(angle)), y+h*(v*cos(angle)+u*sin(angle)))
    for w, z, shade in ((.24, .54, INK), (.205, .5, c[1])):
        b.paint([pt(-w,-z), pt(w,-z), pt(w,z-.05), pt(-w,z)], shade, a)
    b.paint([pt(-.2,-.5), pt(.16,-.5), pt(-.18,.39)], c[2], a)
    if seal:
        gilt(b, *pt(0, -.09), pi/2+angle, h*.42, RED if c!=RED else GOLD, a, .47)
        b.shard(*pt(0, .29), angle, h*.26, h*.1, INK, a)
    else:
        b.shard(x, y, angle+pi*.5, h*.78, h*.15, c[0], a)


def rite(b, name, t, c):
    for s in (-1, 1):
        u = t-(.059 if s < 0 else 0)
        a, p = pressure(u, -.04, .21, .55, .91), ease(u/.8)
        x, y = s*(29+42*p), 55-127*p
        if name == "scroll":
            w = 54+9*cos(u*8)
            path = [(s*(w+10*sin(8*u+7*v)), 66-144*v) for v in (k/42 for k in range(43))]
            tip = trail(b, path, u, 39, SILK, 1., .36, .49)
            for k in (12, 19, 26, 33):
                gilt(b, *path[k], .32, 18*a, INK_MARK, a, .75)
            gilt(b, *tip, .11*s, 48*a, GOLD, a)
        elif name == "command":
            thread(b, quad((34*s, 76), (40*s, 11), (49*s, -63)), 9, GOLD, a)
            paper(b, s*(60+5*sin(8*u)), y*.52-13, s*(.19+.21*sin(8*u)), 79*a, RED, a)
            star(b, 49*s, -66, 14, SUN, a)
        elif name == "trance":
            trail(b, quad((s*13, 47), (s*113, 40), (s*52, -75)), u, 15, c)
            path = quad((68*s, 63), (12*s, 22), (57*s, -39))
            trail(b, path, u-.09, 10, SKY)
            bead(b, x, y, 14*a, c, a)
            star(b, x, y, 16*a, GHOST[2], a)
        elif name == "stick":
            trail(b, quad((s*22, 72), (s*34, 4), (s*74, -82)), u, 15, SOIL)
            for k in range(4):
                y = 44-51*p-14*k
                gilt(b, s*(32+16*p+5*k), y, s*.26, 41*a, JADE if k%2 else GOLD, a)
        else:
            if name == "prayer":
                path = arc(0, 6, 74, 55, .56*pi*s, -.5*pi*s, -.17)
                trail(b, path, u, 8, GOLD)
            for k in range(2):
                v = u-k*.13
                a, p = pressure(v, .0, .21, .47, .76), ease(v/.79)
                dx = s*(41+31*sin(3*p+k))
                y = 58-135*p+16*k
                turn = s*(.4*cos(4*v+k)+.22)
                paper(b, dx, y, turn, (62-15*k)*a, SILK if k else c, a)
    glints(b, t, c, 7)


INK_MARK = INK, 0x601E26, 0xB63B30


def defense(b, name, t, c):
    ripple(b, t, c if name != "mountain" else GOLD, 57, 103)
    for s in (-1, 1):
        for i in range(3):
            u = t-.062*i
            a = pressure(u, -.05, .18, .49, .84)
            p, f = ease(u/.34), ease((u-.39)/.45)
            x, y = s*(37+18*i+13*f), 68-p*(117-17*i)-40*f
            if name == "guard":
                x, y = s*(49+14*p+21*f-5*i), 37-84*p+32*i-34*f
                path = [(x+s*dx, y+dy) for dx,dy in
                        ((-19, -12), (16, -18), (24, 7), (7, 20), (-15, 16))]
                b.paint(path, INK, a)
                b.paint([mix((x,y), pt, .87) for pt in path], c[1], a)
                thread(b, quad(path[0], (x+23*s, y-23), path[2]), 7, GOLD, a)
                gilt(b, x, y, pi*.5, 24, c, a, .65)
            elif name == "mountain":
                top, base = (x, y-13), (x-s*18, 61)
                b.paint([base, (x-s*19,y+8), top, (x+s*21, y+29), (x+s*7, 68)], SOIL[0], a)
                b.paint([top, (x+s*17, y+27), (x+s*6, 54), base], SOIL[1], a)
                thread(b, quad(top, (x+9*s, y+26), (x-4*s, 53)), 9, GOLD, a)
            else:
                base = (s*(24+13*i), 72-35*f)
                path = quad(base, mix(base,(x,y),.5), (x,y))
                if name == "barricade":
                    thread(b, path, 25, c, a)
                    bead(b, x, y, 5, GOLD, a)
                else:
                    thread(b, path, 10, SOIL, a)
                    gilt(b, x, y-8, -1.57+s*.27, 45*a, IRON, a, .39)
        if name == "barricade":
            for i in range(2):
                y = 38-56*ease(t/.4)+26*i
                trail(b, quad((22*s, y), (67*s, y+17), (93*s, y+11)), t, 17, IRON)
    if name in ("barricade", "mountain"):
        fragments(b, t, 52, GOLD, 14, (0, 57), .53, .95, 1.48, .9)
    else:
        glints(b, t, GOLD, 6)


def spirit(b, name, t, c):
    if name == "falcon":
        pinions(b, t, c)
        trail(b, arc(0, 4, 85, 26, .63, 5.71, -.32), t, 7, SKY)
        return
    for s in (-1, 1):
        for k in range(3):
            u = t-.072*k
            p, a = ease(u/.84), pressure(u, -.02, .18, .48, .8)
            if name == "chant":
                x = s*(21+45*p+14*k)
                path = quad((x, 57-38*p), (x+37*s, 14-27*p), (x, -34-31*p))
                trail(b, path, u, 16, c if k%2 else FIRE)
                gilt(b, *path[-1], .8*s, 28*a, c, a)
            elif name == "hearth":
                x = s*(29+21*k)
                path = [(x+11*sin(6*v+7*t+k), 63-139*v+7*k) for v in (j/45 for j in range(46))]
                tip = trail(b, path, u, 25, c if k%2 else GOLD, .94)
                leaf(b, *tip, -pi*.5+s*.32, 25*a, FIRE, a)
            else:
                h = 49-24*k-61*p
                path = arc(0, h, 75-7*k, 27, 2.7*u+pi*s/2-2, 2.7*u+pi*s/2+.92, .39*s)
                thread(b, path, 17 if k==1 else 10, c if k%2 else SKY, .82*a)
                star(b, *path[-1], 10*a, c[-1], a)
    glints(b, t, c, 6)


if __name__ == "__main__":
    wanted = sys.argv[1:]
    for name, _, ms, width, n, size, _ in specs():
        if not wanted or name in wanted:
            flipbook(DEST, name, animate, ms, width, n, size, generator="recovery_effects")
