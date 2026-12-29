"""Draw the short battle condition cues. Run with a list of keys or all.

    python -X utf8 -E tools/condition_effects.py [K001 ...]

These one-quad animations cede the field to the condition icon at 500 ms.
Motion, fragments and reflections are baked here, never on a combat turn.
"""
from math import cos, pi, sin
from random import Random
import sys

from ink_effects import Brush, EFX, INK, PAPER, SUN, arc, ease, flipbook, polar, quad
from kami_effects import (BLUE, BRINE, CLAY, CORAL, HONEY, ICE, INDIGO, JADE,
                          MINT, PINE, PLUM, SOIL, STAR, VIOLET, WHEAT,
                          flame, pressure, ribbon, star)

FOLDER = EFX / "status"
FRAMES, SIZE, MS = 15, 112, 455
RED, WINE, ORCHID = 0xDC1637, 0x571028, 0xD562FF
TAU = 2*pi


def disc(b, x, y, radius, color, alpha, scale=1.):
    if radius > .25:
        b.paint(arc(x, y, radius, radius*scale, 0, TAU, n=26), color, alpha)


def fleck(b, x, y, angle, length, width, edge, color, light, a):
    b.shard(x, y, angle, length+3, width+3, edge, a)
    b.shard(x, y, angle, length, width, color, a, light)


def poison(b, t):
    # Bubbles detach, rise, and burst out of phase. The unfilled gaps let
    # the violet read at the edge of the figure even on a dark cave floor.
    for i, (x0, y0, radius) in enumerate([(-44, 18, 27), (48, 69, 24), (-24, 72, 19),
                                          (32, 16, 17), (-72, 41, 12), (76, 30, 11)]):
        age = (t-.043*i)/.73
        if not 0 < age < 1:
            continue
        x = x0+15*sin(age*4+i)
        y = y0-(100 if i % 2 else 82)*age
        size = radius*pressure(age, 0, .36, .67, .87)
        disc(b, x, y, size+3, INDIGO, .95)
        disc(b, x, y, size, 0x8D25CF, .84)
        disc(b, x, y+size*.25, size*.72, ORCHID, .87, .65)
        disc(b, x-size*.29, y-size*.38, size*.24, PAPER, .96)
        if age > .66:
            for j in range(5):
                a = i+j*TAU/5
                dx, dy = polar(radius*(age-.55)*2.4, a)
                disc(b, x+dx, y+dy, 4, STAR, (1-age)*2.7)


def blind(b, t):
    # The lid closes into an indigo brush stroke, then flies apart in drops.
    w = pressure(t, -.04, .22, .55, .89)
    h = 63*(1-ease((t-.2)/.37))
    for side in [-1, 1]:
        p = quad((-87, -3), (0, h*side), (87, 3))
        ribbon(b, p, 11*w, INK, INDIGO, VIOLET, w)
    disc(b, 0, 0, h*.22, INK, w)
    disc(b, 0, 0, h*.12, STAR, w)
    k = pressure(t, .24, .47, .66, .9)
    for i in range(3):
        v = 11*(i-1)
        p = quad((-106, v+12), (-31, v+7), (100-i*9, v-13))
        b.stroke(p[:int(41*ease((t-.21)/.28))], 18*k, INK, k)
    for i in range(14):
        a = i*2.41
        x, y = polar(23+78*ease((t-.32)/.58), a)
        disc(b, x, y*.52, 3+i%5, INDIGO, k)


