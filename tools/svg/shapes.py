"""The shapes shared by clothes, gear and items. Each returns flat parts; an icon puts them through obj()."""
from kit import *
from weapons import hare, SPARK, spark, bolt

T = lambda x, y, a=0, k=1.0: "translate(%s,%s) rotate(%s) scale(%s)" % (f(x), f(y), f(a), f(k))
LT = lambda n: R[n][0]
MD = lambda n: R[n][1]
DK = lambda n: R[n][2]


# ------------------------------------------------------------------------------------------------ clan and other marks
# (small, about -20..20, one colour, drawn over whatever carries them)
def mark(kind, col="#fff3cf", x=64, y=64, k=1.0, a=0, s=None):
    q = dict(
        crab=p("M-9,4Q-10,-6 0,-6Q10,-6 9,4Q6,11 0,11Q-6,11 -9,4Z", col, s, 1.4) + ln("M-9,1Q-17,0 -16,-7M9,1Q17,0 16,-7M-9,6L-17,9M9,6L17,9M-6,10L-11,16M6,10L11,16", col, 3)
             + p("M-19,-8Q-22,-17 -13,-19L-14,-13L-9,-17Q-7,-9 -14,-6ZM19,-8Q22,-17 13,-19L14,-13L9,-17Q7,-9 14,-6Z", col, s, 1.2),
        crane=p("M-20,-4Q-10,-16 2,-6Q6,-14 14,-17L20,-15L14,-12Q8,-6 9,2Q16,2 20,8Q8,8 2,12L-2,19L-3,11Q-8,8 -9,2Q-14,0 -20,-4Z", col, s, 1.4),
        dragon=ln("M-17,15Q-4,22 2,12Q6,2 -6,-1Q-19,-5 -14,-14Q-8,-21 4,-14", col, 6.4) + p("M1,-19L10,-22L21,-15L20,-10L12,-9L17,-5L6,-5L0,-9Z", col, s, 1.2) + ln("M5,-19L-1,-25M10,-21L8,-27M18,-9Q23,-4 21,1", col, 2.6) + "".join(p("M%d,%dl%d,%dl%d,%dZ" % q, col, None) for q in ((-17, -11, -6, 0, 5, 6), (-14, -2, -4, 6, 8, -1), (3, 6, 8, 0, -5, 7), (-3, 15, 4, 8, 5, -9), (-2, -1, 8, -5, -2, 8))) + p("M-14,12L-23,11L-17,20Z", col, None),
        lion=p(star(0, 0, 11, 19, 13), col, s, 1.4) + c(0, 1, 9.5, "#3a2410", None) + p("M-6,-1H-2V2H-6ZM2,-1H6V2H2ZM-3,5H3L0,8Z", col, None),
        phoenix=p("M0,18Q-6,8 -4,0Q-14,4 -20,-8Q-10,-6 -5,-7Q-6,-16 0,-20Q6,-16 5,-7Q10,-6 20,-8Q14,4 4,0Q6,8 0,18Z", col, s, 1.4),
        scorpion=ln("M0,12Q12,10 12,-2Q12,-14 1,-15", col, 5) + p("M2,-20L-8,-14L3,-9Z", col, s, 1.2) + c(0, 9, 7, col, None, ry=8) + ln("M-6,7L-14,3M-6,11L-15,11M-5,14L-13,18M4,15L10,19", col, 2.8) + p("M-14,2Q-20,-2 -17,-8L-12,-2Z", col, None),
        unicorn=p("M-12,18Q-15,2 -5,-6L-3,-13L2,-8L16,-20L8,-5Q14,0 16,7L10,11L2,7Q2,13 6,18Z", col, s, 1.4),
        mantis=p("M0,-19Q10,-10 6,0Q14,2 17,-6Q20,8 7,9Q5,17 0,20Q-5,17 -7,9Q-20,8 -17,-6Q-14,2 -6,0Q-10,-10 0,-19Z", col, s, 1.4),
        imperial=p(petals(0, 0, 12, 19, 3.6), col, s, 1.0) + c(0, 0, 4.4, "#7a4a12", None),
        sun=c(0, 0, 9, col, None) + p("".join("M%s,%sL%s,%sL%s,%sZ" % tuple(f(v) for v in (12 * math.cos(b - .22), 12 * math.sin(b - .22), 19 * math.cos(b), 19 * math.sin(b), 12 * math.cos(b + .22), 12 * math.sin(b + .22))) for b in [i * math.pi / 4 for i in range(8)]), col, None),
        lotus=p(petals(0, 6, 5, 22, 6, a0=-162) + "", col, s, 1.0),
        plum=p(petals(0, 0, 5, 18, 9, notch=0), col, s, 1.4) + c(0, 0, 4, "#7a2a3a", None),
        eye=p("M-19,0Q0,-17 19,0Q0,17 -19,0Z", col, s, 1.4) + c(0, 0, 7, INK, None) + c(-2, -2, 2.2, "#ffffff", None),
        waves="".join(ln("M-18,%dQ-13,%d -8,%dQ-3,%d 2,%dQ7,%d 12,%dQ15,%d 18,%d" % (y, y - 9, y, y + 7, y, y - 9, y, y + 4, y - 1), col, 3.6) for y in (-9, 2, 13)),
        spiral=ln("M2,1Q-3,5 -6,0Q-8,-8 1,-9Q12,-8 11,3Q8,15 -5,13Q-18,9 -16,-5", col, 4.4),
        mountain=p("M-20,14L-7,-10L0,1L6,-6L20,14Z", col, s, 1.4),
        flame=p("M1,-20Q4,-10 11,-4Q17,4 11,13Q6,19 0,19Q-10,18 -13,9Q-14,0 -6,-6Q-6,0 -3,2Q-5,-10 1,-20Z", col, s, 1.4),
        moon=p("M7,-17A18,18 0 1 0 7,17A14,14 0 1 1 7,-17Z", col, s, 1.4),
        skull=p("M0,-17Q15,-17 15,-2Q15,5 9,8L8,15H-8L-9,8Q-15,5 -15,-2Q-15,-17 0,-17Z", col, s, 1.4) + c(-6, -1, 4.2, INK, None) + c(6, -1, 4.2, INK, None) + p("M0,4L-2,8H2Z", INK, None),
        snake=ln("M-15,16H6Q16,16 14,8Q12,2 0,3Q-13,3 -12,-5Q-10,-12 2,-11", col, 5.4) + p("M0,-18Q12,-20 17,-11Q12,-5 0,-6Z", col, None) + ln("M17,-11L23,-14M17,-11L23,-8", col, 2),
        lines="".join(ln("M%d,%dH%d" % (-15, y, w), col, 3) for y, w in ((-10, 15), (-2, 11), (6, 15), (14, 4))),
        script=ln("M-6,-16V-9M-12,-9H12M0,-16V15M-9,1H9M-11,11Q-5,7 -2,1M11,12Q5,8 2,1", col, 3.2),
        x=ln("M-12,-12L12,12M12,-12L-12,12", col, 6), dot=c(0, 0, 9, col, None), ring=c(0, 0, 13, "none", col, 5),
        blades=ln("M-15,-15L15,15M15,-15L-15,15", col, 4) + ln("M-15,8L-8,15M15,8L8,15", col, 3.4),
        hand=p("M-10,18V2L-14,-6L-10,-9L-6,-2V-16H-2V-3H0V-19H4V-3H6V-16H10V6Q10,14 6,18Z", col, s, 1.2),
        note=ln("M-6,12V-14L12,-18V8", col, 3.4) + c(-10, 12, 5.6, col, None) + c(8, 8, 5.6, col, None),
        heart=p("M0,16Q-18,2 -16,-7Q-13,-16 -5,-14Q-1,-12 0,-8Q1,-12 5,-14Q13,-16 16,-7Q18,2 0,16Z", col, s, 1.4),
        go=c(-7, 0, 9, INK, col, 2) + c(8, 3, 9, "#ffffff", INK, 1.6),
        coin=c(0, 0, 15, col, None) + p("M-5,-5H5V5H-5Z", INK, None),
        star=p(star(0, 0, 5, 19, 8), col, s, 1.2), spark=p(SPARK, col, s, 1.2, transform="scale(1.25)"),
        net=ln("M-18,-9L9,18M-18,9L9,-18M-9,-18L18,9M-9,18L18,-9", col, 3),
        feather=p("M-14,18Q-16,-4 14,-20Q16,0 -4,10L-10,12Z", col, s, 1.2),
        fist=r(-14, -11, 27, 23, col, s, 1.2, rx=6) + ln("M-14,-3H-3M-14,4H-3M3,-11Q8,-2 2,3H-4", INK, 2.2),
        paw=c(0, 7, 9.5, col, None, ry=8) + c(-12, -3, 4.4, col, None, ry=5.6) + c(-4.5, -10, 4.4, col, None, ry=5.8) + c(4.5, -10, 4.4, col, None, ry=5.8) + c(12, -3, 4.4, col, None, ry=5.6),
    )
    return g(q[kind], t=T(x, y, a, k))


def disc(col, kind, r_=16, x=64, y=64, k=.72, ink="#fff3cf", edge="gold"):
    return c(x, y, r_, ball(col), INK, 2) + c(x, y, r_ - 1.6, "none", MD(edge), 2.2) + mark(kind, ink, x, y, k * r_ / 16)


# ------------------------------------------------------------------------------------------------ clothes
def robe(body="blue", lining="white", obi="gold", trim=None, hem=None, crest=None, pattern=None, hakama=None, knot=True):
    """A kimono or over-robe hung out, sleeves wide."""
    sh = "M49,17H79L95,21L122,29Q125,54 124,80L100,82Q98,68 93,58L97,115Q64,121 31,115L35,58Q30,68 28,82L4,80Q3,54 6,29L33,21Z"
    s = p(sh, lin(LT(body), MD(body), DK(body), a=70, o=(0, .45, 1)))
    if pattern:
        s += clip(sh, pattern)
    if hem:
        s += clip(sh, p("M28,104Q64,112 100,104V122H28Z", hem, INK, 1.8), p("M0,68L32,71V90H0ZM128,68L96,71V90H128Z", hem, INK, 1.8))
    if hakama:
        q = "M35,72H93L99,116Q64,122 29,116Z"
        s += p(q, hakama) + ln("M50,76L46,116M64,76V118M78,76L82,116", DK(hakama), 2.4)
    s += p("M50,18L64,46L78,18L70,15H58Z", lining, INK, 2)
    s += p("M50,17L68,62L61,70L41,22ZM78,17L60,62L67,70L87,22Z", trim or lining, INK, 2.2)
    s += ln("M36,28Q32,44 35,62M92,28Q96,44 93,62", DK(body), 2.4, opacity=.8) + ln("M10,34Q9,56 10,74M118,34Q119,56 118,74", LT(body), 2, opacity=.35)
    s += r(34, 62, 60, 15, obi, INK, 2.2, rx=2) + (r(57, 59, 14, 21, obi, INK, 2, rx=3) if knot else "") + ln("M36,69.5H56M72,69.5H92", LT(obi), 1.8, opacity=.7)
    if crest:
        s += mark(crest, "#fff3cf", 45, 41, .42) + mark(crest, "#fff3cf", 83, 41, .42)
    return p(sh, INK, INK, 3) + s


def armour(plate="iron", lace="blue", trim="gold", crest=None, sode=True, heavy=False, scale=False):
    """A laced cuirass with shoulder plates and skirt tassets."""
    s = ""
    for i, x in enumerate((30, 47, 64, 81)):                                                # kusazuri
        s += p("M%s,82H%sL%s,112Q%s,117 %s,112Z" % (f(x), f(x + 17), f(x + 18 + (i - 1.5) * 2), f(x + 8.5 + (i - 1.5) * 2), f(x - 1 + (i - 1.5) * 2)), plate, INK, 2.2)
        for y in (90, 98, 106):
            s += ln("M%s,%sH%s" % (f(x + 2 + (i - 1.5)), y, f(x + 15 + (i - 1.5))), MD(lace), 3.4)
    body = "M38,24Q64,34 90,24L96,50Q94,70 97,84Q64,92 31,84Q34,70 32,50Z"
    s += p(body, lin(*R[plate], a=70))
    rows = (44, 54, 64, 74)
    if scale:
        s += clip(body, "".join(p("M%s,%sV%sQ%s,%s %s,%sV%sZ" % tuple(f(v) for v in (x, y, y + 7, x + 4, y + 12, x + 8, y + 7, y)), plate, INK, 1.4) for y in range(38, 88, 9) for x in range(26 + (y % 2) * 4, 102, 8)))
    s += clip(body, "".join(ln("M30,%sQ64,%s 98,%s" % (y, y + 9, y), MD(lace), 3.8, stroke_dasharray="5 3.4", stroke_linecap="butt") for y in rows))
    s += p("M37,24Q64,34 91,24L93,35Q64,45 35,35Z", trim, INK, 2) + p("M30,80Q64,89 98,80L98,88Q64,96 30,88Z", trim, INK, 2)
    if crest:
        s += disc("black" if plate != "black" else "crimson", crest, 14.5, 64, 60)
    if sode:
        w = 25 if heavy else 21
        for k in (1, -1):
            q = "M0,0Q%s,-6 %s,2L%s,42Q%s,47 2,42Z" % (f(w * .6), f(w), f(w + 3), f(w * .5))
            t = p(q, plate, INK, 2.4) + "".join(ln("M2,%sH%s" % (y, f(w - .5)), MD(lace), 3.6, stroke_dasharray="4.6 3", stroke_linecap="butt") for y in (10, 19, 28, 37)) + p("M0,0Q%s,-6 %s,2V7Q%s,-1 0,5Z" % (f(w * .6), f(w), f(w * .6)), trim, INK, 1.8)
            s += g(t, t="translate(%s,20) scale(%s,1) rotate(-9)" % (f(64 + k * 28), k))
    return p("M46,16Q64,30 82,16L86,26Q64,36 42,26Z", DK(plate), INK, 2.2) + s


def miko():
    return robe("white", "red", "red", trim="white", hakama="red", knot=True) + ln("M64,80L56,96M64,80L73,97", LT("white"), 3.6)


def dress(body="navy", apron="white", collar="white"):
    """A maid's plain kimono with an apron."""
    q = "M42,56Q64,62 86,56L94,112Q64,120 34,112Z"
    return robe(body, collar, "white", trim=collar) + p(q, apron) + ln("M52,64L48,112M76,64L80,112", MD("white"), 2) + r(38, 58, 52, 8, apron, INK, 2, rx=2) + ln("M40,38Q52,54 44,58M88,38Q76,54 84,58", LT(apron), 4)


def shinobi():
    s = robe("black", "crimson", "crimson", trim="black")
    return s + ln("M4,64L30,66M124,64L98,66M4,71L29,73M124,71L99,73", MD("crimson"), 2.8) + p("M40,84L88,98M88,84L40,98", "none", MD("crimson"), 3.4)


