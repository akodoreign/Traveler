"""Animal attacks and the techniques that borrow their shapes.

    python -X utf8 -E tools/wild_effects.py [mandibles ...]

Paint only the moment of contact. The live creatures, pitch flight, result,
bonus strikes and any later condition icons remain on the engine's clocks.
"""
from math import cos, pi, sin, tau
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import crystal, pressure, star
from kata_effects import spray, sweep
from mask_effects import gilt, leaf, rock, thread
from recovery_effects import bead, open_center, trail
from ring_effects import plume

DEST = EFX / "wild"
AMBER = 0x45122A, 0xF79219, 0xFFFCA2
RESIN = 0x210C26, 0x952B1A, 0xFFBD58
RUBY = 0x370B35, 0xE91B38, 0xFFA767
SEA = 0x131946, 0x008AA5, 0xBAFEFA
IVORY = 0x321C39, 0xD0AF83, 0xFFFBD8
JADE = 0x111837, 0x128260, 0xBDFF9F
STRAW = 0x303315, 0xAE882B, 0xFFFCBE
MOSS = 0x1F1128, 0x5C7334, 0xF2FF94
STEEL = 0x11142C, 0x455384, 0xB2EBFF
WING = 0x1D0E26, 0x48356B, 0xE4BAFF
ICE = 0x19113B, 0x478FED, 0xCFFEFF
SILK = 0x181834, 0x9A99C8, 0xFFF8FF
ORCHID = 0x300D40, 0xA82E92, 0xFFD0E3
EARTH = 0x2D1026, 0xB65523, 0xFFC892


def point(x, y, turn):
    co, si = cos(turn), sin(turn)
    return lambda u, v: (x+u*co-v*si, y+u*si+v*co)


def facet(b, path, c, a):
    """A hard outer rim and a bevel, readable next to dark armor."""
    x = sum(p[0] for p in path)/len(path)
    y = sum(p[1] for p in path)/len(path)
    for k, ink in ((1.12, INK), (1., c[0]), (.89, c[1])):
        b.paint([(x+k*(u-x), y+k*(v-y)) for u, v in path], ink, a)
    b.paint([path[0], path[1], (x, y), path[-1]], c[2], a)


def droplet(b, x, y, r, tilt, c, a):
    p = point(x, y, tilt)
    facet(b, [p(-r, 0), p(-.3*r, -r), p(2.1*r, 0), p(.2*r, .92*r)], c, a)
    bead(b, x, y, r*.93, c, a)


def snap(b, name, t):
    """Different hinges for forked stag mandibles and a single crab claw."""
    stag = name == "mandibles"
    c = RESIN if stag else RUBY
    light = AMBER if stag else SEA
    close, pull = ease((t+.06)/.34), ease((t-.34)/.58)
    a = pressure(t, -.065, .12, .41, .90)
    for s in (-1, 1):
        if stag:
            # The long outside tooth closes first. Smaller tines follow it.
            x = s*(81-36*close+18*pull)
            y = 10+21*pull
            def p(u, v):
                return x+s*u, y+v
            path = [(5, -79), (26, -36), (24, -3), (12, 21), (-8, 43),
                    (-28, 48), (-4, 16), (8, -27)]
            facet(b, [p(*uv) for uv in path], c, a)
            b.stroke(quad(p(5, -77), p(42, -6), p(-26, 46)), 7, c[2], a)
            for j in range(3):
                v = -37+j*22
                tip = (3-j*3, v-4)
                facet(b, [p(15, v+12), p(-19-j*4, v+2), p(*tip), p(18, v-5)], c, a)
            trail(b, quad(p(-8, -61), p(-20, 18), p(-29, 51)), t, 7, AMBER)
            # Stretch the resin between the tines, then let it sag and part.
            run = ease((t-.23)/.4)
            tip = p(-22, 17)
            line = quad(tip, (s*9, 14+52*run), (s*21*run, 20+61*run))
            thread(b, line, 8, AMBER, pressure(t, .09, .22, .48, .73))
            for j in range(3):
                u = t-.057*j
                fall = ease((u-.33)/.57)
                xx, yy = p(9-j*13+fall*6, 17+j*5)
                end = (xx+s*7*fall, yy+42*fall)
                thread(b, quad((xx, yy), (xx+s*4, yy+12), end), 5+j, AMBER, a)
                bead(b, *end, 4+j, AMBER, pressure(u, .11, .29, .64, .82))
        else:
            x = 40+23*pull
            y = s*(54-28*close+13*pull)
            def p(u, v):
                return x+u, y+s*v
            facet(b, [p(6, 24), p(-39, 21), p(-71, -5), p(-33, 2),
                      p(7, -12), p(44, -16), p(46, 13)], c, a)
            for i in range(3):
                u = -36+i*19
                facet(b, [p(u, 4), p(u+7, -14), p(u+18, 0)], IVORY, a)
            thread(b, quad(p(-62, -2), p(0, 38), p(43, 7)), 8, c, a)
            trail(b, arc(9, 3, 89, 78, s*.16, s*2.69), t, 12, SEA)
        for j in range(4):
            u = (t-.13-.034*j)/.65
            if 0 < u < 1:
                dx = s*(24+j*6+(37+j*4)*ease(u))
                dy = -9-51*u+(2*j-2)*17*u+39*u*u
                droplet(b, dx, dy, 5+j*.5, s*j+u*8, light, sin(pi*u))
    star(b, -11, 11, 16, light[2], pressure(t, .08, .21, .28, .45), 1.7*t)


