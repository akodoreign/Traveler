"""Traveler's last shared area attacks and the two direct song responses.

    python -X utf8 -E tools/dusk_effects.py [twins twins_flight ...]

The cast, hit and condition timings belong to the game. Author all fragments
offline. A four-person attack still needs only one quad per affected actor.
"""
from math import cos, pi, sin
import sys

from PIL import ImageChops

from ink_effects import Brush, EFX, INK, PAPER, arc, ease, flipbook, polar, quad
from kami_effects import crystal, fragments, ground, pressure, star
from mask_effects import GOLD, TAU, fold, gilt, leaf, rock, thread
from recovery_effects import GHOST, JADE, PETAL, RED, SILK, SKY, WATER, bead, glints, open_center, paper, ripple, trail
from ring_effects import MIST, NIGHT, plume, spin
from kata_effects import AIR, AMBER, CROW, TEAL, spray, sweep
from volley_effects import mask, shaft

DEST = EFX / "dusk"
SPIRITS = ("rattle", "ancestor", "gutter", "regrets", "thief", "winter", "court", "drowned")
FEAR = ("terror", "obsidian", "howl", "roar", "pulse", "rage")
MAHO = ("taint", "harvest", "mercy", "unlock", "blood", "castle")
BONDS = ("coil", "web", "resin", "pitch")
GUESTS = ("powder", "takeo", "twins", "poet", "stage", "peace", "shinjo", "butcher", "lion", "hiro")
SONGS = ("hum", "chant")
FLIGHTS = ("takeo", "twins", "stage")
FEET = {"castle", "drowned", "taint", "winter"}
# Longer tails for cues with no status animation following them.
LONG = {"obsidian", "pulse", "takeo", "shinjo", "butcher", "lion", "hiro", *SONGS}

BONE = 0x34143D, 0xC69B83, 0xFFF3CA
GILT = 0x4F1A11, 0xE48E28, 0xFFFAAE
CRIMSON = 0x2A0C33, 0xA71746, 0xFFA678
DARK = 0x0A1032, 0x273361, 0x98D7FD
MOON = 0x28144E, 0x8368CE, 0xFFFBCD
IVORY = 0x261644, 0xD4DDF9, 0xFFFEFE
SPIRIT = 0x071F48, 0x237EAB, 0xBCFFF5
HONEYSUCKLE = 0x52142D, 0xF7B324, 0xFFFA91
RUST = 0x28172B, 0xB13A24, 0xFFC881
MORI = 0x10133B, 0x826697, 0xDFE4FF
DISTORT = 0x1D092D, 0x8C2178, 0xFEAAEE


def specs():
    for group, draw in [(SPIRITS, spirits), (FEAR, fear), (MAHO, shadow),
                        (BONDS, bonds), (GUESTS, guests), (SONGS, songs)]:
        for name in group:
            size = 112 if name in SONGS else 120
            ms = 550 if name in LONG else 444
            width = 2.41 if name in SONGS else 2.70 if name in FEET else 2.65
            if name in ("obsidian", "court", "terror", "pulse", "thief", "coil", "blood"):
                width = 2.34
            yield name, draw, ms, width, 14, size
    for name in FLIGHTS:
        yield name+"_flight", projectile, 520, 2.36, 12, 96


def paint(name, t, size):
    b = Brush(size)
    if t < .95 or name.endswith("_flight"):
        draw = next(row[1] for row in specs() if row[0] == name)
        draw(b, name.removesuffix("_flight"), t)
        if draw != projectile:
            b.sheet.putalpha(ImageChops.multiply(b.sheet.getchannel("A"), open_center(b.sheet.width)))
    return b.finish()