def mawashi(col="red", deco=None, crest=None, extra=""):
    """A wrestler's belt: thick folded silk, a knot, stiff fringe."""
    s = p("M50,58H78L74,112Q64,120 54,112Z", lin(LT(col), MD(col), DK(col), a=0)) + ln("M58,66V110M64,66V114M70,66V110", DK(col), 2)
    s += p("M10,44Q64,66 118,44L116,72Q64,96 12,72Z", lin(LT(col), MD(col), DK(col), a=90, o=(0, .5, 1))) + ln("M12,53Q64,76 116,53M12,62Q64,86 116,62", DK(col), 2.2)
    for x in (22, 32, 42, 84, 94, 104):
        y = 72 + 11 * (1 - ((x - 63) / 52.0) ** 2)
        s += r(x, y - 2, 5.4, 26 - abs(x - 63) * .12, col, INK, 1.7, rx=2.4)
    s += (deco or "") + (disc("black", crest, 17, 64, 66) if crest else "") + extra
    return s


# ------------------------------------------------------------------------------------------------ hats
def jingasa(col="black", crest=None, rim="gold", under="crimson"):
    s = p("M8,82Q64,108 120,82Q116,92 64,99Q12,92 8,82Z", DK(under)) + ln("M36,92Q50,120 64,120Q78,120 92,92", MD("red"), 4)
    s += p("M64,24Q72,26 78,34L120,80Q122,86 114,87Q64,104 14,87Q6,86 8,80L50,34Q56,26 64,24Z", lin(LT(col), MD(col), DK(col), a=60, o=(0, .4, 1)))
    s += ln("M9,81Q64,102 119,81", MD(rim), 3.6) + ln("M50,36Q44,60 34,86M78,36Q84,60 94,86", DK(col), 1.8, opacity=.6)
    return s + (disc(col if col != "black" else "crimson", crest, 15, 64, 64) if crest else "") + c(64, 25, 6, rim, INK, 2, ry=4)


def kasa(col="straw", wide=True):
    s = p("M4,84Q64,112 124,84Q118,98 64,103Q10,98 4,84Z", DK(col)) + ln("M34,94Q50,122 64,122Q78,122 94,94", MD("red"), 3.6)
    d = "M64,28Q70,28 74,32L124,82Q126,88 118,89Q64,106 10,89Q2,88 4,82L54,32Q58,28 64,28Z"
    s += p(d, lin(*R[col], a=60)) + clip(d, *["".join(ln("M64,26L%d,110" % x, DK(col), 1.8, opacity=.75) for x in range(-14, 146, 13)), "".join(ln("M%d,%dQ64,%d %d,%d" % (64 - w, y, y + h, 64 + w, y), DK(col), 2, opacity=.8) for w, y, h in ((18, 44, 8), (32, 58, 13), (48, 73, 18)))])
    return s


def eboshi(col="black"):
    s = p("M30,96Q24,40 56,18Q86,10 100,34Q96,40 88,42Q96,66 98,96Q64,110 30,96Z", lin(LT(col), MD(col), DK(col), a=50, o=(0, .45, 1)))
    return s + ln("M88,42Q70,34 58,46M40,90Q36,58 52,36", LT(col), 2.6, opacity=.7) + p("M28,92Q64,107 100,92L100,101Q64,116 28,101Z", "white", INK, 2.2) + ln("M44,104Q52,122 64,122Q76,122 84,104", MD("violet"), 4)


def headband(col="white", dot="red", tails=True):
    s = ""
    if tails:
        s += p("M98,58Q116,62 122,84L112,82L110,92Q102,76 92,68ZM98,62Q108,80 104,108L96,100L90,108Q94,86 88,70Z", col)
    s += p("M12,50Q56,30 100,52L102,72Q56,52 12,72Q8,60 12,50Z", lin(LT(col), MD(col), DK(col), a=90)) + ln("M16,60Q56,42 98,62", DK(col), 1.8, opacity=.6) + p("M94,48Q108,52 106,64Q104,76 94,74Q88,62 94,48Z", col)
    return s + (c(52, 52, 8.5, dot, None) if dot else "")


def kabuto(bowl="iron", lace="blue", crest="gold", mark_=None, ridges=True):
    s = p("M20,66Q4,84 10,104Q22,112 34,106L42,78ZM108,66Q124,84 118,104Q106,112 94,106L86,78Z", bowl)
    s += "".join(ln(q, MD(lace), 3.4) for q in ("M13,88Q24,96 38,92", "M12,97Q24,105 36,100", "M115,88Q104,96 90,92", "M116,97Q104,105 92,100"))
    d = "M22,76Q20,24 64,22Q108,24 106,76Q64,60 22,76Z"
    s += p(d, lin(LT(bowl), MD(bowl), DK(bowl), a=60))
    if ridges:
        s += clip(d, *[ln("M64,18Q%d,40 %d,82" % (64 + x * .8, 64 + x), DK(bowl), 2.2) for x in (-34, -18, 0, 18, 34)])
    s += p("M18,74Q64,54 110,74L104,86Q64,68 24,86Z", crest if crest != "none" else bowl, INK, 2.2)
    if crest != "none":
        s += p("M60,58Q32,48 26,8Q42,30 60,40ZM68,58Q96,48 102,8Q86,30 68,40Z", crest)
        s += c(64, 50, 10, ball(crest), INK, 2.2) + (mark(mark_, DK(crest), 64, 50, .42) if mark_ else "")
    return s


# ------------------------------------------------------------------------------------------------ masks
def face(col="paper", brow=INK, lip="red", eyes=INK, cheeks=None, horns=None, extra="", cords="red", mouth="calm", crack=False):
    s = ln("M20,46Q4,58 8,84M108,46Q124,58 120,84", MD(cords), 5) if cords else ""
    if horns:
        s += p("M34,34Q20,24 24,4Q36,10 50,26ZM94,34Q108,24 104,4Q92,10 78,26Z", horns)
    d = "M64,12Q102,14 104,52Q104,92 64,118Q24,92 24,52Q26,14 64,12Z"
    s += p(d, lin(LT(col), MD(col), DK(col), a=60, o=(0, .55, 1)))
    if cheeks:
        s += c(39, 72, 8, cheeks, None, opacity=.55) + c(89, 72, 8, cheeks, None, opacity=.55)
    if mouth == "oni":
        s += p("M32,40L58,50L56,58Q42,58 32,40ZM96,40L70,50L72,58Q86,58 96,40Z", INK, None) + c(47, 52, 3.6, "yellow", None) + c(81, 52, 3.6, "yellow", None)
        s += p("M38,78Q64,70 90,78Q86,102 64,104Q42,102 38,78Z", INK, None) + p("M42,79L48,94L54,78ZM86,79L80,94L74,78ZM52,102L56,90L60,103ZM76,102L72,90L68,103Z", "cream", None)
        s += ln("M30,36L56,46M98,36L72,46", brow, 5) + p("M58,58Q64,54 70,58L74,70Q64,75 54,70Z", DK(col), INK, 1.8)
    else:
        s += p("M34,50Q46,43 57,52Q46,58 34,50ZM94,50Q82,43 71,52Q82,58 94,50Z", eyes, None)
        s += (c(45, 31, 6, brow, None, ry=3.6) + c(83, 31, 6, brow, None, ry=3.6)) if mouth == "calm" else ln("M34,38Q46,30 58,38M94,38Q82,30 70,38", brow, 4.4)
        s += ln("M64,50Q59,66 62,72H68", DK(col), 2.6)
        s += {"calm": p("M52,86Q64,80 76,86Q64,95 52,86Z", lip, INK, 1.6), "smile": p("M44,82Q64,92 84,82Q78,100 64,101Q50,100 44,82Z", lip, INK, 1.8), "sad": ln("M50,92Q64,82 78,92", MD(lip), 5), "none": "", "wide": p("M46,84H82Q80,98 64,99Q48,98 46,84Z", INK, None)}[mouth]
    if crack:
        s += ln("M74,14L68,32L78,44L70,56", INK, 2.6)
    return s + extra


def halfmask(col="black", trim="crimson", pattern=None):
    d = "M22,52Q64,36 106,52Q110,84 88,102Q64,114 40,102Q18,84 22,52Z"
    s = ln("M24,58Q6,54 4,40M104,58Q122,54 124,40", MD(trim), 5.5) + p(d, lin(LT(col), MD(col), DK(col), a=60))
    s += clip(d, ln("M20,66Q64,50 108,66M24,80Q64,66 104,80M34,95Q64,84 94,95", DK(col), 2.6), p("M20,50Q64,34 108,50L108,58Q64,42 20,58Z", trim, None))
    return s + p(d, "none") + (pattern or "") + ln("M64,46V66", DK(col), 2)


def hoodmask(col="black"):
    d = "M64,10Q108,12 108,62Q108,104 64,118Q20,104 20,62Q20,12 64,10Z"
    return p(d, lin(LT(col), MD(col), DK(col), a=60)) + p("M26,50Q64,40 102,50L100,70Q64,62 28,70Z", "skin", INK, 2.2) + p("M36,57Q46,52 56,59Q46,63 36,57ZM92,57Q82,52 72,59Q82,63 92,57Z", INK, None) + ln("M28,78Q64,68 100,78M32,92Q64,80 96,92M44,107Q64,96 84,107M30,38Q64,26 98,38", DK(col), 2.6) + p("M102,40Q120,36 124,48Q116,54 104,54ZM106,56Q120,62 118,74Q108,70 102,62Z", col)


# ------------------------------------------------------------------------------------------------ charms, jewels
def cord(col="red", y=44, k=1.0):
    """A looped neck cord ending at (64, y)."""
    return ln("M64,%sQ34,%s 30,20Q34,6 64,8Q94,6 98,20Q94,%s 64,%s" % (y, y - 8, y - 8, y), INK, 7.4) + ln("M64,%sQ34,%s 30,20Q34,6 64,8Q94,6 98,20Q94,%s 64,%s" % (y, y - 8, y - 8, y), MD(col), 3.8) + c(64, y, 5, col, INK, 2)


def pearl(col="white", x=64, y=64, r_=30):
    return c(x, y, r_, rad(LT(col), MD(col), DK(col), cx=.36, cy=.3, r=.8, o=(0, .55, 1))) + c(x - r_ * .34, y - r_ * .38, r_ * .24, "#ffffff", None, ry=r_ * .17, opacity=.9) + ln("M%s,%sA%s,%s 0 0 0 %s,%s" % tuple(f(v) for v in (x + r_ * .1, y + r_ * .74, r_ * .8, r_ * .8, x + r_ * .72, y + r_ * .2)), "#ffffff", r_ * .09, opacity=.5)


def bead(col="jade", x=64, y=78, r_=24, hole=True):
    return pearl(col, x, y, r_) + (c(x, y, r_ * .26, INK, DK(col), 2) if hole else "")


def omamori(col="crimson", mk=None, cordc="gold", mkcol="#fff0c0", word=False):
    """A brocade charm pouch."""
    s = ln("M52,32Q50,8 64,8Q78,8 76,32", MD(cordc), 5) + p("M40,34L50,24H78L88,34L92,112Q64,120 36,112Z", lin(LT(col), MD(col), DK(col), a=60))
    s += ln("M38,42H90", MD(cordc), 4) + c(64, 33, 6, cordc, INK, 2) + ln("M60,37L52,50M68,37L76,50", MD(cordc), 3.4)
    s += r(47, 54, 34, 50, lin(LT(cordc), MD(cordc), a=60), INK, 2, rx=3) + (mark(mk, DK(col), 64, 79, .74) if mk else mark("script", DK(col), 64, 79, .8))
    return s


def inro(col="black", crest=None, bands=True, net="jade", k="gold"):
    """A tiered medicine case with its cord and toggle."""
    s = ln("M44,40Q34,18 58,12M84,40Q94,18 70,12", MD("red"), 4) + c(64, 12, 9, net)
    s += p("M34,46Q64,38 94,46V104Q64,116 34,104Z", lin(LT(col), MD(col), DK(col), a=30))
    if bands:
        s += "".join(ln("M35,%dQ64,%d 93,%d" % (y, y + 8, y), DK(col), 2.4) + ln("M35,%dQ64,%d 93,%d" % (y + 2, y + 10, y + 2), LT(col), 1.4, opacity=.5) for y in (58, 74, 90))
    return s + (mark(crest, MD(k), 64, 79, .95) if crest else "") + r(30, 60, 6, 32, k, INK, 1.8, rx=2) + r(92, 60, 6, 32, k, INK, 1.8, rx=2)


def pouch(col="hide", tie="gold", mk=None, coins=False, mkcol="#fff0c0"):
    s = ""
    if coins:
        s += "".join(c(x, y, 9, "gold", INK, 2) + p("M%s,%sh5v5h-5Z" % (f(x - 2.5), f(y - 2.5)), INK, None) for x, y in ((100, 106), (112, 96), (18, 108)))
    s += p("M50,36Q40,20 34,18Q46,10 58,16Q64,8 72,16Q84,10 94,18Q88,22 78,36Z", col) + p("M48,38Q12,64 18,96Q24,116 64,116Q104,116 110,96Q116,64 80,38Z", rad(LT(col), MD(col), DK(col), cx=.35, cy=.3, r=.85))
    s += r(44, 32, 40, 10, tie, INK, 2.2, rx=5) + ln("M80,38Q94,42 92,56M78,40Q86,48 82,60", MD(tie), 4) + ln("M52,46Q40,62 38,76M76,48Q84,56 88,66", DK(col), 2.2, opacity=.7)
    return s + (mark(mk, mkcol, 64, 82, 1.0) if mk else "")


def ring(col="gold", gem=None, snake=False):
    s = c(64, 76, 36, "none", INK, 17, ry=33) + c(64, 76, 36, "none", lin(LT(col), MD(col), DK(col), LT(col), a=50), 12, ry=33)
    if snake:
        s += "".join(ln("M%s,%sL%s,%s" % tuple(f(v) for v in (64 + 31 * math.cos(a), 76 + 28 * math.sin(a), 64 + 41 * math.cos(a), 76 + 38 * math.sin(a))), DK(col), 2) for a in [i * .42 for i in range(15)])
        s += p("M44,50Q40,28 62,26Q86,24 88,40Q80,50 66,48Q56,48 52,54Z", col) + c(74, 36, 3.4, "red", INK, 1.4) + ln("M86,41L98,38M86,42L97,46", MD("red"), 2.6)
    elif gem:
        s += p("M44,40L52,24H76L84,40L64,58Z", gem) + ln("M44,40H84M52,24L58,40L64,58L70,40L76,24", LT(gem), 1.8, opacity=.8)
    return s


def beads(col="wood", big="jade", tas="crimson", n=15, extra=""):
    s = ""
    for i in range(n):
        a = math.radians(90 + (i + .5) * 360 / n)
        s += c(64 + 40 * math.cos(a), 56 + 38 * math.sin(a), 8.8, ball(col), INK, 2)
    return s + c(64, 95, 10.5, ball(big), INK, 2) + p("M58,104H70L74,124Q64,128 54,124Z", tas, INK, 2) + ln("M61,108L59,123M67,108L69,123", DK(tas), 1.6) + extra


def hairpin(head, col="gold", col2=None):
    """Two long prongs, the ornament at the upper right."""
    return p("M18,112L82,40L88,46L24,118Q16,122 18,112Z", col) + p("M10,98L74,32L79,37L16,104Q8,108 10,98Z", col2 or col) + head


