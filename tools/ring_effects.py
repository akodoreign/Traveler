"""Baked contacts for the five Rings and the offensive items of Traveler.

python -X utf8 -E tools/ring_effects.py [castle quake ...]
Use one normally blended quad. A separate condition, if earned, can begin
after the spell leaves the target. These paintings never assert a result.
"""
from math import cos, pi, sin
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, SUN, arc, clamp, ease, flipbook, mix, polar, quad
from kami_effects import crystal, embers, flame, fragments, ground, pressure, star
from mask_effects import GOLD, TAU, fold, gilt, leaf, rock, thread
from recovery_effects import (FIRE, GHOST, GRASS, IRON, JADE, PETAL, RED, SILK, SKY, SOIL,
                              WATER, bead, glints, open_center, paper, ripple, trail)
from element_effects import FROST, knife, tongue, wheel

DEST = EFX / "rings"
RINGS = {
    "tide": "exchange fortune castle bond frost pool rise_water",
    "fire": "steel purity haste steps aura tail hunger mind ashes walking follow brand heaven rise_flame",
    "gust": "slumber deceive mirage vanish eye symbol wall jizo rise_air",
    "stone": "stagnation wheel will lamellar thunder grasp roots tremor curse prayer shelter crow emperor fracture quake prison strength rise_earth",
    "void": "essence course karma release suppress stillness",
    "item": "dust caltrops squall ichor strip stone arrow obsidian ink pearl shard smoke spring rosary bomb jade torch",
}
GLASS = 0x13213E, 0x355382, 0x6CC9F4, 0xEBFFFF
EMERALD = 0x002D29, 0x087454, 0x18CD9F, 0xDFFFAC
BRONZE = 0x351C20, 0xA45425, 0xF8B64B, 0xFFF4A6
NIGHT = 0x130D32, 0x593887, 0xCAB1FF
MIST = 0x113542, 0x7EAAB4, 0xE0F1E8
LIME = 0x004344, 0x03B085, 0xDEFF8F
BLUE = 0x0D2F71, 0x2388BF, 0xCEFFFF

# Short strikes for the statuses with a follow-up condition cue.
BRIEF = {"mind", "ashes", "slumber", "symbol", "stagnation", "grasp", "curse", "fracture",
         "quake", "smoke", "caltrops", "ink", "pearl"}
GROUND = {"steps", "walking", "haste", "stagnation", "roots", "grasp", "tremor",
          "quake", "caltrops", "shelter", "prison"}
WIDE = {"heaven", "castle", "steel", "purity", "tail", "mirage", "wheel", "emperor",
        "jizo", "will", "crow", "prison", "suppress", "karma", "bomb", "rosary", "obsidian"}


def specs():
    yield "repelled", earth, 488, 2.32, 14, 96
    brushes = dict(tide=water, fire=fire, gust=air, stone=earth, void=void, item=item)
    for family, names in RINGS.items():
        for name in names.split():
            if name.startswith("rise_"):
                yield name, rise, 772, 2.93, 16, 112
            else:
                width = 2.57 if name in WIDE else 2.41 if name in GROUND else 2.28
                ms = 530 if name in BRIEF else 578 if family == "item" else 647
                yield name, brushes[family], ms, width, 14, 96


def paint(name, t, size):
    b = Brush(size)
    if t < .96:
        action = next(row[1] for row in specs() if row[0] == name)
        action(b, name, t)
        # Keep the front of crossing ribbons translucent, with an ink edge
        # on the outside. Especially important on small or staggered figures.
        b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), open_center(b.sheet.width)))
    return b.finish()


def plume(b, x, y, angle, size, c, a):
    """A feather splits into barbs, following one long curved spine."""
    def point(u, v):
        return x+size*(u*cos(angle)-v*sin(angle)), y+size*(u*sin(angle)+v*cos(angle))
    leaf(b, x, y, angle, size, c, a)
    for j in range(3):
        u = -.04+j*.16
        thread(b, quad(point(u-.27,.35-j*.05), point(u-.11,.22-j*.04),
                       point(u,0)), .118*size, c, a)
    b.stroke(quad(point(-.7,.11), point(-.24,-.03), point(.4,-.01)), 3.7, c[2], a)


