"""Motion for Shizue's appeal and Ashimita's response in the guest wing."""
from functools import lru_cache
from math import cos,pi,sin
from pathlib import Path
import sys

import numpy as np

from broken_shrine_assets import reach
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from human_fit import motion,table
from kitsuki_hands import FINGERS,X,Y,Z,orientation
from root_walk import legs

BANK="native_environment/guest_answer"
SCALE=.01125*np.array(table("native_chara/roster.json")["side_ashimita"]["proportions"])
TRAVEL=float(np.hypot(.92,.2))
ROLES={"prince":"side_kamasari","escort":"side_ashimita","lion":"trav_shizue"}

# Kamasari gestures, Shizue bows, Ashimita steps in and waits, then listens.
CLIPS={"chains":(0,44),"honor":(45,70),"truth":(71,121),"test":(122,173),
       "stand":(174,205),"verdict":(206,242),"grandfather":(243,291),
       "dead":(292,336),"used":(337,385)}


@lru_cache(None)
def parts():
    data=motion("native_chara/town")
    return data,{b["name"]:b for b in data}


def landings(frame):
    # One pace, the other, then bring the trailing foot up to meet it.
    f=min(3.,max(0.,(frame-122.)/17.))
    def ankle(start,end,u):
        s=min(1.,max(0.,u))
        return start+(end-start)*smooth(s,.064,.924),.062*sin(pi*s)**2
    first=ankle(0.,TRAVEL*.48,f) if f<=1. else ankle(TRAVEL*.48,TRAVEL,f-2.)
    second=ankle(0.,TRAVEL,f-1.)
    return first,second


def stride(frame):
    a,b=landings(frame)
    return .5*(a[0]+b[0])


def pulse(u,a,b,c,d):
    return smooth(u,a,b)-smooth(u,c,d)


def movement(f):
    """Spine pitch, head pitch and turn, then wrist actions."""
    bow=pulse(f,74.,94.,107.,121.)
    denial=pulse(f,48.,56.,61.,69.)
    anger=pulse(f,3.,14.,25.,44.)
    advance=pulse(f,122.,133.,163.,173.)
    offer=pulse(f,174.,187.,193.,205.)
    accept=pulse(f,206.,221.,224.,242.)
    hear=smooth(f,246.,269.)-smooth(f,305.,336.)
    flinch=pulse(f,253.,259.,261.,272.)
    pause=pulse(f,337.,350.,354.,365.)
    settle=smooth(f,358.,379.)
    pitch=.123*anger+.042*denial+.602*bow+.041*advance+.09*offer+.311*accept-.053*flinch+.052*hear
    nod=.038*anger-.092*denial+.084*bow+.046*offer+.07*accept+.102*hear+.141*pause+.227*settle
    turn=.094*denial-.084*anger+.073*offer-.466*hear+.09*flinch-.16*pause+.075*settle
    return pitch,nod,turn,anger,offer,bow,hear,settle


def pose(f):
    source,named=parts()
    world={}
    solve={}
    pitch,nod,turn,anger,offer,bow,hear,settle=movement(f)
    walking=122<=f<=173
    # The raised arm must present the outer drape to the audience.
    # On the inside of this coat the pale liner cuts through the cuff.
    t=(f-122.)/17.
    swing=sin(t*pi)*pulse(f,122.,131.,163.,173.) if walking else 0.
    if walking:
        left,right=landings(f)
        centre=stride(f)
        height=min(y/SCALE[1]+6.+np.sqrt(52.84**2-((x-centre)/SCALE[0])**2-3.5**2)
                   for x,y in (left,right))
        damp=smooth(f,122.,134.)-smooth(f,161.,173.)
        height=min(height,59.18-1.8*damp)-.35*swing**2
    for b in source:
        n=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        k=dict(b["keys"][2186])
        side=1 if n[-1]=="F" else -1
        if walking and n in ("pelvis","sheathed"):
            k["p"]=np.array([0.,height,-.91*swing])
        if walking and n.startswith("thigh"):
            x,y=left if side>0 else right
            target=np.array([(x-centre)/SCALE[0]+1.15*side,(5.994-.015*side)+y/SCALE[1],side*6.12])
            legs(b,named,(local_matrix(k)@parent)[3,:3],target,solve,side,0.)
        if walking and n.startswith("skirt") and n.endswith("a"):
            # Fan the lower hem over the leading shin, with the back folds
            # trailing the other heel. The planted sandal stays independent.
            phase=(left[0]-right[0])/.47
            theta=int(n[-2])*pi/4.
            fold=.287*abs(phase)*cos(theta)+.312*phase*sin(theta)
            # Remove the reflected bind scale before extracting the rotation.
            local=(local_matrix(k)@parent)[:3,:3]@matrix(Z,fold)@parent[:3,:3].T
            k["q"]=quaternion(local/np.array(k["s"])[:,None])
        if n in ("spine","head"):
            rotation=matrix(Z,-pitch if n=="spine" else -nod)
            if n=="head":rotation=rotation@matrix(Y,turn)
            k["q"]=quaternion((local_matrix(k)@parent)[:3,:3]@rotation@parent[:3,:3].T)
        if n.startswith("upper"):
            shoulder=(local_matrix(k)@parent)[3,:3]
            v=anger if side<0 else offer
            # An open palm on the demand, then a separate one on the challenge.
            lift=12.8*anger if side<0 else 6.*offer
            back=2.4*hear if side>0 else 0.
            p=np.array([3.9+5.6*pitch+21.*v-5.*swing*side+back,
                63.+lift-9.*pitch+2.5*swing**2+back,
                side*(16.7+3.*v+abs(swing)*1.3-1.1*bow)])
            reach(b,named,shoulder,p,solve,np.array([-.75,-.46,side*.26]))
        if n in solve:
            k["q"]=quaternion((solve[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            sign=side if n.startswith("hand") else (1 if n[-2]=="F" else -1)
            spread=anger if sign<0 else offer
            rot=orientation([.123+.13*pitch+.9*spread,-1.+1.16*spread,.03*sign],[0.,-.4*spread,1.])
            if n.startswith(FINGERS):
                amount=.115+.169*hear+.041*settle-.093*spread-.084*bow
                rot=matrix(X,sign*int(n[-1])*amount)@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@parent[:3,:3].T)
        world[b["id"]]=local_matrix(k)@parent
        yield k


def bank():
    source=parts()[0]
    tracks=[[] for b in source]
    for f in range(CLIPS["used"][1]+1):
        for track,k in zip(tracks,pose(f),strict=True):
            if track and np.dot(track[-1]["q"],k["q"])<0:k["q"]=-np.array(k["q"])
            track.append(k)
    return motion_bytes(source,tracks)


if __name__=="__main__":
    path=Path(sys.argv[1])/"guest_answer.mot"
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(bank())
    print(path,len(parts()[0]),"tracks")
