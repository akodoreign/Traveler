"""Paint Traveler's spell attacks and wards in target-relative coordinates.

Run python -X utf8 -E tools/kami_effects.py [storm ...] to regenerate.
One small atlas per spell carries the full arc of its motion and debris.
"""
from math import atan2, cos, pi, sin
from random import Random
import sys

from ink_effects import Brush, EFX, INK, SUN, PAPER, arc, clamp, ease, flipbook, mix, polar, quad


FOLDER = EFX / 'spell'
BLUE, ICE, BRINE = 0x175EA4, 0x98FFFF, 0x073856
PLUM, CORAL, WHEAT = 0x43102D, 0xFF5035, 0xFFD258
VIOLET, INDIGO, STAR = 0x9F82FF, 0x200F52, 0xF5D6FF
PINE, JADE, MINT = 0x003337, 0x19D19D, 0x93FFE0
SOIL, CLAY, HONEY = 0x3C2028, 0xB25F37, 0xFFD977


def pressure(t, start=0., crest=.15, fall=.38, end=.83):
    return ease((t-start)/(crest-start)) * (1-ease((t-fall)/(end-fall)))


def ribbon(b, points, width, edge, ink, light, opacity=1., inside=.32):
    """Ink outline keeps the bright core readable against the rice fields."""
    if width < .5 or opacity <= .01:
        return
    b.stroke(points, width + 3, edge, opacity*.9)
    b.stroke(points, width, ink, opacity)
    b.stroke(points[1:-1], width*inside, light, opacity)


def star(b, x, y, r, light, a=1., turn=0.):
    for i in range(2):
        size = r * (1 if i == 0 else .64)
        b.shard(x, y, turn+pi/2*i, size*2, size*.39, light, a)
        b.shard(x, y, turn+pi/2*i, size*1.62, size*.19, PAPER, a)


def fragments(b, t, seed, colors, count, pos=(0, 30), lift=1., speed=1., span=1.48, w=1.):
    """A fan of flecks with a ballistic arc and a common ground plane."""
    rand = Random(seed)
    edge, mid, high = colors
    for i in range(count):
        lag = rand.uniform(.015, .19)
        life = rand.uniform(.47, .81)
        a = (t-lag)/life
        direction = rand.uniform(-span, span)
        vx = sin(direction)*rand.uniform(42, 108)*speed
        height = cos(direction)*rand.uniform(35, 103)*lift
        if not 0 < a < 1:
            continue
        x = pos[0] + vx*a*(1.85-.85*a)
        y = pos[1] - height*4*a*(1-a)
        if abs(x) > 111 or abs(y) > 108:
            continue
        angle = atan2(-height*4*(1-2*a), vx*(1.85-1.7*a))
        width = (4.5 if i % 4 else 8)*w*(1-.49*a)
        length = (6.5+21*(1-a)**3)*w
        alpha = pressure(a, 0, .09, .64, 1)
        b.shard(x, y, angle, length+2.9, width+2.4, edge, alpha*.8)
        b.shard(x, y, angle, length, width, mid, alpha, high)


def ground(b, t, edge, color, shine, floor=42, radius=106):
    # Ellipse aligned to the oblique battle camera. Broken sections move apart.
    w = pressure(t, 0, .16, .32, .72)
    r = (1-(1-t)**4)*radius
    for i in range(5):
        a = i*pi*.4 + .24*t
        p = arc(0, floor, r, r*.205, a, a+1.13-.35*t)
        ribbon(b, p, 7*w, edge, color, shine, w)


