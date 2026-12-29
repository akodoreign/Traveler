"""Clothes, armour, hats, masks, charms: one drawing per piece (names in data/armor.json)."""
from shapes import *

O = obj
stars = lambda col="#fff3cf", pts=((44, 60), (84, 50), (60, 92), (96, 84), (30, 88)): "".join(p(SPARK, col, None, transform=T(x, y, 0, .45)) for x, y in pts)
pend = lambda part_, col="red", y=44: cord(col, y) + part_
at = lambda part_, x, y, k=1.0, a=0: g(part_, t="translate(%s,%s) rotate(%s) scale(%s) translate(-64,-64)" % (f(x), f(y), f(a), f(k)))
hang = lambda part_, col="red", k=.68, y=84: cord(col, 44) + at(part_, 64, y, k)
flames = "".join(p("M%d,120q-12,-16 2,-34q-1,14 8,16q8,-12 2,-22q22,18 6,40Z" % x, "fire", INK, 1.4) for x in (34, 54, 74, 90))
wrapd = lambda col: g(tsuka_big(col), t="")


def tsuka_big(col, silk="#fbf1da"):
    s = r(4, -13, 124, 26, col, rx=6)
    for i in range(6):
        x = 18 + i * 18
        s += p("M%d,0L%d,-9L%d,0L%d,9Z" % (x - 8, x, x + 8, x), silk, INK, 1.6)
    return g(s + r(0, -15, 10, 30, "gold", rx=4), t="translate(18,110) rotate(-45)")


def elemdots():
    return "".join(disc(cn, mk, 9.5, x, y, .72, edge="gold") for cn, mk, x, y in (("earth", "mountain", 48, 92), ("water", "waves", 64, 102), ("fire", "flame", 80, 92), ("air", "spiral", 41, 50), ("void", "ring", 87, 50)))