def shell(b, name, t):
    """The beetle's iridescent back rides the leading edge of the blow."""
    a = pressure(t, -.1, .08, .32, .77)
    u = ease((t+.06)/.39)
    x = 59-36*u+44*ease((t-.33)/.55)
    for i in (-1, 0, 1):
        angle = i*.66+.32*t
        p = point(x+15*abs(i), 36*i, -angle)
        facet(b, [p(-14, -21), p(11, -21), p(21, 4), p(8, 19),
                  p(-13, 16), p(-26, -4)], STEEL, a)
        for j in (-1, 1):
            thread(b, quad(p(-12, 7*j), p(4, 17*j), p(16, 7*j)), 6, SEA, a)
        bead(b, *p(-3, -1), 6, AMBER, a)
        thread(b, quad(p(-19, -12), p(-34, 8), p(0, 22)), 7, SEA, a)
        if i:
            trail(b, quad((x-36, i*26), (-56, i*53), (-70, i*88)), t, 9, SEA)
    for j in range(3):
        sweep(b, arc(x+20-j*14, 5, 53+j*11, 74+j*5, 2.08, 4.25), t-j*.06,
              AMBER if j == 0 else STEEL, 13-3*j, .95)
    spray(b, t, SEA, 3.18, 9, 1.98)


def sting(b, name, t):
    """A tattoo repeats on its own hit clock. The hornet has a jointed tail."""
    hornet = name == "sting"
    c = AMBER if hornet else RUBY
    a = pressure(t, -.13, .07, .38, .78)
    pull = ease(t/.29)
    p = point(49-45*pull+15*ease((t-.29)/.63), 0, -.43 if hornet else .28)
    for s in (-1, 1):
        sweep(b, quad((82, s*22), (18, s*86), (-91, s*11)), t-.04*(s+1),
              c if s == 1 else IVORY, 14)
        for i in range(2 if hornet else 1):
            trail(b, quad(p(19, s*3), p(45-i*21, s*67), p(-23-i*16, s*29)),
                  t-.03*i, 10-3*i, IVORY if i else c)
    facet(b, [p(-67, 0), p(11, -16), p(32, 0), p(0, 15)], IVORY, a)
    thread(b, quad(p(-67, 0), p(-26, 4), p(12, 0)), 7, c, a)
    if hornet:
        for j in range(3):
            x, y = p(15+14*j, -j*j*1.5)
            bead(b, x, y, 11+3*j, c if j%2 == 0 else STEEL, a)
        for j in range(4):
            dx, dy = polar(22+49*ease(t), 2.21+.52*j)
            droplet(b, -16+dx, 4+dy, 5, 6*t+j, ORCHID, pressure(t, .15, .25, .53, .85))
    else:
        for x in (10, 25, 40):
            thread(b, quad(p(x+18, -20), p(x-8, 0), p(x+18, 20)), 12, RUBY, a)
    spray(b, t, c, pi, 7, 1.26)
    star(b, *p(-32, 0), 15, c[2], a, .2+2*t)


def burrow(b, name, t):
    """Pale segmented bodies dive towards a point, then scatter as flecks."""
    for j in range(4):
        for i in range(5):
            u = t-.034*i-.025*j
            theta = j*tau/4+.9*ease(u/.58)+1.2*u
            a = pressure(u, -.05, .14, .32, .61)
            x, y = polar(94-68*ease(u/.49), theta)
            bead(b, x, y, 9-i*.85, IVORY if i else RESIN, a)
        x, y = polar(89, j*tau/4+1.25-1.03*t)
        trail(b, quad((x, y), (y, -x), (x*.3, y*.3)), t-.02*j, 11, ORCHID)
    spray(b, t, IVORY, -1.69, 8, 5.47)

