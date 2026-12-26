"""Sayo's Kitchen. Paint the single optional motion sheet with Pillow.

Run python -X utf8 -E tools/kitchen_effects.py to rebuild.
"""
from math import cos, pi, sin

from PIL import Image

from ink_effects import Brush, INK, PAPER, SUN, arc, ease, polar, quad
from mask_effects import DEST, GOLD, MINT, TAU, gilt, leaf, star, thread

ROWS = ("cut", "spring", "fire", "boil", "stir", "pound", "fold", "paw",
        "flip", "slap", "pour", "spill", "serve", "dash", "streak", "steam", "bubble")
SIZE, N = 120, 12
IRON = (0x2A4174, 0x62D3F7, 0xF9FFFF)
WATER = (0x154679, 0x30BBDC, 0xD8FFFF)
COAL = (0x1B1436, 0x443659, 0x9E889B)
FIRE = (0x932334, 0xFF5525, 0xFFDD46)
SAUCE = (0x7A4322, 0xF29A22, 0xFFF7B2)
RICE = (0x675078, 0xFFE6C4, 0xFFFFFF)
PLUM = (0x8F1D52, 0xE95176, 0xFFEDCA)


def drop(b, x, y, r, c, a, tilt=0):
    for d, k in [(1.15, 0), (1., 1)]:
        b.paint(arc(x, y, d*r, d*r*.75, 0, TAU, tilt, 17), c[k], a)
    b.paint(arc(x-r*.24, y-r*.29, .44*r, .25*r, 0, TAU, tilt, 13), c[2], a)


def chop(b, t, q, a):
    # A single downstroke. The fine glint is narrower than the cut line.
    tail = ease((t-.10)/.53)
    y = -29+103*ease((t+.11)/.42)
    pts = quad((29-39*tail, -104+144*tail), (1, y-72), (-6, y))
    thread(b, pts, 18*(1-tail), IRON, a)
    star(b, -6, y, 44*(1-t), a)
    impact = ease((t-.05)/.36)
    for j in range(8):
        h = 1.47 + (j-3)*.45
        x, y = polar((34+50*sin(j*2.)**2)*q, h)
        c = MINT if j%3 else RICE
        leaf(b, x, y+12, h-t*5, (22+14*cos(j)**2)*(1-t*.65), c, a*impact)
    for d in (-1, 1):
        r = 55*q
        thread(b, quad((d*r, 5), (d*(r+34), 28), (d*(r+43), 16)), 9-4*t, GOLD, a*impact)


def spring(b, t, q, a):
    for d in (-1, 1):
        for i in range(3):
            x, y = (35+40*q+9*i)*d, -52+33*i+21*sin(q*TAU+i)
            gilt(b, x, y, d*(i-.65)*.54, 27-11*t, PLUM, a, .39)
    # A quick, uncoiling line under the leaping ingredient.
    pts = []
    for i in range(95):
        u = i/94
        pts.append(((30+22*q)*sin(5*pi*u), 79-47*ease(q)-37*u+9*cos(5*pi*u)))
    thread(b, pts[int(68*t):], 11-5*t, PLUM, a)


def hearth(b, t, q, a):
    # Two wreaths of flame fan out below the pot. No marks in the soup.
    for d in (-1, 1):
        for j in range(4):
            u = 13+j*21
            length = (31+37*sin(j*.75)**2)*(1-.54*t)
            wave = []
            for i in range(27):
                f = i/26
                x = u + 9*q + f*9 + 6*f*sin(TAU*f+t*7+j)
                y = 48 - .29*u - q*(17+j*7) - length*f
                wave.append((x*d, y))
            thread(b, wave, (28-3*j)*(1-.75*t), FIRE, a)
            b.stroke(wave, 7-4*t, SUN, .92*a)
            x,y = wave[-1]
            gilt(b, x, y-15+6*t, -pi/2+.21*d, (12+6*sin(j))*(1-.5*t), GOLD, a, .46)
        thread(b, quad((d*8, 62-12*q), (54*d, 73-33*q), (96*d, 20-35*q)), 16-11*t, GOLD, a)


def boil(b, t, q, a):
    # Charcoal curls rise over the edges of a pot or scorched dish.
    for d in (-1, 1):
        for j in range(3):
            r = 8+(10+6*cos(j*2+d))*q
            x, y = d*(36+41*q+10*cos(3*j+d)), (j-1)*41-33*q+5*sin(j+d)
            pts = [((x+(1-u)*r*cos(8*u+t*4)*d), y+(1-u)*r*sin(8*u+t*4)) for u in (i/37 for i in range(38))]
            thread(b, pts, (22-17*t)*(1-.08*j), COAL, a)
            x,y = d*(28+q*(49+7*j)), 43-34*j-45*t
            gilt(b, x, y, d*(j-.4)*.64, 29-13*t, FIRE, a)
    for j in range(9):
        h = -.22 - j*.34
        x,y = polar(57+42*q,h)
        gilt(b,x,y,h,24-12*t,FIRE,a,.38)


