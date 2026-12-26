"""The sea, the fire festival and the caves. Native Traveler contact art.

    python -X utf8 -E tools/tide_effects.py [rollers oil_flight ...]

The silhouette stays open even for a four-person burst. Each hit and each
moving support projectile is baked onto a single, normally blended quad.
"""
from math import cos, pi, sin
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import crystal, embers, flame, fragments, ground, pressure, star
from mask_effects import GOLD, TAU, gilt, rock, thread
from recovery_effects import FIRE, GHOST, JADE, PETAL, RED, SOIL, WATER, bead, glints, open_center, ripple, trail
from element_effects import FROST, POISON, RIME, tongue
from kata_effects import AMBER, BOLT, TEAL, spray, sweep

DEST = EFX / "tide"
SURF = ("swell", "rain", "rollers", "iuchi", "whale", "blackwater", "spring")
FIRELIGHT = ("lantern", "oil", "ford", "breath", "flare", "agasha", "cinders")
FESTIVAL = ("pepper", "powder", "moxa", "hanabi")
CAVERN = ("slide", "quake", "curse", "vault")
SHADOW = ("drain", "miasma", "osano")
FLIGHTS = ("oil", "rain", "rollers", "agasha", "powder", "iuchi", "hanabi")
FEET = {"oil", "ford", "slide", "quake", "curse", "vault", "spring"}
# Give the separate condition and recoil cues room to resolve.
FAST = {"swell", "lantern", "slide", "curse", "miasma", "spring", "drain"}

SURGE = 0x0B162C, 0x2E5A95, 0xBFFFFC
DEEP = 0x100A2C, 0x522B84, 0xCAEEFF
LAVA = 0x57142B, 0xE6331C, 0xFFD23D
SHALE = 0x151E42, 0x556379, 0xDFDAC8
WICK = 0x7F352A, 0xFFA72C, 0xFFFEE0
RUST = 0x44152A, 0x9E3830, 0xFFA450
COALS = 0x2F1423, 0xAE2714, 0xFED835


def specs():
    for group, draw in [(SURF, surf), (FIRELIGHT, firelight), (FESTIVAL, festival),
                        (CAVERN, cavern), (SHADOW, shadow)]:
        for name in group:
            width = 2.73 if name in FEET else 2.51 if name in ("drain", "breath") else 2.68
            ms = 446 if name in FAST else 580 if name in FESTIVAL else 538
            yield name, draw, ms, width, 14, 120
    for name in FLIGHTS:
        yield name+"_flight", projectile, 530, 2.31, 12, 96


def paint(name, t, size):
    b = Brush(size)
    if t < .95 or name.endswith("_flight"):
        draw = next(row[1] for row in specs() if row[0] == name)
        draw(b, name.removesuffix("_flight"), t)
        if draw != projectile:
            b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), open_center(b.sheet.width)))
    return b.finish()


def breaker(b, x, y, r, s, t, c, a):
    """Darker back, widening white crest, foam fingers folding in on the lip."""
    line = arc(x, y, r, r*1.19, -.14, -3.96, n=55)
    line = [(x+s*(u-x), v) for u, v in line]
    thread(b, line, .69*r, c, a)
    for i in range(3):
        u, v = line[24+5*i]
        end = u-s*(.46-.12*i)*r, v+(.31+.055*i+.1*sin(7*t+i))*r
        lip = quad((u+s*.27*r, v-.07*r), (u-s*.51*r, v-.24*r), end)
        thread(b, lip, .23*r, c, a)
        bead(b, *end, .082*r, c, a)


