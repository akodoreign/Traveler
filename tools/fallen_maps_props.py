"""Field marks on the Fallen road and the two reports brought back to the Wall."""
from math import cos, sin, pi
from random import Random

from borders.mesh import Mesh
from court_frames import PROJECT, save


BARK = (96, 58, 31)
TWINE = (234, 196, 108)
SILK = (33, 139, 240)
INK = (48, 37, 34)
SEAL = (182, 46, 30)


def line(g, a, b, w, c):
    g.tube("ink", a, b, w, 7, col=c)


def disk(g, x, y, z, a, b, c, ripples=0):
    def point(t):
        f = 1 + ripples * (.65*sin(5*t) + .35*sin(13*t-1))
        return x+a*f*cos(t), y, z+b*f*sin(t)
    n = 52 if ripples else 12
    ps = [(x,y,z)] + [point(j*2*pi/n) for j in range(n)]
    g.tris("ink", ps, [(0,1+(j+1)%n,1+j) for j in range(n)], [(.5,.5)]*len(ps), c)


def knot(g, x, y, z, span=1.):
    def p(u,v,w):
        return (x+u*span,y+v*span,z+w*span)
    for i in range(4):
        g.tube("ink",p(0.,.021*i,0.),p(0.,.021*(i+1),0.),.067*span,12,
               col=SILK if i%2 else (39,108,185))
    for d in (-1,1):
        prev = p(0.,.04,0.)
        for j in range(1,26):
            t=j/25
            pt = p(d*(.1*t+.25*sin(1.5*t)), .04-.32*t+.038*sin(8*t), -.09*sin(2.4*t))
            line(g,prev,pt,.022*span,SILK if j%7 else (98,190,255))
            prev=pt
    for d in (-1,1):
        for i in range(16):
            def loop(t):
                return p(d*.086*(1-cos(t)),.04+.045*sin(t)+.052*(1-cos(t)),-.058)
            line(g,loop(i*pi/8),loop((i+1)*pi/8),.013*span,(79,185,254))


def cord():
    g=Mesh()
    line(g,(0.,-.05,0.),(0.,1.16,0.),.051,BARK)
    line(g,(0.,.79,0.),(.152,1.07,.059),.024,(148,95,55))
    knot(g,0.,.825,0.)
    for i in range(5):
        line(g,(0.,.69+.018*i,0.),(0.,.707+.018*i,0.),.056,TWINE)
    return g


def lookout():
    g=Mesh()
    for y,h,r,c in [(0.,.16,.34,(97,73,68)),(.16,.28,.26,(140,103,84)),(.28,.41,.174,(91,81,79))]:
        g.tube("stone",(0.,y,0.),(.014,h,0.),r,7,col=c)
    line(g,(0.,.33,0.),(0.,1.27,0.),.046,BARK)
    line(g,(-.3,1.18,0.),(.31,1.18,0.),.035,(177,113,52))
    knot(g,0.,.89,0.,.93)
    return g


def seep():
    # The two lobes lie over a tiled surface. The overlaid sand is 0.049 m
    # above the collision floor. A thin, irregular stone lip joins the layers.
    g=Mesh()
    rand=Random(719)
    for side in (-1,1):
        x,y,z=side*.27,.066,side*.911
        for j,c in enumerate([(67,43,44),(39,31,44),(20,19,30),(20,16,29)]):
            disk(g,x,y+.005*j,z,2.55-.132*j,.623-.056*j,c,.173)
        for j in range(32):
            t=rand.uniform(-1.,1.)
            disk(g,x+1.73*t,y+.022+.0002*j,z+rand.uniform(-.23,.23),
                 rand.uniform(.057,.217),rand.uniform(.008,.019),rand.choice([(52,49,63),(9,8,16),(90,82,99)]))
        for j in range(26):
            t=rand.uniform(-1.,1.)
            disk(g,x+2.44*t,.063+.00021*j,z+side*rand.uniform(.47,.72),rand.uniform(.035,.145),
                 rand.uniform(.021,.073),(38,26,35))
    # A walkable shoal peppered with gravel and visibly distinct from the wet scum.
    for j in range(31):
        t=j/30
        x,z=-2.63+5.26*t,.087*sin(7*t)
        w=.24+rand.uniform(-.035,.023)
        disk(g,x,.065+.0004*j,z,.224,w,rand.choice([(163,122,88),(143,109,86),(157,122,94)]),.139)
        for i in range(6):
            u=rand.uniform(-.137,.137)
            v=rand.uniform(-w,w)
            r=rand.uniform(.012,.065)
            disk(g,x+u,.081+.00085*i,z+v,r,r*.64,rand.choice([(135,101,70),(89,60,48),(207,175,136)]))
    return g