def broth(b, t, q, a):
    # Kitchen view looks down on the liquid. Runtime supplies foreshortening.
    for j in range(3):
        h = TAU*j/3+1.78*q
        wake = [polar(26+q*23+u*49, h-2.1*u) for u in (i/42 for i in range(43))]
        thread(b, wake, 17-9*t, RICE, a*.9)
        thread(b, [(x*.82,y*.82) for x,y in wake], 7-4*t, GOLD, a*.86)
        x,y = wake[0]
        leaf(b,x,y,h-1,27-13*t,MINT,a)
        for k in range(3):
            x,y = polar(40+q*(53-8*k), h+.23*k)
            drop(b,x,y,(5-1.1*k)*(1-.5*t),RICE,a)

def mochi(b, t, q, a, folding):
    if folding:
        for j in range(3):
            h = TAU*j/3 + 1.84*q
            r = 87-36*q
            thread(b, arc(0, 9, r, r*.68, h, h+1.52, -.25), 22-13*t, RICE, a)
            x,y = arc(0,9,r,r*.68,h,h+1.52,-.25)[-1]
            leaf(b,x,y,h+2.1, 25-10*t, GOLD, a)
    else:
        for d in (-1, 1):
            thread(b, quad((d*(7+37*q),24), (d*(72+11*q),45), (d*(89+18*q),5)), 17-10*t, RICE, a)
            for j in range(4):
                x,y = d*(37+q*(31+11*j)), 17-q*(75-12*j)
                thread(b, quad((d*45, 4), (x, y-10), (x+4*d, y)), 10-3*t, RICE, a)
    for j in range(15):
        h = .43+j*2.398
        x,y = polar((22+q*(51+26*sin(j*1.45)**2)), h)
        drop(b, x, y*.85+51*t*t-12*q, 3+3*cos(j)**2, RICE, a, h)


def paw(b,t,q,a):
    for j in range(2):
        h = j*pi+q*2.2
        thread(b,arc(0,0,85,31,h,h+2.6,-.16),11-5*t,GOLD,a)
        x,y = arc(0,0,85,31,h,h+2.6,-.16)[-1]
        star(b,x,y,32-14*t,a)
    for j in range(3):
        h = j*TAU/3-q*2.1
        x,y = 62*cos(h), 42*sin(h)
        pts = [(x+r*cos(p), y+r*sin(p)) for r,p in
               ((24*(1-.44*t)*(1 if i%2==0 else .45),h+i*pi/5) for i in range(10))]
        b.paint(pts,PLUM[0],a)
        b.paint([(x+.78*(u-x),y+.78*(v-y)) for u,v in pts],GOLD[2],a)
        b.paint([(x+.43*(u-x),y+.43*(v-y)) for u,v in pts],GOLD[1],a)


def grill(b,t,q,a):
    for j in range(2):
        h = j*pi+2.45*q
        thread(b,arc(0,0,77,95,h,h+2.48), 20-11*t, FIRE,a)
        thread(b,arc(0,0,59,79,h+.47,h+2.61), 9-4*t, GOLD,a)
        for k in range(6):
            x,y = arc(0,0,89,98,h,h+.37*k)[-1]
            gilt(b,x,y,h+k*.37+1.57,(18+9*cos(k)**2)*(1-.6*t), GOLD,a,.46)


def slap(b,t,q,a):
    for j in range(13):
        h = TAU*j/13
        r = 53+22*q+12*sin(j)**2
        tail = r-27*(1-t)
        pts = [polar(tail,h-.15),polar(r,h-.19),polar(r+20,h),polar(r,h+.05)]
        b.paint(pts,INK,a*.85)
        b.paint([(x*.95,y*.95) for x,y in pts], PLUM[1],a)
        gilt(b,*polar(r-4,h),h,33-12*t,GOLD,a)
    for j in range(5):
        h = j*TAU/5+t*1.3
        star(b,*polar(58+37*t,h),31-17*t,a)


def season(b, t, q, a, spill):
    c = WATER if spill else SAUCE
    for j in range(3):
        h = j*TAU/3+q*.38
        r = 46+40*q
        thread(b, arc(0,11,r,r*.38,h,h+1.88), 15-8*t, c,a)
        if not spill:
            star(b, r*cos(h),11+r*.38*sin(h), 30-16*t,a)
    for j in range(11 if spill else 7):
        d = -1 if j%2 else 1
        x = d*(12+q*(18+67*sin(j*2.39)**2))
        height = 43+54*sin(j*1.66)**2 if spill else 20+42*sin(j*1.37)**2
        y = 3-4*t*(1-t)*height+26*t
        drop(b, x, y, (7 if spill else 6)*(1-.42*t), c,a,j*.43)
        if spill and j in (1,4,7,8):
            line = quad((d*(12+16*q),5),(.42*x,y-24*q),(x,y))
            thread(b,line[:max(5,int(38-22*q*t))],17-9*t,c,a*.91)
            for k in (1,2):
                drop(b,x+d*k*6,y+k*k*8,5-k,c,a)
        elif not spill and j%3:
            thread(b,quad((d*(15+30*q),5),(x,y-12),(x,y)), 12-6*t,c,a*.91)


