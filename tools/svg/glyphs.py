"""The pictograms of the emblems: flat signs in one light colour, about -36..36 around 0, laid on a mon, a tile or a kikko.

G["name"](C, A): C = the colour, A = the accent (a second light colour; the same as C when none is given)."""
from shapes import *

K = "#1a0f20"                                                     # the dark of cut-out lines


def L(d, col, w=6, **k):
    return ln(d, col, w, **k)


def F(d, col, **k):
    return p(d, col, None, **k)


def dot(x, y, q, col, ry=None):
    return c(x, y, q, col, None, ry=ry)


def rot(s, a, x=0, y=0, k=1.0):
    return g(s, t="translate(%s,%s) rotate(%s) scale(%s)" % (f(x), f(y), f(a), f(k)))


def arc(q, a0, a1, x=0, y=0):
    big = 1 if abs(a1 - a0) > 180 else 0
    sw = 1 if a1 > a0 else 0
    P0 = (x + q * math.cos(math.radians(a0)), y + q * math.sin(math.radians(a0)))
    P1 = (x + q * math.cos(math.radians(a1)), y + q * math.sin(math.radians(a1)))
    return "M%s,%sA%s,%s 0 %d %d %s,%s" % (f(P0[0]), f(P0[1]), f(q), f(q), big, sw, f(P1[0]), f(P1[1]))


def ahead(q, a, col, size=11, x=0, y=0, sw=1):
    """An arrow head at the end of an arc."""
    ex, ey = x + q * math.cos(math.radians(a)), y + q * math.sin(math.radians(a))
    return rot(F("M%s,0L-3,-%sL-3,%sZ" % (f(size * 1.25), f(size), f(size)), col), a + 90 * sw, ex, ey)


# ---- weapons, lying corner to corner (blade up right)
def w_katana(C, A):
    return rot(F("M-16,-3.4Q16,-13 53,-6Q44,3.5 36,2.6Q10,-3.6 -16,4.4Z", C) + r(-20.5, -9, 5, 18.5, A, None, rx=2) + p("M-20,-3.6Q-34,-3 -49,3L-46.5,10.6Q-33,5 -20,4.6Z", A, None) + L("M-28,-3l3,7M-35,-2l3.4,7M-42,0l3.4,7", K, 1.9), -45, 0, 3)


def w_yari(C, A):
    return rot(r(-46, -2.6, 62, 5.6, A, None, rx=2.6) + F("M14,-5L24,-10L47,0L24,10L14,5Z", C) + r(8, -6, 7, 12, C, None, rx=2) + L("M22,0H38", K, 2), -45)


def w_tanto(C, A):
    return rot(F("M-6,-7H18Q32,-6 38,-1Q30,8 -6,7Z", C) + r(-12, -11, 6, 22, A, None, rx=2.5) + r(-38, -6, 27, 12, A, None, rx=4) + L("M-32,-5l5,10M-24,-5l5,10", K, 2.2), -45)


def w_tetsubo(C, A):
    return rot(F("M-10,-6L36,-13Q44,-12 44,0Q44,12 36,13L-10,6Z", C) + r(-44, -4.5, 36, 9, A, None, rx=4) + "".join(dot(x, y, 2.8, K) for x in (4, 18, 32) for y in (-5, 5)) + dot(-44, 0, 6, A), -45)


def w_bo(C, A):
    return rot(r(-47, -4, 94, 8, C, None, rx=4) + r(-47, -5, 13, 10, A, None, rx=3) + r(34, -5, 13, 10, A, None, rx=3) + r(-9, -5, 18, 10, A, None, rx=2), -45)


def w_yumi(C, A):
    return L("M-26,30Q-30,-26 28,-30", C, 7) + L("M-26,30L28,-30", A, 2.4) + rot(r(-40, -2, 62, 4, A, None) + F("M20,-8L38,0L20,8Z", C), 225, 6, 6, .0001) + rot(r(-30, -2, 52, 4.4, C, None, rx=2) + F("M20,-8L37,0L20,8Z", C) + F("M-34,-7H-24L-18,0L-24,7H-34L-28,0Z", A), 45 - 90, 2, 2)


def w_fist(C, A):
    return F("M-26,-8Q-28,-24 -16,-24Q-10,-32 -2,-26Q6,-32 12,-24Q22,-26 24,-14V4Q26,20 14,26V34H-16V26Q-28,18 -26,-8Z", C) + L("M-14,-20V-8M-1,-22V-8M12,-20V-8M-26,-5H10Q16,2 8,7H-6", K, 2.8)


def w_naginata(C, A):
    return rot(r(-46, -2.8, 62, 5.6, A, None, rx=2.6) + F("M14,-6Q34,-16 46,-18Q42,4 14,6Z", C) + r(9, -7, 6, 14, C, None, rx=2), -45)


def w_kama(C, A):
    return rot(r(-4, -26, 7, 60, A, None, rx=3) + F("M-6,-28H8V-18Q28,-16 34,8Q18,-6 -6,-12Z", C), 0)


def w_nodachi(C, A):
    return rot(F("M-22,-6Q12,-17 50,-10Q38,8 -22,7Z", C) + r(-28, -13, 6, 26, A, None, rx=2) + r(-46, -5, 19, 10, A, None, rx=3), -45)


# ---- strokes
def slash(x=0, y=0, a=0, k=1.0, C="#fff"):
    return rot(F("M-34,20Q-6,8 34,-24Q14,12 -34,20Z", C), a, x, y, k)


def blast(C, n=8, r1=34, r2=15):
    return F(star(0, 0, n, r1, r2), C)


