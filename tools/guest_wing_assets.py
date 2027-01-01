"""Nagai's collapse in the guest wing. Keep the L_matsu field costume fitted."""
from pathlib import Path
from math import sin
import sys
import numpy as np

from chapel_cry_assets import hands
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from foe_fidgets import motion_bytes
from human_fit import motion
from kitsuki_hands import X,Z,FINGERS,orientation


def collapse(parts,f):
    knees=smooth(f,5.,36.)
    drop=smooth(f,29.,59.)
    reach=smooth(f,36.,67.)
    grief=smooth(f,53.,70.)*(.5+.36*sin(.279*f)+.14*sin(.994*f))
    tilt=.103+.176*knees+.471*drop+.079*grief
    headangle=.087+.17*drop+.073*grief
    which=round(126.-83.*knees)
    world={}
    named={b["name"]:b for b in parts}
    solved={}
    row=[]
    for b in parts:
        name=b["name"]
        p=world.get(b["parent"],np.eye(4))
        k=dict(b["keys"][which])
        if name in ("spine","head"):
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,-(tilt if name=="spine" else headangle))
            k["q"]=quaternion(rot@np.linalg.inv(p[:3,:3]))
        if name.startswith("upper"):
            shoulder=(local_matrix(k)@p)[3,:3]
            s=1. if name=="upperF" else -1.
            face=named["head"]
            head=np.linalg.inv(face["bind"])@world[face["id"]]
            palm=np.array([8.673-.178*s,99.7,4.12*s,1.])@head
            target=(shoulder+np.array([9.+7.*knees,-27.,s*6.]))*(1.-reach)+palm[:3]*reach
            hands(b,named,shoulder,target,solved,0.)
        if name in solved:k["q"]=quaternion((solved[name]@np.linalg.inv(p))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            side=name[-1] if name.startswith("hand") else name[-2]
            s=1. if side=="F" else -1.
            lift=np.array([-.245,.966,.013*s])@head[:3,:3]
            d=lift*reach+np.array([.22,-1.,-.06*s])*(1.-reach)
            rot=orientation(d,[-1.,1.,s*1.12])
            if name.startswith(FINGERS):
                rot=matrix(X,(.09+.05*reach)*int(name[-1])*s)@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(p[:3,:3]))
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}


def build(root):
    parts=motion("native_environment/chapel_rite")
    tracks=[[] for _ in parts]
    for f in range(155):
        pose,_=collapse(parts,f)
        for track,key in zip(tracks,pose,strict=True):
            key["q"]=np.asarray(key["q"])
            if track and track[-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            track.append(key)
    dst=Path(root)/"resource/native_environment"
    dst.mkdir(parents=True,exist_ok=True)
    (dst/"guest_nagai.mot").write_bytes(motion_bytes(parts,tracks))


if __name__=="__main__":
    build(sys.argv[1])
