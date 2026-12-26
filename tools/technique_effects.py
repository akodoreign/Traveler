"""Paint 27 techniques for the existing native hand, flight and hit clocks.

    python -X utf8 -E tools/technique_effects.py [coins coins_flight ...]
All variation is baked offline. A single, normally blended quad carries the
entire motion. Author leftward and let the camera determine the incoming side.
"""
from math import atan2, cos, pi, sin, sqrt
from random import Random
import sys

from ink_effects import Brush, EFX, INK, PAPER, SUN, arc, clamp, cut, ease, flipbook, glint, polar, quad, sparks
from mask_effects import GOLD, MINT, TAU, gilt, leaf, rock, star, thread

DEST = EFX / "technique"
STEEL = 0x234686, 0x53B4E2, 0xD4FCFF
BILE = 0x29562C, 0x87CE31, 0xF2FF87
CLAY = 0x733025, 0xD37241, 0xFFCD73
FLAME = 0xA41529, 0xFF4818, 0xFFD065
ARC = 0x3B2A9A, 0x8259FF, 0x9DFAFF
PLUM = 0x54106A, 0xD22D9F, 0xFFCBEB
ONYX = 0x261637, 0x873ABC, 0xD9A6FF
BONE = 0x7B3428, 0xF9A960, 0xFFFAE6
GRANITE = 0x2B2D45, 0x747B9C, 0xCCEEF4

# Lifetime in ms and world width in metres. The hand and flight lifetimes
# correspond to the cue and launch scales already used by AbilityAnimation.
CONTACTS = {
    "cleave": (429, 3.05), "rake": (384, 2.48), "toss": (510, 2.94),
    "draw": (384, 3.30), "coins": (528, 3.18), "sand": (462, 2.98),
    "granite": (505, 2.76), "venom": (470, 2.76), "stars": (423, 3.14),
    "smash": (462, 2.92), "net": (552, 2.81), "fang": (432, 2.84),
    "bite": (408, 2.92), "daisho": (458, 2.88), "chain": (510, 2.72),
    "needle": (389, 3.06), "storm": (448, 2.98), "kama": (472, 2.77),
    "roots": (555, 3.01), "shadow": (463, 2.92), "lion": (454, 2.82),
    "thorn": (448, 2.74), "pole": (450, 3.12),
}
SHOTS = {"toss": 1.97, "coins": 2.11, "sand": 2.25, "stars": 2.79, "net": 2.94, "roots": 2.12}
CUES = {"steel": STEEL, "gold": GOLD, "bile": BILE, "tide": MINT, "clay": CLAY,
        "arc": ARC, "flame": FLAME}


def specs():
    for name, (ms, width) in CONTACTS.items():
        yield name, contact, ms, width, 14, 144, False
    for name, width in SHOTS.items():
        yield name+"_flight", flight, 530, width, 12, 112, False
    for name in CUES:
        yield name, cue, 763, 1.30, 16, 80, True


def coin(b, x, y, r, angle, roll, alpha):
    """Cast brass, heavy rim, central square pierced through the face."""
    tilt = .22 + .78*abs(cos(roll))

    def pt(u, v):
        return (x+r*(tilt*u*cos(angle)-v*sin(angle)), y+r*(tilt*u*sin(angle)+v*cos(angle)))

    def ring(lo, hi, color):
        rim = [pt(*polar(hi, i*TAU/24)) for i in range(25)]
        bore = [pt(*polar(lo, i*TAU/24)) for i in range(24, -1, -1)]
        b.paint(rim+bore, color, alpha)

    ring(.24, 1.14, INK)
    ring(.32, 1., GOLD[0])
    ring(.38, .95, GOLD[1])
    for a in range(4):
        # Four relief strokes surround the square opening.
        w = pi*.5*a
        k, l = cos(w), sin(w)
        edge = [pt(k*u-l*v, k*v+l*u) for u, v in
                ((.2, -.25), (.25, .32), (.45, .39), (.49, -.39))]
        b.paint(edge, GOLD[0], alpha)
        b.stroke([pt(*polar(.82, w+i*.096)) for i in range(14)], r*.18, GOLD[2], alpha)
        b.shard(*pt(.57*k, .57*l), w+angle, r*.38, r*.18, GOLD[2], alpha)
    b.paint([pt(u, v) for u, v in [(-.24, -.24), (.24, -.24), (.24, .24), (-.24, .24)]], INK, alpha)
    hole = [pt(u, v) for u, v in [(-.2, -.2), (.2, -.2), (.2, .2), (-.2, .2)]]
    b.pen.polygon([((128+p)*b.scale, (128+q)*b.scale) for p, q in hole], (0, 0, 0, 0))
    b.stroke([pt(*polar(.92, -3+i*.1)) for i in range(13)], r*.21, PAPER, alpha)
    if tilt > .73:
        star(b, *pt(-.58, -.72), .79*r, alpha)


