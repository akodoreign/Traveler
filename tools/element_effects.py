"""Paint elemental magic and the two release paths for Isawa's Void Bolt.

    python -X utf8 -E tools/element_effects.py [sunwheel eclipse_flight ...]
Draw in target-relative coordinates. One small, normally blended quad carries
all the paint and debris, with no runtime random sampling or screen filters.
"""
from math import atan2, cos, pi, sin
import sys

from ink_effects import Brush, EFX, INK, SUN, PAPER, arc, clamp, ease, flipbook, mix, polar, quad, sparks
from kami_effects import crystal, embers, flame, fragments, ground, pressure, ribbon, star
from mask_effects import GOLD, TAU, gilt, leaf, rock, thread

DEST = EFX / "element"
HOT = 0x801511, 0xFF4924, 0xFFE57A
COLD = 0x143477, 0x32BEF3, 0xDBFFFF
FROST = 0x0B2444, 0x185ABA, 0x46DAFA, 0xE4FFFF
GUST = 0x074451, 0x29B891, 0xBDFFF2
JADE = 0x083630, 0x0D654C, 0x23D087, 0xDEFF98
RIME = 0x21557C, 0x87EAF5, 0xEDFFFF
VOID = 0x21103C, 0x8745C7, 0xE2B8FF
SILK = 0x43124E, 0xC32592, 0xFFB8DC
POISON = 0x124537, 0x53B55A, 0xE9FF6D
IRON = 0x161A35, 0x667394, 0xCEE5F8
SOIL = 0x462024, 0xC96936, 0xFFD576
METAL = 0x092548, 0x57A5D0, 0xE0FEFF

# Keep a little air between simultaneous hits in a staggered enemy formation.
# Width in metres, lifetime in ms. Existing game data owns every action wait.
HITS = {
    "ember": (2.27, 510), "comet": (2.86, 610), "ice": (2.58, 589), "snow": (2.73, 640),
    "sunwheel": (2.82, 627), "chant": (2.57, 616), "katana": (2.86, 546), "burst": (2.64, 476),
    "orb": (2.65, 586), "tooth": (2.67, 593), "heart": (2.79, 617), "noon": (2.77, 673),
    "wall": (2.66, 654), "rage": (2.78, 661), "cyclone": (2.67, 607), "tempest": (2.82, 635),
    "yari": (2.96, 510), "fog": (2.83, 655), "web": (2.58, 639), "windmill": (2.74, 618),
    "knives": (2.81, 516), "falcon": (2.83, 625), "club": (2.76, 547), "tomb": (2.79, 690),
    "fray": (2.79, 675), "eclipse": (2.79, 650)
}
FLIGHTS = {"ember": 1.82, "comet": 2.40, "ice": 2.14, "snow": 2.39, "sunwheel": 2.03,
           "rage": 2.29, "fog": 2.47, "web": 2.34, "knives": 2.56, "eclipse": 2.51}


def specs():
    for name, (w, ms) in HITS.items():
        yield name, impact, ms, w, 15, 144, name == "eclipse"
    for name, width in FLIGHTS.items():
        yield name+"_flight", flight, 530, width, 12, 96, False
    for name in ("kindle", "rime"):
        yield name, cast, 500, 2.22, 15, 112, False
    for name in ("frost", "silk"):
        yield name, cast, 763, 1.23, 16, 80, True


def cast(name, t, size):
    b = Brush(size)
    if t >= .96:
        return b.finish()
    c = dict(kindle=HOT, rime=RIME, frost=COLD, silk=SILK)[name]
    a = pressure(t, -.04, .23, .69, .98)
    p = ease(t/.84)
    big = name in ("kindle", "rime")
    if big:
        # A narrow ascending spiral with clear space through the caster.
        for s in (-1, 1):
            y = 64-119*p
            line = arc(0, y, 84-29*p, 19, s*pi*.5+6*t-1.5, s*pi*.5+6*t+1.29, -.19)
            thread(b, line, 6, c, a*.71)
            for k in range(4):
                w = pi*.5*s+k*.52+t*3.7
                x = (79-16*p)*cos(w)
                y1 = y+24*sin(w)+k*5
                fade = .58+.42*ease(abs(x)/43)
                if name == "kindle":
                    flame(b, quad((x,y1), (x+s*8,y1-13), (x+2,y1-23)), 8, a*.91*fade)
                else:
                    gilt(b, x, y1, 1.47+.42*cos(w), 23, c, a*fade, .47)
        return b.finish()
    b.halo((0,0), 75, c[1], .61*a)
    for i in range(6):
        h = i*TAU/6+3.5*t
        x,y = polar(79-24*p, h)
        if name == "silk":
            thread(b, quad((x,y), polar(32,h+.39), polar(73-21*p,h+TAU/6)), 9, c, a)
            gilt(b,x,y,h,28,POISON,a,.57)
        else:
            gilt(b, x,y,h,49,c,a,.37)
    star(b, 0,0,31,c[2],a,-.3)
    return b.finish()