def spin(b, t, c, r=80, y=4, axes=2, tilt=0, ratio=.88, w=9, a=1):
    for i in range(axes):
        u = t*3.85+TAU*i/axes
        path = arc(0, y, r, r*ratio, u, u+5.18/axes, tilt)
        thread(b, path, w, c, a*pressure(t, -.06, .16, .54, .92))


def rise(b, name, t):
    # A pair of folded shoulders takes the shape of a different kami.
    c = dict(rise_water=BLUE, rise_flame=FIRE, rise_air=JADE, rise_earth=SOIL)[name]
    a, p = pressure(t, -.04, .21, .61, .9), ease(t/.76)
    ripple(b, t, c, 65, 94)
    y = 23-103*ease(t/.59)
    for s in (-1, 1):
        path = quad((28*s, 71), (96*s, 31), (54*s, y))
        trail(b, path, t, 22, c, a)
        for n in range(4):
            u = t-.048*n
            f, z = pressure(u, -.04, .24, .42, .8), ease(u/.66)
            x, h = (50+24*z-6*n)*s, 55-(123-22*n)*z
            if name == "rise_water":
                line = quad((22*s, 53), (104*s, 57-31*z), (x, h))
                thread(b, line, 16, c if n%2 == 0 else JADE, f)
                bead(b, x, h, 11*f, c, f)
            elif name == "rise_flame":
                tongue(b, x, h+32, 69*f, 9*s, t, f, s)
            elif name == "rise_air":
                plume(b, x, h, s*(-.71-.36*z), 55*f, c if n%2 else SILK, f)
            else:
                crystal(b, x, h+31, .48*s, 69*f, 14*f, BRONZE, f)
        # The mask opens above the hands as the wings spread. The brows,
        # cheek plates and crest unfold independently.
        v = pressure(t,.15,.36,.61,.88)
        x = (16+11*p)*s
        contour = [(0,y-16), (x*1.22,y-9), (x,y+15), (0,y+29)]
        b.paint(contour, INK, v)
        b.paint([(0,y-14), (x*1.09,y-8), (x*.91,y+9), (0,y+23)], c[1], v)
        b.paint([(x,y+5), (x*.84,y+14), (0,y+22)], c[0], v)
        gilt(b, x, y-11, -1.11*s, 44*v, GOLD, v, .38)
        b.shard(x*.59, y+1, -.39*s, 29, 16, c[0], v)
        b.shard(x*.59, y+1, -.39*s, 21, 7, PAPER, v)
        thread(b, quad((x*.47,y+14), (x*1.32,y+17), (x*1.95,y+38)), 9, GOLD, v)
    gilt(b, 0, y-13, pi*.5, 37*v, GOLD, v, .55)
    star(b, 0, y-16, 8*v, c[2], v, .13)
    glints(b, t, c, 6)


def water(b, name, t):
    a, p = pressure(t, -.04, .17, .54, .92), ease(t/.77)
    if name == "fortune":
        # Two pierced coins exchange places around the bearer.
        spin(b, t, WATER, 81, ratio=.74, tilt=-.34)
        for s in (-1,1):
            x, y = s*66*cos(t*4), s*56*sin(t*4)
            bead(b, x, y, 20*a, GOLD, a)
            b.shard(x, y, t*2, 16, 16, INK, a)
            star(b, x-9, y-14, 9, SUN, a)
        return
    ripple(b, t, BLUE)
    for s in (-1, 1):
        if name == "castle":
            for i in range(3):
                u = t-.049*i
                v = pressure(u, -.03, .21, .41, .78)
                x = (43+22*i)*s
                y = 44-(121-i*29)*ease(u/.43)
                thread(b, quad((x-15*s,63), (x+12*s,42), (x,y)), 25, BLUE, v)
                thread(b, arc(x,y+4,14,12,-pi*1.08,.7), 10, JADE, v)
                bead(b, x, y-14, 6, BLUE, v)
        elif name == "frost":
            for i in range(3):
                u = t-.077*i
                z = pressure(u, -.03, .27, .43, .76)
                crystal(b, s*(39+17*i), 51-27*p, s*(.1+.22*i), (103-17*i)*z, 14*z, FROST, z)
            glints(b, t, BLUE, 5)
        elif name == "pool":
            for i in range(3):
                ripple(b, t-.09*i, WATER if i%2 else SKY, 43-i*8, 110-24*i)
            x, y = s*(41+13*sin(8*t)), 52-133*p
            thread(b, quad((50*s,39), (x+27*s,19), (x,y)), 8, BLUE, a)
            bead(b, x, y, 11*a, JADE, a)
        else:
            # Heart of Mortality binds two cords. Sympathy unwinds them.
            line = [(s*(47+23*sin(7*t+8*v)), 68-137*v) for v in (i/48 for i in range(49))]
            trail(b, line if name=="bond" else line[::-1], t, 17, BLUE if s>0 else JADE)
            if name == "bond":
                trail(b, arc(45*s, -5, 28, 59, -.6, 5.2, .54*s), t, 11, PETAL)
                gilt(b, 42*s, 48-103*p, -.55*s, 31*a, GOLD, a, .62)
            else:
                for i in range(3):
                    u = t-.08*i
                    v = pressure(u, 0, .2, .42, .76)
                    pos = line[int(clamp(u/.67)*48)]
                    bead(b, *pos, 12*v, GHOST if i==2 else WATER, v)


