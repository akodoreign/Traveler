"""Burnt timbers, a crouching cat and the two faces of the cleft on M444."""
from functools import lru_cache
from math import atan2, cos, pi, sin
from pathlib import Path
from random import Random
import sys

import numpy as np

from borders.mesh import Mesh, pm, smdl
from broken_shrine_assets import orb, reach, rod
from court_frames import TEX
from drop_soup_motion import aim, local_matrix, matrix, quaternion, smooth, unit
from foe_fidgets import motion_bytes
from harbour_hands import SCALE, WIDTH
from human_fit import motion
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from payroll_props import box, plane, precise
from root_walk import legs

DARK=(29,22,20)
CHAR=(54,40,34)
SPLINTER=(128,76,46)
GREY=(128,113,97)
SKY=(136,156,175)
COAL=(203,74,26)
CREAM=(224,211,178)
OCHRE=(178,83,37)
ASH=.073
FLOOR=2.0185546875
PEASANT=.01125*np.array([.973,1.036,.973])
STEPS=104
SPAN=169
PIVOT=59.1875
GRIP=(.00694,.00605,.00734,.00512,.00734,.00546,.00425,.00555)


def rough(g,x,y,z,rx,ry,rz,color):
    orb(g,x,y,z,rx,ry,rz,color,sides=7,rings=5)


def ruin(g,x,z,h,w):
    box(g,x,h/2,z,w,h,w,DARK)
    for dx in (-.36,.17,.34):
        box(g,x+w*dx,h*.42,z-w*.501,.012,h*(.75-dx*.2),.006,CHAR)
    if h<.35:return
    for i in range(5):
        col=SPLINTER if i%2 else CHAR
        rod(g,(x-w*.42+i*.21*w,h-.022,z),(x-w*.41+i*.22*w,h+.081+.072*sin(8*i),z+.02),w*.078,col)


def hollow(g):
    rng=Random(2113)
    # The cat stays under a fallen sill on the right. A tongue of charred
    # plaster rests against its back, leaving the opening toward the road.
    for x,z,h,w in [(-.68,.44,.82,.154),(.54,.52,1.188,.18),(1.31,.44,.74,.157),(.53,-.306,.309,.105),
                    (1.142,-.306,.278,.106)]:
        ruin(g,x,z,h,w)
    box(g,.897,.206,-.018,.75,.412,.13,CHAR)
    box(g,.847,.377,-.274,.877,.119,.395,DARK)
    for x in (.53,1.142):box(g,x,.283,-.306,.108,.087,.108,CHAR)
    box(g,.847,.418,-.473,.878,.009,.004,SPLINTER)
    for i in range(7):
        box(g,-.134,.054+.093*i,.48,1.302,.087,.153,CHAR if i%2 else DARK)
    # A pocket of powdered grey ash rests on the roadside.
    # Granular charcoal on the scorched sill. Keep the fingertips clear.
    orb(g,-.126,.037,-.407,.348,.036,.219,(56,53,52))
    for _ in range(480):
        angle=rng.random()*2*pi
        r=rng.random()**.41
        x=-.126+.348*r*cos(angle)
        z=-.407+.219*r*sin(angle)
        y=.037+.036*(1.-r*r)**.5
        dr=rng.uniform(.005,.021)
        tint=rng.choice([(13,12,12),(88,83,86),(39,42,41),(21,22,19),(47,43,41)])
        if abs(x+.145)<.106 and -.487<z<-.345:
            plane(g,[(x-dr,y-.0004,z),(x,y-.0004,z+.011),(x+dr,y-.0004,z-.008)],tint)
        else:
            rough(g,x,y-.002,z,dr,.004+r*.004,dr*.77,tint)
    for x,z in ((-.44,-.407),(.08,-.342),(-.35,-.326),(.116,-.519)):
        rod(g,(x,.034,z),(x+.07,.056,z-.015),.012,DARK)
        rod(g,(x+.07,.056,z-.015),(x+.084,.06,z-.018),.01,COAL)
    for _ in range(122):
        x=rng.uniform(-.697,.351)
        z=rng.uniform(-.722,-.243)
        if abs(x+.136)<.24 and abs(z+.417)<.146:continue
        r=rng.uniform(.006,.053)
        rough(g,x,.009,z,r,r*.55,r*.68,rng.choice([GREY,CHAR,DARK,SPLINTER]))
    for x,z in ((-.41,-.346),(.187,-.523),(-.265,-.545),(.089,-.562)):
        rod(g,(x,.025,z),(x+.044,.015,z+.017),.007,COAL)


