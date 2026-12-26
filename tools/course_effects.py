"""Paint the small native sprites shared by the two ranges and the race.

python -X utf8 -E tools/course_effects.py
Requires Pillow. All pigment, grain and irregular spacing are baked offline.
"""
from math import cos, pi, sin

from PIL import Image, ImageChops, ImageDraw

from ink_effects import Brush, INK, PAPER, SUN, arc, clamp, ease, polar, quad
from mask_effects import DEST, GOLD, MINT, TAU, gilt, star, thread

ROWS = ("bull", "straw", "goblin", "lantern", "crow", "miss",
        "board", "hoof", "landing", "crash", "clear", "release")
SIZE, N = 144, 12
COPPER = (0x6D2620, 0xD14D23, 0xFFCF68)
BLUE = (0x1A2857, 0x5C7FB6, 0xCBE8FF)
FEATHER = (0x161432, 0x273D6C, 0x8BB2D9)
BARLEY = (0x70401D, 0xCF852A, 0xFFEB8E)


def shape(b, x, y, h, size, contour, col, alpha=1.):
    dx, dy = polar(size, h)
    b.paint([(x+u*dx-v*dy, y+u*dy+v*dx) for u, v in contour], col, alpha)


def feather(b, x, y, h, size, palette, a):
    # Separate vanes, curled spine and missing barbs at the tip.
    for side, col in [(-1, palette[0]), (1, palette[1])]:
        edge = [(-.39, 0), (-.26, .14), (.04, .18), (.26, .14),
                (.13, .055), (.32, .12), (.5, -.05), (.11, -.055)]
        shape(b, x, y, h, size, [(u, v*side) for u, v in edge], col, a)
    dx, dy = polar(size, h)
    b.stroke(quad((x-dx*.62, y-dy*.62), (x+dy*.07, y-dx*.07),
                  (x+dx*.48, y+dy*.48)), max(1.6, size*.052), palette[2], a)


def flake(b, x, y, h, size, palette, a):
    for contour, col in (
        ([(-.7, .12), (-.44, -.24), (.53, -.18), (.33, -.04), (.65, .11), (.04, .24)], INK),
        ([(-.66, .12), (-.2, -.14), (.12, -.1), (.5, .14), (.06, .21)], palette[1]),
        ([(-.41, -.18), (.5, -.15), (.02, -.04), (-.51, .02)], palette[2]),
    ):
        shape(b, x, y, h, size, contour, col, a)


def splinters(b, t, reach, count, palette, gravity, kind="straw"):
    for i in range(count):
        h = i*2.4 + .12*cos(i*13)
        u = clamp((t-i%4*.023) / (.71+i%5*.061))
        a = (1-ease((u-.54)/.46))*ease((t+.05)*9)
        r = 25+(reach-25)*(1-(1-u)**2)*(.77+.22*cos(i*3.7))
        x = r*cos(h)
        y = r*sin(h)*.77+gravity*u*u
        size = (1-u*.64)*(18+13*sin(i*9.8)**2)
        angle = h+sin(i*3.4)*u*4
        if abs(y) > 109:
            continue
        if kind=="crow" and i%2==0:
            feather(b, x, y, angle, size*1.57, FEATHER, a)
        elif i%3:
            flake(b, x, y, angle, size, palette, a)
        else:
            gilt(b, x, y, h, size*.8, GOLD, a, .24)


def bull(b, t, a, q):
    # Four arcs of a painted gold chrysanthemum open away from the centre.
    r = 41+51*q
    for j in range(4):
        h = j*pi/2+.56*q
        thread(b, arc(0, 0, r, r, h, h+1.28), 11-6*t, GOLD, a)
        thread(b, arc(0, 0, r-8, r-8, h+.27, h+1.31), 3, COPPER, a)
    for j in range(12):
        h = j*TAU/12+.05+q*.18
        r = 45+q*(49+6*sin(j))
        length = (25 if j%3 else 41)*(1-t*.85)
        x, y = polar(r, h)
        gilt(b, x, y, h, length, GOLD, a, .34)
        if j%3==0:
            star(b, x, y, 22*(1-t)+5, a)
        gilt(b, *polar(r-16, h+.22), h+.54, length*.56, (INK, PAPER, SUN), a)


