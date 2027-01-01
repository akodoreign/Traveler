"""The eastern sentry. Both wooden feet sit on the actual M241 paving."""
from math import cos,pi,sin
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh,pm,smdl
from broken_shrine_assets import orb
from chapel_cry_assets import hands
from court_frames import TEX
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from human_fit import motion
from kitsuki_hands import FINGERS,X,Y,Z,orientation
from payroll_props import precise

MOTION="native_environment/hiruto_halt"
POSTS=((61.443,9.457),(60.95,10.238))
HEIGHT=.755
GILT=(217,143,43)
FIBRE=(228,185,94)
RUSSET=(107,45,21)
TAR=(48,30,23)
IRON=(55,57,72)


def line(t):
    x,z=(1.-t)*np.array(POSTS[0])+t*np.array(POSTS[1])
    return np.array([x-61.,HEIGHT-.052*t*(1.-t),z-9.5])


def cordon():
    g=Mesh()
    def rod(p,q,r,c):
        g.tube("ink",p,q,r,12,col=c)
    for t in (0.,1.):
        x,_,z=line(t)
        for lo,hi,r,tint in ((0.,.047,.087,IRON),(.047,.113,.062,TAR),
                (.113,.905,.037,RUSSET),(.121,.174,.042,GILT),
                (.675,.717,.042,GILT),(.808,.841,.042,GILT),(.89,.942,.051,IRON)):
            rod((x,lo,z),(x,hi,z),r,tint)
        orb(g,x,.95,z,.043,.048,.043,GILT)
        # Turn both ends around the stave and bind the returning strands.
        for i in range(42):
            def knot(j):
                a=pi*j/7.
                return (x+.040*cos(a),HEIGHT-.024+.0012*j,z+.040*sin(a))
            rod(knot(i),knot(i+1),.0098,FIBRE)
    for i in range(40):
        rod(line(i/40.),line((i+1)/40.),.0215,FIBRE)
    across=line(1.)-line(0.)
    across/=np.linalg.norm(across)
    inward=np.array([across[2],0.,-across[0]])
    for i in range(216):
        def fibre(j):
            a=pi*j/4.
            return line(j/216.)+.0194*(cos(a)*inward+sin(a)*Y)
        rod(fibre(i),fibre(i+1),.0038,GILT)
    # A tied, unlettered Lion seal. No prompt or item of its own.
    at=line(.5)-.15*Y
    for side in (-1.,1.):
        rod(line(.5+side*.066),at-.018*inward+.059*Y+side*.035*across,.006,TAR)
    def plate(start,stop,r,tint):
        rod(at+start*inward,at+stop*inward,r,tint)
    plate(-.031,-.006,.082,GILT)
    plate(-.034,-.031,.074,RUSSET)
    plate(-.038,-.034,.032,FIBRE)
    for i in range(12):
        a=pi*i/6.
        direction=sin(a)*Y+cos(a)*across
        rod(at-.036*inward+.041*direction,at-.036*inward+.062*direction,.0038,FIBRE)
    return g


def signal():
    # The left palm opens toward the traveler. Its fingers turn with the
    # wrist while the elbow stays below the wrist during the held warning.
    base=motion("native_environment/guest_answer")
    named={b["name"]:b for b in base}
    tracks=[[] for b in base]
    for f in range(81):
        v=smooth(f,1.,29.)-smooth(f,49.,80.)
        arc=sin(pi*v)
        turn=sin(pi*smooth(f,24.,48.))
        world,solve={},{}
        for b,track in zip(base,tracks):
            n=b["name"]
            p=world.get(b["parent"],np.eye(4))
            k=dict(b["keys"][0])
            if n in ("head","spine"):
                r=(local_matrix(k)@p)[:3,:3]
                r=r@matrix(Z,(-.056*v if n=="spine" else .047*v-.064*turn))
                k["q"]=quaternion(r@np.linalg.inv(p[:3,:3]))
            if n=="upperF":
                target=np.array([3.94+21.76*v+2.5*arc,63.+25.8*v+.91*turn,
                                 16.7-3.4*v+3.3*arc])
                hands(b,named,(local_matrix(k)@p)[3,:3],target,solve,.118)
            if n in solve:
                k["q"]=quaternion((solve[n]@np.linalg.inv(p))[:3,:3])
            if n=="handF" or n.startswith(FINGERS) and n[-2]=="F":
                theta=-1.16+2.66*v
                palm=orientation([cos(theta),sin(theta),-.04],[-v,.06,1.-v])
                if n.startswith(FINGERS):palm=matrix(X,(.24-.213*v)*int(n[-1]))@palm
                k["q"]=quaternion(b["bind"][:3,:3]@palm@np.linalg.inv(p[:3,:3]))
            world[b["id"]]=local_matrix(k)@p
            if track and np.dot(track[-1]["q"],k["q"])<0:k["q"]=-np.asarray(k["q"])
            track.append(k)
    return motion_bytes(base,tracks)


def assets():
    g=precise(cordon())
    name="hiruto_barrier"
    data,lo,hi=smdl(g,list(g.parts))
    yield name+".mdl",data
    yield name+".pm",pm(name,lo,hi,[(k,.63,TEX[k]) for k in g.parts]).encode()
    yield "hiruto_halt.mot",signal()


if __name__=="__main__":
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    for name,data in assets():
        (out/name).write_bytes(data)
        print(name,len(data))