def wheel(b, x, y, radius, t, a, c=GOLD, rays=9):
    """A black lacquer rim and individually turning sheets of gold leaf."""
    for i in range(rays):
        h = TAU*i/rays + t*3.3
        def point(u, v):
            return x+radius*u*cos(h+v), y+radius*u*sin(h+v)
        k = .14*sin(1.8*i+5*t)
        p = [point(.62,0),point(.85,-.12),point(1.2+k,.08),point(.96,.14),point(.6,.40)]
        b.paint(p, c[0], a)
        b.paint([p[0],point(.81,-.04),p[2],point(.9,.14),p[4]], c[1], a)
        b.paint([p[0],point(.81,-.04),p[2]], c[2], a)
        thread(b, arc(x,y,.7*radius,.7*radius,h-.13,h+.58), radius*.12, GOLD, a)


def eclipse(b, x, y, radius, t, a, void=False):
    # A pearl of night with a pale horizon. A ray on the far side is
    # occluded by the pearl in flight. On impact the rim flies apart.
    if void:
        thread(b,arc(x,y,radius*1.26,radius*.36,pi,TAU,-.27),7,GOLD,a)
        b.paint(arc(x,y,radius*.76,radius*.76,0,TAU),0x0D0623,a*.99)
        for i in range(4):
            u = i*pi/2+t*4
            thread(b,arc(x,y,radius*.79,radius*.79,u,u+1.94),9,VOID,a)
        thread(b,arc(x,y,radius*1.27,radius*.32,0,pi,-.27),7,GOLD,a)
        star(b,x-radius*.37,y-radius*.34,radius*.31,VOID[2],a,-.52-t)
        star(b,x+radius*.34,y+radius*.46,radius*.13,PAPER,a,-.25)
        return
    p = ease((t-.18)/.62)
    for i in range(5):
        h = i*TAU/5+t*3.1
        r = radius*(.73+.12*sin(i*5.7+t*3))
        segment = arc(x,y,r,r,h,h+1.45-.59*p)
        thread(b,segment,15-5*p,VOID,a)
        line = quad(segment[9],polar(102,h+1.71),polar(100-43*p,h+1.95))
        thread(b,line,7,GOLD,a*.92)
        star(b,*segment[6],11,VOID[2],a,h)
    # Perpendicular arcs shear away from the body, leaving the centre clear.
    for s in (-1,1):
        line = arc(0,s*p*46,radius*1.11,radius*.26,s*pi*.5-1.74,s*pi*.5+1.42,-.46)
        thread(b,line,8,GOLD,a*(1-p))


def curl(b, x, y, r, angle, a):
    pts = []
    for i in range(42):
        h = i/41
        dx, dy = polar(r*(1-.89*h), angle+7.6*h)
        pts.append((x+dx,y+dy))
    thread(b, pts, r*.23, RIME, a)


def knife(b, x, y, angle, r, a):
    def at(u, v):
        return (x+r*(u*cos(angle)-v*sin(angle)), y+r*(u*sin(angle)+v*cos(angle)))
    rim = [at(-.9,-.088), at(.53,-.26), at(1.18,.02), at(.42,.29), at(-.93,.1)]
    b.paint(rim, INK, a)
    b.paint([at(-.12,-.1),at(.5,-.19),at(1.09,0),at(.48,.19),at(-.11,.09)], METAL[1], a)
    b.paint([at(-.09,0),at(.53,-.2),at(1,0)], PAPER, a)
    thread(b, quad(at(-.16,-.37),at(-.09,0),at(-.16,.37)), r*.13, GOLD, a)


