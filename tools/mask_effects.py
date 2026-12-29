"""Paint the Game of Masks' directional barbs and theatre gestures.

python -X utf8 -E tools/mask_effects.py [metal ... | stage]
One prepainted sprite per motion. All cells have transparent gutters for linear
sampling. The native camera supplies the heading, position and depth.
"""
from math import cos, pi, sin
import sys

from PIL import Image, ImageChops, ImageDraw

from ink_effects import Brush, EFX, INK, PAPER, SUN, arc, clamp, ease, polar, quad

DEST = EFX.parent / "mini_ui"
# Deep pigment, body, reflected edge. Use silhouettes as well as colour.
PAINTS = {
    "metal": (0x273D80, 0x58B3E7, 0xCEFAFF),
    "wood": (0x095E52, 0x41BD73, 0xE3FF89),
    "fire": (0x9C1331, 0xFF5426, 0xFFD24F),
    "water": (0x0A2568, 0x247CCA, 0x56EFFF),
    "earth": (0x934023, 0xE37E25, 0xFFE375),
    "stone": (0x392F64, 0x816AAE, 0xD0CDFF),
    "silk": (0x8C164F, 0xE84393, 0xFFB4DE),
}
GESTURES = ("entrance", "draw", "guard", "stun", "heal", "wit", "poise",
            "timing", "miss", "fall", "word", "drain")
TAU = 2 * pi
GOLD = (0xAB5628, 0xF7AC3E, 0xFFF0A2)
MINT = (0x04635F, 0x2AC99F, 0xC3FFE1)


def thread(b, line, width, c, opacity=1.):
    """Ink keyline, painted shoulder, then a needle of light."""
    if width < .15 or opacity < .015:
        return
    for w, color, a in ((1.2*width+1, INK, .70), (width, c[0], .97),
                        (.73*width, c[1], 1.), (.27*width, c[2], 1.)):
        b.stroke(line, w, color, a*opacity)


def gilt(b, x, y, a, size, c, opacity=1., ratio=.28):
    width = size * ratio
    b.shard(x, y, a, size + 2, width + 2, INK, opacity*.74)
    b.shard(x, y, a, size, width, c[1], opacity, c[2])
    b.shard(x, y, a, size*.77, width*.19, PAPER, opacity)


def star(b, x, y, size, opacity=1., c=SUN):
    for a, n in ((0, 1), (pi/2, 1.37)):
        b.shard(x, y, a, n*size, size*.25, c, opacity)
        b.shard(x, y, a, n*size*.83, size*.11, PAPER, opacity)


def leaf(b, x, y, a, size, c, opacity=1.):
    def pt(u, v):
        return (x+size*(u*cos(a)-v*sin(a)), y+size*(u*sin(a)+v*cos(a)))
    b.paint([pt(-.47, 0), pt(-.14, -.27), pt(.16, -.25), pt(.62, .04),
             pt(.24, .17), pt(-.05, .23), pt(-.38, .15)], INK, opacity*.88)
    b.paint([pt(-.4, 0), pt(-.1, -.22), pt(.15, -.21), pt(.55, .04),
             pt(.1, .18), pt(-.28, .13)], c[1], opacity)
    b.paint([pt(-.39, 0), pt(-.08, -.22), pt(.14, -.20), pt(.55, .04),
             pt(0, -.05)], c[2], opacity)
    b.stroke(quad(pt(-.64, .09), pt(.03, -.08), pt(.39, 0)), size*.067, c[0], opacity)


def rock(b, x, y, a, size, c, opacity=1.):
    def pt(u, v):
        return (x+size*(u*cos(a)-v*sin(a)), y+size*(u*sin(a)+v*cos(a)))
    rim = [pt(-.50, .14), pt(-.32, -.37), pt(.16, -.44),
           pt(.55, -.03), pt(.29, .29), pt(-.14, .4)]
    b.paint(rim, INK, opacity)
    faces = (c[1], c[2], PAPER, c[1], c[0], c[0])
    inner = pt(.05, -.03)
    for i, col in enumerate(faces):
        b.paint([rim[i], rim[(i+1) % len(rim)], inner], col, opacity*.96)
    b.stroke(rim + rim[:2], max(2, size*.065), INK, opacity*.9)