def surf(b, name, t):
    a, grow = pressure(t, -.06, .16, .49, .94), ease(t/.43)
    if name == "rain":
        # Separate falling streaks, splash crowns and spreading foot rings.
        for j in range(11):
            u = (t-.036*(j%6))/.54
            w = pressure(u, -.09, .18, .81, .99)
            if w < .01:
                continue
            x = (j*59)%164-76-19*u
            y = -61+123*u-8*(j%3)
            thread(b, quad((x+9, y-30), (x, y), (x-8, y+26)), 8+j%4, WATER, w)
            bead(b, x-5, y+17, 5, RIME, w)
        for j in range(3):
            ripple(b, t-.115*j, WATER, 53+6*j, 88-11*j)
        fragments(b, t-.16, 613, RIME, 19, (0, 57), .64, .94)
    elif name == "spring":
        ground(b, t, *SHALE, 32)
        for s in (-1, 1):
            u = t-(.08 if s == 1 else 0)
            x = (41+17*grow)*s
            rock(b, s*(33+53*grow), 26-36*sin(grow*pi), 1.21+s*t*3, 31, SHALE, a)
            sweep(b, quad((4*s, 35), (x*.6, -75), (x*1.48, -92+19*s)), u, TEAL, 25)
            trail(b, quad((19*s, 34), (x, -81), (x*1.73, -49)), u, 13, WATER, a)
        fragments(b, t, 642, RIME, 19, (0, 33), 1.14, .96)
    elif name in ("swell", "rollers"):
        dark = name == "swell"
        c = SURGE if dark else WATER
        ripple(b, t, c, 56, 105)
        x = 45-74*grow
        breaker(b, x, 28-35*grow, 29+32*grow, 1, t, c, a)
        if dark:
            sweep(b, quad((103, 48), (77, -95), (-69, -65)), t, DEEP, 14, .94)
        else:
            breaker(b, x+48, 47-22*grow, 19+21*grow, 1, t+.1, TEAL, a)
        fragments(b, t, 601, c, 21, (0, 34), 1.14, .92)
    elif name == "iuchi":
        # Water rises from both banks, then the two arcs cross above the head.
        ripple(b, t, TEAL)
        for s in (-1, 1):
            path = [(x*s, y) for x, y in arc(0, -6, 79, 71, 1.5, -2.28)]
            e = trail(b, path, t, 20, TEAL if s == 1 else WATER, a, .50, .16)
            bead(b, *e, 9-5*t, TEAL, a)
        glints(b, t, TEAL, 11)
    else:
        # A hard tail stroke overtakes a softer sheet of water.
        dark = name == "blackwater"
        c = DEEP if dark else WATER
        sign = -1 if dark else 1
        path = [(u, sign*v) for u, v in arc(2, -2, 87, 66, -1.13, -5.35, .44)]
        sweep(b, path, t, c, 32)
        for j in range(2):
            trail(b, [(x*.78, y*(.70+.54*j)) for x, y in path], t-.065*j,
                  8+4*j, SURGE if dark else TEAL, a)
        spray(b, t, c, -2.86*sign, 10)
        if dark:
            fragments(b, t, 219, SURGE, 18, (0, 45), .62)
        else:
            sweep(b, quad((98, -53), (7, -42), (-95, 64)), t+.02, SURGE, 19)


