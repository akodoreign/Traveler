"""The drawing kit of the Traveler icons: colours, gradients, the ink-and-gold finish, frames.

Every icon is drawn on a 128 x 128 sheet. An OBJECT (a sword, a tea bowl) is flat shapes put through the `obj` finish: one
ink line around the whole thing, light from the upper left, shade at the lower right, a soft shadow. An EMBLEM (one or two
light colours) sits on a frame: a round mon for techniques, a rounded lacquer tile for conditions, a tortoiseshell hexagon
for callings and traits."""
import math

INK = "#17101c"
# three-step ramps: light, body, dark
R = {
    "steel": ("#fbfdff", "#bccadb", "#64738c"), "dsteel": ("#b9c4d6", "#5f6c82", "#2c3446"), "iron": ("#8e97a8", "#4c5364", "#23273a"),
    "gold": ("#fff0b4", "#e2ac45", "#8f5a1c"), "brass": ("#ffe39a", "#c98f3a", "#6f4418"), "bronze": ("#e7b27a", "#a5673a", "#54301d"),
    "copper": ("#ffc39a", "#cc6a3d", "#6d2d1d"), "silver": ("#ffffff", "#c9d3e2", "#74809a"),
    "wood": ("#e9b980", "#a86a3a", "#5a3220"), "dwood": ("#a8744c", "#66402a", "#341f18"), "pale": ("#fbe9c4", "#d9b57c", "#93683c"),
    "bamboo": ("#f3e7a0", "#bfae55", "#71702f"), "straw": ("#ffe9a6", "#dcb257", "#8a6428"),
    "red": ("#ff8a6a", "#cf2f2f", "#6d1022"), "crimson": ("#f2566a", "#a3142f", "#4a0a1e"), "orange": ("#ffc27a", "#ec7a2c", "#93371a"),
    "yellow": ("#fff2a0", "#f2c230", "#a86a14"), "green": ("#a8e27a", "#4a9c3f", "#1c5230"), "leaf": ("#c9f07a", "#69b33a", "#27602c"),
    "jade": ("#d2ffdc", "#4fc487", "#17694f"), "teal": ("#9ff2e0", "#2ba79a", "#0f5560"), "sky": ("#dcf5ff", "#6fbfe8", "#2b6a9c"),
    "blue": ("#8fc4ff", "#2f6fd0", "#173474"), "navy": ("#6c86c4", "#2c3f7a", "#131b40"), "violet": ("#dcb2ff", "#8a4fd0", "#40207a"),
    "purple": ("#c79aec", "#6c3aa6", "#321858"), "pink": ("#ffe0ea", "#f293b4", "#a8486f"), "black": ("#6f6880", "#322c3e", "#14101b"),
    "white": ("#ffffff", "#e6e2ea", "#9c96ac"), "paper": ("#fffaea", "#efe0ba", "#b59a68"), "cream": ("#fffdf2", "#f6e8c4", "#c3a26a"),
    "grey": ("#d5d6df", "#8d90a0", "#4a4c5e"), "stone": ("#cfd0cc", "#8b8d8c", "#474a50"), "stone_": ("#e4e4dc", "#9a9c98", "#5a5e62"), "bone": ("#fffbe8", "#e2d5b0", "#94825c"),
    "skin": ("#ffe3c4", "#eeb88c", "#a8694c"), "hide": ("#d8a678", "#8f5b38", "#4a2b1e"), "fur": ("#c9a078", "#7e573c", "#3d2820"),
    "shadow": ("#8d74c4", "#3b2a66", "#120b26"), "blood": ("#ff6a5c", "#b0101f", "#4c0514"), "ice": ("#ffffff", "#a9e2ff", "#3f8ac4"),
    "flesh": ("#ffb09a", "#d9605a", "#7a2436"), "earth": ("#d9b083", "#94653c", "#4a2e1f"), "fire": ("#fff0a0", "#ff8a26", "#c42417"),
    "water": ("#c6f0ff", "#3c9be8", "#173f94"), "air": ("#eafff6", "#7fd6c4", "#2c7f86"), "void": ("#e6c6ff", "#7d46c8", "#24104e"),
}
CLAN = {"crab": "navy", "crane": "sky", "dragon": "green", "lion": "yellow", "phoenix": "orange", "scorpion": "crimson",
        "unicorn": "purple", "mantis": "teal", "imperial": "jade", "monk": "straw"}


class Defs:
    def __init__(self):
        self.items, self.n = {}, 0

    def add(self, body):
        """body holds %ID% where its id goes; the same definition is kept once."""
        if body not in self.items:
            self.n += 1
            self.items[body] = "d%d" % self.n
        return self.items[body]


D = Defs()


def f(v):
    s = "%.2f" % v
    return s.rstrip("0").rstrip(".") if "." in s else s