def flight(name, t, size):
    b = Brush(size)
    name = name.removesuffix("_flight")
    if name in ("ember","comet","rage"):
        b.halo((-28,0),71,HOT[1],.86)
        for k in range(-1,2):
            y = k*(12+13*t)
            line = quad((-60,0),(-46,y*2.6),(83+26*cos(7*t+k),y+21*sin(6*t+k)))
            flame(b,line,24 if k else 43,.98)
        if name == "rage":
            for s in (-1,1):
                flame(b,quad((-60,0),(-27,83*s),(21,36*s)),19,.93)
        if name == "comet":
            rock(b,-35,0,-4*t,72,SOIL,.95)
        else:
            star(b,-39,0,22,GOLD[2],.9,-.46)
    elif name in ("ice","snow"):
        for k in range(-1,2):
            x,y = -48+abs(k)*35, k*(36-15*t)
            thread(b,quad((114,y),(52,y+7*sin(6*t)),(x,y)),7,COLD,.74)
            crystal(b,x+62,y,-pi/2,105,14,FROST,1)
        if name == "snow":
            for i in range(8):
                h = TAU*i/8+5.2*t
                gilt(b,-29+46*cos(h),56*sin(h),h,30,COLD,.97,.38)
    elif name == "sunwheel":
        for s in (-1,1):
            flame(b,quad((-18,22*s),(43,36*s),(112,15*s)),12,.9)
        wheel(b,-21,0,52,t,1)
        star(b,-21,0,20,SUN,.9,t)
    elif name == "knives":
        for i in (-1,0,1):
            x,y = -35+abs(i)*41,i*(27+28*ease(t))
            thread(b,quad((114,y*.53),(61,y*1.05),(x,y)),8,GUST,.82)
            knife(b,x,y,pi+i*(t-.67)*.47,45,.98)
    elif name == "fog":
        for i in range(3):
            x,y = -39+i*48,23*sin(i*2+4*t)
            thread(b,quad((112,y+12),(x+60,y-14),(x,y)),9,RIME,.49)
            curl(b,x,y,38-6*i,3*t+i*1.6,.88-i*.16)
    elif name == "web":
        for s in (-1,1):
            thread(b,quad((-44,0),(4,64*s),(106,7*s)),12,SILK,.89)
            thread(b,quad((-62,0),(6,-24*s),(72,47*s)),6,POISON,.9)
        for i in range(3):
            leaf(b,-34,0,TAU*i/3+t*6,64,POISON,.92)
    else:
        # The entire wake turns with the flight tangent.
        for k in (-1,0,1):
            thread(b,quad((-36,k*14),(34,k*46),(109,k*19+11*sin(5*t+k))),8,VOID,.79)
            for j in range(2):
                px = 18+(t*119+61*j+18*k)%79
                star(b,px,k*31+sin(5*t+j)*11,8,VOID[2],.73)
        eclipse(b,-31,0,50,t,.99,True)
    return b.finish()