def coil(b, name, t):
    """Scale ridges pass across the far curve before the band contracts."""
    silk = name == "cocoon"
    orochi = name == "orochi"
    color = SILK if silk else JADE if orochi else MOSS
    count = 5 if silk else 2
    for band in range(count):
        u = t-.032*band
        close = ease(u/.35)
        lift = ease((u-.37)/.5)
        a = pressure(u, -.07, .12, .44, .82)
        tilt = (-.21 if band % 2 else .21) + .27*lift
        y = 25-48*band/(count-1)-18*lift
        rx = 84-28*close+20*lift-(4*abs(band-2) if silk else 0)
        ry = (36 if silk else 30)+12*(1-close)
        turn = 1.8*u+band*.43
        line = arc(0, y, rx, ry, turn, turn+5.5, tilt, n=88)
        if silk:
            trail(b, line, u, 8 if band%2 else 6, color, 1, .36, .44)
            thread(b, [(x, v+4) for x, v in line], 2.5, STEEL, a)
            if band >= 3:
                s = -1 if band == 3 else 1
                trail(b, quad((s*38, 47), (s*108, -8), (s*42, -92)),
                      u, 10, SILK, .97, .43, .37)
        else:
            trail(b, line, u, 28 if orochi else 21, color, 1, .28, .41)
            for j in range(14):
                theta = turn+.34*j+.15
                p = point(0, y, tilt)
                x, v = p(rx*cos(theta), ry*sin(theta))
                bright = JADE if orochi else IVORY if j%3 == 0 else MOSS
                gilt(b, x, v, theta+tilt+.2, 19 if orochi else 14, bright, a, .47)
            if orochi:
                for s in (-1, 1):
                    x, v = s*rx, y+s*18
                    facet(b, [(x, v+5), (x+s*13, v), (x+s*19, v-24),
                              (x+s*4, v-10)], AMBER, a)
    if silk:
        for i in range(6):
            x, y = polar(47+44*ease(t), i*1.04+.31*t)
            thread(b, quad((x-9, y+9), (x-7, y-17), (x+12, y-11)),
                   4, SILK, pressure(t, .17, .27, .55, .8))
    else:
        spray(b, t, color, .74, 10, 3.02)


def roll(b, name, t):
    """The river Wani twists a crescent of teeth into the spray."""
    a = pressure(t, -.08, .14, .49, .86)
    u = ease(t/.82)
    for s in (-1, 1):
        turn = -.74+u*3.71+(pi if s > 0 else 0)
        r = 79-21*ease(t/.28)+15*ease((t-.43)/.5)
        trail(b, arc(0, 0, r+17, r+17, turn-1.42, turn+.94), t, 18, SEA, 1, .28, .43)
        arc2 = arc(0, 0, r, r, turn-.91, turn+.94)
        thread(b, arc2, 13, JADE, a)
        for i in range(5):
            x, y = arc2[6+9*i]
            p = point(x, y, turn-.69+.33*i)
            facet(b, [p(1, 9), p(-19-6*(i%2), -5), p(3, -10)], IVORY, a)
        for j in range(4):
            x, y = polar(95+5*sin(2*j+t*6), turn-.64*j)
            droplet(b, x, y, 5+j*.49, turn+pi/2-.62*j, SEA, a)


