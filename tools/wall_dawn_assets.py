"""Takakana's fitted run and exchange of the jade pouch at the Kaiu gate."""
from functools import lru_cache
from math import cos, sin, pi
from pathlib import Path
import sys
import numpy as np

from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import orb, reach, lerp
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
import human_fit as h
from island_find_assets import stroke
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from river_charge_assets import art

BANK="native_environment/dawn_pass"
POLE="native_chara/motion_pole"
ROLES=("side_takakana","trav_natsuko","side_sachiko")
WIDTH=(1.,1.075,1.)
SCALE=np.array([h.table("native_chara/roster.json")[p]["proportions"] for p in ROLES])*.01125
LIFT=(.00527,-.0016,.0055)
PALM=(.0395,.0423)
RUN=144
PASS=120


def pouch():
    g=Mesh()
    # A stitched flat bottom supports the weight across her two hands.
    rings=[(-.010,.073,.133),(-.004,.075,.137),(.025,.080,.137),(.061,.068,.122),
           (.089,.040,.085),(.097,.035,.080),(.118,.050,.096)]
    def point(i,j):
        y,a,b=rings[i]
        t=j*pi/32
        def shape(v):return np.sign(v)*abs(v)**.58
        fold=1.+.108*sin(10*t)*i/6.
        return (a*shape(cos(t))*fold,y+.0045*(i==6)*sin(10*t),b*shape(sin(t))*fold)
    for j in range(64):
        for i in range(6):
            base=[(24,45,67),(33,70,102),(49,97,122),(37,83,112),(201,159,80),(67,119,137)][i]
            g.quad("ink",[point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)],
                   col=tuple(int(c*(1.+.082*sin(j*pi*10/32))) for c in base))
        for i in [0,6]:
            c=(29,48,68) if i else (28,55,91)
            fan=[(0.,rings[i][0],0.),point(i,j),point(i,j+1)]
            g.tris("ink",fan[::-1] if i else fan,[(0,1,2)],[(0,0),(1,1),(0,1)],col=c)
    gold=(241,192,98)
    for n in (0,1):
        stroke(g,[point(4+n,j) for j in range(65)],.0021,gold)
    for j in range(5):
        orb(g,.008*sin(j*2),.117,-.065+.032*j,.027,.019,.016,(87+7*j,174,119))
    for sign in (-1,1):
        stroke(g,[(0.,.093,-.080),(.020*sign,.091,-.080),(.032*sign,.100,-.093),
                  (.016*sign,.108,-.093),(0.,.093,-.080),(.024*sign,.077,-.112),
                  (.021*sign,.054,-.130)],.0033,gold)
    orb(g,0.,.091,-.091,.013,.012,.008,(139,213,173))
    return g


def parcel(f):
    # The hand exchange pauses while both people support the load.
    offer=smooth(f,1.,43.)
    draw=smooth(f,62.,105.)
    return np.array([.079*(1.-offer)-.077*draw,.882+.052*offer+.030*draw,0.])


def wrist(i,f,s):
    x,y,_=parcel(f)
    rest=1.-smooth(f,0.,38.) if i else smooth(f,63.,102.)
    clear=1.-smooth(f,34.,43.) if i else smooth(f,54.,62.)
    # In the shared hold his left hand sits between her palms.
    grip=np.array([.413+(x if i else -x)-.119,y-PALM[i]-.044*clear,s*.074 if i else .0])
    home=np.array([.109,.716*SCALE[i,1]/.01125,s*.179])
    return lerp(grip,home,rest)+np.array([-.033,.005,s*.022])*sin(pi*rest),rest


@lru_cache(None)
def running():
    return {p["name"]:p for p in h.motion(POLE)}


def stride(b,t):
    # The polearm run cycles between f128 and f175, then settles on both feet.
    n=b["name"]
    a=running()[n]["keys"][128+t%48]
    c=b["keys"][2186]
    u=smooth(t,112,143)
    k={key:lerp(a[key],c[key],u) for key in ("p","s")}
    qa,qc=np.array(a["q"]),np.array(c["q"])
    q=lerp(qa,qc if qa@qc>0. else -qc,u)
    k["q"]=q/np.linalg.norm(q)
    return k


