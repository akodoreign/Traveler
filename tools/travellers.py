"""The travellers' own clothes (tools/loom.py sews them): each after the person's painted picture in resource/bust/<key>/.
Every one is a style of its own with its own two cloths and its own lacquers; "sewn" puts it in place of the old mesh of that person.
"""
# the lighter robe beneath: it follows the legs, so a wide stance shows cloth
JUBAN = "trousers grain=1.6 hem=9 full=.45 ease=.25 pleat=.22 cloth=2 tint=%s"


def wrapped(c, sock, sole="#6a4a20", thong="#2a1a10", to=29):
    return f"cover grain=1.4 from=8.6 to={to} bind=3.2 ease=.8 tint={c} | shoes grain=1.2 to=9.5 tint={sock} soletint={sole} thong={thong}"


def boots(c, cuff, sole="#1c120a", to=26):
    return f"cover grain=1.4 from=8.6 to={to} ease=.7 tint={c} | cover grain=1.4 from={to - 4.5} to={to + .6} ease=1.15 tint={cuff} | shoes grain=1.2 to=9.5 ease=.5 tint={c} soletint={sole} thong={cuff}"


STYLES = {
    # Haruki: flame orange over blue and white, tongues of fire round the hem, two wings of gold on the breast, red wrapped boots
    "L_haruki": "trousers grain=1.1 hem=24 full=2 gather=28 pleat=.6 cloth=2 tint=#5a1a14 | robe hem=25 ease=.6 flare=.07 fold=1.2 cuff=63.5 wide=1.9 bag=8 border=2 cuffband=2"
                " | collar layers=4 half=1.35 inner=#2c5a96 inner2=#e8e6e0 inner3=#1c3c70 | edging paint=raw face=cord tint=#ffc83c half=.32 off=-1.15 | sash from=61.5 to=68.5 cloth=2 tint=#4a2416 cord=1 cordtint=#e8a828 | bow style=3 cloth=2 tint=#4a2416 ends=12"
                " | sew what=flames y=27.6 size=9.5 count=18 tint=#ffe27a tint2=#ff9a20 | sew what=wing at=33 both=1 y=78 size=7.5 tint=#ffe27a tint2=#ff9a20 | sew what=flames arm=1 y=65 size=5 count=8 tint=#ffe27a tint2=#ff9a20"
                " | crest breast=0 back=12 backy=80 | " + boots("#6a2414", "#d8922c"),
    # Natsuko: iron scales on deep blue, one great shoulder plate, red cords with tassels
    "L_natsuko": "robe grain=1.35 hem=63 ease=.4 cuff=63.5 wide=1.1 bag=2 neck=83 | trousers grain=1.25 hem=27.5 full=1.9 gather=31 pleat=.7 cloth=1 | collar layers=3 to=74 half=1.5 inner=#ece8dc inner2=#d8d4c8 | " + wrapped("#2c3446", "#3a3430", to=30) +
                 " | suneate style=1 splints=5 rim=.2 | do rows=5 face=kozane sugake=2.2 breast=78.5 breastface=hammered border=2.4 bordface=plate bordpaint=lacquer stud=1.5 studr=.34 rim=.34 strapface=leather strappaint=raw straptint=#8a4a1c"
                 " | kusazuri panels=7 rows=4 to=41 sugake=2.2 rim=.28 | sash from=61 to=65 cloth=2 tint=#a01418 | bow style=3 cloth=2 tint=#a01418 ends=10 | kote style=1 splints=7 | sode side=-1 rows=6 half=5.4 to=70 sugake=2 first=hammered firstpaint=lacquer curve=.07 lift=.8 rim=.34"
                 " | rope side=1 z=6.4 front=78 back=77 half=.55 tint=#c8141c tassels=2 drop=5 | rope side=-1 z=5.6 front=79 back=78 half=.4 tint=#c8141c tassels=2 drop=4 | crest breast=4.2 breasty=81.5 breastz=0 back=9 backy=79.5",
    # Gendo: a dark green jacket with gold medallions, olive beneath, a brocade band across, loose trousers
    "L_gendo": JUBAN.replace("cloth=2 tint=%s", "cloth=1") + " | robe grain=1.35 hem=63 ease=.4 cuff=65 wide=1 bag=2 cloth=1 | trousers hem=8 full=2.6 pleat=1.3 split=27 cloth=1 | collar layers=3 cloth=1 half=1.4 inner=#e8e6dc inner2=#3c5230 | edging half=.95 high=.14"
               " | sash from=62.5 to=67.5 cloth=2 tint=#2a2016 cord=1 cordtint=#c89a3a | robe open=24 hem=36 ease=.8 waist=.2 cuff=64 wide=1.7 bag=7 neck=84 fold=1.1 flare=.05 border=1.6"
               " | strap side=1 paint=metal face=carved tint=#ffffff half=1.5 top=6.4 hip=9 low=60 | sew what=disc at=33 both=1 y=86 size=3.4 tint=#f0c040 | sew what=disc at=36 both=1 y=72 size=3.4 tint=#f0c040 | sew what=disc at=-90 span=300 count=6 y=43 size=3.6 tint=#f0c040 skip=26 | sew what=disc arm=1 at=60 y=76 size=3 tint=#f0c040"
               " | crest breast=0 back=12 backy=79 | shoes grain=1.2 to=9.5 tint=#e4e0d2 soletint=#7a5a28 thong=#1c3c28",
    # Mitsue: red silk with rings of black thread, a black obi with gold cords; trousers and soft boots of one who climbs roofs
    "L_mitsue": "trousers grain=1.1 hem=24 full=1.3 gather=28 pleat=.4 cloth=2 tint=#241c26 | robe hem=43 ease=.4 flare=.05 fold=.8 cuff=64 wide=.8 bag=3 border=1.8 cuffband=2.4 | collar layers=3 cloth=0 half=1.5 inner=#16101a inner2=#e6ded6 | edging half=.26 off=-1.35 paint=raw face=cord tint=#e0b050"
                " | sash from=61 to=71 cloth=1 cord=1 cordtint=#d8b054 | bow style=2 cloth=1 | sew what=rings at=38 both=1 y=85 size=8 tint=#1a0a10 | sew what=rings arm=1 at=90 y=80 size=6.4 tint=#1a0a10 | sew what=rings arm=1 at=90 y=70.5 size=5 tint=#1a0a10 | sew what=rings at=0 count=7 y=50 size=8 tint=#1a0a10"
                " | " + wrapped("#1c1418", "#1c1418", "#120c0c", "#7a1018", to=28),
    # Rensei: pale blue over deep blue, a broad blue band at the neck, dark hakama
    "L_rensei": JUBAN % "#1a2848" + " | robe grain=1.1 cuffs=9 hem=63 ease=.3 sleeve=.1 cuff=62.5 wide=.6 bag=2 cloth=1 | robe hem=63 ease=1 sleeve=1.1 cuff=66 wide=1.9 bag=8 neck=81 cuffband=1.6 | trousers hem=6 full=2.5 pleat=1.4 split=26 cloth=2 tint=#1a2848 | collar layers=3 cloth=1 half=1.75 inner=#f0f0ec inner2=#c8d8e6"
                " | sash from=62 to=68 cloth=2 tint=#1c1c30 cord=1 cordtint=#dfe6ee | bow style=1 cloth=2 tint=#1c1c30 | sew what=scroll at=-90 span=360 count=1 y=40 size=1 | crest breast=5 back=12 | shoes grain=1.2 to=9.5 tint=#f0eee6 soletint=#8a6a34 thong=#28487a",
    # Sayo: russet cloth with leaves, a green obi with a light bow, pack ropes over both shoulders
    "L_sayo": "trousers hem=25 full=1.8 gather=28 pleat=.6 cloth=2 tint=#4a2416 | robe hem=30 ease=.5 flare=.06 fold=1 cuff=64 wide=1.6 bag=7 border=2.6 cuffband=2 | collar layers=3 cloth=1 half=1.6 inner=#ece4d2 inner2=#c8b89a"
              " | sash from=61.5 to=70 cloth=2 tint=#2e4628 cord=1 cordtint=#a8c85c | bow style=3 cloth=2 tint=#8fb83e ends=9 | rope side=0 z=6.6 front=73 back=71 half=.62 tint=#d8bc8a tassels=1 drop=2.4 size=.8"
              " | crest breast=0 back=11 backy=80 | " + wrapped("#b89a6a", "#c8b48c", "#8a6a30", "#5a3418", to=28.5),
    # Shizue: golden silk under black lacquer strewn with golden plum blossom
    "L_shizue": "robe grain=1.1 hem=63 ease=.45 cuff=63 wide=1.7 bag=6 neck=83 | trousers grain=1.1 hem=27.5 full=2 gather=31 pleat=.7 cloth=1 | collar layers=3 to=74 half=1.6 inner=#1c2444 inner2=#ece8dc | " + wrapped("#3a2a1c", "#e4dcc8", to=30) +
                " | suneate style=2 face=plate rim=.3 | do rows=4 face=plate breast=74.5 breastface=plate border=1.8 bordface=plate bordpaint=lacquer rim=.45 lace=.2 strappaint=lacquer | kusazuri panels=7 rows=4 to=40 face=plate lace=.3 rim=.36"
                " | sash from=61 to=65.5 cloth=2 tint=#a01c18 cord=1 cordtint=#e8b838 | bow style=3 cloth=2 tint=#a01c18 ends=11 | sode rows=3 half=5 to=79 face=plate first=plate curve=.08 rim=.45"
                " | sew plates=1 what=flower at=0 y=80 size=4.8 paint=metal | sew plates=1 what=flower at=30 both=1 y=77.5 size=3 paint=metal | sew plates=1 what=flower at=17 both=1 y=74.5 size=2.6 paint=metal | sew plates=1 what=flower at=62 both=1 y=74 size=3.2 paint=metal | sew plates=1 what=flower at=0 y=70.5 size=3.4 paint=metal | sew plates=1 what=flower at=38 both=1 y=70 size=2.8 paint=metal"
                " | crest breast=0 back=9 backy=79.5",
    # Tamotsu: a purple riding coat edged with gold, a great white fur collar, straps of the quiver, high boots
    "L_tamotsu": "trousers hem=20 full=2.3 gather=25 pleat=.9 cloth=2 tint=#3c2a5a | robe grain=1.35 hem=46 ease=.4 flare=.04 fold=.8 cuff=64 wide=.6 cloth=1 | collar layers=2 cloth=1 half=1.5 inner=#e8dcc0 | sash from=61.5 to=67 cloth=2 tint=#5a3018 cord=1 cordtint=#c89a3a"
                 " | robe open=26 hem=33 ease=.8 waist=.35 cuff=64.5 wide=1.2 bag=2 neck=84 fold=1.1 flare=.07 border=2.4 cuffband=2.6 | strap side=1 half=1.05 top=6.6 hip=9 low=60 tint=#5a2c14 buckle=1 | strap side=-1 half=.7 top=6.8 hip=9.4 low=62 tint=#4a2410 buckle=1"
                 " | sew what=scroll at=180 span=216 count=8 y=40 size=4 tint=#f0c040 | sew what=line at=180 span=250 y=36.4 size=.5 tint=#f0c040 | fur at=collar half=2.3 long=2.8 count=1900 open=36 tint=#f4eee0 deep=#b8a88c | crest breast=0 back=12 backy=76 | " + boots("#4a2818", "#8a5a30"),
    # Yosai: deep blue, ribbed dark collar, bare breast with its pictures, a dragon in light thread on the back and down the front
    "L_yosai": JUBAN.replace("cloth=2 tint=%s", "cloth=1") + " | trousers hem=10 full=2 pleat=1 split=28 cloth=1 | robe hem=34 ease=.6 flare=.05 fold=1.1 cuff=68 wide=1.7 bag=5 neck=68.5 neckwide=6 border=2.6 cuffband=2.4 | collar layers=2 cloth=1 half=2.1 inner=#122038 to=63"
               " | sash from=60.5 to=66 cloth=2 tint=#d8c8a0 cord=1 cordtint=#1c5a9a | bow style=1 cloth=2 tint=#d8c8a0 | sew what=dragon at=177 y=79 size=20.5 tint=#cfe6f4 tint2=#7fb8dc | sew what=dragon at=-28 y=48 size=20 tint=#cfe6f4 tint2=#7fb8dc"
               " | sew what=fret arm=1 at=90 y=72 size=2.6 tint=#cfe6f4 | sew what=fret arm=1 at=40 y=72 size=2.6 tint=#cfe6f4 | sew what=fret arm=1 at=140 y=72 size=2.6 tint=#cfe6f4 | cover grain=1.4 from=8.6 to=22 bind=3 ease=.3 tint=#d8c8a0 | shoes grain=1.2 to=9.5 tint=#c8b48c soletint=#7a5a28 thong=#1c3c6a",
    # the grandmother: soft plum and grey, a quilted waistcoat, an apron
    "L_grandmother": JUBAN % "#d8d0c4" + " upper=17" + " | robe hem=9 ease=.5 flare=.035 fold=.9 cuff=66 wide=1.2 bag=4 border=3 | collar layers=3 half=1.3 inner=#e6e0d2 inner2=#a89a8c | sash from=62 to=68.5 cloth=1 | apron half=6.6 hem=24 cloth=2 tint=#c8bca4"
                     " | robe vest=1 open=22 hem=50 ease=1.1 waist=.1 neck=84 cloth=1 border=1.6 | bow style=1 | shoes grain=1.2 to=9.5 tint=#e8e2d4 soletint=#8a6a34 thong=#6a3a4a",
    # the blessing dance: white silk, crimson hakama, red and gold cords
    "L_miko": JUBAN.replace("cloth=2 tint=%s", "cloth=1") + " | robe hem=63 ease=.5 cuff=61.5 wide=1.9 bag=12 cuffband=1.6 | trousers hem=5.5 full=2.8 pleat=1.7 split=25 cloth=1 | collar layers=4 cloth=0 half=1.4 inner=#c01c20 inner2=#f4f0e8 inner3=#c01c20 | edging half=.2 off=-1.2 paint=raw face=cord tint=#c01c20"
              " | sash from=62.5 to=69.5 cloth=1 cord=1 cordtint=#e8b84a | bow style=3 cloth=2 tint=#c01c20 ends=16 | rope side=0 z=5.8 front=75 back=75 half=.3 tint=#c01c20 tassels=2 drop=4 size=.8 | sew what=flower arm=1 at=90 count=1 y=68 size=3.4 tint=#d8a838 tint2=#c01c20 | sew what=disc at=0 y=73 size=2.6 paint=metal"
              " | shoes grain=1.2 to=9.5 tint=#f4f0e8 soletint=#a8803c thong=#c01c20",
}
STYLES["L_rensei"] = STYLES["L_rensei"].replace(" | sew what=scroll at=-90 span=360 count=1 y=40 size=1", "")