def blade_star(b, x, y, r, a, alpha):
    """Four hooked blades and an open hub, revolving as a single piece."""
    for i in range(4):
        h = a + pi/2*i

        def point(u, v):
            return x+r*(u*cos(h)-v*sin(h)), y+r*(u*sin(h)+v*cos(h))

        rim = [point(u, v) for u, v in ((.13, -.27), (.66, -.29), (1.15, .21),
                                        (.63, .12), (.24, .53), (-.17, .28))]
        b.paint(rim, INK, alpha)
        b.paint([point(.18, -.17), point(.59, -.19), point(.99, .15),
                 point(.54, .03), point(.24, .36)], STEEL[1], alpha)
        b.paint([point(.21, -.16), point(.61, -.19), point(.99, .15),
                 point(.58, -.03)], PAPER, alpha)
    for radius, color in ((.38, INK), (.28, STEEL[2]), (.16, INK)):
        b.paint(arc(x, y, r*radius, r*radius, 0, TAU, n=17), color, alpha)


def mesh(b, x, y, w, h, turn, alpha):
    """The net opens as it flies, then sags under its copper sinkers."""
    def knot(u, v):
        p, q = w*u, h*(v+.16*(1-u*u))
        return x+p*cos(turn)-q*sin(turn), y+q*cos(turn)+p*sin(turn)

    for s in (-1, 1):
        for lane in (-1, -.5, 0, .5, 1):
            d = sqrt(2-lane*lane)/2
            us = [lane/2 + d*(i/8-1) for i in range(17)]
            strand = [knot(u, s*(u-lane)) for u in us]
            b.stroke(strand, 4.4, INK, alpha*.71, .18)
            b.stroke(strand, 2.2, MINT[2], alpha*.85, .18)
    rim = [knot(*polar(1, TAU*i/64)) for i in range(65)]
    for i in (0, 16, 32, 48):
        thread(b, (rim+rim[1:])[i:i+19], 7.4, MINT, alpha)
    for i in range(8):
        p, q = rim[i*8]
        gilt(b, p, q, 1.8+turn, 15, GOLD, alpha, .75)


def cue(name, t, size):
    b = Brush(size)
    if t >= .96:
        return b.finish()
    c = CUES[name]
    alpha = ease(t/.28)*(1-ease((t-.77)/.2))
    power = ease(t/.66)
    rad = 65 - 32*power
    b.halo((0, 0), 88, c[1], alpha*.71)
    for i in range(3):
        a = i*TAU/3 - t*4.9
        line = arc(0, 0, rad+17, rad, a-.22, a+1.3, tilt=-.4)
        thread(b, line, 10, c, alpha*.92)
        x, y = line[1]
        if name == "bile":
            leaf(b, x, y, a+.55, 37, c, alpha)
        elif name == "clay":
            rock(b, x, y, a, 22, c, alpha)
        elif name == "flame":
            thread(b, quad((x, y), (x-29, y-17), (x+2, y-40)), 16, c, alpha)
        elif name == "arc":
            thread(b, [(x, y), (1.35*x, y*.62), (1.12*x, 1.17*y), (1.41*x, 1.36*y)], 7, c, alpha)
        else:
            gilt(b, x, y, a+.6, 29, c, alpha)
    star(b, 0, 0, 59*power, alpha, c[2])
    return b.finish()