def straw(b, t, a, q, broken):
    # Loosen a band of straw. Long stalks break apart first, then short husks.
    for j in range(12):
        h = j*TAU/12+.26+q*.19
        u, v = polar(1, h)
        length = 67+37*q
        path = quad((u*(27+37*q), v*(22+25*q)),
                    (u*64+14*v, v*53-9*u), (length*u, .76*length*v+16*q))
        thread(b, path, (10 if broken else 6)*(1-t*.58), BARLEY, a)
    splinters(b, t, 103, 29 if broken else 15, BARLEY, 43)


def goblin(b, t, a, q):
    for d in [-1, 1]:
        p = 36+33*q
        path = [(d*x,y) for x,y in [(20,-54), (p,-26), (p-8,-12), (p+22,11), (p+4,17), (p+30,56)]]
        thread(b, path, 14-7*t, COPPER, a)
        thread(b, [(x+6*d,y) for x,y in path], 5, GOLD, a)
        for i in range(3):
            x, y = d*(40+30*q+10*i), (16*q-37)*i+5
            gilt(b, x, y, -.23*d*i, 46-33*t, BARLEY, a, .22)
    splinters(b, t, 99, 17, COPPER, 34)


def lantern(b, t, a, q):
    b.halo((0, 0), 100, 0xFFA22F, .7*a)
    for j in range(10):
        h = j*TAU/10+.12+.22*q
        x, y = polar(29+q*53, h)
        y = .87*y-10*q
        w = 46*(1-.72*t)
        # Curved vermilion paper, gold ribs and a few floating cinders.
        for k in range(3):
            v = h+t*3.3*sin(j*13)+k*.34
            dx, dy = polar(k*w*.17, v+pi/2)
            c = COPPER if k!=2 else GOLD
            flake(b, x+dx, y+dy, v, w*(1-k*.19), c, a)
        beam = arc(x, y, w*.56, w*.23, h, h+2.4)
        thread(b, beam, 4, GOLD, a)
    for i in range(17):
        x, y = polar(42+sin(i*3.4)*28+q*29, i*2.4)
        y -= 18*t*t
        star(b, x, y, 11-6*t, a)


def crow(b, t, a, q):
    for d in [-1,1]:
        for j in range(3):
            p = 22+19*j
            path = quad((d*27, 14+p*.43), (d*(77+q*16), 10-j*8),
                        (d*(69+q*37), -p-24*q))
            thread(b, path[int(q*23):], 11-6*t, BLUE, a)
    splinters(b, t, 98, 17, FEATHER, 24, "crow")


def board(b, t, a, q):
    # A clean break along the two diagonals of the diamond-shaped board.
    for d in [-1,1]:
        for j in [-1,1]:
            m = 46+34*q
            line = [(d*5,j*m), (d*(m*.62+11),j*(m*.60+6)), (d*m, j*5)]
            thread(b, line, 14-9*t, MINT, a)
            gilt(b, d*(m+15), j*15, d*j*.69, 34-20*t, GOLD, a)
    splinters(b, t, 98, 19, BARLEY, 28)


