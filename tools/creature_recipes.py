"""What every creature is made of (tools/creature_forge.py paints from this).

mats: "matter colours [size= tint=#rrggbb:amount lift= gloss= metal= moss= glow= h= bias= sat= tuft= x<1 y>2 bone=name,name at=place:size only=1]".
A colour is #rrggbb or a place in the old model's picture: @310,1250 = a point of the labelling sheets (1920 pixels, 8 creatures to a sheet, bodies above
960, faces below; only the place inside the creature's own 480 pixel field counts), or @35:310,250 = seen from 35 degrees, thousandths of the picture
(f after the angle: the face alone). Every point of the skin takes the matter whose colour is nearest; at=place:size pulls everything round a place to
the matter whatever its colour, only=1 keeps the matter to such places.
eyes: "place radius #colour [glow] [slit 0/1, -1 a blank glowing eye] [lids: 1 round, .5 narrow]". glows: "place radius #colour strength". Sizes in pixels of the 480 pixel field.
mid: brightness of the middle tone (0-1), sat, contrast, relief; flow: (x, y, z, how much the hair hangs) the hair runs away from that point.
A recipe may be a string: the same body as that other creature, or a pair (other, changes).
"""


def but(other, **changes):
    return dict(RECIPES[other], **changes)


RECIPES = {
    # the most met
    "EP440": dict(mats=["fur @35:620,300,@35:720,280,@35:830,300,@35:420,330 size=1.2 tint=#5f8cc4:.42", "chitin @35:585,855 bias=-1"], eyes=["@110,1222 12 #ffb52a .9"], mid=.68, contrast=1.25, sat=1.3),
    "EP110": dict(mats=["wart @528,211,@552,307,@619,456 tint=#7fae22:.3", "leather @576,144,@667,202,@509,269", "cloth @754,379,@614,278 tint=#e02a22:.2",
                        "metal @912,360 at=@890,385:45 at=@850,358:35 at=@935,412:35", "hair @749,62,@782,29", "bone @672,1290 only=1 at=@665,1303:16 at=@797,1290:14"],
                  eyes=["@680,1243 9 #ffd23a .8", "@757,1243 9 #ffd23a .8"], mid=.60),
    "EP111": dict(mats=["fur @1195,290,@1180,1250,@1080,1300 size=.7", "skin @1065,250,@1350,240 tint=#d08a50:.3 lift=.03", "skin @1020,1180 tint=#e0504a:.35"],
                  eyes=["@1187,1290 8 #ff3b1e .9 0 1", "@1248,1264 7 #ff3b1e .9 0 1"], mid=.60),
    "EP438": dict(mats=["flame @1800,200,@1620,330 tint=#2aa4ff:1", "spirit @1750,320 tint=#d8f4ff:.4 glow=.8"], mid=.70, glow=110),
    "EP104": dict(mats=["chitin @215,675,@390,740 tint=#2560e8:.35", "chitin @125,810,@30,770,@60,700 tint=#ff9a40:.3"], eyes=["@240,1685 14 #140c08 0 0 1", "@327,1675 14 #140c08 0 0 1"], mid=.64),
    "EP443": dict(mats=["paper @660,590,@700,830 lift=.03", "paper @770,575 tint=#8a60ff:.4", "paper @705,615 tint=#1c1450:.5"], eyes=["@690,1664 15 #9a5cff 1 0 .5", "@762,1680 15 #9a5cff 1 0 .5"], mid=.78),
    "EP112": dict(mats=["hair @1190,540,@1010,1600 tint=#1a2650:.4", "silk @1180,650,@1190,800 tint=#c0d8ff:.25 lift=.03 glow=.05", "skin @1215,1760,@1240,670 tint=#c8dcff:.3 calm=1"],
                  eyes=["@1162,1775 10 #9fdcff 1 -1 .6", "@1254,1720 10 #9fdcff 1 -1 .6"], mid=.60),
    "EP437": dict(mats=["feather @1650,660,@1600,680,@1850,640 tint=#2a3cb0:.2", "chitin @1740,1800,@1765,700 tint=#23263c:.8 gloss=.28 lift=-.28 at=@1765,700:12", "feather @20f:470,190 only=1 size=.6 tint=#2a3cb0:.5 lift=-.26 at=@20f:470,150:26 at=@20f:440,60:26 at=@20f:600,330:22", "scale @1700,790 only=1 size=.6 at=@1700,790:14 at=@1755,785:16"],
                  eyes=["@1608,1642 11 #ffb020 .8 0 1"], mid=.50),
    "EP168": dict(mats=["flame @180,180,@250,200,@330,260", "stone @265,1340 tint=#4a1006:.5 glow=.1"], eyes=["@240,1318 10 #fff3b0 1 -1 .45", "@318,1318 9 #fff3b0 1 -1 .45"], mid=.62, glow=110),
    "EP160": dict(mats=["hair @715,90,@640,1180", "skin @735,240,@760,1200,@555,1300 tint=#8fc06a:.28", "cloth @700,290,@660,310 tint=#6a5a90:.2", "leather @690,60"],
                  eyes=["@757,1250 13 #ffd84a 1 0 .5", "@834,1272 12 #ffd84a 1 0 .5"], mid=.62),
    "EP449": dict(mats=["slime @1180,130,@1200,260,@1290,310 tint=#d02aa0:.25", "flame @1235,240,@1330,1340,@1205,1195"], eyes=["@1205,1195 24 #ffe08a 1 0 .75", "@1294,1193 13 #ffe08a 1 0 .75"], mid=.60),
    "EP106": dict(mats=["wart @1700,60,@1560,200,@1480,1160 tint=#5fb82a:.3 size=.9", "skin @1680,250 tint=#a8f02a:.3", "cloth @1600,290,@1730,370 tint=#ff5a2a:.25", "skin @1590,130 tint=#ff7a6a:.2",
                        "hair @1700,100,@1655,1190", "bone @1715,160,@1660,1245,@1797,1230,@1560,455", "metal @1850,345 at=@1855,345:22"], eyes=["@1661,1200 9 #ffcf1e .8", "@1750,1201 9 #ffcf1e .8"], mid=.62),
    "EP103": dict(mats=["scale @220,790,@110,780,@300,870", "scale @190,720,@170,1870 size=1.8 tint=#ffd8a0:.2"], eyes=["@130,1630 19 #ff8a1a .8 1 1", "@374,1642 12 #ff8a1a .8 1 1"], mid=.62),
    "EP165": dict(mats=["chitin @700,730,@650,790,@740,680 tint=#ff8a10:.15", "skin @600,640,@870,640 tint=#ffc060:.3 gloss=.2 lift=.04", "fur @690,640 only=1 at=@690,655:34 size=.6"], mid=.62),
    "EP102": dict(mats=["chitin @1150,700,@1250,720 tint=#1f5cff:.3 gloss=.10", "chitin @1240,780,@1040,740 tint=#3a3a60:.2"], eyes=["@1075,1552 16 #ff7a1e .9 0 1", "@1287,1547 13 #ff7a1e .9 0 1"], mid=.50),
    "EP116": dict(mats=["hair @1760,590,@1530,680 tint=#7a2aa0:.25", "skin @1640,640,@1700,830,@1800,1700 tint=#4a4a80:.18 lift=.02", "bone @1560,875,@1705,920 only=1 at=@1565,880:14 at=@1705,925:18 at=@1815,912:18 at=@1683,865:14"],
                  eyes=["@1630,1682 15 #ff3a1a 1 0 .8"], mid=.54),
    "EP166": dict(mats=["fur @120,180,@260,180,@330,290 size=1.3 tint=#bcd8ff:.2 lift=.03", "leather @470,262 only=1 at=@472,262:9", "chitin @400,395,@340,420 y<7"], eyes=["@438,1188 10 #ffa030 .7"], mid=.80),
    "EP459": dict(mats=["hair @700,110,@560,1140", "slime @740,50,@740,1070 tint=#5fe0c8:.35 glow=.12", "skin @690,220,@650,200,@740,215 tint=#5ab83a:.25 gloss=.36", "bone @800,145,@790,1290 tint=#ffb83a:.25",
                        "bark @610,170,@590,230 moss=.7 at=@610,190:40"], eyes=["@716,1226 13 #ffcf30 .9", "@826,1206 11 #ffcf30 .9"], mid=.62),
    "EP163": dict(mats=["slime @1230,400,@1200,150 tint=#d01028:.25", "slime @1290,90,@1160,130 tint=#7a2050:.2", "skin @1380,130,@1340,1150 tint=#ff7a80:.2"], mid=.60),
    "EP117": dict(mats=["silk @1600,100,@1700,210,@1560,1300 tint=#ff1a2a:.25", "skin @1650,260,@1570,350,@1740,300 tint=#3fae30:.3", "bark @1690,410 at=@1690,415:40", "slime @1660,1190", "bone @1795,1170,@1750,1235"], mid=.60),
    "EP118": dict(mats=["skin @190,870,@110,650,@150,600 tint=#8a9a3a:.2 moss=.25", "skin @330,590,@225,1600", "hair @300,610,@330,670,@290,1800", "leather @180,570,@250,790 tint=#8a4a2a:.2"],
                  eyes=["@247,1691 9 #ffb52e .9", "@330,1689 9 #ffb52e .9"], mid=.60),
    "EP175": dict(mats=["scale @640,840,@800,830 tint=#6a2ad0:.6", "scale @700,700,@680,1700 size=2 tint=#b090ff:.45"], eyes=["@633,1577 13 #e070ff 1 1 .8", "@805,1556 12 #e070ff 1 1 .8"], mid=.54),
    "EP109": dict(mats=["fur @1140,660,@1050,740 size=.55 tint=#a030e8:.25 tuft=1.4", "chitin @1015,775,@1215,730,@1240,1800 tint=#c070ff:.2"], eyes=["@1275,1806 10 #ff2a5a .9 0 1", "@1322,1784 8 #ff2a5a .9 0 1", "@1343,1798 7 #ff2a5a .9 0 1"], mid=.60),
    "EP164": dict(mats=["scale @1600,840,@1760,830 tint=#f0a020:.15", "scale @1660,700,@1640,1700 size=2 tint=#ffe0a0:.2"], eyes=["@1593,1577 13 #ffd020 .9 1 .8", "@1765,1556 12 #ffd020 .9 1 .8"], mid=.60),
    "EP169": dict(mats=["wood @270,75,@150,1190 tint=#6a5a4a:.2", "cloth @190,220,@210,340", "skin @290,260,@200,420 tint=#b0a8e0:.2 lift=.03", "leather @140,150,@240,215 tint=#c0782a:.2"], mid=.62),
    "EP441": dict(mats=["skin @700,250,@800,210,@720,1130 gloss=.16 tint=#2a88a0:.3", "skin @680,310 tint=#ffe090:.25 gloss=.2", "skin @765,170 tint=#c05a90:.3", "slime @660,1400 tint=#ff5a6a:.3"], eyes=["@602,1280 13 #ffd030 .9 0 1", "@726,1286 13 #ffd030 .9 0 1"], mid=.62),
    "EP439": dict(mats=["fur @1150,180,@1230,120,@1160,330 size=.9 tint=#c06c20:.25", "skin @1265,380 at=@1265,380:20 only=1", "chitin @1180,430,@1395,430 y<9", "bone @1230,348 only=1 at=@1015,1192:14 at=@1130,1204:14"],
                  eyes=["@1040,1110 9 #ff6a1e .9", "@1146,1110 9 #ff6a1e .9"], mid=.60),
    "EP446": dict(mats=["cloth @1650,250,@1700,60 tint=#5a28d0:.35", "spirit @1560,310,@1745,90 tint=#a040ff:.4 glow=.45"], eyes=["@1672,1362 14 #e080ff 1 -1 .5", "@1755,1345 14 #e080ff 1 -1 .5"], mid=.52, glow=90),
    "EP208": dict(mats=["skin @150,640,@100,800,@250,940 tint=#ff2414:.2", "hair @240,540,@180,610", "cloth @230,800 tint=#e8a02a:.25", "bone @272,625,@268,715,@240,1695,@220,1800", "wood @390,845 at=@390,845:40", "leather @250,570"],
                  eyes=["@222,1783 28 #ffe070 .45 0 .95", "@354,1776 20 #ffe070 .45 0 .95"], mid=.62),
    "EP101": dict(mats=["fur @780,530,@650,1630 size=.6 tint=#a08870:.15", "skin @740,530,@600,800,@880,780,@890,1660,@590,1580 tint=#ff8a80:.2", "cloth @810,600,@700,650,@790,840 tint=#3458c0:.25",
                        "leather @780,660,@740,770 tint=#a84a20:.2", "cloth @700,690"], eyes=["@20f:469,484 13 #1a0c08 .1 0 1", "@70f:408,466 13 #1a0c08 .1 0 1"], mid=.62),
    "EP2635": dict(mats=["chitin @1130,680,@1330,700,@1250,800 tint=#5a20c0:.3", "spirit @1250,645,@1300,768 tint=#d040ff:.4 glow=.9"], glows=["@1155,1775 12 #e060ff 1"], mid=.50, glow=110),
    "EP2634": dict(mats=["fur @1590,580,@1580,640,@1500,1720 tint=#e83a14:.2", "lacquer @1650,650,@1600,770", "cloth @1660,720 tint=#e02418:.2", "leather @1630,570,@1690,1600", "bone @1612,530,@1675,530,@1560,1530",
                         "metal @1800,850 at=@1770,820:30 at=@1810,860:30 at=@1845,885:25"], eyes=["@1600,1722 11 #ffb020 1 0 .5", "@1700,1718 11 #ffb020 1 0 .5"], mid=.60),
    "EP171": dict(mats=["feather @1650,660,@1600,680,@1850,640 tint=#8fa4d0:.55 lift=.24", "bone @1740,1800 only=1 at=@1765,700:12", "scale @1700,790 only=1 size=.6 tint=#ff6a5a:.6 lift=.2 at=@1700,790:14 at=@1755,785:16"], eyes=["@1608,1642 11 #ff7a20 .4 0 1"], mid=.66),
    "EP162": dict(mats=["silk @740,100,@700,250,@730,400 tint=#6a30ff:.3", "skin @660,270,@810,260 tint=#3a2a90:.3", "spirit @770,1200 glow=.2"], eyes=["@722,1284 16 #4a6cff 1 -1 .5", "@785,1268 15 #4a6cff 1 -1 .5"], mid=.52, glow=90),
    "EP134": dict(mats=["skin @1600,150,@1580,220 tint=#ff1a14:.25", "hair @1640,60,@1600,1100 tint=#30203a:.2", "lacquer @1630,320", "bone @1700,60,@1640,1170,@1800,1160,@1690,1312", "cloth @1700,250 tint=#ffc070:.15"],
                  eyes=["@1680,1262 9 #ffd030 1 0 .5", "@1752,1258 9 #ffd030 1 0 .5"], mid=.60),
    "EP108": dict(mats=["bark @230,800,@180,890,@130,1700 tint=#7a4a3a:.15", "flame @237,735,@265,1700 bias=-1.5"], eyes=["@267,1778 9 #ffc040 1", "@300,1752 8 #ffc040 1"], mid=.58, glow=100),
    "EP100": dict(mats=["wart @700,650,@640,850 size=.6 tint=#7ac82a:.3", "wood @740,590 tint=#ffc850:.2", "cloth @660,700 tint=#f04a20:.25", "cloth @660,880", "hair @760,525,@680,1720", "metal @810,795 at=@810,795:20", "skin @650,610 tint=#ff7a5a:.2",
                        "bone @735,665,@740,1792", "cloth @640,790"], eyes=["@738,1727 13 #ffe02a .9", "@836,1730 9 #ffe02a .9"], mid=.64),
    "EP436": dict(mats=["fur @1570,660,@1800,780 tint=#50688c:.25", "fur @1700,940,@1750,1800", "wart @1660,670 size=.5 tint=#8ac830:.3 at=@1665,640:14", "wood @1710,570 tint=#ffc850:.2", "leather @1640,720,@1680,710 tint=#c06a2a:.15",
                        "metal @1730,610 at=@1735,605:18"], eyes=["@1640,1684 11 #ffb020 1 0 .55", "@1778,1668 9 #ffb020 1 0 .55"], mid=.60),
    "EP161": dict(mats=["chitin @210,190 tint=#ff5010:.25", "chitin @110,210,@260,230", "chitin @330,180 tint=#ffa060:.2"], eyes=["@285,1291 10 #ff3020 .9 0 1", "@327,1283 9 #ff3020 .9 0 1"], mid=.58),
    "EP448": dict(mats=["stone @620,110,@800,110,@610,310 moss=.3 h=.7", "stone @620,430,@525,1230 moss=1", "cloth @650,215,@770,280 tint=#f02828:.3"], mid=.68),
    "EP2633": dict(mats=["hair @1180,90,@1230,1080 lift=.04 tint=#d8d0ff:.2", "skin @1130,260,@1230,1200,@1130,440 tint=#8a80e0:.22", "cloth @1130,180,@1160,360 tint=#4a2c70:.25", "cloth @1200,240 tint=#ff6420:.25", "bone @1230,85,@1212,1120",
                         "metal @1310,330 at=@1312,330:30"], eyes=["@1213,1238 10 #ffd030 1", "@1288,1229 9 #ffd030 1"], mid=.64),
    "EP107": dict(mats=["scale @1740,50,@1690,170,@1640,420,@1560,415 size=.7 tint=#10c090:.15", "scale @1720,330 size=1.6", "leather @1730,190,@1700,290 tint=#d02030:.2", "cloth @1720,120", "leather @1670,240", "metal @1830,80 at=@1830,75:20", "wood @1800,260"],
                  eyes=["@1588,1118 12 #ffd020 .9 1 .7", "@1768,1125 11 #ffd020 .9 1 .7"], mid=.64),
    "EP2624": dict(mats=["slime @820,680,@700,690 tint=#ff2a5a:.2 gloss=.16", "chitin @665,1690,@870,1660 only=1 at=@665,1680:22 at=@868,1670:22 at=@830,780:10 at=@905,780:12 at=@747,843:12 at=@893,835:12 at=@705,832:9"], mid=.62),
    "EP2621": dict(mats=["wart @1210,620,@1160,790,@1170,1820 size=.7 tint=#90b830:.25", "hair @1140,570,@1200,510", "cloth @1090,640,@1080,780 tint=#b0603a:.15", "cloth @1120,700", "leather @1110,880", "stone @1320,625 at=@1320,625:36", "bone @1140,1800"],
                   eyes=["@1171,1747 9 #ffcf20 .9", "@1243,1746 8 #ffcf20 .9"], mid=.64),
    "EP167": dict(mats=["feather @1600,680,@1810,650,@1690,570 tint=#2c2c80:.2 bone=wing1,wing-1,head", "cloth @1640,640,@1650,800 tint=#2c44c0:.3", "cloth @1720,740 tint=#ff5a20:.25", "fur @1680,610,@1735,640 size=.7", "chitin @1560,1800 only=1 at=@1560,1800:40", "scale @1640,920 only=1 size=.7 at=@1637,925:20 at=@1735,905:24"],
                  eyes=["@1686,1757 10 #ff6a1a 1"], mid=.58),
    "EP158": dict(mats=["feather @110,200,@380,120 tint=#30305a:.2 bone=wing1,wing-1", "cloth @230,120 tint=#4a4080:.25", "silk @310,220,@200,350 tint=#f03018:.25", "hair @262,120,@235,1310 lift=.05", "bone @245,80 at=@215,1262:20 only=1", "wood @430,130,@410,330 at=@430,100:40", "scale @200,440 only=1 size=.7 at=@200,445:20 at=@335,435:30", "leather @340,280"],
                  eyes=["@246,1222 9 #ffa020 1"], mid=.60),
    "EP141": dict(mats=["stone @680,120,@600,240,@700,370 tint=#ffa820:.2", "cloth @600,330,@880,270 tint=#a07050:.2", "stone @900,330", "skin @720,1250 tint=#ff7a6a:.3 only=1 at=@715,1240:70"], eyes=["@702,1205 8 #ffe060 1", "@748,1205 7 #ffe060 1"], mid=.62),
    "EP123": dict(mats=["skin @1160,90,@1080,1200 tint=#ffd090:.2 calm=1", "skin @1240,90,@1250,1250 tint=#4a60c0:.3 calm=.7", "lacquer @1170,180,@1200,300 tint=#d83a14:.2", "cloth @1230,270 tint=#e02a20:.2", "bone @1135,45,@1250,50,@1040,1080,@1360,1090", "cloth @1190,350"],
                  eyes=["@1364,1226 9 #ff3a1a 1", "@1054,1231 9 #ffd030 1"], mid=.62),
    "EP121": dict(mats=["wart @1600,120,@1560,260,@1670,350 tint=#5fae2a:.3", "hair @1730,90,@1640,1120", "cloth @1650,260 tint=#b0703a:.2"], eyes=["@1692,1224 10 #ffcf30 1", "@1768,1206 9 #ffcf30 1"], mid=.62),
    "EP120": dict(mats=["fur @300,580,@240,1650 size=.6", "skin @100,880,@275,565,@340,575,@80,1730 tint=#ff8a90:.2", "cloth @240,640,@240,780 tint=#d02a50:.25", "cloth @260,750", "cloth @330,780 tint=#ffb820:.3", "wood @395,650,@420,520", "wood @430,590 tint=#ff8a30:.2"], eyes=["@20f:219,915 11 #ffb030 .8 0 .8", "@20f:640,937 11 #ffb030 .8 0 .8"], mid=.64),
    "EP442": dict(mats=["slime @740,650,@620,800,@850,780 tint=#1c48c0:.42 gloss=.08"], eyes=["@655,1733 18 #d8f4ff 1 -1 .45", "@835,1732 18 #d8f4ff 1 -1 .45"], mid=.50, glow=90),
    "EP2631": dict(mats=["wart @1120,680,@1190,560 tint=#5fc08a:.22", "skin @1200,650 tint=#e0c890:.2", "cloth @1150,740 tint=#6a4a90:.2", "cloth @1220,725", "metal @1310,830 at=@1310,820:30"], eyes=["@1137,1653 13 #ffb020 .9 1 .7", "@1326,1646 12 #ffb020 .9 1 .7"], mid=.64),
    "EP2636": dict(mats=["lacquer @1560,590,@1590,760 tint=#e03a20:.25", "skin @1560,700,@1770,770 tint=#8a80a0:.25", "cloth @1640,640", "metal @1900,680 at=@1900,680:26 at=@1690,560:14", "wood @1830,720"], eyes=["@1640,1688 9 #ff8a20 1", "@1706,1690 9 #ff8a20 1"], mid=.60),
    "EP2610": dict(mats=["fur @300,180,@250,220,@200,340,@240,1230 size=.9 tuft=.7 tint=#ff8a10:.12"], eyes=["@20f:711,398 12 #ffd020 1 0 .6"], mid=.64),
    "EP2605": dict(mats=["fur @790,130,@750,300,@600,380,@700,1090 size=.8", "skin @660,1080 tint=#ff8a80:.2"], eyes=["@656,1187 17 #ffd020 .9 1 .75", "@781,1238 16 #ffd020 .9 1 .75"], mid=.78),
    "EP2627": dict(mats=["skin @1130,200,@1350,200 tint=#1f60ff:.3", "scale @1200,280,@1190,340 size=.7 tint=#3a70e0:.25", "chitin @1180,260,@1195,1250 tint=#a0c0f0:.2"], eyes=["@1311,1326 11 #7fe8ff 1 1 .7"], mid=.62),
    "EP2625": dict(mats=["skin @1640,170,@1560,270,@1690,250 tint=#5a70b0:.22", "bone @1610,90,@1760,390,@1560,440,@1560,1010", "skin @1710,1300"], eyes=["@20f:500,680 15 #ffe060 1 -1 .5", "@20f:797,664 13 #ffe060 1 -1 .5"], mid=.60),
    "EP2614": dict(mats=["scale @300,700,@200,790 tint=#7a20e0:.25 gloss=.18", "scale @190,820 tint=#e02040:.2", "slime @380,690,@200,1800 tint=#ff5a80:.3", "bone @150,1730"], eyes=["@132,1651 14 #ff4020 1 1 .7"], mid=.54),
    "EP2690": dict(mats=["chitin @640,660,@740,780 tint=#c01440:.25 gloss=.12", "chitin @760,680 tint=#ff9a20:.25", "spirit @775,748,@840,740 tint=#ff2418:.4 glow=.6"], mid=.58, glow=100),
    "EP2626": dict(mats=["wart @1100,640,@1080,850,@1190,650 size=.8 tint=#6fae30:.25", "hair @1220,570,@1150,1650", "cloth @1200,810", "wood @1060,840,@1310,740 tint=#b0783a:.2", "metal @1400,770 at=@1400,775:36", "cloth @1120,780"],
                   eyes=["@20f:508,695 9 #ffd020 1 0 .6", "@20f:625,703 9 #ffd020 1 0 .6"], mid=.62),
    "EP2617": dict(mats=["hair @1620,620,@1560,780 tint=#20306a:.35", "skin @1700,690,@1720,1680 tint=#e0d0ff:.22 lift=.03 calm=1"], eyes=["@1691,1694 13 #ff3048 1 0 .5", "@1776,1683 12 #ff3048 1 0 .5"], mid=.60),
    # the great ones
    "EP198": dict(mats=["scale @250,220,@320,160,@40,1330 size=1.2 tint=#5cae70:.4", "scale @200,360,@330,350 size=1 tint=#10a088:.35 moss=.1", "bone @210,100,@90,215,@130,1200 tint=#ffc850:.15"],
                  eyes=["@200,1224 6 #ff4010 1 0 .8", "@149,1277 6 #ff4010 1 0 .8", "@86,1333 6 #ff4010 1 0 .8", "@46,1391 6 #ff4010 1 0 .8", "@326,1243 6 #ff4010 1 0 .8", "@386,1262 6 #ff4010 1 0 .8", "@404,1303 5 #ff4010 1 0 .8", "@418,1351 5 #ff4010 1 0 .8"], mid=.68, size=3072),
    "EP196": dict(mats=["skin @590,180,@600,280,@590,400 tint=#a030c0:.25", "leather @620,110,@690,380 tint=#5a4a7a:.2", "bone @745,70,@805,60,@640,1060", "lacquer @640,290,@810,290", "bone @735,150"], eyes=["@702,1311 10 #ffcf20 1", "@792,1301 10 #ffcf20 1"], mid=.60),
    "EP194": dict(mats=["cloth @1200,300,@1150,430 tint=#7a1050:.35", "silk @1230,160,@1130,390 tint=#f02048:.3", "skin @1240,140 tint=#c080a0:.2", "metal @1220,60 tint=#ffb020:.35 at=@1220,60:50 only=1"], mid=.58, glow=100),
    "EP192": dict(mats=["silk @1690,280,@1600,200,@1700,440 tint=#2438b0:.35", "bone @1690,1050 tint=#ffd890:.25 at=@1692,1080:70 only=1"], eyes=["@1718,1086 16 #6ad0ff 1 -1 .8", "@1655,1108 13 #6ad0ff 1 -1 .8"], mid=.50, sat=1.15, glow=100),
    "EP188": dict(mats=["chitin @210,660,@90,780,@220,810 tint=#7a20e8:.3", "slime @300,750 tint=#ff2050:.3"], glows=["@286,1812 9 #ff3a8a 1", "@328,1810 9 #ff3a8a 1"], mid=.56),
    "EP186": dict(mats=["skin @640,690,@880,740,@680,850 tint=#6a58b8:.28", "cloth @620,600,@830,680,@640,860 tint=#d81838:.3", "hair @700,1640,@760,540", "bone @715,540,@850,550,@610,1700,@920,1640", "metal @780,530 tint=#ffc040:.3 at=@785,1650:42", "leather @700,730"], eyes=["@20f:633,727 9 #ff5a20 1 -1 .6", "@20f:711,727 8 #ff5a20 1 -1 .6"], mid=.60),
    "EP184": dict(mats=["scale @1210,550,@1130,640,@1080,840 tint=#10a8c0:.2", "scale @1310,870,@1240,620 size=1.8", "metal @1190,630,@1190,690,@1200,780 tint=#e88a30:.3", "cloth @1260,730 tint=#3060e0:.25", "metal @1415,620 at=@1415,615:30", "wood @1370,700"],
                  eyes=["@1176,1656 10 #ffd020 1 1 .7", "@1246,1660 10 #ffd020 1 1 .7"], mid=.62),
    "EP182": dict(mats=["fur @1650,700,@1770,560,@1820,600 size=.9 tuft=.7", "cloth @1670,600,@1770,780 tint=#e01428:.25"], eyes=["@20f:656,430 11 #ffe030 1 0 .6", "@20f:469,430 11 #ffe030 1 0 .6"], mid=.64),
    "EP154": dict(mats=["skin @150,230,@190,110,@60,1130,@180,410 tint=#f01c34:.3", "hair @230,60,@140,1080 tint=#2a2040:.25", "lacquer @330,1120 tint=#ff3020:.3 at=@205,1110:26 at=@320,1120:26 at=@370,1080:30 only=1", "cloth @130,170,@180,330 tint=#5a3a20:.1", "cloth @330,330 tint=#e02020:.25", "wood @200,260 tint=#d0803a:.2", "cloth @300,230"],
                  eyes=["@197,1180 9 #ffd030 1", "@240,1176 9 #ffd030 1"], mid=.62),
    "EP152": dict(mats=["stone @620,120,@600,250,@760,430 tint=#c8b090:.12", "metal @630,128 tint=#ff8a40:.2", "stone @735,270 tint=#20a080:.4"], eyes=["@662,1318 30 #ffb030 1 0 1", "@878,1326 30 #ffb030 1 0 1"], mid=.66, glow=90),
    "EP148": dict(mats=["lacquer @1200,110,@1130,150,@1200,300 tint=#d8142a:.25", "silk @1090,260,@1140,200 tint=#3448c0:.25", "bone @1250,180,@1170,1200 lift=.03 gloss=.3 calm=1", "hair @1140,1060"], eyes=["@1156,1138 14 #ff2a30 1 0 .4", "@1246,1136 13 #ff2a30 1 0 .4"], mid=.60),
    "EP146": dict(mats=["silk @1620,90,@1740,180 tint=#ff1060:.25", "skin @1720,280,@1640,350 tint=#3ab050:.3", "bark @1700,330,@1560,420", "skin @1510,190,@1860,250 tint=#7ab030:.3"], glows=["@1686,1082 24 #ffd040 1"], mid=.60),
    "EP140": dict(mats=["skin @190,590,@130,640 tint=#2434ff:.2", "skin @200,540,@290,640,@50,1580 tint=#d0e0ff:.15 gloss=.32", "cloth @230,740", "metal @110,730", "bone @370,530 only=1 at=@330,1740:14"], eyes=["@20f:469,641 10 #a0f0ff 1 -1 .6", "@20f:640,641 10 #a0f0ff 1 -1 .6"], mid=.66),
    "EP139": dict(mats=["hair @700,570,@660,1660 lift=.03", "lacquer @610,650,@580,720 tint=#6a6a90:.25", "skin @630,830,@620,930 tint=#4a4a80:.25", "cloth @735,780,@690,700 tint=#d0b080:.15", "flame @810,808"], eyes=["@20f:531,906 11 #ff6a20 1 -1 .6", "@20f:688,922 11 #ff6a20 1 -1 .6"], mid=.60),
    "EP136": dict(mats=["skin @1230,620,@1140,640,@1130,840 tint=#3040ff:.25", "scale @1280,700 size=1.6 tint=#7a80ff:.2 at=@1285,700:45", "hair @1190,550,@1060,1600 tint=#2a2a70:.25", "bone @1275,540,@1325,560,@1160,1600", "cloth @1270,770,@1210,640", "leather @1190,800"], eyes=["@0u:409,625 11 #ff5a40 1 0 .6", "@0u:555,625 11 #ff5a40 1 0 .6"], mid=.60),
    "EP132": dict(mats=["wood @1530,750,@1590,900,@1800,880 tint=#d8a050:.15", "wood @1600,590 moss=1", "paper @1725,640,@1595,750", "cloth @1730,730 tint=#ffd080:.15", "cloth @1580,680,@1680,1660 tint=#e02818:.3"], eyes=["@0u:469,789 5 #ffe080 1 0 .8", "@0u:539,789 5 #ffe080 1 0 .8"], mid=.66),
    "EP125": dict(mats=["bone @100,230,@240,75,@320,180", "flame @155,210,@220,170,@80,1370"], mid=.66, glow=110),
    "EP124": dict(mats=["skin @700,90,@550,200,@590,420 tint=#4a78d0:.28", "skin @735,125 tint=#ff8a90:.2", "leather @680,290", "bone @770,160,@680,1320,@857,1305"], eyes=["@661,1192 11 #ffcf30 1", "@795,1190 11 #ffcf30 1"], mid=.62),
    "EP119": dict(mats=["lacquer @1200,100,@1270,250 tint=#ff1020:.25", "bone @1175,60,@1305,45,@1135,1220,@1275,1210", "silk @1100,220,@1270,310 tint=#a828ff:.25"], eyes=["@1112,1213 17 #ffd010 1 1 .6", "@1282,1196 15 #ffd010 1 1 .6"], mid=.62, glow=80),
    # the others
    "EP2616": dict(mats=["bark @1650,150,@1570,420,@1680,270", "skin @1600,90,@1530,190,@1870,200 tint=#8ac820:.35 lift=.03", "bark @1580,250 moss=.8"], mid=.62),
    "EP2612": dict(mats=["fur @180,640,@280,540,@120,780 size=1.2 tint=#7a80a8:.15", "skin @330,620,@330,1700 tint=#ff5a5a:.3", "skin @400,900,@270,870"], eyes=["@20f:375,662 9 #ffcf40 1 0 .6", "@20f:586,659 9 #ffcf40 1 0 .6"], mid=.62),
    "EP2601": dict(mats=["scale @730,690,@600,740,@780,800 tint=#5aa030:.22 size=1.1", "scale @820,780 size=1.4 tint=#ffe090:.2", "bone @590,1670"], eyes=["@-40f:469,278 10 #ffc020 .9 1 .7", "@60f:273,294 10 #ffc020 .9 1 .7"], mid=.62),
    "EP2632": dict(mats=["scale @1210,590,@1100,640,@1090,770 size=.9 tint=#20c0a0:.25", "skin @1230,700 tint=#c0e0c0:.15", "cloth @1180,780", "wood @1390,700 at=@1395,650:24 at=@1370,740:24", "stone @1425,560 at=@1428,560:26"], eyes=["@20f:122,530 10 #ffb020 1 1 .7", "@20f:505,525 10 #ffb020 1 1 .7"], mid=.62),
    "EP2629": dict(mats=["skin @1620,560,@1520,740,@1660,700 tint=#d050a0:.2", "leather @1690,800,@1790,590 tint=#ff6a28:.2", "metal @1520,765 at=@1520,765:28", "bone @1745,630,@1655,1760"], eyes=["@20f:409,510 9 #ffe040 1 0 .6", "@20f:687,510 9 #ffe040 1 0 .6"], mid=.64),
    "EP2628": dict(mats=["skin @160,240,@340,190,@400,350 tint=#3070f0:.2", "hair @290,120,@200,1080 lift=.04", "cloth @190,160,@100,310,@230,250 tint=#6a3a70:.25", "cloth @180,330", "hair @170,90"], eyes=["@217,1181 9 #ffd040 1", "@303,1177 9 #ffd040 1"], mid=.62),
    "EP2615": dict(mats=["skin @640,230,@560,330,@830,185 tint=#ff3020:.22", "hair @760,140,@620,1120", "slime @830,270,@760,1380 tint=#ff5080:.2", "bone @680,125", "fur @600,220 size=.8", "chitin @650,395"], eyes=["@702,1244 9 #ffe040 1", "@812,1236 9 #ffe040 1"], mid=.62),
    "EP2600": dict(mats=["fur @1140,200,@1200,150,@1290,220,@1120,280,@1180,1260 size=1.1", "bone @1240,375"], eyes=["@1046,1165 9 #3a1c0a .1 0 1", "@1132,1160 8 #3a1c0a .1 0 1"], mid=.64),
    "EP2639": dict(mats=["chitin @1700,130,@1570,280,@1780,180 tint=#5a2a70:.2", "skin @1600,150,@1480,1060 tint=#ff1450:.3", "flame @1585,285,@1695,1250", "bone @1740,1310"], eyes=["@1696,1250 15 #ffc020 1 0 .6", "@1744,1216 12 #ffc020 1 1 1", "@1783,1250 10 #ffc020 1 0 .6"], mid=.58, glow=100),
    "EP2638": dict(mats=["slime @240,640,@280,740,@150,680 tint=#08b8b8:.25 gloss=.08", "slime @350,660,@210,615 lift=.04 gloss=.34", "bone @190,745 only=1 at=@192,750:28 at=@233,692:26 at=@125,752:22 at=@92,1890:55 at=@135,1800:40"], glows=["@115,1885 9 #40ffe0 .9", "@70,1885 9 #40ffe0 .9"], mid=.64),
    "EP2630": dict(mats=["lacquer @730,640,@660,750 tint=#c8e020:.15", "skin @800,600,@600,800 tint=#18b060:.25", "bone @680,530,@780,670,@600,1530", "bark @740,880 at=@740,890:50", "slime @635,1545"], mid=.64),
    "EP2620": dict(mats=["cloth @1180,560,@1150,780,@1090,660 tint=#4a5a3a:.25", "wart @1050,730,@1210,650 size=.6 tint=#8ac830:.22", "skin @1110,600 tint=#ff8a6a:.2", "stone @1380,750 at=@1380,750:40", "wood @1260,710"], eyes=["@20f:547,637 6 #ffd020 1 0 .7", "@20f:648,620 6 #ffd020 1 0 .7"], mid=.62),
    "EP2619": dict(mats=["bark @1760,900,@1720,870", "skin @1640,590,@1780,790 tint=#6ab830:.25", "skin @1590,570,@1680,740 tint=#28b048:.28", "bone @1630,575,@1650,630,@1560,730"], mid=.64),
    "EP2618": dict(mats=["hair @200,110,@170,150 tint=#6aa020:.3", "scale @170,350,@140,300 tint=#08c0b0:.2", "skin @320,360,@360,420,@130,220 tint=#18d8b0:.25 gloss=.25", "skin @245,290 tint=#40a0c0:.2", "skin @335,145,@210,280"], eyes=["@343,1152 10 #ffe040 1"], mid=.62),
    "EP2608": dict(mats=["fur @700,160,@620,280,@760,130", "skin @900,190 tint=#ff3048:.3", "skin @650,400,@880,380 tint=#d08070:.2"], eyes=["@894,186 4 #ffb030 .8"], mid=.70),
    "EP2606": dict(mats=["fur @1310,90,@1290,60,@1080,310,@1260,60", "silk @1180,180,@1200,300,@1280,350 tint=#e02c18:.2", "leather @1290,1300 only=1 lift=-.45 gloss=.2 at=@0u:508,745:20", "cloth @1290,170 tint=#3048a0:.25"], eyes=["@0u:312,500 14 #ffa830 .5 0 .85", "@0u:750,484 14 #ffa830 .5 0 .85"], mid=.62),
    "EP2602": dict(mats=["skin @1750,230,@1640,330 tint=#1f5aff:.2 gloss=.12", "skin @1750,300,@1560,1290 gloss=.16", "slime @1660,1300 tint=#ff6070:.2"], eyes=["@1534,1190 12 #0c0c10 0 0 1"], mid=.62),
    "EP172": dict(mats=["fur @180,650,@240,700,@310,830,@20f:570,450 size=.4 tuft=0 gloss=.42", "hair @330,580,@110,650", "bone @275,915,@135,865 only=1 at=@277,915:16 at=@325,905:16 at=@133,865:16 at=@192,860:15", "skin @20f:560,830"], eyes=["@20f:445,484 13 #2a140a .05 0 1", "@-40f:484,476 13 #2a140a .05 0 1"], mid=.62),
}
RECIPES["EP114"] = but("EP110", mats=[m.replace("tint=#7fae22:.3", "tint=#4fc0a0:.35") for m in RECIPES["EP110"]["mats"]])
RECIPES["EP113"] = but("EP118", mats=[m.replace("tint=#8a9a3a:.2 moss=.25", "tint=#5aa838:.3 moss=.55") for m in RECIPES["EP118"]["mats"]])
RECIPES["EP170"] = but("EP440", mats=["fur @35:620,300,@35:720,280,@35:830,300,@35:420,330 size=1.2 tint=#8fd0ff:.45 lift=.05 glow=.16", "chitin @35:585,855 bias=-1 tint=#60a0ff:.4"], eyes=["@110,1222 9 #90f0ff 1"], mid=.72)
# sculpted new (tools/cpp/creature_sculpt.h): the colours come with the clay, the matters stand in the clay's own order
RECIPES["EP174"] = dict(sculpt="keg", mats=["wood #000000", "metal #000000", "cloth #000000 size=.8", "paper #000000", "flame #000000", "stone #000000 size=.5"], mid=.56, even=0, sat=1.15, contrast=1, glow=110)
RECIPES["EP181"] = dict(sculpt="basin", mats=["stone #000000 size=.8", "slime #000000 gloss=.08", "lacquer #000000 gloss=.10", "lacquer #000000 gloss=.08 glow=.7", "spirit #000000 glow=1"], mid=.56, even=0, sat=1.15, contrast=1, glow=110)
RECIPES["EP444"] = dict(sculpt="inkpot", mats=["lacquer #000000 gloss=.12 metal=0", "slime #000000 gloss=.07", "wood #000000 size=.6", "hair #000000 size=.4 tuft=0", "spirit #000000 glow=.8", "bone #000000 size=.6"],
                        eyes=["13.2 45.6 4.4 2.5 #58b0ff 1 0 .8", "13.2 45.6 -4.4 2.5 #58b0ff 1 0 .8"], mid=.56, even=0, sat=1.15, contrast=1, glow=110)