def fold(b, x, y, a, r0, r1, half, c, opacity=1.):
    """A pair of planes sharing a golden rib."""
    for d, color in ((-1, c[0]), (1, c[1])):
        p = [(x+r*cos(h), y+r*sin(h)) for r, h in (
            (r0, a), (r0, a+half*d), (r1*.9, a+half*d), (r1, a))]
        b.paint(p, color, opacity)
        b.stroke(p[1:]+[p[0]], 2.8, c[2], opacity)
    b.stroke([(x+r*cos(a), y+r*sin(a)) for r in (r0, (r0+r1)/2, r1)], 2.6, SUN, opacity)


def cell(b, hole=0):
    im = b.finish()
    if hole:
        # Leave real pixels of the defending mask visible through contact.
        matte = Image.new("L", im.size, 255)
        d = ImageDraw.Draw(matte)
        h = im.width / 2
        for i in range(8, -1, -1):
            r = (hole + i) * im.width / 256
            d.ellipse((h-r, h-r, h+r, h+r), fill=round(255*i/8))
        im.putalpha(ImageChops.multiply(im.getchannel("A"), matte))
    return im


def flight(material, t):
    """Loop the local detail, independent of the projected flight path."""
    b, z, c = Brush(128), t*TAU, PAINTS[material]
    b.halo((35, 0), 79, c[1], .67, .58)
    for j in range(3):
        s = j - 1
        tail = -111+9*j
        line = quad((tail, 13*s+6*sin(z+j)), (-17, 26*s+9*cos(z)), (61, s))
        thread(b, line, 7 if j==1 else 3, c, .7)
    if material == "metal":
        for s in [-1, 1]:
            y = s*(22+3*sin(z))
            gilt(b, -6, y, -.15*s, 103, c, .96, .083)
            gilt(b, 32, y*.61, -.21*s, 48, GOLD, .97, .13)
        gilt(b, 23, 0, 0, 154, c, 1., .18)
        star(b, 53+18*sin(z), -5, 21)
    elif material == "wood":
        for s in [-1, 1]:
            y = s*(35+4*sin(z))
            thread(b, quad((-59, y), (12, 5*s), (59, 0)), 8, c)
            for j in range(3):
                leaf(b, -37+34*j, y*(.78-.19*j), s*(.32+.28*cos(z+j)), 31+j, c)
        leaf(b, 55, 0, .07*sin(z), 71, c)
        thread(b, quad((-33, 4), (34, 1), (96, 0)), 4, GOLD)
    elif material == "fire":
        for j in range(7):
            q = j-3
            pts = [(-93+166*u+13*cos(z+q)*(1-u),
                    (1-u**3)*q*12+sin(u*10+z+q)*10*(1-u)) for u in (i/30 for i in range(31))]
            thread(b, pts, 26-4*abs(q), c, .86)
        for s in [-1, 1]:
            thread(b, quad((-15, 30*s), (46, 5*s), (92, 0)), 17, (c[1], c[2], PAPER))
        gilt(b, 52, 0, 0, 80, GOLD, .99, .40)
    elif material == "water":
        for j in range(3):
            w = 22-j*6
            pts = [(u*128-79, w*sin(z+u*TAU+j*2.1)) for u in (i/44 for i in range(45))]
            thread(b, pts, 5+j*3, c)
        for j in range(3):
            theta = z + j*2.0944
            line = arc(38, 0, 44, 33, theta, theta+2.64, -.21)
            thread(b, line, 18, c)
            thread(b, line[18:], 6, (c[1], c[2], PAPER))
        thread(b, arc(42, -1, 22, 16, -z, -z+4.52), 15, c)
    elif material == "earth":
        for j in range(5):
            h = (j-2)*.42
            fold(b, -25, 0, h, 24, 101+6*cos(z+j), .20, c)
        for s in [-1, 1]:
            thread(b, quad((-77, 23*s), (28, 47*s), (90, 0)), 7, GOLD)
        gilt(b, 45, 0, 0, 95, MINT, .98, .34)
    elif material == "stone":
        for j in range(5):
            a = z+j*TAU/5
            rock(b, -11+18*cos(a), sin(a)*40, a, 26-6*cos(a), c)
        rock(b, 40, 0, z+sin(z)*.23, 79, c)
        thread(b, [(-60,13), (16,7), (36,-9), (48,-4), (84,-14)], 5, GOLD)
    else:  # silk
        for j in range(3):
            points = [(-109+188*u, sin(z+u*8+j*TAU/3)*31*sin(pi*u)**.58)
                      for u in (i/54 for i in range(55))]
            thread(b, points, (15, 8, 18)[j], GOLD if j==1 else c, .97)
        for d in [-1, 1]:
            thread(b, arc(46, 0, 30, 12, 0, TAU, (.68+.17*sin(z))*d), 8, c)
        gilt(b, 65, 0, 0, 52, GOLD, 1., .31)
    for i in range(10):
        u = (i*.3819+t) % 1
        x = 54 - u*154
        y = (i%2*2-1)*(9+34*u+9*sin(i*4.8+z))
        gilt(b, x, y, sin(i+z)*.38, 8+8*u, c if i%3 else GOLD, sin(u*pi), .34)
    return cell(b)


