"""Two tilted serving jars and two villagers lifting their lacquer bowls."""
from math import sin,cos,pi
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh,pm,smdl
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from court_frames import TEX
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from human_fit import motion
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from payroll_props import box,precise


# Innkeeper, porter, merchant. The server looks along -Z. Skeleton X is
# forward and local -Z is her right hand, toward the first villager.
ROLES=("side_innkeeper","side_porter","side_merchant")
SCALES=.01125*np.array([[.97,.933,.97],[1.04,.964,1.04],[1.105,1.012,1.035]])
OFFSETS=SCALES[:,1]*.429
N=183
RAD=.01555
GRIP=(.0465,.039)
TURN=1.26
YAW=.72
POLE=(0.,-.32)
WIDTH=(.06762,.06716)
TOP=.734
RIM=.084


def serve(f,side):
    t=f-(64 if side>0 else 0)
    up=smooth(t,3.,23.)-smooth(t,52.,70.)
    tilt=1.74*(smooth(t,9.,26.)-smooth(t,48.,63.))
    reach=.159+.09*up
    return np.array([reach,.925+.111*up,side*(.209+.048*up)]),tilt


def toast(f,j):
    t=f-(9 if j==2 else 0)
    return smooth(t,120.,148.)-smooth(t,160.,189.)


def center(f,j):
    return np.array([.289-.039*toast(f,j),.843+(.194 if j==1 else .226)*toast(f,j),0.])


def target(f,j,s):
    if j==0:
        loc,tilt=serve(f,s)
        turn=matrix(Y,s*TURN)@matrix(Z,-tilt)@matrix(Y,-s*YAW)
        pos=loc+[-GRIP[0],.0,s*GRIP[1]]@turn
        return pos,orientation([1.,0.,0.],[0.,0.,1.])@turn,.548,1.057
    turn=orientation([1.,-.167,.21*s],[0.,0.,1.])@matrix(X,.497*s)
    pos=center(f,j)+[-.00329,.02799,s*WIDTH[j-1]]
    return pos-SCALES[j]*([0.,-5.932,0.]@turn),turn,.218,.08


