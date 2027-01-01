"""Togawa and his falling beads at the ancestral altar."""
from math import pi,cos,sin
from pathlib import Path
import sys
import numpy as np

from borders.mesh import Mesh
from broken_shrine_assets import orb
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from foe_fidgets import motion_bytes
from human_fit import motion, skin, mesh
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from river_charge_assets import art
from drop_soup_motion import aim, unit
def hands(b,named,shoulder,target,solve,h):
    s=b["name"][-1]
    fore=named["fore"+s]; hand=named["hand"+s]
    a=np.linalg.norm(fore["bind"][3,:3]-b["bind"][3,:3])
    c=np.linalg.norm(hand["bind"][3,:3]-fore["bind"][3,:3])
    axis=unit(target-shoulder)
    length=np.clip(np.linalg.norm(target-shoulder),abs(a-c)+.01,a+c-.01)
    along=(a*a+length*length-c*c)/(2.*length)
    pole=np.array([-.42,-.78+1.49*h,np.sign(shoulder[2])])
    pole=unit(pole-axis*(pole@axis))
    elbow=shoulder+axis*along+pole*np.sqrt(a*a-along*along)
    solve[b["name"]]=aim(b,fore,shoulder,elbow)
    solve[fore["name"]]=aim(fore,hand,elbow,shoulder+axis*length)

PRIEST=np.array([1.045,.916,1.045])*.01125


def prayer(parts,f):
    slip=smooth(f,18.,34.)
    fall=smooth(f,30.,83.)
    hand=smooth(f,2.,20.)-smooth(f,36.,72.)
    head=smooth(f,32.,69.)
    tilt=.146-.118*hand+1.576*fall
    world={}
    named={b["name"]:b for b in parts}
    solved={}
    row=[]
    for b in parts:
        name=b["name"]
        p=world.get(b["parent"],np.eye(4))
        k=dict(b["keys"][2360])
        if name=="pelvis":
            k["p"]=np.array(k["p"])+[0.,3.99,0.]
        if name in ("spine","head"):
            rot=(local_matrix(k)@p)[:3,:3]
            if name=="spine":rot=rot@matrix(Z,-tilt)
            else:rot=rot@matrix(Z,-.08+.223*hand-.125*head)@matrix(X,-1.08*head)
            k["q"]=quaternion(rot@np.linalg.inv(p[:3,:3]))
        if name.startswith("upper"):
            shoulder=(local_matrix(k)@p)[3,:3]
            if name=="upperF":
                target=np.array([20.+15.*slip+7.*fall,29.-11.*slip-13.7*fall,12.+12.*slip])
            else:
                target=np.array([16.-2.28*hand+18.*fall+5.7*(smooth(f,31.,45.)-smooth(f,55.,68.)),27.+19.5*hand-23.84*fall,-10.+5.*hand-15.*fall])
            hands(b,named,shoulder,target,solved,fall)
        if name in solved:k["q"]=quaternion((solved[name]@np.linalg.inv(p))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            side=name[-1] if name.startswith("hand") else name[-2]
            s=1. if side=="F" else -1.
            d=np.array([1.-1.21*hand*(s<0),-.35-.013*fall+.079*fall*(s<0)+1.18*hand*(s<0),s*(.537*fall-.34)-.11*hand*(s<0)])
            rot=orientation(d,[0.,.8,.55*s])
            if name.startswith(FINGERS):
                curl=.129+.13*(1.-slip) if side=="F" else .112+.071*hand
                rot=matrix(X,curl*int(name[-1])*s)@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(p[:3,:3]))
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}


def bank(parts):
    tracks=[[] for _ in parts]
    for f in range(84):
        pose,_=prayer(parts,f)
        for track,key in zip(tracks,pose):
            key["q"]=np.asarray(key["q"])
            if track and track[-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            track.append(key)
    return motion_bytes(parts,tracks)


def strand():
    g=Mesh()
    silk=(176,58,35)
    wood=[(113,43,29),(136,62,33),(88,35,23),(125,48,23)]
    pts=[(.067*cos(2*pi*i/27.),0.,.059*sin(2*pi*i/27.)) for i in range(27)]
    for i,(x,y,z) in enumerate(pts):
        g.tube("ink",(x,y,z),pts[i-1],.00135,6,col=silk)
        tone=wood[i%4] if i%9 else (209,147,63)
        orb(g,x,y,z,.00665,.00665,.00665,tone,sides=14,rings=8)
    # Knot and fine trailing red silk, all resting on the same boards.
    g.tube("ink",(-.069,-.001,0.),(-.084,-.002,0.),.0023,7,col=silk)
    orb(g,-.083,-.0017,0.,.0058,.0048,.0058,(219,133,56),sides=16,rings=10)
    for j in range(11):
        c=(134+j*6,38+j*2,21+j)
        p=(-.084,-.003,0.)
        for i in range(1,7):
            q=(-.084-.0095*i+.0023*sin(j*i),-.0057,.0039*sin(i*.65)+i*(j-5.)*.00054)
            g.tube("ink",p,q,.00092,6,col=c)
            p=q
    return g


def build(root):
    dst=Path(root)/"resource/native_environment"
    dst.mkdir(parents=True,exist_ok=True)
    (dst/"togawa_prayer.mot").write_bytes(bank(motion("native_chara/town")))
    art(dst,"togawa_beads",strand())


if __name__=="__main__":
    build(sys.argv[1])
