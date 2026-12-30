"""The vertical rack, a forward-facing saddle under each weapon's pommel."""
from math import sin,cos,pi
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import box,precise
from sleet_tube import cyl,BLACK,GOLD,TIMBER,RED
from truce_sign import RADIUS


def stand():
    g=Mesh()
    for z in (.057,.48):
        box(g,.133,.021,z,.432,.042,.137,BLACK)
        box(g,.177,.372,z,.061,.69,.06,TIMBER)
        box(g,.177,.492,z,.064,.053,.062,GOLD)
    for y in (.212,.686):
        box(g,.177,y,.274,.067,.06,.785,RED)
    for i in range(3):
        z=i*.244
        box(g,.081,.691,z,.221,.051,.084,TIMBER)
        cyl(g,0.,.714,z,.053,.012,BLACK)
        cyl(g,0.,.726,z,.043,.003,GOLD)
        box(g,.177,.872,z,.032,.332,.042,TIMBER)
        box(g,.111,.967,z,.138,.022,.024,BLACK)
        if i:
            cyl(g,0.,.729,z,.021,.363,RED)
            cyl(g,0.,1.092,z,.046,.011,GOLD)
            cyl(g,0.,1.103,z,.014,.177,BLACK)
            for j in range(5):
                cyl(g,0.,1.119+.031*j,z,.0145,.007,GOLD)
    return g


def sword():
    g=Mesh()
    cyl(g,0.,-.241,0.,RADIUS,.241,BLACK,14)
    cyl(g,0.,-.241,0.,.015,.015,GOLD)
    cyl(g,0.,-.017,0.,.038,.016,GOLD)
    cyl(g,0.,-.001,0.,.016,.038,(122,67,54))
    # Unequal flake surfaces, pale blue conchoidal edges.
    for j in range(9):
        y=.035+j*.054
        for s in (-1.,1.):
            for t in (-1.,1.):
                i=(j+int(s+t))%3
                z=.029 if j<8 else .002
                g.quad("ink",[(.011*s,y,0.),(0.,y,.029*t),(.0,y+.054,z*t),((.011 if j<8 else .0005)*s,y+.054,0.)],
                       col=[(22,28,43),(44,52,70),(30,30,51)][i])
                if s>0:g.tube("ink",(0.,y,.029*t),(0.,y+.054,z*t),.0018,5,(136,173,210))
    return g


def files():return ["obsidian_"+v+"."+e for v in ("rack","sword")for e in ("mdl","pm")]


def build(root):
    for k,v in (("rack",stand),("sword",sword)):save(root,"obsidian_"+k,precise(v()))


if __name__=="__main__":build(PROJECT/'resource/native_environment')