# name: (style, (lacquer, second lacquer, lacing, metal), cloth, second cloth)
LOOKS = {
    "L_haruki": ("L_haruki", ("b04018", "7a2410", "f8c048", "f0b43a"), "t_haruki_1", "t_haruki_2"),
    "L_natsuko": ("L_natsuko", ("7c8696", "4a5464", "d8dce4", "c4cad4"), "t_natsuko_1", "t_natsuko_2"),
    "L_gendo": ("L_gendo", ("1c5a3c", "6a7a3a", "e8dca0", "ecc04a"), "t_gendo_1", "t_gendo_2"),
    "L_mitsue": ("L_mitsue", ("b01626", "2a1a22", "2c1a24", "e0b050"), "t_mitsue_1", "t_mitsue_2"),
    "L_mitsue_r": ("L_mitsue", ("b01626", "2a1a22", "2c1a24", "e8d0a0"), "t_mitsue_3", "t_mitsue_4"),
    "L_rensei": ("L_rensei", ("4a90dc", "eef4fa", "f4f8ff", "dfe6ee"), "t_rensei_1", "t_rensei_2"),
    "L_sayo": ("L_sayo", ("8a4a28", "3c5a30", "d8bc8a", "d8a850"), "t_sayo_1", "t_sayo_2"),
    "L_shizue": ("L_shizue", ("2c2a34", "4a3a28", "f0b83a", "f4c850"), "t_shizue_1", "t_shizue_2"),
    "L_tamotsu": ("L_tamotsu", ("5a2c8a", "4a2a18", "e8dcf8", "ecc05a"), "t_tamotsu_1", "t_tamotsu_2"),
    "L_yosai": ("L_yosai", ("1c5a9a", "18304a", "cfe6f4", "d8c070"), "t_yosai_1", "t_yosai_2"),
    "L_grandmother": ("L_grandmother", ("7a7466", "6a5a44", "a8946a", "8c8478"), "t_granny_1", "t_granny_2"),
    "L_miko": ("L_miko", ("c01c20", "f4f0e8", "f4f0e8", "ecc05a"), "t_miko_1", "t_miko_2"),
}
# pattern, repeats, base, line, second, gold, silk, wear
CLOTHS = {
    "t_haruki_1": ("flame", 5, "e05a10", "ec7a20", "f09030", .0, 1, 0), "t_haruki_2": ("lattice", 8, "f0a428", "ffd468", "ffe49a", .6, 1, 0),
    "t_natsuko_1": ("wave", 8, "1c5a96", "3478b8", "3478b8", .0, 1, 0), "t_natsuko_2": ("stripe", 12, "1c2c50", "2a4478", "2a4478", .0, 1, 0),
    "t_gendo_1": ("cloud", 5, "125238", "1c6a4a", "1c6a4a", .0, 1, 0), "t_gendo_2": ("hemp", 26, "6e7e3a", "82924a", "82924a", .0, 1, 0),
    "t_mitsue_1": ("leaf", 5, "c81424", "d42a34", "d42a34", .0, 1, 0), "t_mitsue_2": ("lattice", 8, "1c161e", "c8a04a", "c8a04a", .8, 1, 0),
    "t_mitsue_3": ("leaf", 5, "7c0e20", "9a1c2c", "9a1c2c", .0, 1, 0), "t_mitsue_4": ("scale", 12, "241c28", "5a4a5c", "5a4a5c", .3, 1, 0),
    "t_rensei_1": ("cloud", 5, "b4d8ee", "c8e6f6", "c8e6f6", .0, 1, 0), "t_rensei_2": ("wave", 9, "2468a4", "3a80bc", "3a80bc", .0, 1, 0),
    "t_sayo_1": ("leaf", 4, "b8622c", "d88a4c", "d88a4c", .0, 0, .05), "t_sayo_2": ("leaf", 6, "6a2c18", "8a4024", "8a4024", .0, 0, .05),
    "t_shizue_1": ("vine", 5, "eca414", "f8c040", "f8c040", .0, 1, 0), "t_shizue_2": ("stripe", 12, "6a3a14", "a8681c", "a8681c", .0, 1, 0),
    "t_tamotsu_1": ("linked", 6, "6a2ca4", "7c3cb8", "7c3cb8", .0, 1, 0), "t_tamotsu_2": ("hemp", 24, "b8ac94", "c8bea8", "c8bea8", .0, 0, .05),
    "t_yosai_1": ("scale", 14, "1460a8", "1c6cb6", "1c6cb6", .0, 1, 0), "t_yosai_2": ("stripe", 16, "142c4c", "1e4470", "1e4470", .0, 1, 0),
    "t_granny_1": ("arrow", 8, "8a5a74", "a07890", "a07890", .0, 0, .08), "t_granny_2": ("check", 14, "5a5068", "665c76", "665c76", .0, 0, .08),
    "t_miko_1": ("vine", 5, "f4f0e8", "e8e2d6", "e8e2d6", .0, 1, 0), "t_miko_2": ("stripe", 12, "c01a20", "d02c2c", "d02c2c", .0, 1, 0),
}
# Mitsue's disguises, Rensei's stage dress, Sayo's robe from the pilgrims, and the two who joined later
STYLES.update({
    # the Willow Teahouse: indigo strewn with willow leaves, a cream apron, red cords that hold the sleeves back
    "L_mt_maid": JUBAN % "#e8dcc4" + " upper=17 | robe hem=9 ease=.5 flare=.035 fold=.9 cuff=66 wide=1.5 bag=5 neck=83 border=3 cuffband=1.6 | collar layers=3 half=1.4 inner=#f2ede0 inner2=#9cbc58 | sash from=61.5 to=69.5 cloth=1 cord=1 cordtint=#c8283a"
                 " | apron half=7.2 hem=21 cloth=2 tint=#e8d6ae | sew what=line at=0 span=62 y=24.4 size=.5 tint=#5a8a3a | sew what=willow at=4 y=34 size=14 tint=#5a9a3a tint2=#4a6a2a | sew what=willow at=78 count=1 y=26 size=20 tint=#9ccc5c tint2=#d8b45c | sew what=willow at=-72 count=1 y=26 size=20 tint=#9ccc5c tint2=#d8b45c | sew what=willow at=140 both=1 y=27 size=20 tint=#9ccc5c tint2=#d8b45c | sew what=willow arm=1 at=80 y=75 size=11 tint=#9ccc5c tint2=#d8b45c | bow style=2 cloth=1"
                 " | rope side=0 z=6.2 front=72 back=73 half=.36 tint=#c8283a tassels=0 | crest breast=0 back=18 backy=78 | shoes grain=1.2 to=9.5 tint=#f0e8d6 soletint=#7a5226 thong=#b02434",
    # the Fox household: forest green over fox orange, foxfires round the hem, a great bow
    "L_mt_fox": JUBAN % "#e07a28" + " upper=17 | robe hem=8 ease=.6 flare=.05 fold=1.2 cuff=63.5 wide=2 bag=10 neck=83 border=4 cuffband=2.6 | collar layers=4 half=1.4 inner=#f4ecd8 inner2=#e06a1c inner3=#f4ecd8 | edging half=.24 off=-1.25 paint=raw face=cord tint=#ecbc4c"
                " | sash from=61 to=70 cloth=1 cord=1 cordtint=#f4dc90 | bow style=3 cloth=2 tint=#c8401c ends=15 | sew what=flames y=12.6 size=7 count=14 tint=#ffe08a tint2=#f08a28 | sew what=flames arm=1 y=66.5 size=4 count=7 tint=#ffe08a tint2=#f08a28"
                " | sew what=scroll at=30 both=1 y=80 size=4.4 tint=#ecbc4c | crest breast=0 back=20 backy=79 | shoes grain=1.2 to=9.5 tint=#f4ecd8 soletint=#7a2a18 thong=#c8401c",
    # the Iuchi camp: a leather harness in plum lacquer over a short violet coat, riding boots
    "L_mt_soldier": "trousers grain=1.1 hem=22 full=2 gather=27 pleat=.7 cloth=1 | robe grain=1.1 hem=42 ease=.4 flare=.05 fold=.8 cuff=63.5 wide=.9 bag=1 neck=83 border=2 cuffband=2 | collar layers=3 to=74 half=1.4 inner=#efe6d6 inner2=#c89a4a"
                    " | do rows=4 face=leather breast=76.5 breastface=plate border=2 bordface=plate bordpaint=metal stud=2 studr=.3 rim=.32 sugake=2.4 strapface=leather strappaint=raw straptint=#6a3418 | kusazuri panels=6 rows=3 to=46 face=leather sugake=2.4 rim=.3"
                    " | sash from=61 to=65.5 cloth=2 tint=#b01c30 cord=1 cordtint=#e0a860 | bow style=3 cloth=2 tint=#b01c30 ends=11 | kote style=3 | sode rows=4 half=4.7 to=75 face=leather first=plate sugake=2.4 curve=.08 rim=.32 | crest breast=0 back=15 backy=79.5 | " + boots("#4a2418", "#a8703c"),
    # the castle records: a wide-sleeved coat of ink blue, grey-blue hakama, vermilion cords
    "L_mt_clerk": JUBAN.replace("cloth=2 tint=%s", "cloth=1") + " | robe grain=1.1 cuffs=9 hem=63 ease=.3 sleeve=.1 cuff=63 wide=.6 bag=1 cloth=2 tint=#ece8dc | robe hem=63 ease=.9 sleeve=1.2 cuff=66 wide=2.3 bag=13 neck=83 cuffband=1.8 | trousers hem=6 full=2.6 pleat=1.6 split=26 cloth=1"
                  " | collar layers=4 cloth=0 half=1.35 inner=#f2eee2 inner2=#c83018 inner3=#f2eee2 | edging half=.22 off=-1.15 paint=raw face=cord tint=#d8dce8 | sash from=62 to=68.5 cloth=2 tint=#141c34 cord=1 cordtint=#d84020 | bow style=1 cloth=2 tint=#141c34"
                  " | rope side=0 z=5.6 front=76 back=77 half=.3 tint=#d84020 tassels=2 drop=5 size=.8 | crest breast=6 back=17 backy=78 | shoes grain=1.2 to=9.5 tint=#f0ece0 soletint=#4a3420 thong=#1c2c54",
    # the mountain pilgrim: ochre hemp, russet trousers bound below the knee, two vermilion bands with golden wheels, a hide to sit on
    "L_mt_pilgrim": "trousers hem=24 full=2.3 gather=28 pleat=.9 cloth=1 | robe hem=38 ease=.6 flare=.055 fold=1.1 cuff=64 wide=1.7 bag=7 neck=82 border=2.4 cuffband=2 | collar layers=3 cloth=1 half=1.5 inner=#f0e8d4 inner2=#d8b070 | band half=1.3 z=6 front=68 back=70 tint=#c23a18"
                    " | sew what=pompom at=33 both=1 y=80.5 size=3.2 tint=#fff6e0 tint2=#e8d8b0 | sew what=pompom at=35 both=1 y=74 size=3.2 tint=#fff6e0 tint2=#e8d8b0 | sew what=pompom at=148 both=1 y=78 size=3.2 tint=#fff6e0 tint2=#e8d8b0 | sash from=61 to=67 cloth=2 tint=#f0e4c8 cord=1 cordtint=#c23a18 | bow style=3 cloth=2 tint=#f0e4c8 ends=10"
                    " | apron back=1 half=6 hem=42 cloth=2 tint=#8a5a30 | crest breast=0 back=17 backy=79 | " + wrapped("#e8dcc0", "#e4d8bc", "#8a6428", "#8a2a18", to=28.5),
    # the guard of the Empress of Nothing: a stage dress of blue and white checks, stiff wings, cranes' feathers in silver and gold
    "L_kabuki": JUBAN.replace("cloth=2 tint=%s", "cloth=1") + " | robe hem=63 ease=.7 cuff=63 wide=2.4 bag=13 neck=82 cuffband=3 | trousers hem=5.5 full=3 pleat=1.8 split=25 cloth=1 | collar layers=4 cloth=1 half=1.5 inner=#f4f2ec inner2=#c8202c inner3=#f4f2ec | edging half=.26 off=-1.3 paint=raw face=cord tint=#ecc460"
                " | wings cloth=1 | sash from=62 to=69 cloth=2 tint=#d8a83c cord=1 cordtint=#c8202c | bow style=1 cloth=2 tint=#d8a83c | sew what=crane at=38 y=36 size=22 tint=#f6f8fc tint2=#ecc460 | sew what=crane at=-52 y=22 size=19 tint=#f6f8fc tint2=#ecc460 | sew what=crane at=128 y=26 size=20 tint=#f6f8fc tint2=#ecc460 | sew what=crane at=-142 y=38 size=21 tint=#f6f8fc tint2=#ecc460"
                " | crest breast=4.6 back=12 | shoes grain=1.2 to=9.5 tint=#f4f2ec soletint=#4a3018 thong=#1c4a94",
    # sewn by the pilgrims at the feast: leaf green, hems of deep green with leaves, an apron with a herb on it, a coral sash
    "L_herbalist": "trousers hem=24.5 full=1.9 gather=28 pleat=.7 cloth=2 tint=#b08a58 | robe hem=26 ease=.5 flare=.06 fold=1.1 cuff=68 wide=1.7 bag=5 neck=82 border=4.5 cuffband=2.6 | collar layers=3 cloth=1 half=1.6 inner=#f4eeda inner2=#e8705a | edging half=.2 off=-1.4 paint=raw face=cord tint=#f0d890"
                   " | sash from=61.5 to=69 cloth=2 tint=#d8503c cord=1 cordtint=#f4e0a8 | apron half=5.6 hem=35 cloth=2 tint=#f0e4c4 | sew what=scroll at=0 span=30 count=2 y=43 size=5 tint=#4a8a30 | sew what=flower at=0 y=50 size=5.4 tint=#d8503c tint2=#f4d060 | sew what=line at=0 span=46 y=38 size=.45 tint=#4a8a30"
                   " | bow style=2 cloth=2 tint=#d8503c | strap side=1 half=.8 top=6.4 hip=9 low=62 tint=#8a5028 buckle=1 | crest breast=0 back=10 backy=80 | cover arms=1 from=62.6 to=72 bind=2.6 ease=.3 tint=#e4d4ac | " + wrapped("#d8c498", "#e4d4ac", "#8a6428", "#b04030", to=28.5),
    # Ashimita: a warrior monk of the Phoenix. Midnight silk with flame-coloured edges, two flame bands with golden plum blossom, a golden seal at the belt
    "L_ashimita": JUBAN.replace("cloth=2 tint=%s", "cloth=1") + " | robe grain=1.1 cuffs=9 hem=63 ease=.3 sleeve=.1 cuff=63 wide=.6 bag=1 cloth=2 tint=#d8d4c8 | robe hem=63 ease=.9 sleeve=1.1 cuff=65.5 wide=2 bag=9 neck=81 cuffband=1.8 | trousers hem=6 full=2.7 pleat=1.5 split=26 cloth=1"
                  " | collar layers=4 cloth=0 half=1.5 inner=#e8641c inner2=#e8e2d2 inner3=#8a8478 | edging half=.24 off=-1.3 paint=raw face=cord tint=#f07a24 | sash from=61.5 to=68 cloth=2 tint=#a82c10 cord=1 cordtint=#f0b840"
                  " | band half=2 z=7 end=7.8 front=69 back=72 tint=#d04a10 | sew what=flower at=38 both=1 y=80 size=3.8 paint=metal | sew what=flower at=40 both=1 y=73.5 size=3.4 paint=metal"
                  " | sew what=disc at=0 y=65 size=6 paint=metal | sew what=flames y=9.5 size=9 count=14 tint=#ffd060 tint2=#f0801c | crest breast=0 back=12 | shoes grain=1.2 to=9.5 tint=#e8e2d2 soletint=#7a5226 thong=#a82c10",
    # Ryuko: plain deep violet over white, as painted; made for the saddle, gold hoofprints round the hem
    "L_ryuko": "trousers hem=21 full=2.3 gather=26 pleat=.9 cloth=1 | robe hem=36 ease=.9 flare=.085 fold=1.1 cuff=63.5 wide=1.6 bag=6 neck=82 border=2 cuffband=1.6 | collar layers=3 cloth=0 half=1.7 inner=#f6f2ea inner2=#e4dcec | sash from=61.5 to=68.5 cloth=2 tint=#f2ecdf cord=1 cordtint=#d8a848 | bow style=1 cloth=2 tint=#f2ecdf"
               " | sew what=horseshoe at=0 count=11 y=42.6 size=5 tint=#ecc460 tint2=#fff0c0 | sew what=line at=0 y=38.6 size=.4 tint=#ecc460 | cover arms=1 from=62.6 to=71 bind=2.6 ease=.3 tint=#f2ecdf | crest breast=0 back=12 backy=80 | " + boots("#5a3018", "#c8a070"),
    # a ship's master's oilskin, over whatever is worn: amber cloth stiff with oil, a short cape over a long one, a rope to tie it
    "L_oilskin": "robe grain=1.6 hem=20 ease=.8 cuff=63 wide=1.6 bag=5 | trousers grain=1.6 hem=8 full=2 split=26 | collar layers=3 | do rows=4 face=plate | sash from=61.5 to=69 | bow style=2 | sode rows=5 half=5 to=72 | bare"
                 " | cape hem=25 side=60 turn=100 ease=.7 flare=.06 fold=1.1 border=2.2 lining=#1c4a5c | cape trim=77 hem=67 side=72 turn=130 ease=1.2 flare=.10 fold=1 border=1.8 lining=#1c4a5c neck=5.4 roll=1.5 rolltint=#6a3a14 tie=1 tietint=#e0c890 | crest breast=0 back=11 backy=78",
})
LOOKS.update({
    "L_mt_maid": ("L_mt_maid", ("4a7aa8", "2a4a34", "f0e4c8", "e0b858"), "t_maid_1", "t_maid_2"), "L_mt_maid_r": ("L_mt_maid", ("4a7aa8", "2a4a34", "f0e4c8", "f0c860"), "t_maid_3", "t_maid_4"),
    "L_mt_fox": ("L_mt_fox", ("c8501c", "1c4a30", "f4ecd8", "ecbc4c"), "t_fox_1", "t_fox_2"), "L_mt_fox_r": ("L_mt_fox", ("c8501c", "1c4a30", "f4ecd8", "f4d070"), "t_fox_3", "t_fox_4"),
    "L_mt_soldier": ("L_mt_soldier", ("6a1c4a", "3a1c34", "e8c8a0", "d8925a"), "t_camp_1", "t_camp_2"), "L_mt_soldier_r": ("L_mt_soldier", ("8a1a3c", "4a1428", "f4dca0", "f0b45a"), "t_camp_3", "t_camp_4"),
    "L_mt_clerk": ("L_mt_clerk", ("1c2c54", "7a86a8", "f0ece0", "c8ccd8"), "t_clerk_1", "t_clerk_2"), "L_mt_clerk_r": ("L_mt_clerk", ("1c2c54", "7a86a8", "f0ece0", "e4c878"), "t_clerk_3", "t_clerk_4"),
    "L_mt_pilgrim": ("L_mt_pilgrim", ("a85a24", "6a3418", "f0e4c8", "ecb848"), "t_pilgrim_1", "t_pilgrim_2"), "L_mt_pilgrim_r": ("L_mt_pilgrim", ("a85a24", "6a3418", "f0e4c8", "f8d060"), "t_pilgrim_3", "t_pilgrim_4"),
    "L_kabuki": ("L_kabuki", ("1c4a94", "eef4fa", "f4f8ff", "ecc460"), "t_kabuki_1", "t_kabuki_2"), "L_herbalist": ("L_herbalist", ("5a9a38", "2a6a34", "f0e4c4", "e8b850"), "t_herb_1", "t_herb_2"),
    "L_ashimita": ("L_ashimita", ("c8420c", "1c2234", "f0a050", "f4c040"), "t_ashimita_1", "t_ashimita_2"), "L_oilskin": ("L_oilskin", ("8a5a20", "1c4a5c", "e8d8a8", "d8a850"), "t_oil_1", "t_oil_2"), "L_ryuko": ("L_ryuko", ("6a34a0", "4a2a18", "f0e8f8", "ecc460"), "t_ryuko_1", "t_ryuko_2"),
})
CLOTHS.update({
    "t_maid_1": ("dot", 14, "1c4478", "3a6aa4", "3a6aa4", .0, 1, 0), "t_maid_2": ("stripe", 14, "8a1c34", "b03a4c", "b03a4c", .0, 1, 0), "t_maid_3": ("cloud", 6, "123458", "2a5484", "2a5484", .0, 1, 0), "t_maid_4": ("lattice", 8, "7a1430", "d8a850", "d8a850", .6, 1, 0),
    "t_fox_1": ("leaf", 5, "14603c", "2a8050", "2a8050", .0, 1, 0), "t_fox_2": ("scale", 10, "d86418", "f09a3c", "f09a3c", .2, 1, 0), "t_fox_3": ("flame", 5, "0e4a34", "1c6a48", "d8a040", .3, 1, 0), "t_fox_4": ("vine", 6, "b83c14", "f0b448", "f0b448", .6, 1, 0),
    "t_camp_1": ("linked", 6, "5c2478", "743492", "743492", .0, 0, .05), "t_camp_2": ("stripe", 14, "3c2844", "523a5c", "523a5c", .0, 0, .05), "t_camp_3": ("linked", 6, "7a1a4c", "982c62", "982c62", .0, 1, 0), "t_camp_4": ("stripe", 14, "3a1c30", "583048", "583048", .0, 1, 0),
    "t_clerk_1": ("cloud", 5, "1c3a78", "2c509a", "2c509a", .0, 1, 0), "t_clerk_2": ("stripe", 16, "4c5e98", "6474ac", "6474ac", .0, 1, 0), "t_clerk_3": ("linked", 6, "20285c", "b8a060", "b8a060", .5, 1, 0), "t_clerk_4": ("stripe", 16, "66508c", "7c66a2", "7c66a2", .0, 1, 0),
    "t_pilgrim_1": ("hemp", 24, "d89a34", "e8b458", "e8b458", .0, 0, .05), "t_pilgrim_2": ("check", 12, "8a3a18", "a04e26", "a04e26", .0, 0, .05), "t_pilgrim_3": ("shell", 9, "d8801c", "f0a83c", "f0a83c", .0, 1, 0), "t_pilgrim_4": ("scale", 12, "7a2412", "98381e", "98381e", .0, 1, 0),
    "t_kabuki_1": ("check", 7, "f0f0ea", "2458b0", "2458b0", .0, 1, 0), "t_kabuki_2": ("wave", 7, "1a3f8a", "2c5cb0", "d8b858", .2, 1, 0), "t_herb_1": ("leaf", 5, "6cac3c", "88c454", "88c454", .0, 0, 0), "t_herb_2": ("vine", 6, "246834", "a8d068", "a8d068", .0, 0, 0),
    "t_oil_1": ("dot", 9, "c07a1c", "d08c30", "d08c30", .0, 1, 0), "t_oil_2": ("wave", 8, "14506a", "2c7a94", "2c7a94", .0, 1, 0),
    "t_ashimita_1": ("flame", 5, "1c2844", "2a3a60", "2a3a60", .0, 1, 0), "t_ashimita_2": ("flame", 5, "b83a10", "d85a1c", "d85a1c", .0, 1, 0), "t_ryuko_1": ("cloud", 5, "5e2c9c", "7440b4", "7440b4", .0, 1, 0), "t_ryuko_2": ("stripe", 14, "cbbcd8", "ddd2e6", "ddd2e6", .0, 1, 0),
})
WEAR = {"trav_haruki_signature": "L_haruki", "L_natsuko": "L_natsuko", "trav_gendo_A100_4k": "L_gendo", "mitsue_shinobi": "L_mitsue", "mitsue_shinobi_r": "L_mitsue_r",
        "trav_rensei_A100_4k": "L_rensei", "trav_sayo_signature": "L_sayo", "trav_shizue_signature": "L_shizue", "L_shizue": "L_shizue", "trav_tamotsu_signature": "L_tamotsu", "side_yosai_A111_4k": "L_yosai",
        "A100_grandmother": "L_grandmother", "L_grandmother": "L_grandmother", "trav_natsuko_miko": "L_miko",
        **{f"mitsue_{c}{r}": f"L_mt_{c}{r}" for c in ("maid", "fox", "soldier", "clerk", "pilgrim") for r in ("", "_r")}, "trav_rensei_kabuki": "L_kabuki", "sayo_herbalist": "L_herbalist", "L_ashimita": "L_ashimita", "L_ryuko": "L_ryuko", "L_oilskin": "L_oilskin"}


