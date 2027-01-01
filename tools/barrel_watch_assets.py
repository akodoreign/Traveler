"""Ukita watches in the courtyard. Shizue looks down and checks the water."""
from math import sin, cos, pi
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh, smdl, pm
from broken_shrine_assets import reach
from court_frames import TEX
from drop_soup_motion import local_matrix, matrix, quaternion, smooth, unit
from foe_fidgets import motion_bytes
from human_fit import motion
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from payroll_props import precise


def posture(f):
    # Use the full half-second for the first tilt, hold her eyes on the
    # water, then straighten and turn to the woman beside her.
    lean=smooth(f,9,47)-smooth(f,101,139)
    inspect=smooth(f,0,32)-smooth(f,104,135)
    return .067+.453*lean,.048*lean,.135+.408*inspect,.335*smooth(f,119,155)


def pose(parts,f):
    spine,yaw,neck,turn=posture(f)
    named={b["name"]:b for b in parts}
    world={}
    targets={}
    forms={}
    for b in parts:
        key=dict(b["keys"][2186])
        name=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        if name in ("head","spine"):
            v,h=(spine,yaw) if name=="spine" else (neck,turn)
            rot=matrix(Z,-v)@matrix(Y,h)
            key["q"]=quaternion((local_matrix(key)@parent)[:3,:3]@rot@parent[:3,:3].T)
        if name.startswith("upper"):
            s=1 if name[-1]=="F" else -1
            u=smooth(f,9,52)-smooth(f,98,140)
            wrist=np.array([5.+17.*u,63.-3.7*u,s*(21.-u)])
            fingers=np.array([.14+.142*u,-1.,-.113*s])
            forms[name[-1]]=orientation(unit(fingers),unit(np.array([.11,0.,s])))
            reach(b,named,(local_matrix(key)@parent)[3,:3],wrist,targets,np.array([-.86,-.33,s*.45]))
        if name in targets:key["q"]=quaternion((targets[name]@np.linalg.inv(parent))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            side=name[-1] if name.startswith("hand") else name[-2]
            q=forms[side]
            if name.startswith(FINGERS):
                q=matrix(X,(.106 if side=="F" else -.106)*int(name[-1]))@q
            key["q"]=quaternion(b["bind"][:3,:3]@q@parent[:3,:3].T)
        world[b["id"]]=local_matrix(key)@parent
        yield key


def stoop():
    parts=motion("native_chara/town")
    tracks=[[] for _ in parts]
    for f in range(161):
        for row,k in zip(tracks,pose(parts,f),strict=True):
            if row and np.dot(row[-1]["q"],k["q"])<0:
                k["q"]=-np.array(k["q"])
            row.append(k)
    return motion_bytes(parts,tracks)


def water():
    # At 50 degrees down, the andon's reflected side extends from the far
    # edge of the water to x = -0.49 + .156 + (.789-.395) / tan(50 deg).
    # Keep a sliver of sky between the two side rails and the water line.
    g=Mesh()
    def vertex(i,j,n,distance):
        a=(i+.5)*2*pi/n
        return np.array([distance*cos(a),j,distance*sin(a)])
    def sector(p,c):
        g.tris("ink",p,[(0,j,j+1) for j in range(1,len(p)-1)],[(0.,0.)]*len(p),col=c)
    for i in range(32):
        sector([(0.,0.,0.),vertex(i+1,0.,32,.2),vertex(i,0.,32,.2)],
               [(39,85,98),(24,54,71),(24,54,71)])
    def bar(x,lo,hi,rise,color,width):
        sector([(x,.001+rise,lo),(x,.001+rise,hi),
                (x+width,.001+rise,hi),(x+width,.001+rise,lo)],color)
    for i in range(50):
        t=i/50
        x=-.172+.00325*i
        half=min(.14,(.192**2-x**2)**.5-.009)
        wave=.010*sin(i*.96)+.002*sin(.51*i)
        c=np.array([182,127,62])*(.968+.032*sin(i*.57))
        if i in (8,9,40,45):c*=.55
        if i>=47:c*=.39
        bar(x,-half+wave,half+wave,0.,c,.0032)
        for k in [-1,1]:
            z=k*half+wave
            bar(x,z-.005,z+.005,.001,(61,49,46),.0032)
        # The reflection retains the lantern's ribs, without a ghost's face.
        bar(x,wave-.006,wave+.005,.001,(82,53,34),.0032)
    return g


def ripple():
    g=Mesh()
    for a,b in [(0.,1.21),(1.65,3.62),(3.83,4.54),(5.05,5.93)]:
        loc=[]
        faces=[]
        for j in range(21):
            angle=a+(b-a)*j/20.
            for sign in (-1.,1.):
                r=.179+.0018*sign*(.15+.85*sin(j*pi/20.))
                loc.append((cos(angle)*r,0.,sin(angle)*r))
            n=2*j
            if j:faces.extend(((n-2,n,n+1),(n+1,n-1,n-2)))
        g.tris("ink",loc,faces,[(0.,0.)]*len(loc),col=(144,199,192))
    return g


def build(root):
    root.mkdir(exist_ok=True,parents=True)
    for tag,model in (("barrel_mirror",water()),("barrel_ripple",ripple())):
        data,low,high=smdl(precise(model),["ink"])
        (root/(tag+".mdl")).write_bytes(data)
        (root/(tag+".pm")).write_text(pm(tag,low,high,[("ink",.58,TEX["ink"])]),encoding="utf8",newline="\n")
    (root/"barrel_look.mot").write_bytes(stoop())


if __name__=="__main__":
    build(Path(sys.argv[1]))