def fire(b, name, t):
    a, p = pressure(t, -.05, .19, .5, .9), ease(t/.68)
    if name == "aura":
        spin(b, t, FIRE, 61+10*p, axes=5, ratio=.89, w=19)
        for i in range(7):
            x, y = polar(68+9*p, t*3.85+i*TAU/7)
            tongue(b, x, y+4, 34*a, 6, t, a)
    elif name in ("steel", "hunger"):
        # The two blades are tempered in opposite directions.
        for s in (-1, 1):
            d = 1 if name=="steel" else -1
            angle = s*(-1.12 if d>0 else .74)
            x, y = 55*s, (40-93*p)*d
            path = quad((x-.21*s*y, y+52*d), (x,y), (x+.28*s*y, y-53*d))
            thread(b, path, 24, IRON if d>0 else RED, a)
            knife(b, x, y, angle, 39*a, a)
            for u in range(3):
                tongue(b, x+s*9*u, y+44-14*u, 34*a, 7*s, t, a)
    elif name in ("haste", "steps", "walking"):
        ground(b, t, *FIRE, floor=23)
        for j in range(4):
            u = t-j*.077
            v = pressure(u, -.03,.16,.43,.72)
            h = 28-31*ease(u/.61)
            x = (1 if j%2 else -1)*(39+8*j)
            if name=="haste":
                trail(b, quad((x, 45), (x*1.6, -22), (x*.45, -60)), u, 14, GOLD if j < 2 else FIRE)
            elif name=="steps":
                w = j*.71 - t*2
                thread(b, arc(-11, h-j*11, 89, 32, w, w+1.96, -.46), 14, FIRE, v)
                leaf(b, x, h-j*11, w, 36*v, GOLD, v)
            else:
                tongue(b, x, 32-6*j, 79*v, -14, t, v)
                gilt(b, x, h, pi*.5, 51*v, FIRE, v, .52)
    elif name in ("tail", "follow"):
        # Draw one serpentine lash from the feet. The tip continues to travel
        # while the body of the lash lifts away.
        path = [(83*sin(7.9*z+.5), 74-157*z+13*cos(12*z)) for z in (i/90 for i in range(91))]
        x, y = trail(b, path, t, 23 if name=="tail" else 13, FIRE, 1., .74, .31)
        if name=="tail":
            for i in range(6):
                u = t-.051*i
                v = pressure(u, 0,.12,.45,.68)
                x, y = path[int(89*ease(u/.75))]
                gilt(b, x, y, -.8, 29*v, GOLD, v, .45)
        else:
            tongue(b, x, y+19, 53*a, 11, t, a)
            bead(b, x, y, 14*a, RED, a)
    elif name == "heaven":
        # A falling wreath of heavenly fire meets a narrow ring at the feet.
        for i in range(7):
            u = t-.04*i
            h = TAU*i/7
            x = 76*cos(h)
            f = pressure(u, -.08, .15, .43, .69)
            y = -81+128*ease(u/.56)+sin(h)*19
            flame(b, quad((x+13,-89), (x-15,y-24), (x,y)), 19, f)
            bead(b,x,y,9*f,GOLD,f)
        ripple(b, t-.2, FIRE)
    else:
        for s in (-1,1):
            if name == "purity":
                y = 39-109*p
                trail(b, quad((12*s,58), (122*s,43), (52*s,-76)), t, 19, FIRE)
                plume(b, 63*s, y, -.93*s, 51*a, SILK, a)
            elif name == "ashes":
                # A flame folds inward, cools, and breaks into black ash.
                tongue(b, s*(66-31*p), 43, 131*a*(1-.61*p), s*15, t, a)
                trail(b, quad((s*18,-86), (s*111,-61), (s*36,58)), t, 14, NIGHT)
            elif name == "mind":
                line = quad((s*71, 47), (s*98, -44), (s*30, -63))
                trail(b, line, t, 22, FIRE)
                fold(b, 48*s, -49+21*p, -1.57+s*.39, 2, 43*a, .39, RED, a)
                star(b, 41*s, -55, 14, GOLD[2], a)
            else:
                x, y = s*(42+26*p), 32-93*p
                paper(b, x,y, .33*s, 56*a, RED, a)
                tongue(b,x,y+27,63*a,11*s,t,a)
                trail(b, quad((8*s,51),(92*s,51),(x,y)), t,13, RED)
        if name=="ashes":
            fragments(b,t,318,NIGHT,20,(0,15),.78,.86)
    embers(b, t, 713, 9)