def hoof(b, t, a, q, landing):
    r = 32+q*71
    # Large clouds remain translucent. Dark flecks and brush strokes carry
    # the movement against the pale track.
    for d in ([-1,1] if landing else [-1]):
        for j in range(5):
            w = 19+q*17
            x = d*(j*9+q*39-7)
            y = -q*(11+12*sin(j*5)**2)
            b.halo((x,y), w, 0xFFE3B0, .6*a, .79)
        path = quad((d*5,10), (d*(r-21), 6), (d*r,-9-18*q))
        thread(b, path, 8-5*t, BARLEY, a*.79)
        for j in range(14):
            x = d*(2+q*(47+53*cos(j*1.86)**2))
            y = 8-4*t*(1-t)*(14+48*sin(j*.71)**2)
            length = 4+11*(1-t)*cos(j*2.4)**2
            if j%3:
                flake(b, x, y, (.58+1.7*t)*d, length, BARLEY, a*.85)
            else:
                gilt(b, x, y, (t-.52)*d, length, (INK, 0xFFEDBA, PAPER), a, .43)


def clear(b, t, a, q):
    for j in range(5):
        path = quad((85-17*j, -20+13*j), (-9, 9+j*9), (-101+8*j, -54+j*13))
        thread(b, path[int(q*11):], 15-2*j, GOLD if j%2==0 else BLUE, a*.84)
    for i in range(9):
        h = i*1.37
        x, y = (i-4)*21, 28*sin(h)-23*q
        feather(b, x, y, .40*sin(h), 31-13*q, GOLD if i%2 else BLUE, a)
        star(b, x+5, y+11, 14-5*t, a)


def cell(row, i):
    b, t = Brush(SIZE), i/(N-1)
    a = 1-ease((t-.38)/.62)
    q = 1-(1-t)**2.6
    if row=="bull":
        bull(b,t,a,q)
    elif row in ("straw", "crash"):
        straw(b,t,a,q,row=="crash")
    elif row=="goblin":
        goblin(b,t,a,q)
    elif row=="lantern":
        lantern(b,t,a,q)
    elif row=="crow":
        crow(b,t,a,q)
    elif row=="board":
        board(b,t,a,q)
    elif row in ("hoof", "landing"):
        hoof(b,t,a,q,row=="landing")
    elif row=="clear":
        clear(b,t,a,q)
    elif row=="miss":
        for j in range(4):
            y = 14*(j-2)
            path = quad((-104, y+30), (-6, y*.75-10), (107, y*.59-28))
            thread(b, path[int(22*q):int(17+24*q)], 8-4*t, BLUE, a*.89)
    elif row=="release":
        for d in [-1,1]:
            pts = arc(0, 0, 39+q*58, 43+q*47, d*1.57-.87+q*.46, d*1.57+.87+q*.46)
            thread(b, pts, 12-9*t, GOLD, a)
            star(b,*pts[-1],19*(1-t),a)
    im = b.finish()
    if row not in ("hoof", "landing", "crash", "clear", "miss"):
        matte = Image.new("L", im.size, 255)
        d = ImageDraw.Draw(matte)
        h = im.width // 2
        for j in range(7,-1,-1):
            r = (23 if row=="release" else 17) + j
            d.ellipse((h-r,h-r,h+r,h+r),fill=round(255*j/7))
        im.putalpha(ImageChops.multiply(im.getchannel("A"),matte))
    return im


def atlas():
    im = Image.new("RGBA",(N*SIZE, N*SIZE))
    for row, name in enumerate(ROWS):
        for i in range(N):
            im.paste(cell(name,i), (SIZE*i,SIZE*row))
    return im


def trace():
    b = Brush(128)
    for j in [-1,1]:
        thread(b,quad((-87,14*j),(12,5*j),(104,0)),4.5,GOLD,.84)
    thread(b,quad((-105,0),(19,1),(105,0)),10,BLUE,.90)
    thread(b,quad((-97,0),(17,0),(103,0)),5,(GOLD[1],SUN,PAPER))
    star(b,77,0,24)
    return b.finish()


if __name__ == "__main__":
    for name, image in [("course_motion",atlas()), ("course_trace",trace())]:
        path = DEST/(name+".png")
        image.save(path,compress_level=9)
        print(name,image.size,path.stat().st_size)
