"""Brush animations for Support. Rebuild with python -X utf8 -E tools/caller_effects.py

The gesture, flight and contact play on the game's original clocks. Each
sequence is a single transparent quad. The caller points to screen left.
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import pressure, star
from mask_effects import gilt, leaf, rock, thread
from pressure_effects import debris
from recovery_effects import bead, open_center, ripple, trail
from wild_effects import facet, point

DEST = EFX / "caller"

CINNABAR = 0x480C1C, 0xEF2730, 0xFFE284
SCROLL = 0x412242, 0xDB9D61, 0xFFF7D5
GOLD = 0x602136, 0xF99531, 0xFFF39F
PLUM = 0x4B163B, 0xE12D73, 0xFFF0F1
LENS = 0x162039, 0x51BBCC, 0xFFFCE0
STONE = 0x301836, 0x9B4230, 0xFFC37A
JADE = 0x0A2D36, 0x12BF78, 0xCEFBB2
SPIRIT = 0x211334, 0x8858C9, 0xEEC6FF
SILK = 0x1D1439, 0x5BBECA, 0xE6FFFA
COAL = 0x551123, 0xEF3814, 0xFFA732
HONEY = 0xB22721, 0xF59917, 0xFFFCC2
CHILL = 0x152148, 0x43AFDE, 0xDBFFFF
PULSE = 0x3E123E, 0xCE1043, 0xFFCD90


def writ(b, x, y, turn, w, h, a):
    """Folded letter, strokes of ink and a vermilion seal."""
    p = point(x, y, turn)
    for scale, color in [(1.09, INK), (1, SCROLL[1]), (.89, SCROLL[2])]:
        u, v = scale*w, scale*h
        b.paint([p(-u, -v), p(u, -.86*v), p(.86*u, v), p(-u, .9*v)], color, a)
    for i in (-.54, -.16, .22):
        bottom = .32+(.18 if i < 0 else -.34)
        b.stroke([p(i*w, -.59*h), p((i+.06)*w, -.35*h), p((i-.06)*w, -.1*h),
                  p(i*w, .13*h), p((i-.02)*w, bottom*h)], w*.15, INK, a, .26)
    pos = point(*p(.4*w, .42*h), turn+.21)
    b.paint([pos(i*w*.25, j*w*.25) for i, j in [(-1,-1), (1,-1), (1,1), (-1,1)]], CINNABAR[1], a)


def letter(b, t):
    # A breaking cord releases separate sheets in opposite directions.
    f = ease(t/.47)
    a = pressure(t, -.08, .12, .44, .85)
    for i in (-1, 1):
        x, y = i*(26+31*f+22*t), i*(24-45*f)+23*t*t
        writ(b, x, y, i*(.13+.93*f-1.62*t*t), 26-7*f, 36-11*t, a)
        line = quad((23, 2), (i*69, i*71), (-i*83, i*61))
        trail(b, line, t-.045*i, 17, CINNABAR, 1, .36)
        trail(b, arc(0, 6, 62, 60, i*.04, i*2.62, .18), t-.08, 6, GOLD)
    for i in range(7):
        q = i*2.34
        r = 31+ease((t+.01)/.56)*(37+i*5)
        x,y = polar(r, q)
        gilt(b, x, y+12*t*t, q+7*t, 29*a, SCROLL if i%2 else CINNABAR, a, .44)
    star(b, -28, 25, 23, GOLD[2], pressure(t, 0, .18, .29, .49), .15+t)


def blossom(b, x, y, r, angle, a):
    for i in range(5):
        q = angle+tau*i/5
        u, v = polar(r*.52, q)
        p = point(x+u, y+v, q)
        edge = arc(0, 0, r*.55, r*.41, 0, tau, n=17)
        b.paint([p(u, v) for u,v in edge], PLUM[0], a)
        b.paint([p(u*.86, v*.84) for u,v in edge], PLUM[1], a)
        b.stroke(quad(p(-r*.4,0),p(-r*.12,-r*.39),p(r*.28,-r*.08)), r*.23, PLUM[2], a)
    bead(b, x, y, .21*r, GOLD, a)


def recall(b, t):
    # Plum blossoms sharpen into focus around an open lens.
    v = ease(t/.41)
    a = pressure(t, -.04, .11, .41, .85)
    for i in (-1, 1):
        p = 44+46*v
        line = quad((-p,-15), (-13,i*(32+71*v)), (p, -6))
        trail(b, line, t-.026*i, 14, LENS, 1, .32, .34)
        trail(b, arc(0,0,45,44,i*pi*.5+.64, i*pi*.5+3.05, .1-t), t-.06, 7, GOLD)
    for j in range(3):
        q = j*2.5+1.17+.63*ease(t/.55)
        x,y = polar(34+v*(19+9*j), q)
        blossom(b, x, y, (30-4*j)*a, q+.84*t, a)
    for i in range(9):
        q = i*2.51+.81*t
        r = 97-41*v+19*t
        leaf(b, *polar(r,q), q-5*t, 21*a, PLUM, a)
    star(b, 48, -19, 21*a, LENS[2], a, -.87+t)


def boulder(b, t, c):
    jade = c == JADE
    a = pressure(t, -.07, .11, .39, .86)
    v = ease(t/.56)
    # A diagonal split, then the two shoulders of the boulder fall away.
    for i in (-1, 1):
        q = i*(.06+1.32*v)
        x, y = i*(17+44*v), 16-41*v+105*t*t+9*i*v
        p = point(x, y, q)
        edges = [(-8,-43), (17,-30), (36,-6), (22,18), (-9,28), (-16,6), (-4,-15)]
        facet(b, [p(i*u,d) for u,d in edges], c, a)
        thread(b, [p(-8*i,-42),p(-4*i,-15),p(-16*i,6),p(-9*i,28)], 7*a, GOLD, a)
        trail(b, quad((8,12), (73*i,-6), (89*i,-38)), t-.025*i, 9, c, a, .27)
        for j in range(3):
            x,y = polar(24+v*(53+10*j), -1.5+i*(.36+.36*j))
            rock(b,x,y+75*t*t,.7*i+8*t,(31-5*j)*a,c,a)
    debris(b, t-.02, c, "stone", 12, -1.54, 3.67, 28)
    ripple(b,t,JADE if jade else GOLD,46,88)
    if jade:
        for j in range(4):
            q = -2.56+j*.68
            x, y = polar(28+40*v, q)
            gilt(b, x, y, q-.18, 71*a, JADE, a, .32)
            star(b, x, y, 14*a, JADE[2], a, j+t)


def helm(b, x, y, r, turn, a):
    # An Akodo ancestor seen through a horned war mask.
    q = point(x,y,turn)

    def p(u,v):
        return q(u*r,v*r)

    for i in (-1,1):
        thread(b, quad(p(.02,-.18),p(i*.84,-.12),p(i*.83,-1.09)), r*.24, GOLD, a)
        facet(b, [p(0,-.28),p(.57*i,-.57),p(i*.81,.25),p(i*.45,.31),p(i*.18,.86),p(0,.64)], SPIRIT, a)
        thread(b, quad(p(.06*i,.11),p(.42*i,-.13),p(.67*i,.02)), r*.16, SILK, a)
        gilt(b, *p(i*.32,.46), turn+pi*.5, r*.41, SILK, a, .34)
    gilt(b, *p(0,-.36), turn+pi*.5, .84*r, GOLD, a, .57)


def ancestor(b,t):
    a = pressure(t,-.05,.15,.42,.84)
    v, drift = ease(t/.37), ease((t-.27)/.58)
    for i in (-1,1):
        line = quad((73,-43),(i*95,15),(-12+i*42,89))
        trail(b,line,t-.03*i,28,SPIRIT,a,.48)
        trail(b,line,t-.02-.03*i,9,SILK,a,.39)
    helm(b,66-11*v,-23-36*drift,43-13*drift,-.16-.2*v,a)
    # Blade follows the apparition, cutting down through the left edge.
    p = quad((72,-16),(-20,-75),(-82,64))
    trail(b,p,t,24,SILK,1,.31,.34)
    trail(b,quad((50,-29),(-18,-33),(-93,44)),t-.116,12,GOLD,1,.28,.2)
    star(b,-57,23,19*a,SILK[2],a,.8+t)
    for i in range(5):
        u = t-.017*i
        x,y = polar(40+ease(u/.63)*54,2.9+.33*i)
        gilt(b,x,y,i-6*t,23*a,SILK,a,.46)


def ember(b, x, y, size, turn, t, a):
    # A curled tongue of flame with the hot core low in the bowl.
    p = point(x,y,turn)
    sway = .26*sin(8*t)
    for scale,c in ((1,COAL),(.57,HONEY)):
        s = size*scale
        path = [p(u*s,v*s) for u,v in [(-.46,.21),(-.48,-.22),(-.22,-.07),
            (-.23+sway,-.68),(-.13+sway,-1.04),(.14+sway,-.42),
            (.27,-.57),(.48,-.28),(.53,.21),(.31,.54),(-.11,.61)]]
        facet(b,path,c,a)
    star(b,*p(-.05*size,.15*size),size*.29,HONEY[2],a,.28+t)


def cupped(b,t):
    a = pressure(t,-.05,.14,.38,.81)
    v = ease(t/.39)
    for j in (-2,-1,1,2):
        u = t-.021*(j+2)
        q = .56*j+.28*sin(j*3+6*u)
        r = 28+37*ease((u+.08)/.46)
        x,y = polar(r,pi*.5-q)
        y -= 10+47*u*u
        k = pressure(u,-.05,.12,.31,.75)
        ember(b,x,y,(33+5*cos(j))*k,q*.45,u,k)
    for i in (-1,1):
        trail(b,quad((i*21,55),(i*104,22),(i*(35-23*v),-68)),
              t-.034*i,13,COAL,1,.39,.21)
        trail(b,arc(0,1,76,60,1.6,1.6-i*1.83),t-.06,11,HONEY,1,.34,.32)
        ember(b,i*(45+13*v),13-23*v-57*t*t,36*a, -.15*i, t+.11*i,a)
        ember(b,i*(32+8*v),28-53*v,27*a,.21*i,t,a)
    debris(b,t,HONEY,"flake",12,-1.57,3.94,19)
    ripple(b,t,HONEY,48,83,.93)


def karasu(b,t):
    # Five fingers stamp a jade palm into a shower of long crystal splinters.
    a = pressure(t,-.03,.11,.32,.76)
    v = ease(t/.43)
    p = point(53-21*v,-3,-.13-.15*v)
    for i in range(5):
        q = -2.49+i*.5
        length = (37+27*v)*(1-.08*(i-2)**2)
        x,y = polar(length,q)
        u,w = polar(19,q)
        path=quad(p(u,w),p(.83*x,.58*y),p(x,y))
        thread(b,path,16-3*v,JADE,a)
    for i in (-1,1):
        trail(b,arc(15,8,37,31,1.46,1.46+3.1*i),t,19,JADE,1,.3,.32)
    for i in range(8):
        u = t-.017*(i%3)
        q = i*.77+.36
        r = 18+ease(u/.72)*(55+17*sin(4.56*i))
        x,y = polar(r,q)
        k = pressure(u,.01,.23,.4,.87)
        gilt(b,x,y,q+.53*u,47*k,JADE,k,.35)
        if i%3==0:
            star(b,x,y,14*k,JADE[2],k,q+t)


def blood(b,t):
    # A pair of pressure points. The scarlet lines pull inward and
    # cold branches run out again along the same meridians.
    for j in (-1,1):
        u = t-.038*j
        a = pressure(u,-.06,.1,.37,.76)
        end = (j*31,j*20)
        trail(b,quad((97,j*18),(47,j*68),end),u,16,PULSE,1,.27,.23)
        bead(b,*end,12*a,PULSE,a)
        star(b,*end,19*a,HONEY[2],a,t)
        for i in range(3):
            q = -.81+.72*i+(pi if j<0 else 0)
            p = point(*end,q)
            v = ease((u-.12-.025*i)/.35)
            k = pressure(u,.06,.27,.52,.87)
            if v<.035:
                continue
            width = (52+7*i)*v
            thread(b,[p(0,0),p(.48*width,2),p(.55*width,-5),p(width,-6)],13,CHILL,k)
            for s in (-1,1):
                path = quad(p(.43*width,1),p(.63*width,2),p(.84*width,18*s*v))
                thread(b,path,7,CHILL,k)
            gilt(b,*p(width,-6),q,24*k,CHILL,k)
    trail(b,arc(3,0,68,64,1.41,3.96),t-.09,9,CHILL)


CONTACTS = {
    "letter": (letter, SCROLL, 423, 2.94),
    "earth": (boulder, STONE, 443, 3.10),
    "raised": (boulder, JADE, 443, 3.10),
    "ancestor": (ancestor, SPIRIT, 452, 3.27),
    "cupped": (cupped, COAL, 428, 2.92),
    "recall": (recall, PLUM, 436, 2.90),
    "karasu": (karasu, JADE, 416, 3.05),
    "blood": (blood, PULSE, 411, 2.86)
}
FLIGHTS = {"earth": 1.91, "raised": 1.96, "ancestor": 2.15, "cupped": 1.87, "karasu": 2.01}


def charge(b,name,c,t):
    a = pressure(t,-.02,.17,.73,.98)
    r = 82-29*ease(t/.72)
    if name == "letter":
        writ(b,0,0,-.35-.5*t,33*a,47*a,a)
        c = CINNABAR
    elif name == "recall":
        blossom(b,0,0,43*a,-.4+t,a)
    elif name in ("earth","raised"):
        rock(b,0,9-22*t,.3+1.3*t,72*a,c,a)
        for j in range(3):
            q = .45+1.96*j+4*t
            rock(b,*polar(r-1,q),q,26*a,c,a)
    elif name == "ancestor":
        helm(b,0,-18*t,45*a,-.3+.5*t,a)
    elif name == "cupped":
        ember(b,0,7,57*a,.02,t,a)
    elif name == "karasu":
        for j in range(-2,3):
            q = -1.51+j*.67
            gilt(b,*polar(38,q),q,45*a,JADE,a,.48)
    elif name == "blood":
        for j in (-1,1):
            x,y = polar(j*(32-11*t),.42)
            bead(b,x,y,16*a,PULSE,a)
            star(b,x,y,23*a,CHILL[2],a,.47+t)
    for i in (-1, 1):
        if name == "letter":
            arcpath = quad((101*i,-36*i), (64*i,86*i), (-65*i,30*i))
            trail(b, arcpath, t-.034*i, 19, c)
            continue
        if name == "blood":
            arcpath = quad((102*i,62*i), (31*i,-73*i), (23*i,10*i))
            trail(b, arcpath, t-.032*i, 13, CHILL)
            continue
        q = 3.8*t+i*pi*.5
        height = r*(.41 if name in ("earth","raised") else .88)
        line = arc(0,0,r,height,q,q+2.57,-.24)
        thread(b,line,16*a,c,a)
        star(b,*line[38],11*a,c[2],a,q)


def bolt(b, name, c, t):
    # The engine aims a single left-facing quad along the existing curve.
    if name in ("earth", "raised"):
        if name == "earth":
            for i in range(6):
                q = 5*t+2.39*i
                x, y = 6+15*i, (32+4*i)*sin(q)
                rock(b, x, y, q+2*t, 28-2.5*i, c)
                thread(b, quad((x-15,y), (x,y+14), (x+29,y-8)), 9-i, GOLD, .7)
        else:
            for i in (-1, 0, 1):
                q = i*(.51-.27*t)
                gilt(b, 26+13*cos(i*2+t*7), 38*i, q, 95, c, .93, .19)
                star(b, 25+14*i, 27*i, 9, c[2], .94, t*3)
        rock(b, -28, 0, -3*t, 103, c)
        if name == "raised":
            star(b, -54, -9, 15, JADE[2], .8, .4-t)
            gilt(b, -6, -13, 1.39, 37, JADE)
    elif name == "ancestor":
        for i in (-1, 0, 1):
            q = 6*t+2*i
            line = quad((-18, 12*i), (38, 62*i+24*sin(q)), (102, 9*i+22*cos(q)))
            thread(b, line, 21-5*abs(i), SPIRIT)
            thread(b, line[8:], 8, SILK)
        helm(b, -28, 3*cos(6*t), 54, -.37+.1*t, 1)
        trail(b, quad((94,11), (26,87), (-72,22)), .18+.4*t, 12, SILK)
    elif name == "cupped":
        for i in (-1, 1):
            path = quad((-36, 8*i), (13, i*(78-24*t)), (99-14*t, i*(14+12*sin(8*t))))
            thread(b, path, 26-7*t, c)
        ember(b, -26, 0, 64, 1.54, t, 1)
        for i in range(6):
            gilt(b, 18+14*i, 46*sin(5*t+3.87*i), -.07, 24-i, HONEY, 1, .44)
    elif name == "karasu":
        close = ease((t-.19)/.75)
        for j in (2, 1, 0, -1, -2):
            q = (.44-.56*close)*j
            x, y = -39+13*abs(j)+9*sin(4*t+j), (30-16*close)*j
            thread(b, quad((x,y), (32,y+27*j), (94,6*j)), 9, JADE, .8)
            gilt(b, x, y, q, 101-20*abs(j), JADE, 1, .34)
        star(b, -33+37*t, -17, 16, JADE[2], .86, -.5+t)


def paint(key,t,size):
    b = Brush(size)
    name, _, mode = key.partition("_")
    brush,c = CONTACTS[name][:2]
    if mode == "flight":
        bolt(b,name,c,t)
    elif mode == "hand":
        charge(b,name,c,t)
    elif t < .95:
        if brush == boulder:
            brush(b,t,c)
        else:
            brush(b,t)
        # Small bodies share this point with damage and condition cues.
        mask = open_center(b.sheet.width).point(lambda a: max(0, a-(255-a)*.21))
        b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"),mask))
    return b.finish()


def specs():
    for name,(_,_,ms,width) in CONTACTS.items():
        yield name,ms,width,14,128,False
        yield name+"_hand",763,1.41,12,80,True
    for name,width in FLIGHTS.items():
        yield name+"_flight",530,width,11,96,False


if __name__ == "__main__":
    only = set(sys.argv[1:])
    if only - {name for name,*_ in specs()}:
        raise SystemExit("Unknown effect name")
    for key,ms,width,n,size,hand in specs():
        if not only or key in only:
            flipbook(DEST,key,paint,ms,width,n,size,billboard=hand,generator="caller_effects")