def lin(*cols, a=60, o=None):
    """A gradient across the shape's own box; a = the direction in degrees (0 right, 90 down)."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    n = len(cols)
    st = "".join('<stop offset="%s" stop-color="%s"%s/>' % (f(o[i] if o else i / max(1, n - 1)), col[:7],
                 ' stop-opacity="%s"' % f(int(col[7:], 16) / 255) if len(col) == 9 else "") for i, col in enumerate(cols))
    k = 0.5 * (abs(c) + abs(s))
    return "url(#%s)" % D.add('<linearGradient id="%%ID%%" x1="%s" y1="%s" x2="%s" y2="%s">%s</linearGradient>' % (
        f(.5 - c * k), f(.5 - s * k), f(.5 + c * k), f(.5 + s * k), st))


def rad(*cols, cx=.38, cy=.32, r=.75, o=None):
    n = len(cols)
    st = "".join('<stop offset="%s" stop-color="%s"%s/>' % (f(o[i] if o else i / max(1, n - 1)), col[:7],
                 ' stop-opacity="%s"' % f(int(col[7:], 16) / 255) if len(col) == 9 else "") for i, col in enumerate(cols))
    return "url(#%s)" % D.add('<radialGradient id="%%ID%%" cx="%s" cy="%s" r="%s">%s</radialGradient>' % (f(cx), f(cy), f(r), st))


def m(name, a=60):
    """A material: the ramp of that name (or a ready colour)."""
    if name is None or name == "none" or name[0] in "#u":
        return name or "none"
    return lin(*R[name], a=a)


def ball(name):
    return rad(*R[name])


# ------------------------------------------------------------------------------------------------ shapes
def p(d, fill="none", s=INK, w=2.4, **k):
    """A path. s = the line's colour (None: no line)."""
    ex = "".join(' %s="%s"' % (a.replace("_", "-"), f(v) if isinstance(v, float) else v) for a, v in k.items())
    st = ' stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round"' % (m(s), f(w)) if s else ""
    return '<path d="%s" fill="%s"%s%s/>' % (d, m(fill), st, ex)


def ln(d, s=INK, w=2.4, **k):
    return p(d, "none", s, w, **k)


def c(x, y, r, fill, s=INK, w=2.4, ry=None, **k):
    ex = "".join(' %s="%s"' % (a.replace("_", "-"), f(v) if isinstance(v, float) else v) for a, v in k.items())
    st = ' stroke="%s" stroke-width="%s"' % (m(s), f(w)) if s else ""
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"%s%s/>' % (f(x), f(y), f(r), f(ry or r), m(fill), st, ex)


def r(x, y, w_, h, fill, s=INK, w=2.4, rx=0, **k):
    ex = "".join(' %s="%s"' % (a.replace("_", "-"), f(v) if isinstance(v, float) else v) for a, v in k.items())
    st = ' stroke="%s" stroke-width="%s" stroke-linejoin="round"' % (m(s), f(w)) if s else ""
    return '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"%s%s/>' % (f(x), f(y), f(w_), f(h), f(rx), m(fill), st, ex)


def poly(pts, close=True):
    return "M" + "L".join("%s,%s" % (f(x), f(y)) for x, y in pts) + ("Z" if close else "")


def smooth(pts, close=True, k=0.5):
    """A soft curve through the points (Catmull-Rom)."""
    n = len(pts)
    out = "M%s,%s" % (f(pts[0][0]), f(pts[0][1]))
    for i in range(n if close else n - 1):
        a, b, c_, d = pts[(i - 1) % n if close else max(0, i - 1)], pts[i], pts[(i + 1) % n], pts[(i + 2) % n if close else min(n - 1, i + 2)]
        out += "C%s,%s %s,%s %s,%s" % tuple(f(v) for v in (b[0] + (c_[0] - a[0]) * k / 3 * 1.0, b[1] + (c_[1] - a[1]) * k / 3,
                                                          c_[0] - (d[0] - b[0]) * k / 3, c_[1] - (d[1] - b[1]) * k / 3, c_[0], c_[1]))
    return out + ("Z" if close else "")


def star(cx, cy, n, r1, r2, a0=-90):
    return poly([(cx + (r1 if i % 2 == 0 else r2) * math.cos(math.radians(a0 + i * 180 / n)),
                  cy + (r1 if i % 2 == 0 else r2) * math.sin(math.radians(a0 + i * 180 / n))) for i in range(2 * n)])


