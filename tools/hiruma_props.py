"""Build the Hiruma field props into a resource overlay. No project writes."""
from math import cos, sin
from pathlib import Path
from random import Random
import sys

import numpy as np

from borders.mesh import Mesh, pm, smdl
from court_frames import TEX
from human_fit import Mesh as Packed, read
from payroll_props import box, precise

DARK = (31, 30, 34)
WOOD = (92, 53, 37)
COPPER = (167, 93, 50)
GOLD = (231, 181, 90)
BLUE = (36, 66, 86)
PAPER = (237, 209, 160)
WASH = (143, 120, 89)
INK = (58, 43, 40)
RED = (179, 43, 34)
HOME = ((-.026, .308), (.024, .323), (.048, .377), (.097, .36), (.14, .40))


def pin(g, a, b, r, color):
    g.tube("ink", a, b, r, 10, col=color)


def split_stone():
    g = Mesh()
    # A broken gate lintel. Leave the top level for the paper.
    for y, w, d, h, c in [
        (.106, .732, .392, .222, (68, 70, 79)), (.247, .701, .378, .073, (99, 97, 93)),
        (.326, .661, .368, .086, (70, 70, 72)), (.405, .734, .397, .084, (103, 107, 115)),
        (.453, .705, .381, .014, (138, 136, 126)),
    ]:
        box(g, 0, y, .409, w, h, d, c)
    for i in (-1, 1):
        box(g, i*.314, .226, .21, .043, .431, .018, (74, 76, 74))
    for x, y in [(-.25, .34), (.183, .271), (-.295, .107)]:
        pin(g, (x, y, .21), (x+.043, y-.065, .21), .004, DARK)
        pin(g, (x+.043, y-.065, .21), (x+.013, y-.111, .21), .003, DARK)
    return g


def bag():
    g = Mesh()
    box(g, 0, .198, 0, .192, .396, .178, WOOD)
    for x in (-.073, .073):
        box(g, x, .206, -.093, .029, .381, .018, DARK)
        box(g, x, .201, -.106, .021, .024, .006, GOLD)
    box(g, 0, .395, 0, .154, .004, .139, DARK)
    for z in (-.093, .093):
        box(g, 0, .371, z, .196, .047, .011, COPPER)
    return g


def roller():
    g = Mesh()
    for a, b, r, c in [(-.15, .15, .026, PAPER), (-.163, -.138, .029, WOOD),
                       (.138, .163, .029, WOOD), (-.16, -.151, .03, GOLD),
                       (.151, .16, .03, GOLD), (-.142, -.138, .03, RED), (.138, .142, .03, RED)]:
        pin(g, (0, 0, a), (0, 0, b), r, c)
    return g


def chart():
    g = Mesh()
    # Origin at the stone surface. The ink sits above the paper in layers.
    box(g, 0, .001, 0, .42, .002, .257, PAPER)
    for s in (-1, 1):
        for z, c in [(.119, INK), (.115, COPPER)]:
            box(g, 0, .0026, z*s, .416, .0011, .0018, c)

    def draw(points, c=INK, r=.0013, y=.005):
        for (x, z), (u, v) in zip(points, points[1:]):
            pin(g, (x, y, z-.36), (u, y, v-.36), r, c)

    # Ink wash ridges, black tar, one patch of red poppies and a field of ribs.
    rng = Random(23)
    for x, z in [(-.182, .433), (-.161, .42), (-.146, .438), (-.111, .41),
                 (.022, .423), (.056, .424), (.097, .437), (.106, .285), (.088, .277)]:
        draw([(x-.017, z), (x, z+.016), (x+.015, z)], WASH)
        draw([(x-.006, z+.007), (x+.002, z+.001)], WASH, .0008)
    for i in range(12):
        dx, dz = rng.uniform(-.017,.017), rng.uniform(-.01,.01)
        draw([(-.191+dx*.3,.306+dz),(-.161+dx*.65,.308+dz)], DARK,.0019)
        draw([(-.132+dx,.36+dz),(-.129+dx,.361+dz)], RED,.0029)
    for i in range(5):
        x, z = -.062+.008*i, .307+sin(i)*.005
        draw([(x-.002,z-.007), (x+.002,z+.007)], INK,.0017)
        draw([(x,z-.007),(x+.005,z+.006)], (251,243,215),.0017,.0067)
    # Father's last line. The region east of the bones remains unmarked.
    draw([(-.19,.281),(-.155,.32),(-.126,.32),(-.095,.384),(-.058,.365),HOME[0]],INK,.0019,.006)
    for x0, z0 in [(-.183,.381),(-.113,.276),(-.06,.439),(.01,.274),(.164,.297)]:
        for i in range(4):
            z=z0-i*.007
            draw([(x0,z),(x0+rng.uniform(.007,.022),z)],INK,.00082)
    # The surviving gate, in cinnabar, and the family's square seal.
    for x in (.127,.153):
        draw([(x,.39),(x,.418)],RED,.0021)
    for z in (.408,.418):
        draw([(.12,z),(.16,z)],RED,.0022)
    draw([(.159,.444),(.187,.444),(.187,.466),(.159,.466),(.159,.444)],RED,.0014)
    draw([(.163,.46),(.181,.46),(.17,.449),(.17,.465)],RED,.0011)
    return g