def silence(b, t):
    # An oval brass bell with the clapper caught between two scarlet cords.
    rise = 34*(1-ease(t/.27))-22*ease((t-.61)/.39)
    angle = .32*sin(14*t)*(1-ease(t/.42))
    def point(x, y):
        return x*cos(angle)-y*sin(angle), rise+x*sin(angle)+y*cos(angle)
    disc(b, *point(0, -43), 15, SOIL, 1.)
    disc(b, *point(0, -43), 9, HONEY, 1.)
    bell = [point(-43,22), point(-30,3)] + [point(*p) for p in arc(0,-10,29,28,pi,TAU)]
    bell += [point(30,3), point(43,22)]
    b.paint(bell, HONEY)
    b.paint(bell[:len(bell)//2]+[point(0,21)], CLAY)
    b.stroke(bell+[bell[0]], 7, SOIL, 1, .06)
    disc(b, *point(0,27), 12, SOIL, 1)
    disc(b, *point(0,27), 7, WHEAT, 1)
    for j, side in enumerate([-1, 1]):
        f = ease((t-.13-j*.1)/.25)
        p = quad((-76, side*39), (0, side*9), (76, -side*39))
        ribbon(b, p[:int(41*f)], 12, PLUM, RED, 0xFF9267, f)


def confuse(b, t):
    disc(b, 12*cos(t*8), -6*sin(11*t), 12, SOIL, 1)
    disc(b, 12*cos(t*8), -6*sin(11*t), 8, SUN, 1)
    for side, color in [(-1, ORCHID), (1, JADE)]:
        angle = (t*6.4-1.4)*side
        chain = arc(0, -11*side, 78, 35, angle-3.6, angle, .36*side)
        ribbon(b, chain, 14, INDIGO, color, PAPER)
        end = chain[-1]
        vx, vy = chain[-3]
        # Arrowheads follow the actual projected tangent of their orbits.
        x, y = end
        dx, dy = x-vx, y-vy
        r = 19/max(1., (dx*dx+dy*dy)**.5)
        dx, dy = dx*r, dy*r
        b.paint([(x+dx,y+dy), (x-dx-dy,y-dy+dx), (x-dx+dy,y-dy-dx)], INK)
        b.paint([(x+.74*dx,y+.74*dy), (x-.76*dx-.6*dy,y-.76*dy+.6*dx),
                 (x-.76*dx+.6*dy,y-.76*dy-.6*dx)], color)


def sleep(b, t):
    y = -48+39*ease(t/.77)
    moon = arc(-9, y, 32, 32, -.47, 4.39, .31*t)
    ribbon(b, moon, 19, INDIGO, HONEY, PAPER, 1., .49)
    for i in range(3):
        x = [52, -72, 76][i]
        a = pressure(t, .06*i, .27+.06*i, .59, 1)
        star(b, x, y+20*sin(t*5+i*2.4), 15*a, SUN, a, .46)
    for i in range(2):
        shift = (1-i*2)*11*cos(t*5)
        path = quad((-86+shift, 16*i), (-16, 48+10*i), (88+shift, 19*i+7))
        ribbon(b, path, 13-4*i, INDIGO, 0x6686FF, ICE, .93)


def paralysis(b, t):
    # Alternating folds tighten across the sides, like a paper lightning wand.
    w = ease(t/.38)
    for i, side in enumerate([-1, 1]):
        x = side*(87-42*w)
        pts = [(x-14*side, -82), (x+19*side, -58), (x, -47), (x+30*side, -25),
               (x-9*side, 0), (x+22*side, 17), (x-side*3, 47), (x+17*side, 75)]
        ribbon(b, pts[:int(2+6.7*ease((t-.03*i)/.38))], 18, INDIGO, 0xED8729, SUN, 1., .47)
        for j in range(1, 7, 2):
            a = pressure(t,.04*j,.16+.04*j,.48,.86)
            star(b, *pts[j], 15*a, SUN, a, .3)
    p = pressure(t,.22,.39,.51,.82)
    for i in [-1, 1]:
        path = quad((-64, 18*i), (0, 57*i), (64, 13*i))
        ribbon(b, path, 10*p, INDIGO, VIOLET, STAR, p)


def dazed(b, t):
    for i in range(3):
        a = t*5.2+i*TAU/3
        x, y = polar(73, a)
        y = .34*y+13*sin(2*a)
        path = arc(0, 0, 73, 24, a-1.67, a-.25, .19)
        ribbon(b, path, 7, SOIL, WHEAT, PAPER, .78)
        for r, color in [(27, SOIL), (22, WHEAT), (12, PAPER)]:
            pts = []
            for k in range(10):
                u,v = polar(r*(.44 if k%2 else 1), a+k*pi/5)
                pts.append((x+u,y+v))
            b.paint(pts,color)



def chip_fall(b, t, seed, colors, origin=(0,0), count=11, spread=84, floor=72):
    edge, mid, shine = colors
    rand = Random(seed)
    for i in range(count):
        delay, speed = rand.uniform(.1,.3), rand.uniform(.48,.66)
        x1 = rand.uniform(-spread,spread)
        height = rand.uniform(23,67)
        p = (t-delay)/speed
        if not 0 < p < 1:
            continue
        x = origin[0]+x1*p*(1.78-.78*p)
        y = origin[1]+(floor-origin[1])*p*p-4*height*p*(1-p)
        a = pressure(p,0,.11,.68,1)
        fleck(b,x,y,i+6*p,16*a,9*a,edge,mid,shine,a)


def attack_down(b, t):
    # A notched edge parts in two and the tip turns down into the soil.
    sweep = ease(t/.26)
    crack = ease((t-.28)/.49)
    blade = [(-70,44), (-7,-9), (1,3), (14,2), (-61,59)]
    blade = [(x+28*(1-sweep),y-30*(1-sweep)) for x,y in blade]
    b.paint(blade, 0xFD7140)
    b.stroke(blade+[blade[0]], 6, PLUM, 1., .02)
    b.stroke(quad(blade[4], (-17,29), blade[3]), 6, HONEY)
    b.shard(-68,55,-.75,58,14,PLUM)
    b.shard(-57,45,.87,59,16,SOIL)
    b.shard(-57,45,.87,50,9,HONEY)
    theta = crack*1.46
    def tip(x,y):
        return (x*cos(theta)-y*sin(theta)+6*crack,
                x*sin(theta)+y*cos(theta)+19*crack)
    points = [tip(*p) for p in [(0,-15),(61,-66),(80,-67),(71,-52),(21,-4),(8,-3)]]
    b.paint(points, CORAL)
    b.paint([points[2],points[3],points[4],points[0]], HONEY)
    b.stroke(points+[points[0]], 6, PLUM, 1., .03)
    chip_fall(b, t, 283, (SOIL, CORAL, SUN), count=9, floor=58)


def defense_down(b,t):
    crack = ease((t-.19)/.57)
    for side in [-1,1]:
        dx = side*(9+38*crack)
        dy = 21+17*crack*crack
        def panel(x,y):
            return (dx+x*side+side*crack*y*.22, dy+y-crack*x*.32)
        pts = [panel(*p) for p in [(0,-62),(51,-47),(46,19),(0,65),
                                    (11,18),(-7,-4),(10,-23)]]
        b.paint(pts, 0x3264AB, .73)
        b.paint([pts[0],pts[1],panel(30,-13),pts[-1]], ICE, .84)
        b.stroke(pts+[pts[0]], 7, INK, 1, .03)
        b.stroke(pts[3:]+[pts[0]], 5, SUN, 1, .15)
        for i in [0,1]:
            u,v = panel(35,-23+i*25)
            disc(b,u,v,6,INK,1)
            disc(b,u,v,3,HONEY,1)
    chip_fall(b,t,31,(BRINE,BLUE,ICE),count=9,floor=68)


def prone(b,t):
    # A low fan of dirt spreads outwards on the first bounce.
    for i in range(2):
        age = t-.13*i
        if age<0:
            continue
        w = pressure(age,-.04,.12,.31,.76)
        r = 102*ease(age/.52)
        for side in [-1,1]:
            path = arc(0, 18, r, r*.2, side*.21, side*2.83, -.03)
            ribbon(b, path, 13*w, SOIL, CLAY, HONEY, w)
    for side in [-1,1]:
        for i in range(4):
            w = pressure(t,.04*i,.22+.04*i,.33+.04*i,.79)
            x = side*(14+21*i)*ease((t+.04)/.45)
            y = 23-26*w+8*sin(i)
            disc(b,x,y,23*w,SOIL,.54*w,.71)
            disc(b,x,y-3,20*w,0xDF965A,.84*w,.71)
    chip_fall(b,t,527,(SOIL,CLAY,SUN),origin=(0,17),count=20,spread=106,floor=22)


def opening(b,t):
    # Suki is an opening, quieter than the simultaneous shield fracture.
    # Two halves of the knotted cord separate and curl off the silhouette.
    gap = 7+56*ease((t-.17)/.65)
    for side in [-1,1]:
        u = gap*side
        path = [(u+side*x,y) for x,y in
                [(0,-53),(30,-32),(4,4),(28,28),(0,57),(-17,23),(17,-27),(0,-53)]]
        ribbon(b,path,13,BRINE,0x2FCFDF,ICE,.91)
        a = pressure(t,-.04,.23,.52,.83)
        x = side*(32+62*ease(t/.83))
        p = quad((u,4),(x,32*side),(x,65*side))
        ribbon(b,p,9*a,SOIL,HONEY,PAPER,a)
        for y in [-14,14]:
            fleck(b,u,y,side*.42,31,11,SOIL,HONEY,PAPER,a)


def slowed(b,t):
    # A narrowing stream of sand drains between brass caps. The reflection
    # flattens towards the ground before the status popup.
    for side in [-1,1]:
        y = -6+31*side
        ribbon(b,quad((-41,y),(0,y+4*side),(41,y)),11,SOIL,HONEY,PAPER)
        b.paint([(-27,y),(0,-6),(27,y)],0x337CAE,.52)
        amount = ease(t/.68) if side == 1 else 1-ease(t/.68)
        b.paint([(-23,y),(0,y-side*27*amount),(23,y)],SUN,.97)
        for i in range(2):
            p = quad(((-1)**i*27,y),(0,-6+17*side),(0,-6))
            b.stroke(p,5,BRINE)
    for i in range(12):
        a = t*4.2 + i*TAU/12
        x,y = polar(46+19*t,a)
        fleck(b,x,y*.5-4,pi/2,11,6,SOIL,HONEY,PAPER,.86)
    for i in range(3):
        age = t-.13*i
        w = pressure(age,0,.19,.39,.73)
        rx = 21+78*ease(age/.71)
        ribbon(b,arc(0,24,rx,14,.23,pi-.23),9*w,BRINE,BLUE,ICE,w)


def shocked(b,t):
    # Eel's shock sweeps from one side to the other in a sinuous current.
    for i in range(2):
        angle = t*4.6+i*pi
        w = pressure(t,0,.14,.47,.9)
        path = []
        for k in range(45):
            f = k/44
            x, y = polar(64+13*sin(13*f+t*9),angle-2.68+f*2.68)
            path.append((x,y*.83))
        ribbon(b,path,18*w,PINE,JADE,ICE,w,.53)
        x,y = path[-2]
        disc(b,x,y,10*w,PINE,w)
        disc(b,x,y,6*w,MINT,w)
        star(b,x,y,23*w,ICE,w,angle)
        p = [(-79,-47),(-51,-33),(-65,-18),(-34,-8),(-46,4),(-24,27)]
        path = [(x*(-1)**i, y*(1-2*i)) for x,y in p]
        ribbon(b,path,10*w,PINE,JADE,PAPER,w,.65)


def bleeding(b,t):
    w = pressure(t,-.04,.23,.43,.77)
    for i in range(2):
        p = quad((58+i*10,-65+i*20),(49,12),(-74+i*23,42+i*7))
        n = int(41*ease((t+.04-i*.08)/.29))
        ribbon(b,p[int(34*ease((t-.28)/.54)):n],(19-i*9)*w,WINE,RED,0xFF8768,w,.32)
    for i in range(8):
        age = (t-.04*i)/.68
        if not 0<age<1:
            continue
        a = pressure(age,0,.19,.64,1)
        x = -5+(2*(i%2)-1)*(15+i*10)*ease(age/.72)
        y = 15+66*age*age-42*sin(age*pi)
        drop = quad((x-9,y-26*a),(x+4,y-9*a),(x,y+4))
        b.stroke(drop,10*a,WINE,a)
        b.stroke(drop,6*a,RED,a)
        disc(b,x,y,6*a,WINE,a,1.28)
        disc(b,x,y,4*a,RED,a,1.23)
        disc(b,x-2,y-2,1.5*a,0xFFBFA6,a)



def canal(b,t):
    w = pressure(t,-.02,.16,.55,.89)
    for side in [-1,1]:
        reach = ease(t/.43)
        x = side*(28+55*reach)
        y = 19-58*w+6*side
        lower = quad((-12*side,22),(side*84,40),(x,y))
        foam = quad((x,y),(side*98,y-19),(side*108,y-2))
        ribbon(b,lower+foam[1:],18*w,BRINE,BLUE,ICE,w,.58)
        for j in range(3):
            crest = quad((x+7*side,y+9*j),(x+21*side,y-20+9*j),(x+29*side,y+4*j))
            ribbon(b,crest,7*w,BRINE,ICE,PAPER,w,.57)
        for i in range(4):
            age = (t-.07*i)/.67
            if not 0<age<1:
                continue
            u = side*(91-16*i)*ease(age/.62)
            v = 14-(62+17*cos(i))*4*age*(1-age)
            fleck(b,u,v,age*2.6+1.9,17,10,BRINE,BLUE,PAPER,
                  pressure(age,0,.19,.68,1))
    ribbon(b,arc(0,14,102*ease(t/.48),21,.06,3.12),11*w,BRINE,BLUE,ICE,w)


def roots(b,t):
    for i in [-1,1]:
        for j in range(2):
            f = ease((t-.12*j)/.45)
            trunk = []
            for k in range(51):
                u = k/50
                x = i*(48+23*sin(u*6.9+j*3.7))
                y = 29-(112-27*j)*u+8*sin(6*t+u*pi)
                trunk.append((x,y))
            path = trunk[:int(51*f)]
            ribbon(b,path,18-7*j,SOIL,0x97572A,HONEY,1,.26)
            if len(path)>15:
                x,y = path[-2]
                w = pressure(t,.15+.09*j,.41+.1*j,.69,.97)
                for v in [-1,1]:
                    a = -1.53+v*.89
                    u,vv = polar(11*w,a)
                    fleck(b,x+u,y+vv,a,34*w,19*w,PINE,JADE,0xC6F562,w)
    chip_fall(b,t,33,(SOIL,CLAY,HONEY),count=11,spread=93,floor=23)


def clay(b,t):
    for i in range(5):
        w = pressure(t,.04*i,.18+.04*i,.61+.02*i,.95)
        x = 38*(i-2)
        y = 38-ease((t-.04*i)/.2)*12
        top = y-(43+14*cos(i*1.44))*w
        pts = [(x-18,y),(x-19,top+8),(x,top),(x+19,top+9),(x+18,y)]
        b.paint(pts,CLAY,w)
        b.paint([pts[1],pts[2],pts[3],(x,top+17)],HONEY,w)
        b.paint([(x,top+17),pts[3],pts[4],(x,y)],0x77352A,w)
        b.stroke(pts+[pts[0]],5,SOIL,w,.01)
        path = [(x,top+4),(x-7,top+13),(x+3,top+22),(x-6,top+30)]
        b.stroke(path,5,SOIL,w)
    for side in [-1,1]:
        path = quad((-91,12+14*side),(0,12+28*side),(91,12+14*side))
        b.stroke(path,6,SOIL,.67)


def thunder(b,t):
    # Keep the center open for the face. A single sustained branching arc
    # resolves into two small rings, with no alternating white frames.
    for side in [-1,1]:
        anchor = side*(43+29*ease((t-.31)/.58))
        radius = 14+23*ease(t/.56)
        w = pressure(t,0,.16,.52,.84)
        path = [(anchor+side*dx,y) for dx,y in
                [(13,-91),(-13,-46),(1,-49),(-23,-14),(0,-19),(-9,9),(23,47)]]
        ribbon(b,path[:int(7.6*ease((t+.035)/.25))],16*w,INDIGO,VIOLET,PAPER,w,.6)
        for j in range(2):
            a = t*5+j*pi
            path = arc(anchor,0,radius,radius,a,a+2.83)
            ribbon(b,path,8*w,INDIGO,0x6BA9FF,ICE,w)
        star(b,anchor,0,21*w,SUN,w,-.5)


def buffeted(b,t):
    for i in range(3):
        age = (t-i*.096)/.76
        x = 58-112*ease(age)
        y = 35-34*i
        w = pressure(age,-.04,.22,.62,1)
        p = quad((x+65,y-18),(x,y+29),(x-63,y))
        p = [(a,v) for a,v in p if abs(a)<112]
        ribbon(b,p,12*w,PINE,JADE,MINT,w,.63)
        for side in [-1,1]:
            u = x+side*31
            v = y+17*sin(i*3+age*6+side)
            fleck(b,u,v,age*4+i,28*w,15*w,SOIL,CORAL,SUN,w)


def dazzled(b,t):
    x = 86-172*ease(t/.79)
    # Keep the bright line thin and the facets small and local.
    w = pressure(t,-.05,.22,.43,.8)
    for i in range(2):
        p = quad((-101,20-i*17),(0,14-i*25),(101,-5-i*17))
        ribbon(b,p,10*w,INDIGO,0xFF9433,SUN,w,.43)
    for i in range(5):
        u = 19*(i-2)
        if abs(x+u)>94:
            continue
        a = pressure(t,.035*i,.18+.035*i,.48+.044*i,.94)
        r = a*(39-10*abs(i-2))
        v = -11+17*sin(i*2.27+t*4)
        fleck(b,x+u,v,1.98,r*1.8,13*a,INDIGO,WHEAT,PAPER,a)
        if i==2:
            star(b,x+u,v,r*.89,SUN,a,.43)


def rage(b,t):
    w = pressure(t,-.04,.23,.56,.9)
    for side in [-1,1]:
        for i in range(3):
            x = side*(32+22*i)
            path = quad((side*20,69),(x+14*side,24-22*i),(x+17*sin(t*9+i),-85+17*i))
            flame(b,path[:int(41*ease((t+.04-.05*i)/.37))],(17+6*i)*w,w)
        start = .6+3.1*t
        flame(b,arc(0,0,78,67,start,start+pi*.81,side*.28+pi*(side+1)/2),17*w,w)
        pt = [(side*31,-14),(side*22,-41),(side*56,-19),(side*61,1),(side*34,12)]
        b.paint(pt,PLUM,w)
        b.stroke(pt[1:],7,WHEAT,w)
        star(b,side*46,-9,13*w,SUN,w,.37)


# Width in metres. Ground effects flatten, marks at the brow stay compact.
CUES = {
    "K001": (poison, 2.05), "K002": (blind, 1.64), "K003": (silence, 1.75),
    "K004": (confuse, 1.99), "K005": (sleep, 1.92), "K006": (paralysis, 2.04),
    "K021": (attack_down, 1.84), "K023": (defense_down, 1.69),
    "K029": (prone, 2.36), "K030": (opening, 2.18), "K051": (slowed, 2.11),
    "K052": (shocked, 2.07), "K054": (dazed, 1.84), "K055": (bleeding, 1.89),
    "K061": (canal, 2.26), "K162": (roots, 2.35), "K163": (clay, 2.02),
    "K165": (thunder, 2.03), "K166": (buffeted, 2.1), "K167": (dazzled, 1.82),
    "K168": (rage, 2.07),
}


def paint(key, t, size):
    b = Brush(size)
    CUES[key][0](b, t)
    image = b.finish()
    opacity = pressure(t, 0, .21, .58, .96)
    image.putalpha(image.getchannel("A").point(lambda a: round(a*opacity)))
    return image


def build(keys=()):
    for key in keys or CUES:
        flipbook(FOLDER, key, paint, MS, CUES[key][1], FRAMES, SIZE, generator="condition_effects")


if __name__ == "__main__":
    build(sys.argv[1:])