def petals(cx, cy, n, r_, w, a0=-90, notch=0.0):
    """n petals around a centre: r_ = their length, w = half width (degrees-free, in units)."""
    out = ""
    for i in range(n):
        a = math.radians(a0 + i * 360 / n)
        ca, sa = math.cos(a), math.sin(a)
        def q(u, v):
            return "%s,%s" % (f(cx + ca * u - sa * v), f(cy + sa * u + ca * v))
        out += "M%sC%s %s %sL%sL%sC%s %s %sZ" % (q(0, 0), q(r_ * .35, -w * 1.1), q(r_ * .75, -w * 1.25), q(r_ * .97, -w * .45),
                                                q(r_ * (1 - notch), 0), q(r_ * .97, w * .45), q(r_ * .75, w * 1.25), q(r_ * .35, w * 1.1), q(0, 0))
    return out


def g(*parts, t=None, **k):
    ex = "".join(' %s="%s"' % (a.replace("_", "-"), f(v) if isinstance(v, float) else v) for a, v in k.items())
    return "<g%s%s>%s</g>" % (' transform="%s"' % t if t else "", ex, "".join(parts))


def clip(shape, *parts):
    """The parts, cut to a path."""
    i = D.add('<clipPath id="%%ID%%"><path d="%s"/></clipPath>' % shape)
    return '<g clip-path="url(#%s)">%s</g>' % (i, "".join(parts))


def shine(d, w=3.0, o=.75, col="#ffffff"):
    return p(d, "none", col, w, opacity=o)


def glow(cx, cy, r_, col, o=.9):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(cx), f(cy), f(r_), rad(col + "%02x" % int(o * 255), col + "%02x" % int(o * 110), col + "00", cx=.5, cy=.5, r=.5))


# ------------------------------------------------------------------------------------------------ finishes
def _finish(ink, hi, sh, drop, line=INK, rim=None):
    """The `obj` filter as real SVG filter steps."""
    s = ('<filter id="%ID%" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB">'
         '<feMorphology in="SourceAlpha" operator="erode" radius="1.4" result="core"/>'
         '<feOffset in="core" dx="2.6" dy="2.8" result="a"/><feComposite in="core" in2="a" operator="out" result="b"/>'
         '<feGaussianBlur in="b" stdDeviation="0.9" result="b2"/><feFlood flood-color="#fffaf0" flood-opacity="' + f(hi) + '" result="w"/>'
         '<feComposite in="w" in2="b2" operator="in" result="h0"/><feComposite in="h0" in2="core" operator="in" result="hi"/>'
         '<feOffset in="SourceAlpha" dx="-3.4" dy="-4" result="d"/><feComposite in="SourceAlpha" in2="d" operator="out" result="e"/>'
         '<feGaussianBlur in="e" stdDeviation="1.6" result="e2"/><feFlood flood-color="#1c0c2c" flood-opacity="' + f(sh) + '" result="k"/>'
         '<feComposite in="k" in2="e2" operator="in" result="s0"/><feComposite in="s0" in2="SourceAlpha" operator="in" result="sh"/>'
         '<feMorphology in="SourceAlpha" operator="dilate" radius="' + f(ink) + '" result="fat"/>'
         '<feFlood flood-color="' + line + '" result="i"/><feComposite in="i" in2="fat" operator="in" result="ink"/>')
    if rim:
        s += ('<feMorphology in="fat" operator="dilate" radius="1.1" result="fat2"/><feFlood flood-color="' + rim + '" flood-opacity="0.5" result="ri"/>'
              '<feComposite in="ri" in2="fat2" operator="in" result="rim"/>')
    s += ('<feOffset in="fat" dx="1.2" dy="3" result="m"/><feGaussianBlur in="m" stdDeviation="2.4" result="m2"/>'
          '<feFlood flood-color="#05020a" flood-opacity="' + f(drop) + '" result="x"/><feComposite in="x" in2="m2" operator="in" result="shadow"/>'
          '<feMerge><feMergeNode in="shadow"/>' + ('<feMergeNode in="rim"/>' if rim else "") +
          '<feMergeNode in="ink"/><feMergeNode in="SourceGraphic"/><feMergeNode in="sh"/><feMergeNode in="hi"/></feMerge></filter>')
    return s


def obj(*parts, ink=1.9, hi=.6, sh=.38, drop=.55, rim="#ffe9bd"):
    i = D.add(_finish(ink, hi, sh, drop, rim=rim))
    return '<g filter="url(#%s)">%s</g>' % (i, "".join(parts))


def part(*parts, ink=1.6, hi=.5, sh=.3):
    """A piece inside an object that wants its own ink line and light."""
    i = D.add(_finish(ink, hi, sh, .25))
    return '<g filter="url(#%s)">%s</g>' % (i, "".join(parts))


def soft(*parts, blur=2.0, o=1.0):
    i = D.add('<filter id="%%ID%%"><feGaussianBlur stdDeviation="%s"/></filter>' % f(blur))
    return '<g filter="url(#%s)" opacity="%s">%s</g>' % (i, f(o), "".join(parts))


# ------------------------------------------------------------------------------------------------ frames
GOLD = "url(#gold)"