RECIPES["EP445"] = dict(sculpt="lantern", mats=["paper #000000 glow=.22", "lacquer #000000", "metal #000000", "slime #000000 gloss=.14", "flame #000000", "slime #000000 gloss=.1 h=.3"],
                        eyes=["23.6 32.4 0 4.6 #ffa818 .7 0 1"], mid=.62, even=0, sat=1.15, contrast=1, glow=90)
RECIPES["EP447"] = dict(sculpt="bridge", mats=["wood #000000", "lacquer #000000", "metal #000000", "flame #000000", "flame #000000", "bark #000000 size=.6"], mid=.56, even=0, sat=1.15, contrast=1, glow=120)

# The horses of the mini-games (tools/creature_horse.py builds them from the horse EP172).
for _coat, _skin, _points, _mane, _cloth, _trim in (("bay", "8c4826", "2a1c18", "221816", "1c4296", "f0c454"), ("dun", "cca068", "4a3226", "322620", "7828a0", "f4ead6"),
                                                    ("gold", "ce964e", "ecdec4", "f6eacc", "b01624", "f8c854")):
    RECIPES["horse_" + _coat] = dict(mats=[f"fur #{_skin},#{_points} size=.35 tuft=0 gloss=.42", f"hair #{_mane} y>50 x>4", f"hair #{_mane},#{_points} bone=tail0,tail1 bias=2",
                                           f"silk #{_cloth},#{_trim} x>-14 x<13 y>44", "leather #70221e,#5c221e x>-11 x<11.5 gloss=.5", "chitin #2c1614,#ecb84c x>-11 x<11 y>58 size=.4 gloss=.75",
                                           "bone #544234 y<5 gloss=.4"], eyes=["@20f:405,467 13 #2a140a .05 0 1", "@-20f:570,470 13 #2a140a .05 0 1"], mid=dict(bay=.40, dun=.50, gold=.68)[_coat], sat=dict(bay=.92, dun=.72, gold=.8)[_coat])