def kitten(g):
    # A ginger-and-white mouser, belly low and ears flattened outward.
    orb(g,0.,.092,.081,.089,.082,.15,OCHRE)
    orb(g,-.01,.114,-.036,.073,.098,.07,CREAM)
    for s in (-1.,1.):
        orb(g,s*.05,.022,-.089,.03,.022,.048,CREAM)
        rod(g,(s*.05,.028,-.077),(s*.046,.092,-.041),.024,CREAM)
        orb(g,s*.046,.068,-.044,.029,.052,.031,CREAM)
        orb(g,s*.069,.059,.152,.044,.059,.079,OCHRE)
    for i in range(17):
        def tail(j):
            a=j*pi/15.
            return .128*sin(a)+.038,.026+.011*cos(a),.135+.11*cos(a)
        rod(g,tail(i),tail(i+1),.017,CREAM if i>13 else (CHAR if i%3==0 else OCHRE))
    orb(g,0.,.156,-.087,.088,.081,.074,OCHRE)
    for s in (-1.,1.):
        ear=[(s*.032,.21,-.105),(s*.088,.259,-.074),(s*.081,.173,-.083)]
        plane(g,ear,OCHRE)
        plane(g,[(s*.046,.207,-.111),(s*.081,.246,-.084),(s*.075,.189,-.099)],(130,69,58))
        orb(g,s*.029,.133,-.146,.032,.027,.019,CREAM)
        orb(g,s*.036,.169,-.151,.015,.013,.008,(207,202,100))
        orb(g,s*.037,.169,-.158,.006,.011,.003,DARK)
        orb(g,s*.038,.174,-.161,.002,.002,.002,CREAM)
        for i in range(3):
            rod(g,(s*.021,.138-.004*i,-.165),(s*.112,.144-.016*i,-.183),.0011,CREAM)
            rod(g,(s*(.008+i*.012),.204,-.141+i*.005),(s*(.014+i*.014),.188,-.153+i*.003),.004,CHAR)
    orb(g,0.,.143,-.165,.012,.008,.007,DARK)


def cinders(g):
    rng=Random(745)
    for i in range(13):
        rough(g,rng.uniform(-.019,.019),rng.uniform(-.003,.004),rng.uniform(-.012,.012),
              .005,.006,.004,rng.choice((GREY,CHAR,SPLINTER)))


def crag(g,x,z,rx,rz,h,rng,tint):
    # A low, irregularly sheared flake with a horizontal seat at the top.
    base=[]
    top=[]
    for i in range(6):
        a=i*pi/3.+.17
        u,v=rx*cos(a)*rng.uniform(.79,1.12),rz*sin(a)*rng.uniform(.82,1.11)
        base.append((x+u,-.005,z+v))
        top.append((x+u*.53,h,z+v*.61))
    for i in range(6):
        j=(i+1)%6
        plane(g,[base[i],base[j],top[j],top[i]],tint)
    plane(g,top,tuple(c+6 for c in tint))


