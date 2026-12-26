"""Rebuild the Ikoma Grand Sumai atlas. Everything is drawn about the contact."""
from math import cos, pi, sin
from random import Random

from PIL import Image

from ink_effects import Brush, INK, PAPER, SUN, arc, clamp, ease, polar, quad
from mask_effects import DEST, GOLD, MINT, TAU, gilt, star, thread

WIDTH, N = 204, 10
# Store shallow strokes in fewer scanlines. Each row retains a 256-unit design square in play.
HEIGHTS = (80, 112, 134, 88, 164, 128, 136, 92, 144, 76, 120, 126, 128)
CLAY = (0x622E29, 0xAB5B2D, 0xFFBA60)
OAT = (0x854120, 0xEC994C, 0xFFE495)
FIRE = (0x911D38, 0xF54227, 0xFFBB47)
SALT = (0x284A92, 0x66DDF1, 0xFBFFFD)
JADE = (0x06505D, 0x00B699, 0xA8FBEA)
PLUM = (0x831754, 0xE4438C, 0xFFA58A)
BLUE = (0x172973, 0x657DFF, 0xB0DEFF)


def clay(b, t, q, a):
    """Near and far edges uncurl, then the clay faults creep beyond them."""
    rng = Random(509)
    r = 24 + 65*q
    for i in range(13):
        angle = (i + rng.uniform(-.4, .4))*TAU/13
        reach = (17 + rng.uniform(63, 90)) * (1 - (1-t)**4)
        points = []
        for j in range(6):
            u = (j + 1)*.16
            points.append(polar(min(111, 20+reach*u), angle+rng.uniform(-.16, .16)))
        b.stroke(points, 5.5*(1-t), CLAY[1], a*.69)
        b.stroke(points, 3*(1-t), CLAY[0], a)
        b.stroke([(x, y+3) for x, y in points], 1.5, OAT[2], a)
        fork = points[2:4] + [polar(18+reach*.81, angle+.16)]
        b.stroke(fork, 2, CLAY[0], a*.76)
    for i in range(5):
        theta = i*TAU/5 + .5*q
        w = TAU/5*(.94 - .43*q)
        path = arc(0, 0, r, r, theta, theta+w*.84)
        thread(b, path, (7+i%3)*(1-.75*t), OAT, a)
        b.stroke(arc(0, 0, r*1.18, r*1.18, theta-.5, theta-.5+w), 3.5, CLAY[0], .76*a)
        b.stroke(arc(0, 0, r*.88, r*.88, theta+.25, theta+.25+w), 2, PAPER, a)
    for i in range(26):
        angle = i*TAU/26
        p = polar(r*rng.uniform(.91, 1.21), angle)
        b.shard(*p, angle+q, 8*(1-t), 4, CLAY[i%3], a)


def plume(b, t, q, a):
    """Two shoulders of ochre dust curling through the flying clay."""
    rng = Random(63)
    for d in (-1, 1):
        for i in range(3):
            u = clamp(t*1.25 - .1*i)
            x = d * (16 + (78 - i*16) * (2*u-u*u))
            y = -6 - (20 + i*21)*u
            r = 6 + 10*u
            ridge = [(x+d*r*m, y+r*n) for m,n in
                     [(-2.3, 1.45), (-.7, .27), (-.62,-.26), (-.09,-.87),
                      (.51,-.62), (.94,-.1), (.81,.29), (.31,.21),
                      (.02,-.16), (-.18,.29), (.55,.87), (1.,.78), (.7,1.18)]]
            b.paint(ridge, OAT[1], a*.38)
            b.stroke(ridge[:7], 4, CLAY[0], a*.42)
            b.stroke(ridge[2:8], 2.7, OAT[2], a*.88)
            b.stroke(quad((d*16,1), (x,y*.6), (x-d*4,y-2)), 9*(1-t), CLAY[0], a*.64)
            b.stroke(quad((d*13,2), (x-d*4,y*.6), (x-d*2,y-6)), 5*(1-t), OAT[2], a)
        for i in range(20):
            vx, vy = rng.uniform(29, 91), rng.uniform(69, 188)
            x = d*(12 + vx*t)
            y = -vy*t+99*t*t
            angle = q*6 + i
            size = rng.uniform(3, 11)*(1-.55*t)
            b.shard(x, y, angle, size+1, size*.66, CLAY[0], a, CLAY[2])
            if i%4 == 0:
                b.stroke(quad((d*15,1), (x*.73,y-38*t), (x, y)), 1.8, PAPER, .75*a)


