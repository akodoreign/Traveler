"""Weapons. Each is drawn lying along +x (butt at 0, point near 136) and laid corner to corner."""
from kit import *

LAY = "translate(17,111) rotate(-45) scale(.955)"


def lay(*parts, t="", under="", over=""):
    return under + obj(g(*parts, t=LAY + t)) + over


def tsuka(x0, x1, wrap="navy", w=5.6, cap="gold"):
    """A sword's grip: ray skin under a crossed silk wrap, a cap at the end."""
    out = r(x0, -w, x1 - x0, 2 * w, wrap, rx=2.5)
    n = max(2, int((x1 - x0 - 6) / 9))
    st = (x1 - x0 - 5) / n
    for i in range(n):
        x = x0 + 5 + st * (i + .5)
        out += p("M%s,0L%s,%sL%s,0L%s,%sZ" % (f(x - 3.4), f(x), f(-w * .62), f(x + 3.4), f(x), f(w * .62)), "#fbf1da", None)
    return out + r(x0 - 2.5, -w - .8, 6.5, 2 * w + 1.6, cap, rx=2.2, w=2)


def tsuba(x, kind="iron", h=13, deco=""):
    return r(x - 3.2, -h, 6.4, 2 * h, kind, rx=3.2, w=2.2) + deco


def blade(x0, x1, w=6.4, bow=9, metal="steel", hamon="#ffffff", spine=None, wave=True, line=2.2):
    """A single-edged blade that curves back toward its spine."""
    L = x1 - x0
    d = "M%s,%sQ%s,%s %s,%sQ%s,%s %s,%sQ%s,%s %s,%sZ" % tuple(f(v) for v in (
        x0, -w, x0 + L * .55, -w * .98, x1, -bow - w * .95, x1 - L * .03, -bow + w * .1, x1 - L * .11, -bow * .72 + w * .82,
        x0 + L * .5, w * 1.12, x0, w))
    out = p(d, lin(R[metal][0], R[metal][1], R[metal][1], a=90, o=(0, .6, 1)), INK, line)
    if spine:
        out += clip(d, p("M%s,%sQ%s,%s %s,%s" % tuple(f(v) for v in (x0, -w + 1, x0 + L * .55, -w * .9, x1, -bow - w * .8)), "none", spine, w * .95))
    if hamon:
        n = 9
        pts = []
        for i in range(n + 1):
            t = i / n
            base = w * .62 - bow * .80 * t ** 2.3
            pts.append((x0 + L * .93 * t, base + (1.3 if i % 2 else -1.1) * (1 if wave else 0) * (w / 6.4)))
        edge = "M%s,%sQ%s,%s %s,%sL%s,%s" % tuple(f(v) for v in (x0, w, x0 + L * .5, w * 1.12, x1 - L * .11, -bow * .72 + w * .82, x1, -bow - w * .9))
        out += clip(d, p(smooth(pts, False) + "L%s,%sL%s,%sZ" % (f(x1), f(w * 2), f(x0), f(w * 2)), hamon, None, opacity=.9)) + p(d, "none", INK, line)
    out += clip(d, p("M%s,%sQ%s,%s %s,%s" % tuple(f(v) for v in (x0 + 3, -w * .32, x0 + L * .5, -w * .34, x1 - L * .14, -bow * .78 - w * .1)), "none", R[metal][2], 1.5, opacity=.55))
    return out


def katana(wrap="navy", guard="iron", metal="steel", hamon="#ffffff", spine=None, cap="gold", x0=1, hilt=40, x1=137, w=5.7, bow=13, wave=True, deco="", **k):
    return lay(blade(hilt + 8, x1, w, bow, metal, hamon, spine, wave), r(hilt + 3, -w - .4, 7, 2 * w + .8, "gold", rx=1, w=1.8),
               tsuka(x0, hilt, wrap, cap=cap), tsuba(hilt + 1, guard), deco, **k)


