"""Solve Shizue's hands beneath the original, full-sized Duty tablet."""
from pathlib import Path
from math import sin,pi
import numpy as np

from court_frames import PROJECT
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from human_fit import read
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands
import json

ORIGIN=8.943
FLOOR=2.032
UNDER=.0133
EDGE=.059
OFFSET=.169

def travel(frame):
    contact=smooth(frame,41,88)
    rise=smooth(frame,90,118)
    free=smooth(frame,104,151)
    lower=smooth(frame,146,204)
    # Slide the palms under the lower edge. Lift it clear before drawing it back.
    forward=.164+.181*contact-.121*free+.018*lower
    height=.626+.2537*contact+.033*rise-.187*lower
    width=.128+.041*contact
    return contact,free,lower,np.array([forward,height,width])

def motion():
    rig=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in rig}
    scale=.01125*np.array(json.loads(read("resource/native_chara/roster.json"))["trav_shizue"]["proportions"])
    rows=[[]for _ in rig]
    drift=[]
    for i in range(213):
        contact,free,lower,hand=travel(i)
        lean=.06+.192*contact-.227*free+.015*lower
        turn=.278*smooth(i,0,34)-.073*smooth(i,37,74)-.387*lower
        world={};goals={}
        for j,b in enumerate(rig):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2186],0.)
            if n in ("spine","head"):
                base=local_matrix(key)@parent
                rot=base[:3,:3]@matrix(np.array([0.,0.,1.]),-lean if n=="spine"else turn)
                key["q"]=quaternion(rot@np.linalg.inv(parent[:3,:3])/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                target=hand/scale
                if n.endswith("N"):target[2]*=-1
                hands(b,named,(local_matrix(key)@parent)[3,:3],target,goals)
            if n in goals:key["q"]=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
            if n in ("handF","handN"):
                side=1 if n=="handF"else -1
                up=np.array([[0.,0.,side],[-1.,0.,0.],[0.,-side,0.]])
                rotate=b["bind"][:3,:3]@up@matrix(np.array([0.,0.,1.]),-.117*(1.-contact))
                key["q"]=quaternion(rotate@np.linalg.inv(parent[:3,:3]))
            if n.startswith(("index","middle","little","thumb","ring")):
                key["q"]=quaternion((b["bind"]@np.linalg.inv(rig[b["parent"]]["bind"]))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            if n.startswith("hand")and i>=88:
                drift.append(abs(np.abs(world[b["id"]][3,:3]*scale)-hand).max())
            rows[j].append(key)
    assert max(drift)<.0011,max(drift)
    return motion_bytes(rig,rows)

def build(root):
    write(root/"lion_carry.mot",motion())

if __name__=="__main__":build(PROJECT/"resource/native_environment")
