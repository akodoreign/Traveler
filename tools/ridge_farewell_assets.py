"""Yosai counts off the joke, waves once, pivots and follows the west road."""
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from human_fit import motion, table
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from root_walk import legs
from valley_hands import turn


SIZE=.01125*np.array(table("native_chara/roster.json")["side_yosai"]["proportions"])*[1.14,1.,1.14]
START, WALK, END = 93, 147, 231
HEADING, CORNER = 1.226, 3.196
SOLE = 5.997
STEP = .461


def feet(f):
    # Pivot in short steps. Both feet face the west road before walking.
    t=max(0.,min(6.,(f-START)/9.))
    j=min(5,int(t))
    u=t-j
    data=[]
    for side in (-1,1):
        swing=side==(-1 if j%2==0 else 1)
        a=max(0,j-1 if swing else j)
        b=min(5,j+1 if swing else j)
        data.append((a+(b-a)*smooth(u,0.,1.))*.2)
    yaw=.5*(data[0]+data[1])*CORNER
    s=max(0.,min(6.,(f-WALK)/14.))
    k=min(5,int(s))
    v=s-k
    contacts={}
    for i,side in enumerate((-1,1)):
        angle=CORNER*data[i]-yaw
        advance=side==(-1 if not k%2 else 1)
        x=(max(k-1,0)+smooth(v,0.,1.)*(2. if k else 1.) if advance else k)*STEP
        lift=(.075*sin(pi*v)**2 if advance else 0.)+(.043*sin(pi*u)**2 if i==j%2 else 0.)
        contacts[side]=np.array([.074*side*sin(angle)+x,lift,.074*side*cos(angle)]),angle
    return yaw+HEADING,contacts


def stride(f):
    return .5*sum(v[0][0] for v in feet(f)[1].values()) if f>=WALK else 0.


@lru_cache(None)
def parts():
    source=motion("native_chara/town")
    return source,{b["name"]:b for b in source}


def pose(f,witness=False):
    source,named=parts()
    world,goals={},{}
    yaw,ankles=feet(f)
    walk=f>=WALK
    swing=sin(pi*(f-WALK)/14.) if walk else 0.
    gesture=smooth(f,7.,26.)-smooth(f,68.,88.)
    nod=smooth(f,2.,13.)-smooth(f,17.,28.)+.47*(smooth(f,73.,88.)-smooth(f,92.,111.))
    glance=smooth(f,28.,38.)-smooth(f,49.,64.)
    tip=sin((f-29.)*pi/18.)*(smooth(f,23.,34.)-smooth(f,55.,67.))
    bow=.158*nod+.041*(1.+swing**2)
    pitch=.137*nod-.045*glance
    look=.174*glance-.23*(smooth(f,89.,102.)-smooth(f,108.,129.))
    shift=.015*swing
    root=stride(f)
    height=58.82-.7*abs(swing)
    for side,(p,_) in ankles.items():
        spread=((p[0]-root)/SIZE[0])**2+((p[2]-shift)/SIZE[2]-5.5*side)**2
        height=min(height,SOLE+p[1]/SIZE[1]+np.sqrt(52.98**2-spread))
    if witness:
        bow=.074*nod
        pitch=.107*nod
        look=-.095*glance
        gesture=swing=0.
    for b in source:
        n=b["name"]
        k=dict(b["keys"][2186])
        parent=world.get(b["parent"],np.eye(4))
        side=1 if n.endswith("F") else -1
        if not witness:
            if n in ("pelvis","sheathed"):
                k["p"]=np.array([0.,height,shift/SIZE[2]])
            if n.startswith("thigh"):
                target=(ankles[side][0]-X*root)/SIZE+Y*SOLE
                legs(b,named,(local_matrix(k)@parent)[3,:3],target,goals,side,0.)
            if n.startswith("skirt") and n.endswith("a"):
                phase=(ankles[1][0][0]-ankles[-1][0][0])/STEP
                u=int(n[-2])*pi/4.
                fold=.164*abs(phase)*cos(u)+.197*phase*sin(u)
                rot=(local_matrix(k)@parent)[:3,:3]@matrix(Z,fold)@parent[:3,:3].T
                k["q"]=quaternion(rot/np.array(k["s"])[:,None])
        if n in ("spine","head"):
            rot=matrix(Z,-bow if n=="spine" else -pitch)
            if n=="head":rot=rot@matrix(Y,look)
            k["q"]=quaternion((local_matrix(k)@parent)[:3,:3]@rot@parent[:3,:3].T)
        if n.startswith("upper"):
            wrist=np.array([4.6+6.*bow-6.51*side*swing,62.+2.2*abs(swing),17.6*side])
            if side<0:
                wrist+=gesture*(np.array([18.9,95.8+1.3*tip,-22.2+2.*tip])-wrist)
            reach(b,named,(local_matrix(k)@parent)[3,:3],wrist,goals,np.array([-.43,-1.,.43*side]))
        if n in goals:
            local=goals[n][:3,:3]
            if n.startswith("foot"):local=local@matrix(Y,ankles[side][1])
            k["q"]=quaternion(local@parent[:3,:3].T)
        if n.startswith(("hand",)+FINGERS):
            sign=side if n.startswith("hand") else (1 if n[-2]=="F" else -1)
            wave=gesture if sign<0 else 0.
            rest=orientation([.23,-1.,0.],[0.,0.,1.])
            salute=orientation([.092,1.,.426*tip],[1.,0.,-.286])
            rot=turn(rest,salute,wave)
            if n.startswith(FINGERS):
                curl=.191-wave*.158
                if n.startswith("thumb"):curl=.052
                rot=matrix(X,sign*int(n[-1])*curl)@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@parent[:3,:3].T)
        world[b["id"]]=local_matrix(k)@parent
        yield k


def build(dst):
    dst.mkdir(exist_ok=True,parents=True)
    rows=[list(pose(f)) for f in range(END+1)]
    rows.extend(list(pose(f,True)) for f in range(START+1))
    (dst/"ridge_parting.mot").write_bytes(bank(parts()[0],rows))


if __name__=="__main__":
    build(Path(sys.argv[1]))