def tanto(wrap="crimson", guard="gold", metal="steel", spine=None, x0=16, hilt=48, x1=122, w=7.6, bow=5, plain=None, hamon="#ffffff", deco="", **k):
    if plain:
        grip = r(x0, -7, hilt - x0 + 4, 14, plain, rx=4) + ln("M%s,-6V6M%s,-6V6" % (f(x0 + 7), f(hilt - 3)), R["gold"][1], 2.6) + shine("M%s,-3.6H%s" % (f(x0 + 11), f(hilt - 8)), 1.8, .5)
    else:
        grip = tsuka(x0, hilt, wrap, 6.4) + (tsuba(hilt + 1, guard, 11.5) if guard else r(hilt - 1.5, -8, 5, 16, "gold", rx=1.5, w=2))
    return lay(blade(hilt + 4, x1, w, bow, metal, hamon, spine, False), grip, deco, **k)


def shaft(col="wood", x0=0, x1=112, w=3.6, rings=(), ring="gold", butt="iron"):
    out = r(x0, -w, x1 - x0, 2 * w, lin(*R[col], a=90), rx=w)
    if butt:
        out += r(x0 - 2, -w - .9, 9, 2 * w + 1.8, butt, rx=2, w=2)
    for x in rings:
        out += r(x, -w - .7, 5, 2 * w + 1.4, ring, rx=1.4, w=1.8)
    return out


def leafblade(x0, x1, w, metal="steel", jade=False, line=2.2):
    L = x1 - x0
    d = "M%s,%sQ%s,%s %s,%sQ%s,%s %s,0Q%s,%s %s,%sQ%s,%s %s,%sZ" % tuple(f(v) for v in (
        x0, -w * .45, x0 + L * .12, -w, x0 + L * .32, -w, x0 + L * .72, -w * .8, x1, x0 + L * .72, w * .8, x0 + L * .32, w, x0 + L * .12, w, x0, w * .45))
    return (p(d, lin(R[metal][0], R[metal][1], R[metal][2], R[metal][1], a=90, o=(0, .46, .54, 1)), INK, line)
            + (p("M%s,0L%s,%sL%s,0L%s,%sZ" % tuple(f(v) for v in (x0 + L * .16, x0 + L * .32, -w * .42, x1 - L * .2, x0 + L * .32, w * .42)), "jade", INK, 1.4) if jade
               else ln("M%s,0H%s" % (f(x0 + 3), f(x1 - 6)), "#ffffff", 1.6, opacity=.85)))


def tassel(x, col, n=5, L=20, spread=9, y=3):
    out = ""
    for i in range(n):
        t = (i - (n - 1) / 2) / ((n - 1) / 2)
        out += p("M%s,%sQ%s,%s %s,%sQ%s,%s %s,%sZ" % tuple(f(v) for v in (
            x - 3, y - 2, x - 5 + t * spread * .7, y + L * .5, x - 6 + t * spread * 1.5, y + L - abs(t) * 3, x + 2 + t * spread, y + L * .45, x + 4, y - 2)), col, INK, 1.5)
    return out


def yari(col="wood", metal="steel", jade=False, cross=0, tas=None, rings=(20, 84), ring="gold", x1=138, blade_w=8.6, head=96):
    parts = []
    if tas:
        parts += [tassel(head - 6, tas, 6, 25, 10), tassel(head - 6, tas, 4, -20, 8, -3)]
    if cross:
        q = cross
        parts.append(p("M%s,-5Q%s,%s %s,%sQ%s,%s %s,-4V4Q%s,%s %s,%sQ%s,%s %s,5Z" % tuple(f(v) for v in (
            head, head + 1, -q * .55, head + 11, -q, head + 12, -q * .5, head + 9, head + 12, q * .5, head + 11, q, head + 1, q * .55, head)), lin(*R[metal], a=20), INK, 2.2))
        if jade:
            parts += [c(head + 7, -q * .5, 2.6, "jade", INK, 1.2), c(head + 7, q * .5, 2.6, "jade", INK, 1.2)]
    parts += [leafblade(head + 1, x1, blade_w, metal, jade), shaft(col, -2, head, 3.8, rings, ring), r(head - 7, -5.4, 11, 10.8, ring, rx=2, w=2)]
    return lay(*parts)