def flight(name, t, size):
    b = Brush(size)
    key = name.removesuffix("_flight")
    v = ease(t)
    amp = .68+.32*sin(pi*t)
    if key == "coins":
        for s in (-1, 1):
            thread(b, quad((112, 26*s), (51, 6*s), (-9, 21*s)), 7, GOLD, amp)
        b.halo((-6, 0), 63, GOLD[1], amp*.63)
        coin(b, -6, 0, 39, .96-t*3.1, t*TAU*1.48, .99)
    elif key == "stars":
        for i in (-1, 0, 1):
            x, y = -33+54*abs(i), (23+41*v)*i
            thread(b, quad((111, y*.6), (x+29, y+16), (x, y)), 7, STEEL, amp)
            blade_star(b, x, y, 26 if i else 33, -6*t+i, 1)
    elif key == "net":
        for i in (-1, 1):
            thread(b, quad((102, i*8), (55, 18*i), (-4, i*(38+36*v))), 5, MINT, amp)
        mesh(b, -7, 0, 32+30*v, 44+32*v, -.75+v*.93, .99)
    elif key == "roots":
        for i in range(7):
            u = (i%3-1)*.36+sin(t*5+i)*.19
            x, y = polar(22+i*14, u)
            leaf(b, x, y, u+3*t, 27-i*1.4, BILE, .9-i*.057)
        for s in (-1, 1):
            thread(b, quad((57, -34*s), (20, 23*s), (-45, 11*s)), 13, CLAY, .93)
            leaf(b, -18, 14*s, s*(2.6+sin(t*6)*.32), 49, BILE)
    elif key == "sand":
        rng = Random(38)
        for i in range(44):
            y = rng.uniform(-1, 1)*(9+41*v)
            x = (rng.uniform(0, 160)+t*70)%160-64
            gilt(b, x, y, .22*sin(i), 7+12*rng.random(), GOLD if i%2 else CLAY,
                 (.4+.55*(97-x)/160)*amp, .24+.42*rng.random())
    elif key == "toss":
        # An unarmed throw. Let the roll of the wrist carry a curl of grit.
        for i in (-1, 1):
            thread(b, quad((84, 12*i+8), (-10, 31+11*i), (-48, -28*v)), 9, CLAY, amp*.72)
        for i in range(6):
            a = i*.51+1.5*v
            rock(b, 46*cos(a), 33*sin(a), a, 8+i, CLAY, amp*.76)
    return b.finish()