def storm(b, t):
    # The entire tree grows from the same forks. No per-frame white noise.
    flash = pressure(t, -.015, .13, .28, .6)
    column = [(40,-119), (14,-90), (24,-87), (-6,-58), (8,-56),
              (-15,-31), (1,-32), (-13,-6), (2,-9), (-7,13), (5,42)]
    branches = [
        [column[2], (44,-79), (41,-64), (62,-69), (59,-57), (86,-50), (93,-32)],
        [column[3], (-31,-53), (-33,-68), (-59,-60), (-64,-79), (-91,-66)],
        [column[5], (-40,-33), (-45,-16), (-60,-26), (-79,-14), (-91,-18), (-109,3)],
        [column[6], (22,-37), (27,-16), (53,-17), (45,-5), (75,3), (73,14), (103,27)],
        [column[8], (-24,0), (-33,17), (-51,7), (-61,25), (-87,32)],
    ]
    b.halo((2,-16), 98, 0x6674FD, .88*flash)
    ground(b, t, INDIGO, 0xA17BFF, PAPER)
    for i, pts in enumerate(branches+[column]):
        main = i == len(branches)
        reveal = ease((t+.035)/.18) if main else ease((t-.055-.019*(i%3))/.15)
        decay = 1-ease((t-.26)/(.39 if main else .47))
        if decay < .025 or reveal <= 0:
            continue
        path = []
        for j, (x, y) in enumerate(pts):
            step = reveal*(len(pts)-1)-j
            if step < 0:
                path.append(mix(pts[j-1], (x, y), step+1))
                break
            path.append((x+2*sin(19*t+j)*t, y))
        wide = (21 if main else 7)*(.25+.75*decay)
        ribbon(b, path, wide, INDIGO, 0x4659DF, ICE, decay, .66)
        b.stroke(path, wide*.35, PAPER, decay)
    x, y = column[-1]
    star(b, x, y-10, 47*flash, ICE, flash, -.19)
    fragments(b, t, 6, (INDIGO, 0x79C3FF, PAPER), 19, pos=(3,38))
    fragments(b, t, 71, (SOIL, WHEAT, PAPER), 14, pos=(0,41), lift=.54, w=.83)


def current(b, t):
    # A curling breaker folds over a lacquered staff. Preserve the hollow
    # under the lip and let the foam separate before the staff dissolves.
    w = pressure(t, -.02, .23, .42, .81)
    lift = ease(t/.31)*(1-ease((t-.40)/.41))
    b.halo((0,0), 92, 0x00BBDD, .55*w)
    ground(b, t, BRINE, 0x22BFFF, PAPER)
    for i in range(5):
        path = []
        for j in range(58):
            f = j/57
            phase = (-.10 + f*1.07)*pi
            d = 73 - f*28 - i*5
            x = 13-26*t+d*cos(phase)
            y = 40-lift*(10+(d+11)*sin(phase)+30*f)-i*1.5
            path.append((x,y))
        if not i:
            ribbon(b, path, 38*w, BRINE, BLUE, 0x13D7E5, w, .64)
        else:
            b.stroke(path, (3 if i%2 else 6)*w, (ICE if i%2 else BRINE), .85*w)
    for i in range(7):
        a = .3 + .4*i
        x, y = 9-26*t+65*cos(a), 38-lift*(21+83*sin(a)+4*i)
        head = quad((x+14,y+7), (x-1,y-27*w), (x-16,y+5+9*i*w/7))
        ribbon(b, head, 11*w, BRINE, 0x76ECFF, PAPER, w, .6)
        if w > .02:
            b.shard(x-11, y-6, -.15, 15*w, 7*w, PAPER, w)
    pos = ease(t/.24)
    staff = quad((85-151*pos, -18+72*pos), (94-89*pos, -47+46*pos), (80,-76))
    ribbon(b, staff, 13*w, BRINE, 0x24CBFE, PAPER, w, .49)
    for f in [.11, .19, .81, .89]:
        x, y = staff[int(40*f)]
        b.shard(x, y, .84, 17*w, 7*w, BRINE, w)
        b.shard(x, y, .84, 14*w, 4*w, SUN, w)
    fragments(b, t, 41, (BRINE, 0x39DFFF, PAPER), 25, pos=(-7,31), lift=1.28, speed=1.05)