def claw_shape(col="red"):
    """A crab's claw, points up."""
    return p("M42,112Q28,94 34,72Q18,50 34,18Q42,36 58,46L64,20Q100,28 102,62Q102,84 80,94L74,114Z", lin(LT(col), MD(col), DK(col), a=50)) + ln("M58,46Q52,60 62,72", INK, 3.4) + "".join(p("M%d,%dl6,-3l-2,7Z" % q, "cream", INK, 1.2) for q in ((60, 48), (62, 40), (46, 44))) + ln("M40,98Q56,106 74,100", DK(col), 3)


def fan(col="crimson", ribs="black", deco=None, metal=False, n=7, tas=None, edge="gold"):
    """An open folding fan."""
    def pt(a, q):
        return 64 + q * math.cos(math.radians(a)), 102 + q * math.sin(math.radians(a))
    a0, a1 = -166, -14
    s = ""
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        x, y = pt(a, 88)
        s += ln("M64,102L%s,%s" % (f(x), f(y)), INK, 7) + ln("M64,102L%s,%s" % (f(x), f(y)), MD(ribs), 3.8)
    o = [pt(a0 + (a1 - a0) * i / (2 * n), 90 - (i % 2) * 3.5) for i in range(2 * n + 1)]
    q = [pt(a0 + (a1 - a0) * i / (2 * n), 40 - (i % 2) * 2) for i in range(2 * n, -1, -1)]
    d = poly(o + q)
    s += p(d, rad(LT(col), MD(col), DK(col), cx=.4, cy=.2, r=1.0))
    s += clip(d, *["".join(p(poly([(64, 102), pt(a0 + (a1 - a0) * (2 * i + 1) / (2 * n), 96), pt(a0 + (a1 - a0) * (2 * i + 2) / (2 * n), 96)]), "#120820", None, opacity=.22) for i in range(n)), deco or ""])
    s += p(poly(o, False), "none", MD(edge), 4) + p(poly(o, False), "none", INK, 1.4, transform="translate(0,-2)")
    return s + (ln("M64,104Q50,112 44,124M64,104Q60,116 56,126", MD(tas), 5) if tas else "") + c(64, 102, 7, edge, INK, 2.4)


def mirror(back="bronze", glass="ice", handle=True, crack=False, kite=False):
    s = (r(57, 84, 14, 38, back, rx=5) + ln("M57,96H71M57,106H71", DK(back), 2.4)) if handle else ""
    if kite:
        s += p("M64,8L112,52L64,118L16,52Z", back) + p("M64,20L100,52L64,103L28,52Z", lin("#ffffff", LT(glass), MD(glass), a=60), INK, 2)
        return s + ln("M46,48L60,34M48,62L74,36", "#ffffff", 4, opacity=.9)
    s += c(64, 50, 43, back) + c(64, 50, 34, lin(LT(glass), MD(glass), DK(glass), a=60), INK, 2.4) + ln("M42,46Q46,30 62,26M44,58L70,32", "#ffffff", 4, opacity=.85)
    return s + (ln("M70,18L62,40L76,50L58,78", INK, 2.6) if crack else "")


def shard(col="crimson", x=0, light="#ffffff"):
    s = p("M58,8L84,44L76,102L56,120L40,86L44,40Z", MD(col)) + p("M58,8L84,44L62,54Z", LT(col), INK, 1.8) + p("M58,8L62,54L44,40Z", MD(col), INK, 1.8) + p("M62,54L84,44L76,102L60,92Z", DK(col), INK, 1.8) + p("M44,40L62,54L60,92L40,86Z", LT(col), INK, 1.8, opacity=.9) + p("M40,86L60,92L56,120Z", DK(col), INK, 1.8)
    return s + ln("M52,24L49,38M50,54L48,76", light, 3, opacity=.85)


def crystal(col="ice", col2=None):
    k = col2 or col
    s = p("M30,112L18,66L34,48L48,68L50,112Z", MD(k)) + p("M18,66L34,48L36,112H30Z", LT(k), INK, 1.8)
    s += p("M78,112L84,60L100,46L112,72L98,112Z", MD(k)) + p("M84,60L100,46L94,112H78Z", LT(k), INK, 1.8)
    return s + p("M42,114L40,38L62,8L86,38L84,114Z", MD(col)) + p("M40,38L62,8L64,114H42Z", LT(col), INK, 1.8) + p("M62,8L86,38L74,46Z", LT(col), INK, 1.6, opacity=.8) + ln("M50,44V96", "#ffffff", 4, opacity=.9)


# ------------------------------------------------------------------------------------------------ paper
def scroll(paper="paper", ends="crimson", mk=None, mkcol="#7a2030", tie=None, seal=None, stain=None, k=1.0):
    """An open hanging scroll with rollers."""
    s = p("M30,22H98V104H30Z", lin(LT(paper), MD(paper), a=70))
    s += (ln("M42,40H86M42,50H78M42,60H86M42,70H72M42,80H84", "#6a5236", 3) if not mk else "")
    if stain:
        s += p("M66,64Q80,56 90,66Q98,80 84,90Q86,100 80,103Q76,92 66,90Q52,80 66,64Z", stain, None, opacity=.9) + c(50, 84, 5, stain, None) + c(56, 40, 4, stain, None)
    s += (mark(mk, mkcol, 64, 62, 1.25 * k) if mk else "")
    for y in (12, 96):
        s += r(20, y, 88, 18, lin(LT(paper), MD(paper), DK(paper), a=90), rx=6) + r(12, y + 2, 12, 14, ends, rx=4) + r(104, y + 2, 12, 14, ends, rx=4)
    return s + (c(84, 86, 8.5, seal, INK, 1.8) if seal else "")


def rolled(paper="paper", tie="red", ends="gold", seal=None):
    """A rolled scroll lying corner to corner, tied."""
    s = r(12, -15, 112, 30, lin(LT(paper), MD(paper), DK(paper), a=90), rx=5) + r(2, -9, 14, 18, ends, rx=5) + r(120, -9, 14, 18, ends, rx=5) + ln("M20,-15V15M116,-15V15", DK(paper), 2.4)
    s += ln("M22,8H114", DK(paper), 2) + r(58, -17, 18, 34, tie, rx=3) + p("M67,0Q50,24 44,20Q48,8 67,0ZM67,0Q84,24 92,22Q88,8 67,0Z", tie)
    return g(s, c(67, 1, 8, seal or tie, INK, 2.2), t="translate(16,112) rotate(-45)")


def letter(paper="paper", seal="red", mk=None, tie=None, back=False):
    """A folded letter, wrapped and sealed."""
    s = p("M22,24L106,16L110,104L26,112Z", lin(LT(paper), MD(paper), a=60)) + p("M22,24L106,16L70,68Q64,74 58,69Z", lin(LT(paper), MD(paper), DK(paper), a=90)) + ln("M26,112L56,68M110,104L76,64", DK(paper), 2.2)
    if tie:
        s += ln("M64,19L68,109M23,66L109,60", MD(tie), 5)
    return s + c(65, 68, 15, ball(seal), INK, 2.4) + (mark(mk, LT(seal), 65, 68, .56) if mk else c(65, 68, 8, "none", LT(seal), 2.2))


def note(paper="paper", mk="lines", ink="#4c3a2a", fold=True, seal=None, burnt=False, torn=False):
    """A loose sheet."""
    d = "M26,14H84L104,34V114H26Z" if fold else "M26,14H102V114H26Z"
    if burnt:
        d = "M26,14L60,18L84,10L104,26L98,50L106,72L92,84L96,104L70,98L58,116L30,110L34,84L22,66L30,42Z"
    if torn:
        d = "M26,16L96,12L102,60L94,70L104,82L98,112L74,106L60,114L44,106L26,112Z"
    s = p(d, lin(LT(paper), MD(paper), a=60)) + (p("M84,14L104,34H84Z", DK(paper), INK, 2) if fold and not burnt and not torn else "")
    if burnt:
        s += p(d, "none", "#6b2c10", 6, opacity=.55) + p(d, "none", INK, 2.4)
    s += mark(mk, ink, 63, 64, 1.7) if mk else ""
    return s + (c(84, 92, 11, ball(seal), INK, 2) + c(84, 92, 5.5, "none", LT(seal), 1.8) if seal else "")


def bundle(paper="paper", tie="red", n=3, seal=None):
    s = "".join(g(r(-40, -30, 80, 60, lin(LT(paper), MD(paper), a=60), rx=3) + p("M-40,-30L0,4L40,-30", "none", DK(paper), 2.4), t=T(64, 66, a, 1)) for a in (-22, -10, 3)[:n])
    return s + g(ln("M0,-30V30M-40,2H40", MD(tie), 6) + p("M0,2Q-20,-16 -22,-2Q-20,8 0,2ZM0,2Q20,-16 22,-2Q20,8 0,2ZM0,2L-10,20M0,2L11,19", tie, INK, 2), t=T(64, 66, 3)) + (c(92, 96, 11, ball(seal), INK, 2.2) if seal else "")


def book(col="navy", mk=None, label="paper", mkcol="#fff0c0", thick=16, stitch="cream"):
    """A side-stitched book."""
    s = p("M28,26L92,14L106,96L42,112Z", DK(col)) + p("M24,20L34,17L46,102L106,90L106,98L42,112Z", "paper", INK, 2) + "".join(ln("M%s,%sL106,%s" % (f(44 - i), f(104.5 + i * 2.2), f(92 + i * 2.2)), DK("paper"), 1.3) for i in range(3))
    d = "M22,18L88,8L102,88L38,102Z"
    s += p(d, lin(LT(col), MD(col), DK(col), a=60, o=(0, .4, 1))) + ln("M31,17L46.6,100", DK(col), 2) + "".join(ln("M%s,%sl%s,-1.4" % (f(24.4 + i * 3.9), f(29 + i * 20.5), f(8.4)), MD(stitch), 3) for i in range(4))
    if mk:
        return s + g(mark(mk, mkcol, 0, 0, 1.35), t=T(69, 53, -9))
    return s + p("M58,22L78,19L84,56L64,59Z", label, INK, 1.8) + g(mark("script", INK, 0, 0, .66), t=T(71, 39, -9))


def ledger(col="hide", mk="coin"):
    return book(col, mk)


def map_(paper="paper", route="red", mk="x", burnt=False, sea=False):
    d = "M12,28L44,16L84,28L116,16V100L84,112L44,100L12,112Z"
    if burnt:
        d = "M14,30L44,18L60,24L84,28L104,14L116,24L110,48L118,70L108,82L110,102L84,112L64,104L44,100L24,112L12,98L18,72L10,54Z"
    s = p(d, lin(LT(paper), MD(paper), a=60)) + clip(d, p("M44,0V128H84V0Z", DK(paper), None, opacity=.35))
    s += clip(d, p("M0,70Q20,60 34,72Q50,88 70,78Q92,70 128,86V128H0Z" if sea else "M12,44Q40,36 50,50Q60,64 90,50L118,44V16H12Z", MD("sky") if sea else MD("leaf"), None, opacity=.65))
    s += ln("M24,88Q36,66 54,70Q70,74 74,58Q78,42 98,40", MD(route), 4.6, stroke_dasharray="8 6") + mark(mk, MD(route), 100, 38, .62) + c(24, 88, 5, route, INK, 1.8)
    if burnt:
        s += p(d, "none", "#6b2c10", 6, opacity=.5)
    return s + p(d, "none", INK, 2.4) + ln("M44,17V100M84,28V111", DK(paper), 1.8, opacity=.7)


def chart():
    """A brass star chart."""
    s = c(64, 64, 52, ball("brass")) + c(64, 64, 42, rad("#46589c", "#1c2560", "#0c1030", cx=.4, cy=.3, r=.9), INK, 2.2) + c(64, 64, 28, "none", MD("gold"), 1.8) + ln("M64,22V106M22,64H106", MD("gold"), 1.6, opacity=.7)
    for i in range(24):
        a = i * math.pi / 12
        s += ln("M%s,%sL%s,%s" % tuple(f(v) for v in (64 + 45 * math.cos(a), 64 + 45 * math.sin(a), 64 + 49 * math.cos(a), 64 + 49 * math.sin(a))), DK("brass"), 2)
    for x, y, k in ((50, 44, .5), (72, 38, .38), (86, 58, .55), (74, 78, .42), (48, 76, .6), (60, 58, .3)):
        s += p(SPARK, "#fff4c4", None, transform=T(x, y, 0, k * .8))
    return s + ln("M50,44L72,38L86,58L74,78L48,76", "#fff4c4", 1.4, opacity=.7)


def ofuda(paper="paper", mk="script", ink="#b3202c", band="red", torn=False):
    """A paper ward."""
    d = "M40,10H88V118H40Z" if not torn else "M40,10H88V84L78,92L88,104L74,116L62,108L50,118L40,110Z"
    return p(d, lin(LT(paper), MD(paper), a=60)) + r(40, 18, 48, 9, band, None) + mark(mk, ink, 64, 60, 1.3) + (ln("M50,92H78M54,101H74", ink, 3) if not torn else "") + p(d, "none", INK, 2.4)


def token(col="wood", mk="script", ink="#3a2014", cordc="red", shape="tag"):
    d = {"tag": "M40,38L64,20L88,38V112Q64,118 40,112Z", "round": "M64,26A46,46 0 1 1 63.9,26Z", "wide": "M12,40H116V96H12Z"}[shape]
    s = "" if shape == "wide" else ln("M64,%dQ44,4 56,4Q70,2 64,%d" % ((32, 32) if shape == "tag" else (34, 34)), MD(cordc), 5)
    s += p(d, lin(LT(col), MD(col), DK(col), a=60)) + (clip(d, *[ln("M%d,0Q%d,60 %d,128" % (x, x + 6, x - 3), DK(col), 1.8, opacity=.5) for x in range(20, 116, 13)]) if col in ("wood", "dwood", "pale") else "")
    if shape != "wide":
        s += c(64, 36 if shape == "tag" else 36, 5, INK, DK(col), 2)
    return s + mark(mk, ink, 64, 68 if shape == "wide" else 76, 1.3)


def seal(col="jade", mk="script", base="red"):
    """A carved chop with its red print."""
    s = p("M36,58H92V100H36Z", lin(LT(col), MD(col), DK(col), a=20)) + r(32, 96, 64, 14, base, rx=3)
    s += p("M44,58Q38,42 50,36Q46,18 64,16Q82,18 78,36Q90,42 84,58Z", lin(LT(col), MD(col), DK(col), a=50)) + ln("M52,36Q64,44 76,36M54,28L58,26M74,28L70,26", DK(col), 2.6)
    return s + mark(mk, LT("gold"), 64, 78, .72) + ln("M42,64V92", LT(col), 3, opacity=.7)


