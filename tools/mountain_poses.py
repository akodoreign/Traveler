"""The warrant, Ashimita's ear and hand, and the Snake elder's bow."""
from math import pi
import numpy as np
from court_frames import PROJECT
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands

X=np.array([1.,0.,0.])
Y=np.array([0.,1.,0.])
Z=np.array([0.,0.,1.])

def motion():
    rig=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    byname={b["name"]:b for b in rig}
    tracks=[[]for _ in rig]
    for i in range(260):
        shot,step=divmod(i,90)
        t=smooth(step,4,69)
        heed=smooth(step,0,26)*(1.-smooth(step,47,79))
        point=smooth(step,40,72)
        bow=smooth(step,5,47)*(1.-.31*smooth(step,61,78))
        def wrist(s):
            if shot==0:
                # Left elbow forward, right wrist directly beneath the lantern bail.
                return (22.,73.+28.*t,22.) if s>0 else (19.,75.+7.*t,-25.)
            if shot==1:
                if s>0:return (10.-9.3*heed,68.+32.*heed,14.-3.8*heed)
                return (9.+1.4*point,65.+23.*point,-14.-25.*point)
            return (7.+21.*bow,66.+2.*bow,16.*s)
        world={}
        targets={}
        for j,b in enumerate(rig):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2186],0.)
            side=1. if n.endswith("F") or n[-2:-1]=="F" else -1.
            if n in ("head","spine"):
                head=n=="head"
                if shot==0:
                    lean=.062*(1.-t);turn=.392*(t-.64);roll=0.
                elif shot==1:
                    lean=.122*heed;turn=-.319*heed+.743*point;roll=.38*heed
                else:
                    lean=.931*bow;turn=0.;roll=0.
                r=(local_matrix(key)@parent)[:3,:3]
                r=r@matrix(Z,-lean*(.305 if head else .695))
                if head:r=r@matrix(Y,turn)@matrix(X,roll)
                key["q"]=quaternion(r@np.linalg.inv(parent[:3,:3])/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                hands(b,byname,shoulder,np.array(wrist(side)),targets)
            if n in targets:key["q"]=quaternion((targets[n]@np.linalg.inv(parent))[:3,:3])
            if shot<2 and n.startswith(("hand","index","middle","little","thumb","ring")):
                finger=n[:-2]
                joint=int(n[-1])-1 if n[-1].isdigit()else 0
                if shot==0:
                    orient=matrix(Z,pi*.5)@matrix(X,side*pi*.5)
                    curl=(.53,1.34,2.26)[joint]
                elif side>0:
                    orient=matrix(Z,pi*(.148+.852*heed))@matrix(Y,-.232*heed)
                    curl=.132+.085*joint
                else:
                    orient=matrix(Z,.667+.827*point)@matrix(Y,1.19*point)
                    curl=(.632,1.548,2.45)[joint] * (1.-.997*point if finger=="index"else 1.)
                if finger=="thumb":curl=.183
                local=matrix(X,side*curl)if n.startswith(("index","middle","little","thumb","ring"))else np.eye(3)
                key["q"]=quaternion(b["bind"][:3,:3]@local@orient@np.linalg.inv(parent[:3,:3]))
            if tracks[j] and tracks[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            tracks[j].append(key)
            world[b["id"]]=local_matrix(key)@parent
    return motion_bytes(rig,tracks)

def build(root):write(root/"court_jade_mountain.mot",motion())
if __name__=="__main__":build(PROJECT/"resource/native_environment")