ICONS = {
    "A100": lambda: O(robe("wood", "cream", "dwood", trim="pale"), p("M34,24Q64,40 94,24L104,40Q64,58 24,40Z", "green", INK, 2.2), c(64, 44, 5, "bronze", INK, 1.8)),
    "A101": lambda: O(armour("iron", "crimson", "bronze", sode=False, scale=True)),
    "A102": lambda: O(jingasa("black")),
    "A103": lambda: O(jingasa("green", "imperial")),
    "A104": lambda: O(cord("straw", 44), bead("orange", 52, 78, 17), g(p("M0,0L10,-6L12,8Z", "hide", INK, 2), t=T(74, 64, 20)), ln("M70,70Q92,88 112,82", "#ffffff", 4), p("M56,96Q64,120 90,114Q78,100 70,92Z", "fur", INK, 2)),
    "A107": lambda: O(p("M18,20Q60,8 108,18L100,46L112,62L96,78L104,104L78,94L60,120L46,92L24,104L32,70L14,56Z", "violet"), ln("M36,26Q40,60 36,90M62,20Q66,60 60,106M88,22Q84,60 92,92", LT("violet"), 3, opacity=.7), ln("M20,24Q60,12 106,22", MD("gold"), 4)),
    "A108": lambda: O(armour("navy", "sky", "steel", "crab", heavy=True)),
    "A110": lambda: O(kabuto("iron", "blue", "gold")),
    "A111": lambda: O(robe("teal", "white", "gold", hem="gold", crest="spiral"), ofuda_small(30, 92), ofuda_small(92, 92)),
    "A109": lambda: O(armour("black", "violet", "gold")),
    "A106": lambda: O(cord("hide", 48), bead("jade", 64, 80, 28)),
    "A105": lambda: O(cord("hide", 40), "".join(at(bone(), x, y, .42, a) for x, y, a in ((42, 72, 30), (64, 82, 45), (88, 72, 62))), at(fang(), 64, 100, .3)),
    "A112": lambda: O(armour("dsteel", "blue", "gold", "crab", heavy=True)),
    "A113": lambda: O(jingasa("jade", "eye", rim="hide")),
    "A115": lambda: O(cord("red", 40), p("M52,44Q64,34 76,44L78,98Q76,120 64,120Q52,120 50,98Z", lin(LT("jade"), MD("jade"), DK("jade"), a=20)), p("M56,104Q64,94 72,104V112Q64,120 56,112Z", LT("jade"), INK, 1.8), ln("M54,68Q64,74 74,68M54,73Q64,79 74,73", DK("jade"), 2.4)),
    "A116": lambda: O(armour("steel", "blue", "gold", "crab", heavy=True, scale=True)),
    "A114": lambda: O(face("grey", brow=INK, horns="bone", mouth="oni", cords=None, crack=True)),
    "A117": lambda: O(tsuka_big("navy")),
    "A118": lambda: O(fan("dsteel", "iron", mark("crane", "#cfeaff", 64, 40, 1.0), edge="silver", tas="sky")),
    "A119": lambda: O(ofuda("paper", "sun", band="gold", ink="#c8641c")),
    "A120": lambda: O(armour("crimson", "black", "gold", "scorpion")),
    "A121": lambda: O(omamori("teal", "waves", "straw")),
    "A122": lambda: O(p("M14,88Q18,112 64,114Q110,112 114,88Q100,70 64,74Q28,70 14,88Z", "teal"), pearl("white", 64, 58, 34)),
    "A123": lambda: O(brush("wood", "blood", "blood")),
    "A124": lambda: O(robe("white", "gold", "gold", trim="gold", hem="gold", crest="sun")),
    "A125": lambda: O(cape("navy", "straw")) + spark(92, 40, .5, "#bfe8ff"),
    "A126": lambda: O(tsuka_big("white", "#e9c25a")),
    "A127": lambda: O(armour("shadow", "purple", "silver")),
    "A128": lambda: O(robe("purple", "white", "gold", trim="gold", hem="gold", pattern=stars())),
    "A129": lambda: O(pouch("black", "gold"), at(gostone("black"), 34, 98, .42), at(gostone("black"), 98, 96, .42)),
    "A130": lambda: O(book("yellow", "lion", mkcol="#7a4410")),
    "A131": lambda: O(at(fan("jade", "gold", tas=None), 48, 58, .74, -16), at(fan("crimson", "jade", mark("sun", "#ffe7a0", 64, 42, .9), tas="red"), 74, 74, .82, 12)),
    "A132": lambda: O(fang("bone", "hide", "red")),
    "A133": lambda: O(pouch("green", "gold", "eye")),
    "A134": lambda: O(cord("violet", 40), p("M64,42Q92,50 96,78Q100,100 84,108L88,120L70,112L58,122L54,110Q32,108 32,82Q34,52 64,42Z", rad("#6a4fae", "#2a1b52", "#0a0618", cx=.45, cy=.35, r=.8)), p("M46,72L60,78L48,84ZM84,72L70,78L82,84Z", "red", INK, 1.6)),
    "A135": lambda: O(armour("yellow", "crimson", "gold", "lion", heavy=True)),
    "A139": lambda: O(scale_("water")),
    "A140": lambda: O(robe("orange", "white", "crimson", hem="crimson", crest="phoenix")),
    "A141": lambda: O(armour("bronze", "green", "gold")),
    "A142": lambda: O(note("paper", None, fold=False), at(flower("pink", leaf=None), 64, 64, .78)),
    "A143": lambda: O(headband("sky", "white")),
    "A144": lambda: O(box("orange", "crimson", "gold", lid=True), mark("flame", "#fff3cf", 64, 92, .7)) + O(p("M40,6L50,24H78L88,6L92,36L64,56L36,36Z", "orange", INK, 2.2), p("M50,34L58,37M78,34L70,37", "none", INK, 3), p("M60,46H68L64,52Z", INK, None)),
    "A145": lambda: O(face("dsteel", brow="#1a1c26", lip="iron", mouth="sad", cords="iron"), "".join(c(x, y, 2.6, "gold", INK, 1) for x, y in ((36, 24), (92, 24), (30, 60), (98, 60), (44, 98), (84, 98)))),
    "A146": lambda: O(face("wood", brow="#4a2a18", lip="dwood", mouth="smile", cords="straw"), ln("M36,22Q40,60 34,80M92,22Q88,60 94,80M50,16Q52,30 50,38M78,16Q76,30 78,38", DK("wood"), 1.8, opacity=.6)),
    "A147": lambda: O(face("white", lip="black", mouth="calm", cords="black"), ln("M30,40Q44,64 32,84Q46,100 58,108M98,40Q84,64 96,84Q82,100 70,108M52,20Q64,30 76,20", MD("navy"), 5)),
    "A148": lambda: O(halfmask("violet", "gold"), stars("#ffe9a8", ((44, 78), (84, 78), (64, 94)))),
    "A149": lambda: O(face("jade", lip="green", mouth="calm", cords="gold")),
    "A150": lambda: O(face("red", brow=INK, horns="black", mouth="oni", cords="black"), p("M64,12Q82,14 84,34L64,46L44,34Q46,14 64,12Z", INK, None)),
    "A151": lambda: O(face("pale", lip="wood", mouth="none", cords="hide"), p("M34,54Q46,48 57,55M94,54Q82,48 71,55", "none", INK, 3.4), ln("M52,88H76", DK("wood"), 4)),
    "A156": lambda: glow(64, 72, 62, "#ffc860", .7) + O(lantern(iron=True)),
    "A161": lambda: O(feather("black", "violet")),
    "A163": lambda: O(hang(shard("blood"), "black", .74, 82)),
    "A164": lambda: glow(64, 80, 50, "#ff8a30", .85) + O(cord("iron", 40), c(64, 84, 28, "fire"), ln("M40,66Q64,84 92,72M36,84Q62,104 90,96M52,58Q48,90 62,112M78,58Q84,84 74,110", INK, 7), ln("M40,66Q64,84 92,72M36,84Q62,104 90,96M52,58Q48,90 62,112M78,58Q84,84 74,110", MD("iron"), 4)),
    "A165": lambda: glow(64, 62, 60, "#8ff0e0", .6) + O(pearl("teal", 64, 62, 42), ln("M28,96Q64,122 100,96", MD("gold"), 7)),
    "A169": lambda: O(silk("grey")),
    "A166": lambda: O(armour("blue", "white", "gold", "crab", heavy=True)) + spark(100, 24, .7),
    "A167": lambda: O(robe("white", "violet", "gold", trim="gold", hem="gold"), elemdots()),
    "A168": lambda: O(armour("teal", "yellow", "gold", scale=True, sode=True)) + bolt(100, 88, .6),
    "A162": lambda: O(fang("bone", "orange", "green")),
    "A157": lambda: O(saddle("hide", "orange")),
    "A158": lambda: O(hang(shard("ice"), "shadow", .74, 82)),
    "A159": lambda: O(armour("purple", "white", "gold", "unicorn", heavy=True, scale=True)),
    "A160": lambda: O(kabuto("green", "gold", "gold", "imperial")),
    "A155": lambda: O(armour("purple", "gold", "hide", "unicorn", sode=True)),
    "A152": lambda: O(ln("M10,20Q64,-4 118,20", MD("red"), 7), at(ofuda("paper", "flame", band="gold"), 64, 72, .9)),
    "A153": lambda: O(robe("bronze", "cream", "black", trim="gold", crest="flame", hem="black")),
    "A154": lambda: O(mirror("black", "shadow"), p("M44,46Q64,32 84,46M50,62Q64,72 78,62", "none", MD("red"), 4), c(54, 50, 3.4, "red", None), c(74, 50, 3.4, "red", None)),
    "A137": lambda: O(hang(stone("earth", mk="mountain", mkcol="#ffe9b8"), "green", .78, 84)),
    "A138": lambda: O(p("M64,14A50,50 0 1 0 114,64L88,58L94,40L74,42Z", lin(LT("jade"), MD("jade"), DK("jade"), a=60)), mark("script", DK("jade"), 54, 70, 1.3), ln("M64,14L74,42L94,40L88,58L114,64", LT("jade"), 2.6)),
    "A136": lambda: O(cord("sky", 44), c(64, 82, 30, rad("#ffffff", "#a8c0d4", "#4a5f78")), mark("spiral", "#ffffff", 64, 82, 1.3)),
    "A170": lambda: O(kasa()),
    "A171": lambda: O(eboshi()),
    "A172": lambda: O(headband("white", "red")),
    "A173": lambda: O(armour("hide", "blue", "bronze", sode=False), disc("navy", "crab", 13, 64, 58)),
    "A174": lambda: O(halfmask("black", "crimson")),
    "A180": lambda: O(shinobi()),
    "A184": lambda: O(shinobi(), rivets()),
    "A181": lambda: O(dress("green")),
    "A185": lambda: O(dress("green"), rivets()),
    "A182": lambda: O(robe("orange", "cream", "crimson", trim="white", pattern="".join(mark("flame", "#ffe7b8", x, y, .6) for x, y in ((46, 90), (82, 96), (64, 108), (16, 62), (112, 62))))),
    "A186": lambda: O(robe("orange", "cream", "crimson", trim="white", pattern="".join(mark("flame", "#ffe7b8", x, y, .6) for x, y in ((46, 90), (82, 96), (64, 108), (16, 62), (112, 62)))), rivets()),
    "A183": lambda: O(robe("purple", "white", "hide", trim="gold", crest="unicorn", hakama="hide")),
    "A187": lambda: O(robe("purple", "white", "hide", trim="gold", crest="unicorn", hakama="hide"), rivets()),
    "A188": lambda: O(hoodmask("black")),
    "A189": lambda: O(robe("grey", "white", "black", trim="black", hakama="navy"), g(brushlet(), t="translate(96,104) scale(.9)")),
    "A191": lambda: O(robe("grey", "white", "black", trim="black", hakama="navy"), rivets()),
    "A190": lambda: O(robe("white", "white", "straw", trim="cream"), beads_small()),
    "A192": lambda: O(robe("white", "white", "straw", trim="cream"), beads_small(), rivets()),
    "A175": lambda: O(hairpin(at(claw_shape("red"), 88, 38, .62, 18), "gold", "gold")),
    "A176": lambda: O(fan("dsteel", "iron", mark("crab", "#ffd98a", 64, 40, 1.0), edge="steel", tas="navy")),
    "A177": lambda: O(cord("red", 34), at(claw_shape("jade"), 64, 78, .82)),
    "A209": lambda: O(miko()),
    "A210": lambda: O(robe("crimson", "white", "black", trim="gold", hem="gold", pattern="".join(p(petals(x, y, 5, 13, 6), "#ffe0ea", DK("pink"), 1.4) for x, y in ((46, 96), (84, 92), (20, 60), (108, 60), (64, 110))))),
    "A193": lambda: O(fan("purple", "black", "".join(mark("moon", "#ffe9a8", x, y, .7) for x, y in ((64, 34),)) + "".join(p(petals(x, y, 5, 8, 4), "#f0c8ff", None) for x, y in ((34, 60), (92, 58))), tas="violet")),
    "A194": lambda: O(knotcord("red", "gold", 2)),
    "A195": lambda: O(seal("shadow", "x", "violet")),
    "A196": lambda: O(omamori("shadow", "eye", "crimson")),
    "A197": lambda: O(face("red", brow="#3a0612", lip="crimson", eyes=INK, mouth="smile", cords="gold"), stars("#ffe9a8", ((64, 28),))),
    "A198": lambda: O(cord("green", 40), c(64, 82, 30, rad("#fff6c8", "#e8b84a", "#8a5414")), mark("dragon", "#143a2c", 64, 82, 1.0)),
    "A199": lambda: O(lens("brass")),
    "A200": lambda: O(cord("gold", 34), "".join(pearl(k, x, y, 13.5) for k, x, y in (("earth", 28, 60), ("water", 44, 88), ("ice", 64, 102), ("fire", 84, 88), ("air", 100, 60)))),
    "A201": lambda: O(glove("hide", "purple")),
    "A202": lambda: glow(64, 64, 60, "#ffcf9a", .5) + O(gostone("black")),
    "A211": lambda: O(mawashi("white")),
    "A212": lambda: O(mawashi("water", crest="waves")),
    "A213": lambda: O(mawashi("red", "".join(ln("M%d,52l8,22" % x, INK, 5) for x in (24, 36, 48)))),
    "A214": lambda: O(mawashi("green", crest="unicorn")),
    "A215": lambda: O(mawashi("violet", stars("#ffe9a8", ((34, 66), (94, 66), (64, 72), (64, 98))))),
    "A216": lambda: O(mawashi("black", ln("M12,52Q64,75 116,52M12,64Q64,88 116,64", MD("orange"), 5))),
    "A217": lambda: O(mawashi("orange", "".join(mark("flame", "#fff0a0", x, y, .8) for x, y in ((28, 62), (100, 62), (64, 70))))),
    "A218": lambda: O(mawashi("jade", crest="lion", extra=ln("M10,46Q64,68 118,46", INK, 11) + ln("M10,46Q64,68 118,46", LT("white"), 7.4) + ln("M10,46Q64,68 118,46", MD("grey"), 7.4, stroke_dasharray="2 7", stroke_linecap="butt"))),
    "A219": lambda: O(robe("leaf", "cream", "wood", trim="cream", pattern="".join(leafy(x, y, a, 20, 7, "green") for x, y, a in ((44, 100, -50), (78, 104, -120), (18, 64, -30), (104, 66, -140))))),
}


def ofuda_small(x, y):
    return g(r(-7, -14, 14, 28, "paper", INK, 1.8) + ln("M-3,-6H3M0,-8V6M-3,2H3", "#b3202c", 1.8), t=T(x, y))


def rivets():
    """The mark of a reinforced costume: a small steel plate."""
    return part(r(74, 82, 44, 38, "steel", INK, 2.4, rx=6), ln("M74,101H118", INK, 2), ln("M80,92H112M80,111H112", MD("blue"), 4.4, stroke_dasharray="6 5", stroke_linecap="butt"),
                "".join(c(x, y, 2.8, "gold", INK, 1.1) for x in (79.5, 112.5) for y in (87, 115)))


def beads_small():
    return "".join(c(64 + 26 * math.cos(math.radians(a)), 40 + 34 * math.sin(math.radians(a)), 4.6, "dwood", INK, 1.6) for a in range(20, 170, 15)) + p("M60,74H68L71,90H57Z", "crimson", INK, 1.8)
