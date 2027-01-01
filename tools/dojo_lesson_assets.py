"""The Hida earth kata, built on the travelers' skinned field skeleton."""
from math import pi,sin
from pathlib import Path
import sys
import numpy as np

from borrowed_body_assets import bank
from broken_shrine_assets import reach
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
import human_fit as h
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from root_walk import legs

FILE="native_environment/dojo_earth"
NAMES=("side_goro","trav_natsuko")
PARTS=h.motion("native_environment/vigil_steps")
NAMED={b["name"]:b for b in PARTS}
SIZE=tuple(.01125*np.array(h.table("native_chara/roster.json")[name]["proportions"])*
           ([1.075,1.,1.075] if i else [1.,1.,1.]) for i,name in enumerate(NAMES))
COUNT=408
BEATS=((70,),(142,188,234))
# q and -q encode the same rotation. Different versions of eigh choose
# different signs. Preserve the first authored hemisphere of each IK track
# so bank() can propagate continuity without changing packed bytes.
NEGATIVE_W={"spine","thighN","thighF","shinN","shinF","footN","thumbN1",
            "middleN1","indexF1","ringN2","ringF2","ringN3","littleN3",
            "indexF3","middleF3","littleF3"}


def step(who,f,s):
    # The first leg opens the stance, then the trailing leg follows.
    # To close it again, first move the trailing leg under the body.
    t=f-(82 if who else 12)-(20 if s<0 else 0)
    u=f-(335 if s<0 else 355)
    spread=smooth(t,1,17)-smooth(u,1,17)
    up=.068*(sin(pi*smooth(t,0,18))+sin(pi*smooth(u,0,18)))
    return np.array([s*(.021+.091*spread),up,s*(.091+.207*spread)])


def pose(who,f):
    size=SIZE[who]
    def beat(a,b,c,d):
        return smooth(f,a,b)-smooth(f,c,d)
    start=82 if who else 12
    deep=beat(start-5,start+36,345,374)
    ready=beat(start-10,start+23,281,316)
    lean=beat(371,386,392,406) if who else .34*beat(371,381,387,399)
    shoulder=beat(0,10,17,30) if not who else 0.
    look=1.-smooth(f,start-3,start+17)+smooth(f,313,331)
    # The planted leg bears the weight while the free foot is airborne.
    shift=(-beat(start-6,start+4,start+12,start+22)+beat(start+15,start+26,start+32,start+43)
           +beat(327,338,348,358)-beat(349,359,368,376))
    strike=load=block=drive=0.
    for i,a in enumerate(BEATS[who]):
        strike+=beat(a-8,a,a+4,a+17)
        load+=beat(a-20,a-9,a-8,a+1)
        block+=beat(a+3,a+17,a+26,a+38) if i<len(BEATS[who])-1 else beat(a+3,a+17,275,305)
        drive+=beat(a-8,a+2,a+6,a+24)
    if not who:
        block*=1.-beat(103,127,226,250)
        look+=beat(95,125,215,243)
    y=59.2-8.1*deep-1.5*load-1.3*block+drive+.28*sin(f*.095)
    twist=-.12*ready+.26*load-.335*strike+.27*block
    poses,aims,keys={},{},[]
    for b in PARTS:
        n=b["name"]
        side=n[-2] if n.startswith(FINGERS) else n[-1]
        s=1 if side=="F" else -1
        k=dict(b["keys"][374])
        parent=poses.get(b["parent"],np.eye(4))
        if n=="pelvis":
            k["p"]=np.array([.025*drive-.022*load,0.,.043*shift+.015*drive])/size+Y*y
        if n in ("spine","head"):
            if n=="spine":
                pitch=.024*deep+.104*drive+.41*lean
                yaw=twist
            else:
                pitch=.083*lean-.065*drive+.182*beat(start,start+11,start+18,start+30)
                yaw=(.57 if who else -.61)*look-.84*twist
            rot=(local_matrix(k)@parent)[:3,:3]@matrix(Z,-pitch)@matrix(Y,yaw)
            k["q"]=quaternion((rot@np.linalg.inv(parent[:3,:3]))/np.array(k["s"])[:,None])
        if n.startswith("thigh"):
            hip=(local_matrix(k)@parent)[3,:3]
            ankle=step(who,f,s)/size+Y*(5.825 if who else 6.45)
            legs(b,NAMED,hip,ankle,aims,s,0.)
        if n.startswith(("upper","hand")+FINGERS):
            # Strike on the rear hand. The lead hand guards and deflects,
            # then opens as both arms come down on the long exhalation.
            jab=strike if s<0 else 0.
            guard=block if s>0 else 0.
            point=shoulder if s>0 else 0.
            pull=load if s<0 else 0.
            if n.startswith("upper"):
                start_at=(local_matrix(k)@parent)[3,:3]
                wrist=np.array([.063+.136*ready+.201*jab-.106*pull+.051*guard+.165*point,
                                -.329+.196*ready+.106*jab-.047*pull+.066*guard+.139*point,
                                s*(.198-.068*ready-.081*jab+.095*guard+.051*point)])
                reach(b,NAMED,start_at,wrist/size+Y*(y+33.),aims,np.array([-.59,-.612,.63*s]))
            else:
                axis=[.233+.731*ready+.321*point,-.904+1.072*ready+.731*guard+.29*point,-.072*s]
                rot=orientation(axis,Z)
                if n.startswith(FINGERS):
                    curl=.103+(.425 if n.startswith("thumb") else .769)*ready*(1.-guard)
                    rot=matrix(X,s*curl*int(n[-1]))@rot
                k["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        if n in aims:
            k["q"]=quaternion((aims[n]@np.linalg.inv(parent))[:3,:3]/np.array(k["s"])[:,None])
        if who==0 and f==0 and (n in aims or n in ("spine","head") or n.startswith(("hand",)+FINGERS)):
            if (k["q"][0]<0)!=(n in NEGATIVE_W):
                k["q"]=-k["q"]
        poses[b["id"]]=local_matrix(k)@parent
        keys.append(k)
    return keys


def render():
    return bank(PARTS,(pose(i,f) for i in range(2) for f in range(COUNT)))


if __name__=="__main__":
    output=Path(sys.argv[1])
    output.mkdir(parents=True,exist_ok=True)
    (output/"dojo_earth.mot").write_bytes(render())
