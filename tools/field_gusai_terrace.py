"""Seal the tear cut above the north shoulder of the Gusai stone terrace.
The folded slate abutment runs into the existing hillside. Rebuild this after
the stone windlass, without changing any of the terrain's walking cells.
"""
import argparse
import json
from math import cos, sin, pi
from random import Random

import numpy as np

from field_furniture import ENV, Mesh, TEXTURE
from field_surface import fine_furniture

TEXTURE["terrace"] = "gusai_green_slate.png"
NAME = "field_gusai_terrace"
ROW = [NAME,49.5,1.5,12.12,1.,0.]


def face(m,a,b,c,col):
    points=np.array([a,b,c])
    normal=np.cross(b-a,c-a)
    if np.linalg.norm(normal)<1e-7:
        raise ValueError("Thin rock")
    uv=np.delete(points,int(np.argmax(abs(normal))),axis=1)*(.45,-.45)
    m.tris("terrace",points,[(0,1,2)],uv,col)


def shoulder(m,rng,x,z,sx,sz,height,lean,tone):
    # Broken layers share the same strike but weather at different rates.
    k=10
    rim=[]
    start=rng.uniform(-.32,.32)
    for j in range(k):
        a=2*pi*j/k+start
        rim.append([sx*cos(a)*rng.uniform(.86,1.),sz*sin(a)*rng.uniform(.85,1.)])
    rings=[]
    for y,f,shift in ((-.11,.7,0.),(.49,.85,.18),(.66,1.,.6),(.89,1.,.95),
                      (.94,.93,1.),(1.,.71,1.)):
        level=[]
        for u,v in rim:
            e=f*rng.uniform(.96,1.02)
            ty=y*height+(.083*u-.113*v+rng.uniform(-.065,.065))*(.2+.8*f)
            inset=.72 if y<=.66 else 0.
            level.append(np.array([x+u*e+shift*lean+inset,ty,z+v*e]))
        rings.append(level)
    base=tone*np.array([.97,1.,.96])
    cap=np.array([x+lean,height+.055,z])
    for i in range(k):
        j=(i+1)%k
        for row,(a,b) in enumerate(zip(rings,rings[1:])):
            tint=base*(.77+.056*row+rng.uniform(-.044,.044))
            face(m,a[i],b[i],b[j],tint)
            face(m,a[i],b[j],a[j],tint)
        face(m,rings[-1][i],cap,rings[-1][j],base*1.043)


def build():
    m=Mesh()
    rng=Random(311)
    shoulder(m,rng,2.41,2.925,1.09,1.62,4.34,-.74,224)
    shoulder(m,rng,2.62,4.11,1.09,1.24,4.19,-.934,205)
    shoulder(m,rng,2.28,3.41,1.19,1.25,3.78,-.902,212)
    shoulder(m,rng,2.43,2.42,1.047,.82,3.13,-.71,185)
    return m


def files(raw):
    db=json.loads(raw)
    row=db["M311"]
    if row["terrain"]!="m311_cm_ground" or not row["portcullises"][0].get("windlass"):
        raise ValueError("Check the terrace gate first")
    poses=row["placements"]
    if ROW not in poses:
        poses.append(ROW)
    if [p for p in poses if p[0]==NAME]!=[ROW]:
        raise ValueError("Duplicate terrace shoulder")
    output=fine_furniture(NAME,build())
    return {"index.json":json.dumps(db,ensure_ascii=False,indent=2).encode(),**output}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    for name,data in files((ENV/"index.json").read_bytes()).items():
        dst=ENV/name
        if dst.exists() and dst.read_bytes()==data:
            continue
        if not args.apply:
            raise SystemExit("Rebuild "+name)
        temp=dst.with_suffix(".terrace.tmp")
        with temp.open("xb") as output:
            output.write(data)
        temp.replace(dst)