def flurry(b, name, t):
    """A fast peck, a fan of crow feathers, or the ice inside a falling wing."""
    ice = name == "bat"
    peck = name == "peck"
    c = STEEL if peck else SEA
    a = pressure(t, -.05, .12, .45, .86)
    if peck:
        sweep(b, quad((87, -8), (1, -87), (-84, -23)), t, AMBER, 14)
        sweep(b, quad((76, 13), (4, 50), (-91, 4)), t-.06, IVORY, 10)
        star(b, -45, -38, 19, AMBER[2], a, t*.7)
        p = point(46-23*ease(t/.23)+40*ease((t-.39)/.42), -12, -.27)
        facet(b, [p(-35, 5), p(9, -18), p(33, -13), p(19, -2)], AMBER, a)
        facet(b, [p(-34, 8), p(28, 15-12*ease(t/.23)), p(15, 13)], IVORY, a)
        star(b, -9, 4, 16, PAPER, a, .53)
        spray(b, t, IVORY, 3.2, 6, 1.16)
    elif ice:
        for s in (-1, 1):
            y = -80+42*ease(t/.25)-21*ease((t-.36)/.48)
            facet(b, [(s*34, y), (s*70, y-16), (s*91, y+34), (s*68, y+22),
                      (s*61, y+47), (s*45, y+36), (s*30, y+53)], WING, a)
            for i in range(3):
                u = ease((t-.045*i)/.64)
                x = s*(34+20*i+15*u)
                crystal(b, x, -61+113*u, pi-.39*s, 32+12*(i%2), 8, (INK, *ICE), a)
            trail(b, quad((s*23, -87), (s*81, 22), (s*46, 85)), t, 10, ICE)
    else:
        sweep(b, quad((52, -92), (-54, -62), (-83, 37)), t, AMBER, 14)
        sweep(b, quad((86, -81), (19, 11), (-96, 64)), t-.12, IVORY, 15)
        sweep(b, quad((90, -72), (27, 33), (-56, 85)), t-.16, ICE, 8)
    if not ice:
        for j in range(5 if peck else 9):
            u = t-.024*(j%4)
            angle = (1.51+2.86*j/4 if peck else tau*j/9)-.72*u
            x, y = polar(38+(36+6*sin(2*j))*ease(u/.68), angle)
            plume(b, x, y, angle+1.63*u, 42 if peck else 47, c if j%3 else ICE,
                  pressure(u, -.06, .18, .44, .82))


def predator(b, name, t):
    wolf = name == "wolf"
    if wolf:
        for s in (-1, 1):
            u = t-.03*(s+1)
            dy = s*(77-27*ease(u/.3)+19*ease((u-.36)/.51))
            trail(b, quad((-77, dy), (-6, dy+s*26), (63, dy-9)), u, 12, STEEL)
            for i in range(4):
                x = -50+28*i+8*s
                p = point(x, dy, .1)
                facet(b, [p(-10, -6*s), p(5, -s*(32 if i in (0, 3) else 21)),
                          p(12, s*4)], IVORY, pressure(u, -.04, .13, .43, .75))
        sweep(b, quad((102, -62), (12, -12), (-96, 44)), t-.09, RUBY, 16)
        spray(b, t, IVORY, 2.63)
    else:
        for j in range(12):
            u = t-.03*(j%4)
            s = -1 if j%2 else 1
            x = s*(19+9*(j%6)+18*ease(u/.56))
            y = 58-73*ease((u+.05)/.78)+26*cos(j*1.17)
            leaf(b, x, y, 1.6*s+2*u, 28+9*sin(j), STRAW, pressure(u, -.06, .12, .49, .78))
        for j in range(3):
            path = quad((47+j*23, -89+6*j), (23+j*11, -47), (-88+11*j, 43+j*22))
            sweep(b, path, t-.045*j, AMBER if j == 1 else EARTH, 16-j)
        spray(b, t, STRAW, 2.55, 9, 1.23)

def horn(b, name, t):
    """Rough ivory tusks rise from below. Armored horns sweep downward."""
    oni = name == "ravager"
    c = ORCHID if oni else IVORY
    a = pressure(t, -.08, .11, .39, .82)
    u, v = ease((t+.05)/.41), ease((t-.29)/.63)
    for s in (-1, 1):
        x = s*(61-21*u+21*v)
        y = (1 if oni else -1)*(-33+59*u-21*v)
        def p(lateral, height):
            return x+s*lateral, y+(1 if oni else -1)*height
        width = 1 if oni else .84
        tip = (19, 52)
        outer = quad(p(*tip), p(34, 0), p(6, -52))
        inner = quad(p(-21, -36), p(13*width, -7), p(*tip))
        b.paint(outer+inner, INK, a)
        b.stroke(quad(p(*tip), p(24, -10), p(-7, -45)), 26, c[1], a, .73)
        b.stroke(outer, 6, c[2], a)
        b.stroke(quad(p(*tip), p(12, 8), p(-3, -44)), 6, c[2], a)
        for j in range(3):
            yy = -39+j*10
            thread(b, quad(p(-16+j*5, yy), p(3, yy+5), p(19+j*3, yy-12)), 6,
                   AMBER if oni else EARTH, a)
        trail(b, quad(p(-4, -71), p(-56*s*.39, -16), p(-14, 69)), t, 9, c)
        for j in range(4):
            w = t-.036*j
            yy = 40-74*ease(w/.6)+64*w*w
            rock(b, s*(42+(33+j*6)*ease(w/.62)), yy+15*cos(7*j), j+7*w,
                 12+4*sin(2*j), STEEL if oni else EARTH, pressure(w, .04, .14, .39, .78))
    spray(b, t, AMBER if oni else STRAW, pi/2 if oni else -pi/2, 7, 1.36)


