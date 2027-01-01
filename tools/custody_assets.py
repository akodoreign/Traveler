"""Hojiki's pace into the guest wing, with a pair of joined iron cuffs."""
from math import cos,pi,sin
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh,pm,smdl
from broken_shrine_assets import reach
from court_frames import TEX
from drop_soup_motion import local_matrix,matrix,quaternion,smooth,unit
from foe_fidgets import motion_bytes
from guest_answer_assets import parts
from human_fit import table
from kitsuki_hands import FINGERS,X,Y,Z,orientation
from payroll_props import precise
from root_walk import legs

BANK="native_environment/hojiki_guard"
SCALE=.01125*np.array(table("native_chara/roster.json")["side_hojiki"]["proportions"])
IRON=(61,66,75)
EDGE=(113,124,135)
BRASS=(183,138,58)
TRAVEL=.856
STEPS=68


def feet(frame):
    t=np.clip(frame/17.,0.,4.)
    # Two short strides, then both feet come to rest.
    def step(start,end,u):
        x=np.clip(u,0.,1.)
        return start+(end-start)*smooth(x,.06,.94),.046*sin(pi*x)**2
    first=step(0.,.253,t) if t<2. else step(.253,TRAVEL,t-2.)
    other=step(0.,.547,t-1.) if t<3. else step(.547,TRAVEL,t-3.)
    return first,other


def frame_pose(frame):
    source,named=parts()
    stance=feet(frame)
    centre=(stance[0][0]+stance[1][0])*.5
    sway=sin(pi*frame/17.)
    height=min(y/SCALE[1]+6.+np.sqrt(52.84**2-((x-centre)/SCALE[0])**2-3.5**2) for x,y in stance)
    height=min(height,58.54)-.29*sway**2
    head=.268+.133*smooth(frame,0,22)-.055*smooth(frame,52,66)
    world={}
    solve={}
    for b in source:
        n=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        k=dict(b["keys"][2186])
        side=1 if n[-1]=="F" else -1
        if n in ("pelvis","sheathed"):
            k["p"]=np.array([0.,height,-.73*sway])
        if n.startswith("thigh"):
            x,y=stance[int(side<0)]
            goal=np.array([(x-centre)/SCALE[0]+1.15*side,5.994-.015*side+y/SCALE[1],side*6.12])
            legs(b,named,(local_matrix(k)@parent)[3,:3],goal,solve,side,0.)
        if n.startswith("skirt") and n.endswith("a"):
            phase=(stance[0][0]-stance[1][0])/.3
            theta=int(n[-2])*pi/4.
            fold=.163*abs(phase)*cos(theta)+.198*phase*sin(theta)
            local=(local_matrix(k)@parent)[:3,:3]@matrix(Z,fold)@parent[:3,:3].T
            k["q"]=quaternion(local/np.array(k["s"])[:,None])
        if n in ("spine","head"):
            rotation=matrix(Z,-.112 if n=="spine" else -head)
            k["q"]=quaternion((local_matrix(k)@parent)[:3,:3]@rotation@parent[:3,:3].T)
        if n.startswith("upper"):
            shoulder=(local_matrix(k)@parent)[3,:3]
            wrist=np.array([20.1,72.5+.57*sway*sway,side*8.4])
            reach(b,named,shoulder,wrist,solve,np.array([-.66,-1.,side*.69]))
        if n in solve:
            k["q"]=quaternion((solve[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            sign=side if n.startswith("hand") else (1 if n[-2]=="F" else -1)
            rot=orientation([.772,-.579,-.101*sign],[.06,.32,1.])
            if n.startswith(FINGERS):
                rot=matrix(X,sign*int(n[-1])*.43)@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@parent[:3,:3].T)
        world[b["id"]]=local_matrix(k)@parent
        yield k


def walk():
    source=parts()[0]
    tracks=[[] for b in source]
    for f in range(STEPS+1):
        for track,k in zip(tracks,frame_pose(f),strict=True):
            if track and np.dot(track[-1]["q"],k["q"])<0:k["q"]=-np.array(k["q"])
            track.append(k)
    return motion_bytes(source,tracks)


# The wrist origin is the midpoint of handF and handN. Build the iron in
# that frame. Longitudinal native +X is environment +Z, +Z is left.
def cuff_basis(side):
    centre=np.array([0.,0.,side*8.4])*SCALE
    axis=unit([.9,-.2,-side*.427])
    x=unit(np.cross(Y,axis))
    return centre,axis,x,np.cross(axis,x)


def surface(g,grid,color):
    for row,other in zip(grid,grid[1:]):
        for j in range(len(row)-1):
            quad=np.array([row[j],row[j+1],other[j+1],other[j]])
            g.quad("ink",quad[:,[2,1,0]]*[-1.,1.,1.],col=color)


def oval(g,c,u,v,l,w,r,color):
    normal=unit(np.cross(u,v))
    path=[]
    for n in range(11):
        t=n*pi/5.
        row=[]
        for i in range(25):
            a=i*pi/12.
            mid=c+u*l*cos(a)+v*w*sin(a)
            outward=unit(u*w*cos(a)+v*l*sin(a))
            row.append(mid+r*(outward*cos(t)+normal*sin(t)))
        path.append(row)
    surface(g,path,color)


def chain():
    g=Mesh()
    for side in (-1,1):
        wrist,axis,x,y=cuff_basis(side)
        pivot=wrist-.0115*axis
        for lo,hi in ((-.0055,.0055),):
            hoops=[]
            for h,r in ((lo,.0169),(lo,.0201),(hi,.0201),(hi,.0169),(lo,.0169)):
                hoops.append([pivot+h*axis+r*(x*cos(t)+y*sin(t)) for t in np.linspace(0,2*pi,33)])
            surface(g,hoops,IRON)
            for h in (lo,hi):
                oval(g,pivot+axis*h,x,y,.0196,.0196,.00125,EDGE)
        # The stud and two pierced eyelets face inward, below the cuffs.
        attachment=pivot-y*.017+side*x*.010
        tangent=unit([0.,side*.553,1.])
        oval(g,attachment-.004*Y,tangent,np.cross(tangent,X),.0134,.0079,.00265,BRASS)
    # Alternating iron links follow a shallow hanging arc.
    for i in range(-4,5):
        z=.01782*i
        c=np.array([-.0175,-.043+3.1*z*z,z])
        tangent=unit([0.,6.2*z,1.])
        up=np.cross(tangent,X)
        oval(g,c,tangent,up if i%2 else X,.01136+.000049*i*i,.0079,.00216,EDGE if i%2 else IRON)
    return g


def publish(folder):
    folder.mkdir(exist_ok=True,parents=True)
    (folder/"hojiki_guard.mot").write_bytes(walk())
    data,lo,hi=smdl(precise(chain()),["ink"])
    (folder/"hojiki_cuffs.mdl").write_bytes(data)
    (folder/"hojiki_cuffs.pm").write_text(pm("hojiki_cuffs",lo,hi,[("ink",.7,TEX["ink"])]),encoding="utf8")


if __name__=="__main__":
    publish(Path(sys.argv[1]))