def impact(material, t):
    b, c = Brush(128), PAINTS[material]
    q, a = 1-(1-t)**3, 1-ease((t-.36)/.64)
    r = 49+33*q
    # Forward pieces fly further than backscatter. Keep the top of the
    # frame quiet for the timing grade and composure popups.
    for i in range(8):
        h = i*TAU/8+.2+.22*sin(i*4.37)
        dist = r*(.86+.18*cos(h))
        x, y = dist*cos(h), dist*.82*sin(h)+10*t*t
        if material=="metal":
            da = .35*(1-q)
            length = (69 if i%2 else 45)*(1-.82*t)
            gilt(b, x, y, h+da, length, c, a, .25)
            gilt(b, x+sin(h)*9, y-cos(h)*9, h+da, length*.67, GOLD, a*.88, .11)
        elif material=="wood":
            leaf(b, x, y, h+.84+1.7*t, 37-12*q, c, a)
            if i%2:
                thread(b, arc(0, 0, r, r*.73, h-.77, h+.29, .3*t), 7, c, a)
        elif material=="fire":
            path = [(cos(h+u*.88)*(29+u*r), sin(h+u*.88)*(30+u*.75*r)-15*t*u)
                    for u in (j/26 for j in range(27))]
            thread(b, path, 24-17*t, c, a)
            thread(b, path[5:21], 10-8*t, (c[1], c[2], PAPER), a)
        elif material=="water":
            h += t*1.9
            path = arc(0, 3, r, r*.81, h-.65, h+.66)
            thread(b, path, 13-6*t, c, a)
            if i%2:
                thread(b, arc(r*cos(h), r*.81*sin(h), 21-8*t, 15-6*t,
                              -.94, 3.8, h), 10, c, a)
        elif material=="earth":
            outer = 57+q*(41+9*sin(i*2.6))
            fold(b, 0, 6, h+.23*t, 31+32*q, outer, .31*(1-.63*t), c, a)
            gilt(b, x, y, h+.21, 28*(1-t), MINT, a, .34)
        elif material=="stone":
            rock(b, x, y, h+1.1*t, (27+10*(i%2))*(1-.52*t), c, a)
            line = [(u*cos(h+d),v*sin(h+d)) for u,v,d in (
                (38, 33, .45), (61, 48, .27), (69, 57, .42), (86, 76, .24))]
            thread(b, line, 4.4, c, a*.83)
        elif i%2:
            line = [(cos(h+u*2.45+t)*rr, sin(h+u*2.45+t)*rr*.78)
                    for u in (j/45 for j in range(46)) for rr in [r+22*sin(6*u+t*2)]]
            thread(b, line, 18-10*t, c, a)
            thread(b, [(x+5,y) for x,y in line[3:30]], 4, GOLD, a)
    for i in range(18):
        h = i*2.40
        u = clamp((t-.039*(i%6))*1.32)
        x = cos(h)*(48+u*(48+14*sin(i)))+u*6
        y = sin(h)*(41+u*36)+31*u*u
        op = a*(1-ease((u-.64)/.36))
        if i%3:
            gilt(b, x, y, h, 19*(1-u)+3, GOLD if i%2 else c, op, .28)
        else:
            star(b, x, y, 20*(1-u)+5, op)
    return cell(b, 32)