def lantern(b, x, y, r, c, a, tilt):
    """A ribbed paper lantern with dark end caps, a wick and a loose tassel."""
    def pt(u, v):
        return x+r*(u*cos(tilt)-v*sin(tilt)), y+r*(v*cos(tilt)+u*sin(tilt))

    for s, color in ((1.13, INK), (1, c[0]), (.84, c[1]), (.63, c[2])):
        b.paint([pt(u, v) for u, v in arc(0, 0, s*.8, s, 0, TAU)], color, a)
    for j in (-1, 0, 1):
        h = .44*j
        b.stroke(quad(pt(-.78, h), pt(0, h+.17), pt(.78, h)), .14*r, c[0], .96*a, .15)
    for s in (-1, 1):
        b.paint([pt(-.55, .81*s), pt(.55, .81*s), pt(.46, 1.17*s), pt(-.46, 1.17*s)], INK, a)
    gilt(b, *pt(0, 1.42), tilt+pi/2, .71*r, GILT, a, .55)
    b.shard(*pt(-.17, -.03), tilt+pi/2, 1.34*r, .15*r, PAPER, a*.87)


def wisp(b, x, y, r, s, c, a, t):
    """A soul with a forked tail and a pair of empty eye sockets."""
    for j in (0, 1):
        shift = s*r*(.72+.34*sin(t*8+x))
        thread(b, quad((x+.24*r*j, y), (x+shift, y+r*.64),
                       (x-shift*(.49+.43*j), y+r*(1.02+.35*j))), r*(.62-.21*j), c, a)
    bead(b, x, y, .54*r, c, a)
    for k in (-1, 1):
        b.shard(x+k*.22*r, y-.02*r, -.29*k, .35*r, .20*r, INK, a)


def spirits(b, name, t):
    a, u = pressure(t, -.06, .15, .49, .94), ease(t/.53)
    if name == "rattle":
        # A cage of curving ribs snaps shut then rattles away in pieces.
        for s in (-1, 1):
            for j in range(4):
                v = t-.036*j
                w = pressure(v, -.045, .14, .39, .80)
                span = 84-17*sin(u*pi)+9*sin(v*25+j)
                h = 38*j-53+9*sin(v*21+s)
                line = quad((s*(span-16), h-17), (s*(span+12), h+18), (s*(27+12*u), h+11))
                thread(b, line, 21-1.3*j, BONE, w)
                bead(b, *line[2], 11, BONE, w)
                gilt(b, *line[-5], -.37*s, 16*w, IVORY, w)
            thread(b, quad((s*67, -85), (s*112, 0), (s*48, 88)), 10, NIGHT, a)
        fragments(b, t, 607, BONE, 12)
    elif name == "ancestor":
        # Frost-blue folding fans and white plumes descend from above.
        for s in (-1, 1):
            for j in range(5):
                w = -.42-s*.16+(.39*j-.73)*(.19+.81*u)
                fold(b, 46*s, 24-46*u, -pi/2+s*(w+.67), 6, 75-j*4, .21, SKY, a)
            bead(b, s*46, 24-46*u, 8, DARK, a)
            plume(b, s*(48+26*u), 11+43*u, s*(.37+t*1.2), 46, IVORY, a)
        glints(b, t, SKY, 8)
    elif name == "gutter":
        for s in (-1, 1):
            x = s*(48+19*u)
            h = 48-33*u+7*s
            line = quad((x, h), (x-s*53, -10), (s*82, -97))
            trail(b, line, t, 23, NIGHT, a)
            wisp(b, s*(72-14*sin(t*5)), 16-93*t, 29, s, MOON, a*ease(t/.39), t)
            lantern(b, x, h, 22-12*u, GILT if t < .28 else MORI, a*(1-.71*u), -.16*s)
    elif name in ("regrets", "thief"):
        lost = name == "thief"
        spin(b, t, DISTORT if lost else MIST, 81, 0, 2, -.59, .70, 12)
        for j in range(6 if not lost else 4):
            v = t-.045*(j%3)
            w = pressure(v, -.04, .21, .53, .83)
            angle = (j*TAU/(4 if lost else 6))+.39+3.2*v
            x, y = polar(89-39*ease(v/.54) if lost else 49+32*u, angle)
            paper(b, x, y*.85, angle if lost else .63*angle, 47 if lost else 39, MOON if lost else SILK, w)
            if lost:
                bead(b, x-5, y*.85+13+17*t, 8-3*t, CRIMSON, w)
    elif name == "winter":
        # A violet sickle sinks into dark leaves at the feet.
        for j in range(2):
            sweep(b, arc(0, 4, 85-14*j, 69, -1.7, 1.48, -.16+j*pi), t-.05*j, CROW, 26-9*j)
        for j in range(9):
            v = t-.037*(j%4)
            x, y = (-1)**j*(31+41*abs(sin(j*5+2*v))), -76+(111+16*cos(j))*ease(v/.70)
            leaf(b, x, y, j+4.5*v, 23+9*cos(j), MOON if j%3 else RUST, pressure(v, -.09, .19, .57, .86))
        ripple(b, t, CROW, 37)
    else:
        water = name == "drowned"
        if water:
            ground(b, t, *TEAL, 36)
            fragments(b, t, 109, WATER, 23, (0, 33), .95)
        else:
            spin(b, t, NIGHT, 87, 0, 3, -.55, .73, 15)
        for j in range(4):
            s = (-1)**j
            v = t-.079*(j%3)
            x = s*(62+12*sin(7*v+j))
            y = (32 if water else 45)-98*ease(v/.6)+17*(j%3)
            if water:
                y += 12
            if j > 1:
                x = -.68*x
                y = 30-44*ease(v/.55)
            wisp(b, x, y, 35-j*3, s, SPIRIT if water else GHOST,
                 pressure(v, -.03, .24, .51, .82), t)


