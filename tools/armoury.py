"""The armours of the wardrobe (tools/loom.py sews them with tools/cpp/armour.h): recipes, colours, and who wears which.
A STYLE is a model; a LOOK is a style in the colours of a clan (its own .pm, same model). The skin beneath is trimmed once for a style:
the fourth entry of a look in "sewn" names the model whose list of hidden skin counts (native_human/under/STYLE~body.tri).
"""


def legs(gaiter, sock, sole="#6a4a20", thong="#2a1a10"):
    return f"cover grain=1.4 from=8.8 to=30 bind=3.2 ease=.15 tint={gaiter} | shoes grain=1.3 to=9.5 tint={sock} soletint={sole} thong={thong}"


def boots(c, sole="#1c120a"):
    return f"cover grain=1.4 from=8.6 to=27 ease=.75 tint={c} | shoes grain=1.3 to=9.5 ease=.55 tint={c} soletint={sole} thong={c}"


def under(cuff=63, wide=.7, bag=0, collars=2, full=1.6, more=""):          # what is worn beneath: kosode with full sleeves, gathered trousers
    return f"robe grain=1.35 hem=63 ease=.4 cuff={cuff} wide={wide} bag={bag} neck=83{more} | trousers grain=1.25 hem=26 full={full} gather=30 pleat=.6 cloth=1 | collar layers={collars} to=74 half=1.5"