# ------------------------------------------------------------------------------------------------ vessels
def bottle(col="green", neck="cream", tag=None, liquid=None, label=None, tall=False, mk=None, mkcol="#fff0c0"):
    """A sake-style flask (tokkuri) with a stopper."""
    s = r(54, 8, 20, 14, "wood", rx=4) + p("M52,20H76V36Q76,42 84,50Q102,66 98,96Q96,116 64,116Q32,116 30,96Q26,66 44,50Q52,42 52,36Z", rad(LT(col), MD(col), DK(col), cx=.34, cy=.35, r=.85))
    s += r(49, 22, 30, 8, neck, INK, 2, rx=3)
    if label:
        s += p("M42,64Q64,72 86,64V98Q64,106 42,98Z", label, INK, 2)
    s += mark(mk, mkcol, 64, 82, 1.0) if mk else ""
    if tag:
        s += ln("M76,28Q92,30 94,44", MD("red"), 3) + p("M86,42H104V72L95,66L86,72Z", tag, INK, 2) + ln("M91,50H99M91,57H99", MD("red"), 2.2)
    return s + ln("M40,72Q38,90 44,102", "#ffffff", 4.4, opacity=.6)


def vial(liq="sky", cap="gold", glass="ice", mk=None, level=62, mkcol="#ffffff"):
    """A small glass vial."""
    d = "M50,28H78V46L92,64Q98,72 98,84V104Q98,116 86,116H42Q30,116 30,104V84Q30,72 36,64L50,46Z"
    s = p(d, "#dff3ff", None, opacity=.85) + clip(d, p("M20,%dQ44,%d 64,%dT110,%dV124H20Z" % (level + 8, level, level + 8, level + 8), lin(LT(liq), MD(liq), DK(liq), a=80), None), p("M20,%dQ44,%d 64,%dT110,%d" % (level + 8, level, level + 8, level + 8), "none", LT(liq), 3))
    return s + p(d, "none") + r(46, 10, 36, 20, cap, rx=5) + ln("M40,74V100", "#ffffff", 5, opacity=.8) + c(74, 88, 4, "#ffffff", None, opacity=.6) + c(66, 100, 2.6, "#ffffff", None, opacity=.6) + (mark(mk, mkcol, 66, 88, .95) if mk else "")


def jar(col="teal", lid="wood", inside=None, mk=None, mkcol="#fff0c0", open_=False, cloth=None):
    d = "M34,46Q14,62 18,88Q24,114 64,114Q104,114 110,88Q114,62 94,46Z"
    s = p(d, rad(LT(col), MD(col), DK(col), cx=.34, cy=.3, r=.85))
    if open_:
        s += c(64, 44, 34, DK(col), INK, 2.4, ry=11) + c(64, 45, 27, inside or "black", INK, 1.8, ry=8)
    elif cloth:
        s += p("M28,38Q64,20 100,38L104,58Q96,52 88,58Q78,50 64,58Q50,50 40,58Q32,52 24,58Z", cloth) + ln("M32,46Q64,56 96,46", MD("red"), 4)
    else:
        s += p("M26,40Q64,52 102,40Q100,24 64,22Q28,24 26,40Z", lid) + r(54, 12, 20, 13, lid, rx=5)
    return s + (mark(mk, mkcol, 64, 82, 1.2) if mk else "") + ln("M30,66Q26,84 36,98", "#ffffff", 4.4, opacity=.5)


def gourd(col="straw", tie="red", mk=None):
    d = "M58,20H70Q72,30 80,38Q90,50 78,60Q104,70 102,94Q98,118 64,118Q30,118 26,94Q24,70 50,60Q38,50 48,38Q56,30 58,20Z"
    s = p(d, rad(LT(col), MD(col), DK(col), cx=.34, cy=.3, r=.9)) + r(56, 8, 16, 14, "dwood", rx=3) + ln("M46,60Q64,68 82,60", MD(tie), 6.5) + p("M78,62Q96,60 98,74L90,72L88,82Q80,74 76,66Z", tie, INK, 2)
    return s + ln("M38,82Q36,98 46,106M52,40Q50,46 54,52", "#ffffff", 4.4, opacity=.6) + (mark(mk, "#5a2a18", 64, 92, .9) if mk else "")


def bowl(col="crimson", fill="straw", top="", steam=True, rim="gold", stand=True):
    """A lacquer bowl, seen a little from above; `top` = what lies in it."""
    s = r(46, 98, 36, 14, col, rx=4) if stand else ""
    s += p("M12,60Q14,104 64,106Q114,104 116,60Z", lin(LT(col), MD(col), DK(col), a=70, o=(0, .4, 1))) + c(64, 60, 52, rim, INK, 2.4, ry=17) + c(64, 60, 46, fill, INK, 1.8, ry=13) + top
    s += ln("M24,74Q30,92 46,99", "#ffffff", 4, opacity=.45)
    return s + (steamy() if steam else "")


def steamy(x=64, y=40, k=1.0, col="#ffffff"):
    return "".join(ln("M%s,%sq-7,-8 0,-15q7,-7 0,-15" % (f(x + dx * k), f(y + dy)), col, 4, opacity=.75) for dx, dy in ((-20, 2), (0, -4), (20, 2)))


def cup(col="green", tea="leaf", steam=True, lid=False, mk=None):
    s = p("M28,48H100L94,98Q92,112 78,112H50Q36,112 34,98Z", lin(LT(col), MD(col), DK(col), a=30)) + c(64, 48, 36, LT(col), INK, 2.4, ry=12) + c(64, 49, 29, tea, INK, 1.8, ry=8.4)
    return s + ln("M31,76Q64,88 97,76", DK(col), 3, opacity=.6) + ln("M40,62L43,96", "#ffffff", 4.4, opacity=.55) + (mark(mk, "#fff0c0", 66, 88, .8) if mk else "") + (steamy(64, 36) if steam else "")


def teapot(col="dsteel", knob="gold", mk=None):
    s = ln("M36,46Q34,14 64,14Q94,14 92,46", INK, 9) + ln("M36,46Q34,14 64,14Q94,14 92,46", MD("bronze"), 5) + p("M94,66Q110,64 116,46L124,50Q120,84 94,90Z", col)
    s += p("M22,72Q22,46 64,46Q106,46 106,72Q106,110 64,110Q22,110 22,72Z", rad(LT(col), MD(col), DK(col), cx=.34, cy=.25, r=.9)) + p("M36,52Q64,62 92,52Q88,40 64,40Q40,40 36,52Z", col) + c(64, 37, 6, knob)
    return s + "".join(c(x, 82 + (x % 3), 2.6, LT(col), None, opacity=.7) for x in range(32, 100, 11)) + (mark(mk, "#fff0c0", 64, 82, 1) if mk else "")


def basket(fruit="orange", leaf="leaf", kind="persimmon", col="straw"):
    top = ""
    for x, y in ((40, 48), (88, 48), (64, 38), (52, 56), (77, 56)):
        if kind == "cloth":
            continue
        top += c(x, y, 16, ball(fruit), INK, 2.2, ry=14) + p("M%d,%dl-8,3l3,-8l5,3l5,-3l3,8Z" % (x, y - 10), leaf, INK, 1.6)
    if kind == "cloth":
        top = p("M20,58Q30,26 52,38Q62,18 78,36Q102,28 108,58Z", fruit) + ln("M52,38Q50,50 40,58M78,36Q80,48 90,58", DK(fruit), 2.4)
    d = "M12,56H116L104,110Q64,118 24,110Z"
    s = ln("M22,58Q24,8 64,8Q104,8 106,58", INK, 10) + ln("M22,58Q24,8 64,8Q104,8 106,58", MD(col), 5.6) + top + p(d, lin(LT(col), MD(col), DK(col), a=70))
    s += clip(d, *["".join(r(x + (j % 2) * 8, 60 + j * 11, 14, 9, "none", DK(col), 2.4, rx=3) for j in range(5) for x in range(4, 124, 17))])
    return s + r(8, 52, 112, 10, col, rx=5)


def box(col="iron", band="dsteel", lock="gold", mk=None, lid=True):
    s = p("M18,52H110V108H18Z", lin(LT(col), MD(col), DK(col), a=70)) + p("M18,52L28,28H100L110,52Z", lin(LT(col), MD(col), a=80)) + r(28, 50, 11, 58, band, INK, 2) + r(89, 50, 11, 58, band, INK, 2) + ln("M34,28L32,50M94,28L96,50", MD(band), 7)
    return s + r(18, 50, 92, 7, band, INK, 2) + (r(54, 50, 20, 24, lock, INK, 2.2, rx=4) + c(64, 60, 3.4, INK, None) + ln("M64,61V67", INK, 3) if lock else "") + (mark(mk, LT(lock or "gold"), 64, 90, .7) if mk else "")


def crate(col="wood", mk=None, goods=""):
    s = goods + p("M14,46H114V112H14Z", col) + "".join(ln("M14,%dH114" % y, DK(col), 2.4) for y in (62, 79, 96)) + r(14, 46, 13, 66, col, INK, 2.2) + r(101, 46, 13, 66, col, INK, 2.2)
    return s + "".join(c(x, y, 2.2, INK, None) for x in (20.5, 107.5) for y in (54, 70, 87, 104)) + (mark(mk, "#5a1a14", 64, 79, 1.25) if mk else "")


# ------------------------------------------------------------------------------------------------ plants and food
def leafy(x, y, a, L=30, w=10, col="leaf"):
    return g(p("M0,0Q%s,%s %s,0Q%s,%s 0,0Z" % (f(L * .45), f(-w * 1.5), f(L), f(L * .45), f(w * 1.5)), lin(LT(col), MD(col), DK(col), a=90), INK, 2) + ln("M3,0H%s" % f(L * .8), DK(col), 1.6), t=T(x, y, a))


def herb(col="leaf", flower=None, tie="red"):
    s = ln("M64,118Q62,70 66,22M64,96Q44,76 34,52M64,96Q86,78 96,52", INK, 7) + ln("M64,118Q62,70 66,22M64,96Q44,76 34,52M64,96Q86,78 96,52", MD(col), 3.6)
    for q in ((65, 60, -150, 34, 11), (65, 60, -30, 34, 11), (65, 42, -142, 28, 10), (65, 42, -38, 28, 10), (66, 28, -90, 24, 9), (40, 66, -170, 26, 9), (90, 66, -10, 26, 9), (34, 54, -116, 26, 9), (96, 54, -64, 26, 9)):
        s += leafy(*q, col=col)
    if flower:
        s += "".join(p(petals(x, y, 5, 12, 5), flower, INK, 1.8) + c(x, y, 3.4, "gold", INK, 1.2) for x, y in ((66, 18), (32, 40), (97, 40)))
    return s + r(54, 98, 20, 11, tie, INK, 2.2, rx=4)


def riceball(n=1):
    d = "M64,16Q78,16 88,34L112,84Q118,108 94,110H34Q10,108 16,84L40,34Q50,16 64,16Z"
    s = p(d, lin("#ffffff", "#f7f3ea", "#c9c2b8", a=70)) + clip(d, *["".join(c(x, y, 4, "#ffffff", "#cfc8bd", 1.2, ry=2.6, transform="rotate(%d %d %d)" % ((x * 7 + y * 3) % 180, x, y)) for x, y in ((52, 34), (72, 38), (44, 52), (62, 54), (84, 56), (32, 72), (28, 92), (98, 82), (100, 98), (50, 66), (78, 66)))])
    return s + p("M42,72H86V110H42Z", "#1f3b34", INK, 2.2) + ln("M50,78V106M60,78V106M70,78V106M79,78V106", "#3c6b5c", 1.8) + c(64, 46, 7, "red", INK, 1.8)


def fish(col="silver", eye="#ffffff", wood=False, a=-24, belly=None):
    s = p("M94,64L122,40Q116,64 122,88Z", col) + p("M52,42Q64,22 82,34L78,46ZM56,88Q66,104 80,94L74,82Z", col, INK, 2.2)
    d = "M6,66Q28,34 62,38Q90,42 104,64Q90,88 62,92Q28,96 6,66Z"
    s += p(d, lin(LT(col), MD(col), belly or DK(col), a=90, o=(0, .5, 1)))
    s += clip(d, *["".join(ln("M%d,%dq7,7 0,14" % (x, y), DK(col), 2.2, opacity=.8) for x in (44, 56, 68, 80) for y in (46, 58, 70))]) + ln("M34,44Q42,66 34,86", DK(col), 2.8) + c(23, 60, 5.2, eye, INK, 2) + c(23, 60, 2.2, INK, None) + ln("M7,68Q14,70 18,68", INK, 2.2)
    return g(s, t="rotate(%d 64 64)" % a)


def eel(col="navy"):
    q = "M18,34Q44,14 62,38Q76,60 54,72Q30,86 50,102Q76,116 112,92"
    return ln(q, INK, 24) + ln(q, MD(col), 19) + ln(q, LT(col), 6, opacity=.5, transform="translate(-1,-5)") + ln(q, LT("cream"), 5, opacity=.75, transform="translate(2,6)") + c(20, 30, 4, "#ffffff", INK, 1.8) + p("M96,88L122,78L118,104Z", col, INK, 2)


def meat(col="flesh"):
    s = p("M84,80L108,104Q104,112 112,114Q122,112 118,102Q124,96 114,94L92,72Z", "bone") + p("M22,28Q52,2 86,30Q108,56 90,82Q62,102 32,78Q6,52 22,28Z", rad(LT(col), MD(col), DK(col), cx=.36, cy=.3, r=.8))
    return s + p("M30,34Q50,18 74,36Q90,54 78,70Q58,82 38,66Q20,50 30,34Z", LT(col), INK, 1.8, opacity=.8) + c(54, 50, 9, "bone", INK, 2) + c(54, 50, 3.6, DK(col), None)


def crableg(col="orange"):
    return p("M14,102Q14,70 44,62L50,74Q32,82 30,106Z", col) + p("M44,60L70,50L74,64L50,76Z", col) + g(claw_shape(col), t=T(54, -2, 24, .62))


def carrot():
    s = "".join(p(d, "leaf", INK, 2.2) for d in ("M84,46Q80,14 96,8Q104,24 92,44Z", "M88,46Q100,20 118,20Q114,40 96,50Z", "M84,42Q64,30 66,14Q84,18 92,40Z"))
    return s + p("M96,34Q108,52 90,66L22,114Q14,118 14,108L66,42Q80,24 96,34Z", lin(LT("orange"), MD("orange"), DK("orange"), a=40)) + ln("M76,48L88,58M60,62L70,72M44,80L52,88M82,40Q74,42 70,50", DK("orange"), 2.8)


def cucumber():
    return p("M14,96Q6,84 20,74L78,26Q96,14 108,28Q118,42 102,54L44,104Q26,114 14,96Z", lin(LT("green"), MD("green"), DK("green"), a=60)) + ln("M26,86L92,30M34,96L102,42", LT("leaf"), 3.4, opacity=.7) + "".join(c(x, y, 2.4, LT("leaf"), None) for x, y in ((40, 82), (56, 66), (72, 56), (86, 42), (62, 78), (80, 64))) + p("M104,28L118,14L122,20L110,34Z", "leaf", INK, 2)