def _gold():
    return lin("#fff3c0", "#e9b850", "#a06a22", "#f3cf74", a=60, o=(0, .4, .75, 1))


def mon(col, *emblem, rim="gold", dark=False):
    """A technique: a round lacquer disc with a gold (or silver) rim."""
    a, b, d = R[col]
    edge = _gold() if rim == "gold" else lin(*R[rim], R[rim][0], a=60, o=(0, .45, .8, 1))
    body = rad(b, d, "#0d0814", cx=.4, cy=.3, r=.95, o=(0, .62, 1)) if not dark else rad(d, "#0d0814", cx=.4, cy=.3, r=.9)
    return obj(c(64, 64, 57, edge, None), c(64, 64, 49.5, body, INK, 2.0),
               p("M22,54A43,43 0 0 1 106,54A60,34 0 0 1 22,54Z", lin("#ffffff66", "#ffffff08", a=90), None), hi=.35, sh=.3, ink=2.2) + emb(*emblem)


def tile(col, *emblem, rim=None, dark=False, badge=None):
    """A condition: a rounded lacquer tile. rim: gold = a stance, violet = a gift of the Void. badge: up / down."""
    a, b, d = R[col]
    body = lin(b, d, a=70) if not dark else lin(R[col][2], "#120c18", a=70)
    edge = {None: lin(a, b, a=60) if not dark else lin("#8d8398", "#3a3342", a=60), "gold": _gold(), "violet": lin("#f6d8ff", "#b46cf0", "#7a35c4", "#e6b8ff", a=60)}[rim]
    w = 6.5 if rim else 4
    s = obj(r(7, 7, 114, 114, edge, None, rx=26), r(7 + w, 7 + w, 114 - 2 * w, 114 - 2 * w, body, INK, 1.8, rx=26 - w * .7),
            p("M%s,46V%sQ%s,%s %s,%sH%sQ%s,%s %s,%sV46Q64,62 %s,46Z" % tuple(f(v) for v in (9 + w, 26 + w, 9 + w, 9 + w, 26 + w, 9 + w, 102 - w, 119 - w, 9 + w, 119 - w, 26 + w, 9 + w)),
              lin("#ffffff55", "#ffffff06", a=90), None), hi=.3, sh=.3, ink=2.0) + emb(*emblem)
    if badge:
        up = badge == "up"
        q = "M0,-11L11,3H5V11H-5V3H-11Z" if up else "M0,11L11,-3H5V-11H-5V-3H-11Z"
        s += obj(c(101, 101, 21, "green" if up else "red", None), p(q, "#ffffff", None, transform="translate(101,101)"), ink=3.0, hi=.5, sh=.3, rim=None)
    return s


def kikko(col, *emblem, solid=False):
    """A calling (solid gold) or a trait: a tortoiseshell hexagon."""
    def hx(q):
        return poly([(64 + q * math.cos(math.radians(a)), 64 + q * math.sin(math.radians(a))) for a in range(-90, 270, 60)])
    a, b, d = R[col]
    return obj(p(hx(60), _gold(), None), p(hx(52), rad(b, d, "#0d0814", cx=.45, cy=.3, r=.9), INK, 2.0),
               p(hx(46), "none", "#ffe9a8" if solid else a, 1.6, opacity=.55 if solid else .28), hi=.4, sh=.3, ink=2.2) + emb(*emblem)


def emb(*parts):
    """The finish of an emblem: a dark edge and a small shadow so it stands off its frame."""
    if not parts:
        return ""
    i = D.add('<filter id="%ID%" color-interpolation-filters="sRGB"><feMorphology in="SourceAlpha" operator="dilate" radius="1.7" result="f"/>'
              '<feGaussianBlur in="f" stdDeviation="0.5" result="f1"/><feFlood flood-color="#0c0612" flood-opacity="0.8" result="k"/>'
              '<feComposite in="k" in2="f1" operator="in" result="i"/><feOffset in="f" dx="1.5" dy="3" result="o"/><feGaussianBlur in="o" stdDeviation="2" result="o2"/>'
              '<feFlood flood-color="#05020a" flood-opacity="0.55" result="q"/><feComposite in="q" in2="o2" operator="in" result="s"/>'
              '<feMerge><feMergeNode in="s"/><feMergeNode in="i"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    return '<g filter="url(#%s)">%s</g>' % (i, "".join(parts))


def doc(body, w=128, h=128, title=""):
    """The finished SVG text; clears the definitions for the next one."""
    global D
    defs = "".join(b.replace("%ID%", i) for b, i in D.items.items())
    D.items, D.n = {}, 0
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="%s" height="%s"><title>%s</title><defs>%s</defs>%s</svg>\n'
            % (f(w), f(h), f(w), f(h), title.replace("&", "and").replace("<", ""), defs, body))
