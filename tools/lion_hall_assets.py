"""The Lion family in Hiruto's hall. One uninterrupted performance per role."""
from math import sin
from pathlib import Path
import sys

import numpy as np

from broken_shrine_assets import reach
from drop_soup_motion import local_matrix, matrix, quaternion, smooth, unit
from foe_fidgets import motion_bytes
from human_fit import motion
from kitsuki_hands import FINGERS, X, Y, Z, orientation

ROLES=("side_hiruto","side_hojato","side_gusai","trav_shizue")
CUTS=(0,55,101,145,189,233,274,315,354)
BANK="lion_hall.mot"


def window(t,a,b,c,d):
    return smooth(t,a,b)-smooth(t,c,d)


def look(role,f):
    """Spine and neck turn independently. Neither movement changes the feet."""
    breath=.016*sin((f+role*29.)*.072)
    if role==0:
        sweep=smooth(f,17,51)-smooth(f,78,104)
        niece=smooth(f,205,240)
        stop=window(f,140,157,170,189)
        answer=window(f,275,292,300,315)
        return (.034+breath+.046*stop,.106-.205*sweep-.076*niece,
                .14+.092*answer-.045*smooth(f,314,338),.621-.99*sweep-.315*niece)
    if role==1:
        protest=window(f,103,124,146,163)
        yield_to_father=smooth(f,149,180)
        return (.032+breath+.074*protest,-.035+.085*protest,
                -.173+.308*yield_to_father-.018*protest,-.263*window(f,232,249,268,293))
    if role==2:
        glance=window(f,103,145,162,196)
        return (.076+breath,.073,.154-.146*glance,-.251*glance-.205*smooth(f,222,246))
    ask=window(f,231,253,266,298)
    return (.034+breath+.064*ask,-.112*ask,
            -.187-.07*ask+.055*window(f,170,201,219,246),-.399*window(f,89,115,148,171))


def gesture(role,s,f):
    """Wrist, finger direction, hand normal and elbow plane in model space."""
    palm=np.array([4.1,63.,s*21.])
    fingers=np.array([.235,-1.,-.093*s])
    normal=np.array([0.,0.,s])
    guide=np.array([-.82,-.5,s*.578])
    if role==0 and s>0:
        sweep=window(f,53,70,88,110)
        halt=window(f,133,155,166,199)
        palm+=np.array([18.,22.,-6.])*sweep+np.array([20.,31.,-2.])*halt
        fingers+=np.array([.72,1.065,-.106])*sweep+np.array([.05,1.986,-.02])*halt
        fingers[0]+=2.36*halt*(1.-halt)
        normal=(normal-.96*Y*sweep-X*halt)+Z*(-.896*sweep-.852*halt)
        guide+=np.array([.61,-.316,.182])*halt
    elif role==0 and s<0:
        order=window(f,188,206,218,252)
        palm+=np.array([15.,17.,4.])*order
        fingers+=np.array([.58,.937,.155])*order
        normal+=np.array([.05,.953,.77])*order
    elif role==1:
        argument=window(f,106,132,145,181)
        palm+=np.array([15.,19.,-s*7.])*argument
        fingers+=np.array([.45,1.55,-s*.34])*argument
        normal+=np.array([-.336,-s*.57,-s*.455])*argument
    elif role==2:
        # His closed arms stay below the breastplate's high collar.
        palm=np.array([21.,80.+s*4.56,-s*5.])
        fingers=np.array([.027,.316,-s])
        normal=np.array([1.,0.,0.])
        guide=np.array([-.15,-.5,s*.816])
    elif role==3 and s<0:
        ask=window(f,238,252,264,292)
        palm+=np.array([12.,16.,5.])*ask
        fingers+=np.array([.52,1.125,.303])*ask
        normal+=np.array([.32,.822,.672])*ask
    return palm,orientation(unit(fingers),unit(normal)),guide


def pose(parts,named,role,f):
    lean,yaw,nod,turn=look(role,f)
    forms={side:gesture(role,s,f) for side,s in (("N",-1),("F",1))}
    targets={};world={}
    for b in parts:
        n=b["name"]
        k=dict(b["keys"][2186])
        parent=world.get(b["parent"],np.eye(4))
        if n in ("spine","head"):
            roll,h=(lean,yaw) if n=="spine" else (nod,turn)
            rot=matrix(Z,-roll)@matrix(Y,h)
            k["q"]=quaternion((local_matrix(k)@parent)[:3,:3]@rot@parent[:3,:3].T)
        if n.startswith("upper"):
            palm,_,guide=forms[n[-1]]
            reach(b,named,(local_matrix(k)@parent)[3,:3],palm,targets,guide)
        if n in targets:
            k["q"]=quaternion((targets[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            side=n[-1] if n.startswith("hand") else n[-2]
            rot=forms[side][1]
            if n.startswith(FINGERS):
                bend=.091 if role!=2 else .165
                rot=matrix(X,(1. if side=="F" else -1.)*bend*int(n[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@parent[:3,:3].T)
        world[b["id"]]=local_matrix(k)@parent
        yield k


def performance():
    parts=motion("native_chara/town")
    named={b["name"]:b for b in parts}
    tracks=[[] for _ in parts]
    for role in range(len(ROLES)):
        for f in range(CUTS[-1]+1):
            for row,k in zip(tracks,pose(parts,named,role,f),strict=True):
                if row and np.dot(row[-1]["q"],k["q"])<0:
                    k["q"]=-np.array(k["q"])
                row.append(k)
    return motion_bytes(parts,tracks)


if __name__=="__main__":
    target=Path(sys.argv[1])/BANK
    target.parent.mkdir(exist_ok=True,parents=True)
    target.write_bytes(performance())