def hoof(b, name, t):
    red = name == "red"
    c = RUBY if red else SEA
    for j in range(2):
        u = t-j*.135
        a = pressure(u, -.03, .13, .39, .76)
        x = 57-j*85-19*ease(u/.41)
        y = -39+60*ease(u/.22)-10*j+28*ease((u-.31)/.54)
        tilt = -.35+.23*j+u*.36
        path = arc(x, y, 26, 36, -.58, pi+.58, tilt)
        thread(b, path, 18, c, a)
        for i in range(4):
            bead(b, *path[i*11+8], 3.9, AMBER if red else IVORY, a)
        for i in (-1, 1):
            trail(b, quad((x+i*18, y+15), (x+i*26, -36), (x+i*31, -91+j*21)),
                  u, 13, c if i > 0 else AMBER if red else STEEL)
        if u > .14:
            trail(b, arc(x*.42, 46-9*j, 73, 17, -.49, 4.85, -.06), u-.12, 9, c, .98)
        for i in range(7):
            w = u-.1-.03*(i%3)
            p = pressure(w, -.02, .15, .4, .71)
            x0 = x*.7+(i-3)*21*ease(w/.63)
            y0 = 35-(65+35*sin(i*2))*sin(w*pi)+53*w*w
            if red:
                gilt(b, x0, y0, 1.4+w*3, 17, RUBY if i%2 else AMBER, p, .46)
            else:
                bead(b, x0, y0, 6+2*cos(i), SEA, p)


def earth(b, name, t):
    """A fan of shale lifts, splits and falls back into an oval dust ring."""
    for i in range(3):
        u = t-.039*i
        trail(b, arc(0, 41-17*i, 99-9*i, 21, pi, 2.91*pi, .05), u, 13-i*3, STRAW, .94)
    for i in range(13):
        u = t-.037*(i%4)
        a = pressure(u, -.04, .09, .4, .8)
        x = (1 if i%2 else -1)*(27+(28+(23*i)%39)*ease(u/.69))
        y = 26-(49+(31*i)%74)*sin(pi*u)+76*u*u
        if -97 < y < 96:
            rock(b, x, y, i+7*u, 18+9*cos(i*5), EARTH if i%3 else IVORY, a)
    for s in (-1, 1):
        sweep(b, quad((0, 28), (55*s, 24), (87*s, -53)), t-.05, AMBER, 13)


# One normal-blend strip per contact. The double sting has a shorter decay.
CUES = {
    "mandibles": (snap, 459, 2.53),
    "pincer": (snap, 433, 2.46),
    "shell": (shell, 409, 2.56),
    "sting": (sting, 384, 2.41),
    "wasp": (sting, 273, 2.31),
    "grubs": (burrow, 425, 2.42),
    "python": (coil, 447, 2.57),
    "orochi": (coil, 527, 2.70),
    "cocoon": (coil, 471, 2.49),
    "roll": (roll, 445, 2.58),
    "peck": (flurry, 391, 2.12),
    "baffle": (flurry, 444, 2.48),
    "bat": (flurry, 475, 2.47),
    "wolf": (predator, 434, 2.50),
    "tiger": (predator, 420, 2.56),
    "tusks": (horn, 436, 2.55),
    "ravager": (horn, 447, 2.59),
    "rider": (hoof, 442, 2.54),
    "red": (hoof, 437, 2.53),
    "earth": (earth, 468, 2.72),
}


def specs():
    for name, (draw, ms, width) in CUES.items():
        yield name, draw, ms, width, 14 if name != "wasp" else 11, 128


def paint(name, t, size):
    b = Brush(size)
    if t < .95:
        CUES[name][0](b, name, t)
        b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), open_center(b.sheet.width)))
    return b.finish()


if __name__ == "__main__":
    for key, _, ms, width, frames, size in specs():
        if len(sys.argv) == 1 or key in sys.argv[1:]:
            flipbook(DEST, key, paint, ms, width, frames, size, generator="wild_effects")