def icework(b, name, t):
    a = pressure(t, -.025,.16,.53,.86)
    growth = 1-(1-clamp(t/.51))**3
    if name == "ice":
        # A staggered fall, then blue chips rebound from the ground.
        for i in (-1,1,0):
            u = ease((t-.04*(i+1))/.28)
            if not u:
                continue
            y = -105+162*u
            crystal(b,i*49,y-99*u,pi+.29*i,100*u,10*u,FROST,a)
            gilt(b,i*49+11,y-63*u,1.42+.31*i,47*u,COLD,a,.32)
            star(b,i*46-16*i*u,y,16,COLD[2],a*.89)
        ground(b,t,*COLD)
        fragments(b,t,18,COLD,19,pos=(0,54),lift=1.14)
    elif name == "snow":
        # Six arms unfurl, shed their tips, then sublime into fine flakes.
        for j in range(6):
            h = TAU*j/6+t*.74
            root = polar(41*growth,h)
            thread(b,arc(0,0,46*growth,46*growth,h-.09,h+1.17),7,COLD,a)
            crystal(b,*root,h+pi/2,57*growth,8*growth,FROST,a)
            for s in (-1,1):
                dx,dy = polar(67*growth,h)
                gilt(b,dx,dy,h+.85*s,41*growth,RIME,a)
            x,y = polar(104*growth,h)
            star(b,x,y,12*a,PAPER,a,h)
        fragments(b,t,124,RIME,23,pos=(0,19),lift=1.11)
    else:
        ground(b,t,*GUST,56)
        for s in (-1,1):
            for j in range(3):
                u = ease((t-j*.056)/.36)
                if not u:
                    continue
                h = s*(.62-(.29+.19*j)*u)
                base = (s*(24+17*j),61-j*4)
                crystal(b,*base,h,u*(79+37*(j%2)),u*(13+3*j),JADE,a)
                star(b,base[0]+u*61*sin(h),base[1]-58*u,15,GUST[2],a,t)
        fragments(b,t,231,GUST,17,pos=(0,56),lift=1.34)


def swirl(b, t, c, fire=False):
    for i in range(4):
        w = t-.065*i
        a = pressure(w,-.025,.14,.43,.69)
        if not a:
            continue
        r = 37+i*15+12*sin(w*pi)
        y = 51-i*23-49*w
        h = (i-4*t)*2.72
        line = arc(0,y,r,r*.28,h,h+4.37,.12*sin(i))
        if fire:
            flame(b,line,10+a*3,a)
        else:
            thread(b,line,9,c,a)
            leaf(b,*line[-1],h+.54,21,c,a)


def tongue(b, x, y, size, bend, t, a, sign=1):
    # Whip two tongues off one base. Let their peaks move out of phase.
    for i in (0,1):
        h = i*1.55+10*t+x*.09
        end = (x+sign*(bend+11*sin(h)),y-size*(1-.29*i+.074*cos(h)))
        line = quad((x,y),(x-sign*(9+7*cos(h)),y-size*.25),end)
        flame(b,line,14 if not i else 7,a*(1-.21*i))
        if not i:
            star(b,*line[10],6,SUN,a*.88,h)


