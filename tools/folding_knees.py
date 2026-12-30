"""The vanguard's last strides and a stagger into the cold river."""
from math import pi,sin,cos
import numpy as np
from court_frames import PROJECT
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from root_walk import legs
from quarry_motion import blend
from lion_camp import rig,hands,X,Y,Z,brace
from foe_fidgets import motion_bytes
from ford_wade import progress

SCALE=np.array([.0117,.0114525,.0117])
STRIDE=.286


def step(s,side):
    k=int(s)
    if (k%2==0)!=(side>0):k+=1
    a=min(13,max(0,k-1))
    b=min(k+1,13)
    p=(s-k)if k<14 else 0.
    x=(a+(b-a)*smooth(p,0.,1.)-progress(s))*STRIDE/SCALE[0]
    return np.array([x,6.012+7.8*sin(pi*max(0.,p))**2,side*8.37])


def cue(parts,f):
    names={p["name"]:p for p in parts}
    world={};targets={}
    s=min(f/12,14.)
    a=smooth(f,153.,178.)
    u=smooth(f,191.,221.)
    l=smooth(f,201.,234.)
    tremor=sin(f*.753)*smooth(f,230.,248.)
    for b in parts:
        n=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        k=blend(b["keys"][2186],b["keys"][2360],u)
        if n in ("pelvis","sheathed"):
            k["p"]=(1.-u)*np.array([0.,54.35+1.94*sin(pi*s)**2,-.996*sin(pi*s)])+u*k["p"]
        if n in ("head","spine"):
            pitch=(-.224+.442*a-.99*l+.028*tremor)if n=="head"else(-.127+.207*a-.851*l+.021*tremor)
            r=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)@matrix(X,.136*sin(pi*l))
            k["q"]=quaternion(r@np.linalg.inv(parent[:3,:3]))
        if n.startswith("thigh"):
            sign=1. if n[-1]=="F"else -1.
            origin=(local_matrix(k)@parent)[3,:3]
            pos=step(s,sign)
            if f<168:legs(b,names,origin,pos,targets,sign,0.)
            else:brace(b,names,origin,pos,targets,sign*.113*u)
        if n.startswith("upper"):
            sign=1. if n[-1]=="F"else -1.
            origin=(local_matrix(k)@parent)[3,:3]
            pos=origin+np.array([6.3+5.*a+7.*sign*cos(pi*s),-26.+13.*a,sign*(5.+13.*a)])
            pos=(1.-l)*pos+l*np.array([36.+1.8*sign,13.+1.8*sign,15.1*sign])
            hands(b,names,origin,pos,targets)
        if n in targets:k["q"]=quaternion((targets[n]@np.linalg.inv(parent))[:3,:3])
        world[b["id"]]=local_matrix(k)@parent
        yield k


def files():return ["rokuro_steps.mot"]


def build(root):
    parts=rig("native_chara/town")
    rows=[[]for _ in parts]
    for f in range(301):
        for tr,k in zip(rows,cue(parts,f)):
            if tr and tr[-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            tr.append(k)
    (root/"rokuro_steps.mot").write_bytes(motion_bytes(parts,rows))


if __name__=="__main__":build(PROJECT/'resource/native_environment')
