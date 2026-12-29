"""Field props in metres. Run python -B tools/field_tableware.py at repository root."""

from math import cos, sin, pi
from random import Random

from field_furniture import (ENV, Mesh, encode, bar, box, BLACK, RED, LACQUER,
                             BRONZE, BRASS, CHESTNUT, INDIGO, PALE)
from field_hearth import profile

CELADON = (94, 173, 158)
TEAL = (26, 75, 78)
OAK = (188, 125, 64)
IRON = (60, 67, 75)
SILVER = (195, 204, 218)


def turn(m, x, z, rings, n=16):
    profile(m, "ink", x, z, [(y, 0, 0, r, r, c) for y, r, c in rings], n)


def staves(m, h, r, color, taper):
    for i in range(16):
        a = i*pi/8
        shade = tuple(c*(.88 + .12*cos(8.7*i)) for c in color)
        p = []
        for y, s in [(0, 1-taper), (h, 1)]:
            for t in (a, a+pi/8):
                p.append((r*s*cos(t), y, r*s*sin(t)))
        m.tris("ink", p, [(0, 2, 1), (1, 2, 3)], [(.5, .5)]*4, shade)
        bar(m, p[0], p[2], .004, CHESTNUT, 4)
    turn(m, 0, 0, [(0, (1-taper)*r-.007, CHESTNUT), (h, r-.007, OAK),
                  (h+.002, r-.025, OAK), (.03, r*(1-taper)-.025, BLACK)])
    for a in (.08, .85):
        radius = r*(1-taper*(1-a))+.012
        bar(m, (0, a*h, 0), (0, (a+.084)*h, 0), radius, IRON, 16)


def bucket(style):
    m = Mesh()
    staves(m, .415, .239, OAK, .155)
    for s in (-1, 1):
        x = .238*s
        box(m, x, .268, 0, .044, .201, .074, CHESTNUT)
        bar(m, (x, .42, 0), (x+.039*s, .42, 0), .032, BRONZE)
    for i in range(12):
        def hook(j):
            a = pi*j/12
            return .262*cos(a), .42+.194*sin(a), -.112*sin(a)
        bar(m, hook(i), hook(i+1), .014, BRONZE)
    bar(m, (0, .294, 0), (0, .31, 0), .202, (49, 110, 126), 16)
    if style == "reeds":
        for i in range(11):
            x, z = .136*cos(i*1.93), .107*sin(i*1.93)
            y = .645+.208*cos(23*i)
            bar(m, (x, .298, z), (x*1.93, y, z*1.65), .016, [OAK, (142, 142, 74)][i % 2])
        bar(m, (0, .26, 0), (.062, .961, .01), .035, PALE)
        for j in range(4):
            bar(m, (.041+j*.005, .712+j*.049, -.03), (.041+j*.005, .712+j*.049, .009), .011, BLACK)
    if style == "sweepings":
        # Worn sandal over a green clasp and a tangle of string.
        bar(m, (.066, .314, 0), (.111, .448, 0), .069, (55, 221, 160), 7)
        for j in range(3):
            y = .314+.023*j
            bar(m, (.085, y, -.134), (.085, y, .101), .011, PALE)
        a, b = (-.103, .35, -.078), (-.052, .527, .054)
        m.tube("ink", a, b, .087, k=14, squash=.32, col=OAK)
        for s in (-1, 1):
            bar(m, (-.053, .525, .022), (-.078+s*.056, .419, -.057), .016, INDIGO)
    return m


def barrel(powder=False):
    m = Mesh()
    staves(m, .661, .302, LACQUER if powder else OAK, 0.)
    bar(m, (0, .635, 0), (0, .66, 0), .278, OAK, 16)
    for j in range(-3, 4):
        x = .079*j
        edge = (.276**2-x*x)**.5
        bar(m, (x, .66, -edge), (x, .66, edge), .0045, CHESTNUT, 4)
    if powder:
        bar(m, (0, .656, 0), (0, .708, 0), .061, BLACK)
        bar(m, (0, .69, 0), (.062, .785, -.02), .02, BRASS)
        bar(m, (.062, .785, -.02), (.141, .801, -.04), .018, OAK)
    else:
        box(m, 0, .173, -.301, .215, .299, .016, PALE)
        for y in (.236, .319, .399):
            box(m, 0, y, -.313, .13, .022, .009, INDIGO)
        box(m, .019, .203, -.317, .027, .234, .009, INDIGO)
        box(m, -.062, .19, -.318, .047, .047, .008, RED)
    return m