# The dragon that leaves Yosai's skin.
RECIPES["tattoo_dragon"] = dict(mats=["scale #1c2c50,#2a4a78,#1e3c40,#28306a size=1.05 tint=#1848d8:.32 gloss=.62", "scale #a8a878,#8c8048 size=1.9 tint=#ffdc90:.35 gloss=.6 h=.7", "skin #6a9474,#a8bca0,#4c7446 tint=#1ec888:.34 gloss=.5",
                                      "scale #c88c40,#e0a860,#8c5828 bone=head,jaw bias=1.5 size=.42 tint=#ffa828:.35 gloss=.62 metal=.25", "bone #d08850,#e0a468 bias=.3 tint=#ffc870:.3 gloss=.6"],
                                eyes=["@60f:650,592 9 #ff4a18 1 1 .7", "@-60f:305,535 9 #ff4a18 1 1 .7"], mid=.60, sat=1.1)

# Ratlings of the story on the Nezumi Warrior's body (plugin/rokugan/RokuganRatlings.sk): only a colour picture each.
for _name, _fur, _cloth, _scraps, _leather, _mid in (("EP351", "b07a44:.55", "a8481c:.75", "8a5030:.7", "6a3a20:.4", .64), ("EP354", "d8b080:.65", "d0a860:.7", "c8a878:.7", "9a6034:.45", .72),
                                                     ("EP357", "8c98a4:.75", "4a7c50:.65", "6a7c50:.7", "5a4430:.5", .60)):
    RECIPES[_name] = but("EP101", mid=_mid, mats=[f"fur @780,530,@650,1630 size=.6 tint=#{_fur}", "skin @740,530,@600,800,@880,780,@890,1660,@590,1580 tint=#ff8a80:.2", f"cloth @810,600,@700,650,@790,840 tint=#{_cloth}",
                                                  f"leather @780,660,@740,770 tint=#{_leather}", f"cloth @700,690 tint=#{_scraps}"])

# The lump of pitch the beetle EP2690 throws.
RECIPES["EP2690_resin"] = dict(mats=["slime #c87028,#7a4018,#e08a40 tint=#ff9a18:.3 glow=.3"], mid=.62, size=512)