def firelight(b, name, t):
    a, grow = pressure(t, -.04, .13, .43, .92), ease(t/.39)
    if name == "lantern":
        # The lantern flares through vertical ribs. A pale, brief fan of light.
        for s in (-1, 1):
            x = 50+44*grow
            y = 26+27*grow
            for i in (-1, 0, 1):
                p = s*x, i*y
                thread(b, quad((15*s, 5), (x*.53*s, 2+i*.44*y), p), 15, WICK, a)
                gilt(b, *p, i*s*.43, 19*a, GOLD, a)
            trail(b, quad((s*21, 79), (s*95, 0), (s*23, -84)), t, 16, FIRE, a, .32)
        for s in (-1, 1):
            star(b, 69*s, 2, 30*a, WICK[2], a, 0)
        for y in (-67, 68):
            star(b, 0, y*grow, 20, WICK[2], a, pi*.5)
    elif name in ("oil", "ford"):
        oil = name == "oil"
        ground(b, t, *(WICK if oil else COALS), 38)
        for i in range(5):
            u = t-(.061*abs(i-2) if oil else .046*i)
            w = pressure(u, -.05, .19, .42, .8)
            if w < .015:
                continue
            s = 1 if i < 2 else -1
            x = (i-2)*(27+9*grow)
            if oil:
                tongue(b, x, 33-11*sin(i), (92+26*cos(i*3.3))*w, 11, t, w, -s)
            else:
                # Broken, still-burning timbers burst out of the ford.
                line = quad((x-10, 37), (x, 24-14*w), (x-28, 28-(69+33*sin(i))*w))
                thread(b, line, 24-2*(i%2), RUST, w)
                flame(b, quad(line[6], (x+31, -24*w), (x+19, -89*w)), 21, w)
        fragments(b, t, 592, COALS if oil else RUST, 16)
        embers(b, t, 37, 12, -11)
    elif name == "breath":
        # Continue Yosai's existing jet, giving the transformed dragon room.
        for j in range(3):
            s = j-1
            path = quad((89, -13+9*s), (3, 4+68*s), (-92+9*j, -12+52*s))
            u = t-.055*j
            h = int(40*ease((u+.11)/.44))+1
            tail = int(36*ease((u-.17)/.62))
            flame(b, path[tail:h], 26-5*(j%2), pressure(u, -.09, .13, .34, .77))
        spray(b, t, AMBER, pi, 8, .82)
        embers(b, t, 281, 19, -24)
    elif name == "flare":
        # The elemental bursts radially. No full white hold on the figure.
        for j in range(9):
            w = j*TAU/9+.81*t+.15*cos(4.4*j)
            x, y = polar(26+(60+16*sin(2.7*j))*grow, w)
            p = polar(18, w)
            flame(b, quad(p, polar(59, w+.56), (x, y)), 32 if j%2 else 17, a)
            gilt(b, x, y, w, 32*a, WICK, a)
        spray(b, t-.12, LAVA, -pi*.5, 15, pi)
    elif name == "agasha":
        # A threefold fire prayer spirals upward in the shape of a tomoe.
        for j in range(3):
            w = j*TAU/3-3.2*t
            path = arc(0, 0, 43+27*grow, 42+25*grow, w, w+1.95)
            flame(b, path, 33*a, a)
            bead(b, *path[4], 13*a, LAVA, a)
            thread(b, arc(0, 0, 85, 83, w+.5, w+1.95), 6, GOLD, a)
        glints(b, t, WICK, 9)
        embers(b, t, 9, 22)
    elif name == "cinders":
        # The Lava Tree drops burning fruit in staggered showers.
        for i in range(7):
            u = (t-.055*(i%5))/.56
            w = pressure(u, -.025, .13, .78, 1.)
            if w < .02:
                continue
            x, y = (i*61)%146-59-24*u, -61+131*u
            flame(b, quad((x, y), (x-8, y-27), (x+22, y-55)), 25, w)
            rock(b, x, y, i+u*4, 22+6*cos(i), LAVA, w)
        fragments(b, t-.18, 929, FIRE, 14, (0, 48), .82)
        embers(b, t, 883, 16)


def blossom(b, x, y, t, c, rays, radius):
    """Festival shells break open in two colours, curving down with gravity."""
    u = 1-(1-ease(t))**3
    a = pressure(t, -.04, .11, .42, .91)
    if a < .01:
        return
    for i in range(rays):
        angle = TAU*i/rays
        r = radius*(.78+.22*(i%2))
        dx, dy = polar(r*u, angle)
        tip = x+dx, y+dy+20*t*t
        line = quad((x+dx*t, y+dy*t), (x+.62*dx, y+.62*dy), tip)
        thread(b, line, (8+3*(i%2))*a, c, a)
        gilt(b, *tip, angle+sin(i)*t, 13*a, WICK if i%2 else c, a, .54)