def pole(t):
    # Slide the shaft along its own axis. Hand, fingers and shaft rotate
    # together as the weapon comes off the shoulder into a vertical guard.
    r=1.-smooth(t,91.,140.)
    ref=h.frame(POLE,0)
    source=ref["weapon"]
    grip=ref["handN"][3,:3]
    rod=np.linalg.inv(h.bind()["weapon"])@source
    shift=rod[1,:3]*(29.*r+1.)
    turn=matrix(Z,1.04*r)
    hold=lerp([12.,83.,-21.],[13.,88.+1.02*sin(t*pi/12),-14.],r)
    p=(source[3,:3]+shift-grip)@turn+hold
    return hold,turn,dict(p=p,s=(-1.,-1.,-1.),q=quaternion(-source[:3,:3]@turn))


@lru_cache(None)
def offset(t):
    # Keep the running sole above the actual gate surface at each strike.
    steps=rig()[0]
    world={}
    for b in steps:
        world[b["id"]]=local_matrix(stride(b,t))@world.get(b["parent"],np.eye(4))
    skin=h.mesh(h.game_person(ROLES[0])[1]["path"])[0]
    sole=skin.points[:,1]<12.
    y=h.skin(skin.points[sole],skin.weights()[sole],skin.bones,
             {b["name"]:world[b["id"]] for b in steps})[:,1].min()
    return max(0.,(.00039-LIFT[0])/SCALE[0,1]-y)


def pose(i,t):
    parts,named=rig()
    f=max(0,t-RUN) if not i else t
    actor=SCALE[i]*[WIDTH[i],1.,WIDTH[i]]
    ready=smooth(t,111.,143.) if not i else 1.
    hold,turn,weapon=pole(t)
    watch=smooth(f,0,41)-smooth(f,71,114)
    bend=.042+.153*watch
    glance=.206+.164*watch+.15*smooth(f,66,100)*i
    if i==2:
        bend=.024+.019*sin(t*pi/36.)
        glance=.136+.194*sin(t*pi/72.)
    world,goals,row={},{},[]
    for b in parts:
        n=b["name"]
        k=stride(b,t) if not i and t<RUN else dict(b["keys"][2186])
        p=world.get(b["parent"],np.eye(4))
        if not i and t<RUN and n=='pelvis':k['p']=k['p']+offset(t)*Y
        if n=="weapon" and not i:k=weapon
        if n in ("spine","head"):
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,-ready*(bend if n=="spine" else glance))
            k["q"]=quaternion(rot@p[:3,:3].T)
        if i!=2 and n.startswith("upper"):
            s=1 if n.endswith("F") else -1
            aim=hold if not i and s==-1 else (wrist(i,f,s)[0]-LIFT[i]*Y)/actor
            reach(b,named,(local_matrix(k)@p)[3,:3],aim,goals,np.array([-.54,-.74,.48*s]))
        if n in goals:k["q"]=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if i!=2 and n.startswith(("hand",)+FINGERS):
            s=1 if n[-1 if n.startswith("hand") else -2]=="F" else -1
            if not i and s==-1:
                rot=h.frame(POLE,0)[n][:3,:3]@turn
            else:
                rest=wrist(i,f,s)[1]
                rot=orientation([1.,.07-.88*rest,0.],[0.,-s*(1.-rest),-rest])
                if n.startswith(FINGERS):
                    curl=.035 if n.startswith("thumb") else .058+.086*rest
                    rot=matrix(X,s*curl*int(n[-1]))@rot
                rot=b["bind"][:3,:3]@rot
            k["q"]=quaternion(rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    art(folder,"dawn_pouch",pouch())
    rows=(pose(i,f)[0] for i,count in enumerate([RUN+PASS,PASS,73]) for f in range(count))
    (folder/"dawn_pass.mot").write_bytes(bank(rig()[0],rows))


if __name__=="__main__":build(Path(sys.argv[1]))