def vortex(b, t, wind=False):
    edge, color, light = (PINE, 0x52D6AE, PAPER) if wind else (BRINE, 0x1E9FFC, ICE)
    w = pressure(t, -.04, .18, .49, .83)
    b.halo((0,-7), 92, color, w*.45)
    for i in range(4):
        phase = t*1.45 - i*.17
        rise = clamp(phase+.12)
        alpha = pressure(phase, -.11, .15, .6, 1.04)
        if not alpha:
            continue
        radius = (52+52*rise) if wind else (102-64*rise)
        y = 45-120*rise if wind else -64+108*rise
        for j in range(2):
            a = (i*.46+j)*pi + phase*6.1
            path = arc(0, y, radius, radius*.26, a, a+2.99, -.16 if wind else .11)
            ribbon(b, path, (12 if wind else 23)*alpha, edge, color, light, alpha, .52)
            accent = [(x,v+7) for x,v in path[10:]]
            b.stroke(accent, 3, light, alpha*.9)
    if not wind:
        ground(b, t, BRINE, 0x32C4FA, ICE)
        fragments(b, t, 31, (BRINE, 0x3DE7D3, PAPER), 22, lift=1.3)
        return
    for i in range(18):
        age = (t-i*.019)/.67
        if not 0 < age < 1:
            continue
        angle = i*7.05+age*7
        x = cos(angle)*(59+age*49)
        y = 44-137*age+16*sin(angle)
        a = pressure(age, 0, .12, .76, 1)
        size = a*(13 if i % 3 == 0 else 8)
        for j in range(3):
            q = angle+.85*(j-1)
            dx, dy = polar(.28*size, q)
            b.shard(x+dx, y+dy, q, 1.13*size, .62*size, SOIL, a)
            b.shard(x+dx, y+dy, q, .96*size, .52*size, CORAL, a, WHEAT)



def embers(b, t, seed, count, drift=0):
    rand = Random(seed)
    for i in range(count):
        delay = rand.uniform(0,.27)
        life = rand.uniform(.42,.73)
        age = (t-delay)/life
        x0 = rand.uniform(-84,84)
        height = rand.uniform(92,157)
        if not 0 < age < 1:
            continue
        x = x0 + sin(i+age*5)*14 + drift*age
        y = 43-age*height
        angle = atan2(-height, 70*cos(i+age*5)+drift)
        size = pressure(age, 0, .14, .68, 1)
        if abs(x) > 112:
            continue
        b.shard(x,y,angle, 19*size, 7*size, PLUM, size)
        b.shard(x,y,angle, 16*size, 5*size, CORAL, size, SUN)


def flame(b, path, w, alpha):
    if alpha < .01:
        return
    b.stroke(path, w*1.13, PLUM, alpha*.88)
    b.stroke(path, w, 0xC52221, alpha)
    b.stroke(path[:int(len(path)*.91)], w*.74, 0xFF681E, alpha)
    b.stroke(path[:int(len(path)*.77)], w*.48, WHEAT, alpha)
    b.stroke(path[:int(len(path)*.6)], w*.22, PAPER, alpha)


def inferno(b, t):
    w = pressure(t, -.04, .18, .46, .82)
    b.halo((0,-4), 99, CORAL, .82*w)
    ground(b, t, PLUM, CORAL, SUN)
    for i in [-2, 2, -1, 1, 0]:
        age = (t-.047*abs(i))/.75
        scale = pressure(age, -.06, .25, .58, 1)
        reach = (156-22*abs(i))*ease((age+.03)/.51)
        shape = []
        for j in range(48):
            f = j/47
            y = 50-reach*f
            x = (31+8*f)*i + (5+15*f)*sin(i*4-7*t+6*f) - 15*(1-f)
            shape.append((x,y))
        trail = shape[int(47*ease((age-.43)/.57)):]
        flame(b, trail, (51-9*abs(i))*scale, scale)
    for i in range(2):
        a = t*5+i*pi
        path = arc(0, 15-50*t, 91, 28, a, a+2.75, -.29)
        flame(b, path, w*19, w)
    embers(b, t, 87, 31)