def root(col="straw", hair=True):
    s = ln("M44,92Q30,104 22,120M56,96Q56,112 48,124M74,92Q82,108 80,122M88,80Q104,92 106,110", INK, 9) + ln("M44,92Q30,104 22,120M56,96Q56,112 48,124M74,92Q82,108 80,122M88,80Q104,92 106,110", MD(col), 5)
    s += p("M52,34Q64,26 76,34Q80,44 88,50Q104,62 94,82Q84,100 64,100Q42,98 36,80Q30,60 44,50Q50,44 52,34Z", rad(LT(col), MD(col), DK(col), cx=.36, cy=.3, r=.8)) + ln("M44,62H58M70,58H86M48,76H64M72,74H88M54,46H72", DK(col), 2.4)
    return s + "".join(leafy(64, 32, a, 28, 9) for a in (-140, -92, -44))


def rhubarb():
    s = "".join(ln(q, INK, 15) + ln(q, MD("crimson"), 10.4) + ln(q, LT("crimson"), 3, opacity=.7) for q in ("M34,118Q44,84 40,52", "M58,120Q64,88 64,48", "M84,118Q82,84 92,54"))
    return s + p("M42,56Q10,60 10,34Q14,14 34,20Q46,26 42,56ZM64,52Q38,36 48,14Q64,0 80,14Q90,36 64,52ZM90,58Q82,28 96,20Q118,14 118,36Q118,58 90,58Z", lin(LT("green"), MD("green"), DK("green"), a=60)) + ln("M42,54L26,32M64,50V20M91,56L104,34", LT("leaf"), 2.6)


def bark(col="wood"):
    s = "".join(g(r(-9, -46, 18, 92, lin(LT(col), MD(col), DK(col), a=0), rx=6) + ln("M-3,-38Q0,0 -3,36M4,-36Q2,0 5,30", DK(col), 2) + c(0, -45, 8, "pale", INK, 2, ry=4.5), t=T(x, 66, a)) for x, a in ((36, -14), (62, -3), (90, 10)))
    return s + p("M20,58Q64,70 108,56L108,72Q64,86 20,74Z", "red", INK, 2.4) + p("M62,68Q44,92 40,86Q44,72 62,68ZM64,68Q84,94 90,86Q84,72 64,68Z", "red", INK, 2)


def lotus(col="white", tip="pink", leaf=True):
    s = c(64, 98, 50, "green", INK, 2.4, ry=15) + ln("M64,98L24,92M64,98L104,92M64,98V110", LT("leaf"), 2) if leaf else ""
    for a, L in ((-168, 46), (-12, 46), (-146, 56), (-34, 56), (-122, 62), (-58, 62), (-90, 66)):
        s += g(p("M0,0Q%s,-20 %s,0Q%s,20 0,0Z" % (f(L * .55), f(L), f(L * .55)), lin(MD(tip), LT(tip), "#ffffff", a=180) if tip else col, INK, 2.2), t=T(64, 92, a))
    return s + c(64, 86, 9, "gold", INK, 2, ry=6)


def flower(col="pink", mid="gold", n=5, leaf="leaf", k=1.0, w=17):
    s = leafy(64, 64, 140, 58, 15, leaf) + leafy(64, 64, 34, 58, 15, leaf) if leaf else ""
    return s + p(petals(64, 60, n, 50 * k, w * k, notch=.12), rad(LT(col), LT(col), MD(col), cx=.5, cy=.5, r=.55), INK, 2.4) + "".join(ln("M%s,%sL%s,%s" % tuple(f(v) for v in (64 + 9 * math.cos(a), 60 + 9 * math.sin(a), 64 + 24 * k * math.cos(a), 60 + 24 * k * math.sin(a))), DK(col), 2) for a in [math.radians(-90 + i * 360 / n) for i in range(n)]) + c(64, 60, 8.5, mid, INK, 2)


def ricecake(col="white", top=None, n=2, leafc="leaf"):
    s = p("M8,96Q64,122 120,96Q112,82 64,82Q16,82 8,96Z", leafc) if leafc else ""
    s += p("M16,88Q14,60 64,58Q114,60 112,88Q110,106 64,106Q18,106 16,88Z", lin("#ffffff", MD(col), DK(col), a=80))
    if n > 1:
        s += p("M30,62Q28,38 64,36Q100,38 98,62Q96,74 64,75Q32,74 30,62Z", lin("#ffffff", MD(col), DK(col), a=80))
    return s + (top or c(64, 34, 12, ball("orange"), INK, 2.2) + p("M62,24L54,16L66,18L76,14L70,24Z", "leaf", INK, 1.8))


def dumplings(col="cream", sauce="crimson", mk=None):
    s = c(64, 96, 54, "wood", INK, 2.6, ry=20) + c(64, 92, 48, "straw", INK, 2, ry=15)
    for x, y in ((36, 80), (92, 80), (64, 88), (64, 62)):
        s += p("M%d,%dQ%d,%d %d,%dQ%d,%d %d,%dQ%d,%d %d,%dZ" % (x - 24, y + 8, x - 20, y - 18, x, y - 20, x + 20, y - 18, x + 24, y + 8, x, y + 20, x - 24, y + 8), lin(LT(col), MD(col), DK(col), a=70)) + ln("M%d,%dQ%d,%d %d,%dM%d,%dQ%d,%d %d,%dM%d,%dV%d" % (x - 12, y - 4, x - 6, y - 10, x, y - 20, x + 12, y - 4, x + 6, y - 10, x, y - 20, x, y - 20, y - 2), DK(col), 2)
    return s + steamy(64, 38) + (mark(mk, MD(sauce), 64, 62, .5) if mk else "")


def mochi(cols=("pink", "white", "leaf")):
    s = ln("M12,104L112,34", INK, 8) + ln("M12,104L112,34", MD("bamboo"), 4.4)
    for (x, y), k in zip(((36, 88), (62, 69), (88, 51)), cols):
        s += pearl(k, x, y, 18)
    return s


def pot(col="dsteel", soup="orange", bits=""):
    s = p("M16,56H112L104,100Q100,114 64,114Q28,114 24,100Z", lin(LT(col), MD(col), DK(col), a=60)) + r(2, 60, 16, 14, col, rx=5) + r(110, 60, 16, 14, col, rx=5) + c(64, 56, 49, col, INK, 2.4, ry=17) + c(64, 56, 42, soup, INK, 2, ry=12.6)
    return s + bits + ln("M30,78Q34,98 48,106", "#ffffff", 4, opacity=.4) + steamy(64, 36)


def egg(col="white", deco=""):
    d = "M64,12Q100,30 100,74Q98,114 64,116Q30,114 28,74Q28,30 64,12Z"
    return p(d, rad(LT(col), MD(col), DK(col), cx=.36, cy=.34, r=.85)) + clip(d, deco) + p(d, "none") + ln("M42,48Q38,62 40,76", "#ffffff", 5, opacity=.7)


# ------------------------------------------------------------------------------------------------ beasts' parts
def pelt(col="fur", stripes=None, head=True):
    d = "M50,20Q64,12 78,20Q84,30 96,28L116,20L110,42L96,50Q92,70 98,82L118,96L104,104L86,98Q78,108 68,108L64,124L60,108Q50,108 42,98L24,104L10,96L30,82Q36,70 32,50L18,42L12,20L32,28Q44,30 50,20Z"
    s = p(d, lin(LT(col), MD(col), DK(col), a=60))
    if stripes:
        s += clip(d, ln("M20,56H46M22,72H44M82,56H110M84,72H106M36,40L50,46M92,40L78,46M46,88L56,84M82,88L72,84", stripes, 6))
    s += clip(d, ln("M64,30V100", DK(col), 5, opacity=.5)) + p(d, "none", LT(col), 2, opacity=.35, transform="translate(6.4,6.4) scale(.9)") + p(d, "none", INK, 2.4)
    return s + (c(56, 26, 2.8, INK, None) + c(72, 26, 2.8, INK, None) + p("M60,33H68L64,38Z", INK, None) if head else "")


def hidepiece(col="green", scales=True):
    d = "M22,22L48,14L78,20L106,12L112,48L104,78L112,108L80,112L56,118L20,108L26,76L14,50Z"
    s = p(d, lin(LT(col), MD(col), DK(col), a=60))
    if scales:
        s += clip(d, *["".join(p("M%s,%sQ%s,%s %s,%s" % (x, y, x + 7, y + 14, x + 14, y), "none", DK(col), 2.6) + ln("M%s,%sQ%s,%s %s,%s" % (x + 2, y + 2, x + 7, y + 11, x + 12, y + 2), LT(col), 1.4, opacity=.6) for j, y in enumerate(range(16, 116, 12)) for x in range(-2 + (j % 2) * 7, 120, 14))])
    return s + p(d, "none", INK, 2.4)


def fang(col="bone", base="hide", tie=None, curve=1, venom=None):
    s = p("M40,26Q64,12 90,28Q98,64 60,118Q52,120 54,110Q62,68 40,26Z", lin(LT(col), MD(col), DK(col), a=20)) + ln("M56,34Q72,66 64,96", "#ffffff", 4.4, opacity=.8) + p("M34,26Q62,6 96,26L94,42Q64,26 40,44Z", base)
    if venom:
        s += p("M56,112Q48,122 56,126Q64,124 56,112Z", venom, INK, 1.8) + ln("M60,96Q58,108 56,114", MD(venom), 4)
    return s + (ln("M36,30Q30,8 64,6Q98,8 94,30", MD(tie), 4.6) if tie else "")


def horn(col="bone", tip=None, bands=True, cap="gold"):
    d = "M14,96Q16,72 40,74Q88,66 104,14Q122,60 84,96Q52,118 18,112Z"
    s = p(d, lin(tip and LT(tip) or LT(col), MD(col), DK(col), a=110))
    if bands:
        s += clip(d, ln("M52,68L62,112M70,58L86,100M86,42L108,72", DK(col), 3))
    return s + (r(8, 72, 14, 42, cap, INK, 2.4, rx=4, transform="rotate(4 15 93)") if cap else "") + ln("M44,84Q88,76 104,34", "#ffffff", 3.6, opacity=.6)


def feather(col="black", quill="cream", spot=None, a=0):
    """A plume: a broad vane with barbs that split along both edges, downy tufts at the root."""
    A, B = (18, 108), (114, 12)
    def at_(t, w):
        bx, by = A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t
        q = 13 * math.sin(math.pi * t)
        return bx - .707 * (w + q), by - .707 * (w + q)
    up, lo = [], []
    prof = lambda t: 25 * (math.sin(math.pi * min(1, t * .62 + .3)) ** .8) * (1 - max(0, t - .72) / .28 * .92 if t > .72 else 1)
    ts = [.16 + i * .021 for i in range(41)]
    for i, t in enumerate(ts):
        n = -8 if i in (9, 21, 30) else 0
        up.append(at_(t, prof(t) * .72 + n * (1 if n else 0)))
        n = -10 if i in (6, 16, 27) else 0
        lo.append(at_(t, -prof(t) * .92 - n))
    d = poly(up + lo[::-1])
    s = "".join(ln("M%s,%sL%s,%s" % (f(at_(t, 0)[0]), f(at_(t, 0)[1]), f(at_(t - .1, w)[0]), f(at_(t - .1, w)[1])), INK, 6) + ln("M%s,%sL%s,%s" % (f(at_(t, 0)[0]), f(at_(t, 0)[1]), f(at_(t - .1, w)[0]), f(at_(t - .1, w)[1])), LT(col), 3) for t, w in ((.17, 15), (.17, -17), (.22, 17), (.22, -20)))
    s += p(d, lin(LT(col), MD(col), DK(col), a=50))
    if spot:
        s += clip(d, p("M66,0H128V62Q104,56 92,44Q74,30 66,0Z", spot, None))
    s += clip(d, "".join(ln("M%s,%sL%s,%s" % tuple(f(v) for v in (*at_(t, 0), *at_(t + .17, 30))), DK(col), 1.7, opacity=.75) + ln("M%s,%sL%s,%s" % tuple(f(v) for v in (*at_(t, 0), *at_(t + .17, -34))), LT(col), 1.7, opacity=.55) for t in [.1 + i * .07 for i in range(13)])) + p(d)
    c_ = "M" + "L".join("%s,%s" % (f(at_(t, 0)[0]), f(at_(t, 0)[1])) for t in [-.09 + i * .05 for i in range(21)])
    return g(s + ln(c_, INK, 5.6) + ln(c_, MD(quill), 3), t="rotate(%d 64 64)" % a)


def wing(col="black", tip="violet"):
    return p("M10,106Q12,40 74,16L118,10Q104,24 104,36L90,34Q94,48 88,56L74,52Q78,66 70,74L56,70Q58,84 48,92L36,86Q30,100 10,106Z", lin(LT(col), MD(col), DK(col), a=60)) + ln("M14,100Q30,54 112,14M36,68L38,86M54,48L57,70M74,34L76,52M94,22L91,34", LT(tip), 2.6, opacity=.85)


def scale_(col="teal", x=64):
    return p("M64,10Q108,26 104,70Q98,108 64,120Q30,108 24,70Q20,26 64,10Z", rad(LT(col), MD(col), DK(col), cx=.4, cy=.25, r=.95)) + "".join(ln("M%d,%dQ64,%d %d,%d" % (64 - w, y, y + 24, 64 + w, y), LT(col), 2.6, opacity=.6) for w, y in ((34, 74), (30, 56), (24, 40), (15, 26))) + ln("M64,14V116", DK(col), 2.4, opacity=.6) + ln("M42,36Q34,52 36,70", "#ffffff", 5, opacity=.6)


def shell(col="pink"):
    s = p("M64,112L48,104Q8,82 14,50Q18,22 64,18Q110,22 114,50Q120,82 80,104Z", rad(LT(col), LT(col), MD(col), cx=.5, cy=.9, r=1.0)) + ln("M62,108L22,44M63,108L42,26M64,108V20M65,108L86,26M66,108L106,44", DK(col), 2.6) + p("M46,104H82L78,118H50Z", col)
    return s + ln("M20,54Q26,34 48,28", "#ffffff", 4, opacity=.7)


def carapace(col="green"):
    return p("M44,28Q30,16 24,20M84,28Q98,16 104,20", "none", INK, 5) + c(64, 34, 20, "black", INK, 2.4, ry=17) + p("M64,34Q104,36 104,78Q100,116 64,118Q28,116 24,78Q24,36 64,34Z", lin(LT(col), MD(col), DK(col), a=60)) + ln("M64,36V116", INK, 3) + ln("M40,54Q32,76 42,98", "#ffffff", 5, opacity=.6) + c(82, 64, 5, DK(col), None) + c(86, 86, 4, DK(col), None) + c(48, 76, 4, DK(col), None)


def sac(col="green"):
    s = p("M58,8H72L74,30Q106,42 104,80Q98,118 64,118Q28,118 26,82Q24,44 56,30Z", rad(LT(col), MD(col), DK(col), cx=.36, cy=.38, r=.8)) + ln("M54,30Q66,36 76,30", DK(col), 3) + ln("M50,44Q36,62 40,84M84,56Q92,76 84,98M60,60Q54,80 62,100", DK(col), 2.4, opacity=.7)
    return s + p("M92,100Q84,116 92,122Q102,118 92,100Z", col, INK, 2) + ln("M42,58Q38,68 40,76", "#ffffff", 5, opacity=.7)


