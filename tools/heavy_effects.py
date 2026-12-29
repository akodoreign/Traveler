"""Hida iron, a Kaiu rolling trap, and Goro's paired stonebreakers.

Bake all seven single-quad strips with python -X utf8 -E tools/heavy_effects.py,
or give individual strip names. The spinning drum is the only projectile.
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from caller_effects import DEST, GOLD, JADE
from ink_effects import Brush, arc, ease, flipbook, quad
from kami_effects import pressure, star
from mask_effects import thread
from pressure_effects import debris, ripple
from recovery_effects import bead, open_center, trail
from wild_effects import facet, point

IRON = 0x0A182A, 0x294978, 0xA4DEFC
BRONZE = 0x411A31, 0xAB5228, 0xFFC66C
ICE = 0x12223C, 0x167CC1, 0xE1FFFF
OAK = 0x461932, 0x9F3725, 0xF99839
EMBER = 0x851D24, 0xFC521B, 0xFFF4AB
SLATE = 0x18142D, 0x565675, 0xE5DAC8
WRAP = 0x41172F, 0xC76438, 0xFFE9AC
SEA = 0x0C2A46, 0x008E92, 0xB3FFE1


def studs(b, p, w, a):
    """Forged octagonal head with staggered lines of brass studs."""
    def at(x, y):
        return p(w*x, w*y)
    def band(l, r, h, c):
        facet(b, [at(l, -h), at(r, -h), at(r+2, h), at(l-1, h)], c, a)
    thread(b, [at(36, 0), at(82, 0)], 14*w, BRONZE, a)
    outline = [(-67, -11), (-60, -18), (39, -13), (51, -7),
               (51, 7), (39, 13), (-60, 18), (-67, 11)]
    b.paint([at(x, y) for x, y in outline], IRON[0], a)
    b.paint([at(-61,-13), at(41,-9), at(42,3), at(-61,8)], IRON[1], a)
    b.stroke([at(-62,-12), at(-5,-11), at(37,-8)], 3.8*w, IRON[2], a, .08)
    band(-68,-60,14,IRON)
    band(-58,-52,18,BRONZE)
    band(32,39,13,BRONZE)
    band(44,50,10,IRON)
    for i in range(4):
        x = -43+21*i
        for y in (-16, 15):
            k = y*(1-.085*i)
            facet(b, [at(x-4,k), at(x-3,1.5*k), at(x+3,1.5*k), at(x+5,k)], IRON, a)
        for y in (-4,6):
            bead(b,*at(x+(4 if y<0 else -1),y),w*(4.7-.32*i),GOLD,a)


def wall(b, t):
    # A short overhead chop arrests sharply. The club recoils as chips rise.
    u, v = ease(t/.29), ease((t-.30)/.41)
    a = pressure(t,-.13,.08,.38,.68)
    x, y = 24-34*u+26*v, -67+60*u-26*v
    p = point(x,y,.14-.98*u+.43*v)
    for j in (-1,1):
        line = quad((35+17*j,-96),(28*j,-67),(-37+19*j,41))
        trail(b,line,t+.08,13 if j==1 else 6,ICE,.88,.32,.25)
    trail(b,quad((-9,-91),(-38,-35),(-82,40)),t+.02,14,GOLD,.89,.35,.22)
    ripple(b,t-.15,ICE,42,-.12,99,14,.24)
    debris(b,t-.09,SLATE,"stone",10,-1.93,3.91,29)
    debris(b,t-.17,GOLD,"sparks",8,-2.32,2.97,17)
    studs(b,p,1.02,a)
    star(b,*p(-48,0),27,ICE[2],pressure(t,.12,.23,.29,.47),-.37)


def rim(b, x, y, w, q, a, teeth=True):
    """A foreshortened wheel. The spokes rotate inside fixed brass edging."""
    def axis(phi, r):
        return x+w*.83*r*cos(phi),y+w*r*sin(phi)
    def ring(r):
        return arc(x,y,w*.83*r,w*r,0,tau)
    for r,c in [(1.02,IRON[0]),(.89,BRONZE[2]),(.83,BRONZE[1]),(.70,OAK[0]),(.62,OAK[1])]:
        b.paint(ring(r),c,a)
    for i in range(6):
        ang=q+tau*i/6
        if teeth:
            facet(b,[axis(ang-.17,.95),axis(ang-.10,1.18),
                     axis(ang+.08,1.16),axis(ang+.18,.93)],IRON,a)
        facet(b,[axis(ang-.11,.72),axis(ang+.12,.72),
                 axis(ang+.27,.17),axis(ang-.27,.17)],GOLD if i else ICE,a)
        bead(b,*axis(ang+.44,.82),.065*w,IRON,a)
    bead(b,x,y,.265*w,IRON,a)
    bead(b,x,y,.139*w,GOLD,a)
    b.stroke(arc(x,y,.76*w,.93*w,-2.76,-.51),.077*w,GOLD[2],a)


def roller(b,t):
    # Spin anticlockwise to travel to the left. The rim turns through
    # just under one spoke between exposures to avoid a wagon-wheel strobe.
    q = -.18-t*5.39
    for j in range(4):
        f = (j*.27+1.65*t)%1
        x, y = 18+84*f, 62-(23+9*j)*sin(pi*f)
        b.shard(x,y,-.32-.14*j,18-6*f,6,EMBER[2],1-f,BRONZE[0])
    for j in (-1,1):
        thread(b,quad((11,49*j),(66,j*(36+7*sin(t*6))),(106,30*j)),9,EMBER,.72)
    rim(b,-32,0,54,q,1)
    b.paint([(-32,-55),(27,-59),(27,59),(-32,55)],IRON[0])
    # Rolling staves on the top and bottom narrow as they turn away.
    for i in range(12):
        h = q+tau*i/12
        if cos(h)<0:
            continue
        lo,hi = sin(h-.25),sin(h+.25)
        facet(b,[(-34,lo*53),(27,lo*56),(27,hi*56),(-34,hi*53)],OAK,1)
    b.stroke(arc(-27,0,21,56,-pi/2,pi/2),7,IRON[0],1,.28)
    b.stroke(arc(-27,0,21,56,-pi/2,pi/2),3,IRON[2],1,.28)
    rim(b,25,0,57,q,1)
    thread(b,quad((-17,65),(21,76),(72,60)),7,GOLD,.85)


def drum(b,t):
    # The binding gives first. Two caps roll apart on short falling arcs.
    u=ease(t/.73)
    a=pressure(t,-.07,.13,.36,.76)
    ripple(b,t,EMBER,38,.03,102,15,.27)
    for j in (-1,1):
        x=j*(22+55*u)
        y=38-(50+17*j)*sin(pi*u)+24*u
        w=(32+4*j)*(1-.35*u)
        line=quad((0,39),(j*68,-63-30*j),(j*88,59))
        trail(b,line,t,11,EMBER,.8,.83,.19)
        rim(b,x,y,w,j*(.48+2.86*u),a,False)
        star(b,x-.52*w,y-.67*w,15,GOLD[2],a,-j*t)
    debris(b,t-.07,BRONZE,"wood",13,-1.48,3.74,36)
    debris(b,t-.16,EMBER,"spark",8,-1.3,3.22,17)
    for j in (-1,1):
        trail(b,quad((0,48),(j*63,35),(j*98,20)),t,13,GOLD,.91,.36,.22)


def fist(b,x,y,turn,w,j,a):
    """Folded fingers with bandaged thumbs and jade wrist bindings."""
    p=point(x,y,turn)
    def hand(u,v):
        return p(u*w,j*v*w)
    def plate(shape,c):
        facet(b,[hand(u,v) for u,v in shape],c,a)
    plate([(-30,-20),(-8,-32),(24,-27),(33,-12),(27,23),(-5,30),(-30,18)],WRAP)
    for i in range(4):
        dx,dy=((-2,0),(-7,0),(-4,-1),(1,-3))[i]
        z=-25+13*i
        plate([(-35+dx,z+4),(-29+dx,z-1),(-13,z),(-7,z+9),
               (-19,z+13+dy),(-32+dx,z+12+dy)],WRAP)
    plate([(-10,-28),(3,-35),(21,-29),(14,-17),(-3,-2),(-14,-7)],WRAP)
    for i in range(3):
        u=16+i*8
        plate([(u+7,-24),(u+15,-23),(u+7,20),(u-1,20)],JADE if i==1 else SEA)
    b.stroke([hand(-5,2),hand(6,5),hand(19,3)],4*w,WRAP[2],a,.23)


def fists(b,t):
    # Both fists close on the same frame. One split stone sends the
    # outer edges of the shock in opposite directions.
    u,v=ease(t/.24),ease((t-.32)/.41)
    a=pressure(t,-.09,.13,.34,.7)
    for j in (-1,1):
        x=62-38*u+32*v
        y=j*(56-24*u+24*v)-8
        angle=j*(.52-.31*u+.18*v)
        trail(b,quad((82,71*j),(62,31*j),(-31,24*j)),t+.09,15,SEA,.81,.31,.23)
        trail(b,quad((96,27*j-9),(49,18*j-12),(0,28*j-10)),t+.05,12,JADE,.86,.34,.26)
        fist(b,x,y,angle,.86,j,a)
    for j in (-1,1):
        line=quad((-15,0),(-59,37*j),(-58,77*j-5))
        trail(b,line,t-.12,13,JADE,.93,.44,.28)
        trail(b,quad((-21,0),(-27,57*j),(-8,73*j-6)),t-.18,7,SEA,.9,.4,.15)
    debris(b,t-.11,SLATE,"stone",9,pi,2.9,32)
    star(b,-32,0,25,JADE[2],pressure(t,.08,.22,.31,.5),-.26)


def signal(b,name,t):
    a=pressure(t,-.06,.23,.80,.95)
    u=ease(t/.73)
    if name=="wall":
        angle=-.68+1.67*u
        for j in (-1,1):
            line=arc(0,0,77,71,angle+1.64*j,angle+2.93*j)
            thread(b,line,13,ICE,a)
        studs(b,point(3,0,angle),1.15,a)
        star(b,*point(3,0,angle)(-72,-8),19,ICE[2],a,t)
    elif name=="drum":
        rim(b,0,1,68,-1.57*u,a)
        for j in (0,1):
            angle=pi*j-2.5*u
            line=arc(0,0,84,91,angle,angle+1.36)
            thread(b,line,13,EMBER,a)
            star(b,*line[0],13,EMBER[2],a,t)
    else:
        for j in (-1,1):
            turn=j*(.86-.63*u)
            fist(b,1,j*(55-11*u),turn,1.04,j,a)
            thread(b,arc(0,0,75,82,pi*j+t-.95,pi*j+t+.32),11,JADE,a)


CONTACTS = {
    "wall": (wall,437,3.42),
    "drum": (drum,431,3.21),
    "fists": (fists,419,3.30),
}


def paint(key,t,size):
    name,_,part=key.partition("_")
    b=Brush(size)
    if part=="flight":
        roller(b,t)
        # Keep a sliver of the second rank visible at the end of the roll.
        face=b.finish()
        fade=.93-.18*ease((t-.55)/.37)
        face.putalpha(face.getchannel("A").point(lambda x:x*fade))
        return face
    if part=="hand":
        signal(b,name,t)
    elif t<.95:
        CONTACTS[name][0](b,t)
    mask=open_center(b.sheet.width).point(lambda x:max(0,x-(255-x)*.23))
    if name=="wall":
        # Keep the studs on both shoulders. Reduce the fade beside the torso.
        edges=mask.width//9
        center=mask.resize((mask.width-2*edges,mask.height))
        mask.paste(255,(0,0,mask.width,mask.height))
        mask.paste(center,(edges,0))
    b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"),mask))
    return b.finish()


def specs():
    for name,(_,ms,width) in CONTACTS.items():
        yield name, ms, width, 15, 128, False
        yield name+"_hand", 763, 1.46, 12, 80, True
    yield "drum_flight", 530, 1.57, 14, 112, False


if __name__ == "__main__":
    only = set(sys.argv[1:])
    if only - {name for name, *_ in specs()}:
        raise SystemExit("Unknown effect name")
    for key, ms, width, n, size, hand in specs():
        if not only or key in only:
            flipbook(DEST, key, paint, ms, width, n, size, billboard=hand, generator="heavy_effects")
