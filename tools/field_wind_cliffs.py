"""Recessed stone courses behind the open seams in the northern wind pass.

Run after field_wind_gate. A single continuous cut of matching local sandstone
fills the gaps between the exposed cliff faces, behind their original slopes.
The wall ends inside solid ground, north of the door and all playable cells.
"""
import argparse
import json
from math import cos, sin
from random import Random

import numpy as np

from field_furniture import ENV, Mesh, TEXTURE
from field_surface import fine_furniture

TEXTURE["windpass"] = "rs1_detail_rock.png"
NAME = "field_wind_cliffs"
ROW = [NAME,40.5,2.,12.,1.,0.]


def build():
    rng=Random(410)
    m=Mesh()
    # From the first level spur to the last flat shoulder, follow the
    # natural joints. The lower wall is recessed and the crown rolls back.
    xs=[-28.]
    while xs[-1]<27.:
        xs.append(xs[-1]+rng.uniform(.38,.76))
    levels=[(-.14,.16),(1.82,.21),(2.73,.22),(3.31,.18),(4.72,.14),
            (5.2,.18),(5.62,.22),(5.96,.45),(6.497,.74),(7.143,.941),(7.35,1.22),(7.14,1.57),(6.41,2.96),(6.51,4.31),(6.38,5.62),
            (6.47,6.95),(6.38,7.71),(5.15,7.81)]
    columns=[]
    for i,x in enumerate(xs):
        thrust=.052*sin(.87*x)+.025*cos(3.197*x)+rng.uniform(-.028,.028)
        col=[]
        for j,(y,z) in enumerate(levels):
            dx=.064*sin(x*1.02+y*.8)+rng.uniform(-.025,.025)
            dy=(.037*sin(x*1.73+j*.3)+rng.uniform(-.039,.039)) if j<7 else .115*sin(x*.963)+.066*cos(x*1.93)+rng.uniform(-.039,.039)
            # Tuck each end into the continuous plateau beyond the ravine.
            bevel=min(1.,(x-xs[0])*.98,(xs[-1]-x)*.98)
            if j>=7:
                dy=(min(y,5.74)-y)*(1.-bevel)+dy*bevel
            col.append([x+dx,y+dy,z+thrust+rng.uniform(-.021,.021)])
        columns.append(col)
    for L,R in zip(columns,columns[1:]):
        var=rng.uniform(.93,1.05)
        for j in range(len(levels)-1):
            t=var*(.87+.014*j+rng.uniform(-.014,.014))
            pts=np.array([L[j],L[j+1],R[j+1],R[j]])
            axes,offset=([0,2],[40.5,12.]) if 9<=j<16 else ([0,1],[40.5,2.])
            uv=(pts[:,axes]+offset)*(.303,-.303)
            for order in ([0,1,2],[2,3,0]):
                m.tris("windpass",pts[order],[(0,1,2)],uv[order],np.array([158.,119.,77.])*t)
    # The western horizon is a separate pair of open borders in bdr_M410.
    # Stitch the published crest samples across the 297 mm overhang,
    # including the underside seen from below in the west approach shot.
    inner=[(5.,8.5234375),(6.,8.5078125),(7.,8.5078125),(8.,8.578125)]
    outer=[(4.3671875,8.5625),(5.8203125,8.5234375),(7.2734375,8.515625),(8.7265625,8.6328125)]
    verts=np.array([[x-40.5,y-2.,z] for edge,z in ((inner,8.),(outer,7.703125))
                    for x,y in edge])
    for order in [[0,4,5],[0,5,1],[1,5,6],[1,6,2],[2,6,7],[2,7,3]]:
        for sign in (-1,1):
            p=verts[order[::sign]]
            m.tris("windpass",p,[(0,1,2)],p[:,[0,2]]*(.303,-.303),(144,108,72))
    return m


def files(raw):
    db=json.loads(raw)
    row=db["M410"]
    poses=row["placements"]
    if row["terrain"]!="m410_cm_ground" or not any(p[0]=="field_wind_gate" for p in poses):
        raise ValueError("Recheck the wind gate first")
    if ROW not in poses:
        poses.append(ROW)
    if [p for p in poses if p[0]==NAME]!=[ROW]:
        raise ValueError("Duplicate wind pass")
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
        temp=dst.with_suffix(".windpass.tmp")
        with temp.open("xb") as output:
            output.write(data)
        temp.replace(dst)