def scatter(b, t, key):
    """Weight, spin and rebound separate coins, millstones, dirt and grit."""
    a = 1-ease((t-.44)/.51)
    p = 1-(1-t)**2
    if key == "coins":
        sparks(b, t, 88, GOLD[2], 14, -2.67, 1.1, 77)
        for i, (dx, dy) in enumerate(((-93,-43), (-66,-87), (-46,-28),
                                     (28,-96), (71,-64), (83,-16))):
            x, y = dx*(.41+.59*p), dy*(.42+.58*p) + 95*t*t
            if t < .33:
                thread(b, quad((x*.45,y*.48), (x*.62, y*.88), (x,y)), 4, GOLD, .77*(1-ease(t/.33)))
            coin(b, x, y, (8+i%3*2.25)*(.63+.37*ease(t/.28)), i*.9+4*t, i+11*t, a*.92)
        glint(b, t, SUN, -.19, .87)
    elif key == "sand":
        rng = Random(131)
        for i in range(57):
            w = rng.uniform(-.73, .64)
            speed = rng.uniform(39, 108)
            x = (speed*p-13)*cos(w)*(-1 if i%5 else .88)
            y = speed*p*sin(w) + rng.uniform(17, 61)*t*t
            c = GOLD if i%3 else CLAY
            if i%4 == 0:
                rock(b, x, y, 7*t+i, rng.uniform(7, 12), c, a*.88)
            else:
                gilt(b, x, y, w, 4+15*(1-t)*rng.random(), c, a*.88, .30+.49*t)
        for j in (-1, 1):
            cut(b, quad((58, -10*j), (-8, 34*j), (-95, 17*j)), t, 4, SUN, delay=.04)
    else:
        c = GRANITE if key == "granite" else (FLAME if key == "smash" else CLAY)
        if key == "toss":
            cut(b, quad((53, -104), (-94, -54), (-21, 12)), t, 12, CLAY[1], SUN)
            cut(b, quad((12, -81), (-66, -54), (-14, 12)), t, 5, CLAY[2], delay=.048)
        elif key == "granite":
            for i in range(5):
                ang = i*TAU/5 + .11
                path = [polar(r, ang+u) for r, u in ((0,0), (31,-.21), (45,.13), (70,.05), (99,.24))]
                cut(b, path, t, 9, GOLD[1], delay=.033*i)
        else:
            for i in (-1, 1):
                cut(b, quad((37*i, -100), (9*i, -16), (54*i, 37)), t, 12, c[1], c[2])
            sparks(b, t, 21, SUN, 13, -1.85, 1.32, 46)
        for k in range(2):
            u = clamp((t-.076*k)/.81)
            r = 19+92*(1-(1-u)**2)
            path = arc(0, 9, r, .22*r, pi*(k-.13), pi*(k+1.11), -.065)
            thread(b, path, 7-3*u, c, (1-ease(u))*min(1, u*10))
        for i in range(10):
            s = 1 if i%2 else -1
            x = s*(18+(22+(i*13)%61)*p)
            y = (25+i*43%68)*(-3.4*t+3.65*t*t)
            if key == "toss":
                y = max(-90, min(8, y))
            r = (17 if key == "granite" else 13)*(1-.31*t)*(1-.11*(i%5))
            rock(b, x, y, s*(t*6+i), r*(.52+.48*ease(t/.22)), c, a*.91)
        glint(b, t, c[2], -.06, .98)


def snare(b, t, key):
    a = 1-ease((t-.49)/.46)
    u = ease(t/.48)
    if key == "net":
        # Drop from the outspread rim to a narrow, hanging bag.
        h = 28+47*u
        mesh(b, 0, -16+32*t*t, 86-42*u, h, -.32+.57*t, a*.79)
        for i in (-1, 1):
            thread(b, quad((67*i, 6), (85*i, 27), (98*i, 18+31*t)), 6, MINT, a*(1-u))
        sparks(b, t, 66, MINT[2], 12, -2.11, 1.17, 69, .86)
    elif key == "chain":
        # The links wrap from behind and lock on the near side.
        for s in (-1, 1):
            for i in range(10):
                w = -.77+i*.39+2.25*u
                r = 97-43*u
                x, y = s*r*cos(w), s*(r*.39*sin(w)-32+17*u)+31*t*t
                angle = atan2(.39*cos(w), -sin(w))
                line = arc(x, y, r*.23, 4+(i%2)*2, 0, TAU, angle)
                thread(b, line, 5.4, GOLD if i == 9 else STEEL, a*(.52 if w < pi else 1.))
        if t > .26:
            star(b, -5, -7, 40*(1-ease((t-.37)/.31)), a)
    elif key == "roots":
        for s in (-1, 1):
            for i in range(3):
                v = clamp((t-i*.076)/.44)
                if not v:
                    continue
                branch = quad((s*11, 16), (s*(97-i*11), -1), (s*(43-i*23), i*19-99))
                twig = branch[:max(2, round(len(branch)*(1-(1-v)**2)))]
                thread(b, twig, 11-2*i, CLAY, a)
                x, y = twig[-1]
                leaf(b, x, y, -1.5+s*(.57-i*.42+sin(9*t)*.25), 29*v, BILE, a)
                if v > .51:
                    x0, y0 = twig[-8]
                    stem = quad((x0,y0), (x0+23*s, y0+4), (x0+32*s, y0-12))
                    thread(b, stem, 5, CLAY, a)
                    leaf(b, *stem[-1], -1.52+.61*s, 24, MINT, a)
        sparks(b, t, 33, BILE[2], 13, -1.63, .99, 64, .83)
    else:
        # Venom follows the underside of the blade. The status still has
        # its own independent outcome and icon.
        cut(b, quad((85,36), (-18,18), (-88,-77)), t, 14, BILE[1])
        cut(b, quad((73,46), (-25,21), (-68,-50)), t, 5, MINT[2], delay=.055)
        for i in range(13):
            x = (i*29%157-87)*(2-t)*t
            y = (-39-i%4*14)*(2-t)*t+123*t*t
            h = 12+i%4*3
            thread(b, quad((x*.44, y-24*t), (x, y-21*t), (x, y)), 4, BILE, a*.84)
            gilt(b, x, y, 1.52, h, BILE, a, .57)
        glint(b, t, BILE[2], .68, .76)