def breath(b,t):
    # A fire kami with a hooked snout and ivory horns breaks out of the wake.
    alpha = pressure(t,-.03,.17,.47,.78)
    b.halo((-5,-8), 98, CORAL, .26*alpha)
    embers(b, t, 55, 38, -26)
    grow = (.25+.7*ease(t/.28))*(1-.22*ease((t-.44)/.36))
    sweep = ease(t/.62)
    face = 67-136*sweep
    height = 8-38*ease(t/.27)+6*sin(12*t)
    # The wake forks above and below the victim. Delay its outer strands,
    # then let the flame ends break away while the head is still moving.
    for i in [-1,1,0]:
        path = []
        for k in range(49):
            u = k/48
            x = face+(114-face)*u
            wave = sin(t*15-u*7+i)*7
            y = height + wave + i*(18+43*sin(u*2.46))
            path.append((x,y))
        strength = pressure(t,-.05,.19,.32+.04*i,.78)
        part = path[:49-int(44*ease((t-.41)/.35))]
        flame(b,part,(11+11*abs(i))*strength,strength if i else .58*strength)
    for i in [-1,1]:
        age = t+.04*i
        reach = 102*ease((age+.02)/.47)
        sweep_arc = arc(0,-1,reach,55,0,pi*i,.02)
        start = round(45*ease((age-.23)/.5))
        flame(b,sweep_arc[start:],15*alpha,.88*alpha)
    if alpha < .01:
        return
    def move(x, y):
        return face+x*grow, height+y*grow
    def panel(points, color):
        b.paint([move(*p) for p in points], color, alpha)
    def whisker(a,c,d,width,color):
        b.stroke(quad(move(*a), move(*c), move(*d)), width*grow, color, alpha)
    for i in [0,1]:
        tip = (79,-78+25*i+9*sin(t*13+i))
        whisker((4,-31), (28,-61+16*i), tip, 17, PLUM)
        whisker((4,-31), (28,-61+16*i), tip, 11, WHEAT)
        whisker((4,-31), (28,-61+16*i), tip, 4, PAPER)
    panel([(-52,-12),(-28,-17),(-13,-39),(17,-48),(5,-37),(62,-55),
           (34,-25),(77,-29),(38,-6),(63,-2),(18,8),(44,22),(-6,25),
           (-34,38),(-43,31),(-7,8),(-46,3)], PLUM)
    panel([(-50,-11),(-22,-14),(-11,-36),(9,-42),(0,-31),(52,-48),
           (20,-21),(64,-26),(27,-5),(7,1),(0,-12),(-36,-4)], CORAL)
    panel([(-47,-10),(-20,-13),(-6,-28),(21,-34),(-4,-20),(-12,-9)], WHEAT)
    panel([(-18,-16),(17,-25),(2,-9),(-9,-10)], PLUM)
    panel([(-13,-16),(8,-19),(-5,-13)], PAPER)
    panel([(-44,0),(-35,-3),(-39,13)], PAPER)
    panel([(-27,1),(-21,2),(-25,12)], SUN)
    panel([(-38,31),(0,11),(27,20),(-14,22),(-34,34)], WHEAT)
    whisker((-45,-7), (-51,-60), (14,-68+14*sin(t*19)), 5, SUN)
    whisker((-43,-4), (-34,55), (49,41+14*cos(t*15)), 6, WHEAT)
    star(b, *move(-6,-16), 10*alpha, SUN, alpha, -.3)


def crystal(b, x, y, angle, height, radius, palette, opacity):
    edge, dark, color, lit = palette
    def p(u,v):
        return x+cos(angle)*u+sin(angle)*v, y+sin(angle)*u-cos(angle)*v
    tip = p(0,height)
    peak = p(radius*.22,height*.68)
    left, right = p(-radius,height*.56), p(radius,height*.72)
    heel = p(-radius*.58,0)
    base, foot = p(.26*radius,2), p(radius*.64,0)
    b.paint([tip,left,heel,foot,right],edge,opacity)
    b.paint([tip,peak,base,heel,left],dark,opacity)
    b.paint([tip,right,foot,base,peak],color,opacity)
    b.paint([tip,peak,right],lit,opacity)
    b.paint([tip,left,peak],color,opacity)
    b.stroke([heel,base,foot,right,tip,left,heel],3.4,edge,opacity,.1)
    b.stroke([base,peak,tip],3.3,lit,opacity,.14)
    b.stroke([left,peak,right],2.8,lit,opacity)