def salt(b, t, q, a):
    """The fan of salt leaves the palm and breaks into faceted white grains."""
    rng = Random(150)
    for i in range(4):
        u = clamp(t*1.94-i*.071)
        head = 77+i*7
        bend = quad((0,0), (-39+i*23, -59-i*12), (head,-13-i*15))
        thread(b, bend[int(37*u*u):int(8+32*u)], 3.8-i*.45, SALT, .89*a)
    for i in range(31):
        u = max(0, .045+t-.12*rng.random())
        x = (rng.uniform(-80,86)*u + 13)*1.02
        y = -rng.uniform(101,201)*u + 105*u*u - 5
        intensity = (.74+.26*cos(i*3+t*13)**2) * a
        size = rng.uniform(3.4,7.9)*(1-.4*t)
        if i%7 == 0:
            star(b, x, y, size*2.95, intensity, SALT[1])
        else:
            b.shard(x, y, i+u*4, size+2, size*.82+1.6, SALT[0], intensity*.72)
            b.shard(x, y, i+u*4, size, size*.82, PAPER, intensity, SALT[1])


def rush(b, t, q, a):
    """Air drawn inward as both wrestlers leave their marks."""
    for d, c in ((-1,GOLD),(1,FIRE)):
        for j in range(5):
            start, h = 106-j*7, (-1)**j*(51-j*7)
            path = quad((d*start, h), (d*56, h*1.04), (d*8, h*.20))
            thread(b, path[int(31*t*t):int(10+30*q)], 6-j*.92, c, .92*a)
            x, y = path[int(9+30*q)]
            b.shard(x, y, 0, 11, 2.5, PAPER, a)


def clash(b, t, q, a):
    """Opposed gold and vermilion, with a clear channel through the grip."""
    for d,c in ((-1,GOLD),(1,FIRE)):
        for j in range(4):
            for k in (-1,1):
                p = .36+.38*j + .06*d*k
                dx,dy = polar(35+q*(52+j*6),p)
                catch = 9+23*q
                path = quad((d*catch,k*(8+18*q)),(d*(3+5*j+q*24),k*(20+32*q)),(d*dx,k*dy))
                thread(b,path[int(35*t*t):], (5.8+j*1.36)*(1-.68*t), c, a)
                gilt(b,d*dx,k*dy,p*k*d,(25-j*2)*(1-.82*t),c,a)
        for k in (-1,1):
            x = d*(43+61*q)
            y = k*(21+37*q)
            thread(b,quad((x,y*.4),(x*.85,y*.96),(x*.62,y)),5,c,.77*a)
            star(b, d*(11+14*q), k*(21+53*q), 26*(1-t), a, SUN)


def answer(b, t, q, a):
    """The counter sweeps under the other wrestler's arms."""
    for j,c in enumerate((GOLD,JADE,JADE)):
        path = quad((-85+16*j, 24+9*j), (21,69+j*6), (98-j*7,-52-j*13))
        thread(b, path[int(t*36):int(9+31*ease(t*2.8))], 7+j*2, c, a)
    for i in range(12):
        theta = i*.18-1.2
        r = 20+(61+i%4*9)*q
        gilt(b, *polar(r,theta), theta-.23, (21-i%3*4)*(1-.64*t), (JADE,GOLD)[i%2], a)
    star(b,15+64*q,-11-38*q,28*(1-.42*t), a, MINT[2])


def bruise(b, t, q, a):
    """Broken, falling ember strokes point away from the failed block."""
    for j in range(8):
        theta = -.86+j*.26
        x, y = polar(37+(61-j%2*18)*q, theta)
        start = 11+59*q*q
        edge = [(start,4), (x*.77,y*.5-11), (x*.69,y*.7-7), (x,y+16*t*t)]
        thread(b,edge,13*(1-.84*t),FIRE,a)
    for i in range(12):
        x,y = polar(16+(74+i%3*9)*q, i*.245-1.34)
        b.shard(x, y+9*t*t, 7*t+i, 8, 4, FIRE[0], a, FIRE[2])
    for j in (-1,1):
        thread(b,quad((-24*q, j*21),(-31*q,j*37),(14+15*q,j*53)),5,FIRE,a)


def palms(b, t, q, a):
    """A short tilted comb for each alternate hand."""
    for j in range(4):
        x = 99-8*j
        path = quad((-88+13*j, 3+j*13),(-21,28+j*9),(x,-52+j*19))
        thread(b, path[int(31*t*t):int(15+25*q)], 8-j, (GOLD,FIRE)[int(j==0)], a)
    for i in range(6):
        theta = i*.45-1.3
        gilt(b,*polar(25+78*q,theta),theta,26*(1-t), GOLD,a)


def smash(b, t, q, a):
    """Compression bow and split pennants at the end of a travelling strike."""
    r = 13+54*q
    for j in range(3):
        for k in (-1,1):
            line = arc(r-70-j*13,0,73+j*20,51+51*q,k*(.08+.09*j),k*1.48)
            thread(b, line, (10-3*j)*(1-.68*t), (GOLD,FIRE,GOLD)[j], a)
    for i in range(12):
        theta = (i-5.5)*.20
        x,y = polar(25+(64+i%3*9)*q,theta)
        gilt(b, x, y, theta, (33-i%3*7)*(1-.61*t), GOLD if i%2 else FIRE, a)
    for i in (-1,1):
        for j,c in enumerate((FIRE,GOLD)):
            path=quad((-102+21*q, i*(28+j*17)),(-28, i*(40+j*22)),(r,i*(9+j*9)))
            thread(b,path[int(31*t):],7-2*j,c,a)
        star(b,r+8,i*(6+29*q),23*(1-t),a)