def jar():
    m = Mesh()
    turn(m, 0, 0, [(0, .159, BLACK), (.03, .178, TEAL), (.21, .252, TEAL),
         (.409, .28, CELADON), (.442, .279, PALE), (.489, .257, TEAL), (.523, .228, PALE),
         (.565, .133, CELADON), (.591, .131, TEAL), (.605, .157, CELADON),
         (.626, .153, TEAL), (.631, .113, PALE), (.563, .108, BLACK)], 20)
    for i in range(13):
        a = i*2*pi/13
        bar(m, (.266*cos(a), .456, .266*sin(a)), (.274*cos(a), .465, .274*sin(a)), .021, PALE)
    return m


def tray(m, w, d, h=.154):
    for s in (-1, 1):
        box(m, (w*.5-.084)*s, 0, 0, .069, h, d-.084, LACQUER)
        box(m, 0, h, .5*(d-.028)*s, w, .072, .027, RED)
        box(m, .5*(w-.028)*s, h, 0, .027, .072, d, RED)
    box(m, 0, h-.022, 0, w, .028, d, BRASS)
    box(m, 0, h+.004, 0, w-.024, .025, d-.024, BLACK)
    return h+.03


def meal(style):
    m = Mesh()
    y = tray(m, .72, .49)
    if style == "offering":
        turn(m, 0, 0, [(y, .179, IRON), (y+.016, .199, (144, 134, 119))])
        profile(m, "ink", 0, 0, [(y+.012, 0, 0, .131, .092, BLACK),
                (y+.089, -.031, 0, .168, .104, (161, 100, 67)),
                (y+.146, -.011, .009, .125, .083, (226, 174, 106)),
                (y+.177, .044, .018, .071, .047, (244, 218, 168))])
        for i in range(7):
            x, z = .214*cos(i), .139*sin(i)
            bar(m, (x, y, z), (x, y+.026, z+.01), .026, IRON, 5)
        return m
    if style == "sake":
        turn(m, -.147, .021, [(y, .077, TEAL), (y+.041, .102, INDIGO),
             (y+.158, .111, PALE), (y+.203, .092, CELADON), (y+.299, .044, PALE),
             (y+.365, .041, TEAL), (y+.386, .06, INDIGO), (y+.405, .057, PALE),
             (y+.405, .041, TEAL), (y+.351, .034, BLACK)])
        for z in (-.091, .103):
            turn(m, .142, z, [(y, .047, INDIGO), (y+.082, .076, PALE),
                 (y+.096, .078, TEAL), (y+.094, .064, PALE), (y+.068, .054, CELADON)])
    else:
        for i, x in enumerate((-.178, .16)):
            turn(m, x, .054, [(y, .073, RED), (y+.043, .091, LACQUER),
                 (y+.119, .147, INDIGO if i else RED), (y+.136, .144, PALE),
                 (y+.133, .131, RED), (y+.116, .115, BRONZE if i else PALE)])
            for j in range(8):
                a = j*6*pi/8
                u, v = x+.071*cos(a), .054+.061*sin(a)
                bar(m, (u, y+.112, v), (u, y+.145-i*.018, v), .037,
                    ((120, 160, 68) if j%2 else OAK) if i else PALE, 6)
        for z in (-.176, -.134):
            bar(m, (-.279, y+.015, z), (.228, y+.023, z), .012, BRASS)
    return m


def lacquer_box():
    m = Mesh()
    box(m, 0, 0, 0, .599, .1, .409, BLACK)
    for s in (-1, 1):
        box(m, s*.286, .095, 0, .03, .204, .409, LACQUER)
        box(m, 0, .095, s*.188, .544, .204, .031, LACQUER)
        box(m, .26*s, .103, -.205, .051, .186, .018, BRASS)
        box(m, .26*s, .32, .21, .043, .389, .02, BRONZE)
    box(m, 0, .296, .216, .603, .409, .034, RED)
    box(m, 0, .321, .191, .544, .354, .015, BLACK)
    box(m, 0, .166, -.209, .065, .116, .033, BRASS)
    bar(m, (0, .211, -.217), (0, .211, -.239), .012, BLACK)
    rng = Random(14)
    for i in range(29):
        x, z = rng.uniform(-.197,.197), rng.uniform(-.096,.096)
        y = rng.uniform(.232, .326)
        bar(m, (x, .095, z), (x-.006, y, z+.009), rng.uniform(.048,.077),
            rng.choice((IRON, SILVER, PALE, OAK)), 6)
    return m