def spires(b, t, jade):
    palette = (PINE,0x017976,JADE,MINT) if jade else (SOIL,0x64302B,CLAY,HONEY)
    edge, dark, color, light = palette
    b.halo((0,16), 103, color, .68*pressure(t,0,.17,.45,.82))
    ground(b,t,edge,color,light)
    if jade:
        for i in range(6):
            theta = pi*i/3-.34
            w = pressure(t,0,.17,.39,.78)
            rx = 76+19*t
            a,c = polar(rx,theta),polar(rx,theta+pi/3)
            ribbon(b,quad(a,mix(a,c,.5),c),5*w,PINE,JADE,SUN,w,.55)
        for i in range(5):
            angle = i*2*pi/5-.42
            age = (t-.026*i)/.68
            w = pressure(age,0,.21,.43,1)
            x,y = polar(90*ease((age+.12)/.58),angle)
            if w:
                crystal(b,x,y,angle-pi/2,84*w,16*w,palette,w)
        star(b,0,0,42*pressure(t,.08,.24,.36,.69),MINT,1,-.28)
    else:
        for i in [-1,1]:
            crack = [(0,48),(29*i,42),(39*i,55),(56*i,48),(76*i,59),(98*i,55)]
            w = pressure(t,-.04,.14,.43,.86)
            ribbon(b,crack,10*w,edge,dark,HONEY,w,.52)
        for i in [-2,2,0,-1,1]:
            age = (t-.044*abs(i))/.84
            w = pressure(age,0,.21,.51,1)
            height = (146-28*abs(i))*(.92+.08*cos(12*age))*w
            if w:
                crystal(b,i*19,44+abs(i)*2,i*.36-.09,height,24*w,palette,w)
    fragments(b,t,118,(edge,color,light),30,lift=1.28)
    fragments(b,t,86,(edge,dark,light),11,lift=.84,speed=1.04,w=1.44)



def drifting_lights(b,t,color,seed,fall=False):
    rand = Random(seed)
    for i in range(23):
        delay = rand.uniform(0,.34)
        x0 = rand.uniform(-96,96)
        rate = rand.uniform(.46,.66)
        age = (t-delay)/rate
        if not 0 < age < 1:
            continue
        x = x0+sin(6*age+i)*8
        y = 55-age*160
        if fall:
            y = -y
        w = pressure(age,0,.27,.54,1)
        if i%3:
            b.shard(x,y,pi*.5,18*w,7*w,PINE,w)
            b.shard(x,y,pi*.5,15*w,5*w,color,w,PAPER)
        else:
            star(b,x,y,12*w,color,w,.1+.43*age)


def lotus(b,t):
    # Keep the heart of the flower below the actor's face. The rear petals
    # open first and frame a hollow centre above the shallow pool.
    w = pressure(t,0,.25,.56,.88)
    b.halo((0,20),99,0x2BCFB8,.54*w)
    ground(b,t,PINE,JADE,MINT,57,101)
    for row in range(3):
        for i in range(-2,3):
            age = clamp((t-.069*row)/(.37-.04*row))
            a = pressure(t,.04*row,.2+.06*row,.46+.065*row,.84+.053*row)
            angle = -pi/2 + (i*.61+.11*(row%2))*(.41+.65*ease(age))
            reach = (94-row*20-abs(i)*7)*ease(age)
            if a<.01:
                continue
            edge, mid, light = [(PINE,JADE,MINT),(0x73274C,0xF4698D,0xFFDECA),
                                (0x8E2B52,0xFF9EAC,0xFFF0D6)][row]
            start = (i*3,54-row*3)
            def point(x,y):
                return start[0]+x*cos(angle)-y*sin(angle),start[1]+x*sin(angle)+y*cos(angle)
            end = point(reach,0)
            radius = reach*.41
            right = quad(start,point(reach*.47,radius),end)
            left = quad(start,point(reach*.4,-radius),end)
            b.paint(right+left[::-1],mid,a*.87)
            b.paint(left+[start],light,a*.84)
            b.stroke(right,3.4,edge,a*.86)
            b.stroke(left,3.6,edge,a*.86)
            b.stroke(quad(start,point(reach*.6,3),end),2.9,PAPER,a)
    star(b,0,26-57*ease((t-.26)/.49),23*w,SUN,w,.27)
    drifting_lights(b,t,MINT,459)


def rampart(b,t):
    # Small fired-clay lamellae slide around the caster and lock together.
    w = pressure(t,0,.22,.64,.88)
    b.halo((0,5),94,CLAY,.48*w)
    ground(b,t,SOIL,CLAY,HONEY,56)
    for row in range(3):
        for i in range(7):
            phase = (i-3)*.53 + (row%2)*.25
            age = t-.062*row-.016*abs(i-3)
            alpha = pressure(age,0,.16,.49,.73)
            if alpha < .01:
                continue
            angle = phase + .34*(1-ease(age/.26))
            x = 78*sin(angle)
            y = 17+24*cos(angle)-27*row+64*(1-ease(age/.24))-47*ease((age-.5)/.23)
            width = 21*(.48+.52*cos(angle))
            height = 34
            def tile(dx,dy):
                return (x+dx*width, y+dy*height-4*dx*sin(angle))
            pts = [tile(-1,-.52),tile(1,-.52),tile(.85,.29),tile(0,.54),tile(-.85,.29)]
            b.paint(pts,CLAY,.77*alpha)
            b.paint(pts[:2]+[tile(0,.12)],HONEY,.73*alpha)
            b.stroke(pts+[pts[0]],4,SOIL,alpha,.04)
            b.shard(x,y,pi/2,14,8,SOIL,alpha)
            b.shard(x,y,pi/2,10,6,SUN,alpha)
    fragments(b,t,741,(SOIL,CLAY,HONEY),17,lift=.9,w=.96)