def fangs(b, t, c):
    # The two jaws have separate teeth. Keep the centre and sides open
    # even at full closure, then recoil and leave a few isolated chips.
    p = ease(t/.29)
    drop = ease((t-.34)/.62)
    a = 1-drop
    for side in (-1, 1):
        for i, x in enumerate((-46, -20, 12, 42)):
            n = 23 if i in (0, 3) else 0
            y = side*(82-49*p+drop*23-n*.4)
            x += side*6+drop*11
            tip = (x+side*6-6, y-side*(23+n*.4))
            line = [(x-14, y+side*24), (x+11, y+side*20), (x+8,y), tip, (x-11, y-side*6)]
            b.paint(line, INK, a*.86)
            b.paint([(x-9,y+side*18), (x+8,y+side*16), (x+3,y), tip,
                     (x-7,y-side*5)], c[1], a)
            b.paint([(x-10, y+side*18), (x, y+side*9), tip, (x-7, y-side*5)], c[2], a)
        thread(b, quad((-78, side*(86-51*p)), (0, side*(103-40*p)),
                       (65, side*(83-44*p))), 9, c, a*.86)
    if t > .16:
        sparks(b, (t-.16)*1.22, 91, c[2], 15, -2.98, .97, 38)
        glint(b, (t-.16)*1.41, c[2], .03, .78)


