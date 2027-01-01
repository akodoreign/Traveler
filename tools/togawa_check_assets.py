"""Investigate Togawa’s pulse without moving his sleeve, beads or body."""
from functools import lru_cache
from pathlib import Path
import sys

import numpy as np

from broken_shrine_assets import reach
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from foe_fidgets import motion_bytes
from human_fit import motion, table
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from quarry_motion import blend

BANK="native_environment/togawa_check"
KNEEL="native_environment/chapel_rite"
ROOT=np.array([10.795,19.005,9.302])
SCALE=.01125*np.array(table("native_chara/roster.json")["side_ijako"]["proportions"])
SPAN=70
# At yaw -pi/2 the native model's forward points west. The right arm
# reaches north toward the exposed pulse, beyond the end of the cuff.
# Ijako meets the last frame of the descending chapel motion, tests with
# two fingers, then looks up from the hand toward Togawa's throat.
WRIST=np.array([.407,.067,-.124])


@lru_cache(None)
def rig():
    parts=motion(KNEEL)
    return parts,{b["name"]:b for b in parts}


def act(f,goal=WRIST,errors=None):
    parts,named=rig()
    down=smooth(f,0.,29.)-.45*smooth(f,52.,69.)
    palm=smooth(f,3.,29.)-smooth(f,50.,69.)
    look=smooth(f,42.,63.)
    frames={}
    solve={}
    for bone in parts:
        n=bone["name"]
        parent=frames.get(bone["parent"],np.eye(4))
        start=bone["keys"][43]
        k=dict(start)
        if n in ("head","spine"):
            pitch=-0.742*down if n=="spine" else -.209*down-.181*look
            yaw=.048*down if n=="spine" else .297*down-.75*look
            target=(local_matrix(start)@parent)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            k["q"]=quaternion(target@parent[:3,:3].T)
        if n.startswith("upper"):
            at=(local_matrix(start)@parent)[3,:3]
            v=1. if n=="upperF" else -1.
            rest=SCALE*np.array([15.,26.,14.*v])
            if v<0:
                wrist=rest*(1.-palm)+goal*palm
                wrist[1]+=.041*palm*(1.-palm)
            else:
                wrist=rest+[.064*down,-.049*down,.012*down]
            reach(bone,named,at,wrist/SCALE,solve,[-.704,-.361,v*.71])
        if n in solve:
            k["q"]=quaternion((solve[n]@np.linalg.inv(parent))[:3,:3])
            k=blend(start,k,smooth(f,0.,11.))
        if n.startswith(("hand",)+FINGERS):
            side=n[-1] if n.startswith("hand") else n[-2]
            active=side=="N"
            rot=orientation([1.,-.344,0.],[0.,1.,0.])@matrix(X,-0.45) if active else orientation([1.,-.51,0.],[0.,0.,1.])
            if n.startswith(FINGERS):
                if active and n.startswith("index"):rot=rot@matrix(Z,-.176)
                amount=.013 if active and n.startswith(("index","middle")) else .37 if active else .116
                rot=matrix(X,(1 if side=="F" else -1)*amount*int(n[-1]))@rot
            k["q"]=quaternion(bone["bind"][:3,:3]@rot@parent[:3,:3].T)
            k=blend(start,k,smooth(f,0.,16.))
        frames[bone["id"]]=local_matrix(k)@parent
        if n=="handN" and errors is not None and 29<=f<=50:
            errors.append(np.linalg.norm(frames[bone["id"]][3,:3]*SCALE-goal))
        yield k


def bank(goal=WRIST):
    parts=rig()[0]
    tracks=[[] for b in parts]
    errors=[]
    for f in range(SPAN+1):
        for a,k in zip(tracks,act(f,goal,errors),strict=True):
            if a and np.dot(a[-1]["q"],k["q"])<0:k["q"]=-np.array(k["q"])
            a.append(k)
    return motion_bytes(parts,tracks),max(errors)


if __name__=="__main__":
    data,error=bank()
    assert error<.00055
    out=Path(sys.argv[1])/"togawa_check.mot"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(data)
    print(out,"maximum wrist error at contact",round(error*1000,4),"mm")