def wildfire(b, name, t):
    a = pressure(t, -.04,.16,.41,.79)
    p = ease(t/.44)
    if name == "ember":
        for i in (-2,-1,0,1,2):
            x = i*28
            tongue(b,x,49-13*t,(71+16*(i%2)+11*cos(t*9+i))*a,-13,t,a)
        ground(b,t,*HOT,49,75)
    elif name == "comet":
        u = ease(t/.28)
        line = quad((87,-99),(27,-8),(-43,49))
        x,y = line[round(40*u)]
        flame(b,quad((x,y),(58,-29),(101,-113)),36,a)
        rock(b,x,y,-4*t,49*(1-ease((t-.25)/.29)),SOIL,a)
        if t>.14:
            ground(b,(t-.14)*1.23,*HOT,51)
            fragments(b,(t-.14)*1.22,849,SOIL,25,pos=(-12,47),lift=1.3,speed=.87)
    elif name == "sunwheel":
        wheel(b,0,-3,27+57*(1-(1-t)**4),t,a,GOLD,11)
        for s in (-1,1):
            h = pi*s*.5 - 3.3*t
            flame(b,arc(0,-3,86,86,h,h+1.82),9,a)
    elif name == "burst":
        for i in range(12):
            h = TAU*i/12
            distance = 27+48*(1-(1-t)**4)
            x,y = polar(distance,h)
            gilt(b,x,y,h,(59 if i%2 else 81)*a,GOLD if i%2 else HOT,a,.25)
        star(b,0,0,50*(1-p),SUN,a,-.37)
    elif name == "noon":
        y = -87+40*p
        for i in range(-3,4):
            h = i*.28
            x,y0 = 78*sin(h),y+79*cos(h)
            gilt(b,x,y0,pi/2-h,152-27*abs(i),GOLD,a*.66,.074)
        wheel(b,0,y,29,t,a)
        star(b,0,y,27,SUN,a,t)
        ground(b,t,*GOLD)
    elif name == "orb":
        for i in range(3):
            h = i*TAU/3+t*4
            r = 27+45*sin(t*pi)
            line = arc(0,0,r,r*.85,h,h+2.02,.4)
            flame(b,line,12,a)
            x,y = line[-4]
            for r,col in ((17,HOT[0]),(13,HOT[1]),(8,GOLD[1])):
                b.paint(arc(x,y,.93*r,r,0,TAU),col,a)
            star(b,x,y,14,SUN,a,h)
        sparks(b,t,83,SUN,19,-1.62,2.88,31)
    elif name == "tooth":
        u = ease(t/.36)
        for s in (-1,1):
            x = s*(71-31*u)
            line = quad((x+s*4,-87),(x+s*44,-26),(x-22*s,49))
            part = line[:round((.19+.81*u)*len(line))]
            flame(b,part,19,a)
            thread(b,part,6,GOLD,a)
            for i in range(3):
                gilt(b,x+s*(i-2)*18,-62+23*u,1.34+s*.24,43-7*i,HOT,a,.61)
            tongue(b,s*58,37,59,-14,t,a,s)
        sparks(b,t,316,GOLD[2],22,-1.7,1.39,41)
    elif name == "heart":
        for i in range(7):
            h = i*TAU/7-.28+t*.69
            v = 36+58*(1-(1-t)**4)
            for s in (-1,1):
                line = quad(polar(v*.43,h-.12),polar(v*.95,h+s*.41),polar(v*1.11,h+.06))
                flame(b,line,9 if s == 1 else 5,a)
            thread(b,arc(0,0,v*.45,v*.45,h-.58,h+.45),6,GOLD,a)
        star(b,0,0,43*(1-p),GOLD[2],a,-.42)
    elif name in ("wall","rage"):
        ground(b,t,*HOT,48)
        for s in (-1,1):
            for i in range(3):
                f = clamp((t-.039*i)/.3)
                if not f:
                    continue
                dx = s*(32+i*24)
                bend = cos(t*11+i*3.2)*13
                end = -101+i*23 if name == "rage" else -50-18*(i%2)
                if name == "rage":
                    tip = (dx+24*s-25*s*i+bend,end)
                    line = quad((dx,54),(dx+s*37,-6),tip)
                else:
                    line = quad((dx,54),(dx+bend,6),(dx-bend,end))
                flame(b,line[:int(41*(1-(1-f)**3))],10,a)
                tongue(b,dx,51,f*(74+i*12 if name=="wall" else 84)+13*sin(t*11+i),-12,t,a,s)
                if name == "wall":
                    gilt(b,dx,47,-.27,34,SOIL,a,.37)
    elif name == "cyclone":
        swirl(b,t,HOT,True)
        for i in (-1,1):
            path = [(16*i,-105),(37*i,-59),(21*i,-64),(62*i,-21),
                    (46*i,-27),(80*i,20)]
            thread(b,path,8,GOLD,pressure(t,0,.13,.37,.65))
    elif name == "tempest":
        for i in range(6):
            h = i*TAU/6+4.5*t
            line = quad(polar(104,h-.43),polar(80,h+.37),polar(38,h+.26))
            flame(b,line,14,a)
            sub = quad(polar(94,h-.29),polar(73,h+.17),polar(54,h+.53))
            thread(b,sub,5,GOLD,a*.89)
            star(b,*line[-5],14,SUN,a,h)
        sparks(b,t,89,HOT[1],24,2.4,pi,28)
    embers(b,t,214,12 if name in ("ember","tooth","burst") else 19)