def lock_(col="black", tie="red"):
    s = "".join(ln(d, INK, 13) + ln(d, MD(col), 8.6) + ln(d, LT(col), 2.4, opacity=.6) for d in ("M58,34Q30,60 44,84Q54,104 34,118", "M64,34Q56,64 68,86Q76,104 62,120", "M70,34Q96,58 88,84Q84,102 98,116"))
    return s + p("M54,34Q52,14 64,10Q76,14 74,34Z", col) + r(48, 30, 32, 12, tie, rx=5) + p("M62,38Q42,44 36,32Q48,26 62,36ZM66,38Q86,44 92,32Q80,26 66,36Z", tie, INK, 2)


def tongue():
    return p("M34,14Q64,28 94,14Q100,40 90,66Q100,96 78,116Q58,124 50,104Q42,84 40,66Q28,40 34,14Z", lin(LT("flesh"), MD("flesh"), DK("flesh"), a=30)) + ln("M66,30Q58,66 68,102", DK("flesh"), 3.4) + p("M56,112Q48,124 58,126Q66,122 56,112Z", "leaf", INK, 1.8)


def hoof(col="black", fire=True):
    s = p("M44,10H84L88,58Q108,74 110,106Q64,120 18,106Q20,74 40,58Z", lin(LT(col), MD(col), DK(col), a=50)) + p("M36,58Q64,70 92,58Q110,74 110,106Q64,120 18,106Q20,74 36,58Z", "dsteel") + ln("M64,70V112M28,92Q64,104 100,92", DK("dsteel"), 2.6)
    return s + ("".join(p("M%d,%dq-10,-12 2,-26q-1,10 6,12q6,-8 2,-16q16,14 4,30Z" % (x, y), "fire", INK, 2) for x, y in ((28, 62), (56, 64), (84, 62))) if fire else "")


# ------------------------------------------------------------------------------------------------ tools, stones, odd things
def stone(col="stone", moss=False, mk=None, mkcol="#ffffff"):
    s = p("M14,86Q10,54 40,34Q68,16 94,38Q120,62 114,90Q104,110 62,110Q20,110 14,86Z", rad(LT(col), MD(col), DK(col), cx=.36, cy=.25, r=.95)) + ln("M38,48Q28,58 28,70M80,96Q98,92 102,80", LT(col), 4, opacity=.7)
    return s + (mark(mk, mkcol, 64, 72, 1.2) if mk else c(74, 60, 4, DK(col), None, opacity=.5) + c(52, 82, 5, DK(col), None, opacity=.5) + c(86, 78, 3, DK(col), None, opacity=.5))


def raw(col="jade", rock="stone"):
    s = p("M12,92L20,52L48,24L84,20L112,48L116,88L92,112H36Z", MD(rock)) + p("M20,52L48,24L52,60L12,92Z", LT(rock), INK, 1.8) + p("M112,48L116,88L92,112L84,76Z", DK(rock), INK, 1.8)
    return s + p("M52,60L56,32L84,30L98,54L84,78L58,84L40,76Z", lin(LT(col), MD(col), DK(col), a=60), INK, 2.2) + p("M56,32L68,52L52,60ZM84,30L68,52L98,54Z", LT(col), INK, 1.4) + ln("M68,52L66,82", DK(col), 1.8) + p(SPARK, "#ffffff", None, transform=T(66, 46, 0, .7))


def gostone(col="black", n=1):
    s = c(64, 104, 46, "#05020a", None, ry=8, opacity=.4) + pearl(col, 64, 66, 42) if n == 1 else ""
    if n > 1:
        for x, y, k in ((40, 82, "white"), (86, 86, "black"), (62, 46, "black" if n == 2 else col)):
            s += c(x, y, 28, rad(LT(k), MD(k), DK(k), cx=.35, cy=.28, r=.85), INK, 2.4, ry=22) + c(x - 9, y - 9, 6, "#ffffff", None, ry=3.6, opacity=.8)
    return s


def dust(col="jade", dish="paper", sparkle=True):
    s = p("M10,86L64,66L118,86L64,116Z", dish) + p("M26,88Q42,72 50,56Q62,34 74,54Q86,74 102,88Q64,106 26,88Z", lin(LT(col), MD(col), DK(col), a=70)) + "".join(c(x, y, 2.4, LT(col), None) for x, y in ((56, 66), (68, 60), (62, 78), (78, 80), (46, 84), (88, 88), (60, 92)))
    return s + ("".join(p(SPARK, LT(col), INK, 1.6, transform=T(x, y, 0, k)) for x, y, k in ((40, 34, .7), (90, 38, .85), (66, 18, .55))) if sparkle else "")


def powder(col="crimson", mk=None):
    """A folded paper of powder."""
    s = p("M18,40L64,14L110,40L104,100L64,116L24,100Z", lin(LT("paper"), MD("paper"), DK("paper"), a=60)) + p("M18,40L64,66L110,40M64,66V116", "none", INK, 2.2)
    return s + p("M34,42Q64,20 94,42Q80,50 64,58Q48,50 34,42Z", col, INK, 2) + (mark(mk, MD(col), 84, 84, .7) if mk else r(74, 70, 20, 26, col, INK, 1.8, rx=2, transform="skewY(-24) translate(0,36)"))


def incense(n=3, col="wood", bowlc="green", smoke="#ffffff"):
    s = ""
    for x, a in ((52, -7), (64, 0), (76, 7))[:n] if n > 1 else ((64, 0),):
        s += g(r(-2.6, -58, 5.2, 60, col, INK, 2, rx=2) + c(0, -58, 4.4, "fire", INK, 1.6), t=T(x, 88, a))
    s += p("M26,78H102L96,104Q92,114 64,114Q36,114 32,104Z", lin(LT(bowlc), MD(bowlc), DK(bowlc), a=60)) + c(64, 78, 39, bowlc, INK, 2.4, ry=10) + c(64, 78, 32, "grey", INK, 1.8, ry=7) + ln("M36,92Q64,102 92,92", MD("gold"), 3.4)
    return ln("M64,26Q50,18 60,8Q74,2 70,-6M78,26Q90,16 82,6", smoke, 4.4, opacity=.7) + s


def candle(n=3):
    s = ""
    for x, y in ((34, 62), (64, 42), (94, 62))[:n] if n > 1 else ((64, 42),):
        s += r(x - 11, y, 22, 110 - y, lin(LT("cream"), MD("cream"), DK("cream"), a=0), rx=4) + p("M%d,%dQ%d,%d %d,%dQ%d,%d %d,%dZ" % (x, y - 34, x + 12, y - 16, x + 7, y - 6, x, y, x - 7, y - 6), "fire", INK, 2) + ln("M%d,%dV%d" % (x, y - 6, y + 3), INK, 2.6) + p("M%d,%dq4,14 8,0Z" % (x - 9, y + 2), LT("cream"), DK("cream"), 1.4)
    return s + r(12, 104, 104, 12, "bronze", rx=5)


def lantern(col="paper", frame="crimson", mk=None, iron=False, flamec="fire"):
    if iron:
        s = ln("M40,30Q40,6 64,6Q88,6 88,30", INK, 8.4) + ln("M40,30Q40,6 64,6Q88,6 88,30", MD("iron"), 4.6) + p("M30,42L46,26H82L98,42Z", "iron") + r(36, 42, 56, 58, lin("#fff3b0", "#ffb84a", "#d9661e", a=80)) + p("M64,50Q80,66 76,80Q72,94 64,94Q54,94 52,80Q50,70 58,64Q60,72 62,70Q58,60 64,50Z", flamec, INK, 2)
        return s + r(34, 40, 8, 62, "iron", INK, 2) + r(86, 40, 8, 62, "iron", INK, 2) + ln("M64,42V50M64,94V100", INK, 2) + p("M26,98H102L96,114H32Z", "iron")
    s = ln("M64,4V16", MD(frame), 5) + r(42, 12, 44, 11, frame, rx=3) + p("M44,22H84Q108,40 108,62Q108,86 84,104H44Q20,86 20,62Q20,40 44,22Z", rad("#fffbe0", LT(col), MD(col), cx=.5, cy=.5, r=.65))
    s += "".join(ln("M%d,%dQ64,%d %d,%d" % (64 - w, y, y + 7, 64 + w, y), DK(col), 2, opacity=.75) for w, y in ((33, 34), (42, 47), (44, 62), (42, 77), (33, 91))) + r(42, 102, 44, 11, frame, rx=3) + ln("M56,113V122M64,113V126M72,113V122", MD(frame), 3.6)
    return s + (mark(mk, "#a3142f", 64, 63, 1.2) if mk else "")


def bell(col="bronze", kind="temple", clapper=True, cordc="red"):
    if kind == "suzu":
        s = ln("M64,30Q46,20 52,8Q64,0 76,8Q82,20 64,30Q30,36 20,30M64,30Q98,36 108,30", MD(cordc), 5) + c(64, 72, 42, ball(col)) + ln("M23,72Q64,86 105,72", DK(col), 4.4) + ln("M26,64Q64,76 102,64", LT(col), 2.4, opacity=.7) + c(50, 90, 5.4, INK, None) + c(78, 90, 5.4, INK, None) + ln("M50,90Q64,98 78,90", INK, 5)
        return s + ln("M38,46Q32,54 32,62", "#ffffff", 5, opacity=.75)
    if kind == "hand":
        s = p("M58,8H70V46H58Z", "wood") + c(64, 8, 7, "gold")
        return s + p("M48,46H80Q88,72 106,96Q64,112 22,96Q40,72 48,46Z", lin(LT(col), MD(col), DK(col), a=20)) + (c(64, 108, 9, DK(col)) if clapper else "") + ln("M28,92Q64,106 100,92", DK(col), 3.4) + ln("M52,56Q46,76 38,88", "#ffffff", 4.4, opacity=.6)
    s = ln("M52,20Q52,4 64,4Q76,4 76,20", INK, 9) + ln("M52,20Q52,4 64,4Q76,4 76,20", MD(col), 5) + p("M40,28Q64,10 88,28L98,104Q64,118 30,104Z", lin(LT(col), MD(col), DK(col), a=10))
    return s + ln("M38,46Q64,54 90,46M35,72Q64,80 93,72M31,96Q64,108 97,96", DK(col), 3.4) + "".join(c(x, 60, 3.2, col, INK, 1.4) for x in (46, 58, 70, 82)) + c(64, 86, 7, "gold", INK, 2) + ln("M47,34L42,90", "#ffffff", 3.6, opacity=.5)


def chain(col="iron", n=3, cut=False):
    s = ""
    pos = ((34, 94, -45), (64, 64, -45), (94, 34, -45))
    for i, (x, y, a) in enumerate(pos[:n]):
        d = "M-20,-9H12Q22,-9 22,0Q22,9 12,9H-12Q-22,9 -22,0Q-22,-9 -12,-9" + ("H-2" if cut and i == n - 1 else "H12")
        if cut and i == n - 1:
            d = "M4,-9H12Q22,-9 22,0Q22,9 12,9H-12Q-22,9 -22,0Q-22,-9 -12,-9H-6"
        s += g(ln(d, INK, 12.4) + ln(d, lin(LT(col), MD(col), DK(col), a=90), 8), t=T(x, y, a + (90 if i % 2 else 0) * 0, 1.12 if n > 1 else 2.1))
    return s


def tsuba_(col="iron", mk=None, chip=False, inlay="gold"):
    d = "M64,12A52,52 0 1 1 63.9,12Z" if not chip else "M64,12A52,52 0 1 1 28,26L44,34L36,46L52,40L46,20A52,52 0 0 1 64,12Z"
    s = p(d, lin(LT(col), MD(col), DK(col), a=60)) + c(64, 64, 45, "none", MD(inlay), 2.6) + p("M64,40Q74,52 72,64Q74,76 64,88Q54,76 56,64Q54,52 64,40Z", INK, DK(col), 2)
    for a in range(0, 360, 60):
        if chip and a == 240:
            continue
        s += g(p(petals(0, 0, 5, 9, 4), inlay, INK, 1.4), t="translate(%s,%s)" % (f(64 + 32 * math.cos(math.radians(a))), f(64 + 34 * math.sin(math.radians(a)))))
    return s


def coin(col="gold", mk=None, face_=False, n=1):
    s = ""
    if n > 1:
        s = "".join(c(x, y, 30, col, INK, 2.4) + c(x, y, 23, "none", DK(col), 2) + p("M%d,%dh14v14h-14Z" % (x - 7, y - 7), INK, DK(col), 2) for x, y in ((42, 84), (86, 84), (64, 46)))
        return s
    s = c(64, 64, 50, lin(LT(col), MD(col), DK(col), LT(col), a=50, o=(0, .45, .85, 1))) + c(64, 64, 41, "none", DK(col), 3) + c(64, 64, 38.6, "none", LT(col), 1.6, opacity=.8)
    return s + (mark(mk, DK(col), 64, 64, 1.4) if mk else p("M52,52H76V76H52Z", INK, DK(col), 3) + g(ln("M64,28V44M57,36H71M64,84V100M56,92H72M28,58V70M34,64H44M84,64H100M92,56V72", DK(col), 3.6)))


def key(col="iron", bow="ring", tie="red"):
    s = c(38, 38, 24, "none", INK, 16) + c(38, 38, 24, "none", lin(LT(col), MD(col), DK(col), a=60), 11)
    s += p("M50,58L58,50L112,104L104,112ZM80,88L68,100L76,108L88,96ZM94,102L84,112L92,118L102,110Z", lin(LT(col), MD(col), DK(col), a=30))
    return s + (ln("M22,24Q6,20 8,4M20,28Q4,30 2,18", MD(tie), 5) if tie else "")


def brush(col="wood", tip="black", ink=None):
    s = r(38, -6, 96, 12, lin(LT(col), MD(col), DK(col), a=90), rx=5) + r(30, -8, 12, 16, "gold", rx=3) + p("M32,-8Q12,-12 0,1Q12,12 32,8Z", lin(LT(tip), MD(tip), a=90)) + (p("M14,-7Q6,-5 0,1Q8,8 14,7Z", ink, None) if ink else "") + ln("M50,-2H122", "#ffffff", 2.4, opacity=.6) + c(130, 0, 3, "red", INK, 1.6)
    return g(s, t="translate(18,110) rotate(-45)") + (p("M8,118Q30,106 50,114Q70,122 90,112Q78,126 46,124Q22,126 8,118Z", ink, INK, 2) if ink else "")


def needle():
    return g(p("M0,0L112,-5Q128,-6 130,0Q128,6 112,5Z", lin(LT("silver"), MD("silver"), DK("silver"), a=90)) + c(118, 0, 5, INK, None, ry=2.4), t="translate(14,114) rotate(-45)") + ln("M98,30Q124,34 112,58Q92,78 114,96Q122,108 108,118", INK, 5.4) + ln("M98,30Q124,34 112,58Q92,78 114,96Q122,108 108,118", MD("crimson"), 3)