def sword_rack():
    m = Mesh()
    box(m, 0, 0, 0, .694, .053, .274, BLACK)
    box(m, 0, .051, 0, .649, .057, .238, LACQUER)
    box(m, 0, .108, 0, .633, .015, .223, BRASS)
    for x in (-.217, .217):
        box(m, x, .121, .059, .055, .613, .063, BLACK)
        for y in (.166, .396, .625):
            box(m, x, y, -.015, .052, .05, .191, LACQUER)
            bar(m, (x, y, -.098), (x, y+.084, -.109), .019)
        bar(m, (x, .723, .057), (x, .779, .057), .034)
    for j, color in enumerate((RED, INDIGO, IRON)):
        y = .25+.23*j
        a = -.049
        for i in range(10):
            u = (i-5)/5
            bar(m, (.32*u, y+.02*u*u, a), (.32*(u+.2), y+.02*(u+.2)**2, a),
                .035, color if i<9 else BRONZE)
        bar(m, (-.311, y+.021, a), (-.331, y+.021, a), .074, BRASS)
        bar(m, (-.331, y+.021, a), (-.479, y+.037, a), .028, BLACK)
        for i in range(4):
            x = -.353-.038*i
            bar(m, (x, y+.021+.004*i, a), (x-.012, y+.024+.004*i, a), .03, PALE)
    return m


def picks():
    m = Mesh()
    for x in (-.198, .198):
        box(m, x, 0, 0, .079, .065, .345, CHESTNUT)
        bar(m, (x, .062, 0), (x, .762, 0), .031, OAK)
        bar(m, (x, .241, 0), (x, .384, 0), .037, LACQUER)
        bar(m, (x, .679, 0), (x, .741, 0), .068, IRON)
        for s in (-1, 1):
            for i in range(4):
                u = i*.04
                bar(m, (x+s*u, .716-2.2*u*u, 0), (x+s*(u+.04), .716-2.2*(u+.04)**2, 0),
                    .036-.007*i, IRON if i<3 else SILVER, 6)
    box(m, 0, .097, .009, .483, .068, .055, CHESTNUT)
    box(m, 0, .493, .009, .483, .058, .055, CHESTNUT)
    return m


def writer():
    m = Mesh()
    y = tray(m, .782, .451, .067)
    box(m, -.078, y, .001, .455, .028, .327, INDIGO)
    box(m, -.078, y+.027, .001, .438, .012, .312, PALE)
    for i in range(6):
        for j in range(4+(i%2)):
            box(m, .074-.06*i, y+.039, .104-.032*j, .013, .007, .024, BLACK)
    box(m, -.224, y+.039, -.09, .045, .007, .045, RED)
    bar(m, (.245, y, .076), (.245, y+.034, .076), .098, IRON, 14)
    bar(m, (.245, y+.034, .076), (.245, y+.039, .076), .076, BLACK, 14)
    bar(m, (.149, y+.037, .152), (.284, y+.059, -.149), .012, BRASS)
    bar(m, (.149, y+.037, .152), (.126, y+.041, .191), .015, BLACK)
    return m


def books():
    m = Mesh()
    for i, c in enumerate((LACQUER, INDIGO, TEAL, RED)):
        y = i*.097
        x = .013*(-1)**i
        box(m, x, y, .0, .446, .097, .297, c)
        box(m, x, y+.017, -.017, .435, .059, .292, PALE)
        for u in (-.142, .142):
            box(m, x+u, y+.004, .0, .022, .094, .341, BRONZE)
    box(m, -.077, .388, .0, .094, .007, .216, PALE)
    for j in range(4):
        box(m, -.077, .395, -.057+j*.041, .034, .007, .023, BLACK)
    return m


