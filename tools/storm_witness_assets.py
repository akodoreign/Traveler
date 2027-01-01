"""Osano-Wo witnesses on their installed rigs and the wake below the Crane junk."""
from math import cos, sin, pi
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
import human_fit as h
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from river_charge_assets import art
from sea_squall_assets import blend, grid
from wall_rites_assets import box, rod


ROLES=("side_shipmaster","side_sailor")
SCALE=.01125*np.array([h.table("native_chara/roster.json")[k]["proportions"] for k in ROLES])
LIFT=(.00462,.00466)
PALM=np.array([.060,.02051,-.010])
N=195
ROOT="storm_witness_"


def action(f):
    # The offer, the eyewitness account, and the master's decision.
    inspect=smooth(f,1,26)-smooth(f,44,68)
    interrupt=smooth(f,31,56)-smooth(f,103,130)
    explain=smooth(f,45,70)-smooth(f,92,115)
    spread=smooth(f,69,87)-smooth(f,96,116)
    offer=smooth(f,122,163)-smooth(f,168,194)
    return inspect,interrupt,explain,spread,offer


def wrist(i,f,s):
    inspect,interrupt,explain,spread,offer=action(f)
    rest=np.array([.060,.686,.187*s])
    low=np.array([.21,-.94,-.08*s])
    if i==0 and s<0:
        # A charm rests on the upturned palm. The master's elbow stays
        # tucked as he brings it closer and turns to hear the sailor.
        at=np.array([.215-.027*inspect,.843+.098*inspect,-.129+.044*inspect])
        return at,orientation(X,[0.,1.,-.548]),.16,.365
    if i==0:
        # The other hand opens towards the road at the offer, then retreats.
        at=rest+offer*np.array([.167,.176,.018])
        forward=low+offer*np.array([.723,.982,.21*s])
        normal=Z+offer*np.array([.04,-s,-.772])
        return at,orientation(forward,normal),.146-.106*offer,.273
    # His hands frame two eyes and then spread apart. Make the span read
    # through the silhouette, keeping the fingertips clear of the face.
    at=rest+interrupt*np.array([.085,.169,.027*s])
    at+=explain*np.array([.013,.201,-.079*s])+spread*np.array([.018,-.061,.193*s])
    forward=low+interrupt*np.array([.651,.991,.085*s])
    forward+=explain*np.array([-.413,.727,-.244*s])+spread*np.array([.346,-.593,.713*s])
    normal=Z+explain*np.array([.614*s,-.172*s,-.113])
    return at,orientation(forward,normal),.139+.242*explain-.308*spread,.29+.262*explain