def eye(b, x, y, c, t, a):
    # The eye can close without a flash as the eyelids meet.
    width, rise = 42*a, 32*a*(1-ease((t-.45)/.36))
    for s in (-1,1):
        thread(b, quad((x-width,y), (x,y+rise*s), (x+width,y)), 12, c, a)
    bead(b, x+9*sin(8*t), y, rise*.33, c, a)


def air(b, name, t):
    a, p = pressure(t, -.05, .19, .53, .91), ease(t/.73)
    if name == "symbol":
        for s in (-1,1):
            fold(b, 0,0, -.84*s+(pi if s<0 else 0), 45, 61+30*p, .27, JADE, a)
            # A pair of writing strokes closes around the subject.
            trail(b, quad((s*77,-69), (s*27,16), (s*80,55)), t, 16, JADE)
        spin(b,t,SKY, 68+12*p, w=7, ratio=.91)
    elif name == "slumber":
        spin(b,t,SKY, 66, y=32-59*p, ratio=.35, tilt=.21, w=10)
        for k in range(5):
            u, angle = t-.053*k, 3*k+3*t
            x = 72*cos(angle)
            y = -89+134*ease(u/.8)+9*sin(angle)
            v = pressure(u, -.04,.23,.48,.77)
            plume(b,x,y,angle,46*v,SKY if k%2 else SILK,v)
    elif name in ("eye","vanish"):
        if name=="eye":
            eye(b, 0, 4-62*p, JADE, t, a)
            for s in (-1,1):
                trail(b, arc(0,0,85,65,(.28-s*.64)*pi,(1.09-s*.64)*pi), t, 10, GOLD)
        else:
            # Hold the eye above the brow. Strong lacquer against bright
            # grass keeps the gesture visible as the slash shuts the lid.
            y = -74-11*p
            h = 36*a*(1-ease((t-.43)/.35))
            x = 53*a
            for d in (-1,1):
                line = quad((-x,y), (0,y+d*h), (x,y))
                thread(b, line, 17, (INK,0x123456,PAPER), a)
            bead(b, 6*sin(8*t), y, h*.38, GOLD, a)
            b.shard(6*sin(8*t), y, 1.57, h*.61, 7, INK, a)
            trail(b, quad((-79,51),(-21,-51),(78,-96)), t-.04, 21, JADE)
            glints(b,t,MIST,7)
    elif name == "jizo":
        ripple(b,t,JADE)
        for s in (-1,1):
            trail(b, quad((s*13,49), (s*113,42), (s*61,-41)), t, 15, JADE)
            for i in range(4):
                angle = -1.44+s*(1.12-.28*i)
                fold(b, 29*s, 46-31*p, angle, 17, (51+12*p)*a, .16, SILK, a)
        bead(b, 0,-73,17*a,GOLD,a)
        star(b, 3,-75,15*a,SUN,a)
    elif name == "wall":
        for j in range(4):
            u = t-.055*j
            angle = (1.31 if j%2 else -1.31)
            p = ease(u/.68)
            trail(b, arc(0, 35-68*p, 72-7*j, 31, .1+3*u, 4.7+3*u, angle), u, 16, JADE if j%2 else MIST)
    else:
        # Two ghost profiles shed separate wisps, leaving the real face free.
        for s in (-1,1):
            x = s*(21+52*p)
            y = 11-53*p
            c = GHOST if name=="deceive" else MIST
            bend = .43*s if name=="deceive" else -.16*s
            path = arc(x,y,21,27,.4,5.83,bend)
            thread(b,path,12,c,.8*a)
            if name=="deceive":
                for turn in (-1,1):
                    b.shard(x+10*turn, y, -.41*turn, 14, 6, GOLD[2], a)
                gilt(b, x-14*s, y-24, .93*s, 38*a, JADE, a)
            trail(b, quad((s*22,63), (s*110,61), (x,y+26)), t, 21,c,.8)
            trail(b, quad((s*7,52), (s*61,38), (x-27*s,y+32)), t-.06, 10, JADE)


