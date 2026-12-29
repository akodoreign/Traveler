"""Native room furniture in metres. Run with python -B tools/field_furniture.py."""
from math import cos, sin, pi
from pathlib import Path
from borders.mesh import Mesh, pm, smdl


ENV = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/resource/native_environment"
TEXTURE = {"ink": "cm_white.png", "paper": "mini_paper.png", "cedar": "mini_m_tail_wood.png",
           "washi": "andon_paper.png", "stone": "mini_stone.png", "fire": "cm_white.png"}
BLACK = (31, 24, 27)
BRONZE = (152, 87, 42)
BRASS = (235, 174, 79)
INDIGO = (35, 58, 97)
PALE = (255, 237, 191)
RED = (157, 33, 36)
LACQUER = (86, 32, 24)
CHESTNUT = (124, 65, 36)


def bar(m, a, b, radius, tint=BRASS, sides=8):
    m.tube("ink", a, b, radius, k=sides, col=tint)


def box(m, x, y, z, w, h, d, color, mat="ink"):
    m.box(mat, x-w/2, x+w/2, y, y+h, z-d/2, z+d/2, col=color, faces="nsewtb", s=.7)


def lectern():
    m = Mesh()
    # Trestles with pegged through-tenons and a low book tier.
    for x in (-.486, .486):
        box(m, x, 0, 0, .147, .082, .647, BLACK)
        box(m, x, .077, 0, .118, .044, .583, BRONZE)
        for z in (-.211, .211):
            box(m, x, .117, z, .095, .61, .093, LACQUER)
            for y in (.155, .588):
                box(m, x, y, z, .112, .033, .109, BRASS)
    for y, w in ((.222, 1.186), (.678, 1.329)):
        box(m, 0, y, 0, w, .054, .567, CHESTNUT)
    for z in (-.211, .211):
        box(m, 0, .574, z, 1.14, .092, .081, LACQUER)
        for s in (-1, 1):
            bar(m, (s*.489, .625, z-.051), (s*.489, .625, z+.051), .025)
    for i in range(3):
        x = -.142+i*.022
        y = .28+i*.069
        box(m, x, y, -.037, .453, .066, .31, [INDIGO, RED, BLACK][i])
        box(m, x, y+.009, -.047, .441, .042, .314, PALE)
        for u in (-.145, .143):
            box(m, x+u, y, -.04, .018, .067, .343, BRONZE)
    # Reading surface, inlaid lip and a pair of scroll rollers.
    box(m, 0, .721, 0, 1.38, .061, .8, (208, 159, 123), "cedar")
    box(m, 0, .779, 0, 1.365, .028, .79, LACQUER)
    box(m, 0, .804, 0, 1.348, .016, .775, BRASS)
    box(m, 0, .817, 0, 1.338, .019, .765, BLACK)
    for x in (-.628, .628):
        box(m, x, .735, -.401, .079, .088, .021, BRONZE)
        bar(m, (x, .779, -.412), (x, .779, -.429), .019)
    box(m, -.101, .83, .005, .808, .026, .661, INDIGO)
    box(m, -.101, .854, .005, .741, .02, .605, PALE)
    for side in (-1, 1):
        x = -.101 + side*.388
        bar(m, (x, .903, -.362), (x, .903, .362), .027, LACQUER)
        bar(m, (x, .903, -.309), (x, .903, .309), .051, PALE, 14)
        for z in (-.327, .327):
            bar(m, (x, .903, z-.014), (x, .903, z+.014), .042)
    # Broken vertical brush lines and a vermilion seal.
    for j in range(8):
        x = .183-j*.078
        for i in range(4+(j*3)%5):
            z = .234-.056*i
            box(m, x, .874, z, .016, .008, .037, BLACK)
            if (j+i)%3:
                box(m, x, .875, z+.001, .036, .009, .011, BLACK)
    box(m, -.362, .874, -.191, .083, .01, .081, RED)
    box(m, -.362, .884, -.191, .044, .008, .015, PALE)
    # Inkstone, bamboo brush with a dark tip, and the two prongs of its ceramic rest.
    box(m, .498, .834, .173, .197, .046, .233, (96, 96, 99))
    bar(m, (.502, .881, .168), (.502, .893, .168), .079, BLACK, 14)
    for x in (.438, .551):
        box(m, x, .833, -.125, .026, .063, .214, (81, 144, 156))
    bar(m, (.421, .91, .012), (.57, .91, -.326), .016, BRASS)
    bar(m, (.421, .91, .012), (.44, .91, -.028), .023, BLACK)
    bar(m, (.421, .91, .012), (.39, .903, .067), .018, PALE)
    return m


def lantern():
    m = Mesh()
    for y, w, h, col in ((0, .418, .059, BLACK), (.056, .375, .055, LACQUER),
                          (.108, .386, .023, BRASS), (.13, .377, .061, BLACK),
                          (.783, .361, .034, LACQUER), (.815, .376, .024, BRONZE),
                          (.838, .411, .048, BLACK), (.885, .303, .024, BRONZE)):
        box(m, 0, y, 0, w, h, w, col)
    box(m, 0, .185, 0, .31, .607, .31, (255, 218, 152), "washi")
    for s in (-1, 1):
        for t in (-1, 1):
            box(m, s*.157, .186, t*.157, .036, .61, .036, BLACK)
        for y in (.237, .486, .731):
            box(m, 0, y, s*.161, .31, .016, .018, CHESTNUT)
            box(m, s*.161, y, 0, .018, .016, .31, CHESTNUT)
        for x in (-.102, .102):
            box(m, x, .185, s*.16, .012, .601, .016, LACQUER)
            box(m, s*.16, .185, x, .016, .601, .012, LACQUER)
    for i in range(10):
        def grip(n):
            a = n*pi/10
            return .117*cos(a), .9+.105*sin(a), 0
        bar(m, grip(i), grip(i+1), .014, BRONZE)
    return m


def assets():
    return {"archive_lectern": lectern(), "field_andon": lantern()}


def encode(name, mesh):
    keys = list(mesh.parts)
    blob, lo, hi = smdl(mesh, keys)
    settings = pm(name, lo, hi, [(k, .78, TEXTURE[k]) for k in keys])
    rows = []
    for row in settings.splitlines(keepends=True):
        if 'name = "washi"' in row:
            row = row.replace('0xff000000', '0xff480000')
        rows.append(row)
    return {name+".mdl": blob, name+".pm": "".join(rows).encode("utf8")}


if __name__ == "__main__":
    for label, obj in assets().items():
        for filename, content in encode(label, obj).items():
            (ENV/filename).write_bytes(content)
