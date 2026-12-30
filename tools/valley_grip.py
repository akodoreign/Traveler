"""Two hands on a standard or sword, then two separate rope handles."""
from math import sin,pi
import numpy as np
from court_frames import PROJECT
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands

def motion():
    rig=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    byname={b["name"]:b for b in rig}
    tracks=[[]for _ in rig]
    worst=0.
    for i in range(3*60):
        shot,step=divmod(i,60)
        t=smooth(step,0,59)
        shield=shot==1
        def anchor(side):
            if shield:return np.array([17.+3.*t,67.+11.*t,side*(10.05+1.8)])
            center=86.+t if not shot else 79.5+7.7*t
            return np.array([16.+3.5*t,center+8.0*side,1.84*side])
        world={}
        targets={}
        for j,b in enumerate(rig):
            n=b['name']
            parent=world.get(b['parent'],np.eye(4))
            key=blend(b['keys'][2186],b['keys'][2186],0.)
            side=1. if n.endswith("F")or n[-2:-1]=="F"else -1.
            if n in ("head","spine"):
                nod=.21*(1.-t) if shield else .08*sin(t*pi)
                turn=.163*(1.-t) if shot!=2 else -.327+.075*t
                r=(local_matrix(key)@parent)[:3,:3]
                r=r@matrix(np.array([0.,0.,1.]),-(.78 if n=="head"else .22)*nod)
                if n=="head":r=r@matrix(np.array([.0,1.,.0]),turn)
                key['q']=quaternion(r@np.linalg.inv(parent[:3,:3])/np.array(key['s'])[:,None])
            if n.startswith('upper'):
                shoulder=(local_matrix(key)@parent)[3,:3]
                hands(b,byname,shoulder,anchor(side),targets)
            if n in targets:key['q']=quaternion((targets[n]@np.linalg.inv(parent))[:3,:3])
            if n.startswith(("hand","index","middle","little","thumb","ring")):
                # Rotate the neutral fingers over the grip. Each pair of palms
                # faces in, with the thumbs opposing the index fingers.
                knuckle=0.
                if n.startswith(("index","middle","little","ring")):
                    knuckle=(.49,1.41,2.32)[int(n[-1])-1]
                if n.startswith("thumb"):knuckle=(.25,.12,.08)[int(n[-1])-1]
                orient=b["bind"][:3,:3]@matrix(np.array([0.,0.,1.]),pi/2)
                orient=orient@matrix(np.array([0.,1.,0.]),side*knuckle)
                key["q"]=quaternion(orient@np.linalg.inv(parent[:3,:3]))
            if tracks[j] and tracks[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            tracks[j].append(key)
            world[b["id"]]=local_matrix(key)@parent
            if n in ("handF","handN"):
                worst=max(worst,abs(world[b['id']][3,:3]-anchor(side)).max())
    assert worst<.07,worst
    return motion_bytes(rig,tracks)

def build(root):write(root/"court_jade_grip.mot",motion())

if __name__=="__main__":build(PROJECT/"resource/native_environment")