def fear(b, name, t):
    a, u = pressure(t, -.04, .12, .51, .90), ease(t/.44)
    if name == "obsidian":
        # A mirror fractures first. Facets split off at different angles.
        for i in range(8):
            angle = .17 + i*.78 + .17*cos(i*2)
            p, q = polar(16, angle), polar(53, angle+.18)
            path = [p, polar(38, angle-.21), q, polar(61, angle-.02), polar(94, angle+.08)]
            thread(b, path, 11*(1-.62*u), GHOST, a)
            w = angle+.68*t*(-1)**i
            x, y = polar(42+27*u, angle)
            crystal(b, x, y, w+pi/2, 19+24*u, 15+3*sin(i), (0x080828, 0x191532, 0x523999, 0xE7CCFF), a)
        spray(b, t-.10, GHOST, -.22, 13, pi)
    elif name == "pulse":
        # A single throb breaks into a crooked line of small bloodstones.
        for s in (-1, 1):
            x = s*(25+42*u)
            y = (1-s)*7
            q = 13+34*sin(t*pi)
            line = [(s*5, y), (x*.57, y), (.83*x, y-q), (x, 35), (1.25*x, -23),
                    (1.39*x, 0), (s*109, 14)]
            thread(b, line, 21, RED, a)
            crystal(b, x*.72, y-q+5, s*.38, 48, 16, (INK, *CRIMSON), a)
            star(b, 1.25*x, -23, 15*a, RED[2], a, t)
        spin(b, t, CRIMSON, 78, 1, 3, -.09, .68, 10)
    elif name == "howl":
        # Moonlight streams along the leading edge. The sound catches up.
        for j in range(3):
            p = arc(9-j*19, -13+10*j, 79-12*j, 75-6*j, 1.08, -2.61, -.67)
            sweep(b, p, t-.076*j, MOON if not j else SKY, 31-8*j)
        spray(b, t, IVORY, -1.46, 9, 1.92)
    elif name == "roar":
        for j in range(3):
            v = t-.059*j
            w = pressure(v, -.05, .11, .40, .75)
            r = 29+69*ease(v/.43)
            for s in (-1, 1):
                curve = quad((-15, -83*s), (-2*r, s*19), (31, 44*s))
                thread(b, curve, 23-2*j, RUST if j else GILT, w)
                gilt(b, -r, -38*s, s*.58, 30, GILT, w)
        spray(b, t, AMBER, pi, 9, 1.4)
    else:
        rage = name == "rage"
        c = CRIMSON if rage else CROW
        # Long ivory tusks swing down, or a claw opens beneath each shoulder.
        for s in (-1, 1):
            h = -36+9*s if rage else 38-14*s
            for j in range(2 if rage else 3):
                x = s*(37+j*18)
                v = t-.068*j
                w = pressure(v, -.07, .13, .44, .79)
                line = quad((x, h), (s*(81+8*j), -h*.54),
                            (s*(43-23*u+13*j), -h*1.72))
                thread(b, line, 28-6*j, c, w)
                if rage:
                    thread(b, line[:30], 11, GILT, w)
                else:
                    bead(b, *line[4], 8, NIGHT, w)
            gilt(b, s*46, -70 if rage else 66, .33*s, 41*a, RED if rage else GHOST, a, .39)
        if rage:
            spray(b, t, GILT, -.62, 12, 2.53)
        else:
            spin(b, t, NIGHT, 90, 6, 3, -.79, .80, 11)


