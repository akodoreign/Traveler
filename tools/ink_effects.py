"""Paint Traveler's contact effects as small native particle flipbooks.

    python -X utf8 -E tools/ink_effects.py [blade ...]
All paths are relative to this worktree. Requires Pillow only. Draw the full
motion offline so one quad is sufficient even for all the flying fragments.
"""
from math import atan2, cos, pi, sin
from pathlib import Path
from random import Random
import sys

from PIL import Image, ImageDraw

EFX = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/resource/efx/rt"
CONTACT = EFX / "contact"
# Author in a 256-unit square with the contact at zero. No runtime post pass.
SIZE, FRAMES, SUPERSAMPLE = 192, 18, 2
INK, PAPER, SUN, COPPER = 0x11182F, 0xFFFEF2, 0xFFE585, 0xFE7932


def clamp(x):
    return min(1., max(0., x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def polar(r, a):
    return r * cos(a), r * sin(a)


def mix(a, b, t):
    return tuple(u + (v - u) * t for u, v in zip(a, b))


def quad(a, b, c, n=41):
    return [mix(mix(a, b, t), mix(b, c, t), t) for t in (i / (n-1) for i in range(n))]


def arc(x, y, rx, ry, a, b, tilt=0., n=51):
    points = []
    for i in range(n):
        w = a + (b - a) * i / (n - 1)
        u, v = rx * cos(w), ry * sin(w)
        points.append((x + cos(tilt)*u - sin(tilt)*v, y + sin(tilt)*u + cos(tilt)*v))
    return points


class Brush:
    def __init__(self, size=SIZE):
        self.size = size
        self.sheet = Image.new("RGBA", (size * SUPERSAMPLE,) * 2)
        self.pen = ImageDraw.Draw(self.sheet)
        self.scale = size * SUPERSAMPLE / 256

    def paint(self, points, rgb, opacity=1.):
        if opacity <= .002:
            return
        ink = (rgb >> 16, (rgb >> 8) & 255, rgb & 255, round(255 * clamp(opacity)))
        self.pen.polygon([((128+x)*self.scale, (128+y)*self.scale) for x, y in points], ink)

    def halo(self, pos, radius, color, opacity, ratio=1.):
        x, y = pos
        for i in range(36, 0, -1):
            r = radius * i / 36
            self.paint(arc(x, y, r, r*ratio, 0, 2*pi, n=36), color, opacity * (1-i/37)**2)

    def stroke(self, points, width, color, opacity=1., taper=.66):
        """A laid brush with two sharp ends and smooth variable pressure."""
        if len(points) < 3 or width < .14:
            return
        left, right = [], []
        for i, (x, y) in enumerate(points):
            p, q = points[max(0, i-1)], points[min(len(points)-1, i+1)]
            angle = atan2(q[1]-p[1], q[0]-p[0]) + pi/2
            dx, dy = polar(.5*width*max(0., sin(pi*i/(len(points)-1)))**taper, angle)
            left.append((x+dx, y+dy))
            right.append((x-dx, y-dy))
        self.paint(left+right[::-1], color, opacity)

    def shard(self, x, y, angle, length, w, color, opacity=1., shade=None):
        a, b = polar(length * .5, angle)
        u, v = polar(w * .5, angle + pi/2)
        p, q = (x-a, y-b), (x+a, y+b)
        self.paint([p, (x+u, y+v), q, (x-u, y-v)], color, opacity)
        if shade is not None:
            self.paint([p, q, (x-u, y-v)], shade, opacity)

    def finish(self):
        return self.sheet.resize((self.size, self.size), Image.Resampling.LANCZOS)


def cut(brush, path, t, width, accent, edge=PAPER, delay=0.):
    # Pull the fine edge ahead of the coloured shoulder, then lift the brush.
    t -= delay
    if t <= 0. or t >= .77:
        return
    tip = min(len(path), int(len(path)*(.48 + .52*ease(t/.20))))
    heel = int((len(path)-1)*ease((t-.11)/.57))
    part = path[heel:tip]
    opacity = 1-ease((t-.24)/.44)
    w = width*(.28+.72*opacity)
    # Keep the blue-black edge on the trailing side. The shoulder dissolves
    # more quickly than the white filament inside it.
    brush.stroke(part, w*1.3, INK, opacity*.68)
    brush.stroke(part, w, accent, opacity*.89)
    brush.stroke(part[max(0, int(len(part)*.08)):], w*.42, edge, opacity)


def sparks(brush, t, seed, color, count, angle, fan, gravity=66., force=1.):
    rng = Random(seed)
    for i in range(count):
        a = angle + rng.uniform(-fan, fan) + (pi if i % 5 == 0 else 0)
        speed, life, start = rng.uniform(44, 106)*force, rng.uniform(.54, 1), rng.uniform(.02, .15)
        age = (t-start) / life
        if age <= 0. or age >= 1.:
            continue
        dx, dy = polar(speed, a)
        p = (2-age)*age
        x, y = dx*p, dy*p + gravity*age*age
        if max(abs(x), abs(y)) > 113:
            continue
        heading = atan2(dy*(1-age)+gravity*age, dx*(1-age))
        length = (26 if i % 3 == 0 else 16)*(1-age)**2 + 3
        thick = (4.7 if i % 4 == 0 else 2.6) * (1-.58*age)
        fade = 1-ease((age-.45)/.55)
        brush.shard(x, y, heading, length+3, thick+2.4, INK, fade*.73)
        brush.shard(x, y, heading, length, thick+.5, color if i % 3 else SUN, fade, PAPER)


def glint(brush, t, accent, angle, power=1.):
    p = (1-ease(t/.46)) * power
    for i, (length, w) in enumerate([(74, 15), (43, 10), (37, 6), (23, 6)]):
        a = angle + i * pi/2 + (0. if i < 2 else .64)
        brush.shard(0, 0, a, length*p, w*p, accent, p)
        brush.shard(0, 0, a, length*p*.80, w*p*.49, PAPER, p)


def contact(kind, t, size):
    b = Brush(size)
    if kind == "blade":
        b.halo((0, 0), 67, 0x69BFFF, .93*(1-ease(t/.51)))
        cut(b, quad((62,-97), (19,27), (-99,48)), t, 12, 0x45ADF5)
        cut(b, quad((74,-97), (47,4), (-43,31)), t, 4, 0x85EAFF, delay=.034)
        cut(b, quad((52,-74), (16,8), (-75,38)), t, 4, 0xA3E8FF, delay=.051)
        cut(b, quad((34,-16), (-12,41), (-84,57)), t, 3, 0x85DDFF, delay=.086)
        sparks(b, t, 45, 0x86E4FF, 17, -2.86, .98, 45)
        glint(b, t, 0xD2F8FF, -.92)
    elif kind == "spear":
        b.halo((0, 0), 62, 0x78CBEF, .75*(1-ease(t/.45)), .68)
        for i in range(2):
            a = t - .11*i
            if a <= 0.:
                continue
            r = 10 + 49*(1-(1-clamp(a/.66))**2)
            x = 6 - 38*a + 22*i
            cut(b, arc(x, 0, r*.28, r, -.45*pi, 1.53*pi, .19), a, 6-i*2, 0x76D9F0)
        cut(b, quad((109,-19), (13,-3), (-107,18)), t, 9, 0x92E6FB)
        cut(b, quad((81,-26), (-18,1), (-69,6)), t, 3, 0xCAF7FF, delay=.06)
        cut(b, quad((78,2), (32,3), (-80,18)), t, 3, 0x44ABC7)
        sparks(b, t, 19, 0x99EEFF, 13, pi, .47, 39)
        glint(b, t, 0xCCFCFF, -.17)
    elif kind == "knife":
        b.halo((0, 0), 50, 0x7C9DFF, .92*(1-ease(t/.44)))
        cut(b, quad((66,39), (18,-9), (-71,-43)), t, 12, 0x6AA6FF)
        cut(b, quad((38,-64), (-3,17), (-71,36)), t, 10, 0xCA9AFF, delay=.105)
        sparks(b, t, 931, 0xBE97FF, 14, -2.4, .81, 45, .82)
        glint(b, t, 0xACDCFF, .58, .82)
    elif kind in ("hammer", "blow"):
        heavy = kind == "hammer"
        b.halo((0, 0), 73, COPPER, .79*(1-ease(t/.60)))
        r = 23 + 69*(1-(1-t)**3)
        for i in range(5):
            a = i*2*pi/5 + .4
            cut(b, arc(0, 7, r, r*(.46 if heavy else .59), a, a+1.07, .10), t, 7, COPPER)
        if heavy:
            cut(b, quad((44,-92), (23,-2), (-26,51)), t, 17, 0xF09735)
            cut(b, quad((31,-89), (14,-9), (-24,41)), t, 4, 0xE76D39, delay=.036)
        sparks(b, t, 893, COPPER, 22 if heavy else 13, -2.24, 1.57, 97, 1.0 if heavy else .8)
        for i in range(9 if heavy else 5):
            x, y = polar((35+(i*19)%43) * (2-t)*t, 3.16+i*.37)
            b.shard(x, y+85*t*t, i+5*t, 14-9*t, 9-6*t, INK, 1-ease((t-.45)/.51), 0xB55924)
        glint(b, t, SUN, .97, 1.27 if heavy else .97)
    elif kind == "arrow":
        b.halo((0, 0), 55, 0x42CD9B, .87*(1-ease(t/.53)))
        for i in (-1, 1):
            cut(b, quad((111,-10), (40,28*i-8), (-27,4)), t, 7, 0x65DFCD)
            cut(b, quad((66,-10), (24,51*i), (-11,2)), t, 4, 0x73CFE1, delay=.054)
        cut(b, quad((98,-14), (17,-3), (-70,10)), t, 9, 0xA4FBE1)
        sparks(b, t, 404, 0x78FFDF, 15, -3.02, .77, 67)
        glint(b, t, 0x95FFD6, -.15)
    elif kind == "staff":
        b.halo((0, 0), 62, 0xFFE591, .69*(1-ease(t/.55)))
        for i in range(2):
            cut(b, arc(0, -15, 98-12*i, 25+21*i, 0., 1.83*pi, -.29), t, 11-3*i, 0xEFA347, delay=.08*i)
        sparks(b, t, 99, 0xE7B96B, 13, 3.42, 1.1, 62)
        glint(b, t, SUN, -.38, .95)
    elif kind == "guard":
        b.halo((0, 0), 68, 0x65ADFF, .68*(1-ease(t/.69)))
        for i in range(3):
            for d in (-1, 1):
                cut(b, quad((-8+11*i, d*(64-i*10)), (51-i*6, d*41), (38-i*6, 0)), t, 10-i*2, 0x81E6FA, delay=i*.04)
        sparks(b, t, 80, 0x78CAFF, 16, -.74, 1.69, 76, .81)
        glint(b, t, 0x92E4FF, 1.35, .86)
    elif kind == "miss":
        for i in range(3):
            y = i*11-19
            cut(b, quad((78, y+28), (-5, y-38), (-95, y-7)), t, 4-i, 0xABCDD5, delay=i*.066)
    elif kind == "flight":
        # A white-feathered shaft and the thin wake behind the nock.
        for i in (-1, 1):
            b.stroke(quad((114, i*9), (89, i*14), (-34, 0)), 4, 0x90F6E5, .65)
            b.paint([(21, 0), (44, 14*i), (67, 14*i), (48, 0)], INK)
            b.paint([(25, 0), (45, 11*i), (59, 11*i), (46, 0)], PAPER)
        b.paint([(-87, -5), (66, -5), (66, 5), (-87, 5)], INK)
        b.paint([(-87, -2), (65, -2), (65, 2), (-87, 2)], 0xFEB562)
        b.shard(-80, 0, 0, 56, 24, INK)
        b.shard(-80, 0, 0, 46, 18, 0x77BEBD, 1., PAPER)
    elif kind == "shatter":
        # A lacquered guard splits into individually spinning pieces with
        # exposed golden rims. Keep the centre hollow for the steel stroke.
        b.halo((0, 0), 73, 0xFFE9AE, .59*(1-ease(t/.5)))
        rng = Random(122)
        for i in range(12):
            a = i*pi/6 + .17
            lead = rng.uniform(.0, .12)
            p = clamp((t-lead)/.85)
            x, y = polar(37+rng.uniform(45, 65)*(2-p)*p, a)
            y += 61*p*p - 24*p
            size = 1-.73*p*p
            if abs(y) > 111:
                continue
            angle = a + rng.uniform(-3.4, 3.4)*p
            opacity = 1-ease((p-.47)/.53)
            def piece(xy):
                dx, dy = xy
                return (x+size*(dx*cos(angle)-dy*sin(angle)), y+size*(dy*cos(angle)+dx*sin(angle)))
            b.paint([piece(v) for v in [(-15, -6), (6, -11), (9, 8), (-9, 11)]], INK, opacity)
            b.paint([piece(v) for v in [(-12, -5), (4, -9), (6, 6), (-8, 9)]], 0x3973A5, opacity)
            b.paint([piece(v) for v in [(-13, -5), (5, -9), (-7, 8)]], 0x95EDF7, opacity)
            b.paint([piece(v) for v in [(3, -10), (8, -11), (9, 8), (4, 9)]], SUN, opacity)
        sparks(b, t, 91, SUN, 24, -pi*.5, pi, 65)
    elif kind == "glint":
        b.halo((0, 0), 99, 0xECFDFF, .92*(1-ease(t/.78)))
        glint(b, t*.42, 0x9BEAFF, -.45, 2.1)
    elif kind == "binding":
        # Two lengths of jade meet at the lock, pull taut and settle on
        # the smaller links worn by the actor once this stroke fades.
        take = ease(t/.31)
        settle = ease((t-.4)/.52)
        alpha = ease(t/.09)*(1-ease((t-.54)/.42))
        spread = 1-.63*settle
        b.halo((0, 0), 55*spread, 0x68FFD7, .8*alpha, .62)
        for side in (-1, 1):
            for i in range(5):
                x = side*((i+1)*17+44*(1-take))*spread
                y = (-.0021*x*x+side*(1-take)*16)*spread
                fade = alpha*(1-ease((abs(x)-88)/25))
                height = (8 if i%2==0 else 4.7)*spread
                tilt = -.0042*x
                for width, color in ((8,0x02362D),(5,0x44F8B4),(1.8,0xEDFFF6)):
                    points = arc(x,y,11.6*spread,height,0,pi if width<2 else 2*pi,tilt,n=23)
                    b.stroke(points,width*spread,color,fade,taper=0)
        seal = ease((t-.16)/.15)*alpha
        for radius,color in ((18,INK),(15,SUN),(11,0x8E281E),(6,0x67FFD7)):
            a=radius*spread
            b.paint([(-a,0),(0,-a),(a,0),(0,a)],color,seal)
    elif kind == "jade":
        for i in range(7):
            a = i*2*pi/7 + .31
            x, y = polar((52+29*(i%2)) * (1-(1-t)**3), a)
            alpha = (1-ease((t-.38)/.56))*ease(t/.12)
            y += 37*t*t
            b.shard(x, y, a+t, 33-23*t, 14-10*t, 0x003D34, alpha)
            b.shard(x, y, a+t, 28-23*t, 11-9*t, 0x27CA86, alpha, 0xC8FFCF)
    elif kind == "critical":
        # Broken arcs of gold leaf radiate from the blow. No screen flash.
        r = 18+82*(1-(1-t)**4)
        for i in range(6):
            a = i*pi/3 + .21*t
            cut(b, arc(0, 0, r, r*.85, a, a+.84, .16), t, 6, SUN)
            x, y = polar(r, a)
            b.shard(x, y*.85, a+t, 26*(1-t), 9*(1-t), COPPER, 1-ease(t), PAPER)
        sparks(b, t, 890, SUN, 24, -pi*.5, pi, 52)
    else:
        raise ValueError(kind)
    return b.finish()


def layer(name, path, frames, ms, width, *, additive=False, billboard=False):
    mods = []
    if frames > 1:
        mods.append(f'{{"classid":"ptcmod_texanime","frame":[0,{frames}]}},')
    if additive:
        # A second exposure of the same texture. Only the first part of the
        # cut catches the light. The low alpha keeps yellow terrain readable.
        mods.append('{"classid":"ptcmod_color","color":[-232,-211,-221,-232,-242,-256,-256]},')
    effects = "\n            ".join(mods)
    return f"""    with ParticleGroupData(){{
        name = "{name}"
        enabled = true
        aimtype = {int(billboard)}
        localcoord = true
        emitter = with ParticleEmitter(){{
            num = 1
            start = 0, start_spr = 0
            life = {ms}, life_spr = 0
        }},
        shapetype = 0
        shapedata = {{"axis":0,"r":0.0,"w":{width/2},"h":{width/2}}}
        texture = "/resource/efx/rt/{path}"
        color = 0xffffffff
        blendmode = 5
        blend = {5 if additive else 1}
        overlay = {0.1 if additive else 0.0}
        Ka = {"0x808080ff" if additive else "0xffffffff"}
        Ks = 0
        mod = [{effects}]
    }},
"""


def flipbook(folder, name, painter, ms, width, frames=FRAMES, size=SIZE, sheen=False, billboard=False,
             generator='ink_effects'):
    image = Image.new("RGBA", (frames*size, size))
    for k in range(frames):
        frame = painter(name, (k+.5)/frames, size)
        if frame.size != (size, size):
            raise ValueError(name)
        image.paste(frame, (k*size, 0))
    folder.mkdir(exist_ok=True, parents=True)
    image.save(folder / f"{name}.webp", quality=92, method=4)
    path = (folder / f"{name}.webp").relative_to(EFX).as_posix()
    groups = layer(name, path, frames, ms, width, billboard=billboard)
    if sheen:
        groups += layer("light", path, frames, ms, width, additive=True, billboard=billboard)
    data = f"""// Baked stroke, tools/{generator}.py
parentcoord <- false
currentgroup <- 0
prof <- {{}}
groups <- [
{groups}]
actions <- [{{"acttype":"emitall","time":0}}]
"""
    (folder / f"{name}.ptd").write_text(data, encoding="utf8", newline="\n")


# Duration in ms, world width in metres, frames, cell size.
HITS = {"blade": (485, 3.36, 18, 192), "spear": (445, 3.3, 16, 192),
        "knife": (385, 3.2, 15, 160), "hammer": (570, 3.6, 18, 192),
        "blow": (405, 2.9, 16, 160), "staff": (460, 3.37, 16, 192),
        "arrow": (375, 3.45, 15, 160), "miss": (350, 3.02, 14, 160),
        "guard": (500, 3.05, 16, 160), "jade": (555, 3.4, 16, 160), "binding": (680, 3.2, 18, 160),
        "critical": (625, 3.9, 18, 192), "glint": (165, .77, 8, 80),
        "flight": (180, 1.86, 1, 128), "shatter": (640, 3.75, 18, 192)}
LIT = {"blade", "spear", "knife", "hammer", "blow", "staff", "arrow", "guard"}


if __name__ == "__main__":
    for kind in sys.argv[1:] or HITS:
        flipbook(CONTACT, kind, contact, *HITS[kind], sheen=kind in LIT)