def tablet(i):
    g = Mesh()
    box(g, 0, .07, 0, .071, .14, .02, DARK)
    box(g, 0, .137, 0, .055, .014, .019, WOOD)
    box(g, 0, .009, 0, .086, .018, .036, WOOD)
    for x in (-.029,.029):
        box(g, x, .073, -.0108, .002, .115, .0015, COPPER)
    # Four different gilded names through a film of soot.
    for j in range(3):
        z = -.0125
        y = .11-.032*j
        box(g, (i-1)*.002, y, z, .0022, .023, .002, GOLD)
        for k in range(2+i%2):
            box(g, 0, y+.008-.007*k, z, .025-.004*((i+j+k)%4), .0025, .002, GOLD)
        pin(g, (-.008,y-.01,z),(-.004+j*.006,y,z),.0015,GOLD)
    for j in range(7):
        box(g, .009*(j-3), .122+.003*((j*3+i)%4), -.014, .009, .013, .001, (48,46,49))
    return g


def shelf():
    g = Mesh()
    for x in (-.3, .3):
        box(g, x,.207,.45,.087,.416,.127,WOOD)
        box(g, x,.03,.45,.11,.06,.15,DARK)
    for y, h, c in [(.414,.049,DARK),(.44,.006,GOLD),(.4515,.017,WOOD)]:
        box(g,0,y,.42,.797,h,.287,c)
    for i in range(6):
        x=.384+i*.009
        box(g,x,.442,.359+i*.025,.045,.014,.023, COPPER)
    return g


def bar(charcoal):
    g=Mesh()
    if charcoal:
        pin(g,(0,0,0),(0,.129,0),.0079,DARK)
        pin(g,(0,.12,0),(0,.127,0),.0083,WASH)
    else:
        # Scale just this single line segment along Z.
        box(g,0,0,.5,.004,.0018,1.,(28,23,25))
    return g


def board():
    g=Mesh()
    box(g,0,.439,.414,.735,.042,.376,(105,56,32))
    box(g,0,.445,.222,.729,.009,.009,COPPER)
    return g


def armour():
    g = Mesh()
    # Open neck and sides, exposing the empty interior of the lord's cuirass.
    for i in range(7):
        y=.023+.039*i
        w=.312+.011*i
        for z in (-.127,.127):
            box(g,0,y,z,w,.044,.018,BLUE)
            box(g,0,y+.017,z*1.085,w,.005,.006,GOLD if i in (0,6) else DARK)
            for j in (-3,-2,-1,1,2,3):
                box(g,j*.043,y,z*1.097,.007,.027,.006,RED)
        for side in (-1,1):
            box(g,side*w*.5,y,0,.021,.044,.253,DARK)
    for s in (-1,1):
        box(g,s*.142,.288,0,.069,.023,.272,BLUE)
        for j in range(5):
            box(g,s*(.228+j*.052),.137-.026*j,0,.065,.018,.221,BLUE)
            box(g,s*(.247+j*.052),.149-.026*j,0,.01,.006,.221,COPPER)
    return g


