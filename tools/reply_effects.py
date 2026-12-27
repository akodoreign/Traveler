"""Gendo's opponent answers. Bake with python -X utf8 -E tools/reply_effects.py.

One non-additive camera-facing sheet per response. The actor, words, damage
number and the moment the game reveals a weakness remain on their own clocks.
"""
from math import atan2, cos, pi, sin, tau
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import pressure, star
from mask_effects import gilt, thread
from recovery_effects import bead, open_center, trail
from wild_effects import point

DEST = EFX / "reply"
INDIGO = 0x180F4C, 0x4538C6, 0xF7F5FF
GLASS = 0x1D2956, 0x4CABC9, 0xEDFCFF
COIN = 0x5C240F, 0xF2AC25, 0xFFFFDE
CORD = 0x4D092C, 0xE42D23, 0xFF9B43
REED = 0x11333E, 0x2E9890, 0xF8FBEA
WATER = 0x0B244C, 0x078AD2, 0xD7FFFF
FOAM = 0x074971, 0x4FE4FB, 0xFFFEF6


def discern(b, t):
    """Two lacquered eyelids draw apart. A glint sweeps round the aperture."""
    see = ease(t/.26)
    lift = ease((t-.31)/.59)
    height = 7 + 47*see + 11*lift
    width = 45 + 45*ease(t/.18) + 9*lift
    a = pressure(t, -.07,.09,.50,.86)
    for j in (1, -1):
        # The upper lid runs with the gesture, the lower against it.
        x = j*width
        lid = [(x*cos(w), j*height*sin(w)**1.35 - 9*lift) for w in
               (i*pi/60 for i in range(61))]
        trim = int(20*lift+4*ease((t-.23)/.22))
        thread(b, lid[trim:61-trim], 14-2*j, INDIGO if j<0 else GLASS, a)
        hem = [(u, v+j*10) for u,v in lid[4:56]]
        trail(b,hem,t-.015,6,COIN,.93,.26,.35)
        for k in range(3):
            u = (k-1)*.64 + .12*sin(t*tau)
            w = pi*.5+u
            sx,sy = x*cos(w), j*(height*sin(w)**1.35+18) - 9*lift
            turn = atan2(j, -.72*j*u)
            gilt(b,sx,sy,turn,18-abs(1-k)*5,COIN,a*see,.52)
    for j in (-1, 1):
        angle = .14 + (j-1)*pi*.5 + 2.82*ease((t-.03)/.63)
        radius = 26 + see*22 + lift*8
        span = see*(2.16-1.66*lift)
        w = arc(0,-9*lift,radius,radius*.96,angle,angle+span)
        thread(b,w,13,COIN,a)
        star(b,*w[-1],16.7*a,COIN[2],a,.52+angle)
    # The two small facets leave in opposite directions.
    for j in (-1,1):
        x = j*(40+57*ease((t-.2)/.63))
        y = j*(22-51*ease(t/.72))
        gilt(b,x,y,t*pi*j,22,GLASS,pressure(t,.18,.36,.57,.94),.48)


def twine(b, line, a, tension):
    """Glints turn around dyed rope as it pulls free."""
    thread(b, line, 17, CORD, a)
    for i in range(4,len(line)-3,5):
        x,y = line[i]
        dx,dy = line[i+1][0]-x,line[i+1][1]-y
        if dx*dx+dy*dy < .3:
            continue
        gilt(b,x,y,atan2(dy,dx)-.98+tension*.32,13,COIN,a,.49)


def unbind(b, t):
    """A cord unwinds from the robe, frays at its split and drifts away."""
    pull = ease(t/.2)
    split = ease((t-.08)/.47)
    free = ease((t-.43)/.51)
    a = pressure(t,-.09,.10,.49,.85)
    for side in (-1,1):
        # Tension goes first at the inner end. Each turn springs sideways.
        start = (side*(8 + split*54 + free*27), 10 - 28*split - 32*free + side*6)
        end = (side*(69 + 14*pull + 12*free), 3 - side*(17-30*split) - free*22)
        path = quad(start,(side*(70-22*pull+45*split),70-42*pull+57*split),end,n=43)
        twine(b,path,a,split)
        curve = quad((side*(53+32*split),-7+27*split),(side*(54+58*split),43-89*split),
                     (side*(5+77*split),22-33*split-43*free))
        trail(b,curve,t,7.5,COIN,.98,.19,.41)
        for j in range(3):
            dx = side*((j-1)*13-14)
            dy = -24 + j*10 - free*8
            tendril = quad(start,(start[0]+dx,start[1]-6),
                           (start[0]+dx*.63,start[1]+dy))
            thread(b,tendril,8-j*.5,CORD if j!=1 else COIN,a*split)
    for i in range(9):
        h = t-.08-.045*(i%4)
        u = ease(h/.66)
        side = 1 if i%2 else -1
        x = side*(17+u*(34+11*(i%5)))
        y = 15-u*(46+11*(i%5)) + 13*sin(h*9+i)
        op = pressure(h,0,.14,.37,.74)
        gilt(b,x,y,i+side*h*4,21 if i%2 else 14,COIN if i%3 else CORD,op,.44)