def report():
    g=Mesh()
    g.box("ink",-.247,.247,-.006,.003,-.152,.152,col=(236,210,151),faces="nsewtb")
    for x in (-.247,.247):
        line(g,(x,0.,-.179),(x,0.,.179),.016,BARK)
        line(g,(x,0.,-.153),(x,0.,.153),.022,(234,197,139))
    for z in (-.133,.133):
        line(g,(-.225,.011,z),(.225,.011,z),.0032,BARK)
    for j in range(6):
        x=-.199+.041*j
        z=.088+.013*sin(j*1.4)
        line(g,(x,.013,z-.022),(x+.015,.013,z+.014),.0041,INK)
        line(g,(x+.015,.013,z+.014),(x+.037,.013,z-.022),.0041,INK)
    for i in range(2):
        disk(g,.036*(2*i-1),.014,.053*(2*i-1),.089,.031,(63,70,81),.13)
    for a,b in [(-.204,-.114),(.134,.202)]:
        line(g,(a,.013,0.),(b,.013,0.),.006,INK)
    for i in range(3):
        line(g,(-.209,.012,-.12+.008*i),(-.135-.013*i,.012,-.12+.008*i),.0018,INK)
    g.box("ink",.156,.205,.005,.013,-.113,-.078,col=SEAL)
    return g


def mark(crossed):
    g=Mesh()
    if crossed:
        for sign in [-1,1]:
            line(g,(-.063,.015,.06*sign),(.063,.015,-.06*sign),.009,SEAL)
    else:
        v=(-.119,.015,0.)
        for j in range(1,13):
            t=(-.119+.021*j,.015,.011*sin(.53*j))
            line(g,v,t,.006,SEAL)
            v=t
    return g


def brush():
    g=Mesh()
    line(g,(0.,.039,0.),(0.,.217,0.),.009,(99,49,19))
    line(g,(0.,.034,0.),(0.,.076,0.),.011,(172,93,36))
    line(g,(0.,.015,0.),(0.,.038,0.),.009,(39,28,21))
    line(g,(0.,.0,0.),(0.,.018,0.),.005,SEAL)
    return g


def drawing():
    """Extend the right arm over the player's sheet and settle the left on its edge."""
    from drop_soup_motion import local_matrix,matrix,quaternion,smooth
    from quarry_motion import blend
    from motfile import load
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    import numpy as np
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for t in range(100):
        w=smooth(t,0,27)-smooth(t,66,98)
        stroke=smooth(t,27,66)
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            pitch=-.414-.123*w
            tilt={"spine":pitch,"head":-.16-.34*pitch}.get(n)
            if tilt:
                mat=(local_matrix(key)@parent)[:3,:3]
                basis=mat@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(basis/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                start=np.array([30.,68.,8.9*np.sign(shoulder[2])])
                goal=np.array([53.-18.*stroke,99.,2.]) if n=="upperN" else np.array([24.,80.,13.*np.sign(shoulder[2])])
                hands(b,named,shoulder,start+(goal-start)*w,goals)
            if n in goals:
                local=goals[n]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return motion_bytes(parts,rows)


if __name__=="__main__":
    from hoshi_roofs import write
    out=PROJECT/"resource/native_environment"
    write(out/"fallen_chart.mot",drawing())
    for fn in (cord,lookout,seep,report,brush):
        save(out,"fallen_"+fn.__name__,fn())
    save(out,"fallen_red",mark(True))
    save(out,"fallen_road_ink",mark(False))