def eclipse(b,t,kind):
    inward = kind == 'rift'
    bolt = kind == 'starfall'
    w = pressure(t,-.03,.2,.46,.83)
    radius = (66 if inward else 49)*w
    turn = t*3.6
    b.halo((0,0),107,VIOLET,.68*w)
    if bolt:
        path = quad((113,-81),(67,-70),(-46,38))
        ribbon(b,path[:int(41*ease((t+.05)/.28))],29*w,INDIGO,VIOLET,STAR,w,.47)
    for j in range(2):
        a = .5*j+turn
        path = arc(0,0,92,36,a,a+pi*1.46,(-.38 if j else .38))
        ribbon(b,path,7*w,INDIGO,VIOLET,STAR,w,.5)
    if radius > 1:
        b.paint(arc(0,0,radius,radius,0,2*pi),0x160E34,w*.71)
    for i in range(3):
        a = i*2*pi/3+turn
        points = arc(0,0,radius,radius,a,a+1.99)
        ribbon(b,points,13*w,INDIGO,VIOLET,(STAR if i else SUN),w,.49)
        x,y = points[-1]
        star(b,x,y,12*w,SUN,w,turn*.4)
    if bolt or inward:
        p = pressure(t,.04,.21,.34,.72)
        star(b,0,0,(87 if inward else 64)*p,STAR,p,-.63)
        star(b,0,0,38*p,SUN,p,.19)
    else:
        p = pressure(t,.16,.39,.64,.89)
        moon = arc(0,0,29*p,29*p,-1.1,4.12,.16)
        b.stroke(moon,14*p,SUN,p)
        b.stroke(moon,5*p,PAPER,p)
    for i in range(28):
        age = (t-.011*i)/.72
        if not 0 < age < 1:
            continue
        a = i*2.4+age*1.7
        r = 13+96*(1-age if inward else age)
        x,y = polar(r,a)
        p = pressure(age,0,.17,.65,1)
        b.shard(x,y,a+.66,(33 if inward else 14)*p,8*p,INDIGO,p)
        b.shard(x,y,a+.66,(29 if inward else 11)*p,5*p,VIOLET,p,SUN if i%4 else STAR)



def ward(b,t):
    # Counterspell. Two halves of a seal close into a sharply tilted mirror.
    w = pressure(t,0,.23,.47,.81)
    for j in range(2):
        phase = (1-j*2)*ease((t+.01)/.39)
        x = (1-j*2)*46*(1-abs(phase))
        pts = arc(x,0,58,89,pi*(j-.5),pi*(j+.5),.27)
        b.paint(pts,INDIGO,.46*w)
        ribbon(b,pts,14*w,INDIGO,VIOLET,STAR,w,.51)
        for i in range(6):
            a = (i+.5)/6
            u,v = pts[round(a*50)]
            b.shard(u,v,a*pi+2.1,24*w,12*w,INDIGO,w)
            b.shard(u,v,a*pi+2.1,19*w,9*w,SUN,w)
    ribbon(b,quad((-22,85),(0,0),(22,-85)),14*w,INDIGO,VIOLET,PAPER,w,.49)
    star(b,0,0,34*w,SUN,w,.27)
    drifting_lights(b,t,STAR,911,True)


PAINTERS = dict(storm=storm,current=current,whirlpool=vortex,wind=lambda b,t: vortex(b,t,True),
                inferno=inferno,breath=breath,jade=lambda b,t: spires(b,t,True),
                spires=lambda b,t: spires(b,t,False),lotus=lotus,rampart=rampart,ward=ward)