def naginata(col="orange", metal="steel"):
    b = blade(0, 48, 7.4, 15, metal)
    return lay(shaft(col, -2, 88, 4, (18, 66), "gold"), g(b, t="translate(90,0)"), r(80, -5.6, 12, 11.2, "gold", rx=2, w=2), p("M90,-12Q97,-8 97,0Q97,8 90,12Q87,6 87,0Q87,-6 90,-12Z", "gold", INK, 2), tassel(80, "red", 5, 20, 8))


def tetsubo(col="wood", stud="iron", grip="black", w=10.5, band="iron", tip=134, extra="", head=52):
    d = "M%s,-5.5L%s,%sQ%s,%s %s,%sQ%s,0 %s,%sQ%s,%s %s,%sL%s,5.5Z" % tuple(f(v) for v in (
        head - 10, head + 8, -w * .82, tip - 6, -w * 1.12, tip - 3, -w * .95, tip + 5, tip - 3, w * .95, tip - 6, w * 1.12, head + 8, w * .82, head - 10))
    s = p(d, lin(*R[col], a=90))
    for i, x in enumerate((head + 14, head + 28, head + 42, head + 56, head + 70)):
        if x > tip - 6:
            break
        for y in ((-w * .98, 0, w * .98) if i % 2 == 0 else (-w * .5, w * .5)):
            q = 4.4 if abs(y) < w * .6 else 3.9
            s += c(x, y, q, ball(stud), INK, 1.8)
    s += r(head + 3, -w * .9, 5.5, w * 1.8, band, rx=2, w=2)
    s += r(4, -5, head - 4, 10, lin(*R[grip], a=90), rx=3)
    for x in range(12, head - 4, 8):
        s += ln("M%d,-4.6L%d,4.6" % (x, x + 5), R["gold"][1] if grip == "black" else INK, 1.8)
    return lay(s, r(0, -7, 8, 14, band, rx=3, w=2.2), extra)


def bo(col="pale", rings=(), ring="iron", caps="iron", extra="", w=5):
    s = r(-4, -w, 142, 2 * w, lin(*R[col], a=90), rx=w) + shine("M12,%sH122" % f(-w * .45), 1.8, .55)
    if caps:
        s += r(-5, -w - 1, 18, 2 * w + 2, caps, rx=3, w=2) + r(121, -w - 1, 18, 2 * w + 2, caps, rx=3, w=2)
    for x in rings:
        s += r(x, -w - .8, 6, 2 * w + 1.6, ring, rx=1.5, w=1.8)
    return lay(s, extra)


def yumi(col="bamboo", wrap="crimson", bind="dwood", big=False, string="#fff6dc", arrow=None, glowcol=None, w=8.5):
    """The Japanese bow: long above the grip, short below, tips curling forward."""
    top, bot = ((101, 10), (20, 107)) if not big else ((108, 6), (12, 114))
    d = "M%d,%d C%d,%d 60,34 47,62 C38,82 34,96 %d,%d" % (top[0], top[1], top[0] - 14, top[1] - 4, bot[0], bot[1])
    d = "M%s,%sC92,%s 44,24 34,62C28,86 30,98 %s,%s" % (top[0], top[1], top[1] + 1, bot[0], bot[1])
    s = ln("M%s,%sL%s,%s" % (top[0] - 2, top[1] + 2, bot[0] + 3, bot[1] - 3), string, 2.6)
    s += ln(d, INK, w + 4.4) + ln(d, R[col][1], w) + ln(d, R[col][0], w * .35, opacity=.8, transform="translate(-1.6,-1.4)")
    n = [(80, 15), (59, 27), (44, 42), (32, 72), (29, 92)] if bind else []
    for i, (x, y) in enumerate(n):
        a = (-28, -38, -56, -76, -88)[i]
        s += r(-3, -w * .62, 6, w * 1.24, bind, INK, 1.6, rx=1.4, transform="translate(%s,%s) rotate(%s)" % (x, y, a))
    s += r(-9, -w * .72, 18, w * 1.44, wrap, INK, 2, rx=3, transform="translate(36.5,56) rotate(-66)")
    a = ""
    if arrow:
        a = g(r(-6, -2.2, 92, 4.4, "pale", rx=2, w=1.8), p("M84,-7.5L106,0L84,7.5L88,0Z", arrow, INK, 2), p("M-8,-8H8L14,-1.5H-2ZM-8,8H8L14,1.5H-2Z", "white", INK, 1.6), t="translate(24,40) rotate(38)")
    return (glow(64, 60, 60, glowcol, .55) if glowcol else "") + obj(s, a)