def weapon(b, name, t):
    a = pressure(t,-.041,.136,.38,.76)
    p = ease(t/.32)
    if name == "knives":
        for k in range(-2,3):
            u = 1-(1-clamp((t+.05-.042*abs(k))/.62))**2
            x,y = 77-157*u, k*(12+24*u)
            thread(b,quad((94,k*10),(43,8*k),(x,y)),6,GUST,a*.88)
            knife(b,x,y,pi-k*.26,29,a)
        sparks(b,t,648,GUST[2],12,pi,.54,23)
    elif name == "katana":
        h = 1.23-1.56*p
        def blade(x,y):
            return -13+x*cos(h)-y*sin(h), x*sin(h)+y*cos(h)
        edge = quad(blade(55,5),blade(-48,21),blade(-99,-5))
        flame(b,edge,20,a)
        thread(b,edge,7,METAL,a)
        thread(b,quad(blade(41,5),blade(60,6),blade(101,3)),11,IRON,a)
        gilt(b,*blade(54,6),h+pi/2,39,GOLD,a,.29)
        flame(b,arc(-3,0,87,88,pi-.48,pi+1.32-1.1*p,.1),12,a)
        embers(b,t,57,19)
    elif name == "yari":
        x = 74-168*p
        tip = (x,-8+10*p)
        thread(b,quad(tip,mix(tip,(117,13),.5),(117,13)),11,IRON,a)
        gilt(b,x+13,tip[1],.033,76,METAL,a)
        for i in (-1,1):
            thread(b,quad((92,17*i),(-5,101*i),(-85,14*i)),8,GUST,a)
            leaf(b,-54,21*i,-.2*i,28,GUST,a)
        sparks(b,t,128,GUST[2],16,pi,.69,30)
    else:
        # A heavy studded timber rolls through the strike ahead of its rubble.
        angle = 1.3-1.93*p
        x,y = 36-77*p, -67+105*p
        def club(u,v):
            return x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle)
        thread(b,quad(club(-13,0),club(34,0),club(69,0)),11,SOIL,a)
        rim = [club(u,v) for u,v in ((-53,-16),(-45,-23),(21,-16),(34,-9),(34,9),
                                     (21,16),(-45,23),(-53,16))]
        b.paint(rim,INK,a)
        for s in (-1,1):
            b.paint([club(-49,0),club(-44,s*16),club(21,s*10),club(26,0)],
                    IRON[1] if s<0 else IRON[0],a)
            thread(b,quad(club(-44,s*16),club(-14,s*13),club(21,s*10)),5,GOLD,a)
        for i in range(4):
            gilt(b,*club(-37+17*i,0),angle+pi/2,17-i,IRON,a,.65)
        thread(b,quad(club(24,-17),club(27,0),club(24,17)),7,GOLD,a)
        if t>.14:
            v = (t-.14)*1.18
            ground(b,v,*SOIL,51)
            fragments(b,v,106,SOIL,16,pos=(-14,49),lift=1.11)
            for i in range(8):
                dx,dy = polar(79*v*(2-v),-i*pi/7)
                rock(b,dx,48+dy-32*sin(v*pi),v*11+i,18+(i%3)*4,SOIL,pressure(v))


def weather(b, name, t):
    a = pressure(t,-.05,.18,.46,.85)
    p = ease(t/.44)
    if name == "fog":
        # Outward-moving curls bound to the subject only. No veil on the scene.
        for i in (-1,1):
            x = i*(32+41*p)
            y = 39-43*t+19*i*sin(t*4)
            thread(b,quad((-31*i,52-17*t),(54*i,y+22),(x,y-17)),8,RIME,.62*a)
            curl(b,x,y,32,-.51-2.21*t,.74*a)
            thread(b,quad((-63*i,y+9),(10*i,y+21),(x,y+9)),5,RIME,a*.57)
            curl(b,x*.59,y-33,21,1.7+3*t,.62*a)
        fragments(b,t,430,RIME,11,lift=.76)
    elif name == "web":
        # Threads snap tight from the outer anchors, with a gap at the centre.
        r = 95-25*p
        for i in range(8):
            h = TAU*i/8-.17+t*.49
            v = clamp((t-i*.017)/.24)
            if not v:
                continue
            thread(b,quad(polar(r+9,h),polar(.57*r,h),polar(r*(1-.81*v),h)),5,SILK,a)
            for j in (1.,.66):
                strand = quad(polar(r*j,h),polar(.65*r*j,h+pi/8),polar(r*j,h+pi/4))
                thread(b,strand[:int(41*v)],5,SILK,a)
            leaf(b,*polar(r,h),h,22,POISON,a)
        for s in (-1,1):
            y = -34+79*t*t
            gilt(b,36*s,y,1.52+s*.24,33,POISON,a,.42)
    elif name == "windmill":
        swirl(b,t,GUST)
        fragments(b,t,701,GUST,15,lift=1.3)
    elif name == "falcon":
        # Split the gale into a pair of hooked, sweeping wings.
        for s in (-1,1):
            for i in range(5):
                h = 2.76*p+i*.53
                start = (s*(14+i*9),31-i*9)
                end = (s*(104-9*i),34-17*i-51*p)
                line = quad(start,(s*(86-13*i),18*cos(h)-20*i),end)
                thread(b,line,13-i*.83,GUST,a)
                gilt(b,*line[-1],-s*.95,25,METAL,a,.31)
        fragments(b,t,78,RIME,17,lift=1.25)


