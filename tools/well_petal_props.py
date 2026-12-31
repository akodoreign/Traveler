"""The old well, Hiro's drinking bowl and Yosai's single cherry petal."""
from math import cos, sin, tau
from pathlib import Path
from random import Random
import sys

from borders.mesh import Mesh, pm, smdl
from court_frames import TEX
from payroll_props import precise


def sector(g, a, b, r, d, y, h, colour):
    def corner(t, radius, height):
        return radius*cos(t), height, radius*sin(t)
    pts = [corner(t, u, v) for v in [y,y+h] for t, u in [(a,r),(b,r),(b,d),(a,d)]]
    for side in [(4,5,6,7),(0,3,2,1),(0,1,5,4),(3,7,6,2),(0,4,7,3),(2,6,5,1)]:
        g.quad("ink", [pts[i] for i in side], col=colour)


def stones():
    g = Mesh()
    rng = Random(421)
    for h in range(3):
        for i in range(14):
            a = tau*(i + h*.5)/14
            v = rng.randrange(69, 126)
            colour = (v+4,v+6,v+9) if h else (v-28,v-12,v-20)
            a1 = a+tau/14
            sector(g, a+.002, a1-.002, .334, .493+rng.uniform(-.013,.013),
                   .16*h, .1595, colour)
            if h==2:
                sector(g,a+.005,a1-.005,.347,.493,.4795,.006,(v+33,v+28,v+24))
    g.tube("ink", (0,.273,0), (0,.285,0),.342,40,col=(14,54,70))
    g.tube("ink", (0,.286,0), (0,.289,0),.3,40,col=(39,94,114))
    return g


def ripples():
    g=Mesh()
    for i in range(6):
        a = 2.14*i
        r = .053 + .033*i
        for j in range(12):
            f = a+.062*j
            g.tube("ink",(r*cos(f),0,r*sin(f)),(r*cos(f+.062),0,r*sin(f+.062)),
                   .0019,5,col=(142,212,224))
    return g


def cup():
    g=Mesh()
    for i in range(26):
        for y, r, w, h, c in [(-.044,.035,.007,.012,(56,31,19)),
                               (-.032,.046,.008,.021,(88,44,29)),
                               (-.011,.052,.008,.045,(132,65,34)),
                               (.034,.052,.009,.004,(245,181,75))]:
            sector(g,tau*i/26,tau*(i+1)/26,r,r+w,y,h,c)
    g.tube("ink",(0,-.041,0),(0,-.029,0),.053,24,col=(73,34,26))
    g.tube("ink",(0,-.03,0),(0,.028,0),.052,24,col=(61,117,136))
    return g


def marks(colour):
    g=Mesh()
    for i in [-1,0,1]:
        x = .017*i
        g.tube("ink",(x+.011,.001,.052),(x,0,0),.0032,6,col=colour)
        g.tube("ink",(x,0,0),(x-.006,.001,-.041),.0018,6,col=colour)
    return g


def flat():
    g=Mesh()
    g.tube("ink",(0,-.01,0),(0,.05,0),.594,14,col=(72,75,89))
    g.tube("ink",(0,.049,0),(0,.07,0),.575,14,col=(114,116,120))
    return g


def petal():
    g=Mesh()
    profile=[(0.,0.,-.022),(-.011,.002,-.01),(-.016,.004,.005),
             (-.013,.003,.017),(-.005,.003,.02),(0.,.002,.014),
             (.005,.003,.02),(.013,.003,.017),(.016,.004,.005),(.011,.002,-.01)]
    for i,p in enumerate(profile):
        q=profile[(i+1)%len(profile)]
        col=(253,201,211) if i not in (0,9) else (210,78,120)
        for a,b in [(p,q),(q,p)]:
            g.tris("ink",[(0,0,0),a,b],[(0,1,2)],[(0,0),(1,0),(1,1)],col)
    return g


def build(overlay):
    base=Path(overlay)/"resource/native_environment"
    base.mkdir(parents=True,exist_ok=True)
    parts={"well":stones(), "ripple":ripples(), "cup":cup(), "scar":marks((171,19,24)),
           "healed":marks((245,231,212)), "slab":flat(), "petal":petal()}
    for k,g in parts.items():
        name="hush_"+k
        data,lo,hi=smdl(precise(g),list(g.parts))
        (base/(name+".mdl")).write_bytes(data)
        (base/(name+".pm")).write_text(pm(name,lo,hi,[("ink",.76,TEX["ink"])]),encoding="utf-8")


if __name__=="__main__":
    build(sys.argv[1])