def scales(b, t, c, royal=False):
    # Laced plates rise from each hip and seat at the shoulders.
    for s in (-1, 1):
        for i in range(4):
            u = t-.038*i
            a = pressure(u, .0, .21, .47, .84)
            f, p = ease((u-.48)/.36), ease(u/.4)
            x = s*(43+18*p+19*f-i*5)
            y = 43-98*p+20*i-32*f
            base = [(x+s*dx,y+dy) for dx,dy in ((-24,-8),(14,-17),(21,9),(-10,20),(-20,12))]
            b.paint(base, INK, a)
            b.paint([mix((x,y),v,.84) for v in base], c[1], a)
            if not royal:
                b.paint([base[0],(x+9*s,y+5),base[2],base[3],base[4]], 0x3D202A, a)
                b.stroke(quad(base[4],(x,y+13),base[2]), 5, SILK[2], a)
            thread(b, quad(base[0],(x+13*s,y-17),base[2]), 7 if royal else 12, GOLD, a)
            for j in (-1,1):
                bead(b, x+7*j, y, 4 if royal else 6, RED if royal else GOLD, a)


def earth(b, name, t):
    a, p = pressure(t, -.04, .2, .5, .89), ease(t/.65)
    if name in ("emperor", "lamellar"):
        scales(b, t, RED if name=="emperor" else SOIL, name=="emperor")
        if name=="emperor":
            wheel(b, 0, -65, 31*a, t, a, GOLD, 7)
        else:
            ground(b, t, *SOIL, floor=54)
    elif name in ("tremor", "quake"):
        ground(b, t, *GOLD, floor=31)
        for i in range(6):
            w = i*pi/3+.39
            x = 94*cos(w)*ease(t/.46)
            y = 37+35*sin(w)*ease(t/.46)
            trail(b, quad((0,35), (x*.39-17,y+13), (x,y)), t, 11, SOIL, 1, .25, .16)
            if name == "quake":
                crystal(b,.85*x,y,.42*cos(w),a*(37+48*abs(cos(w))),14*a,BRONZE,a)
        fragments(b,t,381,SOIL,21,(0,29),1.14 if name=="quake" else .68,.92)
    elif name in ("wheel", "thunder"):
        n = 7 if name == "thunder" else 5
        for i in range(n):
            w = i*TAU/n-1.22+1.58*p
            c = GOLD if n==7 else (WATER, FIRE, JADE, SOIL, GHOST)[i]
            x,y = polar(73+8*p, w)
            if n == 7:
                thread(b, [(x*.61,y*.61), (x*.86-11,y*.86), (x,y), (x*1.19,y*1.19)], 12, GOLD, a)
            else:
                fold(b,0,0,w,47+9*p,87+14*p,.31,c,a)
                bead(b,x,y,9,c,a)
        spin(b,t,GOLD,63,ratio=.99,axes=n,w=7)
    elif name in ("grasp", "roots", "stagnation"):
        ground(b,t,*SOIL,floor=36)
        for s in (-1,1):
            if name=="stagnation":
                for i in range(4):
                    u = t-i*.052
                    v = pressure(u, -.02,.21,.42,.79)
                    rock(b,s*(74-9*i),-36+57*ease(u/.37)+12*i,s*u,39*v,SOIL,v)
            else:
                for i in range(3):
                    u = t-.05*i
                    line = quad((s*(92-16*i),54), (s*(45+13*i),12), (s*(27+19*i),-71+16*i))
                    if name=="roots":
                        trail(b, line[::-1], u, 17, SOIL)
                        leaf(b,*line[14],-1.2*s,29*a,GRASS,a)
                    else:
                        trail(b, line, u, 20, SOIL)
                        trail(b, quad(line[-1],(s*32,-79+16*i),(s*17,-41+16*i)),u-.18, 11, GOLD)
    elif name in ("curse", "fracture"):
        for s in (-1, 1):
            if name == "curse":
                # A stone weight falls, snapping a short chain taut.
                for i in range(5):
                    x = s*(54+6*sin(t*9+i))
                    y = -82+23*i+42*p
                    thread(b,arc(x,y,10,17,0,TAU,.3*s),9,IRON,a)
                rock(b, s*56, -3+67*p, -.38*s, 51*a, SOIL, a)
            else:
                for j in range(4):
                    u = t-j*.041
                    f = ease(u/.64)
                    x = s*(31+49*f-7*j)
                    y = -59+33*j+53*f
                    rock(b, x, y, s*(.31+f*2), 41*a, IRON, a)
                path = [(6*s,-78), (43*s,-29), (26*s,-18), (82*s,51)]
                thread(b,path,17,GOLD,a)
        if name=="fracture":
            fragments(b,t,223,SOIL,10,(0,14),.8,.92)
    elif name == "crow":
        for s in (-1,1):
            for i in range(5):
                u = t-.033*i
                v = pressure(u,-.04,.17,.43,.8)
                x, y = s*(48+29*p-7*i), 29-(104-20*i)*p
                plume(b, x, y, s*(-1.23+.19*i), 62*v, NIGHT if i%2 else IRON, v)
        glints(b,t,SKY,6)
    elif name == "repelled":
        # The seal failed. Cracks scatter out from the feet and never close.
        ground(b,t,*SOIL,floor=33,radius=91)
        for s in (-1,1):
            trail(b,quad((s*11,28),(s*47,68),(s*93,17)),t,14,SOIL,1,.26,.14)
        fragments(b,t,386,SOIL,15,(0,32),.51,.89)
    elif name in ("shelter", "prison"):
        # An open sanctuary takes the shape of a roof. The prison closes in.
        for s in (-1,1):
            for i in range(3):
                u = t-.064*i
                v = pressure(u,-.03,.21,.46,.81)
                if name=="shelter":
                    line = quad((s*7,-77), (s*62,-21+17*i), (s*94,-18+24*i))
                    trail(b, line, u, 19, SOIL if i==1 else GOLD)
                else:
                    crystal(b,s*(88-18*i),56,s*(.14-.46*p),(84+23*i)*v,15*v,GLASS,v)
        ground(b,t,*IRON,floor=53 if name=="prison" else 26)
    elif name == "prayer":
        for s in (-1,1):
            line = arc(0,3,79,73, s*.54*pi,-s*.49*pi)
            x, y = trail(b,line,t,14,GOLD)
            paper(b,x,y,.32*s,58*a,SILK,a)
        glints(b,t,GOLD)
    else:
        # Endurance raises one bright ridge, kami strength three.
        for s in (-1,1):
            for i in range(3 if name=="strength" else 1):
                u = t-.044*i
                v = pressure(u, -.08,.2,.47,.81)
                crystal(b,s*(47+19*i),56,.12*s,(129-22*i)*v,17*v,BRONZE,v)
            if name=="will":
                paper(b, 52*s, 57-121*p, .19*s, 58*a, RED, a)
        glints(b,t,GOLD)