def figure(C, x=0, y=0, k=1.0):
    return g(dot(4, -25, 8, C) + L("M2,-14L-5,6M-5,6L8,14L4,31M-5,6L-14,18L-28,18M1,-11L15,-3L24,-9M0,-11L-14,-6L-20,5", C, 6.6), t="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k)))


def drop(C, x=0, y=0, k=1.0):
    return g(F("M0,-20Q16,4 14,12Q11,24 0,24Q-11,24 -14,12Q-16,4 0,-20Z", C), t="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k)))


def flame_(C, A=None, k=1.0, x=0, y=0):
    s = F("M3,-36Q8,-17 21,-6Q32,8 21,24Q12,34 0,34Q-18,33 -24,17Q-26,0 -12,-10Q-11,0 -5,3Q-9,-18 3,-36Z", C)
    s += F("M1,2Q12,12 9,21Q6,28 0,28Q-9,27 -10,19Q-9,11 -3,8Q-2,12 0,13Q-2,7 1,2Z", A or K, opacity=.9)
    return g(s, t="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k)))


def cross(C, x, y, q=8, w=5):
    return F("M%s,%sh%sv%sh%sv%sh-%sv%sh-%sv-%sh-%sv-%sh%sZ" % tuple(f(v) for v in (x - w / 2, y - q, w, q - w / 2, q - w / 2, w, q - w / 2, q - w / 2, w, q - w / 2, q - w / 2, w, q - w / 2)), C)


def shield_(C, k=1.0, x=0, y=0, edge=None):
    return g(F("M0,-34L28,-24L26,6Q22,24 0,35Q-22,24 -26,6L-28,-24Z", C) + (p("M0,-25L20,-17.5L18.6,4Q16,17 0,25.5Q-16,17 -18.6,4L-20,-17.5Z", "none", edge, 3) if edge else ""), t="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k)))


def person(C, x=0, y=0, k=1.0):
    return g(dot(0, -20, 10, C) + F("M-18,30Q-20,-6 0,-7Q20,-6 18,30Z", C), t="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k)))


def skull_(C, k=1.0, x=0, y=0, eyes=K):
    return g(F("M0,-30Q27,-30 27,-4Q27,9 16,14L14,29H-14L-16,14Q-27,9 -27,-4Q-27,-30 0,-30Z", C) + dot(-11, -1, 7.4, eyes) + dot(11, -1, 7.4, eyes) + F("M0,7L-4,15H4Z", eyes) + L("M-6,21V29M0,21V29M6,21V29", eyes, 2.4), t="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k)))


def eye_(C, pupil=K, k=1.0, x=0, y=0):
    return g(F("M-36,0Q0,-34 36,0Q0,34 -36,0Z", C) + dot(0, 0, 12, pupil) + dot(4, -4, 3.6, C), t="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k)))


def hand_(C):
    return F("M-20,34V6L-30,-8Q-28,-16 -21,-12L-14,-3V-28Q-10,-34 -5,-28V-7H-3V-33Q2,-38 6,-33V-7H8V-29Q13,-34 17,-28V-2H19V-18Q24,-22 27,-17V10Q26,26 18,34Z", C)


def coin_(C, x=0, y=0, q=16):
    return dot(x, y, q, C) + r(x - q * .3, y - q * .3, q * .6, q * .6, K, None)


def paper_(C, x=0, y=0, k=1.0, a=0, w=20, h=30, lines=True):
    return rot(r(-w, -h, 2 * w, 2 * h, C, None, rx=2.5) + (L("".join("M%s,%sH%s" % (f(-w + 7), f(-h + 12 + i * 11), f(w - 7)) for i in range(int((2 * h - 12) / 11))), K, 3) if lines else ""), a, x, y, k)


def leaf_(C, a=0, x=0, y=0, k=1.0):
    return rot(F("M0,0Q16,-20 40,0Q16,20 0,0Z", C) + L("M4,0H30", K, 2.2), a, x, y, k)


def spiral(C, w=7, k=1.0):
    return g(L("M2,1Q-6,8 -11,0Q-14,-15 2,-17Q22,-15 20,6Q15,28 -10,24Q-33,16 -29,-10", C, w), t="scale(%s)" % f(k))


def mountain_(C, snow=None):
    return F("M-38,28L-12,-26L3,0L14,-14L38,28Z", C) + F("M-12,-26L-21,-8L-13,-12L-8,-6L-3,-10Z", snow or K)


def wave_(C, y=0):
    return F("M-38,%sQ-34,%s -10,%sQ14,%s 14,%sQ10,%s 2,%sQ8,%s -2,%sQ2,%s 38,%sV%sH-38Z" % tuple(f(v) for v in (y + 20, y - 26, y - 28, y - 28, y - 8, y - 16, y - 12, y - 2, y + 2, y + 18, y + 8, y + 28)), C)


def gust_(C, w=6):
    return L("M-36,-12H10Q26,-14 24,-27Q18,-38 8,-30M-36,2H24Q38,4 34,17Q26,26 18,18M-36,16H2Q14,18 10,29Q3,35 -4,29", C, w)


def bolt_(C, k=1.0, x=0, y=0):
    return g(F("M8,-36L-22,6H-3L-10,36L24,-9H5Z", C), t="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k)))


def ring_(C, k=1.0):
    """The Void: a brushed circle."""
    return g(F("M-4,-33A33,33 0 1 0 30,-13L22,-10A24,24 0 1 1 -2,-24Q6,-26 12,-23L17,-29Q8,-34 -4,-33Z", C), t="scale(%s)" % f(k))


def rocks(C):
    return F("M-32,6L-22,-14L-4,-10L-2,8L-16,18Z", C) + F("M4,-6L14,-28L32,-22L34,-4L18,4Z", C) + F("M-2,30L6,12L24,14L28,30L14,36Z", C)


def banner_(C, A):
    return r(-22, -36, 5.4, 74, A, None, rx=2.5) + F("M-17,-33H26L18,-14L26,6H-17Z", C)


def roots_(C):
    return L("M0,-34V6M0,-6Q-20,-2 -22,16Q-24,28 -34,32M0,0Q20,2 22,18Q24,30 34,32M0,6Q-6,20 -4,36M0,6Q10,16 8,34", C, 6.4)


def crown(C):
    return F("M-32,-14L-16,2L0,-26L16,2L32,-14L26,24H-26Z", C) + "".join(dot(x, y, 4.6, C) for x, y in ((-32, -17), (0, -29), (32, -17))) + L("M-22,16H22", K, 3)


def jaws(C):
    return F("M-34,-10Q0,-40 34,-10L26,-8L22,6L14,-8L8,4L0,-9L-8,4L-14,-8L-22,6L-26,-8Z", C) + F("M-30,14L-20,16L-16,4L-9,16L-3,6L4,16L10,5L17,16L22,8L30,14Q0,42 -30,14Z", C)


def clawmarks(C, n=3):
    return "".join(rot(F("M-3,-34Q8,-2 -3,36Q-13,-2 -3,-34Z", C), 24, (i - (n - 1) / 2) * 19, 0, 1 - abs(i - (n - 1) / 2) * .12) for i in range(n))


def note_(C, k=1.0, x=0, y=0):
    return g(L("M-10,22V-22L20,-30V14", C, 6) + L("M-10,-14L20,-22", C, 6) + dot(-17, 22, 10, C, 8) + dot(13, 14, 10, C, 8), t="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k)))


def bubble(C, inside=""):
    return F("M-34,-28H34Q38,-28 38,-22V10Q38,16 34,16H4L-14,34L-12,16H-34Q-38,16 -38,10V-22Q-38,-28 -34,-28Z", C) + inside


def wing_(C):
    return F("M-32,28Q-34,-18 6,-32Q24,-36 36,-32Q34,-24 24,-20Q30,-18 30,-14Q24,-6 14,-6Q20,-4 18,2Q10,8 2,7Q6,10 3,14Q-10,22 -20,18Q-26,20 -32,28Z", C)


def tower(C):
    return F("M-30,-26H-18V-18H-6V-26H6V-18H18V-26H30V-8H26V32H-26V-8H-30Z", C) + L("M-26,6H26M-26,18H26M-8,-6V6M10,-6V6M0,6V18M-16,18V31M16,18V31", K, 2.4)


def zz(C):
    return F("M-30,-4H-4V3L-20,24H-4V32H-32V25L-16,4H-30Z", C) + F("M2,-22H22V-16L11,0H22V7H0V1L11,-15H2Z", C) + F("M22,-36H36V-32L29,-22H36V-17H21V-21L28,-31H22Z", C)


def sun_(C, A):
    return dot(0, 0, 16, A) + "".join(rot(F("M20,-5L37,0L20,5Z", C), a) for a in range(0, 360, 45))


def moon_(C):
    return F("M10,-33A34,34 0 1 0 32,16A28,28 0 0 1 10,-33Z", C)


def helm(C):
    return F("M-24,8Q-26,-22 0,-24Q26,-22 24,8Q0,-6 -24,8Z", C) + F("M-6,-6Q-28,-12 -32,-36Q-14,-28 -5,-18ZM6,-6Q28,-12 32,-36Q14,-28 5,-18Z", C) + F("M-26,12Q0,-2 26,12L34,30Q20,34 16,22Q0,12 -16,22Q-20,34 -34,30Z", C)


def tornado(C):
    return "".join(L("M%d,%dQ%d,%d %d,%d" % (-w + d, y, d, y + 9, w + d, y), C, 7) for w, y, d in ((32, -30, 0), (24, -16, 3), (17, -2, -2), (10, 12, 2), (4, 25, 0)))


def hourg(C):
    return F("M-22,-34H22V-27Q22,-10 6,0Q22,10 22,27V34H-22V27Q-22,10 -6,0Q-22,-10 -22,-27Z", C) + F("M-13,-20H13Q9,-9 0,-4Q-9,-9 -13,-20ZM-14,27Q-10,14 0,11Q10,14 14,27Z", K)


def spiderweb(C):
    return L("".join("M0,0L%s,%s" % (f(36 * math.cos(a)), f(36 * math.sin(a))) for a in [i * math.pi / 4 for i in range(8)]), C, 3.4) + "".join(p("M" + "Q".join(["%s,%s" % (f(q), "0")] + ["%s,%s %s,%s" % tuple(f(v) for v in (q * .78 * math.cos(b + math.pi / 8), q * .78 * math.sin(b + math.pi / 8), q * math.cos(b + math.pi / 4), q * math.sin(b + math.pi / 4))) for b in [i * math.pi / 4 for i in range(8)]]), "none", C, 3.2) for q in (13, 24, 34))


def fish_(C):
    return F("M-36,0Q-18,-22 8,-16Q20,-12 26,-4L38,-16Q34,0 38,16L26,4Q20,12 8,16Q-18,22 -36,0Z", C) + dot(-22, -4, 3.4, K) + L("M-10,-12Q-4,0 -10,12", K, 2.8)


def mask_(C, sad=False):
    return F("M0,-34Q28,-32 28,-6Q26,20 0,36Q-26,20 -28,-6Q-28,-32 0,-34Z", C) + F("M-20,-6Q-12,-12 -5,-4Q-12,0 -20,-6ZM20,-6Q12,-12 5,-4Q12,0 20,-6Z", K) + (L("M-9,18Q0,10 9,18", K, 4) if sad else F("M-12,12Q0,18 12,12Q8,24 0,24Q-8,24 -12,12Z", K))


def bird(C):
    return F("M-38,-12Q-18,-30 0,-8Q18,-30 38,-12Q22,-14 12,4L8,12Q0,18 -8,12L-12,4Q-22,-14 -38,-12Z", C) + F("M-7,12L-12,28L0,22L12,28L7,12Z", C)


def horse(C):
    return F("M-22,34Q-26,4 -8,-12L-6,-28L4,-20Q18,-18 24,-4L34,12Q34,20 24,20L10,12Q4,16 8,34Z", C) + dot(12, -6, 3, K) + L("M-8,-12Q-20,2 -18,26", K, 3)


def boat(C):
    return F("M-36,10H36L26,28H-26Z", C) + r(-3, -34, 5, 44, C, None) + F("M4,-32Q26,-20 28,4H4ZM-6,-24Q-22,-12 -24,4H-6Z", C)


def tent_arms(C):
    return L("M-30,34Q-34,4 -20,-8Q-8,-18 -16,-30M-6,36Q-12,10 2,0Q14,-10 4,-30M18,34Q10,18 22,6Q34,-6 26,-24", C, 7.4)


def anchor(C):
    return L("M0,-18V28M-14,-8H14M-28,10Q-24,30 0,30Q24,30 28,10", C, 6.6) + c(0, -26, 7, "none", C, 5) + F("M-36,14L-28,0L-20,14ZM36,14L28,0L20,14Z", C)


def rice(C):
    return F("M0,-32Q8,-32 14,-22L32,18Q34,30 24,30H-24Q-34,30 -32,18L-14,-22Q-8,-32 0,-32Z", C) + r(-11, 8, 22, 22, K, None)


def scales_(C):
    return L("M0,-32V28M-28,-20Q0,-28 28,-20M-14,30H14", C, 5.6) + F("M-38,6H-16Q-18,18 -27,18Q-36,18 -38,6ZM16,6H38Q36,18 27,18Q18,18 16,6Z", C) + L("M-28,-20L-37,6M-28,-20L-17,6M28,-20L17,6M28,-20L37,6", C, 2.8)


def bag_(C):
    return F("M-12,-20Q-20,-28 -16,-34Q0,-26 16,-34Q20,-28 12,-20Q34,2 30,20Q26,34 0,34Q-26,34 -30,20Q-34,2 -12,-20Z", C) + L("M-14,-18H14", K, 3.6)


def drum_(C, A):
    return F("M-28,-14V16Q0,32 28,16V-14Z", C) + dot(0, -14, 28, A, 10) + L("M-28,-2L-14,22L0,2L14,22L28,-2", K, 2.6) + L("M6,-18L30,-36M-4,-16L-24,-34", C, 5)


def torii(C):
    return F("M-38,-32Q0,-22 38,-32L35,-20Q0,-14 -35,-20Z", C) + r(-28, -8, 56, 6.4, C, None) + F("M-24,-20H-16L-18,34H-27ZM16,-20H24L27,34H18Z", C) + r(-3, -18, 6, 12, C, None)


def bowl_(C, steam=True):
    return F("M-34,0H34Q32,26 12,30V35H-12V30Q-32,26 -34,0Z", C) + (L("M-14,-8q-6,-7 0,-13q6,-6 0,-13M12,-8q-6,-7 0,-13q6,-6 0,-13", C, 4.6) if steam else "")


def book_(C):
    return F("M-36,-24Q-18,-32 -2,-22V30Q-18,20 -36,28ZM36,-24Q18,-32 2,-22V30Q18,20 36,28Z", C) + L("M-28,-12Q-18,-16 -9,-11M-28,0Q-18,-4 -9,1M-28,12Q-18,8 -9,13M28,-12Q18,-16 9,-11M28,0Q18,-4 9,1M28,12Q18,8 9,13", K, 2.8)


def lens_(C):
    return c(-6, -6, 21, "none", C, 7.4) + L("M10,10L30,30", C, 10)


def target_(C):
    return c(0, 0, 31, "none", C, 6) + c(0, 0, 17, "none", C, 5.4) + dot(0, 0, 6, C)


def cloudpuff(C):
    return F("M-30,24Q-40,14 -30,4Q-34,-10 -18,-12Q-12,-28 4,-22Q20,-28 24,-10Q38,-8 34,8Q38,22 24,24Z", C)


def egg_(C):
    return F("M0,-34Q26,-14 25,10Q22,34 0,34Q-22,34 -25,10Q-26,-14 0,-34Z", C)


def lotus_(C, A=None):
    s = ""
    for a, q, w in ((-166, 32, 9), (-14, 32, 9), (-138, 38, 11), (-42, 38, 11), (-90, 46, 13)):
        s += rot(p("M0,0Q%s,%s %s,0Q%s,%s 0,0Z" % (f(q * .5), f(-w * 1.6), f(q), f(q * .5), f(w * 1.6)), C, K, 2.2), a, 0, 18)
    return s + L("M-30,28H30", A or C, 5)


P_ = {
    "katana": w_katana, "yari": w_yari, "tanto": w_tanto, "tetsubo": w_tetsubo, "bo": w_bo, "yumi": w_yumi, "fist": w_fist, "naginata": w_naginata, "kama": w_kama, "nodachi": w_nodachi,
    "axe": lambda C, A: rot(r(-44, -3.4, 74, 7, A, None, rx=3) + F("M10,-4Q6,-20 -2,-26Q26,-34 38,-16Q30,-10 28,-4Z", C), -45),
    "slash": lambda C, A: slash(0, 0, 0, 1.1, C) + rot(F("M0,-20Q4,-4 20,0Q4,4 0,20Q-4,4 -20,0Q-4,-4 0,-20Z", A), 0, 18, -16, .6),
    "heavyslash": lambda C, A: slash(-3, -5, 0, 1.15, C) + slash(8, 10, 6, .85, A), "cross_slash": lambda C, A: slash(0, 0, 0, 1.1, C) + g(slash(0, 0, 0, 1.1, A), t="scale(-1,1)"),
    "thrust": lambda C, A: rot(F("M-34,-5L36,0L-34,5Z", C) + L("M-20,-16L4,-10M-20,16L4,10", A, 4.4), -45), "iai": lambda C, A: rot(r(-40, 4, 58, 11, A, None, rx=5), -45) + slash(-2, -10, -10, 1.0, C),
    "twoswords": lambda C, A: g(w_katana(C, A), t="scale(.92)") + g(w_katana(C, A), t="scale(-.92,.92)"), "sheath": lambda C, A: rot(r(-20, -6, 62, 13, C, None, rx=5) + r(-26, -10, 6, 20, A, None, rx=2) + r(-44, -5, 18, 10, A, None, rx=3) + L("M-6,-6V7M12,-6V7", K, 3), -45),
    "volley": lambda C, A: "".join(rot(r(-28, -2, 44, 4, C, None) + F("M14,-7L30,0L14,7Z", C) + F("M-32,-6H-24L-19,0L-24,6H-32L-27,0Z", A), 118, x, y, .84) for x, y in ((-20, -4), (2, 2), (22, -8))),
    "smash": lambda C, A: blast(A, 9, 36, 20) + rot(w_tetsubo(C, C), 0, 2, 2, .72) if A != C else blast(C, 9, 36, 20), "blast": lambda C, A: blast(C, 8, 36, 15) + dot(0, 0, 9, A if A != C else K),
    "charge": lambda C, A: horse(C) + L("M-38,-14H-26M-40,2H-30M-38,18H-28", A, 5), "run": lambda C, A: figure(C, 6) + L("M-38,-16H-22M-40,-2H-28", A, 5), "leap": lambda C, A: figure(C, 6, -6, .86) + L("M-32,30Q0,8 32,30", A, 5.5), "ram": lambda C, A: rot(r(-38, -9, 58, 18, C, None, rx=4) + F("M18,-13H28Q38,0 28,13H18Z", C), 0) + L("M34,-20L42,-28M38,0H46M34,20L42,28", A, 5),
    "throw": lambda C, A: L(arc(24, 200, 330, 2, 4), A, 6) + ahead(24, 332, A, 10, 2, 4) + dot(-24, 8, 8, C) + F("M-34,34Q-34,16 -23,17Q-12,18 -10,34Z", C) + rot(dot(0, -14, 7, C) + F("M-8,14Q-9,-6 0,-6Q9,-6 8,14Z", C), 118, 22, 20), "net": lambda C, A: c(0, 0, 33, "none", C, 5) + clip("M-33,0A33,33 0 1 1 33,0A33,33 0 1 1 -33,0Z", L("".join("M%d,-40L%d,40M%d,-40L%d,40" % (x, x + 44, x + 44, x) for x in range(-70, 40, 16)), C, 3.4)),
    "shuriken": lambda C, A: F(star(0, 0, 4, 38, 13), C) + dot(0, 0, 6, K), "hook": lambda C, A: L("M10,-34V6Q8,26 -10,26Q-26,24 -26,8", C, 8) + F("M-38,14L-26,-6L-14,12L-26,8Z", C), "oar": lambda C, A: rot(r(-42, -3, 56, 6, A, None, rx=3) + F("M12,-9Q40,-14 44,0Q40,14 12,9Z", C), -45), "needle": lambda C, A: rot(F("M-34,-4H10L40,0L10,4H-34Z", C), -45) + drop(A, -18, -14, .6),
    "shield": lambda C, A: shield_(C, 1, edge=K), "twoshields": lambda C, A: shield_(A, .8, 13, -5) + shield_(K, .88, -11, 6) + shield_(C, .78, -11, 6, K), "wall": lambda C, A: tower(C), "ward": lambda C, A: r(-19, -36, 38, 72, C, None, rx=3) + mark("script", K, 0, 6, 1.0) + r(-14, -30, 28, 5, K, None), "helm": lambda C, A: F("M-24,8Q-26,-22 0,-24Q26,-22 24,8Q0,-6 -24,8Z", C) + F("M-5,-14Q-22,-16 -28,-37Q-12,-32 -4,-23ZM5,-14Q22,-16 28,-37Q12,-32 4,-23Z", A if A != C else C) + F("M-26,12Q0,-2 26,12L36,31Q22,36 16,23Q0,13 -16,23Q-22,36 -36,31Z", C),
    "nocrit": lambda C, A: shield_(C, 1) + F(star(0, 0, 8, 17, 7), K), "breakshield": lambda C, A: clip("M-40,-40H6L-6,-14L8,4L-8,40H-40Z", shield_(C, 1, -5, 0)) + clip("M10,-40H40V40H-3L13,5L-1,-13Z", shield_(C, 1, 5, 2)), "counter": lambda C, A: L(arc(27, 200, 320), C, 8) + ahead(27, 322, C, 12) + L(arc(27, 20, 140), A, 8) + ahead(27, 142, A, 12),
    "heal": lambda C, A: g(mark("heart", C, 0, 0, 1.9)) + cross(K, 0, -2, 14, 8), "healall": lambda C, A: g(mark("heart", C, 0, 6, 1.25)) + cross(K, 0, 5, 9, 5) + "".join(g(mark("heart", A, x, -20, .62)) for x in (-24, 0, 24)), "poultice": lambda C, A: g(book_and_mortar(C, A)), "cure": lambda C, A: drop(C, -8, 2, 1.25) + cross(A, 20, -18, 12, 7), "raise": lambda C, A: (F("M-9,34V0H-24L0,-32L24,0H9V34Z", C) + L("M-32,14L-20,26M32,14L20,26M-34,-10L-24,-4M34,-10L24,-4", A, 4.4)),
    "lotus": lambda C, A: lotus_(C, A), "leaf": lambda C, A: leaf_(C, -62, -4, 22, 1.25) + leaf_(A, -148, -4, 22, .8) + leaf_(A, -8, -2, 22, .8), "bowl": lambda C, A: bowl_(C), "tea": lambda C, A: F("M-24,-4H24L18,34H-18Z", C) + L("M-12,-12q-6,-7 0,-12q6,-6 0,-11M12,-12q-6,-7 0,-12q6,-6 0,-11", A, 4.6), "pray": lambda C, A: F("M-3,-36Q-10,-20 -11,-2L-24,12L-12,34L-2,22ZM3,-36Q10,-20 11,-2L24,12L12,34L2,22Z", C) + L("M-30,-22L-20,-14M30,-22L20,-14", A, 4.6),
    "steal": lambda C, A: rot(hand_(C), 14, -5, 4, .9) + coin_(A, 22, -22, 14), "lens": lambda C, A: lens_(C) + (dot(-6, -6, 7, A)), "eye": lambda C, A: eye_(C), "falcon": lambda C, A: eye_(C, k=.85, y=10) + F("M-38,-14Q-14,-26 0,-10Q14,-26 38,-14Q14,-14 0,2Q-14,-14 -38,-14Z", A), "mind": lambda C, A: F("M-8,34V22H-18Q-26,20 -24,8L-30,2L-23,-8Q-20,-34 6,-34Q32,-32 30,-4Q28,10 20,16V34Z", C) + g(spiral(K, 7, .55), t="translate(3,-9)"), "target": lambda C, A: target_(C),
    "focus": lambda C, A: person(C, 0, 6, .86) + L("M-32,-14Q-22,-34 0,-36Q22,-34 32,-14", A, 5), "coin": lambda C, A: coin_(A, 10, -10, 21) + coin_(K, -10, 10, 25) + coin_(C, -10, 10, 22), "bag": lambda C, A: bag_(C), "scales": lambda C, A: scales_(C), "deal": lambda C, A: F("M-38,-14L-20,-22L4,-14L20,-20L38,-8V14L26,18L8,32Q2,34 -4,28L-26,14H-38Z", C) + L("M4,-14L-8,-2Q-2,8 8,0L26,16M-2,16L8,26M6,10L17,22", K, 3.2),
    "word": lambda C, A: bubble(C, L("M-24,-14H24M-24,-2H10", K, 4)), "kiai": lambda C, A: bubble(C, F("M-4,-24H4L2,-2H-2Z", K) + dot(0, 6, 4, K)), "letter": lambda C, A: r(-34, -24, 68, 48, C, None, rx=4) + L("M-32,-21L0,6L32,-21M-32,22L-10,0M32,22L10,0", K, 3.6) + dot(0, 7, 8, A if A != C else K), "scroll": lambda C, A: paper_(C, 0, 0, 1, 0, 19, 26) + r(-28, -35, 56, 11, C, None, rx=5) + r(-28, 24, 56, 11, C, None, rx=5), "paper": lambda C, A: paper_(C, -7, 3, .92, -12) + paper_(K, 8, 0, 1.0, 9, lines=False) + paper_(A, 8, 0, .92, 9), "book": lambda C, A: book_(C),
    "note": lambda C, A: note_(C), "hum": lambda C, A: note_(C, .72, -12, 8) + note_(A, .56, 21, -14), "horn": lambda C, A: F("M-36,0Q-32,-14 -16,-12Q10,-12 26,-30L38,10Q14,6 -8,16Q-30,22 -36,0Z", C) + L("M-22,-10L-18,16M6,-16L14,8", K, 3) + L("M-24,20Q-6,38 16,16", A, 4), "drum": lambda C, A: drum_(C, A), "banner": lambda C, A: banner_(C, A) + mark("star", K, 1, -14, .62), "fan": lambda C, A: "".join(rot(F("M0,-14L-7,-56Q0,-60 7,-56Z", C if i % 2 else A), a, 0, 26) for i, a in enumerate((-66, -44, -22, 0, 22, 44, 66))) + dot(0, 26, 6, C),
    "crown": lambda C, A: crown(C), "torii": lambda C, A: torii(C), "army": lambda C, A: person(A, -21, -4, .66) + person(A, 21, -4, .66) + g(p("M0,-20", "none", None) + person(K, 0, 6, .98)) + person(C, 0, 6, .86), "bow_": lambda C, A: dot(-19, -9, 9.5, C) + F("M-10,-8Q14,-14 26,2Q36,16 32,28H-6Q-10,22 2,20L10,18Q2,6 -10,6Q-18,14 -26,26L-32,22Q-24,4 -10,-8Z", C) + L("M-36,34H36", A, 4.6), "bridge": lambda C, A: L("M-36,20Q0,-30 36,20", C, 8) + L("M-20,2V20M0,-8V20M20,2V20", C, 5) + L("M-36,30H36", A, 4),
    "flame": lambda C, A: flame_(C), "firewall": lambda C, A: flame_(A, K, .7, -22, 6) + flame_(A, K, .7, 22, 6) + flame_(K, K, 1.02, 0, -2) + flame_(C, K, .92, 0, 0), "firering": lambda C, A: "".join(rot(F("M-8,0Q-9,-10 0,-20Q9,-10 8,0Q0,6 -8,0Z", C), a, 22 * math.cos(math.radians(a - 90)), 22 * math.sin(math.radians(a - 90)), .95) for a in range(0, 360, 60)) + dot(0, 0, 9, A), "burst": lambda C, A: blast(C, 10, 37, 20) + flame_(K, A, .58, 0, 0), "fireblade": lambda C, A: flame_(A, A, 1.05) + rot(w_katana(K, K), 0, 0, 0, 1.0) + rot(w_katana(C, C), 0, 0, 0, .9), "dragonfire": lambda C, A: g(mark("dragon", C, -8, -6, 1.35)) + flame_(A, K, .62, 20, 16), "ember": lambda C, A: flame_(C, K, .72, -10, 6) + flame_(A, K, .4, 19, -8) + dot(16, 18, 4, A) + dot(-24, -20, 3.4, A) + dot(4, -26, 3, A),
    "fireward": lambda C, A: shield_(C, 1) + flame_(K, C, .62, 0, 0), "firemind": lambda C, A: F("M-8,34V22H-18Q-26,20 -24,8L-30,2L-23,-8Q-20,-34 6,-34Q32,-32 30,-4Q28,10 20,16V34Z", C) + flame_(K, C, .55, 4, -8), "firefeet": lambda C, A: F("M-14,-34H6L8,2Q28,6 30,18H-14Z", C) + "".join(flame_(A, K, .34, x, 26) for x in (-14, 4, 22)), "sun": lambda C, A: sun_(C, A), "bomb": lambda C, A: dot(-5, 9, 24, C) + rot(r(-7, -10, 14, 12, C, None), 35, 12, -12) + L("M14,-18Q20,-32 32,-28", A, 4) + F(star(33, -28, 6, 11, 4.6), A), "meteor": lambda C, A: dot(-12, 13, 18, C) + L("M2,-6L32,-36M12,8L38,-16M-10,-12L10,-34", A, 6) + dot(-16, 10, 4, K) + dot(-7, 19, 3, K),
    "wave": lambda C, A: wave_(C, 2) + L("M-30,-24l3,3M22,-24l3,3", A, 5), "drop": lambda C, A: drop(C, 0, -2, 1.4) + L("M-8,14Q-6,22 2,23", K, 4), "whirl": lambda C, A: spiral(C, 8, 1.12), "rain": lambda C, A: g(cloudpuff(C), t="translate(0,-12) scale(.86)") + "".join(drop(A, x, y, .36) for x, y in ((-18, 24), (0, 30), (18, 24))), "waves": lambda C, A: mark("waves", C, 0, 0, 1.75), "waterfist": lambda C, A: g(wave_(C, 0)), "ice": lambda C, A: "".join(rot(L("M0,0V-34M0,-20L-9,-29M0,-20L9,-29", C, 5), a) for a in range(0, 360, 60)), "drown": lambda C, A: L("M-10,-6V-32M6,-6V-26", C, 8) + F("M-15,-10Q-6,-22 12,-14V4H-15Z", C) + L("M-36,8Q-27,0 -18,8T0,8T18,8T36,8M-30,22Q-22,15 -14,22T2,22T18,22T32,22", A, 5), "bowater": lambda C, A: w_bo(C, A) + drop(A, -20, -18, .72) + drop(A, 21, 17, .72), "vapors": lambda C, A: L("M-18,32Q-30,16 -18,2T-18,-30M2,34Q-10,16 2,0T2,-34M22,32Q10,16 22,2T22,-30", C, 6.4),
    "gust": lambda C, A: gust_(C), "tornado": lambda C, A: tornado(C), "fog": lambda C, A: g(cloudpuff(C), t="translate(0,-8) scale(.9)") + L("M-32,22H12M-18,32H32", A, 5), "wing": lambda C, A: wing_(C), "feather": lambda C, A: rot(F("M-6,34L-3,16Q-18,-8 0,-38Q18,-8 5,16L3,34Z", C) + L("M0,34V-24M0,8L-9,0M0,-2L9,-10M0,-12L-7,-19", K, 2.6), 28), "bolt": lambda C, A: bolt_(C), "storm": lambda C, A: g(cloudpuff(C), t="translate(0,-13) scale(.88)") + bolt_(A, .56, 2, 20), "bee": lambda C, A: dot(0, 6, 15, C, 20) + F("M-6,-10Q-34,-34 -36,-10Q-30,8 -8,2ZM6,-10Q34,-34 36,-10Q30,8 8,2Z", A) + L("M-13,2H13M-14,11H14", K, 4) + F("M-4,25H4L0,36Z", C), "howl": lambda C, A: F("M-30,30Q-30,0 -10,-14L-14,-34L4,-22L32,-32L22,-14Q10,-8 8,6L16,30Z", C) + L("M22,2Q30,8 26,18M31,-6Q42,6 36,22", A, 4.6),
    "mountain": lambda C, A: mountain_(C), "rocks": lambda C, A: rocks(C), "quake": lambda C, A: F("M-38,-6H-8L-2,8L-12,18L-2,36H-38ZM38,-6H4L10,8L0,18L10,36H38Z", C) + L("M-24,-16V-28M0,-16V-34M24,-16V-28", A, 5), "spikes": lambda C, A: F("M-38,30L-26,-10L-16,14L-2,-34L12,12L22,-14L38,30Z", C), "roots": lambda C, A: roots_(C), "earthhand": lambda C, A: g(hand_(C), t="translate(0,2) scale(.86)") + F("M-38,26Q0,12 38,26V36H-38Z", A), "clay": lambda C, A: F("M-34,28Q-30,6 -12,4L-14,-20Q0,-34 12,-22L12,4Q30,8 34,28Z", C) + L("M-14,14Q0,8 14,16M-20,22H18", K, 3), "tomb": lambda C, A: F("M-22,34V-16Q-20,-36 0,-36Q20,-36 22,-16V34Z", C) + mark("script", K, 0, 0, .95) + r(-32, 28, 64, 8, C, None, rx=3), "statue": lambda C, A: person(C, 0, 2, .95) + L("M4,-26L-2,-14L6,-6L0,8L8,18", K, 3) + r(-24, 28, 48, 8, C, None, rx=2),
    "void": lambda C, A: ring_(C), "voidbolt": lambda C, A: ring_(C, .98) + rot(F("M0,-20Q3,-3 20,0Q3,3 0,20Q-3,3 -20,0Q-3,-3 0,-20Z", A), 0, 0, 0, .95), "voiddrain": lambda C, A: spiral(C, 7, 1.0) + "".join(dot(x, y, 4, A) for x, y in ((30, -26), (34, 24), (-34, 28), (-28, -28))), "gods": lambda C, A: "".join(dot(28 * math.cos(math.radians(a)), 28 * math.sin(math.radians(a)), 8, C) for a in range(-90, 270, 72)) + c(0, 0, 15, "none", A, 5), "kharma": lambda C, A: L(arc(25, -60, 180), C, 7) + ahead(25, 182, C, 11) + g(L(arc(25, -60, -170), A, 0.01)) + dot(0, 0, 9, A), "star": lambda C, A: F(star(0, 0, 8, 38, 15), C), "sparkle": lambda C, A: F("M0,-36Q5,-5 36,0Q5,5 0,36Q-5,5 -36,0Q-5,-5 0,-36Z", C), "moon": lambda C, A: moon_(C),
    "jade": lambda C, A: F("M0,-36L26,-12L16,30H-16L-26,-12Z", C) + L("M-26,-12H26M0,-36L-9,-12L0,30L9,-12Z", K, 2.8), "jadeblade": lambda C, A: w_katana(C, A) + g(F(SPARK, A), t="translate(-18,-18) scale(1.1)"), "jadeyari": lambda C, A: w_yari(C, A) + g(F(SPARK, A), t="translate(-18,-18) scale(1.1)"), "jadetanto": lambda C, A: w_tanto(C, A) + g(F(SPARK, A), t="translate(-18,-18) scale(1.1)"), "jadetetsubo": lambda C, A: w_tetsubo(C, A) + g(F(SPARK, A), t="translate(-20,-20) scale(1.0)"), "jadeyumi": lambda C, A: w_yumi(C, A) + g(F(SPARK, A), t="translate(24,22) scale(1.1)"),
    "skull": lambda C, A: skull_(C), "drain": lambda C, A: drop(C, 0, -8, 1.05) + L("M-28,8Q-28,32 0,32Q28,32 28,8", A, 5.5) + F("M-38,14L-28,-4L-18,14ZM38,14L28,-4L18,14Z", A), "blood": lambda C, A: drop(C, -8, -3, 1.2) + drop(A, 20, 14, .6), "bloodbolt": lambda C, A: rot(drop(C, 0, 0, 1.0), -135, 10, -8) + L("M-4,12L-26,34M12,20L-2,34M-12,-2L-32,16", A, 5), "dead": lambda C, A: g(hand_(C), t="translate(0,-3) scale(.84)") + F("M-38,30Q-20,18 0,26Q20,18 38,30V37H-38Z", A) + L("M-8,2L10,14", K, 3), "ghost": lambda C, A: F("M-24,30V-8Q-22,-34 0,-34Q22,-34 24,-8V30L14,20L6,32L-2,20L-12,32Z", C) + dot(-9, -8, 4.6, K, 6) + dot(9, -8, 4.6, K, 6) + dot(0, 8, 4, K, 5), "shadow": lambda C, A: person(C, 6, 2, .98) + g(person(A, -14, 2, .98), opacity=.45), "taint": lambda C, A: skull_(C, .78, 0, -8) + L("M-30,34Q-18,22 -8,34T16,34T34,28", A, 5), "curse": lambda C, A: eye_(C, k=.9, y=-6) + L("M-14,16V34M0,18V38M14,16V34", A, 5),
    "claws": lambda C, A: clawmarks(C), "bite": lambda C, A: jaws(C), "sting": lambda C, A: F("M-28,-30Q8,-36 14,-6Q16,14 34,36Q4,28 -10,10Q-32,-6 -28,-30Z", C) + L("M-24,-14Q-8,-14 4,-24M-14,2Q0,2 13,-10", K, 3.4), "coil": lambda C, A: mark("snake", C, -2, 0, 1.75), "peck": lambda C, A: F("M-36,-16Q-8,-34 6,-10L38,4L4,10Q-20,18 -36,-16Z", C) + dot(-12, -9, 4, K) + L("M6,2H28", K, 2.4), "web": lambda C, A: spiderweb(C), "shell": lambda C, A: F("M0,30L-10,28Q-38,12 -34,-10Q-28,-30 0,-32Q28,-30 34,-10Q38,12 10,28Z", C) + L("M0,26V-24M-4,24L-22,-14M4,24L22,-14", K, 3), "horns": lambda C, A: F("M-10,30Q-22,14 -14,-2Q-38,-4 -36,-32Q-24,-18 -6,-16H6Q24,-18 36,-32Q38,-4 14,-2Q22,14 10,30Z", C) + dot(-6, 6, 3, K) + dot(6, 6, 3, K), "tentacle": lambda C, A: tent_arms(C), "crabclaw": lambda C, A: g(mark("crab", C, 0, 2, 1.75)), "tail": lambda C, A: g(mark("scorpion", C, 0, 0, 1.75)), "maw": lambda C, A: dot(0, 0, 34, C) + F("M-24,-6Q0,-18 24,-6Q20,22 0,24Q-20,22 -24,-6Z", K) + F("M-20,-8L-14,4L-8,-11ZM20,-8L14,4L8,-11ZM-10,22L-5,10L0,24ZM10,22L5,10L0,24Z", C),
    "boar": lambda C, A: F("M-30,8Q-32,-20 -8,-22L-14,-34L6,-24Q30,-18 32,8L20,22H-18Z", C) + L("M-24,18Q-34,10 -28,-2M24,18Q34,10 28,-2", A, 5) + dot(-8, 10, 3.4, K) + dot(8, 10, 3.4, K), "paw": lambda C, A: mark("paw", C, 0, 0, 1.8), "bird": lambda C, A: bird(C), "phoenix": lambda C, A: mark("phoenix", C, 0, 0, 1.8), "crane": lambda C, A: mark("crane", C, 0, 0, 1.8), "lion": lambda C, A: mark("lion", C, 0, 0, 1.85), "dragon": lambda C, A: mark("dragon", C, 0, 2, 1.55), "unicorn": lambda C, A: mark("unicorn", C, 0, 1, 1.75), "mantis": lambda C, A: mark("mantis", C, 0, 0, 1.75), "sunmon": lambda C, A: mark("imperial", C, 0, 0, 1.85),
    "centipede": lambda C, A: L("M-26,28Q-34,4 -8,0Q20,-4 14,-28", C, 9) + L("M-36,20L-20,24M-36,6L-22,12M-20,-12L-12,8M0,-14L4,4M6,-22L24,-14M4,-32L24,-26", A, 3.4), "horse": lambda C, A: horse(C), "fish": lambda C, A: fish_(C), "boat": lambda C, A: boat(C), "anchor": lambda C, A: anchor(C),
    "sleep": lambda C, A: zz(C), "silence": lambda C, A: bubble(C, L("M-14,-18L14,6M14,-18L-14,6", K, 6)), "blind": lambda C, A: eye_(C) + L("M-28,26L28,-26", K, 10) + L("M-28,26L28,-26", A, 5), "poison": lambda C, A: drop(C, 0, -3, 1.42) + skull_(K, .46, 0, 9, C), "confuse": lambda C, A: L(arc(27, 160, 400, 0, 0), C, 6.5) + g(spiral(C, 9, .52)) + "".join(F(star(x, y, 5, 9, 4), A) for x, y in ((-26, -22), (28, -20))), "paralyse": lambda C, A: person(C, 0, 4, .92) + bolt_(K, .6, 0, 4) + bolt_(A, .5, 0, 4), "fear": lambda C, A: F("M0,-34Q30,-32 28,0Q26,34 0,36Q-26,34 -28,0Q-30,-32 0,-34Z", C) + dot(-11, -8, 7, K, 9) + dot(11, -8, 7, K, 9) + dot(0, 18, 8, K, 11), "charm": lambda C, A: mark("heart", C, -7, 4, 1.55) + mark("heart", A, 23, -21, .7), "stone": lambda C, A: rocks(C), "seal": lambda C, A: c(0, 0, 32, "none", C, 6) + mark("script", C, 0, 1, 1.15) + L("M-23,23L23,-23", A, 5), "undead": lambda C, A: skull_(C, 1.05), "berserk": lambda C, A: F("M0,-26Q30,-26 30,6Q28,32 0,34Q-28,32 -30,6Q-30,-26 0,-26Z", C) + F("M-24,-2L-4,8L-6,14Q-20,14 -24,-2ZM24,-2L4,8L6,14Q20,14 24,-2Z", K) + F("M-14,20H14L8,28L4,22L0,28L-4,22L-8,28Z", K) + L("M-30,-24L-22,-34M30,-24L22,-34M0,-30V-38", A, 5), "regen": lambda C, A: mark("heart", C, 0, 0, 1.25) + L(arc(33, -50, 80), A, 5) + ahead(33, 84, A, 9) + L(arc(33, 130, 260), A, 5) + ahead(33, 264, A, 9), "reflect": lambda C, A: r(10, -34, 9, 68, C, None, rx=3) + L("M-32,-24L4,0L-22,18", A, 6.4) + F("M-36,28L-30,8L-14,22Z", A), "autorevive": lambda C, A: mark("phoenix", C, 0, -3, 1.6) + L("M-30,32Q0,22 30,32", A, 5), "down": lambda C, A: rot(dot(-24, 10, 9, C) + F("M-14,2H30Q36,6 34,18H-14Z", C), 0, 0, 4) + L("M-10,-12l6,-12M8,-12v-14M22,-12l-6,-12", A, 4.4),
    "prone": lambda C, A: rot(dot(-26, 12, 9, C) + L("M-14,14L10,16L22,4L34,20M-8,14L-14,28", C, 9), 0, 0, 0) + L("M-34,32H36", A, 5) + F("M6,-30H18V-16H26L12,0L-2,-16H6Z", A), "broken": lambda C, A: clip("M-44,-44H44V4L20,-6L10,8L-6,0L-44,20Z", rot(w_katana(C, C), 0, 2, -8)) + clip("M-44,28L-6,8L8,16L20,2L44,12V44H-44Z", rot(w_katana(C, A), 0, -4, 10)) + F(star(4, 4, 6, 10, 4), A), "charmbag": lambda C, A: L("M-9,-24Q-10,-36 0,-36Q10,-36 9,-24", C, 5) + F("M-20,-16L-12,-25H12L20,-16L24,32Q0,38 -24,32Z", C) + r(-13, -10, 26, 34, K, None, rx=2) + skull_(C, .4, 0, 8), "charmbroken": lambda C, A: clip("M-44,-44H4L-6,-12L8,2L-6,16L2,44H-44Z", g(P_["charmbag"](C, A), t="translate(-5,0)")) + clip("M8,-44H44V44H8L0,17L14,2L0,-11Z", g(P_["charmbag"](C, A), t="translate(5,3) rotate(5)")),
    "hourglass": lambda C, A: hourg(C), "tongue": lambda C, A: c(0, 0, 30, C, None) + L("M-16,-12l8,8m0,-8l-8,8M8,-12l8,8m0,-8l-8,8", K, 4) + F("M-12,10H12V22Q12,32 0,32Q-12,32 -12,22Z", A if A != C else "#e0606a"), "trance": lambda C, A: mask_(C, True), "mask": lambda C, A: mask_(C), "veil": lambda C, A: g(person(C, 0, 4, .9), opacity=.8) + L("M-36,-12Q-18,-22 0,-12T36,-12M-36,4Q-18,-6 0,4T36,4M-36,20Q-18,10 0,20T36,20", A, 5), "speed": lambda C, A: L("M-24,-26L0,0L-24,26M2,-26L26,0L2,26", C, 9.5), "evade": lambda C, A: g(person(A, -20, 2, .8), opacity=.35) + g(person(A, -7, 2, .86), opacity=.6) + person(C, 10, 2, .92), "spirit": lambda C, A: flame_(C, K, .95) + dot(-7, 12, 3.4, K, 5) + dot(7, 12, 3.4, K, 5), "heart": lambda C, A: mark("heart", C, 0, 0, 1.9), "atk": w_katana, "handshake": lambda C, A: P_["deal"](C, A), "biting": lambda C, A: w_katana(C, A) + F("M-34,-8L-20,-30L-14,-14L-2,-34L2,-12Z", A), "jizo": lambda C, A: dot(0, -18, 13, C) + F("M-20,34Q-24,-4 0,-6Q24,-4 20,34Z", C) + F("M-14,-8H14L10,8H-10Z", A) + dot(-5, -18, 1.8, K) + dot(5, -18, 1.8, K) + c(0, -18, 22, "none", A, 3), "mutethunder": lambda C, A: bolt_(C, 1.0) + g(L("M-10,-10L10,10M10,-10L-10,10", K, 12) + L("M-10,-10L10,10M10,-10L-10,10", A, 6), t="translate(20,18)"), "gusteye": lambda C, A: eye_(C, k=.8, y=12) + g(gust_(A, 7), t="translate(0,-16) scale(.62)"), "dazzle": lambda C, A: "".join(rot(F("M-3,-12L0,-38L3,-12Z", C), a) for a in range(0, 360, 30)) + eye_(K, C, .62) + eye_(C, k=.52), "rage": lambda C, A: person(K, 0, 5, .95) + flame_(A, A, 1.1) + person(K, 0, 9, .82) + person(C, 0, 9, .7),
    # callings
    "traveler": lambda C, A: F("M-36,-6Q0,-44 36,-6Q0,8 -36,-6Z", C) + L("M-20,-2Q0,6 20,-2M0,-24V2", K, 2.6) + F("M-13,6H13L20,36H-20Z", C) + L("M26,0V36", A, 5), "cuts": lambda C, A: P_["twoswords"](C, A), "monk": lambda C, A: "".join(dot(26 * math.cos(math.radians(a)), 26 * math.sin(math.radians(a)) - 4, 6.4, C) for a in range(-90, 270, 36)) + F("M-6,28H6L9,38H-9Z", A), "bow_sun": lambda C, A: P_["yumi"](C, A), "magistrate": lambda C, A: F("M-6,-36H6V-6H22V-16H30V4Q30,10 24,10H6V36H-6Z", C) + r(-8, 18, 16, 5, K, None) + r(-8, 27, 16, 5, K, None), "tactic": lambda C, A: r(-5, 6, 9, 32, A, None, rx=4) + F("M-32,-18Q-30,-36 0,-34Q30,-36 32,-18Q30,8 0,10Q-30,8 -32,-18Z", C) + dot(0, -14, 12, K) + dot(0, -14, 8, A), "shinobi": lambda C, A: F("M0,-34Q30,-34 30,0Q30,28 0,36Q-30,28 -30,0Q-30,-34 0,-34Z", C) + F("M-25,-10Q0,-18 25,-10L24,5Q0,-2 -24,5Z", K) + dot(-10, -5, 4, C, 3) + dot(10, -5, 4, C, 3), "herb": lambda C, A: P_["leaf"](C, A), "yojimbo": lambda C, A: shield_(C, 1) + rot(w_katana(K, K), 0, 0, 0, .66), "courtier": lambda C, A: P_["fan"](C, A), "sergeant": lambda C, A: F("M-34,2Q-10,-32 0,-34Q10,-32 34,2Q0,16 -34,2Z", C) + dot(0, -8, 7, K) + L("M-22,18L0,28L22,18M-22,28L0,38L22,28", A, 5), "sohei": lambda C, A: w_naginata(C, A) + g(F(petals(0, 0, 5, 14, 6), A), t="translate(-20,-18)"),
    "first": lambda C, A: rot(F("M-34,-6H6V-18L38,0L6,18V6H-34Z", C), -45) + L("M-34,-20L-22,-32M-38,-2L-32,-8", A, 5), "surprise": lambda C, A: F("M-7,-36H7L4,12H-4Z", C) + dot(0, 26, 7.4, C) + L("M-24,-22L-34,-30M-26,0H-38M24,-22L34,-30M26,0H38", A, 5), "track": lambda C, A: "".join(rot(dot(0, -6, 8, C_, 12) + dot(0, 12, 6, C_, 6), a, x, y, .82) for C_, a, x, y in ((C, 20, -18, 18), (C, 32, 8, 10), (A, 20, 0, -20), (A, 32, 26, -24))), "honest": lambda C, A: eye_(C, k=.72, y=-12) + mark("heart", A, 0, 22, .8), "badge": lambda C, A: F(star(0, 0, 6, 37, 22), C) + mark("coin", K, 0, 0, .9), "links": lambda C, A: c(-13, 0, 17, "none", C, 7.4) + c(13, 0, 17, "none", A, 7.4), "brew": lambda C, A: F("M-9,-36H9V-18Q26,-4 26,12Q24,34 0,34Q-24,34 -26,12Q-26,-4 -9,-18Z", C) + r(-13, -38, 26, 8, A, None, rx=3) + cross(K, 0, 12, 12, 7), "road": lambda C, A: F("M-6,-34Q18,-24 4,-8Q-22,10 -30,34H26Q18,12 26,-4Q30,-22 4,-36Z", C) + F(SPARK, A, transform="translate(-22,-20) scale(.9)"), "ironbody": lambda C, A: F("M-30,-20Q-18,-30 0,-24Q18,-30 30,-20L26,2L20,4V30H-20V4L-26,2Z", C) + L("M0,-22V10M-14,-4Q-6,2 0,-2Q6,2 14,-4M-10,12H10M-10,20H10", K, 3), "flow": lambda C, A: figure(C, 6, -2, .84) + L("M-36,26Q-24,16 -12,26T12,26T36,26", A, 5), "inkarm": lambda C, A: g(w_fist(C, A), t="translate(0,-3) scale(.95)") + g(spiral("#3aa6c8", 7, .5), t="translate(0,16) scale(.62)"), "stout": lambda C, A: shield_(C, 1) + mark("heart", K, 0, -1, 1.0), "temple": lambda C, A: F("M-6,-38H6L10,-28Q26,-24 34,-14L30,-10H-30L-34,-14Q-26,-24 -10,-28Z", C) + r(-20, -10, 40, 12, C, None) + F("M-26,0H26Q32,4 38,12L33,16H-33L-38,12Q-32,4 -26,0Z", C) + r(-26, 16, 52, 20, C, None) + r(-6, 20, 12, 16, K, None) + L("M-10,-9V-1M0,-9V-1M10,-9V-1", K, 3), "steady": lambda C, A: dot(-1, -14, 14, C, 9) + dot(2, 4, 21, C, 10) + dot(0, 24, 29, C, 11) + L("M-8,-5H8M-14,14H15", K, 2.4),
    "purse": lambda C, A: bag_(C) + dot(0, 12, 11, K) + dot(0, 12, 7.6, A), "sit": lambda C, A: dot(0, -22, 11, C) + F("M-14,-8H14L18,14L34,22Q36,32 26,32H-26Q-36,32 -34,22L-18,14Z", C), "spyglass": lambda C, A: rot(r(-40, -6, 26, 12, C, None, rx=2) + r(-13, -9, 26, 18, A, None, rx=2) + r(14, -13, 26, 26, C, None, rx=3), -35), "roll": lambda C, A: "".join(rot(r(-8, -30, 16, 60, C if i != 1 else A, None, rx=7) + L("M-7,-12H7M-7,12H7", K, 2.4), 72, 0, y) for i, y in enumerate((-20, 0, 20))),
}


def book_and_mortar(C, A):
    return F("M-28,-2H28Q28,20 12,26V34H-12V26Q-28,20 -28,-2Z", C) + rot(r(-5, -30, 10, 36, A, None, rx=5), 32, 6, -4) + leaf_(A, -150, -2, -8, .62)


def gl(name, C="#fff8e6", A=None, k=1.0, x=64, y=64):
    return g(P_[name](C, A or C), t="translate(%s,%s) scale(%s)" % (f(x), f(y), f(k)))
