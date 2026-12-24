"""Items: medicine, food, scrolls and letters, jade, trophies, trade goods, errand things (names in data/item.json)."""
from shapes import *
import weapons as W
import wear

O = obj
at, hang, stars = wear.at, wear.hang, wear.stars
G = glow
paper_clan = {"Hida": "crab", "Doji": "crane", "Akodo": "lion", "Isawa": "phoenix", "Bayushi": "scorpion", "Kitsuki": "dragon", "Iuchi": "unicorn", "Togashi": "dragon"}
CC = {"crab": "navy", "crane": "sky", "lion": "yellow", "phoenix": "orange", "scorpion": "crimson", "dragon": "green", "unicorn": "purple", "mantis": "teal", "imperial": "jade"}

ELEMSCROLL = lambda el, mk: O(scroll("paper", el, mk, DK(el)))

ICONS = {
    "I000": lambda: O(stone()), "I001": lambda: O(herb("leaf")), "I004": lambda: O(tent()),
    "I010": lambda: O(bottle("green", mk="heart", mkcol="#d8ffd8")), "I011": lambda: O(bottle("crimson", mk="heart", mkcol="#ffd9cc", tag="paper")),
    "I016": lambda: G(64, 60, 60, "#ffcf6a", .6) + O(bowl("black", "fire")), "I018": lambda: O(vial("leaf", mk="snake", mkcol="#123a1c")),
    "I019": lambda: G(64, 64, 62, "#fff0a0", .55) + O(inro("jade", "lotus", net="gold")), "I020": lambda: O(bell("gold", "suzu")),
    "I100": lambda: O(riceball()), "I101": lambda: O(jar("jade", mk="plum", mkcol="#eaffef", open_=True, inside="leaf")),
    "I102": lambda: O(fish("silver"), "".join(c(x, y, 2.2, "#ffffff", INK, 1) for x, y in ((30, 28), (44, 20), (90, 98), (76, 108), (108, 92)))),
    "I103": lambda: O(vial("sky", mk="eye")), "I104": lambda: O(dust("jade")), "I110": lambda: O(mirror("red", kite=True)),
    "I111": lambda: O(fish("wood", a=-14)), "I112": lambda: O(hairpin(pearl("white", 86, 34, 20) + c(66, 46, 8, "gold") + c(98, 58, 8, "gold"), "gold")),
    "I113": lambda: ELEMSCROLL("water", "waves"), "I114": lambda: O(egg("cream", ln("M20,46L40,58L52,42L68,58L82,42L108,56", MD("red"), 6) + ln("M20,84Q36,72 50,84T80,84T110,84", MD("violet"), 6) + c(56, 26, 4, "sky", None) + c(74, 28, 4, "sky", None))),
    "I460": lambda: O(powder("sky")), "I461": lambda: G(64, 64, 60, "#ffe28a", .6) + O(vial("gold", "crimson", mk="moon", mkcol="#8a4a10")),
    "I190": lambda: O(jar("bamboo", "wood", cloth="crimson"), at(root("straw"), 64, 82, .42)), "I131": lambda: O(jar("navy", "wood", cloth="gold"), at(root("straw"), 64, 82, .42)),
    "I115": lambda: O(bowl("black", "cream", p("M58,56Q64,44 70,56Q70,62 64,62Q58,62 58,56Z", "water", INK, 1.6))),
    "I116": lambda: O(at(fish("wood", a=-8), 58, 42, .78), at(fish("bronze", a=10), 70, 88, .78)), "I117": lambda: O(feather("black", "grey")),
    "I120": lambda: O(flare("blue")), "I121": lambda: O(chain("iron", 2, cut=True)), "I122": lambda: O(spool("blue")), "I123": lambda: O(ribbon("violet")),
    "I124": lambda: O(note("blue", None, fold=True), g(W.tetsubo_flat(), t="translate(64,64) scale(.62) translate(-64,-64)")),
    "I140": lambda: W.ICONS["W130"](), "I141": lambda: O(ledger("hide", "coin")), "I142": lambda: O(inro("navy", "crab")),
    "I143": lambda: O(map_("paper", "red", "waves", sea=True)), "I144": lambda: O(bundle("paper", "yellow", 3, "crimson")), "I145": lambda: O(screen_()),
    "I147": lambda: O(book("black", "imperial", mkcol="#ffd98a")), "I149": lambda: O(book("teal")), "I151": lambda: O(note("cream", "crane", MD("sky"))),
    "I152": lambda: O(chain("jade")), "I155": lambda: O(ring("dsteel", "blood")), "I157": lambda: O(scroll("cream", "gold", "crane", MD("sky"), seal="red")),
    "I158": lambda: O(bundle("pink", "crimson", 3), at(mark("heart", "#e0304a", s=INK), 94, 34, 1.2)), "I159": lambda: O(tube("crimson", "gold")), "I160": lambda: O(letter("cream", "jade", "imperial")),
    "I164": lambda: O(knotcord("yellow", "crimson")), "I165": lambda: O(crate_lid()), "I166": lambda: O(book("orange", "phoenix")),
    "I167": lambda: O(note_folded("paper")), "I169": lambda: O(scroll("grey", "black", "phoenix", "#a3142f", stain="shadow")),
    "I171": lambda: ELEMSCROLL("earth", "mountain"), "I172": lambda: O(scroll("cream", "gold", "blades", "#8a1a24", seal="crimson")), "I173": lambda: O(scroll("cream", "jade", "hand", "#17694f")), "I174": lambda: ELEMSCROLL("air", "moon"),
    "I176": lambda: O(gostone("black")), "I178": lambda: O(seal("green", "dragon")), "I179": lambda: O(token("wood", "waves", "#123a5a", "sky")), "I180": lambda: O(note("straw", "lines", torn=True)),
    "I181": lambda: O(jar("paper", open_=True, inside="blue", mk="dot", mkcol=MD("blue"))), "I182": lambda: O(alembic()), "I183": lambda: O(chart()), "I184": lambda: O(inkpot("blue")),
    "I187": lambda: W.tanto("green", "iron", x0=8, hilt=40, x1=128, w=7.2, bow=8),
    "I188": lambda: O("".join(g(r(-24, -36, 48, 72, k, INK, 2.4, rx=5) + r(-18, -30, 36, 60, "none", R["gold"][1], 2.4, rx=3) + mark(q, "#ffe9a8", 0, 0, .9), t=T(x, y, a)) for k, q, x, y, a in (("purple", "eye", 40, 62, -16), ("crimson", "scorpion", 66, 56, 0), ("black", "coin", 92, 66, 16)))),
    "I189": lambda: O(at(mirror("silver", handle=False), 42, 46, .62), at(mirror("silver", handle=False), 88, 54, .62), at(mirror("gold", handle=False), 60, 96, .62)),
    "I191": lambda: O(fan("sky", "pale", mark("crane", "#ffffff", 64, 40, 1.1), tas="sky")), "I193": lambda: O(map_("paper", "crimson", "x", burnt=True)),
    "I194": lambda: G(64, 78, 58, "#ffd76a", .8) + O(vial("gold", "green", mk="dragon", mkcol="#6a3a08", level=58)), "I195": lambda: O(box("iron", "dsteel", "iron")),
    "I196": lambda: O(scorp()), "I401": lambda: O(map_("paper", "blue", "ring")), "I402": lambda: O(note("straw", "lines", seal="crimson", torn=True)),
    "I403": lambda: O(bell("white", "hand", clapper=False)), "I404": lambda: O(note_folded("cream", "crimson")), "I405": lambda: O(wax2()), "I406": lambda: O(at(scorp(), 40, 48, .62, -20), at(scorp(), 90, 50, .62, 16), at(scorp(), 64, 92, .62)),
    "I407": lambda: O(stone("grey")), "I408": lambda: O(bundle("paper", "black", 3, "blue")), "I413": lambda: O(ledger("jade", "mountain")), "I414": lambda: O(note("paper", "lines")),
    "I416": lambda: O(tuningfork()), "I417": lambda: O(letter("cream", "crimson"), wingpair()), "I425": lambda: O(note("paper", "coin", MD("crimson"), seal="crimson")), "I426": lambda: O(poem("pink")),
    "I427": lambda: O(basket("gold", kind="fruit"), at(bell("bronze", "hand"), 92, 40, .42, 20)), "I430": lambda: O(beads("green", "jade", "straw", extra=at(mark("snake", DK("jade")), 64, 95, .5))), "I431": lambda: O(ring("dsteel", snake=True)),
    "I432": lambda: O(scroll("cream", "yellow", "lion", "#a86a14", seal="gold")), "I435": lambda: O(note("cream", "coin", "#a86a14", seal="navy")), "I437": lambda: O(sandals("straw", True)), "I438": lambda: O(rattle()),
    "I440": lambda: O(scroll("paper", "green", "blades", INK)), "I441": lambda: O(letter("paper", "black", "x")), "I442": lambda: O(key("iron")), "I443": lambda: O(plaque()), "I177": lambda: O(book("orange", "x", mkcol="#fff3cf"), at(mark("skull", "#7a1020"), 69, 53, 0.01)),
    "I125": lambda: O(bottle("white", "crimson", mk="crane", mkcol="#2f6fd0")), "I126": lambda: O(incense(1)), "I127": lambda: O(cup("sky", "leaf")), "I168": lambda: O(teapot("orange", mk="phoenix")), "I128": lambda: O(caltrops()),
    "I146": lambda: O(ofuda("paper", "sun", band="red", torn=True)), "I148": lambda: O(monplate("silver", "crane", edge="silver", cordc="sky")), "I150": lambda: G(64, 66, 60, "#8affc0", .7) + O(stone("jade", mk="script", mkcol="#0f4a36")),
    "I153": lambda: O(at(teapot("teal"), 50, 50, .74), at(cup("teal", "leaf", False), 98, 92, .42), at(cup("teal", "leaf", False), 64, 104, .4)), "I154": lambda: O(brokenlink("jade")),
    "I444": lambda: G(64, 64, 62, "#7a5cff", .6) + O(pearl("shadow", 64, 64, 40)), "I156": lambda: arrow("jade"), "I130": lambda: O(pouch("jade", "red", "sun")),
    "I161": lambda: O(inro("black", "imperial")), "I162": lambda: W.tanto(plain="hide", metal="black", hamon=None, w=9, bow=2), "I163": lambda: O(waxseal("jade", "imperial")), "I170": lambda: O(inkpot("blood", "black")),
    "I175": lambda: G(64, 64, 62, "#ff5a3a", .7) + O(pearl("black", 64, 64, 38), "".join(ln("M%d,%dq6,-8 0,-16" % (x, y), "#ff8a5a", 3.4) for x, y in ((40, 22), (64, 16), (88, 22)))),
    "I132": lambda: O(warhorn()), "I133": lambda: O(chop()), "I134": lambda: O(monplate("navy", "crab", ink="steel")), "I135": lambda: O(jar("air", mk="spiral", mkcol="#ffffff", cloth="sky")), "I136": lambda: O(jar("fire", mk="flame", mkcol="#6d1022", cloth="black")),
    "I197": lambda: G(64, 60, 60, "#c8f0ff", .7) + O(crystal("ice")), "I199": lambda: O(p("M36,20H92V108Q64,120 36,108Z", lin(LT("bamboo"), MD("bamboo"), DK("bamboo"), a=20)), ln("M36,48Q64,56 92,48M36,82Q64,90 92,82", DK("bamboo"), 4), c(64, 20, 28, "water", INK, 2.4, ry=8), mark("waves", "#ffffff", 64, 66, .8), ln("M36,36Q14,40 18,70Q20,96 36,94", MD("red"), 5)),
    "I410": lambda: O(raw("jade")), "I412": lambda: O(carrot()), "I415": lambda: O(p("M22,88Q16,56 46,46Q50,24 74,26Q104,30 104,58Q116,84 96,100Q60,116 22,88Z", rad("#fff6c8", "#f0c860", "#a86a20")), ln("M46,46Q66,52 72,70M50,84Q70,94 90,80", DK("straw"), 3)),
    "I418": lambda: O(root("straw")), "I419": lambda: O(rhubarb()), "I420": lambda: O(dust("fire")), "I421": lambda: O(bottle("cream", "straw", mk="lotus", mkcol="#a86a14")), "I422": lambda: O(moxa()), "I423": lambda: O(bark("wood")),
    "I428": lambda: O(torch()), "I424": lambda: O(cup("crimson", "leaf", mk="heart")), "I439": lambda: O(ricecake()), "I429": lambda: G(64, 60, 60, "#cfeeff", .6) + O(lotus("white", "sky", leaf=False)), "I433": lambda: O(scale_("shadow")),
    "I434": lambda: O(fang("dsteel", "shadow", venom="violet")), "I436": lambda: O(gourd("yellow", mk="plum")), "I409": lambda: O(bomb("dwood")), "I400": lambda: O(beads("ice", "ice", "sky")), "I198": lambda: O(pellet()),
    "I185": lambda: O(face("white", cheeks="#f293b4", cords="crimson")), "I186": lambda: O(pouch("hide", "red", coins=True)), "I137": lambda: O(map_("paper", "blue", "mountain")), "I138": lambda: O(bone(rib=True)),
    "I200": lambda: O(pelt("grey", "#2b2a36")), "I201": lambda: O(hidepiece("green")), "I202": lambda: O(p("M66,8Q78,56 112,92Q106,112 92,100Q84,116 70,104Q56,118 44,103Q28,112 16,94Q46,56 66,8Z", "grey"), p("M66,8Q78,54 108,86Q96,92 82,86Q66,80 48,87Q32,94 20,88Q48,54 66,8Z", lin("#ffffff", LT("bone"), MD("bone"), a=20), INK, 2), ln("M30,80l5,4M40,66l5,4M50,50l5,4M98,76l-5,4M89,64l-5,4M80,50l-5,4", DK("bone"), 2), ln("M60,38Q50,60 40,74", "#ffffff", 4.4)),
    "I203": lambda: O(eel("navy")), "I204": lambda: O(sash("red")), "I205": lambda: O("".join(ln("M16,%dQ70,%d 114,%d" % (y0, y0 - 6, y1), INK, 8) + ln("M16,%dQ70,%d 114,%d" % (y0, y0 - 6, y1), "#f4f0ff", 4) for y0, y1 in ((56, 16), (66, 50), (76, 92))), c(18, 66, 13, "fur")),
    "I206": lambda: O(face("skin", eyes="none", mouth="none", cords="hide")), "I207": lambda: O(g(ofuda("paper", "script"), t="translate(-12,8) rotate(-12 64 64) scale(.94)"), g(ofuda("paper", "sun"), t="translate(16,4) rotate(10 64 64) scale(.94)")),
    "I208": lambda: O(omamori("wood", "paw", "red")), "I209": lambda: O(tsuba_("iron", chip=True, inlay="bronze")), "I210": lambda: O(knotcord("violet", "silver")), "I211": lambda: O(pelt("orange", "#2a1410")), "I212": lambda: O(monplate("black", "lion", cordc="red")),
    "I213": lambda: O(pouch("navy", "gold", "waves", coins=True)), "I214": lambda: O(pelt("red")), "I215": lambda: O(badge("silver", "blades")), "I216": lambda: O(tongue()), "I217": lambda: O(p("M12,84Q30,62 64,72Q100,62 116,86Q118,112 64,114Q8,112 12,84Z", "earth"), pearl("bamboo", 62, 56, 30), p("M36,62Q52,78 44,90Q34,84 36,62Z", "earth", INK, 1.8)),
    "I218": lambda: O(lock_("black", "crimson")), "I219": lambda: O(scale_("sky")), "I220": lambda: O(vine("green", "violet")), "I221": lambda: W.tanto(plain="hide", metal="bronze", hamon=None, w=9.5, bow=-1, x1=112), "I222": lambda: O(sling()),
    "I223": lambda: O(scroll("paper", "black", "script", "#6d1022", stain="blood")), "I224": lambda: O(coin("dsteel", "eye")), "I225": lambda: O(kit_()), "I226": lambda: O(husk()), "I227": lambda: O(claw3("grey")), "I228": lambda: O(fang("straw", "green")),
    "I229": lambda: O(wing("grey", "white")), "I230": lambda: O(omamori("green", "skull", "black")), "I231": lambda: O(horn("bone", cap="hide")), "I232": lambda: O(stinger("violet")), "I233": lambda: W.yari("wood", "stone_", rings=(60, 76), ring="hide"),
    "I234": lambda: W.tanto(plain="bone", metal="dsteel", hamon=None, w=8, bow=9, x1=120), "I235": lambda: O(horn("black", "violet")), "I236": lambda: G(64, 64, 58, "#6a3ad0", .6) + O(shard("shadow", light="#c8a8ff")), "I237": lambda: O(badge("bronze", "sun", star_=False, rust=True)),
    "I238": lambda: O(cloth("leaf", stain="blood")), "I239": lambda: O(p(star(64, 64, 8, 54, 30, -90), "gold"), c(64, 64, 20, "sky"), c(57, 56, 5, "#ffffff", None)), "I240": lambda: O(carapace("green")), "I241": lambda: O(snakeskin("leaf")), "I242": lambda: O(sac("leaf")),
    "I243": lambda: O(crableg()), "I244": lambda: O(shell("pink")), "I245": lambda: G(64, 70, 62, "#7ec8ff", .7) + O(flamespirit("sky")), "I246": lambda: O(meat("flesh")), "I247": lambda: O(horn("bone", bands=False, cap=None)), "I248": lambda: O(bandana("red")),
    "I249": lambda: O(kasa()), "I250": lambda: O(inro("wood", "spiral")), "I251": lambda: O(gourd("orange", "red")), "I252": lambda: O(fragment("steel")), "I253": lambda: O(note("straw", "script", INK)), "I254": lambda: O(bottle("wood", "straw")), "I255": lambda: O(fan("pink", "gold", "".join(c(x, y, 6, k, None) for x, y, k in ((40, 58, "yellow"), (64, 34, "teal"), (90, 56, "violet"))), tas="yellow")),
    "I256": lambda: O(coin("jade", "blades")), "I257": lambda: O(inro("crimson", "plum")), "I258": lambda: O(monplate("green", "dragon", cordc="gold")), "I259": lambda: O(wear.tsuka_big("crimson")), "I260": lambda: O(knotcord("jade", "gold", 1)), "I261": lambda: O(scroll("cream", "gold", "sun", "#c8641c")),
    "I262": lambda: O(p("M14,52Q64,30 114,52L104,108Q64,120 24,108Z", "leaf"), at(riceball(), 46, 58, .5), at(riceball(), 82, 58, .5), p("M12,74Q64,92 116,74L112,92Q64,108 16,92Z", "leaf", INK, 2.2), ln("M64,60V112", MD("straw"), 5)),
    "I263": lambda: O(sandals()), "I264": lambda: O(token("pale", "crab", "#173474", "navy")), "I265": lambda: O(tin("dsteel")), "I266": lambda: O(jingasa("crimson", "sun")), "I267": lambda: O(p("M30,18H98V100Q64,120 30,100Z", lin(LT("steel"), MD("steel"), DK("steel"), a=60)), "".join(c(x, y, 5, INK, DK("steel"), 1.6) for x in (46, 82) for y in (34, 52)), ln("M46,34L82,52M82,34L46,52", MD("blue"), 5)),
    "I268": lambda: O(spool("crimson")), "I269": lambda: O(bowl("navy", "orange", at(fish("silver", a=-10), 64, 58, .5))), "I270": lambda: O(rope()), "I271": lambda: O(saltdish()), "I272": lambda: O(omamori("navy", "skull", "straw")), "I273": lambda: W.kama("dsteel") + bolt(34, 34, .5),
    "I274": lambda: O(shell_open(), pearl("white", 64, 74, 17)), "I275": lambda: O(token("dwood", "blades", "#ffe28a", "teal", "round")), "I276": lambda: O(coin("silver", "crane")), "I277": lambda: O(inkpot("black", "teal")), "I278": lambda: O(brush("dwood", "blue", "blue")), "I279": lambda: O(scroll("cream", "crimson", None, stain="blood")),
    "I280": lambda: O(note("straw", None, torn=True), mark("lines", "#a8895a", 62, 62, 1.5)), "I281": lambda: O(omamori("white", "sun", "red")), "I282": lambda: O(fetish()), "I283": lambda: O(token("black", "skull", "#e0304a", "crimson", "round")), "I284": lambda: O(shard("black", light="#d8d0ff")), "I285": lambda: O(fragment("dsteel")),
    "I286": lambda: O(note("cream", "eye", INK, seal="black")), "I287": lambda: O(powder("violet", "skull")), "I288": lambda: W.tanto("hide", "iron", metal="copper", hamon=None, w=7), "I289": lambda: O(dust("dwood", "straw", sparkle=False)), "I290": lambda: G(64, 70, 60, "#a8d8ff", .6) + O(lock_("white", "sky")),
    "I291": lambda: O(hidepiece("teal", scales=False), "".join(c(x, y, 7, "green", DK("teal"), 2) for x, y in ((44, 44), (80, 40), (60, 70), (88, 80), (40, 92)))), "I292": lambda: O(pouch("earth", "hide", "skull")), "I293": lambda: O(hoof()), "I294": lambda: O(tooth()), "I295": lambda: O(seeds()), "I296": lambda: O(wing("bone", "bone")),
    "I297": lambda: O(claw3("violet")), "I298": lambda: O(p("M30,18H98V100Q64,120 30,100Z", lin(LT("black"), MD("shadow"), DK("shadow"), a=60)), ln("M44,30L64,58L52,74L76,108M64,58L88,42", MD("green"), 4)), "I299": lambda: O(saddle("fur", "leaf")), "I300": lambda: O(fang("violet", "black", venom="leaf")),
    "I301": lambda: O(pelt("grey")), "I302": lambda: G(64, 62, 62, "#8adfff", .7) + O(lantern("ice", "black", flamec="sky")), "I303": lambda: O(ash()), "I304": lambda: O(p("M36,84H92L100,112H28Z", "pale"), r(16, 74, 96, 14, "pale", rx=3), p("M34,74Q34,38 64,34Q94,38 94,74Z", lin("#ffffff", "#f2eee6", "#c4beb4", a=70)), c(64, 34, 8, "red")),
    "I305": lambda: O(spool("grey")), "I306": lambda: O(sac("violet")), "I307": lambda: O(cucumber()), "I308": lambda: O(p("M10,58Q64,34 118,58Q112,90 64,96Q16,90 10,58Z", "teal"), c(64, 60, 44, "water", INK, 2.4, ry=14), ln("M40,58Q56,52 74,58T98,60", "#ffffff", 3.4), "".join(ln("M%d,82L%d,104" % (x, x + (x - 64) // 6), MD("green"), 7) for x in (36, 50, 64, 78, 92))),
    "I309": lambda: O(tsuba_("gold", inlay="crimson")), "I310": lambda: O(c(44, 82, 24, ball("dsteel")), c(86, 82, 24, ball("dsteel")), c(64, 46, 24, ball("dsteel"))), "I311": lambda: O(sash("violet")), "I312": lambda: O(snakeskin("straw")), "I313": lambda: O(honeycomb()), "I314": lambda: O(stinger("yellow")),
    "I315": lambda: O(pelt("white")), "I316": lambda: O(fang("silver", "black")), "I317": lambda: O(pelt("fur")), "I318": lambda: O(fang("bone", "grey")), "I319": lambda: G(64, 60, 60, "#bfe8ff", .7) + O(shard("ice")), "I320": lambda: O(hidepiece("ice", scales=False)), "I321": lambda: O(feather("dwood", "red")),
    "I322": lambda: G(64, 66, 62, "#ff8a30", .9) + O(c(64, 66, 38, "fire"), p("M30,56Q44,40 60,54L52,74L34,76ZM70,40L94,46L98,66L78,62ZM56,82L78,72L92,84L72,102L54,98Z", "black", INK, 2)), "I323": lambda: O(wax2()), "I324": lambda: O(badge("silver", "mountain"), clip("M10,10H118V118H10Z", p("M10,84L30,70L44,88L60,66L78,90L96,72L118,88V118H10Z", LT("ice"), MD("ice"), 2, opacity=.75))),
    "I325": lambda: O(horn("red", cap=None)), "I326": lambda: O(vial("blood", "black", mk="skull", mkcol="#ffd8c8")), "I327": lambda: O(web(), silk("white")), "I328": lambda: G(64, 62, 60, "#8ff0e0", .5) + O(pearl("jade", 64, 64, 40)), "I329": lambda: G(64, 66, 62, "#ff6a20", .9) + O(p("M64,12Q104,48 98,82Q92,114 64,116Q36,114 30,82Q24,48 64,12Z", "black"), p("M64,30L74,56L62,70L78,90L66,108M62,70L44,82M74,56L88,64", "none", MD("orange"), 6), p("M64,30L74,56L62,70L78,90L66,108M62,70L44,82M74,56L88,64", "none", LT("yellow"), 2)),
    "I445": lambda: O(incense(2, "leaf", "white")), "I446": lambda: O(incense(3, "crimson", "gold", "#ffe9a8")), "I447": lambda: O(cup("dwood", "green")), "I448": lambda: O(bottle("crimson", "gold", mk="blades")),
    # errand things
    "I500": lambda: O(floatball()), "I501": lambda: O(teapot("bronze", mk="flame")), "I502": lambda: O(kitetoy()), "I503": lambda: O(basket("violet")), "I504": lambda: O(flute("dwood", "gold")), "I537": lambda: O(p("M18,50H110L100,108H28Z", "pale"), p("M26,50Q40,22 64,30Q92,18 102,50Z", "white"), ln("M24,70H104M26,90H102", DK("pale"), 3), p("M96,60L122,44L126,52L100,70Z", "wood")),
    "I538": lambda: O(lantern("paper", "crimson", "script")), "I539": lambda: W.kama("steel"), "I540": lambda: O(tube("navy", "gold", "x")), "I541": lambda: O(note("blue", None, fold=True), p("M40,94L60,26L88,94Z", "none", "#ffffff", 3.4), ln("M60,26V94M48,68H76", "#ffffff", 2.4, stroke_dasharray="5 4")), "I542": lambda: O(scroll("paper", "yellow", "lines", "#4c3a2a", seal="yellow")), "I543": lambda: O(bell("bronze", "hand")),
    "I544": lambda: O(scroll("cream", "jade", "imperial", "#17694f", seal="crimson")), "I545": lambda: O(candle(3)), "I546": lambda: O(ledger("teal", "waves")), "I547": lambda: O(jar("orange", mk="flame", cloth="cream")), "I548": lambda: O(face("paper", brow="none", lip="paper", eyes="#4a3a34", cords="straw", mouth="none")), "I549": lambda: O(basket("orange")), "I550": lambda: O(bell("bronze")),
    "I551": lambda: O(bottle("pink", "gold", mk="plum", mkcol="#a3142f")), "I552": lambda: O(map_("paper", "green", "lotus")), "I553": lambda: O(bridle()), "I554": lambda: O(jar("wood", open_=True, inside="blue", mk="dot", mkcol=MD("blue"))), "I555": lambda: O(bandage()), "I556": lambda: O(bucket("white")), "I557": lambda: O(ricesack()), "I558": lambda: O(p("M34,82H94L102,112H26Z", "crimson"), r(14, 72, 100, 14, "crimson", rx=3), "".join(c(x, y, 14, ball("orange")) for x, y in ((44, 60), (84, 60), (64, 58), (54, 38), (76, 38))), p("M64,28L52,16L64,20L78,12L70,28Z", "leaf")),
    "I559": lambda: O(bowl("teal", "teal", ln("M64,56L56,66L68,70", INK, 2.6), steam=False)), "I560": lambda: O(net()), "I561": lambda: O(incense(3, "orange", "gold"), at(disc("orange", "sun"), 64, 97, .8)), "I562": lambda: O(map_("paper", "blue", "waves", burnt=True, sea=True)), "I563": lambda: O(seal("crimson", "coin", "gold")), "I564": lambda: O(bell("green")), "I565": lambda: O(note("cream", "waves", MD("blue"))),
    "I566": lambda: O(note_folded("cream", "sky"), at(feather("white", "straw"), 90, 40, .5)), "I567": lambda: O(feather("white", "straw", spot="#6a7280")), "I568": lambda: O(candle(1)), "I569": lambda: O(hook()), "I570": lambda: O(flute("bamboo", "crimson")),
    "I571": lambda: O(silk("black")), "I572": lambda: G(64, 64, 56, "#9affc8", .5) + O(c(64, 64, 46, "gold"), c(64, 64, 34, rad("#eafff4", "#5fd0a0", "#1a7a68", cx=.36, cy=.3, r=.85), INK, 2.2), ln("M46,56Q50,42 64,38", "#ffffff", 5, opacity=.8), "".join(c(64 + 40 * math.cos(math.radians(a)), 64 + 40 * math.sin(math.radians(a)), 3, "gold", INK, 1.2) for a in range(0, 360, 45))),
    "I573": lambda: O(key("brass", tie="blue")), "I575": lambda: O(planks()), "I576": lambda: O(nails()), "I577": lambda: O(tar()), "I578": lambda: O(needle()), "I579": lambda: O(flute("white", "straw", half=True)), "I580": lambda: O(face("white", eyes="none", mouth="none", cords=None), ln("M32,30Q64,20 96,30M30,56Q30,90 62,110", MD("grey"), 2.6, stroke_dasharray="6 5")), "I581": lambda: O(shard("stone")),
    "I582": lambda: O(p("M22,96L30,44L58,22L92,30L106,64L84,82L88,104L50,112Z", lin(LT("bronze"), MD("bronze"), DK("bronze"), a=60)), ln("M34,56Q60,44 96,58M32,72Q58,62 86,76", DK("bronze"), 4), c(60, 88, 6, "green", None, opacity=.7), c(48, 34, 5, "green", None, opacity=.7)), "I583": lambda: O(horsehair()), "I584": lambda: O(waxstick()), "I585": lambda: O(jar("dwood", "straw", open_=True, inside="orange", mk="plum")), "I586": lambda: G(64, 70, 60, "#ffb070", .7) + O(stone("grey"), ln("M44,60L58,72L54,88M58,72L78,64", MD("orange"), 4)),
}
for _i, _f in enumerate(("Hida", "Doji", "Akodo", "Isawa", "Bayushi", "Kitsuki", "Iuchi", "Togashi")):
    _k = paper_clan[_f]
    _c = CC[_k] if _f != "Togashi" else "jade"
    _b = 505 + 4 * _i
    ICONS["I%d" % _b] = lambda c_=_c, k_=_k: O(seal(c_, k_, "gold"))
    ICONS["I%d" % (_b + 1)] = lambda c_=_c, k_=_k: O(incense(3, "wood", c_), at(mark(k_, "#fff3cf"), 64, 98, .42))
    ICONS["I%d" % (_b + 2)] = lambda c_=_c, k_=_k: O(box("wood", c_, None), disc(c_, k_, 19, 64, 82))
    ICONS["I%d" % (_b + 3)] = lambda c_=_c, k_=_k: O(book(c_, k_))
for _n, _p in {
    "I587": lambda: O(p("M6,100L122,84L118,104L12,116Z", "pale"), fish("bronze", a=-14), ln("M10,86L118,58", MD("bamboo"), 5), "".join(ln("M%d,%dl8,18" % (x, 56 - (x - 40) // 5), "#3a1a10", 4) for x in (44, 58, 72)) + ln("M50,20q-7,-8 0,-15M74,16q-7,-8 0,-15", "#ffffff", 4, opacity=.7)),
    "I588": lambda: O(cup("navy", "wood", mk="waves")), "I589": lambda: O(p("M10,70H118L106,108H22Z", "black"), ln("M14,80H114", MD("red"), 4), c(64, 70, 54, "white", INK, 2.4, ry=17), "".join(p("M%d,56Q%d,46 %d,56L%d,80Q%d,86 %d,80Z" % (x, x + 12, x + 24, x + 22, x + 12, x + 2), lin("#ffb066", "#b04a1a", "#5a1c10", a=60), INK, 2) + ln("M%d,60L%d,76" % (x + 12, x + 12), "#ffcf8a", 2.4) for x in (24, 52, 80)), steamy(64, 38)),
    "I590": lambda: O(bowl("crimson", "fire", c(52, 58, 7, "red", INK, 1.6) + c(74, 60, 7, "red", INK, 1.6) + leafy(60, 56, -20, 18, 6))), "I591": lambda: O(dumplings("cream")), "I592": lambda: O(bowl("navy", "straw", mark("spiral", "#ffffff", 64, 58, .5))) + bolt(100, 34, .5),
    "I593": lambda: O(mochi(("yellow", "white", "yellow"))), "I594": lambda: O(pot("dsteel", "orange", c(48, 54, 7, "orange", INK, 1.6) + c(66, 58, 8, "flesh", INK, 1.6) + c(84, 53, 7, "white", INK, 1.6))), "I595": lambda: O(ricecake("yellow", mark("lion", "#a3142f", 64, 38, .8))),
    "I596": lambda: O(pot("wood", "cream", c(46, 55, 8, "white", INK, 1.6) + leafy(60, 58, -10, 24, 8) + c(86, 55, 7, "orange", INK, 1.6))), "I597": lambda: O(dumplings("orange", mk="flame")), "I598": lambda: G(64, 60, 64, "#ffb040", .7) + O(p("M4,96Q64,124 124,96L116,84H12Z", "crimson"), c(64, 84, 56, "gold", INK, 2.6, ry=15), c(64, 82, 48, "crimson", INK, 2, ry=11), at(fish("red", a=-6), 62, 62, .72), at(riceball(), 32, 72, .34), at(riceball(), 98, 72, .34), steamy(64, 30)),
}.items():
    ICONS[_n] = _p


# ------------------------------------------------------------------------------------------------ one-off shapes
def scorp(col="crimson"):
    s = ln("M64,92Q106,92 104,54Q100,16 62,18", INK, 21) + ln("M64,92Q106,92 104,54Q100,16 62,18", MD(col), 15) + ln("M64,92Q106,92 104,54Q100,16 62,18", LT(col), 4, opacity=.55, transform="translate(-2,-2)")
    s += "".join(c(x, y, 9.6, "none", INK, 2) for x, y in ((90, 84), (103, 66), (102, 44), (88, 25)))
    s += p("M66,8L34,18L62,32Q70,20 66,8Z", col) + "".join(ln(q, INK, 9) + ln(q, MD(col), 4.8) for q in ("M34,72L12,62", "M32,84L8,84", "M34,96L12,108", "M52,106L44,122", "M68,106L76,122"))
    return s + p("M26,68Q-2,58 8,36L20,42L26,32Q40,44 38,64Z", col) + p("M52,64Q50,40 72,44L66,54L78,60Q74,74 60,74Z", col) + c(48, 86, 25, ball(col), INK, 2.4, ry=20) + c(36, 80, 3.2, "gold", INK, 1) + c(46, 76, 3.2, "gold", INK, 1)


def tube(col="crimson", cap="gold", mk="sun"):
    return g(r(8, -15, 112, 30, lin(LT(col), MD(col), DK(col), a=90), rx=6) + r(2, -18, 18, 36, cap, rx=5) + r(106, -18, 18, 36, cap, rx=5) + ln("M28,-7H98", "#ffffff", 3.4, opacity=.5) + mark(mk, LT("gold"), 63, 1, .72) + ln("M10,18Q64,50 116,18", MD("red"), 4.4), t="translate(14,106) rotate(-45)")


def crate_lid():
    return p("M10,34L104,16L118,88L24,110Z", "wood") + ln("M14,56L108,36M19,80L113,60", INK, 2.4) + p("M10,34L104,16L107,30L13,49Z", "none", DK("wood"), 1.4, opacity=.5) + g(mark("crane", "#a3142f", 0, 0, 1.5) + c(0, 0, 32, "none", "#a3142f", 4), t=T(64, 62, -11)) + p("M92,96L118,88L112,58Q98,66 100,78Q88,84 92,96Z", "black", None, opacity=.85)


def note_folded(paper="paper", seal_=None):
    s = p("M14,42L64,18L114,42L112,100L64,114L16,100Z", MD(paper)) + p("M14,42L64,70L114,42L64,18Z", LT(paper), INK, 2.2) + p("M16,100L52,62M112,100L76,62", "none", INK, 2.2) + ln("M64,70V113", DK(paper), 2)
    return s + (c(64, 68, 12, ball(seal_), INK, 2.2) if seal_ else "")


def wingpair():
    return g(p("M0,0Q-30,-26 -52,-20Q-44,-10 -48,-2Q-38,0 -38,8Q-22,14 0,8Z", "white", INK, 2.2), t="translate(38,48)") + g(p("M0,0Q30,-26 52,-20Q44,-10 48,-2Q38,0 38,8Q22,14 0,8Z", "white", INK, 2.2), t="translate(94,44)")


def poem(col="pink"):
    d = "M38,8H90V120H38Z"
    return p(d, lin(LT(col), LT(col), MD(col), a=70)) + clip(d, ln("M30,96Q60,70 98,88", MD(col), 5), p(petals(80, 26, 5, 14, 7), "#ffffff", MD(col), 1.6), p(petals(48, 104, 5, 11, 6), "#ffffff", MD(col), 1.6)) + ln("M74,42V86M62,34V78M50,42V70", "#4c2a3a", 4, stroke_dasharray="9 5") + p(d) + ln("M64,8Q56,0 64,-6", MD("crimson"), 4)


def plaque():
    return r(12, 30, 104, 68, "dwood", rx=6) + r(20, 38, 88, 52, "wood", INK, 2, rx=3) + mark("script", "#2a140c", 64, 64, 1.35) + "".join(c(x, y, 4, "gold", INK, 1.6) for x in (18, 110) for y in (36, 92)) + ln("M40,30L64,10L88,30", MD("yellow"), 4.4) + ln("M28,46Q30,64 28,84M100,46Q98,64 100,84", DK("wood"), 2)


def arrow(tip="jade"):
    return obj(g(r(4, -3.4, 104, 6.8, "pale", rx=3) + p("M98,-13L138,0L98,13L106,0Z", tip) + p("M0,-12H22L32,-3H8ZM0,12H22L32,3H8Z", "white", INK, 2.2) + r(90, -5, 10, 10, "red", INK, 1.8, rx=2), t=W.LAY)) + spark(100, 58, .6, "#c8ffdc")


def waxseal(col="crimson", mk="imperial"):
    return p("M64,12Q82,8 90,22Q108,26 108,44Q122,58 112,74Q114,94 96,100Q86,118 66,112Q46,120 36,104Q18,100 18,80Q6,64 18,48Q18,28 36,24Q46,8 64,12Z", rad(LT(col), MD(col), DK(col), cx=.36, cy=.3, r=.85)) + c(64, 64, 34, MD(col), DK(col), 3) + mark(mk, LT(col), 64, 64, 1.4)


def wax2():
    return "".join(p("M%d,%dq-4,-30 16,-36q20,4 18,36q-2,22 -18,22q-16,-2 -16,-22Z" % q, rad("#fff8d8", "#f2d27a", "#b0762c", cx=.36, cy=.3, r=.85)) + ln("M%d,%dq2,-14 8,-18" % (q[0] + 7, q[1] - 4), "#ffffff", 4, opacity=.7) for q in ((22, 66), (72, 82)))


def moxa():
    return p("M20,96Q64,116 108,96L100,82H28Z", "green") + "".join(p("M%d,86L%d,46L%d,86Z" % (x - 13, x, x + 13), lin(LT("straw"), MD("bamboo"), DK("bamboo"), a=60)) + c(x, 46, 5, "fire", INK, 1.6) + ln("M%d,38q-6,-8 0,-14q6,-7 0,-14" % x, "#ffffff", 3.6, opacity=.7) for x in (36, 64, 92))


def husk():
    s = "".join(p("M%d,%dQ%d,%d %d,%dQ%d,%d %d,%dZ" % (26 + i * 17, 88 - i * 11, 20 + i * 17, 52 - i * 9, 46 + i * 17, 44 - i * 7, 62 + i * 15, 66 - i * 9, 48 + i * 16, 96 - i * 12), lin(LT("straw"), MD("straw"), DK("straw"), a=60)) for i in range(4, -1, -1))
    return s + c(30, 74, 4, INK, None) + ln("M16,84L8,92M22,94L18,106M40,98L42,110M58,90L64,104M76,80L84,94", DK("straw"), 4)


def claw3(col="grey"):
    return "".join(p("M%d,76Q%d,40 %d,12Q%d,44 %d,76Z" % (x, x + 4 + k, x + 22 + k * 2, x + 24 + k, x + 22), lin(LT(col), MD(col), DK(col), a=30)) for x, k in ((20, -6), (44, 2), (70, 8))) + p("M12,72Q60,60 104,72Q112,100 84,116H36Q8,98 12,72Z", "hide") + ln("M22,84Q60,74 96,84M36,98Q60,92 82,98", DK("hide"), 3)


def stinger(col="violet"):
    return p("M46,14Q78,6 94,30Q104,60 76,72Q58,80 34,118Q34,84 40,66Q26,34 46,14Z", rad(LT(col), MD(col), DK(col), cx=.5, cy=.25, r=.8)) + ln("M42,60Q60,66 84,54M40,42Q62,50 92,36", DK(col), 4) + p("M34,118Q28,126 34,127Q42,126 34,118Z", "leaf", INK, 1.6) + ln("M54,24Q48,32 50,42", "#ffffff", 5, opacity=.6)


def snakeskin(col="leaf"):
    q = "M24,24Q62,16 58,42Q52,64 80,66Q108,68 102,92Q96,110 70,108"
    return ln(q, INK, 30) + ln(q, MD(col), 25) + ln(q, DK(col), 14, stroke_dasharray="2 14", stroke_linecap="square") + ln(q, LT(col), 6, stroke_dasharray="2 14", stroke_linecap="square") + p("M71,96L46,109L71,121Z", col, INK, 2.2)


def saltdish():
    return p("M10,82Q64,64 118,82Q108,112 64,114Q20,112 10,82Z", lin(LT("sky"), MD("sky"), DK("sky"), a=70)) + p("M28,84Q48,68 60,34Q64,26 70,34Q82,68 100,84Q64,96 28,84Z", lin("#ffffff", "#f0f2fa", "#b8bdd2", a=50)) + "".join(p(SPARK, "#ffffff", INK, 1.6, transform=T(x, y, 0, k)) for x, y, k in ((34, 40, .6), (96, 46, .75))) + ln("M28,98Q64,110 100,98", MD("blue"), 3.4)


def shell_open():
    return p("M10,72Q14,16 64,14Q114,16 118,72Q96,84 64,84Q32,84 10,72Z", rad("#fff4fa", LT("pink"), MD("pink"), cx=.5, cy=.8, r=.9)) + ln("M64,82V20M50,82L34,28M78,82L94,28M38,80L16,50M90,80L112,50", MD("pink"), 2.6) + p("M8,74Q64,98 120,74Q112,112 64,114Q16,112 8,74Z", "violet") + ln("M20,92Q64,110 108,92", LT("violet"), 3)


def fetish():
    return ln("M64,20V116M34,58H94", INK, 15) + ln("M64,20V116M34,58H94", MD("dwood"), 10) + c(64, 34, 24, ball("bone")) + c(55, 32, 6, INK, None) + c(73, 32, 6, INK, None) + ln("M54,47H74M59,43V51M64,43V52M69,43V51", INK, 2.6) + ln("M36,58Q50,84 64,74Q78,84 92,58M56,86H72M56,94H72M56,102H72", MD("crimson"), 4.4) + leafy(38, 60, 120, 28, 6, "crimson") + leafy(90, 60, 60, 28, 6, "crimson")


def tooth():
    return p("M28,38Q28,14 48,18Q64,26 80,18Q102,14 100,42Q98,62 92,78Q90,108 80,112Q70,112 68,86Q64,74 60,86Q58,112 48,112Q36,108 36,78Q28,60 28,38Z", rad(LT("bone"), MD("bone"), DK("bone"), cx=.36, cy=.25, r=.95)) + ln("M42,32Q38,44 42,56", "#ffffff", 5, opacity=.8) + p("M36,78Q48,72 60,86Q58,112 48,112Q36,108 36,78Z", "straw", None, opacity=.35)


def honeycomb():
    hx = lambda x, y, k: p(poly([(x + 17 * math.cos(math.radians(a)), y + 17 * math.sin(math.radians(a))) for a in range(30, 390, 60)]), k, INK, 2.4)
    return "".join(hx(x, y, lin("#fff0a0", "#f2b030", "#b06a14", a=60)) for x, y in ((49, 34), (79, 34), (34, 60), (64, 60), (94, 60), (49, 86), (79, 86))) + p("M88,96Q86,116 94,120Q104,118 100,96Q94,88 88,96Z", "yellow", INK, 2) + ln("M42,30L48,26M58,54L64,50M74,82L80,78", "#ffffff", 4, opacity=.7)


def bandage():
    return c(52, 60, 42, "white", INK, 2.4) + c(52, 60, 30, "none", MD("grey"), 2.4) + c(52, 60, 20, "none", MD("grey"), 2.4) + c(52, 60, 9, "wood", INK, 2.2) + p("M58,102Q90,100 94,70L120,78Q118,116 74,118Z", "white") + ln("M70,110Q104,108 108,76", MD("grey"), 2)


def bucket(inside="white"):
    return ln("M24,40Q24,6 64,6Q104,6 104,40", INK, 8) + ln("M24,40Q24,6 64,6Q104,6 104,40", MD("iron"), 4.4) + p("M18,42H110L100,110Q64,120 28,110Z", "wood") + ln("M21,60Q64,72 107,60M26,94Q64,106 102,94", MD("dsteel"), 6) + c(64, 42, 46, "wood", INK, 2.4, ry=13) + c(64, 43, 38, inside, INK, 2, ry=9) + ln("M44,56V112M64,58V116M84,56V112", DK("wood"), 1.8, opacity=.6)


def ricesack():
    return p("M36,34Q12,70 22,104Q64,122 106,104Q116,70 92,34Z", lin(LT("straw"), MD("straw"), DK("straw"), a=60)) + ln("M26,60Q64,74 102,60M22,82Q64,98 106,82", MD("dwood"), 5) + p("M34,30Q48,8 64,22Q80,8 94,30Q80,40 64,38Q48,40 34,30Z", "straw") + ln("M38,34Q64,44 90,34", MD("red"), 6) + "".join(c(x, y, 3.4, "white", INK, 1.2, ry=2.4) for x, y in ((18, 114), (28, 118), (104, 116), (114, 112), (94, 120)))


def horsehair():
    return "".join(ln("M58,18Q%d,60 %d,114" % (30 + i * 11, 18 + i * 16), INK, 10) + ln("M58,18Q%d,60 %d,114" % (30 + i * 11, 18 + i * 16), k, 5.4) for i, k in enumerate(("#8d90a0", "#c4c6d2", "#74778a", "#d5d6df", "#8d90a0", "#b4b6c4"))) + r(44, 14, 30, 22, "red", INK, 2.4, rx=6) + ln("M46,22H72M46,29H72", DK("red"), 2)


def waxstick():
    return g(r(-13, -52, 26, 92, lin(LT("crimson"), MD("crimson"), DK("crimson"), a=0), rx=4) + ln("M-6,-44V32", "#ffffff", 3.4, opacity=.5) + mark("script", LT("gold"), 0, -8, .7), t=T(76, 54, 32)) + p("M14,104Q20,88 40,92Q58,86 62,102Q58,116 38,114Q18,118 14,104Z", "crimson") + mark("dragon", LT("crimson"), 38, 103, .42)


def web():
    return "".join(ln("M64,64L%s,%s" % (f(64 + 62 * math.cos(a)), f(64 + 62 * math.sin(a))), "#cfd2e6", 2) for a in [i * math.pi / 4 + .2 for i in range(8)]) + "".join(ln(poly([(64 + q * math.cos(i * math.pi / 4 + .2), 64 + q * math.sin(i * math.pi / 4 + .2)) for i in range(8)]), "#cfd2e6", 2) for q in (32, 45, 57))


def brokenlink(col):
    a, b = "M46,50L34,62Q14,84 34,100Q52,114 70,96L78,88", "M60,38L76,24Q96,8 112,28Q122,44 104,62L92,74"
    s = "".join(ln(d, INK, 19) + ln(d, lin(LT(col), MD(col), DK(col), a=50), 13.4) + ln(d, LT(col), 3.4, opacity=.7, transform="translate(-2,-2.4)") for d in (a, b))
    return s + p("M44,36L52,44L48,52L56,50M88,86L80,80L84,72", "none", "#ffffff", 3.4) + "".join(p("M%d,%dl7,-3l1,7Z" % q, col, INK, 1.6) for q in ((48, 26), (32, 38), (92, 96), (100, 84)))