def void(b, name, t):
    a, p = pressure(t, -.04,.2,.5,.92), ease(t/.74)
    if name=="course":
        path = [(s*79, 39*sin(4*s+t*3)-28*p) for s in (i/30-1 for i in range(61))]
        x,y = trail(b,path,t,12,GHOST)
        for j in range(5):
            star(b, *path[j*13+4], 13, SKY[2], pressure(t-j*.04), .23*j)
        gilt(b,x,y,.34,37*a,GOLD,a,.45)
    elif name=="karma":
        for s in (-1,1):
            # The two knots share a moving intersection.
            line = arc(s*41,0,47,58,4*t,TAU+4*t,.47*s)
            x,y = trail(b,line,t,13,GHOST if s==1 else GOLD)
            star(b,x,y,16*a,SUN,a)
    elif name=="stillness":
        for i in range(3):
            h = t-.062*i
            spin(b,h,SKY if i%2 else GHOST,86-14*i,42-121*ease(h/.84),2,0,.22,9)
        glints(b,t,SKY,5)
    else:
        inward = name == "suppress"
        spin(b,t,NIGHT,88 if inward else 65,0,3,-.29,.86,12)
        for i in range(7):
            w = i*TAU/7+2.71*t
            r = (98-59*p if inward else 33+56*p)
            x,y = polar(r,w)
            if name=="essence":
                bead(b,x,y,15*a,NIGHT,a)
                star(b,x,y,9*a,SKY[2],a)
            elif inward:
                fold(b,0,0,w,r-14,r+14,.19,GHOST,a)
                gilt(b,x,y,w,32*a,GOLD,a,.58)
            else:
                gilt(b,x,y,w,45*a,SKY,a,.33)
                trail(b,arc(0,0,r,r,w-1.14,w),t,7,GOLD)