def fracture(g,side):
    # Flat contact surfaces along the split, broken strata toward the outside.
    rng=Random(644+side)
    shades=((26,29,38),(32,34,43),(40,36,39),(46,42,49),(32,34,35))
    rows=[]
    for j in range(17):
        row=[]
        for i in range(14):
            u=.149*i+(.0 if not i else rng.uniform(-.051,.049))
            y=j*.151-.026+rng.uniform(-.057,.053)+.049*sin(.857*i+side)
            if not j:y=-.042
            z=-.607-rng.uniform(.024,.083) if i else -.513-rng.uniform(.008,.064)
            row.append((side*u,y,z))
        rows.append(row)
    for j,(lo,hi) in enumerate(zip(rows,rows[1:])):
        for i in range(len(lo)-1):
            a,b,c,d=lo[i],lo[i+1],hi[i+1],hi[i]
            tint=shades[(i//4+j//2)%5]
            for tri in ((a,b,d),(b,c,d)) if (i+j)%2 else ((a,b,c),(a,c,d)):
                light=rng.uniform(.69,1.18) if i else rng.uniform(.39,.76)
                plane(g,tri,tuple(int(x*light) for x in tint))
            # Black fissures follow actual mesh edges, tapering to nothing.
            if rng.random()<.19:
                tip=np.array(d if i%2==0 else c)-.0018*Z
                root=np.array(a)-.0018*Z
                plane(g,[root,root+.009*X*side,tip],(9,8,13))
        a,b=lo[0],hi[0]
        plane(g,[a,b,(0,b[1],.74),(0,a[1],.74)],rng.choice(shades))
    for a,b in zip(rows[-1],rows[-1][1:]):
        plane(g,[a,b,(b[0],b[1],.74),(a[0],a[1],.74)],rng.choice(shades))


def cleft(g):
    box(g,0.,1.21,.761,5.12,3.88,.087,(12,11,18))
    box(g,0.,-.49,-.36,5.12,.98,3.,(24,22,22))
    rng=Random(71)
    for i in range(134):
        x=rng.uniform(-.55,1.1)
        z=rng.uniform(-1.22,.56)
        if abs(z+.317)<.135 and .126<x<.399:continue
        size=rng.uniform(.014,.085)
        crag(g,x,z,size,size*.68,size*rng.uniform(.26,.68),rng,rng.choice([DARK,CHAR,(36,37,46)]))
    # The lower nock sits on a high sliver of dark stone above the rubble.
    crag(g,.266,-.317,.112,.087,.22627,rng,(38,31,29))
    for s in (-1.,1.):
        crag(g,.266+s*.059,-.317,.055,.064,.255,rng,(30,28,34))


def body_size(i):
    return SCALE[i+1]*[WIDTH[i+1],1.,WIDTH[i+1]]


def draw(f):
    return smooth(f,127.,161.)


def wrist(f):
    # The near hand releases, closes around the grip, then draws up the bow.
    v=draw(f)
    return np.array([.201-.014*v,.207+.087*v,-.317-.012*v])


def phase(f,s):
    t=min(f/26.,4.)
    # Weight transfers to the other foot before drawing this one down.
    a=t if s<0 else t-1.
    travel=sum(smooth(a,j,j+1) for j in (0.,2.))
    return travel*2.-t,sin(pi*min(1.,a%2.))**2 if 0.<=a<4. else 0.


def descend(f):
    return .107*min(f/26.,4.)


@lru_cache(None)
def bones():
    base=motion("native_environment/guest_answer")
    return base,{b["name"]:b for b in base}


def climb(i,f):
    parts,named=bones()
    scale=body_size(i)
    goal={}
    world={}
    get=smooth(f,91.,124.)
    lift=draw(f)
    for b in parts:
        n=b["name"]
        p=world.get(b["parent"],np.eye(4))
        k=dict(b["keys"][0])
        if n in ("spine","head"):
            tilt=-.028 if n=="spine" else -.032+.052*get+.081*lift
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,tilt)
            if n=="head":rot=rot@matrix(Y,-.29-.111*get)
            k["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith(("upper","thigh")):
            s=1 if n[-1]=="F" else -1
            start=(local_matrix(k)@p)[3,:3]
            d,free=phase(f,s)
            if n.startswith("thigh"):
                ankle=np.array([43.3-3.4*free,PIVOT-12.2-.107*d/scale[1],s*10.2])
                legs(b,named,start,ankle,goal,s,1.)
            else:
                target=np.array([(6.1 if s<0 else 11.7)+.74*d,PIVOT+10.+d*3.,s*17.])
                if s<0:
                    target=(1.-get)*target+((wrist(f)+[0.,0.,-GRIP[i]])/scale+[-4.31,PIVOT,-1.86])*get
                    target[2]-=(4.2 if i in (6,0) else 6.2)*sin(pi*get)
                    target[0]-=5.6*sin(pi*get)
                forward=.28 if s>0 or i!=6 else -.072
                reach(b,named,start,target,goal,[forward,-1.,s*.37])
        if n in goal:k["q"]=quaternion((goal[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith("foot"):
            k["q"]=quaternion(b["bind"][:3,:3]@matrix(Z,pi*.5)@p[:3,:3].T)
        if n.startswith(("hand",)+FINGERS):
            s=1 if "F" in n else -1
            grip=get if s<0 else 0.
            rot=orientation([1.,-.51*(1.-grip),0.],[0.,0.,-s])
            if n.startswith(FINGERS):
                angle=.17+smooth(f,103.,119.)*(-.40 if n.startswith('thumb') else 0.)*grip
                if not n.startswith('thumb'):angle+=smooth(f,117.,126.)*(.31 if n.startswith('little') else .39)*grip
                rot=matrix(X,s*angle*int(n[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(k)@p
        yield k


def sift(f):
    parts=motion("native_environment/chapel_rite")
    named={b["name"]:b for b in parts}
    press=smooth(f,6,34)-smooth(f,58,89)
    turn=smooth(f,86,122)
    forw=smooth(f,34,58)
    by={}
    goal={}
    for b in parts:
        n=b["name"]
        p=by.get(b["parent"],np.eye(4))
        k=dict(b["keys"][43])
        if n in ("head","spine"):
            tilt=-.77*press if n=="spine" else -.29-.19*press+.54*turn
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,tilt)@matrix(Y,-.36*turn)
            k["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            start=(local_matrix(k)@p)[3,:3]
            s=1 if n[-1]=="F" else -1
            xy=np.array([.211,.273,.15*s])
            if s==-1:
                # The edge of the cupped hand grazes the ash as the palm
                # rolls upward. Heights fit the changing contact fingers.
                clearance=.001*np.interp(f,range(34,59,2),
                    (16.3,16.,15.,13.5,11.4,8.54,5.12,1.40,-2.06,-4.16,-5.04,-6.06,-6.97))
                xy=xy*(1.-press)+np.array([.357,.10494+clearance,-.208+forw*.102])*press
            else:xy+=[.077*press,-.055*press,.05*press]
            reach(b,named,start,xy/PEASANT,goal,[-.84,-.43,s*.6])
        if n in goal:k["q"]=quaternion((goal[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            s=1 if "F" in n else -1
            rot=orientation([1.,-.344,0.],[0.,1.,0.])@matrix(X,s*.16)
            if s==-1:
                rot=rot@matrix([1.,-.344,0.],1.32*smooth(f,10,31)*(1.-smooth(f,33,58)))
            if n.startswith(FINGERS):
                curl=.068+.233*(smooth(f,46,62)-smooth(f,87,102))
                rot=matrix(X,s*curl*int(n[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        by[b["id"]]=local_matrix(k)@p
        yield k


def bank(base,poses):
    tracks=[[] for _ in base]
    for pose in poses:
        for k,seq in zip(pose,tracks,strict=True):
            if seq and np.dot(k["q"],seq[-1]["q"])<0:k["q"]=-np.asarray(k["q"])
            seq.append(k)
    return motion_bytes(base,tracks)


def assets():
    for name,build in [("hollow",hollow),("kitten",kitten),("cinders",cinders),
                       ("left",lambda g:fracture(g,-1)),("right",lambda g:fracture(g,1)),("cleft",cleft)]:
        g=Mesh()
        build(g)
        name="plain_"+name
        data,lo,hi=smdl(precise(g),list(g.parts))
        yield name+".mdl",data
        yield name+".pm",pm(name,lo,hi,[("ink",.79,TEX["ink"])]).encode()
    yield "plain_sift.mot",bank(motion("native_environment/chapel_rite"),(sift(f) for f in range(128)))
    yield "plain_climb.mot",bank(bones()[0],(climb(i,f) for i in range(8) for f in range(SPAN)))


if __name__=="__main__":
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    for name,data in assets():
        (out/name).write_bytes(data)
        print(name,len(data))