def shadow(b, name, t):
    a, u = pressure(t, -.05, .16, .47, .91), ease(t/.49)
    if name == "taint":
        ground(b, t, *DISTORT, 41)
        for i in range(6):
            s = (-1)**i
            v = t-.036*i
            x = s*(29+11*i)
            path = quad((s*17, 34), (x, -9), (x-s*24, -82+18*sin(i)))
            tip = trail(b, path, v, 19-i, DISTORT, a, .38)
            bead(b, *tip, 10*a, CROW, a)
        fragments(b, t, 619, CRIMSON, 15)
    elif name == "harvest":
        # The box opens. Crossing hooks follow its two hinged halves.
        for s in (-1, 1):
            x = (26+49*u)*s
            paper(b, x, 22*s, s*(.37-u*1.4), 63, DARK, a)
            line = [(s*f, g) for f, g in arc(0, 3, 86, 72, .85, -2.51, -.31)]
            sweep(b, line, t if s==1 else t-.12, CRIMSON, 29)
            trail(b, [(x*.87, y*.87) for x, y in line], t, 9, GILT, a)
    elif name == "mercy":
        for s in (-1, 1):
            x, y = s*(41+24*u), -61*s*(1-2*u)
            trail(b, quad((21*s, -77*s), (100*s, -4), (47*s, 75*s)), t, 21, NIGHT, a)
            mask(b, x, y, 43-9*t, IVORY if s==1 else MOON, a)
        spray(b, t, DISTORT, pi, 12, pi)
    elif name == "unlock":
        # Each blood-red key twists in its lock, then slips free.
        for s in (-1, 1):
            x, y = s*(51+23*u), -38+38*u*s
            turn = s*(.59-.93*u)
            def tooth(dx, dy):
                return x+dx*cos(turn)+dy*sin(turn), y+dy*cos(turn)-dx*sin(turn)
            thread(b, arc(x, y, 24, 23, -.42+4*t, 5.84+4*t), 16, CRIMSON, a)
            thread(b, [tooth(0, dy) for dy in (13, 35, 62, 87)], 16, GILT, a)
            for d in (61, 76):
                thread(b, [tooth(tx*s, d) for tx in (-5, 7, 23)], 14, RED, a)
            bead(b, x, y-2, 8*a, RED, a)
            bead(b, *tooth(14*s, 81), 9*a, CRIMSON, a)
        spray(b, t, RED, pi, 16, pi)
    elif name == "blood":
        for i in range(12):
            v = (t-.034*i)/.56
            w = pressure(v, -.06, .14, .73, .98)
            if w < .02:
                continue
            x, y = (i*73)%161-80-13*v, -67+144*v
            line = quad((x+16, y-36), (x, y-21), (x, y))
            thread(b, line, 17, CRIMSON, w)
            bead(b, x, y, 11, DISTORT if i%2 else RED, w)
        ripple(b, t-.16, CRIMSON)
    elif name == "castle":
        # Broken tilework rises along the bottom of a spectral battlement.
        ground(b, t, *DARK, 34)
        for s in (-1, 1):
            for j in range(3):
                x = (42+17*j)*s
                y = 32-(50+18*j)*ease((t-.047*j)/.42)
                rock(b, x, y+29, j+s*4*t, 37, DARK, a)
                rock(b, x, y, j+s*3*t, 31, MORI, a)
            wisp(b, s*54, 3-92*ease(t/.72), 32, s, DISTORT, a, t)
        fragments(b, t, 501, DARK, 15)


