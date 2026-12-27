"""Native fire marks for Ember Palm, Hanabi + Rice Wine and Ember Charm.

Bake with python -X utf8 -E tools/kiln_effects.py. Each gesture, shot or
impact is a single alpha-blended particle. The shot faces left before the
camera's rotation. No random draws, extra lights or runtime textures.
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import pressure, star
from mask_effects import gilt, thread
from recovery_effects import bead, open_center, trail
from wild_effects import point

DEST = EFX / "kiln"
RED = 0x580A37, 0xEA2516, 0xFFB22B
FORGE = 0x951335, 0xFF6617, 0xFFF69D
GOLD = 0x68202D, 0xFF9D15, 0xFFFFD2
STEEL = 0x120B2B, 0x535673, 0xDEEDF5
COPPER = 0x44172F, 0xCB4E26, 0xFFE381
PLUM = 0x501039, 0xDE255A, 0xFFD484
TEAL = 0x07305C, 0x05C2C5, 0xEDFFEE


def coal(b, x, y, r, turn, a):
    """Two hot seams on a turning lump of black clinker."""
    if a < .01:
        return
    p = point(x, y, turn)
    hull = [p(*polar(m*r, j*tau/7)) for j, m in enumerate((1, .9, 1, .72, 1, .77, .89))]
    for i, color in enumerate((0x29142D, 0x601438, 0x391031, 0x1F102A, 0x8E1934, 0xBF3729, 0x49142F)):
        b.paint([hull[i], hull[(i+1)%7], (x,y)], color, a)
    for j in (2, 5):
        b.paint([hull[j], p(-.2*r,.14*r), hull[j-1]], RED[1], a)
        thread(b, [hull[j], p(.11*r,-.02*r), hull[j-2]], r*.49, FORGE, a)
    b.shard(x, y, .72+turn, r*1.2, r*.61, GOLD[1], a, PAPER)


def flame(b, x, y, turn, length, breadth, tilt, a):
    """A curved flame with two wind-torn tips and a trailing notch."""
    if a < .01 or length < 2:
        return
    p = point(x, y, turn)

    def path(scale, shift):
        return [p(length*(u*scale+shift),
                  breadth*(v*scale + tilt*u*(1-u)*2.6))
                for u,v in ((0,0),(.12,-.33),(.45,-.48),(.33,-.27),
                            (.78,-.38),(.68,-.22),(1,.04),(.56,.17),
                            (.7,.38),(.36,.5),(.1,.32))]
    for c,s,z in ((INK,1.05,-.025),(RED[0],1,0),(RED[1],.89,.05),(FORGE[1],.69,.07)):
        b.paint(path(s,z), c, a)
    b.stroke(quad(p(0,0),p(.41*length,tilt*.81*breadth),p(.76*length,tilt*.26*breadth)),
             .29*breadth,FORGE[2],a)


def sparks(b, t, count, turn, span, radius, fall, color):
    for i in range(count):
        h = t-.055*(i%4)
        u = ease(h/.72)
        a = pressure(h, .04, .24, .45, .74)
        if not a:
            continue
        angle = turn + span*((i+.25)/count-.5)
        x,y = polar(18+(radius+10*sin(i*5.6))*u,angle)
        gilt(b,x,y+fall*u*u,angle-u*.49,17+6*cos(i*2.5),color,a,.46)


def palms(b, t):
    """Five flames press in together and peel up like opened fingers."""
    u = ease((t+.04)/.5)
    for j in (-1,1):
        thread(b, arc(-3,10,38+25*u,26+25*u,.06+j*1.7-.92,.06+j*1.7+.92,-.43),
               17-10*u,RED,pressure(t,-.08,.11,.26,.52))
    for i,angle in enumerate((-3.26,-2.38,-1.72,-1.14,-.47)):
        h = t - abs(i-2)*.025
        f = ease((h+.09)/.47)
        a = pressure(h,-.07,.16,.39,.81)
        turn = angle-.17+.26*f
        x,y = polar(13+39*f,turn)
        length = (56-7*abs(i-2))*(1-.34*ease((h-.48)/.3))
        flame(b, x, y+11-13*f, turn+.2*f, length, (18+16*f)*a,
              .88*sin(7*h+.8*i), a)
        if i%2==0:
            star(b,x,y+13-18*f,14,FORGE[2],a*.9,.7*i)
    # Pressure leaves the palm heel in two strokes, then lifts off the floor.
    for j in (-1,1):
        trail(b,quad((66,28*j+5),(-25,72*j+24),(-76,21*j+1)),t+.06,13,FORGE,.94,.28,.08)
    sparks(b,t-.01,12,-1.65,5.9,74,12,GOLD)


def palm_hand(b, t):
    """Four fingers of fire and one low, opposed thumb above a dark wrist."""
    a = pressure(t,-.04,.21,.71,.95)
    u = ease(t/.66)
    p = point(-1,8-9*u,-.34+.42*u)
    # The joints separate as the hand opens. Keep the fingertips distinct
    # when the same texture shrinks down to the coal on arrival.
    palm = [p(x,y) for x,y in ((-27,65),(-32,41),(-46,17),(-43,-25),
                                (41,-30),(40,12),(25,44),(24,64))]
    b.paint(palm,INK,a)
    b.paint([p(x,y) for x,y in ((-18,60),(-42,8),(-33,-22),(38,-22),
                               (37,9),(19,53))],RED[0],a)
    for i in range(4):
        w = (i-1.5)
        x = w*22
        turn = -pi*.5+w*(.08+.09*u)
        h = (61,76,68,49)[i]+6*sin(7*t+.83*i)
        flame(b,*p(x,-13),turn-.34+.42*u,h,21,.41*sin(t*7+i),a)
        thread(b,[p(x,-34),p(x,-1),p(x*.65,42)],11,RED,a)
    flame(b,*p(-23,37),-2.08-.55*u,65,27,-.21,a)
    thread(b,quad(p(-70,-4),p(-40,8),p(-18,58)),11,GOLD,a)
    thread(b,quad(p(-12,59),p(45,41),p(38,-18)),15,COPPER,a)
    coal(b,*p(-2,6),24,.55-u,a)
    thread(b,[p(-29,66),p(0,56),p(35,46)],13,FORGE,a)


def palm_flight(b, t):
    # A blunt leading edge. Five individual trails fold back toward Haku.
    for j in range(-2,3):
        v = sin(2.9*tau*t+j*1.6)
        x = -60+abs(j)*17
        flame(b,x,17*j,.09*j,139-22*abs(j)+6*v,27-abs(j)*3,.54*v,1)
        gilt(b,x+91+5*v,24*j+v*6,.14*j,19,GOLD,.86)
    thread(b,arc(12,0,76,55,2.04,4.24),22,RED)
    thread(b,arc(8,0,68,51,2.16,4.11),13,GOLD)
    coal(b,-46,0,19,t*4.3,.98)

def twist(b, x, y, turn, size, a):
    """Two alternating bands of iron grip the coal."""
    p = point(x,y,turn)
    for j in (-1,1):
        thread(b,quad(p(-.9*size,-j*.68*size),p(-.5*size,j*1.55*size),p(1.17*size,0)),
               size*.35,STEEL,a)
    coal(b,x,y,size*.56,turn,a)
    for j in (-1,1):
        thread(b,quad(p(-1.2*size,0),p(.09*size,1.51*size*j),p(.81*size,-.6*size*j)),
               size*.25,COPPER,a)
        bead(b,*p(j*1.01*size,0),size*.11,GOLD,a)


def spark_hand(b,t):
    a = pressure(t,-.1,.23,.75,.96)
    rise = ease(t/.68)
    twist(b,0,8-14*rise,1.04-1.7*rise,56+8*sin(4.2*t),a)
    for i in range(4):
        u = (t*1.46+i*.29)%1
        gilt(b,42*sin(i*4.7+u),-21-69*u,-1.12,21,GOLD,pressure(u)*a)


def spark_flight(b,t):
    for j in (-1,1):
        v = cos(4*pi*t+.66*j)
        line = quad((-36,j*11),(18,47*j),(97,j*(16+16*v)))
        thread(b,line,12,COPPER,.92)
        gilt(b,38+21*v,j*(27+v*9),-.08*j,19,GOLD,.96)
    flame(b,-33,0,0,125,39,.44*sin(t*tau),.91)
    twist(b,-38,0,-1.75+3.64*t,32,1)
    star(b,-40,0,21,GOLD[2],.92,t*.4)


def spark_hit(b,t):
    """The hot iron springs free in two directions along the fracture."""
    p = point(0,0,-.59)
    for j in (-1,1):
        h = t+.02*j
        u = ease((h+.07)/.43)
        a = pressure(h,-.06,.10,.43,.81)
        # Open the twist around the figure. Each hot seam chases its own
        # iron strip outward, then the clinker at the end turns to sparks.
        head = p((32+48*u)*j,(11-28*u)*j)
        heel = p((18+44*u)*j,(25+17*u)*j)
        strip = quad(p((-37+67*u)*j,-4*j),p(39*j,(58+34*u)*j),head)
        thread(b,strip,25-12*u,STEEL,a)
        thread(b,strip[6:],12-4*u,FORGE,a)
        thread(b,quad(head,p((62+24*u)*j,23*j),heel),13,COPPER,a)
        coal(b,*head,22-10*u,h*j*3.4,a)
        star(b,*head,19,GOLD[2],a,.18+u)
        tip = trail(b,quad(p(18*j,20*j),p(14*j,-36*j),p(75*j,-54*j)),
                    h+.04,20,FORGE,.98,.34,.09)
        star(b,*tip,15,GOLD[2],pressure(h,-.03,.18,.38,.66),u*.5)
    trail(b,quad((76,-48),(4,3),(-75,54)),t+.10,12,GOLD,.98,.24,.06)
    sparks(b,t-.04,11,-.6,5.77,75,16,GOLD)


def hanabi(b,t):
    """A chrysanthemum of burning powder. Shorter wine drops follow its fuse."""
    # A struck fuse traces the first beat while the stars separate.
    tip = trail(b,quad((66,48),(27,31),(-59,-51)),t+.08,12,GOLD,.96,.29,.10)
    star(b,*tip,16,GOLD[2],pressure(t,-.08,.09,.19,.38),.1)
    for i in range(14):
        j = i%2
        w = i*tau/14+.06
        h = t+.07-.036*j
        a = pressure(h,-.09,.12,.42,.80)
        u = .17+.83*ease((h+.02)/(.397+.04*j))
        v = ease((h-.21)/.57)
        # A spent star falls more steeply than its fading tail.
        r = 75+15*j
        def point_on(f):
            x,y = polar(11+(r-11)*f,w+.055*f)
            return x,y*.87+18*v*f-11*f
        color = PLUM if i%3==0 else GOLD if j else RED
        x,y = point_on(u)
        tail = u*(.13+.76*v)
        path = quad(point_on(tail),point_on((tail+u)*.5),point_on(u))
        thread(b,path,9+2*j,color,a)
        bead(b,x,y,6+1.25*j,color,a)
        if j:
            star(b,x,y,16,color[2],a,w+t*.54)
        else:
            gilt(b,x,y,w,20,color,a,.54)
    for i in range(7):
        h = t-.013-.025*(i%3)
        u = ease(h/.48)
        a = pressure(h,0,.21,.5,.77)
        w = i*tau/7+.24
        x,y = polar(26+37*u,w)
        y += 31*u*u-21*u
        thread(b,quad((x*.41,y*.46),(x*.76+7,y*.7-11),(x,y)),9,TEAL,a)
        bead(b,x,y,6.8,TEAL,a)
    # Staggered pinpricks among the outer stars. No additive second pulse.
    sparks(b,t-.13,11,-1.63,tau,75,9,GOLD)


# One 763 ms gesture texture also contracts to a small ember on arrival.
ART = {
    "palm": (palms,535,2.95,16,124,False),
    "palm_hand": (palm_hand,763,1.58,13,88,True),
    "palm_flight": (palm_flight,530,1.54,12,96,False),
    "spark": (spark_hit,451,2.85,15,124,False),
    "spark_hand": (spark_hand,763,1.10,13,88,True),
    "spark_flight": (spark_flight,530,1.34,12,96,False),
    "hanabi": (hanabi,590,3.24,17,120,False),
}


def paint(key,t,size):
    b = Brush(size)
    if key.endswith("_flight") or t < .95:
        ART[key][0](b,t)
    if "_" not in key:
        # Thin strokes over the eyes and chest only. Keep clean edges on the ring.
        mask = open_center(b.sheet.width).point(lambda x:max(0,x-(255-x)*.24))
        b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"),mask))
    return b.finish()


def specs():
    for key,(_,ms,width,n,size,hand) in ART.items():
        yield key,ms,width,n,size,hand


if __name__ == "__main__":
    only = set(sys.argv[1:])
    if only - ART.keys():
        raise SystemExit("Unknown fire effect")
    for name,ms,width,n,size,hand in specs():
        if not only or name in only:
            flipbook(DEST,name,paint,ms,width,n,size,billboard=hand,generator="kiln_effects")
