"""Paint a compact, deterministic sheet for the five 3D tabletop games.

Run python -X utf8 -E tools/table_effects.py with Pillow installed.
"""
from math import cos, pi, sin

from PIL import Image, ImageChops, ImageDraw

from ink_effects import Brush, INK, PAPER, arc, ease, polar, quad
from mask_effects import DEST, GOLD, MINT, TAU, gilt, leaf, rock, star, thread

ROWS = ("turn", "match", "mismatch", "wet", "spill", "seal", "evidence", "doubt",
        "earth", "water", "fire", "air", "void", "black", "white", "basalt", "shell", "blocked")
N, SIZE = 12, 112
RED = (0x8D1E25, 0xEE432D, 0xFFBB67)
DARK = (0x0B1022, 0x2A344C, 0x6194AD)
BONE = (0x574331, 0xF3DDAD, 0xFFFBE5)
JADE = (0x214332, 0x89BE3F, 0xEDFF9E)
SEA = (0x102569, 0x277ED0, 0x82F8FF)
BREEZE = (0x2F4278, 0xABE9FF, 0xFFF9E8)
NIGHT = (0x251247, 0x7C4DBC, 0xFACCFF)


def cards(b, name, t, q, a):
    if name == "turn":
        r = 73 + 13*q
        for dx in (-1, 1):
            for dy in (-1, 1):
                path = quad((r*dx, (23+33*q)*dy), ((r+4)*dx, (r+7)*dy), ((19+36*q)*dx, r*dy))
                thread(b, path, 8-4*t, GOLD, a)
                star(b, (r-4)*dx, (r-4)*dy, (18+9*sin(q*pi))*(1-.5*t), a)
        return
    # Lower right portrait corner. The runtime mirrors this small ornament
    # for the other three edges, leaving the portrait's interior untouched.
    u = 13+29*q
    if name == "match":
        for flip in (False, True):
            def p(x, y):
                return (y,x) if flip else (x,y)
            thread(b, quad(p(4, 6),p(12+u, -12),p(u,-95)), 10-4*t, GOLD, a)
            for j in range(3):
                x,y=p(u+6*j, -12-22*j)
                h = .48+.25*j-.64*q
                leaf(b,x,y,pi/2-h if flip else h, (29+16*q)*(1-.15*j), MINT, a)
        star(b, u-2, u-2, 22+15*sin(q*pi), a)
    else:
        for d in (-1,1):
            path = quad((3+u, -91), (11+u, -48), (u+7,-14))
            if d < 0:
                path = [(y,x) for x,y in path]
            thread(b, path, 18-8*t, RED, a)
            gilt(b, 16+u+19*d,16+u-19*d,-.71,27,RED,a,.43)


def ink(b, t, q, a, spill):
    # A dry cut of ink, then drops dragging away from the brush.
    col = RED if spill else DARK
    r = (17+46*q) if spill else 16+23*q
    for j in range(17):
        h = j*2.39 + .07
        u = (.53 + .45*sin(j*1.3)**2)*r
        x, y = polar(u,h)
        end = min(98, u*(1.28+.62*cos(j)**2))
        offset = polar(end,h+.03)
        b.stroke(quad((.6*x,.6*y), (x,y*.7), offset), (12 if spill else 9)*(1-t), col[0], a*.8)
        px,py = offset
        radius = (1+3*cos(j*2.4)**2)*(1-.6*t)
        b.paint(arc(px,py,radius,radius*1.18,0,TAU,n=14), col[0], a)
    for j in range(3):
        h = j*2.1+t*.45
        thread(b,arc(0,0,r,r,h,h+1.54), (11 if spill else 9)*(1-t),col,a)
    if spill:
        for s in (-1,1):
            line = quad((-58,-s*56), (-16,s*6), (66,s*47))
            b.stroke(line,25-11*t,INK,a*.78)
            b.stroke(line,21-10*t,RED[1],a)
            b.stroke(line,5,RED[2],a*.77)
    else:
        b.paint(arc(0,0,r*.85,r*.7,0,TAU), INK, a*.57)
        b.stroke(arc(0,0,r*.6,r*.51,3.36,5.2),5,PAPER,a*.7)


def seal(b, t, q, a):
    # Five inked petals on a turning vermilion seal stamped in the margin.
    r = 74 + 13*(1-ease(t*4))
    for i in range(5):
        h = TAU*i/5 - pi/2 + .17*q
        x,y = polar(r*.53,h)
        thread(b,arc(x,y,29,18,.22,TAU-.22,h),10, RED, a)
        leaf(b,x,y,h,34,GOLD,a)
        star(b,*polar(98, h+.58), 20*(1-t), a)
    for radius in [r+2,r+11]:
        thread(b,arc(0,0,radius,radius,.05,TAU+.05), 5, RED, .85*a)
    star(b,0,0,32,a)


def evidence(b,t,q,a,wrong):
    # The split seal rejects a selection. A jade eye shows the right object.
    if wrong:
        for d in (-1,1):
            for s in (-1,1):
                thread(b,quad((s*48,d*18), (s*78,d*35), (s*91,d*65)), 16-8*t,RED,a)
                gilt(b,s*(62+31*q),d*28,d*s,23-10*t,GOLD,a)
        return
    w = 83 + 11*q
    for s in (-1,1):
        line = quad((-w,0), (5,-s*(74+49*q)), (w,0))
        thread(b,line,13-8*t,MINT,a)
        thread(b,arc(0,0,62,51,1.57*s-.51,1.57*s+.51),6,GOLD,a)
        for j in range(4):
            gilt(b,s*(w-j*10), 17-j*12, .19*j*s, 24-4*j, GOLD,a)
        star(b,s*w,0,22*(1-t),a)