def gesture(name, t):
    b = Brush(112)
    q = 1-(1-t)**2
    a = (1-ease((t-.55)/.45)) * (.64+.36*ease(t/.15))
    r = 53+42*q
    if name in ("entrance", "draw"):
        if name=="draw":
            r = 101-49*ease(t)
        for i in range(6):
            h = i*TAU/6+q*1.88
            p = arc(0, 1, r, r*.89, h-.87, h+.08)
            thread(b, p, 7+4*sin(h+t*6), GOLD, a)
            if name=="entrance":
                fold(b, 0, 0, h-.19, r*.67, r, .21, GOLD, a*.79)
            else:
                gilt(b, *p[-1], h, 33-15*q, GOLD, a)
            star(b, *p[-1], 15, a)
    elif name=="guard":
        for i in range(5):
            h = (i-2)*.42
            fold(b, 0, 0, h, 48+10*q, 86+19*q, .185, PAINTS["water"], a)
            pts = arc(0, 0, r, r, h-.21, h+.21)
            thread(b, pts, 6, MINT, a)
        thread(b, arc(0, 0, 56+49*q, 52+46*q, -1.29, 1.28), 6, GOLD, a)
    elif name=="stun":
        for i in range(3):
            h = TAU*(i/3+t)
            pts = arc(0, -56, 75, 21, h-.96, h+.09, -.12)
            thread(b, pts, 9, GOLD, a)
            star(b, *pts[-1], 26+5*sin(h), a)
    elif name=="heal":
        for i in range(7):
            h = pi/2+(i-3)*(.34+.32*q)
            leaf(b, 68*cos(h), 62*sin(h)-22*q, h+.47, 52-12*t, MINT, a)
            x, y = 76*cos(h+.23), 76*sin(h+.23)-29*q
            star(b, x, y, 18, a, MINT[2])
        thread(b, arc(0, 13-36*q, 88, 57, -.09, pi+.09), 9, MINT, a)
    elif name=="wit":
        for i in range(11):
            h = -pi/2+(i-5)*(.08+.22*q)
            fold(b, 0, 6, h, 45, 93+8*sin(i*1.57), .144,
                 PAINTS["silk"] if i%2 else GOLD, a)
            star(b, *polar(105, h), 13, a*.93)
    elif name=="poise":
        for d in [-1, 1]:
            h = (0 if d==1 else pi)+d*.45*q
            x, y = d*q*24, 36*t*t
            thread(b, arc(x, y, 66, 68, h-1.23, h+1.27), 18, PAINTS["fire"], a)
            for j in [-1, 1]:
                gilt(b, x+d*(31+13*q), y+j*51, h+j*.9, 32, GOLD, a)
    elif name=="timing":
        for i in range(12):
            h = i*TAU/12+.05-.9*q
            x, y = polar(65+13*sin(i*9)*q, h)
            gilt(b, x, y+34*t*t, h+t*(i%4), 28 if i%3==0 else 14, PAINTS["stone"], a, .55)
        for j in [-1,1]:
            thread(b, arc(0, 3, 90, 90, j-.57-t, j+.57-t), 6, GOLD, a)
    elif name=="miss":
        for i in range(5):
            y = (i-2)*11
            path = quad((-100, y*.32), (0, y*1.7-24), (107, y*.66+27))
            thread(b, path[int(22*t):int(15+26*q)], 7 if i%2 else 3, PAINTS["metal"], a*.84)
    elif name=="fall":
        for i in range(12):
            x = (i%2*2-1) * (24+q*(41+38*sin(i*2.31)**2))
            y = 24-(42+49*sin(i)**2)*4*t*(1-t)
            rock(b, x, y, i+3*t, 22-14*t, GOLD if i%3==0 else PAINTS["stone"], a)
        thread(b, arc(0, 25, 43+68*q, 13+23*q, 0, TAU), 9, GOLD, a)
    elif name=="word":
        for i in range(16):
            h = i*TAU/16+.27*q
            fold(b, 0, 0, h, 49+25*q, 92+20*q, .16*(1-.68*q), GOLD, a*.85)
            star(b, *polar(106, h), 17 if i%2 else 9, a)
    else:  # drain
        for j in range(3):
            h = j*TAU/3+t*TAU
            thread(b, arc(22, 0, 41, 29, h-2, h+.28), 14, MINT)
            pts = [(u*133-109, sin(u*5+h)*(1-u*.62)*28) for u in (i/29 for i in range(30))]
            thread(b, pts, 9, MINT)
        star(b, 24, 0, 46, .98, MINT[2])
    return cell(b, 0 if name in ("drain", "fall", "miss") else 35)


def paint(name):
    if name=="stage":
        n, size = 12, 112
        cells = [gesture(g, i/(12 if g=="drain" else 11)) for g in GESTURES for i in range(12)]
    else:
        n, size = 5, 128
        cells = [flight(name, i/10) for i in range(10)] + [impact(name, i/14) for i in range(15)]
    sheet = Image.new("RGBA", (size*n, size*n))
    for i, im in enumerate(cells):
        sheet.paste(im, (i%n*size, i//n*size))
    return sheet


if __name__=="__main__":
    for name in sys.argv[1:] or [*PAINTS, "stage"]:
        path = DEST / ("duel_move_" + name + ".png")
        paint(name).save(path, compress_level=9)
        print(name, path.stat().st_size)
