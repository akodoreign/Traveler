"""Conditions, the weakness and gem pictures of the battle screen, the signs of the menus and of data/type.json.

U_<hex> stands in for that codepoint of the game's icon font (conditions: E400.. in the order of gen_status_icons.py)."""
from emblems import *
from letters import text
import wear
import things
import weapons as W

C_ = {
    "atk": "red", "def": "blue", "matk": "magenta", "mdef": "purple", "agi": "teal", "eva": "sky_", "hit": "yellow_", "cri": "orange", "counter": "green", "earth": "earth", "hp": "pink_", "calm": "sky_", "fire": "fire_", "water": "blue",
    "story": "hide", "taint": "purple", "blood": "blood", "dark": "dark", "void": "violet",
}
R["dark"] = ("#a09cb4", "#565468", "#23222e")
R["magenta"] = ("#ffc0ec", "#cc3f9e", "#6a1458")
LITE = "#fffaf0"


def st(sign, kind, badge=None, rim=None, acc=None):
    k, x, y = (.84, 57, 57) if badge else (.98, 64, 64)
    down = badge == "down"
    return tile(C_[kind], gl(sign, LITE, acc or "#ffe08a", k, x, y), rim=rim, dark=down, badge=badge)


G_, V_ = "gold", "violet"
STATUS = {
    0xE400: ("katana", "atk", "up"), 0xE401: ("katana", "atk", "down"), 0xE402: ("shield", "def", "up"), 0xE403: ("breakshield", "def", "down"), 0xE404: ("ward", "mdef", "up"), 0xE405: ("letter", "story", None, None, "#d23a3a"), 0xE406: ("taint", "taint"), 0xE407: ("mountain", "earth", "up"),
    0xE408: ("net", "story"), 0xE409: ("prone", "earth", "down"), 0xE40A: ("breakshield", "dark"), 0xE40B: ("charmbag", "taint"), 0xE40C: ("charmbroken", "taint"), 0xE40D: ("hourglass", "agi", "down"), 0xE40E: ("bolt", "water"), 0xE40F: ("falcon", "hit", "up"), 0xE410: ("tongue", "story", None, None, "#e0606a"),
    0xE411: ("blood", "blood", None, None, "#ff9a9a"), 0xE412: ("trance", "dark"), 0xE413: ("fireward", "fire", "up"), 0xE414: ("veil", "calm"), 0xE415: ("gust", "agi", "up"), 0xE416: ("twoshields", "def", "up"), 0xE417: ("drown", "water"), 0xE418: ("speed", "agi", "up"),
    0xE419: ("evade", "eva", "up", G_), 0xE41A: ("speed", "agi", "up", G_), 0xE41B: ("shield", "def", "up", G_), 0xE41C: ("wall", "earth", None, G_), 0xE41D: ("katana", "atk", "up", G_), 0xE41E: ("counter", "counter", None, G_), 0xE41F: ("star", "cri", "up", G_), 0xE420: ("target", "hit", "up", G_),
    0xE421: ("blind", "dark", None, G_), 0xE422: ("ward", "mdef", "up", G_), 0xE423: ("lotus", "atk", None, G_), 0xE424: ("nocrit", "def", "up", G_), 0xE425: ("flame", "matk", "up", G_), 0xE426: ("heal", "earth", None, G_), 0xE427: ("paw", "atk", None, G_), 0xE428: ("feather", "eva", None, G_), 0xE429: ("centipede", "agi", None, G_), 0xE42A: ("phoenix", "fire", None, G_),
    0xE42B: ("evade", "eva", "up", V_), 0xE42C: ("mountain", "earth", "up", V_), 0xE42D: ("star", "cri", "up", V_), 0xE42E: ("katana", "atk", "up", V_), 0xE42F: ("ward", "mdef", "up", V_), 0xE430: ("speed", "agi", "up", V_), 0xE431: ("target", "hit", "up", V_), 0xE432: ("wing", "def", "down", G_), 0xE433: ("wave", "water"), 0xE434: ("flame", "matk", "up", V_),
    0xE435: ("lotus", "calm"), 0xE436: ("lotus", "void"), 0xE437: ("heal", "hp"), 0xE438: ("jizo", "eva"), 0xE439: ("biting", "atk", "up"), 0xE43A: ("helm", "def", "up"), 0xE43B: ("roots", "earth", "down"), 0xE43C: ("clay", "earth", "down"), 0xE43D: ("bite", "cri", "up"), 0xE43E: ("mutethunder", "dark", None, None, "#ff6a5c"), 0xE43F: ("gusteye", "hit", "down"),
    0xE440: ("dazzle", "hit", "down"), 0xE441: ("rage", "fire"),
    # the engine's own conditions
    0xF2A0: ("down", "dark"), 0xF2A1: ("poison", "taint"), 0xF2A2: ("sleep", "water"), 0xF2A3: ("paralyse", "hit"), 0xF2A4: ("confuse", "atk"), 0xF2A5: ("seal", "dark"), 0xF2A6: ("silence", "dark"), 0xF2A7: ("blind", "dark"), 0xF2A8: ("ice", "calm"), 0xF2A9: ("statue", "earth"), 0xF2AA: ("curse", "void"), 0xF2AB: ("undead", "taint"),
    0xF2AC: ("berserk", "atk"), 0xF2AE: ("fear", "matk"), 0xF2B0: ("regen", "counter"), 0xF2B4: ("reflect", "calm"), 0xF2B5: ("charm", "hp"), 0xF2B6: ("autorevive", "fire"), 0xF2C1: ("fist", "cri"), 0xF2C2: ("shield", "def"), 0xF2C3: ("focus", "void"), 0xF2C4: ("run", "counter"),
}
ICONS = {}
for _cp, _s in STATUS.items():
    ICONS["U_%X" % _cp] = lambda s=_s: st(*s)