def spool(col="blue", thread=True):
    s = r(28, 14, 72, 16, "wood", rx=5) + r(36, 28, 56, 72, lin(LT(col), MD(col), DK(col), a=0)) + "".join(ln("M36,%dL92,%d" % (y, y - 5), DK(col), 2) for y in range(40, 100, 8)) + ln("M44,34V94", "#ffffff", 4, opacity=.5) + r(28, 98, 72, 16, "wood", rx=5)
    return s + ln("M92,62Q116,66 112,88Q106,108 122,116", INK, 6) + ln("M92,62Q116,66 112,88Q106,108 122,116", MD(col), 3.4)


def silk(col="grey"):
    """A twisted hank of thread, its loop at the top, tied at the waist."""
    s = c(64, 26, 17, "none", INK, 15, ry=15) + c(64, 26, 17, "none", MD(col), 10, ry=15) + c(64, 26, 19, "none", LT(col), 2.4, ry=17, opacity=.8)
    d = "M50,36Q30,52 34,72Q38,88 48,98Q42,108 46,116H82Q86,108 80,98Q90,88 94,72Q98,52 78,36Z"
    s += p(d, lin(LT(col), MD(col), DK(col), a=20)) + clip(d, "".join(ln("M%d,30Q%d,64 %d,122" % (x, x + 34, x + 10), DK(col), 2.3) for x in range(14, 96, 9)), "".join(ln("M%d,30Q%d,64 %d,122" % (x, x + 34, x + 10), LT(col), 1.3, opacity=.8) for x in range(18, 100, 9))) + p(d)
    return s + r(42, 88, 44, 13, "red", INK, 2.4, rx=5) + p("M80,94Q98,84 104,92Q100,104 82,98ZM80,97Q96,108 92,118Q82,114 76,100Z", "red", INK, 2)


def ribbon(col="violet"):
    s = p("M64,60Q30,22 14,34Q6,60 26,70Q46,74 64,62ZM64,60Q98,22 114,34Q122,60 102,70Q82,74 64,62Z", lin(LT(col), MD(col), DK(col), a=70)) + p("M58,66Q40,88 24,114L42,108L50,120Q58,92 68,68ZM70,66Q88,88 104,114L86,108L78,120Q70,92 60,68Z", lin(LT(col), MD(col), DK(col), a=80))
    return s + ln("M28,46Q46,50 58,60M100,46Q82,50 70,60", DK(col), 2.6) + r(53, 50, 22, 24, col, rx=7)


def knotcord(col="blue", bead_="gold", tassels=2):
    s = ""
    for d in ("M64,60Q36,58 32,36Q34,16 52,18Q66,24 64,60Q62,24 76,18Q94,16 96,36Q92,58 64,60",):
        s += ln(d, INK, 11) + ln(d, MD(col), 6.6) + ln(d, LT(col), 2, stroke_dasharray="4 5", opacity=.9)
    for x in (50, 78) if tassels == 2 else (64,):
        s += ln("M64,62Q%d,72 %d,82" % (x, x), INK, 10) + ln("M64,62Q%d,72 %d,82" % (x, x), MD(col), 6) + p("M%d,82H%dL%d,118Q%d,124 %d,118Z" % (x - 8, x + 8, x + 11, x, x - 11), col, INK, 2.2) + ln("M%d,92L%d,117M%d,92L%d,117" % (x - 3, x - 5, x + 3, x + 5), DK(col), 2) + r(x - 9, 78, 18, 9, bead_, INK, 2, rx=3)
    return s + c(64, 60, 9, bead_)


def sash(col="red", deco=None):
    d = "M18,30Q46,14 64,40Q84,66 110,46L118,68Q86,92 60,66Q42,44 24,54Z"
    return p("M94,62Q104,88 92,118L80,108L70,118Q80,90 78,72Z", col) + p(d, lin(LT(col), MD(col), DK(col), a=70)) + ln("M24,40Q46,28 62,52Q82,78 112,58", DK(col), 2.6) + (deco or "") + p("M80,60Q94,54 98,66Q96,80 84,78Q76,70 80,60Z", col)


def cloth(col="white", mk=None, stain=None):
    """A folded cloth."""
    s = p("M16,86L64,104L112,86V98L64,118L16,98Z", DK(col)) + p("M16,72L64,90L112,72V86L64,104L16,86Z", MD(col)) + p("M16,58L64,38L112,58V72L64,90L16,72Z", lin(LT(col), MD(col), a=60)) + p("M16,58L64,38L112,58L64,77Z", LT(col), INK, 2)
    return s + (c(70, 57, 13, stain, None, ry=6) + c(50, 59, 5, stain, None, ry=2.6) if stain else "") + (mark(mk, MD("red"), 64, 57, .55) if mk else "")


def bandana(col="red"):
    return p("M12,40Q64,14 116,40Q112,54 104,60L64,112L24,60Q16,54 12,40Z", lin(LT(col), MD(col), DK(col), a=60)) + ln("M14,44Q64,24 114,44M34,60Q64,46 94,60M48,80Q64,70 80,80", DK(col), 2.4) + "".join(c(x, y, 4, "#ffffff", None, opacity=.9) for x, y in ((40, 50), (64, 42), (88, 50), (52, 66), (76, 66), (64, 88))) + p("M12,40Q0,46 4,60L18,52ZM116,40Q128,46 124,60L110,52Z", col)


def sandals(col="straw", spikes=False):
    s = ""
    for x, a in ((40, -10), (88, 10)):
        t = p("M-19,-34Q-20,-50 0,-50Q20,-50 19,-34L17,40Q14,52 0,52Q-14,52 -17,40Z", lin(LT(col), MD(col), DK(col), a=30)) + "".join(ln("M-17,%dQ0,%d 17,%d" % (y, y + 5, y), DK(col), 2) for y in range(-34, 46, 10)) + ln("M0,-30Q-20,-14 -16,8M0,-30Q20,-14 16,8", MD("red"), 6)
        if spikes:
            t += "".join(p("M%d,%dl5,-13l5,13Z" % (sx - 5, sy), "steel", INK, 1.8) for sx, sy in ((-9, 30), (9, 30), (-9, 48), (9, 48), (0, 16)))
        s += g(t, t=T(x, 66, a, .98))
    return s


def saddle(col="hide", cloth_="purple"):
    return p("M10,62Q34,52 64,58Q94,52 118,62L112,108Q88,116 64,106Q40,116 16,108Z", cloth_) + ln("M16,100Q40,108 64,98Q88,108 112,100", MD("gold"), 4) + p("M20,30Q32,18 42,34Q64,48 86,34Q98,14 110,24Q114,44 102,62Q82,82 64,80Q42,82 26,62Q16,46 20,30Z", lin(LT(col), MD(col), DK(col), a=60)) + ln("M42,34Q64,48 86,34", LT(col), 4) + ln("M34,66V96M94,66V96", MD("hide"), 6) + p("M26,94H42V110H26ZM86,94H102V110H86Z", "none", MD("gold"), 4.4)


def bridle():
    d = "M40,20Q64,10 88,20Q92,54 80,86Q64,98 48,86Q36,54 40,20Z"
    return ln(d, INK, 13) + ln(d, MD("hide"), 8.6) + ln("M42,50Q64,60 86,50", INK, 12) + ln("M42,50Q64,60 86,50", MD("hide"), 7.6) + "".join(c(x, y, 8, "none", INK, 7) + c(x, y, 8, "none", MD("gold"), 4) for x, y in ((46, 88), (82, 88))) + ln("M40,92Q14,110 22,122M88,92Q114,110 106,122", INK, 9) + ln("M40,92Q14,110 22,122M88,92Q114,110 106,122", MD("red"), 5) + c(64, 54, 7, "gold") + c(64, 16, 8, "red")


def flute(col="bamboo", bind="dwood", half=False):
    s = r(0 if not half else 24, -9, 134 if not half else 86, 18, lin(LT(col), MD(col), DK(col), a=90), rx=6) + "".join(c(x, -1, 4, INK, None) for x in ((26, 62, 76, 90, 104) if not half else (44, 62, 78))) + "".join(r(x, -10, 6, 20, bind, INK, 1.8, rx=2) for x in ((8, 40, 116) if not half else (32, 98)))
    return g(s, ln("M10,-5H126" if not half else "M34,-5H104", "#ffffff", 2, opacity=.6), t="translate(17,111) rotate(-45)")


def warhorn(col="shell"):
    s = p("M12,70Q14,36 52,28Q94,20 108,44Q120,72 92,96Q66,112 40,100Q14,94 12,70Z", lin(LT("cream"), MD("orange"), DK("orange"), a=60)) + ln("M40,34Q24,60 40,98M62,27Q44,60 62,105M86,28Q72,60 84,100", DK("orange"), 3) + p("M88,52Q108,50 108,70Q100,92 78,90Q70,64 88,52Z", "pink") + r(2, 60, 14, 22, "gold", rx=4)
    return s + ln("M20,58Q14,110 60,116Q100,118 104,92", MD("red"), 4.6)


def net(col="straw", float_=False):
    d = "M20,30Q64,8 108,30Q120,74 96,104Q64,122 32,104Q8,74 20,30Z"
    s = clip(d, "".join(ln("M%d,0L%d,128M%d,0L%d,128" % (x, x + 70, x, x - 70), INK, 5.4) for x in range(-60, 190, 19)), "".join(ln("M%d,0L%d,128M%d,0L%d,128" % (x, x + 70, x, x - 70), MD(col), 2.8) for x in range(-60, 190, 19))) + p(d, "none", INK, 8) + p(d, "none", MD(col), 4.6)
    return s + "".join(c(x, y, 7, "dsteel", INK, 2) for x, y in ((32, 104), (52, 112), (76, 112), (96, 104))) if not float_ else s


def floatball():
    s = c(64, 62, 44, rad("#ffffff", MD("teal"), DK("teal"), cx=.34, cy=.3, r=.85)) + "".join(ln(d, INK, 7) + ln(d, MD("straw"), 4) for d in ("M22,48Q64,34 106,48", "M20,72Q64,96 108,72", "M46,22Q28,62 48,104", "M82,22Q100,62 80,104"))
    return s + ln("M64,18Q58,4 70,2", MD("straw"), 5) + ln("M38,40Q32,48 32,56", "#ffffff", 5, opacity=.8)


def hook():
    d = "M78,18V74Q78,106 50,106Q26,104 26,80"
    return ln(d, INK, 15) + ln(d, lin(LT("steel"), MD("steel"), DK("steel"), a=30), 9.4) + p("M14,88L26,62L40,84L27,78Z", "steel") + c(78, 16, 9, "none", INK, 8) + c(78, 16, 9, "none", MD("steel"), 4.6) + ln("M84,8Q112,2 108,30Q100,56 118,70", INK, 5.4) + ln("M84,8Q112,2 108,30Q100,56 118,70", MD("cream"), 2.8)


def kitetoy():
    return ln("M64,92Q50,104 66,112Q82,118 70,127", MD("red"), 4) + p("M64,6L110,44L64,98L18,44Z", lin(LT("paper"), MD("paper"), a=60)) + p("M64,6L110,44H64Z", "red", INK, 2) + p("M64,98L18,44H64Z", "red", INK, 2) + ln("M64,6V98M18,44H110", MD("wood"), 3) + mark("eye", "#ffffff", 46, 30, .45) + p("M56,102L46,96L46,108ZM56,102L66,96L66,108Z", "sky", INK, 1.8)


def bomb(col="black", fuse=True, mk="skull"):
    s = c(60, 76, 42, ball(col)) + r(48, 26, 26, 16, "iron", rx=4) + (ln("M61,28Q62,10 80,14Q96,18 100,8", INK, 7) + ln("M61,28Q62,10 80,14Q96,18 100,8", MD("straw"), 4) + p(star(104, 12, 6, 16, 7), "yellow", INK, 2) if fuse else "")
    return s + (mark(mk, "#f4e6c4", 60, 80, 1.05) if mk else "") + ln("M32,56Q26,66 26,76", "#ffffff", 5, opacity=.6)


def pellet(col="grey"):
    s = "".join(c(x, y, r_, rad("#ffffff", MD("grey"), DK("grey"), cx=.4, cy=.3, r=.9), INK, 2.4) for x, y, r_ in ((34, 52, 22), (62, 34, 26), (94, 50, 22), (64, 58, 24)))
    return s + c(64, 88, 28, ball("black")) + ln("M40,82Q64,94 88,82M64,62V114", DK("black"), 2.4) + ln("M48,76Q44,84 46,92", "#ffffff", 4, opacity=.55)


def torch(col="wood"):
    s = g(r(-7, 0, 14, 74, col, rx=4) + r(-11, -8, 22, 26, "dwood", rx=4) + ln("M-10,0L10,8M-10,8L10,16", MD("straw"), 3), t=T(70, 58, 28))
    return s + p("M78,66Q46,66 46,40Q46,24 62,12Q60,26 68,30Q70,12 88,2Q84,20 98,30Q112,44 100,58Q92,68 78,66Z", "fire") + p("M78,60Q62,58 62,44Q64,36 70,34Q72,42 76,42Q78,32 86,28Q86,38 92,44Q94,58 78,60Z", "yellow", None)


def flare(col="blue"):
    s = g(r(-13, -14, 26, 66, lin(LT(col), MD(col), DK(col), a=0), rx=4) + r(-15, -18, 30, 9, "gold", rx=3) + r(-15, 44, 30, 10, "gold", rx=3) + mark("star", "#ffffff", 0, 18, .55), t=T(46, 70, 28)) + ln("M34,96Q26,108 32,120", MD("straw"), 4)
    return s + "".join(ln("M84,36L%s,%s" % (f(84 + 36 * math.cos(a)), f(36 + 34 * math.sin(a))), LT(col), 4.4) + c(84 + 38 * math.cos(a), 36 + 33 * math.sin(a), 4, "#ffffff", MD(col), 2) for a in [i * math.pi / 4 + .2 for i in range(8)]) + c(84, 36, 9, "#ffffff", MD(col), 3)


def tuningfork():
    d = "M44,8V54Q44,74 64,74Q84,74 84,54V8"
    return ln(d, INK, 17) + ln(d, lin(LT("dsteel"), MD("dsteel"), DK("dsteel"), a=30), 11) + r(57, 72, 14, 46, "dsteel", rx=5) + ln("M22,18Q12,34 22,50M106,18Q116,34 106,50M10,10Q-4,34 10,58M118,10Q132,34 118,58", LT("sky"), 4, opacity=.85)


def rattle():
    return p("M58,64H70V118Q64,126 58,118Z", "silver") + c(64, 42, 33, ball("silver")) + p(petals(64, 42, 10, 25, 5.4), "white", DK("silver"), 1.8) + c(64, 42, 7, "gold", INK, 2) + c(20, 60, 8, "gold") + c(108, 60, 8, "gold") + ln("M34,54L22,58M94,54L106,58", MD("red"), 4) + r(52, 72, 24, 8, "gold", rx=3)