def sewn():
    w = {}
    for old, n in WEAR.items():                                             # one look, whatever the clan: it is this person's own
        style, _, a, b = LOOKS[n]
        w[old] = {"ronin": {"m": [[n, a, b, style]], "f": [[n, a, b, style]]}}
    return w


OWN = {"trav_natsuko": "L_natsuko", "trav_shizue": "L_shizue"}


def records(index):
    """Natsuko and Shizue stood in the armour anybody can buy; now each has an own record (the engine takes a record only when a model of the name in "mesh" exists, so it names the new one)"""
    for who, old in (("trav_natsuko", "A173"), ("trav_shizue", "A101")):
        index["defaults"][who].update(mesh=OWN[who], palette=old)
        index["repaired"].pop(who + "_signature", None)
        index["repaired"].pop(who + "_signature_decal", None)
    index["items"]["A125"] = {"mesh": "L_oilskin", "decal": "A125"}                             # a cape is one model for everybody: its own cloth, the wearer's crest
    index["defaults"]["side_ashimita"].update(mesh="L_ashimita", starterItem="A101")          # and so with these two
    index["defaults"]["side_ryuko"].update(mesh="L_ryuko", starterItem="A155")
    index["defaults"]["side_grandmother"].update(mesh="L_grandmother", starterItem="A100")    # A100 on her is her own dress, not anybody's


def register(armoury):
    armoury.STYLES.update(STYLES)
    armoury.LOOKS.update({n: (style, colours, (a, b)) for n, (style, colours, a, b) in LOOKS.items()})