# ---- signs without a frame: weapon kinds, slots, tribes, the menu's small signs
def sign(name, k=1.3, acc="#f0bd52", col=None):
    return obj(g(P_[name](col or lin("#fffdf4", "#f3e3bd", a=60), acc), t="translate(64,64) scale(%s)" % f(k)), hi=.35, sh=.25)


def plain(body, k=1.0):
    return obj(g(body, t="translate(64,64) scale(%s)" % f(k)), hi=.35, sh=.25)


IV, GD, K_ = "#fbeecb", "#f0bd52", "#2a1826"
SMALL = {
    0xF24B: lambda: sign("badge"), 0xF260: lambda: plain(person(IV, 0, 0, 1.4) + F("M-6,-44Q0,-52 6,-44L4,-38H-4Z", GD)), 0xF261: lambda: plain(dot(0, -14, 24, "#f2c79c") + F("M-26,-14Q-28,-42 0,-42Q28,-42 26,-14Q16,-28 0,-28Q-16,-28 -26,-14Z", K_) + F("M-5,-40L-8,-54H8L5,-40Z", K_) + F("M-34,46Q-32,14 0,16Q32,14 34,46Z", "blue") + L("M-12,18L0,34L12,18", IV, 6)),
    0xF262: lambda: plain(F("M-30,30Q-34,-46 0,-46Q34,-46 30,30Z", K_) + dot(0, -12, 21, "#f8d6b4", 24) + F("M-24,-12Q-22,-38 0,-38Q22,-38 24,-12Q14,-28 0,-26Q-14,-28 -24,-12Z", K_) + F("M-34,46Q-32,14 0,16Q32,14 34,46Z", "crimson") + L("M-12,18L0,34L12,18", IV, 6) + F(petals(22, -34, 5, 13, 6), "pink") + dot(22, -34, 3.4, GD)),
    0xF263: lambda: sign("wing"), 0xF264: lambda: sign("paw"), 0xF266: lambda: sign("bee"), 0xF267: lambda: sign("fish", 1.35), 0xF269: lambda: sign("skull", 1.4), 0xF26A: lambda: sign("dragon"), 0xF26C: lambda: sign("spirit", 1.35), 0xF271: lambda: sign("statue", 1.35),
    0xF282: lambda: sign("traveler"), 0xF284: lambda: sign("leaf"),
    0xF2D0: lambda: W.ICONS["W100"](), 0xF2D1: lambda: sign("fist", 1.4), 0xF2D2: lambda: wear.ICONS["A112"](), 0xF2D3: lambda: W.ICONS["W101"](), 0xF2D4: lambda: sign("axe"), 0xF2D5: lambda: W.ICONS["W102"](), 0xF2D6: lambda: W.ICONS["W105"](), 0xF2D7: lambda: W.ICONS["W104"](), 0xF2D9: lambda: W.ICONS["W103"](),
    0xF2E0: lambda: sign("shield", 1.4), 0xF2E1: lambda: sign("twoshields"), 0xF2E2: lambda: wear.ICONS["A110"](), 0xF2E3: lambda: wear.ICONS["A170"](), 0xF2E4: lambda: things.ICONS["I112"](), 0xF2E5: lambda: wear.ICONS["A108"](), 0xF2E6: lambda: wear.ICONS["A101"](), 0xF2E7: lambda: wear.ICONS["A124"](), 0xF2EE: lambda: things.ICONS["I430"](),
    0xF240: lambda: sign("hourglass", 1.35), 0xF24F: lambda: things.ICONS["I186"](), 0xF253: lambda: W.ICONS["W100"](), 0xF255: lambda: things.ICONS["I573"](), 0xF25D: lambda: obj(sandals()), 0xF25E: lambda: obj(hourglass("wood")), 0xF25F: lambda: obj(coin("gold")),
    0xF280: lambda: technique(("slash", "crimson", "gold", 0)), 0xF281: lambda: technique(("thrust", "crimson", "gold", 0)), 0xF28F: lambda: technique(("drain", "crimson", "gold", 0)), 0xF2FF: lambda: technique(("hourglass", "navy", "gold", 0)),
    0xF320: lambda: technique(("heal", "green", "gold", 0)), 0xF321: lambda: technique(("void", "violet", "gold", 0)), 0xF322: lambda: technique(("jade", "teal", "gold", 0)), 0xF323: lambda: technique(("horn", "orange", "gold", 0)), 0xF324: lambda: technique(("phoenix", "teal", "gold", 0)), 0xF350: lambda: technique(("shield", "navy", "gold", 0)), 0xF351: lambda: technique(("run", "teal", "gold", 0)), 0xF352: lambda: technique(("steal", "crimson", "gold", 0)),
    0xF300: lambda: kikko("yellow_", gl("star", LITE, k=.9), solid=True), 0xF313: lambda: kikko("teal", gl("traveler", LITE, GOLDEN, k=.9), solid=True), 0xF314: lambda: kikko("black", solid=True), 0xF315: lambda: kikko("navy", gl("lotus", LITE, GOLDEN, k=.9)), 0xF316: lambda: kikko("black"),
    0xF7C0: lambda: obj(p(star(64, 68, 5, 50, 22), lin("#fff6b0", "#ffc83a", "#d9821c", a=70), None)),
    0xF7C4: lambda: obj(p("M64,10L112,62H84V114H44V62H16Z", lin("#e6fff2", "#5fe0a4", "#1c9a68", a=70), None)), 0xF7C5: lambda: obj(p("M64,118L112,66H84V14H44V66H16Z", lin("#ffc0ac", "#f0503e", "#a01c2a", a=70), None)),
    0xF7C6: lambda: obj(r(20, 36, 88, 20, lin("#ffffff", "#cfe0ea", a=80), None, rx=9), r(20, 72, 88, 20, lin("#ffffff", "#b4cad8", a=80), None, rx=9)), 0xF7C7: lambda: obj(p("M32,20L64,50L96,20L108,32L78,64L108,96L96,108L64,78L32,108L20,96L50,64L20,32Z", lin("#c8c4d2", "#7c788c", a=70), None)),
    0xF7C9: lambda: obj(g(p("M-28,-40L0,-14L28,-40L40,-28L14,0L40,28L28,40L0,14L-28,40L-40,28L-14,0L-40,-28Z", "white", None), t="translate(30,30) scale(.62)")),
    0xF800: lambda: plain("".join(rot(r(-7, -46, 14, 92, IV, None, rx=6), a) for a in (0, 60, 120))), 0xF803: lambda: plain(r(-24, -5, 48, 10, "#cfc6da", None, rx=5)),
    0xF810: lambda: sign("shield", 1.4), 0xF811: lambda: sign("reflect"), 0xF812: lambda: plain(L("M-42,-36Q-14,-20 -6,22M42,-36Q14,-20 6,22M0,-42V22", IV, 11) + F("M-24,16H24L0,46Z", IV)), 0xF813: lambda: plain(F("M-46,8L-10,-24V-4H40V20H-10V40Z", IV) + r(-2, -32, 42, 16, IV, None, rx=4)), 0xF814: lambda: plain(c(0, 0, 38, "none", IV, 10, stroke_dasharray="16 11")),
    0xF815: lambda: plain(person(IV, -20, 2, 1.05) + g(person("#8d86a0", 22, 2, 1.05), opacity=.8)), 0xF816: lambda: sign("fist", 1.4), 0xF818: lambda: obj(bell("gold", "suzu")), 0xF81D: lambda: plain(L("M0,0Q-14,-24 -30,-22Q-46,-18 -46,0Q-46,18 -30,22Q-14,24 0,0Q14,-24 30,-22Q46,-18 46,0Q46,18 30,22Q14,24 0,0Z", IV, 11)), 0xF81E: lambda: sign("hourglass", 1.35),
    0xF821: lambda: plain(g(P_["berserk"](IV, GD), t="scale(1.2)") + L("M-40,40L40,-40", K_, 17) + L("M-40,40L40,-40", "#ff6a5c", 9)), 0xF822: lambda: sign("army", 1.3),
    0xF7C8: lambda: obj(r(4, 4, 88, 42, lin("#ff8a5a", "#d8202c", a=80), None, rx=12), text("NEW", 48, 25, 23, "#fffbe0", 4.6, gap=6.4)),
}
SMALL[0xF26D] = wear.ICONS["A150"]
for _i in range(3):                                                # the ranks that lie over another icon's lower right
    SMALL[0xF7D0 + _i] = lambda n=_i: obj("".join(p(star(104 - 0 * i, 106 - i * 27, 5, 20, 9), lin("#fff6b0", "#ffc021", a=70), None) for i in range(n + 1)))
    SMALL[0xF7D8 + _i] = lambda n=_i: obj("".join(p(star(104 - 0 * i, 106 - i * 27, 5, 20, 9), lin("#f0d0ff", "#a050f0", a=70), None) for i in range(n + 1)))
