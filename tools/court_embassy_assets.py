"""The Phoenix conveyance. Right hands carry the seal and papers, left hands keep the reins."""
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh,pm,smdl
from broken_shrine_assets import orb
from chapel_cry_assets import hands
from court_frames import TEX
from drop_soup_motion import local_matrix,matrix,quaternion
from foe_fidgets import motion_bytes
from human_fit import motion
from kitsuki_hands import FINGERS,X,Y,Z,orientation
from payroll_props import precise

BANK="native_environment/embassy_ride"


@lru_cache(None)
def skeleton():
    bones=motion("native_chara/mini2")
    return bones,{b["name"]:b for b in bones}


def pack_pose(f):
    bones,named=skeleton()
    world,solve={},{}
    for b in bones:
        n=b["name"]
        key=dict(b["keys"][f])
        parent=world.get(b["parent"],np.eye(4))
        if n=="upperN":
            shoulder=(local_matrix(key)@parent)[3,:3]
            # Keep the bundle outside the saddle, the palm level even at a canter.
            target=shoulder+[10.1,-12.60,-23.36]
            hands(b,named,shoulder,target,solve,.13)
        if n in solve:
            key["q"]=quaternion((solve[n]@np.linalg.inv(parent))[:3,:3])
        if n=="handN" or (n.startswith(FINGERS) and n[-2]=="N"):
            palm=orientation([1.,.269,.03],[0.,-1.,0.])
            if n!="handN":palm=matrix(X,-.640*int(n[-1]))@palm
            key["q"]=quaternion(b["bind"][:3,:3]@palm@np.linalg.inv(parent[:3,:3]))
        world[b["id"]]=local_matrix(key)@parent
        yield key


def bank():
    bones=skeleton()[0]
    tracks=[[] for _ in bones]
    for f in range(78):
        for track,k in zip(tracks,pack_pose(f),strict=True):
            if track and np.dot(track[-1]["q"],k["q"])<0:k["q"]=-np.asarray(k["q"])
            track.append(k)
    return motion_bytes(bones,tracks)


RED=(146,47,25)
GILT=(234,172,68)
CORD=(201,129,49)
LAPIS=(29,55,75)
JADE=(36,151,115)
GLAZE=(121,213,154)
TEAL=(23,80,74)


def parcel(relic):
    g=Mesh()
    def rod(a,b,r,c):
        g.tube("ink",a,b,r,12,col=c)
    def strip(x0,x1,y0,y1,z0,z1,c):
        g.box("ink",x0,x1,y0,y1,z0,z1,col=c,faces="nsewtb")
    # Transverse carry loop anchored in the two folds, clear of the knuckles.
    rod((0.,0.,-.068),(0.,0.,.068),.00674 if relic else .00649,CORD)
    for side in (-1,1):
        rod((0.,0.,side*.063),(0.,-.081,side*.071),.0065,RED)
        rod((0.,-.012,side*.064),(0.,-.023,side*.065),.007,GILT)
        orb(g,0.,0.,side*.064,.0071,.0071,.0071,GILT)
    if relic:
        # Keep the skull enclosed. The gold sun and two straps echo the
        # damaged reliquary at the river, with fresh jade on all four faces.
        strip(-.128,.128,-.281,-.083,-.108,.108,TEAL)
        strip(-.135,.135,-.093,-.068,-.113,.113,LAPIS)
        strip(-.136,.136,-.093,-.088,-.114,.114,GILT)
        for s in (-1,1):
            x=s*.081
            strip(x-.012,x+.012,-.284,-.065,-.115,.115,JADE)
            strip(x-.003,x+.003,-.285,-.064,-.116,.116,GLAZE)
            for y in (-.113,-.244):
                strip(-.132,.132,y-.007,y+.007,-.117,.117,JADE)
                for z in (-.118,.118):
                    orb(g,x,y,z,.007,.007,.003,GILT)
            z=s*.111
            orb(g,0.,-.179,z,.044,.044,.005,GILT)
            for i in range(12):
                a=i*pi/6.
                rod((.052*cos(a),-.179+.052*sin(a),z),(.061*cos(a),-.179+.061*sin(a),z),.0022,GILT)
            rod((0.,-.064,s*.071),(0.,-.064,s*.054),.010,RED)
        strip(-.126,.126,-.067,-.065,-.079,-.061,JADE)
        strip(-.126,.126,-.067,-.065,.061,.079,JADE)
    else:
        # Two tied folios and an unbroken red seal.
        for j in range(2):
            y=-.118-j*.048
            strip(-.135,.135,y,y+.048,-.088,.088,LAPIS if j else RED)
            for i in range(10):
                h=y+.004+i*.0039
                strip(-.138,.138,h,h+.00385,-.091,.091,(229-i%3*8,211-i%4*7,170))
        for x in (-.077,.077):
            strip(x-.004,x+.004,-.168,-.068,-.093,.093,CORD)
        for z in (-.068,.068):
            strip(-.141,.141,-.170,-.066,z-.004,z+.004,GILT)
        orb(g,0.,-.119,-.092,.026,.026,.005,RED)
        orb(g,0.,-.119,-.097,.012,.012,.0015,GILT)
    return g


def assets():
    for name in ("embassy_relic","embassy_papers"):
        g=precise(parcel(name=="embassy_relic"))
        data,lo,hi=smdl(g,list(g.parts))
        yield name+".mdl",data
        yield name+".pm",pm(name,lo,hi,[(k,.63,TEX[k]) for k in g.parts]).encode()
    yield "embassy_ride.mot",bank()


if __name__=="__main__":
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    for name,data in assets():
        (out/name).write_bytes(data)
        print(name,len(data))
