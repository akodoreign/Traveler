"""Fittings for the supper and the commander's standard under the tied fly."""
from math import pi,cos,sin
from court_frames import save,PROJECT
from borders.mesh import Mesh
from payroll_props import box,precise
from sleet_tube import TIMBER,BLACK,GOLD,PAPER
from lion_camp import TAN,CAMP

DARK=(142,44,27)
SILK=(205,99,29)


def banner():
    g=Mesh()
    box(g,0.,1.17,0.,.039,2.343,.039,TIMBER)
    box(g,.206,2.291,0.,.633,.029,.028,BLACK)
    box(g,0.,.018,0.,.239,.036,.193,BLACK)
    for h in (.089,1.00,1.146,2.214,2.284,2.336):
        box(g,0.,h,0.,.047,.023,.047,GOLD)
    box(g,.251,1.672,0.,.403,1.199,.019,SILK)
    for s in (-1,1):
        box(g,.251+.183*s,1.671,0.,.021,1.199,.024,DARK)
    for j in range(3):
        box(g,.099+.151*j,2.278,0.,.028,.063,.031,TAN)
        box(g,.251,1.125+.044*j,0.,.34,.011,.025,GOLD)
    for j in range(10):
        u=pi*j/5.
        g.tube("ink",(.251,1.937,-.021),(.251+.122*cos(u),1.937+.122*sin(u),-.021),.037,5,DARK)
    g.tube("ink",(.251,1.937,-.061),(.251,1.937,-.072),.074,13,GOLD)
    for s in (-1,1):
        g.tube("ink",(.251,1.794,-.02),(.251+.123*s,1.408,-.02),.019,6,BLACK)
        g.tube("ink",(.251,1.791,-.02),(.251+.031*s,1.491,-.02),.017,6,DARK)
    return g


def enclosure():
    g=Mesh()
    # A pair of drawn curtains and visible ties over the regular Lion tent.
    for s in (-1.,1.):
        for u in range(7):
            x=1.042+.067*u
            g.tube("ink",(1.209*s,.997,-1.04),(x*s,1.846,-.994),.061,7,CAMP if u%2 else TAN)
            g.tube("ink",(1.209*s,.997,-1.04),((x+.038)*s,.062,-.977),.061,7,TAN if u%2 else CAMP)
        box(g,1.209*s,.99,-1.047,.201,.081,.181,DARK)
        box(g,1.209*s,.99,-1.145,.214,.036,.024,GOLD)
    return g


def files():return ["matsu_"+k+"."+ext for k in ("standard","ties")for ext in ("mdl","pm")]


def build(root):
    save(root,"matsu_standard",precise(banner()))
    save(root,"matsu_ties",precise(enclosure()))


if __name__=="__main__":build(PROJECT/"resource/native_environment")