def bonds(b, name, t):
    a, u = pressure(t, -.06, .12, .51, .91), ease(t/.49)
    if name == "coil":
        # Scale plates slide along two overlapping loops of a coiling serpent.
        for j in range(2):
            angle = -1.86+3.2*t+j*pi
            line = arc(0, j*37-23, 97-29*u, 40, angle, angle+4.83, -.37+.43*j)
            thread(b, line, 30, JADE, a)
            for i in range(5, 46, 5):
                gilt(b, *line[i], angle+i*.099, 21, GOLD if i%2 else DARK, a, .56)
    elif name == "resin":
        # The flight is the native throw. Its heavy droplets stretch on impact.
        for j in range(8):
            w = j*TAU/8+.14*cos(j*9)
            x, y = polar(37+(37+12*cos(j))*u, w)
            y += 23*t*t
            path = quad(polar(11, w), polar(46, w+.32), (x, y))
            thread(b, path, 19-3*(j%3), HONEYSUCKLE, a)
            bead(b, x, y, 11+4*cos(j), AMBER, a)
        fragments(b, t, 643, GILT, 15, (0, 37), .81, .93)
    else:
        # The Mori spin a ray at a time. Pitch hangs in a sticky, sagging net.
        pitch = name == "pitch"
        c = HONEYSUCKLE if pitch else IVORY
        count = 6 if pitch else 9
        for j in range(count):
            w = j*TAU/count+.27+.1*sin(2*t+j)
            v = t-.026*j
            end = polar((96+8*cos(j))*ease((v+.16)/.42), w)
            thread(b, quad(polar(24, w), polar(59, w+.1), end), 11 if pitch else 7, c, a)
            for i in range(2):
                r = (49+28*i)*(1-.21*t)
                p, q = polar(r, w), polar(r, w+TAU/count)
                path = quad(p, (0.44*(p[0]+q[0]), .44*(p[1]+q[1])+(23 if pitch else 5)), q)
                thread(b, path, 13 if pitch else 7, c if not i else GILT if pitch else MORI, a)
                if pitch:
                    bead(b, *p, 7+i*3, AMBER, a)


def guests(b, name, t):
    a, u = pressure(t, -.08, .13, .52, .94), ease(t/.49)
    if name == "powder":
        # An ochre powder fan clears to a few falling flecks, never a haze.
        for j in range(3):
            sweep(b, quad((96, 24), (-8, -35*j), (-78-j*10, -52+j*41)), t-.04*j, GILT, 17)
        fragments(b, t, 141, BONE, 32, (0, 18), 1.18)
        spray(b, t, AMBER, pi, 10, 1.69)
    elif name == "takeo":
        for s in (-1, 1):
            p = quad((101, s*29), (-34, s*79), (-97, s*19))
            sweep(b, p, t-.045*(1+s), SKY if s>0 else GILT, 21)
        shaft(b, (-43-62*u, 23*u), pi-.15, 138, IVORY, a, True)
        spray(b, t, GILT, -pi, 11, .69)
    elif name == "twins":
        for s in (-1, 1):
            x = s*(67-22*sin(6*t+s*.38))
            y = 4+26*s*cos(5*t)
            thread(b, quad((13*s, -107), (x, -75), (x, y)), 7, GILT, a)
            lantern(b, x, y, 27, AMBER if s==1 else RED, a, s*(.42-.73*u))
        glints(b, t, GILT, 9)
    elif name == "poet":
        # A brush stroke and scattered poem slips fold into the wind.
        for j in range(2):
            sweep(b, arc(0, 0, 91, 59, 1.32+j*pi, -1.79+j*pi, -.67), t-.09*j, DARK, 21)
        for j in range(5):
            w = TAU*j/5-2*t
            x, y = polar(51+36*u, w)
            paper(b, x, .77*y, w-.91, 51-4*j, SILK, a)
    elif name == "stage":
        for s in (-1, 1):
            x = s*(48+22*u)
            # The backdrop slides down while its glass faces twist out.
            for j in range(3):
                tilt = s*(.06+t*1.8)+j*.16
                paper(b, x+s*(j-1)*16, -53+101*u+8*j, tilt, 61-6*j, GHOST if j==2 else SKY, a, False)
            wisp(b, x, 44-97*u, 28, s, NIGHT, a, t)
        fragments(b, t, 482, MOON, 17)
    elif name == "peace":
        ripple(b, t, AIR)
        for s in (-1, 1):
            for j in range(4):
                w = s*(.18+j*.27)
                v = t-.032*j
                x = (35+39*u)*s
                y = 36-67*u+23*j-16
                plume(b, x, y, w-pi/2, 51-5*j, IVORY if j<2 else AIR, pressure(v, -.02, .13, .40, .76))
        glints(b, t, GILT, 11)
    else:
        c = {"shinjo": SKY, "butcher": RUST, "lion": GILT, "hiro": SPIRIT}[name]
        angle = {"shinjo": -.68, "butcher": .47, "lion": -.22, "hiro": .21}[name]
        # A clean edge, a flaking blade, a charging mane and a polished return.
        line = arc(0, -26, 98 if name == "hiro" else 107, 73, .26, 3.25, angle)
        sweep(b, line, t, c, 29)
        trail(b, [(x*.93, y-18) for x, y in line], t+.05, 12, IVORY, a)
        if name == "butcher":
            for j in range(12):
                x, y = line[5+j*3]
                rock(b, x*.91, y-57*u*sin(j*.42), j+6*t, (14+5*cos(j))*a, c, a)
        elif name == "lion":
            for j in range(5):
                y = -91+j*34
                sweep(b, quad((99, y), (-30, .69*y+16), (-84, .81*y)), t-.036*j, AMBER, 12+j*2)
        elif name == "hiro":
            sweep(b, arc(0, 15, 97, 57, 3.17, 6.3, -.32), t-.19, IVORY, 18)
            glints(b, t, TEAL, 8)
        else:
            for j in range(6):
                x, y = line[3+j*7]
                leaf(b, x*.91, y*.89-20*u, j+t*4, 24, AIR, a)
        spray(b, t, c, pi+angle, 10, 1.16)