def ash():
    g=Mesh()
    for i in range(5):
        box(g,.009*sin(i),.01*i,.009*cos(i),.014,.015,.009, [DARK,COPPER,RED,GOLD,DARK][i])
    return g


def sword(folder):
    # Native W157 includes two more bones for the stowed copies. Isolate only
    # the drawn blade, its actual openwork hare guard and the grip.
    sword = Packed(read("resource/native_weapons/W157.mdl"))
    v = sword.stream
    live = v[6][:,0] == sword.bones.index("weapon")
    tri = sword.faces[0].astype(int).reshape(-1,3)
    tri = tri[live[tri].all(1)]
    index = np.cumsum(live)-1
    R = np.array([[0.,0.,-1.],[1.,0.,0.],[0.,-1.,0.]])
    g=Mesh()
    g.tris("sword", (v[0][live] @ R)*.0125, index[tri], v[4][live], v[2][live,:3], v[1][live] @ R)
    data, _, _ = smdl(precise(g), ["sword"])
    (folder/"heir_hare.mdl").write_bytes(data)
    native = read("resource/native_weapons/W157.pm")
    (folder/"heir_hare.pm").write_bytes(native.replace(b"W157.mdl",b"heir_hare.mdl"))


def gilt_hare(folder):
    """Field close-up only. The relief fits the outer ring of the actual W157 guard."""
    g=Mesh()
    # Millimetres in the plane of the turned tsuba. The vertical post at the
    # centre, two feet and the rim just behind the tail anchor the silhouette.
    def stud(z,y,r,col=GOLD,h=.0387,flat=1.):
        g.tube("ink",(.0355,-y*.001,z*.001),(h,-y*.001,z*.001),r*.001,16,col=col,squash=flat)
    def bar(z,y,s,t,r,col=GOLD,h=.037):
        g.tube("ink",(h,-y*.001,z*.001),(h,-t*.001,s*.001),r*.001,10,col=col)
    stud(-20,21,2.7,PAPER)
    bar(-14,20,-6,23,4.)
    bar(-6,23,6,22,4.5)
    stud(-12,21,6.1,(248,183,74),.041)
    bar(-13,18,-19,14,1.7)
    bar(-19,14,-25,15,1.6)
    bar(-10,17,-23,11,1.3)
    bar(2,19,10,15,1.6)
    bar(10,15,21,16,1.4)
    bar(5,20,17,17.5,1.4)
    bar(17,17.5,25,19,1.2)
    stud(10,23,5.1,(250,193,86),.041)
    stud(14,22,2.6)
    bar(8,26,-4,30,1.6,PAPER)
    bar(9,25,-4,26,1.4)
    stud(11,24,1.12,DARK,.042)
    stud(16,22,.82,DARK,.04)
    name="heir_gilt"
    data,lo,hi=smdl(precise(g),["ink"])
    (folder/(name+".mdl")).write_bytes(data)
    (folder/(name+".pm")).write_text(pm(name,lo,hi,[("ink",.48,TEX["ink"])]),encoding="utf-8")


def build(overlay):
    folder = Path(overlay)/"resource/native_environment"
    folder.mkdir(parents=True,exist_ok=True)
    gilt_hare(folder)
    parts = {"stone":split_stone(), "bag":bag(), "roller":roller(), "map":chart(),
             "shelf":shelf(), "board":board(), "coal":bar(True), "line":bar(False), "armour":armour(), "ash":ash()}
    parts.update({f"tablet{i}":tablet(i) for i in range(4)})
    for key, g in parts.items():
        name = "heir_" + key
        mats = list(g.parts)
        data, lo, hi = smdl(precise(g),mats)
        mat = pm(name,lo,hi,[(m,.91,TEX[m])for m in mats])
        (folder/(name+".mdl")).write_bytes(data)
        (folder/(name+".pm")).write_bytes(mat.encode())
    sword(folder)


if __name__ == "__main__":
    build(sys.argv[1])