for _cp, _f in SMALL.items():
    ICONS["U_%X" % _cp] = _f

# ---- the battle screen: weaknesses (also the element signs of the menus), shield, gems
WEAK = {"katana": ("katana", "crimson"), "yari": ("yari", "crimson"), "tanto": ("tanto", "crimson"), "tetsubo": ("tetsubo", "crimson"), "yumi": ("yumi", "crimson"), "bo": ("bo", "crimson"), "unarmed": ("fist", "crimson"), "fire": ("flame", "fire_"), "water": ("drop", "blue"), "air": ("gust", "teal"), "earth": ("mountain", "earth"), "void": ("void", "violet"), "jade": ("jade", "jade")}
for _k, (_s, _c) in WEAK.items():
    ICONS["B_" + _k] = lambda s=_s, c_=_c: mon(c_, gl(s, LITE, GOLDEN, k=1.12))
ICONS["B_crystal"] = lambda: mon("ice_", gl("ice_shard", LITE, "#bfeaff", k=1.12))
ICONS["B_unknown"] = lambda: obj(c(64, 64, 52, lin("#8a8298", "#4a4458", a=60), None), c(64, 64, 45, rad("#3a3446", "#17121f", cx=.4, cy=.3, r=.9), INK, 2)) + emb(ln("M50,50Q50,34 65,34Q80,35 79,49Q78,58 68,62Q64,65 64,73", "#b8b0c8", 8) + c(64, 88, 5.4, "#b8b0c8", None))
ICONS["B_shield"] = lambda: obj(p("M64,6L116,24L112,70Q104,106 64,124Q24,106 16,70L12,24Z", lin("#fff3c0", "#e2ac45", "#8f5a1c", "#f0c468", a=60, o=(0, .45, .8, 1)), None), p("M64,19L104,32L101,68Q94,96 64,110Q34,96 27,68L24,32Z", lin("#6fa8f2", "#2a5cc0", "#142a66", a=60), INK, 2.4), p("M64,19L104,32L101,68Q94,96 64,110Z", "#0a1238", None, opacity=.28), ln("M32,40Q46,32 58,30", "#ffffff", 5, opacity=.7))
ICONS["B_gem_on"] = lambda: glow(64, 64, 63, "#c07aff", 1.0) + obj(p("M64,14L104,50L64,114L24,50Z", lin("#ffffff", "#c88cff", "#6a2cd0", a=60), None), p("M64,14L80,50L64,114L48,50Z", lin("#fff4ff", "#b070ff", a=80), None), ln("M24,50H104M64,14L48,50L64,114L80,50L64,14", "#4a1a90", 2.2, opacity=.7), p(SPARK, "#ffffff", None, transform="translate(50,38) scale(.9)"))
ICONS["B_gem_off"] = lambda: obj(p("M64,14L104,50L64,114L24,50Z", lin("#6a6280", "#3a3450", "#1c1828", a=60), None), ln("M24,50H104M64,14L48,50L64,114L80,50L64,14", "#0f0c18", 2.2, opacity=.8), hi=.3, sh=.3)
R["ice_"] = ("#e0f8ff", "#62b4e0", "#245a90")
P_["ice_shard"] = lambda C, A: F("M-6,-38L14,-18L10,34H-16L-20,-14Z", C) + F("M18,-2L32,-12L38,6L32,34H14Z", A) + L("M-6,-38L-8,34M-20,-14L-8,-6L14,-18", "#2a5a80", 2.6)
# seen from across a map: a bright gold tablet with an ink sign, as the small tile before it was
ICONS["B_question"] = lambda: (r(3, 3, 94, 122, "#1d1420", None, 0, rx=17) + r(9, 9, 82, 110, lin("#fff3a8", "#ffd448", "#f0a020", a=80), None, 0, rx=12) + r(12.5, 12.5, 75, 103, "none", "#fffbe0", 2.4, rx=9, opacity=.8)
                              + ln("M29,45Q28,24 50,23Q73,24 71,45Q69,57 57,63Q50,67 50,80", "#1d1420", 15) + c(50, 100, 8.8, "#1d1420", None))