CREST = "crest breast=5 breasty=82 breastz=0 back=9 backy=80"
STYLES = {
    # Crab: iron as thick as a gate, red studs, a throat guard
    "L_hida": f"{under(collars=2)} | {legs('#1c2336', '#26345c')} | suneate style=2 face=hammered stud=2 | haidate rows=4 face=plate stud=2.4 studr=.3 rim=.25"
              " | do rows=5 face=hammered breast=77.5 breastface=hammered border=2.6 bordpaint=second stud=2.6 studpaint=second studr=.5 ridge=.4 rim=.35"
              " | kusazuri panels=7 rows=4 to=39 face=hammered stud=2.4 studpaint=second studr=.42 rim=.35 sugake=2.6 cross=0 | sash from=61 to=65.5 cloth=1 | bow style=3 ends=10"
              " | kote style=2 face=hammered stud=1.8 | sode rows=6 half=5.6 to=69 face=hammered stud=2.2 studpaint=second studr=.42 rim=.35 sugake=2.8 cross=0 spread=1 curve=.08 lift=.6"
              f" | gorget rows=3 | {CREST}",
    # smooth plates riveted together
    "L_riveted": f"{under()} | {legs('#2a2c34', '#4a4038')} | suneate style=2 stud=2 | do rows=4 face=plate breast=76.5 breastface=plate border=2 bordpaint=lacquer stud=2 studr=.36 ridge=.7 rim=.25 strappaint=lacquer"
                 " | kusazuri panels=8 rows=4 to=41 face=plate lace=.5 rim=.25 | sash from=61 to=65 cloth=1 | bow style=3 ends=9"
                 f" | kote style=4 splints=6 | sode rows=4 half=4.6 to=74 face=plate sugake=2.4 first=plate curve=.07 | {CREST}",
    # the scouts of the Hiruma: leather and small scales, nothing that rattles
    "L_scout": f"{under(cuff=63.5, wide=.4)} | {legs('#2c3448', '#3a3430')} | suneate style=3 face=leather paint=raw tint=#5a3a20 rim=0 knee=0 tiepaint=raw tie=#2a1a10"
               " | do rows=6 back=88 face=kozane sugake=3.4 cross=0 border=2.4 bordface=leather bordpaint=raw bordtint=#6a4424 rim=0 strapface=leather strappaint=raw straptint=#6a4424 waist=.1"
               " | kusazuri panels=6 rows=3 to=45 sugake=2.6 cross=0 rim=0 gap=1 | sash from=61.5 to=65 cloth=1 | bow style=3 ends=8"
               f" | kote style=3 paint=raw tint=#6a4424 elbow=0 | crest breast=4.4 breasty=81.5 breastz=0 back=8 backy=79.5",
    # the same for bad weather: a sleeveless coat over the scales
    "L_scoutcoat": f"{under(cuff=63.5, wide=.4)} | {legs('#2c3448', '#3a3430')} | suneate style=1 splints=5 rim=.2"
                   " | do rows=6 back=88 face=kozane sugake=3.4 cross=0 border=2.4 rim=.2 waist=.1 | kusazuri panels=6 rows=3 to=44 sugake=2.6 cross=0 rim=.2 gap=1 | sash from=61.5 to=65 cloth=1 | bow style=3 ends=8"
                   " | kote style=1 splints=5 | coat hem=41 | crest breast=0 back=11 backy=78",
    # Kaiu work: every row laced close, plates of hammered iron on the breast
    "L_kaiu": f"{under()} | {legs('#1c2336', '#2c3a5c')} | suneate style=2 | haidate rows=5 face=kozane rim=.2"
              " | do rows=6 lace=.55 breast=79 breastface=hammered border=2.2 bordface=carved bordpaint=metal rim=.3 | kusazuri panels=8 rows=5 to=39 lace=.58 rim=.28 | sash from=61 to=65 cloth=1 | bow style=3 ends=9"
              f" | kote style=1 splints=7 | sode rows=6 half=4.8 to=71 lace=.55 first=hammered firstpaint=lacquer curve=.07 rim=.28 | agemaki | {CREST}",
    # Phoenix: flames cut into the lower edges, wings on the shoulders, broad sleeves
    "L_shiba": f"{under(cuff=64, wide=1.5, bag=4, collars=3)} | {legs('#5a1c10', '#e8c890')} | suneate style=2 face=plate"
               " | do rows=6 lace=.5 breast=78.5 breastface=plate border=2.4 bordface=carved bordpaint=metal ridge=.5 rim=.25"
               " | kusazuri panels=7 rows=4 to=39.5 lace=.5 rim=.3 scallop=2.4 points=3 cols=18 | sash from=61 to=65.5 cloth=1 | bow style=3 ends=12"
               f" | sode rows=5 half=4.6 to=74 lace=.45 lift=2.2 curve=.05 spread=2.2 scallop=2 points=3 rim=.3 first=carved firstpaint=metal | {CREST}",
    # Crane: seven rows of close silk, long hakama, sleeves that fall
    "L_domaru": "trousers grain=1.6 hem=9 full=.45 ease=.25 pleat=.22 cloth=1 | robe grain=1.35 hem=63 ease=.4 cuff=63.5 wide=1.7 bag=6 neck=83 | trousers grain=1.25 hem=6 full=2.4 pleat=1.3 split=27 cloth=1 | collar layers=3 to=74 half=1.4"
                " | do rows=8 lace=.62 border=2.2 bordface=plate bordpaint=second rim=.2 waist=.12 | kusazuri panels=8 rows=5 to=38.5 lace=.64 rim=.24 | sash from=61.5 to=65 cloth=0"
                f" | sode rows=7 half=4.2 to=71 lace=.62 first=carved firstpaint=metal curve=.07 spread=.6 rim=.24 | agemaki | {CREST} | shoes grain=1.3 to=9.5 tint=#e8e4d8 soletint=#8a6a34 thong=#30406a",
    "L_daidoji": f"{under(wide=.6)} | {legs('#39455c', '#c8ccd4')} | suneate style=1 splints=7 | haidate rows=5 face=plate rim=.2"
                 " | do rows=6 lace=.4 breast=78.5 breastface=plate border=2 bordpaint=second rim=.26 ridge=.4 | kusazuri panels=8 rows=4 to=40 lace=.42 rim=.26 | sash from=61 to=65 cloth=1 | bow style=3 ends=10"
                 f" | kote style=1 splints=7 | sode rows=5 half=4.4 to=73 lace=.42 first=plate curve=.07 rim=.26 | {CREST}",
    # Scorpion: small scales on black silk, points everywhere, close to the body
    "L_silk": f"{under(cuff=63, wide=.35, full=1.2)} | {legs('#1c1418', '#241a1e', '#1a1210', '#5a0c14')} | suneate style=1 splints=5 rim=.18 knee=0"
              " | do rows=5 face=fishscale breast=78 breastface=fishscale border=1.8 bordpaint=second rim=.22 ridge=1 waist=.10 back=88.6"
              " | kusazuri panels=9 rows=3 to=43 face=fishscale rim=.26 scallop=3 points=1 cols=8 gap=.3 | sash from=61 to=65.5 cloth=1 cord=1 cordtint=#c08a30 | bow style=3 ends=14"
              f" | kote style=3 face=leather paint=second elbow=1 | sode rows=4 half=4 to=76.5 face=plate paint=second lift=1 spread=2 curve=.10 scallop=2.4 points=1 rim=.3 | {CREST}",
    "L_soshi": f"{under(cuff=63, wide=1.2, bag=3, full=1.4, collars=3)} | {legs('#1c1418', '#241a1e', '#1a1210', '#5a0c14')} | suneate style=2 face=plate paint=second"
               " | do rows=6 lace=.5 breast=78 breastface=fishscale border=2 bordface=carved bordpaint=metal ridge=.9 waist=.10 | kusazuri panels=8 rows=4 to=40 lace=.5 rim=.26 scallop=2.4 points=1 cols=8 | sash from=61 to=65.5 cloth=1 cord=1 cordtint=#c08a30"
               " | coat hem=30 wing=12 spread=3 border=2 | crest breast=0 back=12 backy=77",
    # Lion: gold and brown, great square shoulders, a mane round the neck
    "L_matsu": f"{under(wide=.8)} | {legs('#4a2a14', '#8a5a2c')} | suneate style=2 | haidate rows=5 face=kozane rim=.2"
               " | do rows=6 lace=.5 breast=79 breastface=plate border=2.4 bordface=carved bordpaint=metal rim=.32 ridge=.3 | kusazuri panels=7 rows=5 to=38.5 lace=.5 rim=.32 | sash from=61 to=65.5 cloth=1 | bow style=3 ends=11"
               f" | kote style=2 | sode rows=7 half=5.4 to=68.5 lace=.5 first=carved firstpaint=metal curve=.06 lift=.8 rim=.32 | fur at=collar tint=#d89a48 deep=#7a3a14 half=1.7 long=2.7 count=1500 open=38 | crest breast=5 breasty=80.5 breastz=0 back=9 backy=78",
    "L_akodo": f"{under(wide=.7)} | {legs('#4a2a14', '#8a5a2c')} | suneate style=1 splints=7"
               " | do rows=7 sugake=2.6 border=2.4 bordpaint=second rim=.3 | kusazuri panels=7 rows=4 to=40 sugake=2.4 rim=.3 | sash from=61 to=65 cloth=1 | bow style=3 ends=10"
               f" | kote style=1 splints=7 | sode rows=5 half=4.8 to=72 sugake=2.4 first=plate curve=.07 rim=.3 | {CREST}",
    # Dragon: the armour of the grandfathers, four great skirt plates, leather over the breast
    "L_antique": f"{under(cuff=64, wide=1.2, bag=3, collars=3, full=2)} | {legs('#22402c', '#c8bc94')} | suneate style=2 face=plate"
                 " | do rows=6 lace=.62 breast=77 breastface=leather breastpaint=second border=2.2 bordface=carved bordpaint=metal rim=.3 full=.3 | kusazuri panels=4 rows=5 to=37.5 lace=.62 rim=.34 turn=45 gap=.9 cols=20 spread=2.4 | sash from=61 to=65 cloth=1 | bow style=3 ends=12"
                 f" | sode rows=7 half=5.6 to=68 lace=.62 first=carved firstpaint=metal curve=.03 rim=.32 | agemaki size=1.15 | crest breast=5.4 breasty=81.5 breastz=0 back=0",
    # Unicorn: a rider's coat, leather and scales, fur and high boots
    "L_rideleather": "robe grain=1.35 hem=63 ease=.4 cuff=63 wide=.5 neck=83 | trousers grain=1.25 hem=22 full=1.6 gather=25 pleat=.5 cloth=1 | collar layers=2 to=74 | " + boots("#4a2c18") +
                     " | do rows=4 face=leather breast=77 breastface=leather border=2 bordface=leather bordpaint=second rim=.22 stud=3 studr=.32 strapface=leather waist=.12"
                     " | kusazuri panels=5 rows=3 to=40 face=fishscale first=fishscale firstpaint=second rim=.3 gap=1.2 spread=2.2 cols=12 | sash from=61.5 to=65 cloth=1 cord=1 cordtint=#5a3018"
                     f" | kote style=3 elbow=0 | sode rows=2 half=4.2 to=80 face=fishscale first=fishscale firstpaint=second curve=.09 rim=.3 | fur at=collar half=1.5 long=2.2 count=1100 | fur at=boots y=26 half=1 long=1.8 count=900 | crest breast=4.6 breasty=80.5 breastz=0 back=9 backy=77",
    "L_moto": "robe grain=1.35 hem=63 ease=.4 cuff=63 wide=.7 neck=83 | trousers grain=1.25 hem=22 full=1.8 gather=25 pleat=.5 cloth=1 | collar layers=2 to=74 | " + boots("#3a2416") +
              " | haidate rows=3 face=fishscale rim=.25 to=33.5 | do rows=7 sugake=2.8 cross=0 border=2.2 bordface=carved bordpaint=metal rim=.3 waist=.1 | kusazuri panels=5 rows=3 to=38 face=fishscale first=fishscale firstpaint=second rim=.3 gap=1 spread=2.2 cols=12 | sash from=61 to=65.5 cloth=1 cord=1 cordtint=#5a3018"
              " | kote style=2 face=hammered | sode rows=3 half=4.8 to=76 face=fishscale first=fishscale firstpaint=second curve=.09 rim=.32 | apron back=1 half=8.5 hem=30 top=87.5 cloth=0 off=1"
              " | fur at=collar open=49 half=2.0 long=2.9 count=1700 | fur at=boots y=26.5 half=1.2 long=2.1 count=1100 | crest breast=5 breasty=79 breastz=0 back=12 backy=74",
    # the guard of the Emerald throne, and the champion of the Wall
    "L_champion": f"{under(cuff=63.5, wide=.9, collars=4)} | {legs('#2a3a34', '#e8e2d0')} | suneate style=2 face=plate | haidate rows=5 face=plate lace=.4 rim=.22"
                  " | do rows=6 lace=.58 breast=78 breastface=carved breastpaint=metal border=2.4 bordpaint=second rim=.34 ridge=.4 | kusazuri panels=7 rows=5 to=38 lace=.58 rim=.34 | sash from=61 to=65.5 cloth=1 cord=1 cordtint=#d8a838 | bow style=3 ends=13"
                  " | kote style=2 rim=.3 | sode rows=7 half=5.2 to=69 lace=.58 first=carved firstpaint=metal curve=.07 lift=1 rim=.34 | gorget rows=2 lace=.4 rim=.3 | agemaki | crest breast=0 back=0",
    # Mantis: light scales, one shoulder bare of iron, a sash over the breast
    "L_thunder": f"{under(cuff=66, wide=.6, full=1.4)} | {legs('#1c4a48', '#b89a68')} | suneate style=1 splints=5 knee=0 rim=.2"
                 " | do rows=5 face=fishscale border=2 bordpaint=second rim=.26 waist=.10 back=88.4 | kusazuri panels=6 rows=3 to=45 face=plate lace=.45 rim=.28 scallop=1.6 points=2 cols=12 | sash from=61 to=66 cloth=1 cord=1 cordtint=#d8a838 | bow style=3 ends=15"
                 f" | kote style=4 splints=6 | sode side=1 rows=5 half=4.8 to=73 face=fishscale curve=.08 rim=.3 | crest breast=4.8 breasty=81.5 breastz=0 back=9 backy=79.5",
    "L_yoritomo": f"{under(cuff=63, wide=.9, collars=3)} | {legs('#1c4a48', '#b89a68')} | suneate style=2 face=plate"
                  " | do rows=6 lace=.5 breast=78.5 breastface=carved breastpaint=metal border=2.2 bordpaint=second rim=.3 | kusazuri panels=7 rows=4 to=41 lace=.5 rim=.3 | sash from=61 to=66 cloth=1 cord=1 cordtint=#d8a838 | bow style=3 ends=14"
                  f" | kote style=1 splints=7 | sode rows=5 half=4.6 to=73 lace=.45 scallop=1.8 points=3 cols=18 curve=.07 lift=1 spread=1.8 rim=.32 | {CREST}",
    # foot soldiers: iron scales, honest lacing
    "L_ashigaru": f"{under(cuff=64, wide=.5)} | {legs('#4a4438', '#a08a62')} | suneate style=1 splints=5 rim=.18 knee=0"
                  " | do rows=7 sugake=3 cross=0 border=2 rim=.22 strappaint=lacquer bordpaint=lacquer | kusazuri panels=6 rows=4 to=41.5 sugake=2.6 cross=0 rim=.22 | sash from=61 to=64.5 cloth=1 | bow style=3 ends=8"
                  f" | kote style=1 splints=5 elbow=0 | sode rows=3 half=3.8 to=79.5 sugake=2.4 cross=0 curve=.09 rim=.22 bow=0 | {CREST}",
    # what is left after the war: pieces of three armours
    "L_masterless": f"{under(cuff=65, wide=.8, collars=1)} | {legs('#5a5244', '#8a7852')} | suneate style=3 face=leather paint=raw tint=#5a3c22 rim=0 knee=0 tiepaint=raw tie=#3a2a1a"
                    " | do rows=5 face=worn sugake=3.6 cross=0 breast=78 breastface=worn border=0 rim=.2 strapface=leather strappaint=raw straptint=#5a3c22 | kusazuri panels=5 rows=3 to=44 face=worn sugake=3 cross=0 rim=.16 gap=2.2 turn=20 | sash from=61 to=65 cloth=1 | bow style=3 ends=11"
                    " | kote style=3 side=1 paint=raw tint=#5a3c22 elbow=0 | sode side=-1 rows=5 half=4.4 to=73 face=worn paint=second sugake=2.8 cross=0 curve=.08 rim=.16 bow=0",
    "L_bandit": f"{under(cuff=66, wide=.9, bag=1, collars=1)} | {legs('#4c4a48', '#8a7852')} | do rows=6 back=87.6 face=worn lace=.4 border=1.8 bordface=worn bordpaint=second rim=.16 strapface=worn waist=.1"
                " | kusazuri panels=7 rows=3 to=44.5 face=worn lace=.4 rim=.16 gap=1.4 | sash from=61 to=66 cloth=1 cord=1 cordtint=#8a6a3a | bow style=3 ends=12"
                " | kote style=4 face=worn splints=5 elbow=0 | fur at=collar half=1.5 long=2.3 count=900 tint=#8a7a66 deep=#3a2e24",
}