def fist(sleeve="orange", light=None):
    """Bare hands: a closed fist, knuckles to the right, its wrist wrapped."""
    s = r(12, 58, 34, 42, sleeve, rx=6) + ln("M22,59V99M32,59V99", INK, 2)
    s += p("M44,50Q44,40 55,38L92,34Q112,34 114,52L115,84Q114,104 94,105L58,106Q44,104 43,92Z", "skin")
    for i, y in enumerate((35, 52, 69, 86)):
        s += r(76, y, 40 - (i == 3) * 5, 18, "skin", INK, 2.3, rx=8.5)
    s += p("M50,46Q60,30 80,38Q94,44 90,56Q84,64 72,60Q66,72 54,70", "skin", INK, 2.4)
    return (glow(76, 64, 62, light, .7) if light else "") + obj(s)


def claws(metal="steel", strap="dwood", light=None):
    s = ""
    for i, (x, y) in enumerate(((46, 34), (62, 26), (78, 28), (93, 38))):
        s += p("M%s,%sQ%s,%s %s,%sQ%s,%s %s,%sZ" % tuple(f(v) for v in (x - 6, 66, x - 6, y + 4, x + 14, y - 18, x + 6, y + 14, x + 6, 66)), lin(*R[metal], a=30), INK, 2.3)
    s += r(34, 60, 66, 20, "iron", rx=7) + "".join(c(x, 70, 3, "gold", INK, 1.3) for x in (45, 59, 73, 88))
    s += p("M38,78H96L88,116H46Z", strap) + ln("M42,90H93M44,103H90", R["gold"][1], 3)
    return (glow(70, 40, 54, light, .8) if light else "") + obj(s) + (bolt(98, 74, .62) if light else "")


