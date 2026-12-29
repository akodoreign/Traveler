"""Eight moving spear designs for nine hired Support commands.

Run python -X utf8 -E tools/pike_effects.py to bake only these WebP/PTD pairs.
The original gesture, travel and contact clocks animate the resulting quads.
The shaft points left in texture space. The game aims it at the recipient.
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from caller_effects import DEST, GOLD, JADE, SILK
from ink_effects import Brush, PAPER, arc, ease, flipbook, quad
from kami_effects import pressure, star
from mask_effects import gilt, leaf, thread
from pressure_effects import debris, ripple
from reach_effects import spike
from recovery_effects import bead, open_center, trail
from wild_effects import droplet, facet, point

OCEAN = 0x152148, 0x1D79CD, 0xC8F9FF
SEAFOAM = 0x0A3E4B, 0x2ABCA3, 0xEDFFF1
BRASS = 0x492432, 0xD47A29, 0xFFF09F
RED = 0x561634, 0xD72E21, 0xFFBF59
OCHRE = 0x481B31, 0xB75121, 0xFFDE78
WINE = 0x3F1130, 0x9D3666, 0xFFBAA2
STEEL = 0x231B3B, 0x769AC3, 0xE7F8FF
PINE = 0x0C2443, 0x188267, 0x96F886
SNOW = 0x203665, 0xAFD7F3, 0xFFFEF2
SKY = 0x0E2A5A, 0x267ED6, 0xDAFFFF


def pennon(b, p, t, n, c, a, torn=False):
    """A painted strip of cloth, twisting at the free edge."""
    line, lower = [], []
    for i in range(25):
        u = i/24
        y = sin(u*6.7-t*7.3)*13*u
        h = (1-.66*u)*(19+3*cos(7*t+u*4))
        notch = (10 if i in (10, 16) else 0) if torn else 0
        line.append(p(n*u, y-h))
        lower.append(p(n*u, y+h-notch))
    end = p(.72*n, 3*sin(t*3))
    b.paint(line+[end]+lower[::-1], c[0], a)
    b.paint(line[1:-2]+[end]+lower[-4:0:-1], c[1], .98*a)
    b.stroke(line[2:-3], 6, c[2], a)
    b.stroke(lower[2:15], 4, c[0], a)
    if not torn:
        gilt(b, *p(n*.28, 0), .18-t, 25, GOLD, a, .72)


def plume(b, center, q, w, c, a):
    """Split vanes with an unbroken pale rachis."""
    p = point(*center, q)
    outer = [p(x*w,y*w) for x,y in [
        (-.5,0),(-.14,-.14),(.12,-.18),(.34,-.14),(.5,-.015),
        (.23,.115),(.04,.15),(.16,.042),(-.08,.141),(-.3,.094)]]
    facet(b, outer, c, a)
    b.stroke(quad(p(-w*.57,0), p(w*.04, -w*.05), p(w*.43,0)), .064*w, PAPER, a)


def lash(b, x, y, angle, r, c, a):
    """A cord wound around the blade socket."""
    p = point(x, y, angle)
    for j in (-1, 0, 1):
        thread(b, quad(p((j*.62-.16)*r,-r), p(j*.62*r,0), p((j*.62+.16)*r,r)), .72*r, c, a)


def boarding(b, t):
    # Spray rocks the two arms of the wake about a low rolling thrust.
    a = pressure(t, -.05, .12, .39, .86)
    v = ease(t/.53)
    for j in (-1, 1):
        x = j*(24+31*v)
        turn = .45*j-1.03*v
        line = arc(x, 11+10*j*v, 29, 37, 1.25, 5.48, turn)
        trail(b, line, t-.035*j, 26, OCEAN, 1, .44)
        trail(b, line[12:], t-.094, 12, SILK, 1, .41)
    spike(b, t, point(-3, 2, .4-.64*v), -2, 28, STEEL, 92)
    trail(b, quad((91,25),(4,81),(-83,-27)), t-.06, 14, RED, a, .35)
    debris(b, t, SILK, "splash", 13, -pi/2, 4.64, 19)


def rank(b, t):
    # A crisp thrust, then the pennons of the supporting rank unfurl.
    a = pressure(t, -.03, .16, .46, .83)
    v = ease(t/.61)
    for i in (-1, 1):
        x = (30+25*v)*i
        y = -41-11*v+7*i
        p = point(x, y, -.34*i+.25*v)
        thread(b, quad(p(0,103), p(0,44), p(0,-22)), 11, BRASS, a)
        pennon(b, p, t+.4*i, 38*i, RED, a)
        trail(b, quad((x+32*i,31), (x,-9), (x-32*i, 33)), t-.09, 12, GOLD, a, .34)
    spike(b, t, point(0,4,-.08), 0, 34, BRASS, 101)
    for i in (-1,1):
        trail(b, quad((96,19*i), (17,30*i), (-83,19*i)), t-.06*i, 9, STEEL, a, .3)
    debris(b,t,GOLD,"flake",8,pi,2.63,18)


def stray(b, t):
    # Two torn streamers slip from a weathered point and take opposite paths.
    a = pressure(t, -.04, .1, .42, .86)
    v = ease(t/.54)
    for i in (-1, 1):
        q = i*(.33+.44*v+1.53*t)
        x, y = i*(18+31*v), i*(23+5*v)+33*t*t
        p = point(x, y, q)
        pennon(b, p, t*1.46+i*.17, 51, WINE, a, True)
        trail(b, quad((i*98, -18), p(-12, -71), p(0,0)), t, 10, OCHRE, a, .39)
    spike(b, t, point(0, -5, -.29), 3, 27, STEEL, 95)
    debris(b, t, OCHRE, "wood", 12, 3.26, 4.4, 28)


def matsu(b, t):
    # A Matsu red-and-gold mane chases the head in a staggered fan.
    a = pressure(t, -.04, .14, .36, .81)
    v = ease(t/.42)
    for i in (-1, 1):
        for j in range(4):
            path = quad((94-14*j, i*(8+19*j)), (19, i*(10+27*j)), (-63-9*j, i*(3+10*j)))
            trail(b, path, t-.032*j, 19-2*j, RED if j%2 else GOLD, a, .29)
        p = point((14+40*v)*i, 3, -.33)
        for j in (-1, 1):
            gilt(b, *p(i*7,33*j), .13*j-.24, a*48, OCHRE, a, .36)
    spike(b, t, point(-4, 0, -.15), 0, 28, GOLD, 97)
    debris(b,t,GOLD,"flake",9,-2.91,2.19,17)


def diver(b, t):
    # The harpoon bites, the braided line reels in and the bubbles rise.
    a = pressure(t, -.045, .12, .44, .89)
    v = ease(t/.46)
    spike(b, t, point(-4, -2, .28), 0, 28, SEAFOAM, 91)
    for i in (0, 1):
        path = arc(0, 7, 88-12*i, 32+14*i, -1.24+i*pi, 2.23+i*pi, .22-1.35*v)
        trail(b, path, t-.02*i, 16, SEAFOAM, 1, .4)
        trail(b, path[9:], t-.095, 7, BRASS, 1, .4)
    ripple(b, t, SILK, 37, -.05, 87, 10)
    for j in range(9):
        x = (-1 if j%2 else 1)*(38+7*(j%5)+14*sin(7*t+j))
        y = 28-(47+(15*j)%56)*ease(t/.89)
        r = (9-j*.47)*a
        b.stroke(arc(x,y,r,r,0,tau), max(3, r*.65), OCEAN[0], a, .10)
        b.stroke(arc(x,y,r,r,.08,5.93), max(2,r*.35), SILK[2], a)
    debris(b, t, SEAFOAM, "splash", 8, -1.67, 3.58, 18)


def pinion(b, t):
    # Two folded white wings unfold around a Crane soldier's central point.
    a = pressure(t, -.05, .12, .39, .84)
    v = ease(t/.56)
    for j in (-1, 1):
        for i in range(3):
            q = (-.38-.36*i)*v+.16
            x = j*(25+35*v+7*i)
            y = 16-(12+23*i)*v+6*j
            plume(b, (x, y), q if j==1 else pi-q, a*(57-5*i), SNOW if i!=1 else SKY, a)
        trail(b, quad((j*92,-45), (j*68,79), (8,41)), t-.048, 12, SKY, a, .32)
    spike(b, t, point(-3,3,.04), 0, 21, STEEL, 93)
    debris(b, t, SNOW, "flake", 7, 3.48, 4.6, 25)


def picket(b, t):
    # A pair of bound bamboo stakes part. One thrust passes through the gap.
    a = pressure(t, -.04, .11, .44, .85)
    v = ease(t/.37)
    for j in (-1, 1):
        x, y = j*(16+40*v), 4+6*j
        q = j*(.49-.28*v)
        p = point(x, y, q)
        facet(b, [p(0,-76),p(11,-49),p(11,43),p(-11,55),p(-11,-48)], PINE, a)
        b.stroke(quad(p(-6,-43),p(-6,-8),p(-6,30)), 4, SILK[2], a)
        lash(b, *p(0,16), pi/2+q, 15, BRASS, a)
        for i in (-1,1):
            leaf(b, *p(i*19,-29+8*i), q+i*1.1, (35-10*t)*a, JADE, a)
    spike(b, t, point(-2,0,.19), 0, 24, JADE, 95)
    debris(b,t,BRASS,"wood",7,3.7,2.88,22)


def sergeant(b, t):
    # The sergeant's cords fly forward, pull tight, then spin off the shaft.
    a = pressure(t, -.04, .12, .43, .86)
    v = ease(t/.54)
    for j in (-1, 1):
        q = j*pi*.5-.42+1.49*v
        path = arc(0, 0, 82, 56, q-.4, q+2.4, .33*t)
        trail(b, path, t, 24, PINE, a, .3)
        x,y = trail(b, path[8:], t-.065, 13, GOLD, a, .36)
        gilt(b, x, y, 1.2+q, 33*a, GOLD, a, .55)
        for i in range(2):
            path = quad((94,40*j-i*11), (25,j*(55-16*i)), (-70,j*8))
            trail(b, path, t-.06*i, 13-3*i, JADE if i else RED, a, .37)
    spike(b, t, point(0,6,.12), 0, 34, GOLD, 101)
    debris(b,t,BRASS,"flake",8,pi,3.71,19)


# Contact, blade, wrapping, contact lifetime, impact width, flight width.
CONTACTS = {
    "boarding": (boarding, STEEL, OCEAN, 432, 3.11, 2.15),
    "rank": (rank, GOLD, RED, 402, 3.07, 2.04),
    "stray": (stray, STEEL, WINE, 422, 2.98, 2.02),
    "matsu": (matsu, GOLD, RED, 394, 2.98, 2.13),
    "diver": (diver, SEAFOAM, SILK, 461, 3.10, 2.20),
    "pinion": (pinion, SNOW, SKY, 421, 3.07, 2.06),
    "picket": (picket, JADE, PINE, 427, 2.95, 2.10),
    "sergeant": (sergeant, GOLD, PINE, 452, 3.18, 2.24),
}


def spearhead(b, name, p, metal, a):
    # Cut the same point into a distinct head and collar at both scales.
    if name == "boarding":
        profile = [(-102,0),(-47,-14),(-33,-32),(-36,-4),(-27,1),
                   (-35,12),(-24,32),(-53,16)]
    elif name == "diver":
        profile = [(-106,0),(-41,-26),(-56,-8),(-20,-11),(-36,0),
                   (-20,11),(-56,8),(-41,26)]
    elif name == "rank":
        profile = [(-103,0),(-36,-16),(-23,0),(-36,16)]
    elif name == "stray":
        profile = [(-99,5),(-68,-11),(-30,-14),(-19,1),(-34,13),(-54,9),(-61,14)]
    elif name == "matsu":
        profile = [(-106,0),(-28,-24),(-43,-8),(-22,0),(-43,8),(-28,24)]
    elif name == "pinion":
        profile = [(-107,0),(-67,-13),(-39,-14),(-19,0),(-39,14),(-67,13)]
    elif name == "picket":
        profile = [(-107,0),(-66,-11),(-50,-23),(-29,0),(-50,23),(-66,11)]
    else:
        profile = [(-106,0),(-45,-11),(-55,-28),(-22,-16),(-18,0),
                   (-22,16),(-55,28),(-45,11)]
    facet(b, [p(x,y) for x,y in profile], metal, a)
    b.stroke(quad(p(-94,0),p(-64,1),p(-30,0)), 10, metal[0], .87*a)
    b.stroke(quad(p(-99,-1),p(-70,-2),p(-26,0)), 4, PAPER, a)
    lash(b, *p(-19,0), 0, 13, GOLD if metal!=GOLD else STEEL, a)


def binding(b, name, p, t, color, a):
    wave = 6.1*t
    if name in ("rank", "stray"):
        pennon(b, lambda x,y: p(x-19,y-11+sin(wave)*x*.19), t, 84, color, a, name=="stray")
    elif name == "boarding":
        for i in (-1, 1):
            u = sin(wave+i)
            line = quad(p(-24,8*i),p(23,(54+13*u)*i),p(97,16*i+10*u))
            thread(b, line, 14, OCEAN, a)
            thread(b, line[8:], 6, SILK, a)
            droplet(b, *p(51, (39+8*u)*i), 7, .31*i, SILK, a)
    elif name == "diver":
        line = [p(x, 6+(.35*x+7)*sin(x*.073-wave)) for x in range(-13,98,3)]
        thread(b, line, 12, BRASS, a)
        for i in range(4):
            q = wave+2.33*i
            bead(b,*p(15+21*i, (26+5*i)*sin(q)), 9-1.2*i, SILK, a)
    elif name == "matsu":
        for j in (-2,-1,1,2):
            line = quad(p(-24,6*j),p(9,(25+8*sin(wave))*j),p(83-7*abs(j),9*j+14*cos(wave+j)))
            thread(b, line, 16 if abs(j)==1 else 10, GOLD if abs(j)==1 else RED, a)
    elif name == "pinion":
        for i in (-1, 1):
            for j in range(2):
                q = i*(.32+.17*j+.15*sin(wave))
                plume(b, p(12+12*j,i*(14+17*j)), q, 58+9*j, SKY if j==0 else SNOW, a)
    elif name == "picket":
        for i in (-1,1):
            stem = quad(p(-24,0),p(-8,38*i),p(60,(24+5*sin(wave))*i))
            thread(b, stem, 8, GOLD, a)
            for j in (0,1):
                leaf(b, *stem[9+20*j], i*(.57+.21*cos(wave+j)), 39-4*j, JADE, a)
    elif name == "sergeant":
        for j in (-1,1):
            q = wave+.33*j
            line = [p(-17+2.78*i, j*(6+.79*i)*cos(q+.19*i)) for i in range(38)]
            thread(b, line, 16, RED if j==1 else JADE, a)
            gilt(b,*line[-1], .27*sin(q), 26, GOLD, a, .46)


def flight(b, name, t, c, wrap):
    p = point(0, 0, .015*sin(5*t))
    # The shaft is rigid. Only rope, feathers and the moving wake lag behind.
    for j in (-1,1):
        line = quad((-32,7*j),(8,27*j),(105,j*(14+7*sin(7*t))))
        thread(b, line, 6, wrap, .45)
    thread(b, quad(p(-45,0),p(29,0),p(107,0)), 15, BRASS, 1)
    b.stroke(quad(p(-20,-3),p(19,-3),p(99,-3)), 3, GOLD[2])
    binding(b, name, p, t, wrap, 1)
    spearhead(b, name, p, c, 1)
    star(b, -46-38*ease(t/.68), .4, 10, c[2], pressure(t,.02,.16,.32,.58), -.3+t)


def signal(b, name, t, c, wrap):
    a = pressure(t, -.15, .21, .83, 1.26)
    v = ease(t/.49)
    q = .86-.64*v
    p = point(2,0,q)
    binding(b, name, p, t, wrap, a)
    spearhead(b, name, p, c, a)
    tail = arc(0, 0, 63, 67, -.91, 1.33+1.11*v, -.33+sin(t*6)*.29)
    thread(b, tail, 18, wrap, a)
    star(b,*tail[-1], 14, c[2], a, q+t)


def paint(key, t, size):
    name, _, mode = key.partition("_")
    hit, c, wrap = CONTACTS[name][:3]
    b = Brush(size)
    if mode == "flight":
        flight(b, name, t, c, wrap)
    elif mode == "hand":
        signal(b, name, t, c, wrap)
    elif t < .95:
        hit(b, t)
        # A narrow reflection crosses the torso, with the strong forms outside it.
        mask = open_center(b.sheet.width).point(lambda x: max(0, x-(255-x)*.22))
        b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), mask))
    return b.finish()


def specs():
    for name, (_, _, _, ms, width, size) in CONTACTS.items():
        yield name, ms, width, 14, 120, False
        yield name+"_hand", 763, 1.42, 12, 80, True
        yield name+"_flight", 530, size, 11, 96, False


if __name__ == "__main__":
    only = set(sys.argv[1:])
    if only - {name for name, *_ in specs()}:
        raise SystemExit("Unknown effect name")
    for key, ms, width, n, size, hand in specs():
        if not only or key in only:
            flipbook(DEST, key, paint, ms, width, n, size, billboard=hand, generator="pike_effects")