# lacquer, second lacquer, lacing, metal of the rims (what the eye sees in the sun is a good deal darker)
COLOURS = {
    "crab": ("2a56b4", "c0202a", "a9bfe8", "c8a458"), "crab2": ("3a4a6a", "2a56b4", "d03a34", "b8bcc4"), "crab3": ("24468c", "8a98b4", "e8ecf4", "b8bcc4"),
    "crane": ("4a90dc", "eef4fa", "f4f8ff", "dfe6ee"), "crane2": ("e4ecf6", "3a78c8", "5aa4ea", "dfe6ee"), "crane3": ("30508c", "a8c8ea", "bfdcf8", "d8dde6"),
    "dragon": ("1f8a4c", "c8a04a", "e8dca0", "e8b848"), "dragon2": ("2a5a3c", "a8c8a0", "3fb46a", "e8b848"),
    "lion": ("a86420", "6e2a14", "f0b83a", "f0c860"), "lion2": ("e0a838", "7a3418", "a83a1c", "f0d888"), "lion3": ("7a3c1a", "e0a030", "f4dca0", "e8bc58"),
    "mantis": ("169088", "e8b848", "7fe0cc", "f0c458"), "mantis2": ("1c6a78", "20b098", "f0d480", "f0c458"),
    "phoenix": ("e2581c", "f8c048", "ffd878", "ffd060"), "phoenix2": ("b03018", "ffb83c", "ff9a3c", "ffd060"), "phoenix3": ("f0a030", "c03818", "fff0c8", "ffe08a"),
    "scorpion": ("b01626", "2a1a22", "2c1a24", "e0b050"), "scorpion2": ("3a2430", "c01a2c", "d02034", "e0b050"), "scorpion3": ("8a1020", "4a2a3a", "e8d0c0", "c8ccd4"),
    "unicorn": ("7a3cc4", "e8dcf8", "f0e4ff", "e8c060"), "unicorn2": ("4e2a86", "a878e0", "e8c060", "d8dce6"), "unicorn3": ("9a62d8", "5a3420", "f4ecff", "e0e2ec"),
    "imperial": ("2c9a6c", "f4eedc", "fbf6e8", "f4cc5c"), "imperial2": ("f0e8d4", "2c9a6c", "38b080", "f4cc5c"),
    "ronin": ("6a7a94", "8a5a44", "b8a888", "a89878"), "ronin2": ("8a6a4a", "5a7468", "9a5a4a", "a0a4a8"), "ronin3": ("5c7058", "8a7a52", "c4b48c", "b0905c"), "ronin4": ("84505a", "5a6480", "a8a49c", "a0a4a8"),
    "peasant": ("7a7466", "6a5a44", "a8946a", "8c8478"),
    "domaru": ("33303c", "5a4a80", "9a5ac8", "d8b868"),                    # "black lacquer, purple cords"
}
FUR = {"unicorn": ("#f4ece0", "#a89684"), "unicorn2": ("#8a6a50", "#3a2418"), "unicorn3": ("#d8c8b4", "#7a604a")}
LOOKS = {}