def ginkgo(b, x, y, turn, size, roll, a):
    """Turn the two halves of a fan-shaped leaf independently."""
    if a < .01:
        return
    p = point(x,y,turn)
    fan = .22 + .78*abs(cos(roll))
    for side in (-1,1):
        q = lambda u,v: p(u*size,v*side*fan*size)
        rim = [q(.78,.09),q(.63,.27),q(.70,.33),q(.50,.48),q(.22,.59),
               q(.19,.51),q(.08,.57),q(-.17,.56),q(-.47,0),q(.33,0)]
        b.paint(rim, INK if side<0 else COIN[0],a)
        color = COIN[1] if side*cos(roll)<0 else 0xD56821
        b.paint([q(.63,.08),q(.41,.35),q(.17,.49),q(-.06,.45),
                 q(-.39,0),q(.26,0)],color,a)
        b.stroke(quad(q(-.48,.01),q(.21,.09),q(.52,.25)),2.1,COIN[2],a)
    b.stroke(quad(p(-.96*size,2),p(-.61*size,-1),p(-.25*size,0)),3.2,COIN[0],a)


def refuse(b,t):
    """A short courteous gust bends round the target and returns alone."""
    # Draw from right to left, circle the empty space, then trail back.
    path = quad((100,-24),(-32,89),(-72,21))
    path += quad(path[-1],(-105,-39),(-56,-31),31)[1:]
    path += quad(path[-1],(-7,-24),(-47,-6),19)[1:]
    trail(b,path,t,13.8,REED,.99,.51,.29)
    fringe = [(x*.84,y*1.19+9) for x,y in path]
    trail(b,fringe,t-.075,6.5,GLASS,.86,.44,.21)
    path = quad((-86,24),(-23,82),(72,2))
    trail(b,path,t-.07,8,COIN,.89,.5,.28)
    back = ease((t-.15)/.63)
    u = ease(t/.73)
    for i in (0,1):
        h = t-.11*i
        w = tau*(u+.19*i)
        x = 72-143*sin(pi*max(0.,u-.16*i)*.94)-11*i
        y = (32+10*i)*sin(w) + 11 - 15*back
        ginkgo(b,x,y,.5+w*.84+i,27-6*i,w*.91+i,pressure(h,-.06,.12,.52,.84))
    for j in range(4):
        u = ease((t-j*.032)/.85)
        x,y = polar(82-6*j,.36+u*2.9)
        gilt(b,x,.57*y+18,sin(u*pi)*2-j*.22,13,REED,pressure(t,.15,.31,.52,.84),.34)


def spill(b,t):
    """Water slides from the head dish in one heavy stream and a thinner one."""
    for side in (-1,1):
        delay = .055 if side>0 else 0.
        h = t-delay
        sx = 68 if side<0 else 43
        pts = [(side*(8+sx*(1-(1-u)**1.58)), -34-53*u+139*u*u)
               for u in (i/72 for i in range(73))]
        x,y = trail(b,pts,h,20 if side<0 else 13,WATER,1.,.53,.10)
        a = pressure(h,-.03,.12,.42,.57)
        bead(b,x,y,9.4 if side<0 else 7,FOAM,a)
        glint = [(x+side*11,y-6) for x,y in pts]
        trail(b,glint,h-.05,6,FOAM,.88,.50,.09)
        # The outer droplets lag behind the main lip.
        for j in range(4):
            w = h-j*.026
            u = ease(w/.6)
            x = side*(16+u*(sx-12+j*5))
            y = -35-29*sin(pi*u)+85*u*u-4*j
            a = pressure(w,.05,.17,.44,.65)
            bead(b,x,y,7-j*.86,FOAM,a)
        # Smaller impacts spring up from both puddles near the feet.
        for j in range(4):
            w = h-.41-.025*j
            u = ease(w/.41)
            x = side*(sx+7+(j-2)*22*u)
            y = 50 - (37+j*9)*4*u*(1-u)
            a = pressure(w,0,.085,.21,.44)
            bead(b,x,y,6,FOAM,a)
            if j==2:
                star(b,x,y,10,FOAM[2],a,pi/5)
    for i in (0,1):
        h = t-.40-.115*i
        ripple = ease(h/.38)
        a = pressure(h,0,.1,.2,.46)
        for j in (1,-1):
            path = arc(-9,49+i*5,43+43*ripple,5+12*ripple,
                       pi/2+.02+j*1.54,pi/2+3.1+j*1.54)
            thread(b,path,7.5-1.6*i,FOAM if i else WATER,a)


ART = {
    "discern": (discern,514,2.79,16,128),
    "unbind": (unbind,568,3.30,17,120),
    "refuse": (refuse,478,2.86,16,116),
    "spill": (spill,594,3.34,17,120),
}


def paint(name,t,size):
    b = Brush(size)
    if t < .95:
        ART[name][0](b,t)
    # Keep the face, the continuing gesture and the enemy's silhouette open.
    alpha = b.sheet.getchannel("A")
    mask = open_center(b.sheet.width).point(lambda x:max(0,x-(255-x)*.24))
    b.sheet.putalpha(ImageChops.multiply(alpha,mask))
    return b.finish()


def specs():
    for name,(_,ms,width,n,size) in ART.items():
        yield name,ms,width,n,size


if __name__ == "__main__":
    only = set(sys.argv[1:])
    if only - ART.keys():
        raise SystemExit("Unknown response")
    for name,ms,width,n,size in specs():
        if not only or name in only:
            flipbook(DEST,name,paint,ms,width,n,size,generator="reply_effects")