def garnish(b,t,q,a):
    # One golden spray, mirrored on opposite sides of the dish.
    for i in range(2):
        x0 = -88+16*i
        x1 = 27+32*i+q*40
        path = quad((x0,58-17*i),(x1,71-q*25),(x1-15,-91+32*i))
        b.stroke(path,13-5*t,INK,a*.7)
        thread(b,path,10-3*t,GOLD,a)
        for j in range(6):
            x,y=path[6+6*j]
            leaf(b,x-5,y, -.72-.34*j, (46-2*j)*(.6+.4*q), MINT if i else GOLD,a)
            gilt(b,x+12,y+3,1.34-.28*j, 22+5*sin(j*1.31), GOLD,a,.47)
    for j in range(8):
        x,y=-33+q*(48+36*sin(j*1.76)), 65-j*20-12*q
        star(b,x,y,(15+9*cos(j)**2)*(1-.35*t),a)


def dash(b,t,q,a):
    for j in range(6):
        y = (j-2.5)*21
        x = -107+6*j
        path = quad((x+q*56,y),(-12,1.4*y+17*cos(j)),(96-22*cos(j)**2,.4*y))
        thread(b,path, (18-2*j)*(1-.7*t), RICE if j%2 else GOLD,a)
    for j in range(6):
        drop(b,-31+41*sin(j*1.8)-31*q, (22+28*q)*cos(j*2.8),5+4*sin(j)**2, RICE, a, .3)

def streak(b,t,q,a):
    for j in range(4):
        x,y = -47+27*j+16*q, 31-12*j-15*q
        leaf(b,x,y,-1.13-.22*j,47-5*j, GOLD,a)
        leaf(b,x+11,y+17,.43-.26*j,33-4*j,PLUM,a)
    thread(b,quad((-89,61), (17,34),(54,-26)),9-4*t,GOLD,a)
    star(b,58,-43,60-29*t,a)
    star(b,-7,-49+20*t,29-14*t,a)


def steam(b,t):
    # Each plume has a quiet start, curls through itself, then thins out.
    for j in range(2):
        pts = []
        for i in range(45):
            f = i/44
            x = (27+13*j)*sin(f*6.1+.52*j-t*4.3)+17*j
            y = 88-172*f+11*j
            pts.append((x,y))
        a = (.35-.11*j)*sin(t*pi)**1.35
        for width,opacity in [(41,.19),(29,.33),(19,.77),(10,1)]:
            b.stroke(pts,width*(.74+.38*t),PAPER,a*opacity)


def bubble(b, t):
    # The broth shows through a thin, cool rim. The specular crescent
    # breaks into droplets, leaving a flattened ripple as the bubble pops.
    r = 24+49*ease(t/.71)
    a = (1-ease((t-.59)/.20))*(.4+.6*ease(t/.21))
    y = 41-r*.52
    b.paint(arc(0,y,r,.80*r,0,TAU),IRON[0],a*.13)
    thread(b,arc(0,y,r,r*.80,.13,TAU-.23),13,IRON,a*.76)
    b.stroke(arc(0,y,r*.74,r*.55,3.45,4.90),r*.27,PAPER,a)
    b.stroke(arc(0,y,r*.69,r*.59,.40,1.97),r*.16,SUN,a*.81)
    q = ease((t-.56)/.44)
    a = sin(q*pi)**.6
    if a > .001:
        thread(b,arc(0,26,60+40*q,24+21*q,.10,TAU-.09),11-5*q,IRON,a*.73)
        for j in range(5):
            h = 3.34+j*.68
            x,y = polar(45+53*q,h)
            drop(b,x,y+9,13-5*q,IRON,a,h)


def cell(name,i):
    b=Brush(SIZE)
    t=i/(N-1)
    q=1-(1-t)**2
    a=1-ease((t-.41)/.59)
    if name == "steam":
        steam(b,t)
    elif name == "bubble":
        bubble(b,t)
    elif name in ("pour","spill"):
        season(b,t,q,a,name=="spill")
    elif name in ("pound","fold"):
        mochi(b,t,q,a,name=="fold")
    else:
        painter={"cut":chop,"spring":spring,"fire":hearth,"boil":boil,"stir":broth,
                 "paw":paw,"flip":grill,"slap":slap,"serve":garnish,"dash":dash,"streak":streak}
        painter[name](b,t,q,a)
    return b.finish()


def atlas():
    sheet=Image.new("RGBA",(SIZE*N,SIZE*len(ROWS)))
    for row,name in enumerate(ROWS):
        for i in range(N):
            sheet.paste(cell(name,i),(i*SIZE,row*SIZE))
    return sheet


if __name__=="__main__":
    path=DEST/"kitchen_motion.png"
    sheet=atlas()
    sheet.save(path,compress_level=9)
    print(path,sheet.size,path.stat().st_size)
