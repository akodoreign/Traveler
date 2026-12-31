"""Shizue plants each foot on the riverbed and keeps the fan hand above water."""
from math import sin,cos,pi,floor
import numpy as np
from court_frames import PROJECT
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from root_walk import legs
from truce_sign import SCALE,rig,pose
from foe_fidgets import motion_bytes

STRIDE=.324
FRAMES=14
STEPS=14
GAP=.104


def progress(s):
    if s<1.:return s*s*.5
    if s>13.:return 13.-.5*(14.-s)**2
    return s-.5


def foot(s,side):
    near=max(0,int(floor(s)))
    step=near if (near%2==0)==(side>0)else near+1
    a=max(0,step-1)
    b=min(step+1,STEPS-1)
    p=(s-step)if step<STEPS else 0.
    u=smooth(p,0.,1.)
    return np.array([(a+(b-a)*u-progress(s))*STRIDE/(SCALE[0]*1.045),
                      6.013-.013*side+8.2*sin(pi*max(0.,p))**2,GAP*side/(SCALE[2]*1.045)])


def walk(parts,base,s):
    bind={b['name']:b for b in parts}
    goals={};world={}
    for b,key in zip(parts,base):
        k=key.copy()
        parent=world.get(b["parent"],np.eye(4))
        n=b["name"]
        if n in ("pelvis","sheathed"):
            k["p"]=np.array([0.,54.55+1.39*sin(pi*s)**2,-.936*sin(pi*s)])
        if n.startswith("thigh"):
            side=1. if n.endswith("F")else -1.
            legs(b,bind,(local_matrix(k)@parent)[3,:3],foot(s,side),goals,side,0.)
        if n=="upperF":
            rot=(local_matrix(k)@parent)[:3,:3]@matrix(np.array([0.,0.,1.]),.284*cos(pi*s))
            k["q"]=quaternion(rot@np.linalg.inv(parent[:3,:3]))
        if n in goals:k["q"]=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        world[b['id']]=local_matrix(k)@parent
        yield k


def files():return ["ford_wade.mot"]


def build(root):
    (root/"ford_wade.mot").write_bytes(motion())


def motion():
    parts=rig("native_chara/town")
    base=list(pose(parts,179,False))
    rows=[[]for _ in parts]
    for f in range(STEPS*FRAMES+1):
        for track,k in zip(rows,walk(parts,base,f/FRAMES)):
            if track and track[-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            track.append(k)
    return motion_bytes(parts,rows)


if __name__=="__main__":build(PROJECT/'resource/native_environment')
