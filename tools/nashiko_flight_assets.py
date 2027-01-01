"""Fit the Empress's kimono for the last flight and build the forest crossroads."""
from math import pi,sin,cos
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import orb
from chapel_cry_assets import hands
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from human_fit import frame,mesh,motion,skin
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from outrun_shadow_assets import feet,root,rig
from river_charge_assets import art
from root_walk import legs

SIZE=.01125*np.array([.97,.975,.97])
TERRAIN="court_forks"
RIG="court_escape"


def pose(f):
    # 0..24 recoil and pivot on bent knees, 24..48 two running steps,
    # 48..120 four more footfalls, plant both feet and recoil at the line.
    parts,named=rig()
    t=(f-24)/12.
    launch=smooth(f,14.,24.)
    struck=sin(pi*smooth(f,0.,17.))
    stop=smooth(f,91.,110.)
    gait="door" if t>=4. else "run"
    stride=t-2. if t>=4. else t
    targets=[]
    for side in (-1,1):
        step=feet(gait,stride,side)
        ready=np.array([side*.055,0.,side*.083])
        targets.append(ready+(step-ready)*launch)
    hip,_,_=root(gait,stride,SIZE,targets)
    hip[1]-=.033*struck+.032*stop
    # The back panel clears the gravel while the last stride shortens.
    hip[1]+=.003*max(0.,1.-abs(f-90.)/3.)
    wave=cos(t*pi)*launch*(1.-stop)
    fold=(targets[1][0]-targets[0][0])/.60
    pitch=.073+.184*launch-.504*struck-.414*stop
    keys=[];world={};goals={}
    for b in parts:
        n=b["name"]
        key=dict(b["keys"][2186])
        parent=world.get(b["parent"],np.eye(4))
        side=1 if n.endswith("F") else -1
        if n in ("pelvis","sheathed"):key["p"]=hip/SIZE
        if n.startswith("thigh"):
            target=targets[int(side>0)]/SIZE+Y*6.48
            legs(b,named,(local_matrix(key)@parent)[3,:3],target,goals,side,0.)
        if n in ("spine","head") or n.startswith("skirt") and n.endswith("a"):
            if n=="spine":
                rot=matrix(Z,-pitch)@matrix(Y,.086*wave+.21*struck)
            elif n=="head":
                rot=matrix(Z,.72*pitch-.17*struck)@matrix(Y,.57*sin(f*.24)*stop+.442*struck)
            else:
                theta=int(n[-2])*pi/4.
                lift=.32*abs(fold)*cos(theta)+.397*fold*sin(theta)
                rot=matrix(Z,lift+.061*launch)
            local=(local_matrix(key)@parent)[:3,:3]@rot@np.linalg.inv(parent[:3,:3])
            key["q"]=quaternion(local/np.array(key["s"])[:,None])
        if n.startswith("upper"):
            shoulder=(local_matrix(key)@parent)[3,:3]
            target=hip+np.array([.146-side*.19*wave,.128-.063*wave*side,side*.232])
            target+=np.array([.048,.187,-side*.039])*struck
            target+=np.array([.141,.149,.032])*stop
            hands(b,named,shoulder,target/SIZE,goals,.15)
        if n in goals:key["q"]=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            if n.startswith(FINGERS):side=1 if n[-2]=="F" else -1
            palm=orientation([1.-.81*stop,.21+stop,side*.03],[0.,-1.,side*.42])
            if n.startswith(FINGERS):palm=matrix(X,side*.23*(1.-stop)*int(n[-1]))@palm
            key["q"]=quaternion(b["bind"][:3,:3]@palm@np.linalg.inv(parent[:3,:3]))
        world[b["id"]]=local_matrix(key)@parent
        keys.append(key)
    return keys,{b["name"]:world[b["id"]] for b in parts}


