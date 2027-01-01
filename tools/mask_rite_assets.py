"""Two meetings at the altar, and a piece of polished jade on the bathhouse floor."""
from math import pi,sin,cos
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from broken_shrine_assets import orb
from drop_soup_motion import matrix,smooth,local_matrix,quaternion
from foe_fidgets import motion_bytes
from human_fit import motion
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from lion_gate_assets import SHIZUE
from payroll_props import box
from post_rise import brace
from quarry_motion import blend
from river_charge_assets import art
from ushimo_motion import hands


def approach(f):
    return smooth(f,3.,44.)-smooth(f,66.,127.)


def jade(f):
    # Body local forward, elevation from the wet floor, left.
    u=smooth(f,47.,64.)
    v=smooth(f,66.,126.)
    return np.array([.356-.093*u+.019*v,.016+.492*v,-.169+.135*v])


def hand(f):
    angle=-pi*smooth(f,79.,115.)
    rot=orientation([1.,0.,0.],[0.,-1.,0.])@matrix(X,angle)
    centre=jade(f)-np.array([.075,-.02825-.00062*smooth(f,79.,115.)-.00247*sin(angle)**2,-.003])@matrix(X,angle)
    centre[1]+=.163*(1.-smooth(f,0.,42.))
    centre[0]-=.082*(1.-smooth(f,18.,42.))
    return centre/SHIZUE,rot


def act(parts,f,mask):
    # Ijako stays on her knees for the greeting, then stands while speaking.
    rise=smooth(f,46.,119.) if mask else 0.
    angle=.138*sin(pi*smooth(f,0.,40.))
    dip=.925*approach(f)
    named={b["name"]:b for b in parts}
    solve={}
    world={}
    keys=[]
    for b in parts:
        n=b["name"]
        s=n[-1]
        sign=1. if s=="F" else -1.
        parent=world.get(b["parent"],np.eye(4))
        key=blend(b["keys"][2360],b["keys"][2186],rise)
        if n in ("spine","head"):
            if mask:
                pitch=(-.087-.167*sin(pi*rise)) if n=="spine" else .096-angle+.136*sin(pi*rise)
                yaw=-.226*float(n=="head")
            else:
                pitch=-dip if n=="spine" else -.276+.171*dip
                yaw=-.106*float(n=="head")
            rot=(local_matrix(key)@parent)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            key["q"]=quaternion(rot@np.linalg.inv(parent[:3,:3]))
        if n.startswith("thigh"):
            p=(local_matrix(key)@parent)[3,:3]
            brace(b,named,p,np.array([1.15*sign*rise,6.0,sign*(6.54-.42*rise)]),solve,sign*.062)
        if n.startswith("upper"):
            p=(local_matrix(key)@parent)[3,:3]
            if mask:
                goal=np.array([15.-11.*rise,26.+37.*rise,sign*14.])
            elif s=="N":
                goal=hand(f)[0]
            else:
                goal=np.array([16.+6.*dip,24.-3.*dip,13.])
            hands(b,named,p,goal,solve)
        if n in solve:key["q"]=quaternion((solve[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith("foot"):
            key["q"]=quaternion(b["bind"][:3,:3]@np.linalg.inv(parent[:3,:3]))
        if n.startswith(("hand",)+FINGERS):
            side=s if n.startswith("hand") else n[-2]
            active=side=="N" and not mask
            rot=hand(f)[1] if active else orientation([1.-.55*rise,-.37-.62*rise,.0],[0.,.0,1.])
            if n.startswith(FINGERS):
                amount=.212 if active else .081
                rot=matrix(X,amount*int(n[-1])*(1 if side=="F" else -1))@rot
            key["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b["id"]]=local_matrix(key)@parent
        keys.append(key)
    return keys,{b["name"]:world[b["id"]] for b in parts}


def jade_piece():
    # Pale veins on glossy blue-green jade distinguish it from the dark
    # unpolished pebble Hojiki wrapped against his cut on the quay.
    stone=Mesh()
    orb(stone,0.,0.,0.,.016,.016,.030,(32,188,137),sides=48,rings=28)
    pos,_,_,color,_,_=stone.parts["ink"]
    x,y,z=(pos[0]/[.016,.016,.030]).T
    band=np.cos((z+.163*x+.13*np.sin(3.*y+z))*9.)
    vein=np.clip((band-.810)*5.3,0.,1.)**2
    dark=np.array([3,114,85])
    green=np.array([38,224,152])
    white=np.array([209,254,211])
    u=(.5+.32*y+.104*np.sin(4.*z-2.*x)+.066*band)[:,None]
    tint=dark+(green-dark)*u
    color[0]=np.clip(tint+(white-tint)*(.811*vein[:,None]),0,255)
    return stone


def duckboards():
    g=Mesh()
    box(g,0.,.006,.144,1.726,.022,1.37,(44,42,46))
    for i in range(4):
        for j in range(4):
            x,z=-.6465+.431*i,-.366+.34*j
            box(g,x,.016,z,.425,.006,.334,(72+4*j,89+3*i,94+3*j))
            # Narrow, irregular lines of reflected light on the wet flagstones.
            for n in range(4):
                a=sin(32*i+13*j+19*n)
                box(g,x+.059*a,.019,z+.094*cos(n*4+j),.094+.046*a,.0006,.002,
                    (124,158,159) if a>0 else (98,117,123))
    for x in (-.638,.638):
        box(g,x,.0665,.586,.072,.095,.455,(70,41,32))
    for i in range(4):
        z=.407+.119*i
        box(g,0.,.134,z,1.519,.04,.102,(172+7*i,101+5*i,59))
        for j in range(6):
            k=sin(13*i+11*j)
            box(g,.192*k,.154,z+.014*(j-2.5),.541+.331*k,.001,.0026,
                (146,74,40) if k>0 else (201,135,81))
        for x in (-.638,.638):
            g.tube("ink",(x,.153,z),(x,.155,z),.009,8,col=(46,38,36))
    return g


def build(root):
    dst=Path(root)/"resource/native_environment"
    dst.mkdir(exist_ok=True,parents=True)
    art(dst,"bath_jade",jade_piece())
    art(dst,"bath_slats",duckboards())
    parts=motion("native_chara/town")
    tracks=[[] for _ in parts]
    # 0..126 Ijako greets then rises, 127..265 Shizue picks up the stone.
    for mask,count in ((True,127),(False,139)):
        for f in range(count):
            pose,_=act(parts,f,mask)
            for track,k in zip(tracks,pose):
                if track and track[-1]["q"]@k["q"]<0:
                    k["q"]=-k["q"]
                track.append(k)
    (dst/"chapel_rite.mot").write_bytes(motion_bytes(parts,tracks))


if __name__=="__main__":
    build(sys.argv[1])
