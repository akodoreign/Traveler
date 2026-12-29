"""The key caps and pad buttons (resource/icon/vkicon.*): U_EC08.. keyboard and mouse, U_EE00.. pads; light and dark sets.

Drawn on 48 x 48 (64 x 48 for wide ones), as the game's own set was, so that every line of hints keeps its width."""
import json
import os

from emblems import DATA
from kit import *
from letters import text

_J = os.path.join(DATA, "..", "resource", "icon", "vkicon.json")
_K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vk_cells.json")
if not os.path.exists(_K):                                         # the cells of the engine's set, noted once
    json.dump({"%X" % e["cp"]: [e["w"], e["h"]] for e in json.load(open(_J))}, open(_K, "w"), sort_keys=True)
CELLS = {int(k, 16): v for k, v in json.load(open(_K)).items()}

LIGHT = dict(top=("#fffdf4", "#efe3c8"), side="#a98a5c", ink="#2a1c26", line="#4a3428", rim="#ffffff", soft="#b8a88c")
DARK = dict(top=("#4a4358", "#221c2c"), side="#0c0912", ink="#fff3d6", line="#0a0710", rim="#8d7fa8", soft="#7a7090")
RED = "#e23a34"


def fin(*q):
    """A thin dark edge and a soft shadow: the caps lie on any ground."""
    i = D.add('<filter id="%ID%" color-interpolation-filters="sRGB"><feOffset in="SourceAlpha" dx="0" dy="1.1" result="o"/><feGaussianBlur in="o" stdDeviation="0.8" result="b"/>'
              '<feFlood flood-color="#05020a" flood-opacity="0.6" result="x"/><feComposite in="x" in2="b" operator="in" result="s"/><feMerge><feMergeNode in="s"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    return '<g filter="url(#%s)">%s</g>' % (i, "".join(q))


def cap(S, x, y, w, h, rx=6.5, d=None):
    """A lacquer key: a darker lip below, the lit top."""
    if d:
        return p(d, S["side"], S["line"], 1.6, transform="translate(0,2.2)") + p(d, lin(*S["top"], a=80), S["line"], 1.6) + p(d, "none", S["rim"], 1, opacity=.55, transform="translate(0,.9)") * 0
    return r(x, y + 1.6, w, h, S["side"], S["line"], 1.6, rx=rx) + r(x, y, w, h - 2.4, lin(*S["top"], a=80), S["line"], 1.6, rx=rx) + r(x + 1.7, y + 1.7, w - 3.4, h - 5.8, "none", S["rim"], 1, rx=rx - 1.6, opacity=.6)


def keycap(S, legend, W, size=20, w=3.3, cx=None):
    wide = W > 48
    x0, wd = (4, 40) if not wide else (4, 56)
    body = cap(S, x0, 3.6, wd, 39.6)
    return fin(body) + text(legend, x0 + wd / 2, 22, size, S["ink"], w, gap=4.6, fit=wd - 13)


def disc_(S, col=None):
    return c(24, 25, 19.4, S["side"], S["line"], 1.6) + c(24, 23.2, 19.4, lin(*S["top"], a=80), S["line"], 1.6) + c(24, 23.2, 17.3, "none", S["rim"], 1, opacity=.55)


def round_(S, legend, col=None, size=20):
    return fin(disc_(S)) + (legend if legend.startswith("<") else text(legend, 24, 23.2, size, col or S["ink"], 3.8, fit=17))


ARW = {"up": "M0,-20.5L7.4,-12H3V-4.5H-3V-12H-7.4Z", }


def arrow(a, x=24, y=23.2, k=1.0):
    return p("M0,-23L8,-14H3.4V-6.5H-3.4V-14H-8Z", RED, "#5a0c10", 1.4, transform="translate(%s,%s) rotate(%d) scale(%s)" % (f(x), f(y), a, f(k)))


def stick(S, L_, a=None, press=False):
    s = fin(disc_(S)) + c(24, 23.2, 13.4, "none", S["soft"], 2.6)
    s += text(L_, 24, 23.6, 13.5, S["ink"], 4.0)
    if a is not None:
        s = fin(disc_(S)) + c(24, 23.2, 13.4, "none", S["soft"], 2.6) + text(L_, 24, 23.6, 13.5, S["ink"], 4.0) + arrow(a)
    if press:
        s += p("M0,10L8,1H3.4V-7H-3.4V1H-8Z", RED, "#5a0c10", 1.4, transform="translate(24,8.6) scale(.86)")
    return s


def dpad(S, on=None):
    d = "M17,4.5Q17,3 18.5,3H29.5Q31,3 31,4.5V16.5H43Q44.5,16.5 44.5,18V29Q44.5,30.5 43,30.5H31V42.5Q31,44 29.5,44H18.5Q17,44 17,42.5V30.5H5Q3.5,30.5 3.5,29V18Q3.5,16.5 5,16.5H17Z"
    s = fin(p(d, S["side"], S["line"], 1.6, transform="translate(0,1.4)"), p(d, lin(*S["top"], a=80), S["line"], 1.6))
    for i, a in enumerate((0, 180, 270, 90)):
        q = "M-5.8,-19H5.8V-9.5L0,-4L-5.8,-9.5Z"
        s += p(q, RED if on == i else "none", None, transform="translate(24,23.5) rotate(%d)" % a) if on == i else ""
        s += p("M0,-17L3.6,-12H-3.6Z", "#ffffff" if on == i else S["soft"], None, transform="translate(24,23.5) rotate(%d)" % a)
    return s


def shoulder(S, legend, left, W, trig=False):
    if W > 48:
        d = "M4,8H60V30Q60,40 50,40H18Q4,40 4,24Z" if left else "M4,8H60V24Q60,40 46,40H14Q4,40 4,30Z"
        cx, cy, fit = 32, 24, 34
    else:
        d = "M8,40V22Q8,4 26,4H40V34Q40,40 34,40Z" if left else "M40,40V22Q40,4 22,4H8V34Q8,40 14,40Z"
        cx, cy, fit = 24, 24, 21
    return fin(cap(S, 0, 0, 0, 0, d=d)) + text(legend, cx, cy, 16.5, S["ink"], 3.9, gap=5, fit=fit)


def mouse(S, part=None, wheel=None):
    d = "M24,3.4Q38,3.4 38,18V29Q38,44 24,44Q10,44 10,29V18Q10,3.4 24,3.4Z"
    s = p(d, lin(*S["top"], a=80), S["line"], 1.6)
    if part in ("l", "r"):
        s += p("M23.2,4.2Q10.8,4.6 10.8,18V21.5H23.2Z" if part == "l" else "M24.8,4.2Q37.2,4.6 37.2,18V21.5H24.8Z", RED, None)
    s += ln("M10.6,22H37.4M24,4V22", S["line"], 1.6) + r(20.4, 9, 7.2, 12.4, RED if part == "m" else S["soft"], S["line"], 1.4, rx=3.5)
    s = fin(s)
    if wheel:
        s += p("M0,-7.6L6,-.8H2.4V7H-2.4V-.8H-6Z", RED, "#5a0c10", 1.2, transform="translate(24,%s) rotate(%d)" % ((11.5, 0) if wheel == "up" else (30.5, 180)))
    return s


def shape(kind, col):
    return {"cross": ln("M16,15.2L32,31.2M32,15.2L16,31.2", col, 3.8), "circle": c(24, 23.2, 9.2, "none", col, 3.8), "square": r(15.4, 14.6, 17.2, 17.2, "none", col, 3.8, rx=1.4), "tri": p("M24,11.4L34.4,29.2H13.6Z", "none", col, 3.8),
            "menu": ln("M15.5,16.2H32.5M15.5,23.2H32.5M15.5,30.2H32.5", col, 3.4), "view": r(13.6, 14.6, 15, 11.4, "none", col, 2.8, rx=2) + r(19.4, 20.4, 15, 11.4, "none", col, 2.8, rx=2), "plus": ln("M24,13V33.4M13.8,23.2H34.2", col, 4.2), "minus": ln("M13.8,23.2H34.2", col, 4.2)}[kind]


KEYS = {0x08: "Bs", 0x09: "Tab", 0x0A: ["enter"], 0x10: ["shift"], 0x11: "Ctrl", 0x12: "Alt", 0x1B: "Esc", 0x20: ["space"], 0x21: ["P^"], 0x22: ["Pv"], 0x23: "End", 0x24: "Home", 0x25: ["left"], 0x26: ["up"], 0x27: ["right"], 0x28: ["down"], 0x2C: ",", 0x2D: "-", 0x2E: ".", 0x2F: "/",
        0x3A: ":", 0x3B: ";", 0x3C: "=", 0x5B: "[", 0x5C: ["Y="], 0x5D: "]", 0x6A: "*", 0x6B: "+", 0x7F: "Del", 0x96: "&", 0x97: "*", 0x98: ['"'], 0x99: "<", 0x9B: "Ins", 0x9E: ">", 0x9F: "{", 0xA0: "}", 0xC0: "`", 0xD4: "'", 0xE7: "@", 0xE8: ":", 0xE9: "^", 0xEA: "$", 0xEC: "!", 0xEE: "(", 0xEF: "#", 0xF0: "+", 0xF1: ")", 0xF2: "_"}
KEYS.update({0x30 + i: str(i) for i in range(10)})
KEYS.update({0x41 + i: chr(0x41 + i) for i in range(26)})
KEYS.update({0x70 + i: "F%d" % (i + 1) for i in range(12)})
MOUSE = {0xFA: ("l", None), 0xFB: ("r", None), 0xFC: ("m", None), 0xFE: (None, "down"), 0xFF: (None, "up")}

COL = {"A": ("#2c9a3c", "#6cdc6a"), "B": ("#c42a2a", "#ff6a5a"), "X": ("#2466cc", "#6aa8ff"), "Y": ("#c98a08", "#ffd84a")}
PS = {"cross": ("#4a68c8", "#8aa8ff"), "circle": ("#d03848", "#ff7a80"), "square": ("#b04a9c", "#f08ad8"), "tri": ("#12927e", "#4ae0c4")}


def touch(S):
    return fin(p("M6,8H58Q60,8 60,10V32Q60,40 52,40H12Q4,40 4,32V10Q4,8 6,8Z", lin(*S["top"], a=80), S["line"], 1.6)) + "".join(c(x, y, 1.1, S["soft"], None) for x in range(12, 56, 5) for y in range(14, 38, 5))


def options(S):
    return fin(r(19, 20, 10, 23, lin(*S["top"], a=80), S["line"], 1.6, rx=5)) + ln("M12,6H36M12,11H36", INK, 5.2) + ln("M12,6H36M12,11H36", "#fff3d6" if S is DARK else "#ffffff", 2.4)


def pad(i, kind, dark):
    """i = the button's place in the engine's list (BTN_*), kind 0 Xbox, 1 PlayStation, 2 Switch."""
    S = DARK if dark else LIGHT
    W = CELLS[0xEE00 + kind * 0x60 + dark * 0x30 + i][0]
    if i < 4:
        return dpad(S, i)
    if i == 4:
        return (round_(S, shape("menu", S["ink"])), touch(S), round_(S, shape("plus", S["ink"])))[kind]
    if i == 5:
        return (round_(S, shape("view", S["ink"])), options(S), round_(S, shape("minus", S["ink"])))[kind]
    if i in (6, 7):
        return stick(S, "LR"[i - 6], press=True)
    if i in (8, 9):
        return shoulder(S, (("LB", "RB"), ("L1", "R1"), ("L", "R"))[kind][i - 8], i == 8, W)
    if 10 <= i <= 13:
        if kind == 1:
            n = ("cross", "circle", "square", "tri")[i - 10]
            return round_(S, shape(n, PS[n][dark]))
        n = "ABXY"[i - 10]
        return round_(S, n, COL[n][dark] if kind == 0 else None)
    if i in (14, 15, 40, 41):
        return shoulder(S, (("LT", "RT"), ("L2", "R2"), ("ZL", "ZR"))[kind][i % 2], i % 2 == 0, W)
    if 32 <= i < 40:
        return stick(S, "LR"[(i - 32) // 4], (0, 180, 270, 90)[(i - 32) % 4])
    if i in (42, 43):
        return stick(S, "LR"[i - 42])
    if i == 44:
        return dpad(S)
    return None


from letters import A as _A  # noqa: E402
_A["shift"] = (20, "M10,1L1,11H6V15H14V11H19ZM6,20H14")

ICONS, SIZES = {}, {}
for _cp, (_w, _h) in CELLS.items():
    _n = "U_%X" % _cp
    SIZES[_n] = (_w, _h)
    if _cp < 0xEE00:
        _o, _S = _cp & 0xFF, DARK if _cp >= 0xED00 else LIGHT
        if _o in MOUSE:
            ICONS[_n] = lambda S=_S, q=MOUSE[_o]: mouse(S, *q)
        else:
            ICONS[_n] = lambda S=_S, L_=KEYS[_o], w=_w: keycap(S, L_, w, 20 if len(L_) == 1 else 17)
    else:
        _q = _cp - 0xEE00
        if pad(_q % 0x60 % 0x30, _q // 0x60, _q % 0x60 // 0x30) is None:
            raise SystemExit("no drawing for %X" % _cp)
        ICONS[_n] = lambda q=_q: pad(q % 0x60 % 0x30, q // 0x60, q % 0x60 // 0x30)