for key in ['moon','rift','starfall']:
    PAINTERS[key] = lambda b,t,k=key: eclipse(b,t,k)


def paint(name,t,size):
    b = Brush(size)
    PAINTERS[name](b,t)
    image = b.finish()
    if name == 'breath':
        # Feather the flame where it passes over the target's torso. Keep
        # the surrounding horn tips, embers and streaming fire at full value.
        alpha = image.getchannel('A')
        pixels = alpha.load()
        for y in range(size):
            for x in range(size):
                if pixels[x,y]:
                    d = ((x/size-.5)/.21)**2 + ((y/size-.58)/.25)**2
                    pixels[x,y] = round(pixels[x,y]*(.17+.83*ease(d)))
        image.putalpha(alpha)
    if t > .78:
        image.putalpha(image.getchannel('A').point(lambda a: round(a*ease((1-t)/.22))))
    return image


# Primary impact. Width in metres, lifetime in ms. Keep the original action
# waits, even when the last few flecks settle after the target can move again.
SPELLS = dict(storm=(3.73,642),current=(3.46,660),wind=(3.17,690),whirlpool=(3.04,690),
              inferno=(3.04,684),breath=(3.2,695),spires=(3.1,671),jade=(2.84,620),
              lotus=(2.4,746),rampart=(2.4,720),ward=(2.24,704),moon=(2.39,710),
              rift=(2.8,664),starfall=(2.71,624))
SEEDS = dict(spark=(INDIGO,0x5865EF,ICE),tide=(BRINE,0x1ABADD,ICE),
             gust=(PINE,JADE,MINT),fire=(PLUM,CORAL,WHEAT),gem=(PINE,JADE,SUN),
             bloom=(PINE,0xF4698D,MINT),void=(INDIGO,VIOLET,STAR),stone=(SOIL,CLAY,HONEY))


def seed(name,t,size):
    b = Brush(size)
    edge,color,light = SEEDS[name]
    w = .43+.57*ease(t/.54)
    # Survives small on the moving hand. Its size never eclipses the hit.
    b.halo((0,0),102,color,.87*w)
    for i in range(2):
        angle = t*4.9+pi*i
        path = arc(0,0,76*w,61*w,angle,angle+2.66,.15)
        ribbon(b,path,19*w,edge,color,light,.91,.49)
        star(b,*path[-1],15*w,light,.92,angle)
    b.shard(0,0,-.69,97*w,65*w,edge)
    b.shard(0,0,-.69,83*w,52*w,color,1,light)
    star(b,0,0,31*w,PAPER,1.,-.69)
    image = b.finish()
    if t > .8:
        image.putalpha(image.getchannel('A').point(lambda a: round(a*ease((1-t)/.2))))
    return image


def flight(name,t,size):
    b = Brush(size)
    name = name[:-5]
    edge,color,light = SEEDS[name]
    b.halo((-26,0),81,color,.94)
    for i in [-1,1]:
        y = i*(34+16*sin(t*6.1))
        path = quad((-32,0),(41,y),(116,12*i))
        if name == 'spark':
            path = [(-32,0),(2,y*.48),(15,0),(27,y*.72),(61,y*.18),(80,y*.57),(110,4*i)]
        ribbon(b,path,18,edge,color,light,.96,.5)
    if name == 'fire':
        flame(b,quad((-65,0),(14,-9),(119,12*sin(8*t))),45,1.)
    elif name == 'gem':
        crystal(b,49,0,-pi/2,111,26,(PINE,0x036C70,JADE,MINT),1)
    else:
        b.shard(-23,0,0,111,56,edge)
        b.shard(-23,0,0,94,46,color,1,light)
    star(b,-34,0,37,PAPER,.98,-.28)
    return b.finish()


def build(only=()):
    for k,(width,ms) in SPELLS.items():
        if not only or k in only:
            flipbook(FOLDER,k,paint,ms,width,20,160,generator='kami_effects')
    for k in SEEDS:
        if not only or k in only:
            flipbook(FOLDER,k,seed,763,1.15,16,96,billboard=True,generator='kami_effects')
            if k in ('spark','gem','fire','gust','tide'):
                flipbook(FOLDER,k+'_bolt',flight,530,2.16,12,112,generator='kami_effects')


if __name__ == '__main__':
    build(sys.argv[1:])