def songs(b, name, t):
    # Sound closes at the listener's shoulders, below the original text.
    a, u = pressure(t, -.05, .15, .60, .93), ease(t/.52)
    for s in (-1, 1):
        if name == "hum":
            for j in range(3):
                x = (98-41*u-14*j)*s
                path = quad((x*.68, -63+10*j), (x*1.35, -14), (x*.74, 54-9*j))
                thread(b, path, 17-3*j, TEAL if j==0 else NIGHT, a)
                gilt(b, x, -7+14*sin(t*10+j), pi/2, 23-4*j, IVORY, a)
        else:
            for j in range(2):
                path = [(s*(60+22*sin(i*.13+3*t+j*pi)), -71+2*i) for i in range(67)]
                trail(b, path, t+.04*j, 17, GOLD if j else DISTORT, a, .43, .26)
            gilt(b, s*61, -64+110*u, pi/2, 23+13*a, GILT, a, .63)


def projectile(b, name, t):
    p = sin(t*TAU)
    if name == "takeo":
        for s in (-1, 1):
            thread(b, quad((-64, 10*s), (6, s*(59+11*p)), (97, s*24)), 14, GILT)
        shaft(b, (-102, 5), pi-.045, 198, SKY, 1, True)
        plume(b, 36, 14*p-19, -.34+.21*cos(t*TAU), 77, IVORY, 1)
    elif name == "twins":
        thread(b, quad((-82, -61), (-25, -19), (96, 11)), 8, GILT)
        for s in (-1, 1):
            x, y = s*34+9*cos(t*TAU)-21, s*14*p+8
            thread(b, quad((x+14*p, -57), (x, -44), (x, y)), 9, RUST)
            lantern(b, x, y, 31, AMBER if s==1 else RED, 1, .41*p+s*.13)
            gilt(b, x+51, y, -.1, 23+8*p, GILT, .92)
    else:
        for j in range(5):
            x, y = j*34-69, 21*sin(j*2+t*6)
            paper(b, x, y, .41*cos(j+t*7), 70-4*j, SKY if j%2 else GHOST, 1, False)
        for s in (-1, 1):
            thread(b, quad((-101, -7*s), (0, s*(86+14*p)), (89, s*21)), 13, IVORY)


if __name__ == "__main__":
    requested = sys.argv[1:]
    for name, _, ms, width, frames, size in specs():
        if not requested or name in requested:
            flipbook(DEST, name, paint, ms, width, frames, size, generator="dusk_effects")