def festival(b, name, t):
    if name in ("moxa", "hanabi"):
        if name == "moxa":
            blossom(b, 0, -19, t, FIRE, 16, 85)
            blossom(b, -54, 27, t-.15, JADE, 9, 43)
            embers(b, t, 36, 14)
        else:
            for j, (x, y, c) in enumerate([(-46, -36, PETAL), (47, -22, TEAL), (-27, 41, WICK)]):
                u = t-.086*j
                trail(b, quad((4, 84), (.61*x, 36), (x, y)), u+.09, 9, c, .95, .23, .12)
                blossom(b, x, y, u-.06, c, 11, 56)
        return
    pot = name == "pepper"
    c = RUST if pot else SHALE
    a, u = pressure(t, -.05, .11, .28, .79), ease(t/.58)
    # Enamel pieces for the clay bomb, heavy stave segments for the barrel.
    for j in range(8 if pot else 10):
        angle = j*TAU/(8 if pot else 10)
        p = polar(19, angle)
        x, y = polar(28+(50+16*sin(7*j))*u, angle)
        y = y+29*t*t-5
        flame(b, quad(p, (.74*x, .86*y-14), (x, y)), 31 if pot else 22, a)
        if pot:
            rock(b, x, y, j+4*t, 27*a+6, c, a)
        else:
            gilt(b, x, y, angle+5*t, 34*a, RUST if j%2 else c, a, .47)
    if pot:
        for j in range(5):
            w = TAU*j/5-.25*t
            flame(b, arc(0, 1, 61+18*u, 60+14*u, w, w+.91), 19*a, .95*a)
    else:
        ground(b, t, *LAVA, 41)
        spray(b, t-.05, WICK, -pi*.5, 13, 2.22)
    fragments(b, t, 136, c, 19)
    embers(b, t, 72, 21)


def cavern(b, name, t):
    c = {"slide": SOIL, "quake": RUST, "curse": RIME, "vault": SHALE}[name]
    grow, a = ease(t/.37), pressure(t, -.06, .12, .42, .91)
    ground(b, t, *c, 39)
    if name == "slide":
        # A slab of mud rolls over the ground, tumbling into smaller clods.
        for j in range(3):
            u = t-.08*j
            x = 67-143*ease((u+.04)/.62)
            y = 6-39*sin(4*u)+17*j
            trail(b, quad((96, 26-j*19), (51, -74+j*12), (-98, 27)), u, 25, c, a, .54)
            rock(b, x, y, 2*j-5*t, 57-9*j, SOIL, pressure(u, -.05, .13, .58, .83))
        for j in range(5):
            u = t-.046*j
            w = pressure(u, -.025, .13, .62, .79)
            x = 86-166*ease(u/.72)
            rock(b, x, 28-57*sin(pi*u/.83)+14*cos(11*u+j), 4*u, 35-3*j, SHALE, w)
    elif name == "vault":
        # Stalactites wrench free overhead, then crack against the floor.
        for j in range(5):
            u = (t-.061*((j+1)%4))/.59
            w = pressure(u, -.06, .16, .69, .98)
            x = (j-2)*37
            y = -95+88*ease(u)
            h = 66+17*cos(3.3*j)
            crystal(b, x, y, pi-.23*cos(j), h, 21, (INK, *SHALE), w)
            rock(b, x+15, y+16, j+5*t, 21, SOIL, w)
            if u > .44:
                f = ease((u-.44)/.65)
                rock(b, x+19*f, 36-24*sin(f*pi), j-5*t, 29, c, 1-f)
        fragments(b, t-.23, 543, SOIL, 24, (0, 39), .87)
    else:
        ice = name == "curse"
        for i in range(6):
            s, j = (-1 if i%2 else 1), i//2
            u = t-.04*i
            w = pressure(u, -.025, .13, .47, .75)
            size = (131-12*j-21*(i%2))*ease(u/.29)
            x = s*(38+13*j)
            if ice:
                crystal(b, x, 43-9*j, s*(.06+.18*j), size, 16, FROST, w)
            else:
                # A column of broken slabs bucks up, falls away in chunks.
                height = size*(1-.79*ease((u-.31)/.45))*(1-.28*j)
                rock(b, x, 28-9*j-height*.24, i+3*u, 48-j*4, SOIL, w)
                rock(b, x+s*18, 18-9*j-height*.64, i-6*u, 36, RUST, w)
        if ice:
            trail(b, arc(0, 5, 94, 45, .9, 6.34, -.43), t, 11, RIME)
            glints(b, t, RIME, 8)
        else:
            for s in (-1, 1):
                path = [(s*x, y) for x, y in [(8, 42), (38, 31), (33, 10), (64, -9), (88, -48)]]
                thread(b, path, 14, WICK, a)
    fragments(b, t-.09, 813, c, 19, (0, 41), .91)