def alembic():
    s = p("M30,56Q8,72 14,96Q22,116 52,116Q82,116 90,96Q94,72 74,56L70,40H34Z", "#dff3ff", INK, 2.4, opacity=.95) + p("M15,88Q52,78 90,88Q88,115 52,115Q18,114 15,88Z", lin(LT("teal"), MD("teal"), DK("teal"), a=80), INK, 1.8) + p("M30,42Q28,16 52,14Q72,14 78,28L120,58L114,68L74,46Z", "copper")
    return s + r(26, 38, 52, 9, "brass", rx=3) + ln("M24,78Q22,90 28,98", "#ffffff", 5, opacity=.8) + p("M112,70Q104,84 112,88Q122,84 112,70Z", "teal", INK, 1.8) + c(44, 98, 3.6, "#ffffff", None, opacity=.7) + c(62, 94, 2.6, "#ffffff", None, opacity=.7)


def inkpot(col="blue", potc="paper"):
    s = p("M30,52Q14,70 22,94Q30,112 64,112Q98,112 106,94Q114,70 98,52Z", lin(LT(potc), MD(potc), DK(potc), a=50)) + c(64, 52, 36, potc, INK, 2.4, ry=12) + c(64, 53, 29, col, INK, 2, ry=8.4) + p("M84,56Q92,60 90,80Q86,90 82,80Q80,66 76,60Z", col, INK, 1.8)
    return s + g(brushlet(), t="translate(70,50)")


def brushlet():
    return p("M-3,2L30,-46L37,-41L6,6Z", "wood", INK, 2)


def screen_():
    s = ""
    for i, x in enumerate((8, 36, 64, 92)):
        k = 6 if i % 2 else 0
        s += p("M%d,%dL%d,%dV%dL%d,%dZ" % (x, 22 + k, x + 28, 22 + 6 - k, 106 + 6 - k, x, 106 + k), lin(LT("gold"), MD("gold"), a=60) if i % 2 == 0 else lin(MD("gold"), LT("yellow"), a=60), INK, 2.4)
    return s + ln("M10,86Q36,70 50,48Q62,36 88,40", INK, 6) + ln("M10,86Q36,70 50,48Q62,36 88,40", MD("wood"), 3.4) + "".join(p(petals(x, y, 5, 9, 4), "red", INK, 1.2) for x, y in ((34, 66), (50, 48), (70, 36), (90, 44), (22, 80), (78, 56))) + r(4, 18, 120, 5, "crimson", INK, 1.8, transform="skewY(0)") + r(4, 108, 120, 6, "crimson", INK, 1.8)


def tent(col="straw"):
    return p("M4,108L20,98L64,20L108,98L124,108Z", DK(col)) + p("M64,16L116,106H88L64,46Z", MD(col)) + p("M64,16L12,106H40L64,46Z", lin(LT(col), MD(col), a=60)) + p("M64,46L88,106H40Z", "#241424") + p("M64,46L52,106H40ZM64,46L76,106H88Z", LT(col), INK, 2) + ln("M58,8L70,24M70,8L58,24", MD("wood"), 4.4) + disc("crimson", "sun", 9, 40, 80) + ln("M12,106L2,114M116,106L126,114", MD("cream"), 3)


def caltrops():
    s = ""
    for x, y, k in ((44, 46, 1.0), (88, 58, .92), (54, 92, 1.05)):
        s += g("".join(p("M-5,3L0,-34L5,3Z", lin(LT("dsteel"), MD("dsteel"), DK("dsteel"), a=20), INK, 2.2, transform="rotate(%d)" % a) for a in (0, 115, 235, 175)) + c(0, 0, 6, "iron", INK, 1.8), t=T(x, y, 12 * x % 50, k))
    return s


def nails():
    return "".join(g(p("M-3.6,0L0,72L3.6,0Z", lin(LT("dsteel"), MD("dsteel"), a=0), INK, 2) + c(0, -1, 11, "dsteel", INK, 2.2, ry=5.6), t=T(x, y, a)) for x, y, a in ((36, 26, -10), (62, 20, 4), (92, 26, 16), (74, 44, 38)))


def planks(col="wood"):
    s = ""
    for i, y in enumerate((84, 62, 40)):
        s += p("M%d,%dL%d,%dL%d,%dL%d,%dZ" % (12 + i * 4, y, 96 + i * 4, y - 22, 118, y - 12, 34, y + 12), LT(col)) + p("M%d,%dL%d,%dV%dL%d,%dZ" % (34, y + 12, 118, y - 12, y + 2, 34, y + 27), MD(col)) + p("M%d,%dL34,%dV%dL%d,%dZ" % (12 + i * 4, y, y + 12, y + 27, 12 + i * 4, y + 14), "pale") + ln("M44,%dL108,%d" % (y + 16, y - 2), DK(col), 1.8)
    return s


def tar():
    return p("M26,34H102L96,108Q64,120 32,108Z", "dwood") + ln("M29,54Q64,64 99,54M32,90Q64,102 96,90", MD("iron"), 6) + c(64, 34, 39, "dwood", INK, 2.4, ry=13) + c(64, 35, 32, "black", INK, 2, ry=9.4) + p("M84,38Q94,40 92,66Q88,78 83,66Q82,48 74,42Z", "black", INK, 2) + ln("M44,34Q54,30 66,31", "#ffffff", 3, opacity=.6)


def bone(col="bone", rib=False):
    if rib:
        return "".join(p(d, lin(LT(col), MD(col), DK(col), a=40)) for d in ("M22,24Q86,14 104,64Q108,98 86,116Q94,88 84,66Q66,38 22,40Z", "M18,56Q58,52 68,82Q70,104 56,116Q56,96 48,84Q38,72 18,72Z")) + r(10, 14, 16, 74, col, rx=7)
    return g(p("M-44,-7H44Q42,-20 53,-20Q64,-16 58,-3Q68,4 58,13Q48,20 44,8H-44Q-48,20 -58,13Q-68,4 -58,-3Q-64,-16 -53,-20Q-42,-20 -44,-7Z", lin(LT(col), MD(col), DK(col), a=90)) + ln("M-36,-2H30", "#ffffff", 3.4, opacity=.7), t=T(64, 64, -45, .98))


def ash(col="grey", ember=True):
    return p("M8,100Q24,96 38,74Q52,44 68,58Q84,74 92,84Q106,96 120,100Q64,120 8,100Z", lin(LT(col), MD(col), DK(col), a=70)) + (p("M44,92Q52,78 60,90Q70,72 80,94Q62,102 44,92Z", "fire", INK, 1.8) if ember else "") + ln("M56,46Q46,34 56,24Q66,14 58,4M76,54Q86,42 78,32", "#ffffff", 4, opacity=.6) + "".join(c(x, y, 2.6, "orange", None) for x, y in ((40, 58), (90, 62), (64, 34)))


def flamespirit(col="sky", face_=True):
    s = p("M64,6Q72,28 92,42Q114,62 104,90Q94,118 64,118Q34,118 24,90Q18,66 38,46Q40,58 48,62Q44,32 64,6Z", rad("#ffffff", LT(col), MD(col), cx=.5, cy=.75, r=.75)) + p("M64,44Q82,64 82,82Q80,104 64,106Q48,104 46,84Q46,70 56,64Q58,70 60,72Q58,56 64,44Z", "#ffffff", None, opacity=.75)
    return s + (c(56, 84, 4, INK, None, ry=5.4) + c(74, 84, 4, INK, None, ry=5.4) + ln("M60,96Q65,100 70,96", INK, 2.6) if face_ else "")


def seeds(col="black", podc="green"):
    return p("M60,62L56,122H66L68,62Z", podc) + p("M34,22L42,14L52,20L64,10L76,20L86,14L94,22Q86,28 64,28Q42,28 34,22Z", podc) + p("M40,26Q64,34 88,26Q104,58 64,68Q24,58 40,26Z", lin(LT(podc), MD(podc), DK(podc), a=50)) + "".join(c(x, y, 5, col, INK, 1.6) for x, y in ((24, 92), (40, 104), (88, 96), (104, 108), (100, 84), (30, 114), (84, 114)))


def vine(col="green", thorn="violet"):
    d = "M22,116Q14,84 44,78Q82,72 76,48Q66,28 44,40Q34,54 52,58Q78,58 104,20"
    return ln(d, INK, 13) + ln(d, MD(col), 8.4) + ln(d, LT(col), 2.6, opacity=.6) + "".join(p("M%d,%dl%d,%dl%d,%dZ" % q, thorn, INK, 1.8) for q in ((28, 88, -14, -8, 8, 16), (60, 74, 4, 16, -14, -8), (78, 52, 16, 4, -10, 10), (44, 40, -8, -14, 14, 6), (90, 40, 14, 10, -4, -16))) + leafy(104, 22, -60, 26, 9, col) + leafy(24, 112, 200, 22, 8, col)


def rope(col="straw", n=4):
    s = ""
    for i in range(n):
        s += c(64, 44 + i * 13, 44, "none", INK, 16, ry=20) + c(64, 44 + i * 13, 44, "none", MD(col), 11, ry=20) + c(64, 44 + i * 13, 44, "none", LT(col), 4, ry=20, stroke_dasharray="7 7", opacity=.85)
    return s + ln("M104,88Q118,98 116,118", INK, 13) + ln("M104,88Q118,98 116,118", MD(col), 8.4) + r(108, 104, 16, 7, "red", INK, 1.8, rx=2)


def chop(col="grey"):
    """A whetstone block."""
    return p("M14,74L86,44L114,60L42,92Z", LT(col)) + p("M14,74L42,92V112L14,94Z", MD(col)) + p("M42,92L114,60V80L42,112Z", lin(MD(col), DK(col), a=0)) + p("M34,74Q62,70 92,54Q76,72 44,84Z", DK(col), None, opacity=.35) + p("M94,30Q84,44 94,48Q106,44 94,30Z", "water", INK, 2)


def badge(col="gold", mk="sun", star_=True, broken=False, rust=None):
    d = star(64, 64, 8, 54, 42)
    s = p(d if star_ else "M64,10A54,54 0 1 1 63.9,10Z", lin(LT(col), MD(col), DK(col), a=60)) + c(64, 64, 33, rad(MD("crimson"), DK("crimson"), cx=.4, cy=.3) if not rust else ball("bronze"), INK, 2.4) + mark(mk, LT(col), 64, 64, 1.25)
    if rust:
        s += "".join(c(x, y, q, MD("copper"), None, opacity=.75) for x, y, q in ((36, 50, 7), (90, 84, 9), (78, 34, 5), (50, 92, 6)))
    return s + (ln("M70,8L60,34L74,52L62,80", INK, 3.4) if broken else "")


def monplate(col="iron", mk="crab", ink="gold", edge="gold", cordc="navy"):
    """A clan crest on a disc with a cord."""
    return (ln("M64,18Q48,2 64,2Q80,2 64,18", MD(cordc), 5) if cordc else "") + c(64, 68, 50, lin(LT(edge), MD(edge), DK(edge), LT(edge), a=50)) + c(64, 68, 42, rad(LT(col), MD(col), DK(col), cx=.38, cy=.3, r=.85), INK, 2.2) + mark(mk, LT(ink), 64, 68, 1.75)


def fragment(col="steel"):
    d = "M20,108L38,98L104,26L96,16L82,20L58,40L22,86L30,92Z"
    return p(d, lin("#ffffff", MD(col), DK(col), a=60)) + ln("M32,90L92,28", "#ffffff", 4, opacity=.9) + ln("M40,96L62,70L74,62", DK(col), 2) + p("M96,60L112,54L108,70ZM88,86L100,84L94,96Z", col, INK, 2)


def sling():
    d = "M30,14Q22,56 40,84M98,14Q106,56 88,84"
    return ln(d, INK, 9) + ln(d, MD("hide"), 5) + p("M30,78Q64,100 98,78Q100,104 64,112Q28,104 30,78Z", "hide") + stone_small(64, 78)


def stone_small(x, y, r_=20):
    return c(x, y, r_, ball("stone"), INK, 2.4, ry=r_ * .82) + c(x - 6, y - 6, 4, "#ffffff", None, ry=2.6, opacity=.6)


def kit_(col="black", liq="leaf"):
    s = p("M14,44H114V108H14Z", lin(LT(col), MD(col), DK(col), a=60)) + r(14, 40, 100, 12, "crimson", INK, 2.2, rx=3)
    for x, k in ((32, "leaf"), (64, "violet"), (96, "crimson")):
        s += p("M%d,30H%dV58L%d,76V98H%dV76L%d,58Z" % (x - 6, x + 6, x + 12, x - 12, x - 6), lin(LT(k), MD(k), DK(k), a=60), INK, 2.2) + r(x - 7, 18, 14, 14, "wood", INK, 2, rx=3) + ln("M%d,78V92" % (x - 6), "#ffffff", 3, opacity=.7)
    return s


def tin(col="bamboo", open_=True):
    return p("M14,58H114V104Q114,110 108,110H20Q14,110 14,104Z", lin(LT(col), MD(col), DK(col), a=70)) + p("M14,58L26,36H102L114,58Z", "#3a2a20") + "".join(c(x, 50, 13, "white", INK, 2, ry=11) for x in (38, 64, 90)) + r(56, 40, 16, 12, "red", INK, 1.8, rx=4) + r(12, 56, 104, 10, col, rx=3) + ln("M24,82H104", DK(col), 2.6)


def handful(items):
    return "".join(items)


def hourglass(col="gold"):
    return p("M32,18H96Q96,46 72,64Q96,82 96,110H32Q32,82 56,64Q32,46 32,18Z", "#e4f4ff", INK, 2.6, opacity=.9) + p("M40,34H88Q82,50 64,62Q46,50 40,34ZM38,108Q42,88 64,80Q86,88 90,108Z", "yellow", None) + ln("M64,60V84", MD("yellow"), 3) + r(24, 8, 80, 12, col, rx=4) + r(24, 108, 80, 12, col, rx=4)


def lens(col="brass"):
    return g(r(-7, 30, 14, 58, "wood", rx=6) + r(-8, 26, 16, 10, "gold", rx=3), t=T(54, 52, -45)) + c(52, 50, 36, col) + c(52, 50, 27, rad("#ffffff", "#c9ecff", "#6fb6e0", cx=.35, cy=.3, r=.8), INK, 2.4) + ln("M36,48Q38,36 50,32", "#ffffff", 5, opacity=.9)


def glove(col="hide", trim="purple"):
    return p("M38,116V84Q18,66 24,52Q32,46 42,60V26Q44,16 52,24V54V16Q56,6 64,16V54V20Q70,12 76,22V56V34Q82,26 88,36V84L84,116Z", lin(LT(col), MD(col), DK(col), a=40)) + r(32, 96, 60, 20, trim, rx=4) + ln("M52,54V66M64,54V66M76,56V68", DK(col), 2.4) + p("M24,52Q32,46 42,60L40,72Q28,66 24,52Z", "dwood", INK, 2) + ln("M36,106H88", MD("gold"), 3)


def cape(col="teal", trim="gold"):
    d = "M44,22Q64,34 84,22Q104,60 116,108Q96,118 84,108Q74,120 64,110Q54,120 44,108Q32,118 12,108Q24,60 44,22Z"
    return p(d, lin(LT(col), MD(col), DK(col), a=60)) + ln("M50,34Q42,70 44,106M78,34Q86,70 84,106M64,36V108", DK(col), 2.8) + p("M42,18Q64,34 86,18L90,32Q64,46 38,32Z", trim) + c(64, 34, 6, "red", INK, 2)