PLATE = """	{
		name = "%s"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0x%s
		rough = 1.000000
		metal = 1.000000
		mparam = 0xff000000
		texmap = 0x02030400
		texture0 = "cloth/armour_color_srgb.png"
		texture1 = "cloth/armour_normal.png"
		texture2 = "cloth/armour_shine.png"
	}
"""


def linear(h):
    return "".join("%02x" % round(255 * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)) for v in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))) + "ff"


def materials(colours):
    return "".join(PLATE % (n, c) for n, c in zip(("lacquer", "second_lacquer", "lacing", "metal", "undyed"), [linear(x) for x in colours] + ["ffffffff"]))


def look(style, colours, main, second):
    n = f"{style}_{colours}"
    if n in LOOKS and LOOKS[n][2] != (main, second):
        raise ValueError(n + " in two cloths")
    LOOKS[n] = (style, COLOURS[colours], (main, second))
    return [n, main, second, style]


CLANS = ("crab", "crane", "dragon", "lion", "mantis", "phoenix", "scorpion", "unicorn", "imperial")


def sewn():
    """old outfit -> clan -> {"m": looks, "f": looks}; the first look is what a traveler gets who buys it"""
    def of(style, clan, v=""):                                              # a style in a clan's colours: kosode of the clan, trousers dark
        a, b = {"": ("1", "4"), "2": ("4", "1"), "3": ("3", "2")}[v]
        return look(style, clan + v if clan + v in COLOURS else clan, f"{clan}_{a}" if clan + v in COLOURS else f"{clan}_1", f"{clan}_{b}" if clan + v in COLOURS else f"{clan}_4")

    def poor(style, i):
        c = ["ronin", "ronin2", "ronin3", "ronin4"][i]
        return look(style, c, f"ronin_{(0, 1, 2, 3)[i]}", f"ronind_{(4, 0, 1, 2)[i]}")

    w = {}
    ronin = {"A101": ("L_ashigaru", "L_masterless", "L_bandit"), "A108": ("L_riveted",), "A116": ("L_kaiu",), "A141": ("L_antique",)}
    own = {"A101": "L_ashigaru", "A108": "L_riveted", "A109": "L_domaru", "A112": "L_hida", "A116": "L_kaiu", "A120": "L_silk", "A135": "L_matsu", "A141": "L_antique",
           "A155": "L_rideleather", "A159": "L_moto", "A166": "L_champion", "A168": "L_thunder", "A173": "L_scout"}
    home = {"A109": "crane", "A112": "crab", "A120": "scorpion", "A135": "lion", "A155": "unicorn", "A159": "unicorn", "A166": "crab", "A168": "mantis", "A173": "crab", "A116": "crab", "A141": "dragon", "A108": "crab"}
    for old, style in own.items():
        for clan in CLANS:                                                  # whoever buys it wears it in the colours of the own clan
            a = [of(style, clan)]
            w.setdefault(old, {})[clan] = {"m": a, "f": a}
        r = [poor(s, i) for i in range(4) for s in ronin.get(old, (style,))]
        w[old]["ronin"] = {"m": r, "f": r}
        w[old]["peasant"] = {"m": [look(style, "peasant", "folk_6", "folkd_6")], "f": [look(style, "peasant", "folk_6", "folkd_6")]}
    many = lambda old, clan, looks: w[old].__setitem__(clan, {"m": looks, "f": looks})
    many("A112", "crab", [of("L_hida", "crab"), of("L_hida", "crab", "2"), of("L_hida", "crab", "3")])
    many("A173", "crab", [of("L_scout", "crab"), of("L_scoutcoat", "crab"), of("L_scout", "crab", "2"), of("L_scoutcoat", "crab", "3")])
    many("A116", "phoenix", [of("L_shiba", "phoenix"), of("L_kaiu", "phoenix", "2"), of("L_shiba", "phoenix", "3")])
    many("A109", "crane", [of("L_domaru", "crane"), of("L_daidoji", "crane", "3"), of("L_domaru", "crane", "2"), of("L_daidoji", "crane")])
    many("A120", "scorpion", [of("L_silk", "scorpion"), of("L_silk", "scorpion", "2"), of("L_silk", "scorpion", "3")])
    many("A109", "scorpion", [of("L_domaru", "scorpion"), of("L_daidoji", "scorpion", "2")])
    many("A135", "lion", [of("L_matsu", "lion"), of("L_akodo", "lion", "2"), of("L_akodo", "lion"), of("L_matsu", "lion", "3"), of("L_akodo", "lion", "3")])
    many("A141", "dragon", [of("L_antique", "dragon"), of("L_antique", "dragon", "2")])
    many("A155", "unicorn", [of("L_rideleather", "unicorn"), of("L_rideleather", "unicorn", "2"), of("L_rideleather", "unicorn", "3")])
    many("A159", "unicorn", [of("L_moto", "unicorn"), of("L_moto", "unicorn", "2"), of("L_moto", "unicorn", "3")])
    many("A166", "imperial", [of("L_champion", "imperial"), of("L_champion", "imperial", "2")])
    many("A168", "mantis", [of("L_thunder", "mantis"), of("L_thunder", "mantis", "2")])
    many("A109", "ronin", [look("L_domaru", "domaru", "ronin_4", "ronind_3")])
    for old, new, clan, looks in (("A135_lion_takeo", "A135", "lion", [of("L_akodo", "lion"), of("L_akodo", "lion", "3"), of("L_matsu", "lion", "2")]), ("A135_lion_goroso", "A135", "lion", [of("L_matsu", "lion", "3")]),
                                  ("A109_crane_daidoji_general", "A109", "crane", [of("L_daidoji", "crane", "2")]), ("A120_scorpion_soshi_officer", "A120", "scorpion", [of("L_soshi", "scorpion")]),
                                  ("A168_mantis_ferryarcher", "A168", "mantis", [of("L_thunder", "mantis"), of("L_thunder", "mantis", "2")]), ("A168_mantis_tadayasu", "A168", "mantis", [of("L_yoritomo", "mantis"), of("L_yoritomo", "mantis", "2")]),
                                  ("shared_A101_4k_male", "A101", None, None), ("trav_rensei_A101_4k_hiplame", "A101", None, None)):
        w[old] = dict(w[new])
        if clan:
            w[old][clan] = {"m": looks, "f": looks}
    return w