def shadow(b, name, t):
    a = pressure(t, -.02, .15, .44, .90)
    if name == "osano":
        # One irregular split, then a contracting afterimage. The thick fork
        # shifts away from the head, branching outside the shoulders.
        spread = 24*ease(t/.24)
        main = [(-53, -107), (-17, -73), (-31, -69), (27+spread, -35),
                (11+spread, -25), (62+spread, 27), (43+spread, 24), (85, 78)]
        thread(b, main, 29*a, BOLT, a)
        thread(b, [main[3], (46+spread, -47), (85, -30), (74, -29), (109, 0)], 10*a, WICK, a)
        fork = [main[1], (-32-spread, -40), (-24-spread, -41), (-49-spread, 17),
                (-21-spread, 11), (-40, 65)]
        thread(b, fork, 15*a, BOLT, a)
        star(b, *main[5], 24*a, WICK[2], a, 1.22)
        spray(b, t-.04, WICK, -pi*.5, 13, 2.55)
    elif name == "drain":
        # Follow the siphoned drops back towards the attacker.
        for i in range(4):
            s = (-1 if i%2 else 1)
            u = t-.07*i
            w = pressure(u, -.08, .11, .52, .79)
            path = quad((-75+25*i, -22*s), (-47+24*i, s*(109-7*i)), (92, 39*s))
            tip = trail(b, path, u, 18-i, RED, w, .52, .16)
            bead(b, *tip, 13*w, RED, w)
        spray(b, t, GHOST, 0, 8, .66)
    else:
        # Venom follows two eddies. Each bubble rises and bursts separately.
        for s in (-1, 1):
            curve = arc(47*s, 4, 37, 48, .64, -4.93, -.41)
            sweep(b, [(x, y*s) for x, y in curve], t, POISON, 27, .91)
        for i in range(12):
            u = (t-.041*(i%6))/.76
            w = pressure(u, -.05, .17, .63, .90)
            x = (-1)**i*(32+41*abs(sin(i*7.1+u)))
            y = 59-(106+39*sin(i))*u
            if w > .03:
                bead(b, x, y, (10+6*cos(i))*w, POISON if i%3 else DEEP, w)