def circle(b, name, t, q, a):
    r = 48+29*q
    col = {"earth":JADE,"water":SEA,"fire":RED,"air":BREEZE,"void":NIGHT}[name]
    for j in range(5):
        h = j*TAU/5 + .26*q
        thread(b,arc(0,0,r,r,h,h+.96),6-3*t,col,a*.88)
    if name == "earth":
        for j in range(8):
            h=j*pi/4+.25*q
            rock(b,*polar(r+7*sin(j)**2,h), h+pi/4+q*.24, (28+11*cos(j)**2)*(1-.3*t), JADE,a)
            leaf(b,*polar(r+18,h+.34),h-.64,22,JADE,a)
    elif name == "water":
        for j in range(3):
            h = j*TAU/3+q*1.3
            wave = [polar(r+7+13*sin(i/35*pi), h+i/22) for i in range(36)]
            thread(b,wave,20-9*t,SEA,a)
            x,y=wave[-1]
            thread(b,arc(x*.85,y*.85,13,13,h+1.58,h+6.57), 8, SEA,a)
            for i in range(4):
                gilt(b,*polar(r+25-i,h+i*.36),h+i*.36-1.,13+8*sin(i),BREEZE,a,.48)
    elif name == "fire":
        for j in range(13):
            h=j*TAU/13 + .21*q
            wave=[]
            for k in range(26):
                u=k/25
                rad=r-8+u*(24+15*sin(j*2.1+5*t)**2)
                wave.append(polar(rad,h+u*.30+sin(u*TAU)*.08))
            thread(b,wave, (17+7*sin(j)**2)*(1-.6*t), RED,a)
            if j%2:
                gilt(b,*polar(91+9*q,h),h+.1,17, GOLD,a)
    elif name == "air":
        for j in range(3):
            h=j*TAU/3+q*1.8
            for i in range(3):
                ribbon=[polar(r+(k/40-.46)*36+7*i, h+k*.046) for k in range(41)]
                thread(b,ribbon[3*i:], 12-3*i, BREEZE, a*(1-.15*i))
            leaf(b,*polar(r+12,h-.19), h-1, 26, BREEZE, a)
    else:
        for j in range(3):
            h=j*TAU/3+q*.64
            thread(b,arc(0,0,r+11,r-25,h*.1,h*.1+TAU,h), 8-3*t,NIGHT,a)
            x,y=polar(r+4,h)
            b.halo((x,y),23,NIGHT[1],a*.7)
            star(b,x,y,38-17*t,a, NIGHT[2])
            star(b,*polar(r+17,h+.88),17-8*t,a)


def go(b, name, t, q, a):
    take = name in ("basalt","shell")
    blocked = name == "blocked"
    col = RED if blocked else DARK if name in ("black","basalt") else BONE
    if take:
        chips = 7 if name == "shell" else 9
        for j in range(chips):
            h = TAU*j/chips+q*(-.36 if name == "shell" else .28)
            x,y = polar(28+q*(44+19*sin(j*1.62)**2),h)
            if name == "shell":
                thread(b,arc(x,y,15-6*t,19-8*t,h+.1,h+2.74),19-12*t,col,a)
            else:
                rock(b,x,y,h+t*2.3, (40-28*t)*(1+.23*sin(j)), col,a)
    if blocked:
        for j in range(4):
            h = j*pi/2+pi/4
            # Meet just inside the dotted cursor. An open middle still
            # distinguishes the stone from an empty ko point.
            r = 54 - 12*q
            thread(b, [polar(r,h), polar(85+13*q,h)], 23-7*t, RED, a)
            gilt(b,*polar(r+8,h),h+pi/2,42-13*t,RED,a,.44)
    else:
        r = (68-27*q) if take else (51+47*q)
        pieces = 3 if name == "white" else 5
        for j in range(pieces):
            h = j*TAU/pieces + q*(-.61 if name == "white" else .34)
            thread(b,arc(0,0,r,r,h,h+5.5/pieces), (17 if name == "white" else 13)-8*t,col,a)
            if not take:
                star(b,*polar(r,h),20-11*t,a,col[2])


def cell(name, i):
    b = Brush(SIZE)
    t = i/(N-1)
    q = 1-(1-t)**2
    a = 1-ease((t-.41)/.59)
    if name in ROWS[:3]:
        cards(b,name,t,q,a)
    elif name in ("wet","spill"):
        ink(b,t,q,a,name=="spill")
    elif name=="seal":
        seal(b,t,q,a)
    elif name in ("evidence","doubt"):
        evidence(b,t,q,a,name=="doubt")
    elif name in ROWS[8:13]:
        circle(b,name,t,q,a)
    else:
        go(b,name,t,q,a)
    im = b.finish()
    if name not in ("match","mismatch","wet","spill","seal"):
        centre = 32 if name in ROWS[:3] else 15 if name in ("evidence","doubt") else 12
        matte = Image.new("L", im.size, 255)
        d = ImageDraw.Draw(matte)
        h = SIZE//2
        for j in range(4,-1,-1):
            r=centre+j
            d.ellipse((h-r,h-r,h+r,h+r),fill=round(j*255/4))
        im.putalpha(ImageChops.multiply(im.getchannel("A"),matte))
    return im


def atlas():
    im = Image.new("RGBA", (SIZE*N,SIZE*len(ROWS)))
    for row,name in enumerate(ROWS):
        for i in range(N):
            im.paste(cell(name,i), (i*SIZE,row*SIZE))
    return im


if __name__ == "__main__":
    path=DEST/"table_motion.png"
    sheet=atlas()
    sheet.save(path,compress_level=9)
    print(path, sheet.size, path.stat().st_size)