def eggs():
    m = Mesh()
    turn(m, 0, 0, [(.0,.253,CHESTNUT), (.035,.309,OAK), (.172,.352,BRONZE),
                   (.203,.351,OAK), (.204,.316,OAK), (.113,.279,CHESTNUT)])
    for y in (.064,.132,.174):
        r = .306+.293*y
        for i in range(16):
            a, b = i*pi/8, (i+1)*pi/8
            bar(m, (r*cos(a), y, r*sin(a)), (r*cos(b), y, r*sin(b)), .013, BRASS, 5)
    for i in range(7):
        x, z = .201*cos(i*pi/3), .201*sin(i*pi/3)
        if i==6:
            x, z = 0, 0
        y = .106 if i<6 else .193
        c = (222, 160, 89)
        turn(m, x, z, [(y,.056,BRONZE),(y+.085,.097,c),(y+.113,.098,LACQUER),
                         (y+.144,.091,RED),(y+.169,.085,PALE),(y+.216,.058,c),
                         (y+.255,.018,PALE)], 11)
    return m


def basin():
    m = Mesh()
    turn(m, 0, 0, [(0,.449,IRON),(.084,.472,IRON),(.128,.447,SILVER),(.166,.309,IRON),
         (.243,.255,BLACK),(.32,.192,SILVER),(.659,.175,IRON),(.733,.241,BLACK),
         (.795,.264,BRASS),(.832,.411,IRON),(.972,.581,IRON),(.981,.626,BRASS),
         (1.026,.619,SILVER),(1.029,.572,IRON),(.951,.51,BLACK),(.888,.39,RED)],24)
    bar(m, (0,.914,0), (0,.937,0), .469, (96, 8, 16), 21)
    for i in range(11):
        x, z = .312*cos(i*2.4), .332*sin(i*2.4)
        h = .966+.166*abs(sin(i*5))
        profile(m, "ink", x, z, [(.913,0,0,.075,.083,LACQUER),
            (h,0,0,.063,.067,RED),(h+.077,.028,-.014,.016,.019,(246,101,70))], 5)
    return m


def river_lantern():
    m = Mesh()
    box(m, 0, -.045, 0, .358, .09, .358, LACQUER)
    box(m, 0, .045, 0, .329, .024, .329, BRASS)
    box(m, 0, .065, 0, .269, .312, .269, (255, 205, 127), "washi")
    for s in (-1,1):
        for t in (-1,1):
            box(m, s*.134, .062, t*.134, .027, .321, .027, BLACK)
        for y in (.072,.344):
            box(m, s*.139, y, 0, .017, .029, .287, RED)
            box(m, 0, y, s*.139, .287, .029, .017, RED)
    return m


def stand():
    # A low serving cabinet fitted around existing tatami risers. Same
    # orientation and footprint as the still-solid blocks beneath each one.
    m = Mesh()
    box(m, 0, .004, 0, 1.526, .493, 1.026, LACQUER)
    box(m, 0, .491, 0, 1.552, .025, 1.054, BRASS)
    box(m, 0, .516, 0, 1.56, .043, 1.06, (193,119,83), "cedar")
    box(m, 0, .558, 0, 1.548, .014, 1.045, LACQUER)
    box(m, 0, .571, 0, 1.496, .009, 1.002, (183, 127, 78), "cedar")
    for s in (-1, 1):
        box(m, 0, .027, s*.518, 1.53, .067, .028, BLACK)
        for t in (-1, 1):
            box(m, t*.36, .117, .516*s, .633, .316, .019, BRONZE)
            box(m, t*.36, .14, .529*s, .6, .272, .019, CHESTNUT)
            bar(m, (t*.36, .266, .531*s), (t*.36, .266, .562*s), .043)
            box(m, t*.718, 0, s*.474, .079, .487, .09, BLACK)
    return m



def assets():
    return {"field_low_stand": stand(), "field_sword_rack": sword_rack(), "field_mine_picks": picks(),
            "field_sake_cask": barrel(), "field_powder_cask": barrel(True),
            "field_water_jar": jar(), "field_pail": bucket("water"), "field_reeds": bucket("reeds"),
            "field_sweepings": bucket("sweepings"), "field_letter": writer(), "field_books": books(),
            "field_supper": meal("meal"), "field_offering": meal("offering"), "field_flask": meal("sake"),
            "field_stone_box": lacquer_box(), "field_eggs": eggs(), "field_basin": basin(),
            "field_river_andon": river_lantern()}


if __name__ == "__main__":
    for label, obj in assets().items():
        for filename, data in encode(label, obj).items():
            (ENV / filename).write_bytes(data)