def item(b, name, t):
    # Incoming from screen right. The attack is mirrored at contact when
    # the wielder is on the other side. Let debris carry past the target.
    a, p = pressure(t, -.06, .16, .51, .9), ease(t/.71)
    if name in ("dust","stone","jade","shard"):
        for k in range(3):
            x = -(55+19*k)*p
            y = 42-33*k+14*sin(t*6+k)
            star(b,x,y,(21-3*k)*a,SKY[-1] if name=="shard" else JADE[-1],a,t)
        c = LIME if name!="shard" else BLUE
        fragments(b,t,134,c,25 if name=="dust" else 12, (0,21), 1.1, .93)
        if name=="dust":
            for k in range(3):
                u = t-.045*k
                trail(b, quad((91,11*k),(-35,46-13*k),(-94,-76+27*k)),u,12,c,1,.36)
        else:
            for j in range(5):
                u = t-.035*j
                f = pressure(u, -.06, .19, .41, .76)
                w = (j-2)*.53-.39
                x, y = polar(88*p,w-1.81)
                if name=="stone":
                    rock(b,x,y,t*5+j,34*f,LIME,f)
                else:
                    crystal(b,x*.36,y*.36,w-.28,(77-8*j)*f,13*f,GLASS if name=="shard" else EMERALD,f)
            if name=="stone":
                trail(b, quad((84,-41), (-51,-71),(-74,28)),t,15,GOLD)
            if name=="jade":
                ground(b,t,*JADE,floor=45)
    elif name=="caltrops":
        for i in range(7):
            u = t-(i%3)*.042
            f = pressure(u, 0,.16,.59,.83)
            x = (i-3)*29*ease(u/.52)
            y = 14-46*sin(pi*clamp(u/.55))+27*(i%2)
            for j in range(3):
                w = j*TAU/3-u*4
                dx,dy = polar(11,w)
                gilt(b,x+dx,y+dy,w,25*f,IRON,f,.41)
            bead(b,x,y,7*f,IRON,f)
        ground(b,t,*IRON,floor=38)
    elif name in ("squall","smoke","spring"):
        c = dict(smoke=NIGHT,squall=JADE,spring=BLUE)[name]
        for j in range(3):
            u = t-j*.084
            v = pressure(u,-.03,.17,.43,.77)
            r = 32+56*ease(u/.58)
            y = 34-79*ease(u/.74)+14*j
            path = arc(-11,y,r,24,3.1*u,3.1*u+5.16,-.36)
            thread(b,path,16-2*j,c,v)
            if name == "smoke":
                x = -14-59*p+17*j
                b.halo((x,y),37*v,NIGHT[0],.54*v)
                thread(b,arc(x,y,21,19,1.4,5.89),14,MIST,.84*v)
            elif name=="spring":
                for k in (4,19,34):
                    bead(b,*path[k],9*v,JADE,v)
            else:
                leaf(b,*path[-1],u*7,36*v,GRASS,v)
        if name == "spring":
            fragments(b,t,126,c,16,(0,49),1.26,.83)
    elif name=="strip":
        for i in range(4):
            u = t-i*.04
            v = pressure(u, 0,.14,.48,.78)
            w = pi*i/2+u*3
            x,y = polar(24+56*p,w)
            paper(b,x,y,w,52*v,SILK,v)
            trail(b,arc(0,0,76,65,w-1.69,w),u,9,RED)
    elif name in ("arrow","obsidian"):
        c = LIME if name=="arrow" else NIGHT
        path = quad((98,-56), (0,-8), (-96,54)) if name=="arrow" else quad((89,65),(-33,13),(-69,-76))
        x,y = trail(b,path,t,21,c,1,.34,.08)
        if name=="arrow":
            tip = path[int(30*ease(t/.42))+5]
            gilt(b,*tip,-.48,43*a,JADE,a,.45)
            thread(b, quad((x+9,y-22),(x+20,y-13),(x+26,y)), 9, SILK,a)
        else:
            for i in range(3):
                u = t-.071*i
                trail(b,[(x+12*i,y-15*i) for x,y in path],u,10,GHOST,1,.32,.1)
        fragments(b,t,809,c,16,(-13,5),.83,.83)
    elif name in ("pearl","rosary"):
        c = GHOST if name=="pearl" else SKY
        spin(b,t,c,31+53*p,0,4,-.43,.61,9)
        count = 6 if name=="pearl" else 10
        for i in range(count):
            w = i*TAU/count-1.7*t
            x,y = polar(27+68*p,w)
            x,y = .9*x-13,y*(.62+.33*p)
            bead(b,x,y,(15 if i%2 else 11)*a,c,a)
            star(b,x-2,y-3,9*a,SUN,a)
            if name=="pearl":
                b.shard(x,y,w,17*a,14*a,NIGHT[0],a)
    elif name in ("bomb","torch"):
        for i in range(7 if name=="bomb" else 3):
            u = t-.047*i
            v = pressure(u, -.03,.17,.43,.74)
            w = (i-3)*.78+u*.4
            x, y = polar(59*ease(u/.5), w-1.57)
            if name=="bomb":
                flame(b,quad((3,12),(x*.67-13,y*.62),(x*1.68,y*1.68)),23,v)
                star(b,x,y,11*v,GOLD[2],v)
                rock(b,x*1.37,y*1.37,w,19*v,SOIL,v)
            else:
                tongue(b,x,32+i*11,121*v,-18,t,v)
        if name=="bomb":
            ground(b,t,*FIRE,floor=44)
            fragments(b,t,511,SOIL,22,(0,20),1.24,1.02)
        else:
            trail(b,quad((87,-24),(-5,-12),(-74,39)),t,19,SOIL,1,.28,.07)
        embers(b,t,71,11)
    else:
        # Ink flung across the victim catches fire. Ichor spatters outward.
        for i in range(8):
            w = i*TAU/8+.19
            x, y = polar((37+52*p)*(1-.21*(i%2)),w)
            x -= 10
            if name=="ink":
                y *= .68
                trail(b,quad((73,-20),(x-19,y+21),(x,y)),t,17,NIGHT,.89,.31,.17)
            else:
                trail(b,quad((0,24),(x*.73,y-24),(x,y)),t,15,RED,.93,.45,.18)
            bead(b,x,y,11*a,NIGHT if name=="ink" else RED,a)
            tongue(b,x,y+11,38*a,9,t,a)
        embers(b,t,78,10)


if __name__ == "__main__":
    requested = sys.argv[1:]
    for name, _, ms, width, frames, size in specs():
        if not requested or name in requested:
            flipbook(DEST,name,paint,ms,width,frames,size,generator="ring_effects")
