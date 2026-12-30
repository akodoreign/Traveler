"""Scales and the Naga scout's nod at the edge of Shinomen Mori."""
from math import pi,cos,sin
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from human_fit import read
from motfile import load
from payroll_props import precise
from quarry_motion import blend

PEARL=(175,211,178)
IVORY=(223,230,186)
BRONZE=(182,114,56)
RUST=(105,63,38)
GREY=(61,83,67)
MOSS=(80,94,41)
LOAM=(95,72,54)

def scales():
    g=Mesh()
    for x,z,r,a in [(-.081,.041,.088,-.25),(.105,-.056,.086,.6),(-.169,-.142,.076,-.83),(.222,.17,.077,.25)]:
        def p(i,j):
            f=(j-5)/5
            w=sin(pi*(i*.089+.051))**.86
            u=.862*r*w*f
            v=(i-5)*r*.223
            return (x+u*cos(a)-v*sin(a),.004+.013*w*(1.-.9*f*f),z+v*cos(a)+u*sin(a))
        for i in range(10):
            for j in range(10):
                col=(IVORY if j in (4,5)else PEARL)if j in range(1,9)else BRONZE
                if i==9 or i==0:col=RUST
                q=[p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1)]
                g.quad("ink",q,col=col)
                g.quad("ink",q[::-1],col=col)
        for i in (2,4,6,8):
            for j in (0,6):
                v=p(i,j+1)
                w=p(i+1,5)
                line(g,v,w,.0015,IVORY)
    return g

def furrow():
    g=Mesh()
    for side in (-1,1):
        for k in (0,1):
            for i in range(24):
                def p(n,dx):
                    z=-1.8+.15*n
                    x=side*(.422+.020*cos(.49*n))+.164*sin(.18*n)+(-.186 if k==0 else .186)+dx
                    return x,.009+.003*cos(.6*n),z
                t=(1.-abs(12-i)/13.)*.094
                a=p(i,0)
                b=p(i+1,0)
                line(g,a,b,.009+.007*cos(.52*i)**2,(LOAM,MOSS,GREY)[(k+i)%3])
                if i%4==0:
                    line(g,b,p(i+.7,t*side),.006,MOSS)
    return g

def regard():
    with TemporaryDirectory() as d:
        f=Path(d)/"scout.mot"
        f.write_bytes(read("resource/native_foe/EP107.mot"))
        parts=load(f)["parts"]
    assert all(b["parent"]==-1 for b in parts)
    rows=[[]for _ in parts]
    for frame in range(91):
        nod=smooth(frame,12,43)*(1.-smooth(frame,53,84))
        look=smooth(frame,0,15)-smooth(frame,68,89)
        for i,b in enumerate(parts):
            k=blend(b["keys"][0],b["keys"][0],0.)
            if b["name"]=="head":
                r=local_matrix(k)[:3,:3]@matrix(np.array([0.,1.,0.]),.107*look)
                r=r@matrix(np.array([0.,0.,1.]),-.32*nod)
                k["q"]=quaternion(r/np.array(k["s"])[:,None])
                k["p"]=np.array(k["p"])+np.array([1.9,-1.36,0.])*nod
            if rows[i] and rows[i][-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            rows[i].append(k)
    return motion_bytes(parts,rows)

def build(root):
    for tag,fn in {"scales":scales,"furrow":furrow}.items():
        save(root,"watch_"+tag,precise(fn()))
    write(root/"watch_naga.mot",regard())

if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