def bolt(x=64, y=64, k=1.0, col="yellow"):
    return obj(p("M8,-44L-26,8H-4L-14,44L26,-10H4L18,-44Z", col, INK, 2 / max(k, .3), transform="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k))), ink=2.2)


def kama(metal="steel"):
    s = shaft("dwood", 6, 116, 4.6, (22, 34), "gold", "iron")
    return lay(s, p("M104,4Q110,40 74,62Q58,70 44,66Q70,52 78,34Q84,18 92,3Z", lin(*R[metal], a=30)), r(92, -8, 18, 15, "iron", rx=3), shine("M99,12Q98,38 70,56", 2, .7))


def musket():
    s = p("M0,8Q-3,-4 10,-6L48,-6L54,-5H120V6H58L48,8L26,14Q12,24 0,22Z", "wood") + r(44, -11, 94, 9, "dsteel", rx=3) + r(130, -13, 8, 13, "brass", rx=2, w=2)
    for x in (70, 96, 116):
        s += r(x, -12, 5, 19, "brass", rx=1.4, w=1.8)
    s += ln("M52,7Q58,20 66,8", "gold", 4) + p("M50,-10L42,-24L50,-26L58,-11Z", "brass", INK, 2) + c(45, -26, 4, "fire", INK, 1.6)
    return lay(s)


def bokken():
    d = "M2,-5.4Q60,-7 104,-10Q124,-13 139,-20Q136,-8 124,-3Q90,7 2,6Z"
    return lay(p(d, lin(*R["wood"], a=90)), clip(d, ln("M36,-1Q90,-1 130,-13", "#6d4124", 1.8, opacity=.6), ln("M8,2Q60,4 100,-1", "#ffe0b0", 1.6, opacity=.6)),
               r(34, -7.6, 5.5, 14.6, "dwood", rx=2, w=2), ln("M8,-5L14,6M18,-5L24,6M28,-5L33,5", "#6d4124", 1.8))


SPARK = "M0,-15Q2,-2 15,0Q2,2 0,15Q-2,2 -15,0Q-2,-2 0,-15Z"


def spark(x, y, k=1.0, col="#ffffff"):
    return obj(p(SPARK, col, None, transform="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k))), ink=1.4, drop=.2, sh=0, rim=None)


def hare(x, y, k=1.0, col="gold"):
    return p("M-14,4Q-14,-5 -4,-5Q2,-6 5,-9L2,-20Q8,-18 9,-10L12,-19Q16,-14 13,-7Q18,-4 17,0Q14,3 10,3L6,9H0L-2,5Q-6,10 -13,9Z", col, INK, 1.8 / k, transform="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k)))


def rope_ring(x, col):
    return ln("M%s,-6L%s,6" % (f(x), f(x + 5)), col, 3)


BONE = "".join(p("M%d,-13Q%d,-24 %d,-21Q%d,-15 %d,-11Z" % (x, x + 4, x + 14, x + 7, x + 9), "bone", INK, 1.8) + p("M%d,13Q%d,24 %d,21Q%d,15 %d,11Z" % (x, x + 4, x + 14, x + 7, x + 9), "bone", INK, 1.8) for x in (64, 84, 104))

def tetsubo_flat():
    """A club as a white line on a plan."""
    return ln("M10,118L52,76", "#ffffff", 7) + p("M46,70L84,14Q104,6 116,26L58,82Z", "none", "#ffffff", 5) + "".join(c(x, y, 5, "#ffffff", None) for x, y in ((66, 62), (78, 46), (92, 30)))


ICONS = {
    "W100": lambda: katana("dwood", "iron", cap="iron"),
    "W110": lambda: katana("blue", "brass"),
    "W121": lambda: katana("green", "gold", deco=ln("M8,6Q2,18 12,24M10,6Q14,16 22,22", R["gold"][1], 2.6)),
    "W131": lambda: katana("sky", "silver", cap="silver", hamon="#dff4ff"),
    "W134": lambda: katana("violet", "gold", cap="gold"),
    "W139": lambda: katana("orange", "gold", bow=18, w=5.6, hilt=38, deco=ln("M12,6Q20,20 34,12", R["red"][1], 3)),
    "W143": lambda: katana("white", "gold", bow=6, w=5.6, wave=False, deco=ln("M12,6Q20,20 34,12", R["gold"][1], 3), over=spark(106, 44, .8)),
    "W148": lambda: katana("dwood", "jade", spine=R["jade"][1]),
    "W151": lambda: katana("black", "gold", hamon="#bfe2ff", over=bolt(98, 84, .5)),
    "W155": lambda: katana("black", "dsteel", metal="ice", hamon=None, w=3.3, bow=9, cap="silver", under=glow(76, 52, 46, "#a9e2ff", .5)),
    "W156": lambda: katana("black", "gold", spine=R["jade"][1], hamon="#d8ffe6", cap="jade", over=spark(100, 60, .7, "#c8ffdc")),
    "W157": lambda: katana("crimson", "gold", over=obj(hare(84, 88, 1.55))),
    "W158": lambda: katana("navy", "iron", metal="dsteel", hamon="#9fc4ff", cap="iron", w=8, over=spark(104, 40, .7, "#a8ccff")),
    "W141": lambda: katana("sky", "gold", metal="ice", hamon="#ffffff", under=glow(72, 56, 62, "#8fd6ff", .8), over=spark(98, 50, .95) + spark(62, 44, .5)),
    "W130": lambda: tanto("sky", "gold", x0=8, hilt=40, x1=130, w=7.6, bow=8, under=glow(78, 50, 58, "#ffe9a0", .85), over=spark(100, 46, 1.0) + spark(72, 34, .5)),
    "W133": lambda: tanto("sky", "silver", x0=8, hilt=40, x1=128, w=7.2, bow=8),
    "W136": lambda: bokken(),
    "W107": lambda: tanto("jade", "gold"),
    "W112": lambda: tanto(plain="black"),
    "W102": lambda: tanto(plain="bronze", x0=22, hilt=58, x1=114, w=5.4, bow=2),
    "W145": lambda: tanto(plain="crimson", x0=22, hilt=58, x1=114, w=5.4, bow=2, over=spark(92, 84, .55, "#ff9a9a")),
    "W124": lambda: tanto("navy", "iron", spine=R["jade"][1]),
    "W137": lambda: tanto("jade", "gold", metal="jade", hamon="#eafff0", over=spark(98, 74, .6)),
    "W140": lambda: tanto("black", "crimson", w=5, x1=128, bow=4),
    "W147": lambda: tanto("green", "bronze", metal="dsteel", hamon="#d8e4f4", w=9),
    "W150": lambda: tanto(plain="jade", w=6.6),
    "W146": kama,
    "W101": lambda: yari("wood", rings=(20,), ring="iron"),
    "W111": lambda: yari("black", blade_w=10.5, rings=(16, 56, 78)),
    "W116": lambda: yari("black", blade_w=10.5, jade=True, rings=(16, 56, 78), ring="jade"),
    "W122": lambda: yari("navy", cross=24, tas=None, rings=(18, 70)),
    "W123": lambda: yari("navy", cross=24, jade=True, rings=(18, 70), ring="jade"),
    "W127": lambda: yari("iron", metal="dsteel", cross=30, blade_w=9.5, rings=(18, 46, 74)),
    "W128": lambda: yari("iron", metal="dsteel", cross=30, blade_w=9.5, jade=True, rings=(18, 46, 74), ring="jade"),
    "W138": lambda: yari("dwood", tas="yellow", rings=(18, 60)),
    "W152": lambda: yari("pale", tas="violet", rings=(18, 60), blade_w=7.4),
    "W161": naginata,
    "W103": lambda: tetsubo("wood", "iron", "dwood"),
    "W113": lambda: tetsubo("dwood", "steel"),
    "W117": lambda: tetsubo("dwood", "jade"),
    "W120": lambda: tetsubo("dsteel", "gold", "navy", band="gold"),
    "W125": lambda: tetsubo("iron", "steel", "navy", w=12),
    "W126": lambda: tetsubo("iron", "red", "crimson", w=16.5, band="gold", head=46, tip=130),
    "W129": lambda: tetsubo("iron", "bone", "dwood", w=9.5, extra=BONE),
    "W104": lambda: yumi("bamboo", "dwood", "bronze"),
    "W114": lambda: yumi("straw", "crimson", "red"),
    "W132": lambda: yumi("black", "gold", "gold", big=True),
    "W135": lambda: yumi("teal", "gold", "yellow", big=True),
    "W149": lambda: yumi("wood", "purple", "gold", arrow="jade"),
    "W153": lambda: yumi("ice", "silver", "sky", big=True, string="#ffffff", glowcol="#b8d4ff"),
    "W105": lambda: bo("pale", caps=None, rings=(52, 78), ring="dwood"),
    "W115": lambda: bo("dwood", rings=(48, 82)),
    "W144": lambda: bo("wood", caps="gold", extra="".join(ln("M%d,-5Q%d,0 %d,5" % (x, x + 7, x), R["teal"][2], 3.4) for x in range(28, 112, 11))),
    "W154": lambda: bo("black", rings=(34, 58, 82, 102), ring="steel", caps="steel") + bolt(40, 40, .5) + bolt(92, 92, .4),
    "W106": fist,
    "W142": musket,
    "W159": claws,
    "W160": lambda: claws("ice", "navy", "#8fd0ff"),
}