def pose(parts,f,j):
    named={b["name"]:b for b in parts}
    binds={b["id"]:b["bind"] for b in parts}
    mat,goals={},{}
    targets={side:target(f,j,sign) for side,sign in (("N",-1),("F",1))}
    eyes=smooth(f,2.,19.)-smooth(f,49.,77.)
    right=smooth(f,59.,85.)-smooth(f,121.,144.)
    yes=smooth(f,120.,135.)-smooth(f,135.,153.)
    up=toast(f,j)
    angle=.13+.07*(eyes+right) if not j else .089+.044*yes-.055*up
    nod=.122+.173*(eyes+right)-.14*up if not j else .089+.206*yes-.173*up
    turn=.399*(eyes-right)-.246*up if not j else (.472 if j==1 else -.63)*up
    keys=[]
    for b in parts:
        name=b["name"]
        parent=mat.get(b["parent"],np.eye(4))
        loc=b["bind"]@np.linalg.inv(binds.get(b["parent"],np.eye(4)))
        sc=np.sign(b["keys"][0]["s"])
        k=dict(p=loc[3,:3].copy(),s=sc,q=quaternion(loc[:3,:3]/sc[:,None]))
        if name in ("spine","head"):
            rot=(local_matrix(k)@parent)[:3,:3]@matrix(Z,-angle if name=="spine" else -nod)
            if name=="head":rot=rot@matrix(Y,turn)
            k["q"]=quaternion(rot@np.linalg.inv(parent[:3,:3]))
        if name.startswith("upper"):
            wrist=targets[name[-1]][0]-[0.,OFFSETS[j],0.]
            start=(local_matrix(k)@parent)[3,:3]
            if not j:reach(b,named,start,wrist/SCALES[j],goals,[*POLE,1. if name[-1]=="F" else -1.])
            else:
                # The villagers hold the cups from below. Bring the elbows
                # under the wrist so the forearm clears the hanging cloth.
                out=.211 if j==1 else .17
                reach(b,named,start,wrist/SCALES[j],goals,[-.2,-1.,out if name[-1]=="F" else -out])
        if name in goals:k["q"]=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            s=name[-1] if name.startswith("hand") else name[-2]
            _,rot,curl,thumb=targets[s]
            if name.startswith(FINGERS):
                if name.startswith("thumb"):curl=thumb
                rot=matrix(X,(-1. if s=="N" else 1.)*curl*int(name[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        mat[b["id"]]=local_matrix(k)@parent
        keys.append(k)
    world={b["name"]:mat[b["id"]] for b in parts}
    gap=max(np.linalg.norm(world["hand"+s][3,:3]*SCALES[j]+[0.,OFFSETS[j],0.]-p[0]) for s,p in targets.items())
    return keys,world,gap

INK=(36,28,31)
OAK=(125,71,44)
CEDAR=(179,112,59)
CLAY=(223,220,191)
RED=(162,47,28)
BLUE=(27,73,92)
GOLD=(228,168,65)
LIGHT=(253,201,109)
PALE=(239,229,185)


def jar():
    # The two ridges either side of the grip stop a wet hand slipping.
    g=Mesh()
    profile=[(0.,-.109,INK),(.032,-.109,BLUE),(.036,-.106,CLAY),
             (.041,-.097,BLUE),(.042,-.092,CLAY),(.043,-.073,BLUE),
             (.042,-.069,CLAY),(.04,-.063,CLAY),(.036,-.055,CLAY),
             (.026,-.047,BLUE),(.018,-.041,CLAY),(.017,-.036,GOLD),
             (RAD,-.033,CLAY),(RAD,.038,BLUE),(.017,.042,CLAY),
             (.016,.075,BLUE),(.019,.079,BLUE),(.019,RIM,CLAY),
             (.013,RIM,INK),(.013,.054,INK),(0.,.054,INK)]
    for i in range(28):
        for j,(_,_,color) in enumerate(profile[:-1]):
            face=[]
            for k,b in ((i,j),(i,j+1),(i+1,j+1),(i+1,j)):
                t=2*pi*k/28.
                radius,y,_=profile[b]
                face.append((sin(t)*radius,y,cos(t)*radius))
            g.quad("ink",face,col=color)
    return g


def stream():
    # One curved thread, local +Z away from the lip. Scale Y to the
    # changing surface and XZ at the first and last drops.
    g=Mesh()
    for j in range(13):
        a=j/13.
        b=(j+1)/13.
        g.tube("ink",(0.,-a*a,.034*a),(0.,-b*b,.034*b),
               .0049-.00172*a,12,(220,210,163) if j%3==1 else PALE,caps=False)
    return g


def fill():
    g=Mesh()
    g.tube("ink",(0.,-.0014,0.),(0.,0.,0.),.0517,32,(199,167,90))
    for i in range(15):
        a,b=i*.13,(i+1)*.13
        g.tube("ink",(.041*sin(a),.0001,.041*cos(a)),
               (.041*sin(b),.0001,.041*cos(b)),.0013,6,PALE)
    return g


def room():
    g=Mesh()
    # A low counter, a string of cash already on the tray and a folded
    # futon against the back wall of Pleasant Eaves' only common room.
    for i in range(-9,9):
        g.box("ink",-3.7,3.7,-.04,0.,.45*i,.45*(i+1),col=(161+i%3*8,104+5*(i%3),70))
        box(g,0.,0.,.45*i,7.4,.002,.009,OAK)
    for sign in (-1,1):
        rear=sign*3.46
        g.box("silk",-3.50,3.50,0.,3.22,rear-.04,rear+.04,col=(209,175,134))
        g.box("ink",rear-.04,rear+.04,0.,3.22,-3.42,3.42,col=(147,91,66))
        for i in range(-18,19):
            x=i*.187
            thick=.042 if i%4==0 else .012
            box(g,x,1.21,sign*3.396,thick,2.42,.046,OAK)
            box(g,sign*3.396,1.21,x,thick,2.42,.046,OAK)
        for i in range(11):
            box(g,0.,.451+.159*i,sign*3.384,6.92,.015,.021,OAK)
        for yy in (.274,2.232):
            g.box("ink",-3.43,3.43,yy-.16,yy+.16,sign*3.35-.044,sign*3.35+.044,col=OAK)
        for x in (-1.549,1.549):
            z=1.525*sign
            g.tube("ink",(x,1.588,z),(x,3.25,z),.009,8,INK)
            for j in range(11):
                y=1.168+.043*j
                width=.102+.06*sin(pi*j/10.)
                g.tube("ink",(x,y,z),(x,y+.043,z),width,20,RED if j in (0,10) else LIGHT)
                g.tube("ink",(x,y,z),(x,y+.006,z),width+.002,20,INK)
        box(g,sign*.345,.345,.002,.084,.69,.313,OAK)
        box(g,sign*.345,.06,.002,.115,.064,.461,CEDAR)
    for i in range(3):
        box(g,-.21,.073+.123*i,1.974,1.48,.123,.582,(57,95,102) if i!=1 else CLAY)
        box(g,-.21,.073+.123*i,1.681,1.42,.027,.006,(86,121,122) if i!=1 else CEDAR)
    box(g,0.,.619,0.,.737,.093,.104,CEDAR)
    for i,tone in enumerate(((155,92,50),(169,105,60),(163,94,52),(174,108,55))):
        start=-.252+.126*i
        g.box("ink",-.451,.451,.663,TOP,start,start+.126,col=tone)
        for j in range(1,7):
            v=start+.018*j
            u=-.44+.073*((i*33+j*13)%8)
            box(g,u+.155,TOP,v,.31,.0006,.0017,(148,84,44))
    box(g,0.,TOP-.011,0.,.909,.01,.511,GOLD)
    box(g,0.,TOP+.008,-.153,.239,.016,.133,INK)
    box(g,0.,TOP+.017,-.153,.229,.004,.124,RED)
    for i in range(10):
        x=.082-.018*i
        count=5
        for j in range(count):
            g.tube("ink",(x,TOP+.019+j*.003,-.156),(x,TOP+.022+j*.003,-.156),
                   .0087,14,(199,149,76) if (i+j)%2 else (218,172,75))
        box(g,x,TOP+.0346,-.156,.004,.0012,.004,OAK)
    return g


def assets():
    for name,make in [("round",room),("jar",jar),("stream",stream),("fill",fill)]:
        tag="eaves_"+name
        g=precise(make())
        data,lo,hi=smdl(g,list(g.parts))
        yield tag+".mdl",data
        yield tag+".pm",pm(tag,lo,hi,[(k,.28 if name!="round" else .8,TEX[k]) for k in g.parts]).encode()
    parts=motion("native_chara/town")
    rows=[]
    for j in range(3):
        for f in range(N):
            keys,_,miss=pose(parts,f,j)
            assert miss<.0001,(j,f,miss)
            rows.append(keys)
    yield "eaves_sake.mot",bank(parts,rows)


if __name__=="__main__":
    dst=Path(sys.argv[1])
    dst.mkdir(exist_ok=True,parents=True)
    for name,blob in assets():
        (dst/name).write_bytes(blob)