def pose(i,f):
    parts,named=rig()
    inspect,interrupt,explain,spread,offer=action(f)
    live=sin(f*.093)**2
    nod=smooth(f,116,135)-smooth(f,135,155)
    if i:
        tilt=.025+.067*interrupt-.041*spread
        pitch=.092-.266*explain+.084*spread
        yaw=.445*(1.-interrupt)-.254*interrupt+.119*spread+.060*live
    else:
        tilt=.023+.059*inspect+.074*nod
        pitch=.168+.264*inspect-.177*interrupt+.097*nod
        yaw=-.12+.664*interrupt-.255*smooth(f,135,161)
    hand=[wrist(i,f,s) for s in (-1,1)]
    world,goals,row={},{},[]
    for b in parts:
        n=b["name"]
        key=dict(b["keys"][2186])
        p=world.get(b["parent"],np.eye(4))
        if n in ("spine","head"):
            head=n=="head"
            rot=(local_matrix(key)@p)[:3,:3]
            rot=rot@matrix(Z,-(pitch if head else tilt+.006*live))@matrix(Y,yaw*(.83 if head else .17))
            key["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            s=1 if n.endswith("F") else -1
            target=(hand[int(s>0)][0]-Y*LIFT[i])/SCALE[i]
            reach(b,named,(local_matrix(key)@p)[3,:3],target,goals,np.array([-.382,-.93,.245*s]))
        if n in goals:key["q"]=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            s=1 if n[-1 if n.startswith("hand") else -2]=="F" else -1
            _,rot,curl,thumb=hand[int(s>0)]
            if n.startswith(FINGERS):
                amount=thumb if n.startswith("thumb") else curl
                rot=matrix(X,s*amount*int(n[-1]))@rot
            key["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(key)@p
        row.append(key)
    return row,{b["name"]:world[b["id"]] for b in parts}


def jade():
    # A pierced comma of polished jade resting on folded vermilion silk.
    g=Mesh()
    box(g,0.,0.,0.,.122,.009,.078,(127,39,25))
    box(g,0.,.009,0.,.123,.0017,.079,(211,134,60))
    box(g,0.,.0107,0.,.121,.002,.077,(160,52,27))
    t,a=np.meshgrid(np.linspace(0.,5.5,65),np.linspace(0.,2*pi,29))
    r=.0185-.0025*t
    radius=.024+.001*t
    x=.008+np.cos(t)*(radius+r*np.cos(a))
    z=-.003+np.sin(t)*(radius+r*np.cos(a))
    y=.013+r*(1.+np.sin(a))*.93
    c=blend((20,86,57),(89,229,161),.558+.224*np.sin(253*x+np.sin(177*z))+.184*np.sin(a))
    # Double-sided carved rim. A small gold knot passes over its neck.
    grid(g,x,y,z,c)
    grid(g,x[::-1],y[::-1],z[::-1],c[::-1])
    for j in (0,-1):
        rim=np.column_stack((x[:,j],y[:,j],z[:,j]))
        n=len(rim)
        idx=np.arange(n-1)
        faces=np.column_stack((idx,idx+1,np.full(n-1,n)))
        g.tris("ink",np.vstack((rim,rim[:-1].mean(0))),np.vstack((faces,faces[:,::-1])),
               np.zeros((n+1,2)),col=(43,147,90))
    gold=(232,177,81)
    rod(g,(.006,.016,.005),(.010,.033,.021),.0019,gold,10)
    rod(g,(.010,.033,.021),(-.012,.022,.034),.0019,gold,10)
    for i in range(5):
        rod(g,(-.012,.022,.034),(-.052,.014,.013+.005*i),.0016,gold,8)
    return g


def level(radius):
    return -.44*np.exp(-.36*radius**2)+.052*np.sin(radius*5.3-.45)*np.exp(-.045*radius**2)


def eddy():
    # A circular, rolling current with tapering breaking crests. The inner
    # ring and arc share the same waterline even as they rotate separately.
    g=Mesh()
    a,r=np.meshgrid(np.linspace(0.,2*pi,321),np.linspace(0.,1.,193)**1.43*17.)
    x,z=r*np.cos(a),r*np.sin(a)
    chop=.38*np.sin(5*x+7*z)+.29*np.sin(12*z-7*x)+.13*np.sin(21*x+8*z)
    phase=4*a-4.3*r+.47*chop+.46*np.sin(3*a+2.75*r)
    sweep=np.sin(phase)+.28*np.cos(2*phase+.12*chop)
    near=np.exp(-.042*r*r)
    crest=np.maximum(0.,np.cos(phase)-.681+.294*chop)**2
    crest*=np.minimum(1.,r)
    y=level(r)+(.043*sweep+.031*chop)*np.minimum(1.,r)+.519*crest*near
    base=blend((8,20,34),(28,107,129),.83-.57*near+.21*sweep+.197*chop)
    base=blend(base,(103,190,200),np.maximum(0.,np.sin(phase*3.+chop)*.218+.31*chop))
    rgb=blend(base,(214,240,241),crest*(1.5+4.7*near))
    # Radial expansion and the positive angular order face down. Reverse
    # the angular axis for the visible surface.
    grid(g,x[:,::-1],y[:,::-1],z[:,::-1],rgb[:,::-1])
    return g


def coil():
    # No head or face yet. A long, dark back breaks the water in two
    # places, with narrow overlapping scutes and a broken white wake.
    g=Mesh()
    t,v=np.meshgrid(np.linspace(0.,1.,204),np.linspace(-1.,1.,49))
    a=.14+t*3.91
    radius=3.72-1.42*t+.18*np.sin(3*pi*t)
    taper=np.sin(t*pi)**.55
    w=.511*taper
    r=radius+v*w
    x,z=r*np.cos(a),r*np.sin(a)
    top=.835*taper-.31+.195*np.sin(t*3*pi-.87)
    y=level(radius)+top-(1.-np.sqrt(np.clip(1.-v*v,0.,1.)))*w*1.7
    ridge=np.cos(2*pi*(23*t-.26*np.abs(v)))
    y+=.014*ridge*taper
    rgb=blend((5,24,31),(20,83,69),.67-.52*np.abs(v)+.18*ridge)
    rgb=blend(rgb,(74,146,139),np.maximum(0.,ridge-.627)*1.53)
    rgb=blend(rgb,(186,229,225),np.maximum(0.,np.abs(v)-.72)*2.4)
    grid(g,x,y,z,rgb)
    grid(g,x[::-1],y[::-1],z[::-1],rgb[::-1])
    return g


MODELS={"jade":jade,"eddy":eddy,"coil":coil}


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for name,fn in MODELS.items():
        art(folder,ROOT+name,fn())
    poses=(pose(i,f)[0] for i in range(2) for f in range(N))
    (folder/(ROOT+"ashore.mot")).write_bytes(bank(rig()[0],poses))


if __name__=="__main__":
    build(Path(sys.argv[1]))