def forks():
    # Shared vertices on the radial grid keep the individual tracks smooth.
    # Feet land on the flat strip between sloped banks of moss and litter.
    g=Mesh();rng=np.random.default_rng(453)
    pts=[];colors=[];tri=[]
    N=144
    for j in range(72):
        radius=j*.147+max(0,j-51)*.81
        for i in range(N):
            a=2*pi*i/N
            x,z=radius*sin(a),radius*cos(a)
            off=radius*abs(sin(a-round(a*4/pi)*pi/4))
            edge=smooth(off,.43+.08*sin(7*x),.94+.24*sin(9*z))
            moss=np.array([43.,89.,68.])+np.array([16.,21.,0.])*sin(4*x+z)
            dust=np.array([157.,125.,82.])+np.array([16.,18.,25.])*cos(3*x+4*z)
            color=(moss*edge+dust*(1.-edge))*(1.-.45*smooth(radius,4.8,8.))
            h=edge*.094*(1.-cos(5*x+2*z))
            pts.append((x,h,z))
            colors.append(color*(1.+.103*sin(6*x-4.11*z)+rng.uniform(-.07,.07)))
            if j:
                u=j*N+i;v=j*N+(i+1)%N
                tri.append((u-N,u,v))
                if j>1:tri.append((u-N,v,v-N))
    g.tris("ink",pts,tri,np.array(pts)[:,::2],col=colors)
    for _ in range(1460):
        a=rng.uniform(0,2*pi);r=rng.uniform(.76,8.6)
        x,z=r*sin(a),r*cos(a)
        w=rng.uniform(.012,.044)
        leaf=(184,112,45) if rng.integers(4)==0 else (124,123,55)
        g.quad("ink",[(x-w,.003,z+.22*w),(x,.014,z+w),(x+w,.006,z),(x,.004,z-1.37*w)],col=leaf)
    return g


def sentries():
    # Back-lit human shapes only. The original conditional scenes identify
    # each company after the cut. Never show a particular banner or face.
    g=Mesh()
    for path in ("native_human/side_townguard","native_tailoring/L_scout_crab2"):
        a=mesh(path)[0]
        pts=skin(a.points,a.weights(),a.bones,frame("native_environment/court_jade_time",29))
        _,index=np.unique(np.round(pts*.39),axis=0,return_inverse=True)
        index=index.ravel()
        vertices=np.column_stack([np.bincount(index,weights=v)/np.bincount(index) for v in pts.T])
        tris=index[np.concatenate(a.faces).reshape(-1,3)]
        tris=tris[(tris[:,0]!=tris[:,1])&(tris[:,1]!=tris[:,2])&(tris[:,2]!=tris[:,0])]
        for i in (-1,0,1):
            xyz=vertices[:,[2,1,0]]*np.array([.0117,.01135+.0005*i,-.01135])
            xyz+=[i*.448,-xyz[:,1].min(),abs(i)*.31]
            g.tris("ink",xyz,tris,xyz[:,:2],col=(28,34,42) if i else (47,49,60))
    for i in (-1,0,1):
        h=1.211+.053*i
        x=i*.448;z=abs(i)*.31+.019
        orb(g,x,h-.044,z,.093,.131,.102,(40,36,40))
        g.tube("ink",(x,h+.061,z),(x,h+.082,z),.208,14,col=(65,52,47))
        for j in range(15):
            u,v=2*pi*j/15,2*pi*(j+1)/15
            g.tris("ink",[(x,h+.18,z),(x+.21*cos(v),h+.077,z+.21*sin(v)),
                          (x+.21*cos(u),h+.077,z+.21*sin(u))],[(0,1,2)],[(0,0),(0,1),(1,0)],col=(57,46,42))
    return g


def vapor():
    g=Mesh()
    for j in range(4):
        orb(g,.02*sin(j*2.),.031*j,-.03*j,.026+.006*j,.038,.039,(158,225,244),sides=7,rings=4)
    return g


def build(out):
    out.mkdir(parents=True,exist_ok=True)
    art(out,TERRAIN,forks())
    art(out,"court_vapor",vapor(),True)
    art(out,"court_sentries",sentries())
    (out/(RIG+".mot")).write_bytes(bank(rig()[0],(pose(f)[0] for f in range(121))))


if __name__=="__main__":
    build(Path(sys.argv[1]))
