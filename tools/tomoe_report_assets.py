"""Hida Tomoe's watch return and the unreported injury, after the Wall attack."""
from math import cos,pi,sin
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
import human_fit as h
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from river_charge_assets import art
from root_walk import legs
from wall_rites_assets import rod
from winter_hearing_assets import SCALE as COURT,foot


BANK="native_environment/tomoe_orders"
TOMOE=.01125*np.array(h.table("native_chara/roster.json")["side_tomoe"]["proportions"])
SCALE=(TOMOE,COURT["scout"])
LIFT=(.00442,-.00254)
CENTER=np.array([.359,.893,0.])
WIDTH=.117
GRIP=.041
BRACE=np.array([.11882,.992,-.154])
CLIPS=(("read",98),("honor",48),("wince",46),("steady",36),("no",40),("accept",47),("go",73))
INDEX={k:sum(n for _,n in CLIPS[:i]) for i,(k,_) in enumerate(CLIPS)}


def wrist(side,boss,f,t):
    if boss:
        return (CENTER+[-.0465,0.,side*(WIDTH+GRIP)],orientation(X,Z),.548,1.057)
    swing=cos(t*pi)*sin(pi*min(t,6.-t,.5))
    rest=np.array([.091-side*.057*swing,.812,.213*side])
    axis=np.array([.25,-.96,0.])
    palm=Z
    if side<0:
        rest=rest+(BRACE-rest)*f+np.array([.107,-.009,-.042])*sin(pi*f)
        axis=axis*(1.-f)+np.array([.322,.107,.941])*f+.695*sin(pi*f)*X
        palm=Z*(1.-f)+np.array([-.945,0.,.322])*f
    return rest,orientation(axis,palm),.151-.074*f,.344


def pose(k,i,last):
    parts,named=rig()
    boss=k=="read"
    scale=SCALE[int(not boss)]
    lift=LIFT[int(not boss)]
    u=i/last
    t=i/12. if k=="go" else 0.
    f=smooth(u,.107,.967) if k=="wince" else 1.-smooth(u,.013,.863) if k=="steady" else 0.
    nod=smooth(u,.099,.45)-smooth(u,.64,.971)
    tilt=.076*f
    glance=.219*f
    yaw=0.
    if boss:
        # Only the eyes and neck track down the columns. Shoulders and
        # the two wrists keep their natural span over the desk edge.
        tilt=.042+.003*sin(2*pi*u)
        glance=.316-.038*cos(2*pi*u)
        yaw=.114*sin(2*pi*u)
    elif k in ("honor","accept"):
        tilt=(.047 if k=="honor" else .118)*nod
        glance=(.111 if k=="honor" else .199)*nod
    elif k=="no":
        yaw=.163*sin(2*pi*u)*sin(pi*u)
        glance=-.058*nod
    elif k=="go":
        yaw=.053*cos(pi*t)
        tilt=.029
    hands=[wrist(s,boss,f,t) for s in (-1,1)]
    keys,world,aims=[],{},{}
    for b in parts:
        n=b["name"]
        key=dict(b["keys"][2186])
        p=world.get(b["parent"],np.eye(4))
        side=1 if n.endswith("F") else -1
        if k=="go":
            sway=cos(t*pi)
            if n in ("pelvis","sheathed"):
                key["p"]=np.array([0.,56.75+1.03*sway*sway,-.011*sway/scale[2]])
            if n.startswith("thigh"):
                ankle=foot(t,side,6.)/scale+Y*(6.018-.018*side)
                legs(b,named,(local_matrix(key)@p)[3,:3],ankle,aims,side,0.)
        if n in ("spine","head"):
            pitch=tilt if n=="spine" else glance
            spin=yaw if n=="head" else 0.
            rot=(local_matrix(key)@p)[:3,:3]@matrix(Z,-pitch)@matrix(Y,spin)
            key["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            guide=np.array([-.39,-.92,.237*side])
            if not boss and side<0:guide+=f*np.array([-.254,.41,-.45])
            target=(hands[int(side>0)][0]-lift*Y)/scale
            reach(b,named,(local_matrix(key)@p)[3,:3],target,aims,guide)
        if n in aims:key["q"]=quaternion((aims[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            s=1 if n[-1 if n.startswith("hand") else -2]=="F" else -1
            _,rot,curl,thumb=hands[int(s>0)]
            if n.startswith(FINGERS):
                bend=thumb if n.startswith("thumb") else curl
                rot=matrix(X,s*bend*int(n[-1]))@rot
            key["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(key)@p
        keys.append(key)
    return keys, {b["name"]:world[b["id"]] for b in parts}


def report():
    g=Mesh()
    paper=(229,211,174)
    red=(161,48,29)
    brass=(184,119,55)
    edge=(81,54,35)
    ink=(53,53,61)
    # Turned rollers are vertical and the sheet bows gently away from
    # the reader at its centre. Report markings are on the inner side.
    def page(x,y,raise_by=0.):
        return x,y,-.0164*(1.-(x/WIDTH)**2)+raise_by
    for i in range(24):
        x=WIDTH*(i/12.-1.)
        u=x+WIDTH/12.
        q=[page(x,-.080),page(u,-.080),page(u,.117),page(x,.117)]
        g.quad("ink",q,col=paper)
        g.quad("ink",q[::-1],col=(207,185,147))
    for s in (-1,1):
        x=s*WIDTH
        rod(g,(x,-.108,0.),(x,.140,0.),.016,edge,16)
        for y in (-.096,.124):
            rod(g,(x,y,0.),(x,y+.009,0.),.0168,brass,16)
        for y in (-.108,.136):
            rod(g,(x,y,0.),(x,y+.005,0.),.0169,ink,16)
    def trace(points,c=ink,r=.00075):
        for p,q in zip(points,points[1:]):
            rod(g,page(*p,.00085),page(*q,.00085),r,c,6)
    for j in range(5):
        y=.105-j*.023
        trace([(-.092+.019*i,y) for i in range(11)],brass,.00049)
    # Small tally groups and a vermilion stamp.
    for j in range(4):
        for k in range(4):
            x=-.084+.044*j
            y=.087-.023*k
            n=4 if j!=2 else k+1
            for t in range(n):
                start=x+t*.006
                trace([(start,y),(start+.002,y+.012)])
            if n==4:trace([(x-.001,y+.002),(x+.022,y+.011)])
    # A route marked outside the Wall and the gate watch posts.
    trace([(-.093,-.015),(-.06,-.014),(-.022,-.019),(.02,-.01),(.065,-.014),(.093,-.008)],ink,.0013)
    for x in (-.083,-.050,-.009,.031,.067):
        trace([(x,-.015),(x,-.005),(x+.012,-.005),(x+.012,-.015)],ink,.0012)
    trace([(-.081,-.063),(-.059,-.046),(-.037,-.048),(-.009,-.029),(-.005,-.004)],red,.0011)
    trace([(.054,-.065),(.083,-.065),(.083,-.037),(.054,-.037),(.054,-.065)],red,.002)
    for x in (.062,.069,.075):trace([(x,-.059),(x,-.044)],red,.0013)
    return g


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    art(folder,"tomoe_report",report())
    keys=(pose(k,i,n-1)[0] for k,n in CLIPS for i in range(n))
    (folder/"tomoe_orders.mot").write_bytes(bank(rig()[0],keys))


if __name__=="__main__":
    build(Path(sys.argv[1]))
