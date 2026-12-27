"""Bow signs, flights and impacts for the six archer hires.

Bake these strips with python -X utf8 -E tools/quiver_effects.py. Optional
names select individual strips. The shaft points left in texture space,
and the live camera orients a single textured plane along the real shot.
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from caller_effects import DEST, GOLD, JADE
from ink_effects import Brush, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import pressure, star
from mask_effects import gilt, leaf, thread
from pike_effects import plume
from pressure_effects import debris, ripple
from recovery_effects import bead, open_center, trail
from wild_effects import droplet, facet, point

HONEY = 0x682123, 0xF5940B, 0xFFF698
ONYX = 0x0C1023, 0x312944, 0xB8C5E9
IVORY = 0x411A35, 0xB8753B, 0xFFFFBD
PINE = 0x102C3B, 0x28794B, 0xC4F979
RUSSET = 0x411733, 0xB84215, 0xFFA84C
TIDE = 0x0C2045, 0x1766BC, 0xCDFBFF
SPRAY = 0x063358, 0x19ADC7, 0xF9FFFA
RED = 0x551730, 0xE9311A, 0xFFE470
FIRE = 0x881232, 0xFD6319, 0xFFF0BB
MINT = 0x033745, 0x04AA77, 0xA6FFD1
FROST = 0x153F55, 0x53D3CB, 0xF6FFFF


def stinger(b, t):
    """Stiff gold primaries spring away from the first hit."""
    u = ease(t/.58)
    for j in (-1, 1):
        p = point(-22-15*u, j*(14+14*u), j*(.41-1.01*u))
        a = pressure(t, -.09, .14, .38, .78)
        for i in range(4):
            ang = j*(.88-i*.23-.69*u)
            plume(b, p(-11-i*8, j*(i*6-8)), ang, 57-6*i, HONEY if i%2 else IVORY, a)
        line = quad((68, 0), (22, j*87), (-65, j*58))
        trail(b, line, t+.02, 16, HONEY, .91, .52, .23)
        trail(b, quad((44,23*j),(-10,j*76),(-57,j*38)), t+.04, 8, IVORY, .86, .5, .17)
        star(b, *p(-29, -12*j), 16, HONEY[2], a, -.45*t)
    trail(b, quad((92, -6), (-14, 8), (-103, -8)), t+.1, 10, GOLD, 1, .35, .11)
    debris(b, t-.06, HONEY, "spark", 8, pi, 2.46, 26)


def crosswind(b, t):
    """The second shaft leaves a high crossing wake and a low one."""
    u = ease(t/.57)
    for j in (-1, 1):
        line = quad((74, j*49), (-21, j*3), (-65, -j*73))
        tip = trail(b, line, t+.02, 23, HONEY, .95, .4, .12)
        star(b, *tip, 18, HONEY[2], pressure(t), j*.33)
        arcpath = arc(0, 0, 70+17*u, 48, -.8+j*1.9, .67+j*1.9, -.44)
        trail(b, arcpath, t-.07, 12, GOLD, .93)
        for i in range(2):
            plume(b, (j*(52+18*u), -j*(18+i*18+19*u)), i-.41-u, 41-i*7, IVORY,
                  pressure(t-.05*i, -.02, .23, .41, .74))
    debris(b, t-.1, HONEY, "spark", 10, -.34, 5.8, 24)


def hunter(b, t):
    for j in (-1, 1):
        trail(b, quad((68, 26*j), (-83, 11*j), (-36, -89*j)), t, 18, PINE, .98)
        trail(b, quad((-25, 3*j), (-59, 35*j), (-88, 41*j)), t-.04, 8, IVORY)
    for i in range(9):
        h = t-.021*(i%4)
        u = ease(h/.76)
        a = pressure(h, -.01, .14, .48, .86)
        angle = .72*i+.32*u
        r = 32+(44+10*sin(i*3.9))*ease(h/.49)
        x, y = polar(r, angle)
        y += 26*u*u-19*u
        leaf(b, x, y, angle+u*(i%3-1)*3.48, (34+14*(i%2))*a, PINE if i%3 else RUSSET, a)
    trail(b, quad((97, -18), (-22, 12), (-93, 4)), t+.08, 12, IVORY, .94, .35)
    star(b, -54, 5, 22, IVORY[2], pressure(t), t*.29)


def crest(b, x, y, j, t, a):
    """Backfolding white tips carried on the curl of the wave."""
    p = point(x, y, j*(.28-.86*ease(t/.72)))
    guide = [p(j*x0, y0) for x0, y0 in
             [(-37, 42), (-13, 34), (-9, 2), (3, -17), (24, -29),
              (46, -16), (29, -13), (37, 1), (23, -2), (12, 5), (12, 27), (2, 42)]]
    facet(b, guide, TIDE, a)
    thread(b, [p(j*x0,y0)for x0,y0 in [(-20,37),(-1,29),(1,2),(14,-16),(32,-18)]],
           10, SPRAY, a)
    thread(b, quad(p(-5*j,3), p(17*j,-36), p(38*j,-14)), 12, SPRAY, a)
    for i in range(5):
        bead(b,*p((10+7*i)*j, -20-9*sin(i*1.5)),5-i*.33,SPRAY,a)
    for i in range(3):
        droplet(b, *p(j*(29+6*i), -16+11*i), 5-i*.9, i*.44, SPRAY, a)


def ferry(b, t):
    ripple(b, t, SPRAY, 32, -.09, 101, 15, .28)
    for j in (-1, 1):
        u = ease((t+.02)/.63)
        a = pressure(t, -.08, .2, .41, .8)
        crest(b, j*(19+27*u), 9-40*sin(pi*u), j, t, a)
    trail(b, quad((88, 10), (15, 49), (-76, -21)), t+.05, 12, SPRAY, .88)
    debris(b, t-.055, SPRAY, "splash", 11, -1.6, 3.6, 22)


def bear(b, t):
    """Three broad curved cuts throw torn bark out beyond the shoulder."""
    for i in range(3):
        x = (i-1)*25
        u = t-.052*i
        trail(b, quad((27+x, -83), (10+x, -5), (-60+x, 54)), u, 24, RUSSET, .99, .4, .16)
        tip = trail(b, quad((26+x, -82), (8+x, -9), (-59+x, 57)), u+.02, 14, IVORY, 1, .38, .2)
        star(b, *tip, 13, IVORY[2], pressure(u), -.6)
    trail(b, quad((72, -43), (30, 39), (-40, 82)), t-.08, 11, RUSSET, .86)
    debris(b, t-.07, IVORY, "wood", 12, 2.9, 4.39, 32)


def shide(b, x, y, ang, w, a):
    p = point(x, y, ang)
    line = [p(w*u, w*v) for u, v in [(-8, -22), (5, -21), (1, -6), (12, -6),
                                     (7, 13), (16, 13), (12, 23), (-6, 21),
                                     (-3, 4), (-13, 4)]]
    facet(b, line, (0x372331, 0xFFECC8, PAPER), a)


def crater(b, t):
    ripple(b, t, RED, 43, .02, 101, 18, .24)
    for j in (-1, 1):
        h = t-(.06 if j==1 else 0)
        u = ease(h/.7)
        path = quad((j*8,29), (j*73,-3), (j*47,-90))
        trail(b, path, h, 22, FIRE, .97, .43, .12)
        shide(b, j*(34+28*u), 9-66*sin(pi*u), j*(.3+u*2.9), 1-.3*u, pressure(h))
        trail(b, quad((0,28),(j*81,42),(j*96,-28)), h+.07, 11, RED)
    debris(b, t-.025, ONYX, "stone", 10, -1.62, 3.7, 33)
    debris(b, t-.04, FIRE, "spark", 11, -1.74, 3.46, 31)


def shard(b, x, y, angle, w, a):
    p = point(x, y, angle)
    facet(b,[p(-w,0),p(-w*.32,-w*.32),p(w*.94,-w*.17),p(w*.54,w*.24),p(-w*.22,w*.31)],MINT,a)
    b.paint([p(-w*.38,-w*.18),p(w*.68,-w*.12),p(w*.07,w*.15)], FROST[2], a*.93)
    b.stroke([p(-w*.87,0),p(-w*.29,-w*.05),p(.54*w,-.08*w)],w*.08,FROST[2],a)


def greenstone(b, t):
    for i in range(8):
        j = -1 if i%2 else 1
        h = t-.032*(i%4)
        u = ease(h/.75)
        a = pressure(h, -.03, .21, .46, .79)
        theta = j*(i//2*.77+.34-.19*u)
        x, y = polar(17+57*ease(h/.51),theta)
        size = (25+11*(i%3==0))*(.48+.52*a)
        shard(b,x,y,theta+pi+j*.53*u,size,a)
        star(b,x+8,y-4,15,FROST[2],pressure(h,.13,.25,.34,.59),.34*t)
    for j in (-1,1):
        trail(b, arc(0,0,89,49,j*1.64-1.38,j*1.64+1.36,-.46),t,12,JADE)
    trail(b,quad((88,-18),(20,1),(-89,12)),t+.08,13,FROST,.9,.39,.11)


# Impact, fletching, metal, bow, contact lifetime and projected width.
ARROWS = {
    "daikyu": (stinger, HONEY, ONYX, GOLD, 398, 3.12),
    "hunter": (hunter, PINE, IVORY, RUSSET, 424, 3.01),
    "ferry": (ferry, TIDE, SPRAY, TIDE, 438, 3.02),
    "bear": (bear, RUSSET, IVORY, ONYX, 412, 3.20),
    "crater": (crater, FIRE, ONYX, RED, 440, 3.20),
    "greenstone": (greenstone, FROST, MINT, JADE, 431, 3.09),
}
FOLLOW = "afterwing"


def arrow(b, name, p, t, a, moving):
    """A slim split vane, dark core and a metal edge for each broadhead."""
    _, vane, metal, wood = ARROWS[name][:4]
    edge = {
        "daikyu": [(-81,0),(-38,-15),(-52,0),(-38,15)],
        "hunter": [(-80,0),(-59,-13),(-43,-12),(-48,7),(-54,13)],
        "ferry": [(-78,0),(-44,-14),(-51,-2),(-39,13),(-65,8)],
        "bear": [(-82,0),(-48,-22),(-32,-18),(-47,0),(-32,18),(-48,22)],
        "crater": [(-80,0),(-62,-15),(-41,-16),(-50,0),(-41,16),(-62,15)],
        "greenstone": [(-82,0),(-54,-19),(-41,0),(-54,19)],
    }[name]
    thread(b, [p(-58,0),p(6,0),p(71,0)], 13, IVORY, a)
    b.stroke([p(-41,-2),p(55,-2)], 3.6, PAPER, a, .1)
    facet(b, [p(*v) for v in edge], metal, a)
    thread(b, [p(-76,0),p(-54,0),p(-40,0)], 4, metal, a)
    for x in (-33, -26):
        thread(b, [p(x-1,-6),p(x+1,6)], 6, wood, a)
    for j in (-1,1):
        h = 17+sin(t*6+j)*2
        facet(b, [p(24,j*2),p(39,j*12),p(68,j*h),p(58,j*4)], vane, a)
        b.stroke([p(36,j*5),p(59,j*12)], 2, vane[2], a)
    if moving:
        star(b,*p(-65+31*ease(t/.65),-4),10,metal[2],pressure(t,.04,.23,.29,.62),.42+t)


def flight(b, name, t):
    _, vane, metal, wood = ARROWS[name][:4]
    for j in (-1,1):
        u = sin(6*t+1.4*j)
        if name=="ferry":
            thread(b,quad((-47,8*j),(36,j*(41+9*u)),(96,7*j)),10,SPRAY,.83)
            droplet(b,75,29*j+6*u,5,.24*j,TIDE,.88)
        elif name=="hunter":
            leaf(b,78,18*j+7*u,t+j*.47,33,PINE,.85)
        elif name=="bear":
            for k in (1,2):
                thread(b,quad((-27,6*j),(46,12*k*j),(82+12*k,14*k*j+u*4)),6,vane,.84)
        elif name=="crater":
            thread(b,quad((-53,6*j),(26,39*j+8*u),(83,j*(16+u*8))),10,FIRE,.87)
            gilt(b,92,j*(30+u*5),.21*j,21,GOLD,.86)
        elif name=="greenstone":
            shard(b,76+u*12,j*26,-.16*j,14,.9)
        else:
            plume(b,(68+u*10,j*22),j*(.58-t*.25),47,HONEY,.86)
    thread(b,quad((-4,0),(52,sin(t*7)*5),(107,0)),5,metal,.82)
    arrow(b,name,point(0,0,0),t,1,True)


def draw(b, name, t):
    """The gesture draws a bowstring. A later shot requires no second pose."""
    _, vane, metal, wood = ARROWS[name][:4]
    a = pressure(t,-.06,.19,.78,.95)
    u = ease(t/.78)
    x, y = 18+22*u, 82-14*u
    p = point(-9+u*8,0,-.46+.34*u)
    for j in (-1,1):
        tip = p(x,j*y)
        thread(b,quad(tip,p(-42+u*12,j*69),p(-19,0)),18,wood,a)
        thread(b,[tip,p(49+22*u,0)],6,metal,a)
        if name=="hunter":
            leaf(b,*p(x-17,j*y),j*.52,34,PINE,a)
        elif name=="ferry":
            droplet(b,*tip,8,j*.28,SPRAY,a)
        elif name=="crater":
            shide(b,*p(x-9,j*(y-14)),j*.44,.67,a)
        elif name=="greenstone":
            shard(b,*p(x-8,j*y),j*.29,19,a)
        elif name=="daikyu":
            plume(b,p(x-10,j*y),j*.67,42,vane,a)
        else:
            gilt(b,*tip,j*1.7,30,IVORY,a,.66)
    def along(v,w):
        return p(v-20+20*u,w)
    arrow(b,name,along,t,a,False)
    star(b,*p(42+22*u,0),14,vane[2],a,.32)


def paint(key,t,size):
    name,_,mode = key.partition("_")
    b = Brush(size)
    if mode=="flight":
        flight(b,name,t)
        return b.finish()
    if mode=="hand":
        draw(b,name,t)
    elif t<.95:
        (crosswind if name==FOLLOW else ARROWS[name][0])(b,t)
    # Preserve the face and most of the chest behind the gesture and impact.
    mask = open_center(b.sheet.width).point(lambda x:max(0,x-(255-x)*.25))
    b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"),mask))
    return b.finish()


def specs():
    for name,(_,_,_,_,ms,width) in ARROWS.items():
        yield name, ms, width, 15, 120, False
        yield name+"_hand", 763, 1.64, 12, 80, True
        yield name+"_flight", 530, 1.67, 12, 96, False
    yield FOLLOW, 427, 3.23, 15, 120, False


if __name__ == "__main__":
    only = set(sys.argv[1:])
    if only - {name for name,*_ in specs()}:
        raise SystemExit("Unknown effect name")
    for key,ms,width,n,size,hand in specs():
        if not only or key in only:
            flipbook(DEST,key,paint,ms,width,n,size,billboard=hand,generator="quiver_effects")