def charge(b, t, jar):
    """A stoppered jar or a powder keg, tumbling fuse first."""
    angle = t*4.1-1.38
    def p(x, y):
        return -35+x*cos(angle)-y*sin(angle), x*sin(angle)+y*cos(angle)
    def panel(points, color):
        b.paint([p(*point) for point in points], color)
    if jar:
        panel([(-13, -46), (-13, -25), (-31, -14), (-38, 1), (-32, 26), (-16, 38),
               (16, 38), (32, 26), (38, 1), (31, -14), (13, -25), (13, -46)], INK)
        b.paint([p(x, y) for x, y in arc(0, 6, 33, 29, 0, TAU)], RUST[1])
        panel([(-8, -44), (-8, -22), (8, -19), (8, -44)], SOIL[2])
        panel([(-17, -40), (17, -40), (17, -32), (-17, -32)], LAVA[1])
        thread(b, quad(p(-17, 29), p(-43, -7), p(2, -21)), 13, WICK)
        bead(b, *p(7, -4), 8, FIRE, 1)
    else:
        for scale, color in [(1, INK), (.91, RUST[0]), (.83, SOIL[1])]:
            panel([(x*scale, y*scale) for x, y in [
                (-31, -45), (31, -45), (39, 0), (31, 45), (-31, 45), (-39, 0)]], color)
        for x in (-20, -5, 11, 25):
            thread(b, quad(p(x, -37), p(x*1.3, 0), p(x, 36)), 5, RUST)
        for y in (-27, 25):
            panel([(-34, y-6), (34, y-6), (34, y+6), (-34, y+6)], SHALE[0])
            thread(b, quad(p(-34, y), p(-6, y+4), p(34, y)), 10, SHALE)
        gilt(b, *p(0, 0), angle+pi/2, 38, FIRE, 1, .69)
    thread(b, quad(p(0, -42), p(4, -56), p(16, -57)), 9, WICK)
    star(b, *p(16, -57), 11+5*sin(23*t), WICK[2], 1, angle)


def projectile(b, name, t):
    # Moving to the left in camera space. The attack profile owns travel time.
    p = sin(t*TAU)
    if name in ("oil", "powder"):
        flame(b, quad((-43, 5), (14, -39+13*p), (104, 7-17*p)), 28, 1)
        for i in range(9):
            gilt(b, 22+10*i, (15+3*i)*sin(t*12+i*3), .03, 19-i, WICK)
        charge(b, t, name == "oil")
    elif name == "hanabi":
        for j, c in enumerate([PETAL, WICK, TEAL]):
            x = -67+15*(j%2)
            y = (j-1)*32+6*cos(j+9*t)
            flame(b, quad((x+43, y), (34, y-16*p), (99-13*j, y+14*p)), 17, .93)
            thread(b, quad((x+83, y), (x+31, y), (x-18, y)), 18, c)
            gilt(b, x-1, y, 0, 37, c, 1, .68)
            star(b, x+53, y, 12+4*cos(t*15+j), PAPER, .94, j)
    elif name == "agasha":
        for j in range(3):
            w = TAU*(t+j/3)
            line = arc(-41, 0, 36, 36, w, w+1.92)
            flame(b, line, 29, 1)
            bead(b, *line[4], 10, LAVA, 1)
            flame(b, quad(line[2], (13, 36*cos(w)), (96, 45*sin(w))), 15, .93)
    elif name == "rollers":
        for j in range(2):
            breaker(b, -42+j*71, 13+10*cos(j+8*t), 47-9*j, 1, t, WATER if not j else TEAL, 1)
        thread(b, quad((-87, 4), (-43, 79), (108, 21)), 19, WATER, 1)
    elif name == "rain":
        for i in range(8):
            x, y = -89+18*(i%4)+38*(i%2), 42-13*i+6*sin(11*t+i)
            thread(b, quad((x, y), (x+31, y-7), (x+86, y-29)), 11, WATER)
            bead(b, x, y, 9, RIME, 1)
    elif name == "iuchi":
        for j, c in enumerate((WATER, TEAL)):
            curve = [(x, (1-2*j)*39*sin(x*.026+4*t)) for x in range(-99, 99, 4)]
            thread(b, curve, 22, c)
            bead(b, *curve[3], 12, c, 1)
            for i in range(5):
                gilt(b, 86-i*37, (1-2*j)*(46+8*cos(t*9+i)), .1, 21, c)


if __name__ == "__main__":
    requested = sys.argv[1:]
    for name, _, ms, width, frames, size in specs():
        if not requested or name in requested:
            flipbook(DEST, name, paint, ms, width, frames, size, generator="tide_effects")