def spirit(b, name, t):
    a = pressure(t,-.04,.18,.43,.82)
    p = ease(t/.41)
    if name == "chant":
        for i in range(3):
            v = clamp((t-.086*i)/.71)
            if not v:
                continue
            r = 34+58*(1-(1-v)**3)
            for s in (-1,1):
                h = s*pi*.5+v*1.71-.94
                line = arc(0,-11+29*v,r*.9,r,h-1.21,h+1.04,t*.4)
                thread(b,line,6,COLD,pressure(v))
                x,y = line[7]
                patch = [(x-9,y-18),(x+12,y-13),(x+7,y+14),(x-12,y+6)]
                b.paint(patch,GOLD[0],pressure(v))
                b.paint([(x-7,y-14),(x+9,y-11),(x+5,y+11),(x-9,y+5)],PAPER,pressure(v))
                for dy in (-8,-2,3):
                    gilt(b,x,y+dy,.3,9,COLD,pressure(v),.39)
        fragments(b,t,749,COLD,18)
    elif name == "fray":
        for s in (-1,1):
            trace = [(x*s*(.32+.66*p),y) for x,y in
                     ((16,-105),(35,-62),(29,-48),(52,-18),(37,3),(57,31),(26,51),(9,94))]
            thread(b,trace,13,VOID,a)
            for i in range(1,6):
                x,y = trace[i]
                v = clamp((t-.035*i)*2.2)
                split = [(x,y),(x+s*(14+9*v),y+11),(x+s*24,y+6),(x+s*(24+18*v),y+17)]
                thread(b,split,7,SOIL,a)
                rock(b,*split[-1],i+v*4,11+6*(i%2),IRON,a)
        fragments(b,t,733,SOIL,17,lift=1.26)
    else:
        r = 39+43*sin(pi*t)
        eclipse(b,0,0,r,t,a)
        for i in range(8):
            h = i*TAU/8-t
            x,y = polar(49+47*p,h)
            star(b,x,y,12*a,VOID[2] if i%2 else GOLD[2],a,-h)
        fragments(b,t,67,VOID,15,lift=1.17)


def impact(name, t, size):
    b = Brush(size)
    if t >= .96:
        return b.finish()
    if name in ("ice","snow","tomb"):
        icework(b,name,t)
    elif name in ("katana","yari","knives","club"):
        weapon(b,name,t)
    elif name in ("fog","web","windmill","falcon"):
        weather(b,name,t)
    elif name in ("chant","fray","eclipse"):
        spirit(b,name,t)
    else:
        wildfire(b,name,t)
    image = b.finish()
    # Feather the brush over the torso. Preserve a darker keyline on the
    # outer strokes so they remain readable on grass and pale cave floors.
    alpha = image.getchannel("A")
    pixels = alpha.load()
    for y in range(size//4, 4*size//5):
        for x in range(size//3, 2*size//3):
            if pixels[x,y]:
                d = ((x/size-.5)/.163)**2 + ((y/size-.53)/.264)**2
                if d < 1:
                    pixels[x,y] = round(pixels[x,y]*(.37+.63*ease(d)))
    if t>.8:
        alpha = alpha.point(lambda a: round(a*ease((1-t)/.2)))
    image.putalpha(alpha)
    return image


if __name__ == "__main__":
    only = set(sys.argv[1:])
    if only - {row[0] for row in specs()}:
        raise SystemExit("Unknown effect name")
    for name, paint, ms, width, frames, size, billboard in specs():
        if not only or name in only:
            flipbook(DEST, name, paint, ms, width, frames, size, billboard=billboard,
                     generator="element_effects")
