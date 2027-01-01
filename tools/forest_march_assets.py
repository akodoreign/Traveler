"""Tiny offerings for the Shinomen waystone and two marching gaits."""
from math import cos,pi,sin
from pathlib import Path
from random import Random
import sys

import numpy as np

from borders.mesh import Mesh,pm,smdl
from broken_shrine_assets import orb,rod
from court_frames import TEX
from human_fit import matrix,mesh,motion
from payroll_props import box,plane,precise
from plain_ashes_assets import bank

RICE=(222,209,176)
RED=(106,26,19)
RIM=(163,80,35)
BLACK=(21,24,20)
BEAD=(26,131,94)


def offering(g):
    # A low, footed lacquer tray rests on the grass just before the plinth.
    for x in (-.131,.131):
        box(g,x,.065,0.,.027,.130,.142,(40,22,16))
        box(g,x,.009,0.,.036,.017,.151,RED)
    box(g,0.,.118,0.,.279,.022,.116,RED)
    box(g,0.,.136,0.,.355,.012,.185,RED)
    for s in (-1.,1.):
        box(g,0.,.147,s*.09,.355,.011,.005,RIM)
        box(g,.175*s,.147,0.,.005,.011,.18,RIM)
    # A single rounded triangle of rice, tied with a strip of nori.
    rng=Random(172)
    for i in range(8):
        y=.151+i*.011
        radius=.065-i*.0058
        depth=.032-i*.0016
        orb(g,-.062,y,.003,radius,.012 if i else .009,depth,RICE)
        for n in range(24):
            phase=2*pi*(n+rng.random()*.7)/24.
            x=-.062+cos(phase)*radius
            z=.003+sin(phase)*depth
            orb(g,x,y+rng.uniform(-.003,.003),z,.0054,.0042,.0035,
                rng.choice([RICE,(242,237,217),(169,154,125),(199,180,146)]),sides=6,rings=4)
    for s in (-1,1):
        for n in range(2):
            x=-.087+n*.025
            z=.003+s*.0358
            plane(g,[(x,.143,z),(x+.025,.143,z),(x+.025,.181,z-.003*s),(x,.181,z-.003*s)],
                BLACK if n else (21,37,23))
    # A pierced jade bead on a short knotted cord. Hole faces the road.
    def sample(a,b):
        r=.0256+.024*cos(a)
        return .078+.51*r*cos(b),.1673+.51*r*sin(b),-.009+.024*sin(a)
    for i in range(24):
        for j in range(30):
            p=[sample(a*pi/12,b*pi/15) for a,b in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]]
            tone=(22,93,57) if 7<=i<=17 else (53,157,115) if (i+j)%12==2 else BEAD
            plane(g,p,tone)
    for i in range(19):
        def strand(j):
            t=j/18.
            return .078+.076*sin(pi*t),.145+.022*(1.-t)**4,-.034-.028*t+.017*sin(2*pi*t)
        rod(g,strand(i),strand(i+1),.0012,(191,141,61))
    rod(g,(.078,.167,-.034),(.078,.167,.027),.0011,(207,151,65))
    rod(g,(.078,.167,.027),(.128,.144,.036),.0014,(191,141,61))
    orb(g,.128,.145,.036,.004,.003,.004,(143,96,44))
    orb(g,.068,.180,-.026,.0023,.002,.0015,(183,231,189))


def sole(parts,body):
    mask=body.points[:,1]<18.
    pos=np.column_stack((body.points[mask],np.ones(mask.sum())))
    w=body.weights()[mask]
    return [(pos@np.linalg.inv(b["bind"]))*w[:,body.bones.index(b["name"]),None] for b in parts]


def step(parts,feet,cycle,f):
    # Keep the six absolute creature tracks. Carry the idle torso into the
    # shipped arm swing, with weight transferred between the two feet.
    seq=[]
    for b in parts:
        n=b["name"]
        k=dict(b["keys"][104+(0 if n.startswith("leg") else f)])
        p=np.array(k["p"])
        if n.startswith("leg"):
            t=((f+(32 if n=="leg1" else 0))%64)/32.
            u=min(1.,t)
            p[0]+=cycle/.016*(u*u*(3.-2.*u)-.25-.5*t)
            p[1]+=cycle/.016*.085*sin(u*pi)**2
        else:
            p[1]+=.65*sin(f*pi/32.)**2
            p[2]+=.92*sin(f*pi/32.)
        k["p"]=p
        seq.append(k)
    y=sum(P@matrix(k)[:,1] for P,k in zip(feet,seq))
    shift=.066-y.min()
    for k in seq:k["p"][1]+=shift
    return seq


def assets():
    g=Mesh()
    offering(g)
    data,lo,hi=smdl(precise(g),list(g.parts))
    yield "pilgrim_rest.mdl",data
    yield "pilgrim_rest.pm",pm("pilgrim_rest",lo,hi,[("ink",.79,TEX["ink"])]).encode()
    for kind,ep,cycle in (("goblin","EP110",.734),("ogre","EP118",1.063)):
        key="native_foe/"+ep
        parts=motion(key)
        assert len(parts)==6 and all(b["parent"]==-1 for b in parts)
        feet=sole(parts,mesh(key)[0])
        yield "forest_"+kind+".mot",bank(parts,(step(parts,feet,cycle,i) for i in range(65)))


if __name__=="__main__":
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    for key,data in assets():
        (out/key).write_bytes(data)
        print(key,len(data))