def blades(b, t, key):
    a = 1-ease((t-.39)/.55)
    p = t*(2-t)
    if key == "stars":
        for i in (-1, 0, 1):
            x, y = -(.36+.64*p)*(95-63*abs(i)), i*(.48+.52*p)*84+13*t*t
            cut(b, quad((40, 3*i), (8, 11*i), (x, y)), t, 7, STEEL[1])
            blade_star(b, x, y, 17-8*t, i*2-9*t, a)
        sparks(b, t, 73, STEEL[2], 12, -3.2, 1.21, 5)
        return
    if key == "storm":
        for i in range(6):
            h = i*TAU/6+.2*t+.21*sin(17*i)
            tilt_dir = 1 if i%3 == 1 else -.91
            path = [polar(r*(.90+.11*cos(37*i+r)), h+tilt*tilt_dir) for r, tilt in
                    ((5, 0), (21, -.25), (47, .21), (54, -.17), (77, .09), (99, -.12))]
            cut(b, path, t, 10, ARC[1], ARC[2], delay=i*.034)
            v = (t-.034*i)*1.26
            if v > 0:
                x, y = polar(86*ease(v/.47), h)
                gilt(b, x, y, h+.41, 17, ARC, a)
        sparks(b, t, 21, ARC[2], 14, -1.08, 2.98, 13, .92)
        glint(b, t, ARC[2], -1.02)
        return
    if key in ("rake", "lion", "thorn"):
        c = {"rake": STEEL, "lion": FLAME, "thorn": PLUM}[key]
        for i in (-1, 0, 1):
            delay = (1+i)*.055
            x = i*28
            end = (-61+x, 71-i*14)
            stroke = quad((57+x, -74-i*14), (x+23, 13), end)
            cut(b, stroke, t, 8 if key != "lion" else 10, c[1], c[2], delay)
            if key == "lion":
                cut(b, quad((53+x, -46), (x+52, 39), end), t, 6, GOLD[1], SUN, delay+.09)
            elif key == "thorn":
                for j in (1, 2):
                    k = 14*j
                    u = clamp((t-delay-j*.076)*6)
                    if u:
                        x0, y0 = stroke[k]
                        gilt(b, x0+u*13, y0+16*u, .97, 42*u, c, a)
        sparks(b, t, 64, c[2], 18, 2.29, .73, 16, .93)
        return

    # Stroke order, endpoints, weight and pigment distinguish each school.
    if key == "kama":
        paths = [(arc(5, -55, 86, 69, .18, 2.96, -.36), 14, STEEL),
                 (arc(-10, 47, 77, 61, -.15, -2.99, .19), 11, GOLD)]
    elif key == "daisho":
        paths = [(quad((88,-78), (7,29), (-80,57)), 14, MINT),
                 (quad((64,60), (5,23), (-54,-64)), 11, GOLD)]
    elif key == "needle":
        paths = [(quad((87,74), (6,12), (-94,-82)), 10, GOLD),
                 (quad((65,72), (-28,-11), (-73,-79)), 4, STEEL)]
        star(b, -91*p, -79*p, 39*a, a)
    elif key == "cleave":
        paths = [(quad((21,-107), (31,31), (-77,89)), 15, STEEL),
                 (quad((43,-86), (55,12), (-60,69)), 7, GRANITE)]
    elif key == "pole":
        paths = [(quad((96,72), (-55,26), (-84,-98)), 14, PLUM),
                 (quad((80,76), (-78,13), (-97,-71)), 6, STEEL)]
    else:
        paths = [(quad((79,-14), (7,11), (-114,7)), 9, GOLD),
                 (quad((79,2), (-7,20), (-106,9)), 4, STEEL)]
        star(b, -89*p, 1, 52*a, a, GOLD[2])
    for j, (line, w, c) in enumerate(paths):
        cut(b, line, t, w, c[1], c[2], j*(.144 if key in ("kama", "daisho") else .051))
    angle = {"needle": -2.45, "draw": -3.14, "cleave": 2.23, "pole": -2.17}.get(key, 2.98)
    sparks(b, t, 63, paths[0][2][2], 17, angle, .75, 25, .88)
    glint(b, t, paths[0][2][2], angle, .79)


def contact(name, t, size):
    b = Brush(size)
    if t >= .96:
        return b.finish()
    if name in ("coins", "sand", "granite", "toss", "smash"):
        scatter(b, t, name)
    elif name in ("net", "chain", "venom", "roots"):
        snare(b, t, name)
    elif name in ("fang", "shadow", "bite"):
        fangs(b, t, {"fang": BILE, "shadow": ONYX, "bite": BONE}[name])
    else:
        blades(b, t, name)
    frame = b.finish()
    if name in ("lion", "rake", "thorn", "smash", "storm", "cleave", "daisho", "stars"):
        # A narrow, soft break in the heavy brush marks preserves the body
        # behind the hit, including a critical which has its own gold seal.
        alpha = frame.getchannel("A")
        for y in range(size//3, 2*size//3):
            for x in range(3*size//8, 5*size//8):
                r2 = ((x/size-.5)*8)**2 + ((y/size-.5)*6)**2
                if r2 < 1:
                    alpha.putpixel((x, y), round(alpha.getpixel((x, y))*(.52+.48*ease(r2))))
        frame.putalpha(alpha)
    return frame


if __name__ == "__main__":
    only = set(sys.argv[1:])
    if only - {name for name, *_ in specs()}:
        raise SystemExit("Unknown effect name")
    for name, paint, ms, width, frames, size, billboard in specs():
        if not only or name in only:
            flipbook(DEST, name, paint, ms, width, frames, size, billboard=billboard,
                     generator="technique_effects")