def skid(b, t, q, a):
    """Straw dragged loose at the edge of the dohyo."""
    for i in range(5):
        y = i*11-15
        thread(b,quad((-92*q,y),(-38*q,y+7),(11+14*q,y)), 7-i, CLAY, a)
    for j in range(12):
        x = -12-(j%4*17+35)*q
        y = -t*(50+j%5*25) + 95*t*t
        angle = j*pi/6 + q*3.15
        gilt(b,x,y,angle, (17-j%4*2)*(1-.54*t), OAT,a,.24)


def count(b, t, q, a):
    """A fan of gold leaf with a dry red pressure mark on the clay."""
    r = 24+55*q
    for j in range(9):
        w = .18*(.86-.36*q)
        angle = -.5*pi + (j-4)*.37
        x,y = polar(r, angle)
        shape = [polar(r-14,angle-w*.6),polar(r+17,angle-w),polar(r+23,angle),polar(r+17,angle+w),polar(r-14,angle+w*.6)]
        b.paint(shape, FIRE[0], a*.8)
        b.paint([shape[0],shape[1],shape[2],shape[-1]], (GOLD,FIRE)[j%2][1], a)
        b.shard(x,y,angle,30,4,SUN,a)
        star(b,*polar(r+26,angle), 11*(1-t), a)
    for j in range(3):
        start = -.1 + j*TAU/3
        thread(b,arc(0,0,r*.95,r*.95,start,start+1.87-.6*q),8-j*2,(FIRE,GOLD,FIRE)[j],a)


def cheer(b, t, q, a):
    """Folded streamers from the rafters, interleaved with the actual cushions."""
    rng = Random(1010)
    for j, c in enumerate((PLUM,BLUE,GOLD,FIRE)):
        curve = []
        for k in range(48):
            v = k/47
            x = 6 + v*(91-j*29) + 8*sin(11*v+j*3)
            y = -8 - (242-j*13)*v + 231*v*v + 34*t
            curve.append((x-20, y))
        front = min(47, int(12+q*43))
        start = int(39*t)
        thread(b,curve[start:front],6*(1-.42*t),c,a)
    for i in range(24):
        vx, vy = rng.uniform(-72,93), rng.uniform(91,211)
        angle = i*2 + i%5*t
        x = vx*q
        y = -vy*t + 147*t*t
        u, v = polar(rng.uniform(3,8),angle)
        color = (GOLD,JADE,FIRE,BLUE,PLUM)[i%5]
        r = .13 + .48*abs(sin(t*7+i))
        p = [(x+u*m+r*v*n,y+v*m-r*u*n) for m,n in ((1,1),(-1,1),(-1,-1),(1,-1))]
        b.paint(p,color[0],a)
        b.paint([p[0],p[1],p[3]],color[2] if i%2 else color[1],a)
        b.stroke(p[:3],1.5,PAPER,a)


def drum(b,t,q,a):
    """Pressure leaves the skin as a trio of curling gold strokes."""
    r = 64+39*q
    for i in range(3):
        start = i*TAU/3+.81*q
        line = arc(0,0,r,r,start,start+1.89-.75*q)
        thread(b,line,7*(1-.54*t),GOLD,a)
        b.stroke(arc(0,0,r*.89,r*.89,start+.24,start+1.78-.6*q),2.2,PAPER,a*.92)
        for j in range(3):
            angle = start+.23+j*.19
            gilt(b,*polar(r+5-j*6,angle),angle,17*(1-q),GOLD,a)


ROWS = (clay, plume, salt, rush, clash, answer, bruise, palms, smash, skid, count, cheer, drum)


def atlas():
    sheet = Image.new("RGBA", (WIDTH*N, sum(HEIGHTS)))
    y = 0
    for h, paint in zip(HEIGHTS, ROWS):
        for i in range(N-1):
            b = Brush(WIDTH)
            t = i/(N-1)
            paint(b,t,1-(1-t)**2,1-ease((t-.42)/.58))
            pad = 4 if paint is clay else 0
            cell = b.sheet.resize((WIDTH, h - 2*pad), Image.Resampling.LANCZOS)
            sheet.paste(cell,(i*WIDTH,y + pad))
        y += h
    return sheet


if __name__ == "__main__":
    path = DEST / "sumai_motion.png"
    sheet = atlas()
    sheet.save(path,compress_level=9)
    print(path, sheet.size, path.stat().st_size)
