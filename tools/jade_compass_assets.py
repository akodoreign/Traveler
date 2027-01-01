"""The jade lock as it is found, carried, and chilled on the shrine road."""
from math import cos,sin,pi
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from broken_shrine_assets import orb
from custody_assets import oval as ring
from drop_soup_motion import local_matrix,matrix,quaternion,smooth,unit
from human_fit import motion
from foe_fidgets import motion_bytes
from kitsuki_hands import FINGERS,X,Y,Z,orientation
from chapel_cry_assets import hands
from lion_gate_assets import SHIZUE,HARUKI
from river_charge_assets import art

GILT=(234,175,79)
JADE=(52,175,119)
RUSSET=(108,28,17)


def oval(g,c,u,v,length,width,radius,color):
    # The iron cuff helper receives local forward, up, side coordinates.
    def local(p):return np.asarray(p)[[2,1,0]]*[1.,1.,-1.]
    ring(g,local(c),local(u),local(v),length,width,radius,color)


def lock():
    g=Mesh()
    def block(w,h,t,color,z=0.,x=0.):
        g.box("ink",x-w,x+w,-h,h,z-t,z+t,col=color,faces="nsewtb")
    block(.039,.022,.012,RUSSET)
    for s in (-1.,1.):
        block(.004,.023,.013,GILT,x=.034*s)
        block(.001,.024,.014,(164,81,30),x=.027*s)
        for t in (-1.,1.):
            g.tube("ink",(-.034,t*.0199,s*.012),(.034,t*.0199,s*.012),.0014,7,col=GILT)
        orb(g,0.,0.,s*.012,.018,.018,.0026,(196,132,65),sides=18,rings=6)
        orb(g,0.,0.,s*.012,.0155,.0155,.0035,JADE,sides=18,rings=6)
        orb(g,0.,.002,s*.0156,.0045,.0045,.00061,(27,31,28),sides=12,rings=5)
        block(.00182,.008,.00063,(27,31,28),z=s*.0154)
        for t in (-1.,1.):
            g.tube("ink",(t*.012,.016,s*.0124),(t*.023,.009,s*.0124),.00089,5,col=GILT)
            g.tube("ink",(t*.023,.009,s*.0124),(t*.021,.003,s*.0124),.00089,5,col=GILT)
        oval(g,np.array([.032*s,.021,0.]),Y,X,.013,.008,.0029,GILT)
    return g


def link(g,a,b,i):
    d=unit(b-a)
    v=unit(np.cross(d,Z))
    side=unit(np.cross(d,v))
    width=side if i%2 else v
    oval(g,(a+b)*.5,d,width,.5*np.linalg.norm(b-a)+.0028,
         .0071,.00248,GILT if i%4==0 else JADE if i%2 else (42,129,87))


def raised():
    g=Mesh()
    g.add(lock(),at=(0.,-.196,0.))
    # Narrow top grip through a cord bound around the center.
    g.tube("ink",(-.046,0.,0.),(.046,0.,0.),.0057,12,col=RUSSET)
    for j in (-1.,1.):
        origin=np.array([.046*j,0.,0.])
        orb(g,*origin,.006,.006,.006,GILT,sides=14,rings=8)
        a=origin
        for i in range(10):
            t=(i+1)*.1
            b=np.array([(.046-.014*t+.004*sin(pi*t))*j,-.164*t,0.])
            link(g,a,b,i)
            a=b
    return g


def folded():
    g=Mesh()
    base=lock()
    # Reverse the lacquer panel to face up and set its central medallion down.
    for data in base.parts.values():
        for i in (0,1):
            for p in data[i]:
                p[:,1:]=p[:,[2,1]]*[-1.,1.]
    g.add(base,at=(0.,.0162,0.))
    for j in (-1.,1.):
        a=np.array([.032*j,.0162,.032])
        for i in range(11):
            t=(i+1)*pi*1.324/11.+.514
            b=np.array([j*(.047-.024*cos(t)),.014+.003*cos(t*3.),.045*sin(t)])
            link(g,a,b,i)
            a=b
    return g

def handpoint(f):
    a=smooth(f,0,25)
    b=smooth(f,24,60)
    return np.array([.093+.125*a+.067*b,.717+.053*a+.308*b,-.196+.088*b])


def posture(parts,f,S):
    names={b["name"]:b for b in parts}
    world={};solved={};row=[]
    raisehand=smooth(f,15,60)
    for b in parts:
        name=b["name"]
        p=world.get(b["parent"],np.eye(4));k=dict(b["keys"][2186])
        if name=="head":
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,-.26+.08*raisehand)@matrix(Y,.254)
            k["q"]=quaternion(rot@np.linalg.inv(p[:3,:3]))
        if name.startswith("upper"):
            shoulder=(local_matrix(k)@p)[3,:3]
            target=handpoint(f)/S if name=="upperN" else np.array([12.,68.,16.])
            hands(b,names,shoulder,target,solved,.08)
        if name in solved:k["q"]=quaternion((solved[name]@np.linalg.inv(p))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            near=(name[-1] if name.startswith("hand") else name[-2])=="N"
            rot=orientation([1.,.269,.03],[0.,-1.,0.]) if near else orientation([.487,-1.,0.],[0.,0.,1.])
            if name.startswith(FINGERS):
                rot=matrix(X,(-.640 if near else .114)*int(name[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(p[:3,:3]))
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}

def frost(rank):
    # Ice creeps in at the corners of the lacquer before covering the face.
    g=Mesh()
    blue=[(103,177,197),(157,212,220),(204,237,235),(224,255,255)][rank]
    for s in (-1.,1.):
        for side in (-1.,1.):
            x=side*.034
            for i in range(2+2*rank):
                y=-.021+i*.005
                if rank==0:
                    orb(g,x,y,s*.0136,.002,.002,.0013,blue,sides=8,rings=4)
                    continue
                width=(.004+.0018*rank)*(.85+.46*cos(i*4.))
                a=np.array([x,y,s*.0131])
                b=a+[-side*width,.006,.001*s]
                g.tube("ink",a,b,.0014,6,col=blue)
                g.tube("ink",.5*(a+b),b+[side*.004,.002,.0001*s],.00094,6,col=(206,243,252))
            if rank>=2:
                for i in range(7):
                    x=side*(.008+i*.004)
                    tip=.003+.0024*rank+.0022*cos(11*x*100)
                    g.tube("ink",(x,-.020,s*.0129),(x,-.020-tip,s*.0131),.00151,7,col=blue)
                    if rank==3:
                        o=np.array([x,.018,s*.013])
                        g.tube("ink",o,o+[-.004,-.008,.0025*s],.00165,6,col=blue)
        if rank==3:
            oval(g,np.array([0.,0.,.0138*s]),X,Y,.016,.016,.0023,blue)
    return g


def bank(parts):
    tracks=[[] for _ in parts]
    for S in (SHIZUE,HARUKI):
        for f in range(61):
            row,_=posture(parts,f,S)
            for track,key in zip(tracks,row):
                key["q"]=np.asarray(key["q"])
                if track and track[-1]["q"]@key["q"]<0:key["q"]=-key["q"]
                track.append(key)
    return motion_bytes(parts,tracks)


def build(root):
    dst=Path(root)/"resource/native_environment"
    dst.mkdir(parents=True,exist_ok=True)
    art(dst,"jade_chain",raised())
    art(dst,"jade_coil",folded())
    for level,name in enumerate(("cool","colder","frost","ice")):
        art(dst,"jade_"+name,frost(level))
    (dst/"jade_compass.mot").write_bytes(bank(motion("native_chara/town")))


if __name__=="__main__":
    build(sys.argv[1])