SIZES = {"B_question": (100, 128)}

# ---- the hour, for the field screen: a round window on the sky (RokuganDayNight.sk)
def sky(top, mid, low, *inside, rim="#f3d58c"):
    ring = lin("#fff4cc", rim, "#a8743a", a=60)
    return c(64, 64, 60, "#120d1a", None, opacity=.55) + clip("M10,64A54,54 0 1 1 118,64A54,54 0 1 1 10,64Z", r(8, 8, 112, 112, lin(top, mid, low, a=90), None), *inside) + c(64, 64, 54, "none", ring, 5)


def rays(x, y, r1, r2, col, n=12, w=5):
    return "".join(ln("M%s,%sL%s,%s" % tuple(round(v, 2) for v in (x + r1 * math.cos(a), y + r1 * math.sin(a), x + r2 * math.cos(a), y + r2 * math.sin(a))), col, w) for a in (i * 2 * math.pi / n for i in range(n)))


def sunball(x, y, r_, a, b, halo):
    return glow(x, y, r_ * 2.3, halo, .95) + c(x, y, r_, rad("#fffdf0", a, b, cx=.4, cy=.35, r=.8), None)


SEA = lambda a, b: r(0, 84, 128, 50, lin(a, b, a=90), None)
ICONS["B_clock_dawn"] = lambda: sky("#5a5fb8", "#f08fb0", "#ffd9a0", glow(64, 84, 70, "#fff0c0", .8), rays(64, 84, 32, 46, "#fff3d0", 16, 4), sunball(64, 84, 23, "#ffe2a0", "#ff9a78", "#ffd0a0"), SEA("#c8688c", "#4a3a78"), ln("M44,93H84M52,101H76M58,109H70", "#ffe4bc", 3.4))
ICONS["B_clock_day"] = lambda: sky("#1f78d8", "#5cb4f0", "#c4ecff", rays(64, 62, 31, 42, "#ffe98a", 12, 6), sunball(64, 62, 24, "#ffe066", "#ff9c20", "#fff2b0"), p("M4,112Q10,92 30,96Q38,82 56,92Q74,86 78,102Q92,96 98,112V128H4Z", "#ffffff", None, opacity=.95))
ICONS["B_clock_dusk"] = lambda: sky("#3a2368", "#c43a58", "#ffb050", glow(64, 82, 66, "#ffb060", .8), sunball(64, 82, 25, "#ffc060", "#f0402c", "#ff8a50"), SEA("#8c2850", "#2a1a4c"), ln("M42,93H86M50,101H78M57,109H71", "#ffb87a", 3.4), p("M22,46Q29,38 35,46Q41,38 48,46Q41,43 35,50Q29,43 22,46Z", "#2a1238", None))
ICONS["B_clock_night"] = lambda: sky("#0c1440", "#24409a", "#5a7ad8", glow(60, 62, 56, "#a8c4ff", .75), p("M74,30A34,34 0 1 0 98,80A28,28 0 0 1 74,30Z", lin("#ffffff", "#fdf0b8", "#d8b45c", a=60), None), "".join(p(star(x, y, 4, s, s * .28), "#ffffff", None) for x, y, s in ((94, 40, 10), (102, 62, 5), (34, 32, 6), (26, 84, 4.5), (84, 100, 5))), rim="#cfdcff")
SIZES.update({"B_clock_%s" % n: (128, 128) for n in ("dawn", "day", "dusk", "night")})
