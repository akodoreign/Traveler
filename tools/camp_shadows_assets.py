"""The two camps. Six quiet footfalls and a bow beneath each awning."""
from functools import lru_cache
from math import atan2,cos,floor,pi,sin
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh,pm,smdl
from borrowed_body_assets import bank
from chapel_cry_assets import hands
from court_frames import TEX
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from human_fit import motion
from kitsuki_hands import FINGERS,X,Y,Z,orientation
from payroll_props import precise
from root_walk import legs

TENTS=[(18.5,14.75),(24.5,17.25),(48.5,17.25),(62.5,7.25)]
LEAD=[-.674,.692,-.617,.671]
SCALES=.01125*np.array([[.970,.997,.970],[.943,.969,.943]])
N=73
WALK="native_environment/meadow_night"
OFFSET=2.855


def at(i,t):
    # The last two paces go straight into the open vestibule.
    u=max(0.,1.-t/3.6)
    return LEAD[i]*u*u,.375*t-1.48,atan2(-LEAD[i]*u/1.8,.375)


def foot(i,t,s):
    k=2*floor((t+.51-(s>0))/2.)+int(s>0)
    a,b,h=at(i,t)
    def plant(j):
        x,z,v=at(i,j)
        return np.array([x-s*.07*cos(v),z+s*.07*sin(v)])
    u=smooth(t,k+.51,k+1.49)
    px,pz=plant(k)*(1.-u)+plant(k+2)*u-[a,b]
    return np.array([px*sin(h)+pz*cos(h),.078*sin(pi*u),pz*sin(h)-px*cos(h)])


@lru_cache(None)
def rig():
    parts=motion("native_chara/town")
    return parts,{b["name"]:b for b in parts}


def pose(i,f):
    parts,named=rig()
    scale=SCALES[int(i==3)]
    t=f/12.
    feet=[foot(i,t,s) for s in (-1,1)]
    bow=smooth(t,1.48,3.65)
    rock=cos(pi*t)
    hip=np.array([0.,(56.51+1.13*rock*rock)*scale[1]-.054*bow,.019*rock])
    for j,plant in enumerate(feet):
        x,y,z=(plant-hip)/scale
        hip[1]=min(hip[1],plant[1]+scale[1]*(6.+max(0.,51.83**2-x*x-(z-(j*2-1)*5.6)**2)**.5))
    world,goals={},{}
    for b in parts:
        n=b["name"]
        key=dict(b["keys"][2186])
        p=world.get(b["parent"],np.eye(4))
        s=1. if n.endswith("F") else -1.
        if n in ("pelvis","sheathed"):key["p"]=hip/scale
        if n.startswith("thigh"):
            ankle=feet[int(s>0)]/scale+Y*(6.018-.018*s)
            legs(b,named,(local_matrix(key)@p)[3,:3],ankle,goals,s,.1*bow)
        # Drape the sleeve and skirt over the moving limbs. Shorten
        # the lower folds vertically when the hips lower under the lintel.
        if n.startswith("skirt"):
            theta=int(n[-2])*pi/4.
            if n.endswith("b"):
                x0=min(a[0] for a in feet)
                x1=max(a[0] for a in feet)
                mid=(x1+x0)*.237+.033
                u=cos(theta)
                v=sin(theta)
                center=np.array([mid+u*(.209+.148*(x1-x0)),.348,.191*v])
                key["p"]=((center/scale)-p[3,:3])@np.linalg.inv(p[:3,:3])
                angle=-(.12+.18*(x1-x0)) if u<-.1 else .02
                basis=b["bind"][:3,:3]@matrix(Z,angle)
                key["q"]=quaternion(basis@p[:3,:3].T)
        if n in ("spine","head"):
            spin=-.083*rock if n=="spine" else .046*rock
            tilt=-.118-.532*bow if n=="spine" else .053+.128*bow
            rot=(local_matrix(key)@p)[:3,:3]@matrix(Z,tilt)@matrix(Y,spin)
            key["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            start=(local_matrix(key)@p)[3,:3]
            target=hip+np.array([.111+.173*bow-s*.075*rock,.052-.043*bow,s*(.181+.014*bow)])
            hands(b,named,start,target/scale,goals,.071)
        if n in goals:key["q"]=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            sign=s if n.startswith("hand") else (1. if n[-2]=="F" else -1.)
            palm=orientation([.84,-.58,-.05*sign],[0.,0.,-sign])
            if n.startswith(FINGERS):palm=matrix(X,sign*.25*int(n[-1]))@palm
            key["q"]=quaternion(b["bind"][:3,:3]@palm@p[:3,:3].T)
        world[b["id"]]=local_matrix(key)@p
        yield key


def movement():
    return bank(rig()[0],[list(pose(i,f)) for i in range(4) for f in range(N)])


WOOD=(97,57,34)
ROPE=(179,146,94)
GILT=(221,176,96)
IVORY=(241,230,192)
BLUE=(68,116,155)
IRON=(47,60,87)


def panel(g,pts,color):
    g.quad("ink",pts,col=color)
    g.quad("ink",pts[::-1],col=color)


def rod(g,a,b,r,c):
    g.tube("ink",a,b,r,10,c)


def crest(g,x,y,z,crab):
    # Crane on blue, claws on iron. Painted on the camp's tally pennant.
    def point(u,v):return x+u*.013,y+v*.013,z
    def stroke(pts,w=.010):
        for start,end in zip(pts,pts[1:]):
            rod(g,point(*start),point(*end),w,IVORY)
    stroke([(10*cos(i*pi/16),10*sin(i*pi/16)) for i in range(33)],.007)
    if crab:
        for s in (-1,1):
            stroke([(0,1),(4*s,0),(3*s,-3),(0,-4)])
            for j in range(3):stroke([(s*3,-j),(s*6,-j*1.45),(s*7,-1.6*j-2)])
            stroke([(s*4,0),(s*6,2),(s*7,5),(s*4,4),(s*3,6)],.012)
    else:
        for s in (-1,1):
            stroke([(0,-2),(s*4,3),(s*8,4),(s*6,1),(0,-3)])
            stroke([(0,-4),(s*6,-1)],.008)
            stroke([(0,-3),(s*2,-7)],.009)
        stroke([(0,-1),(0,5),(2,6),(4,5)],.012)


def awning(crab):
    g=Mesh()
    main=IRON if crab else BLUE
    light=(184,167,133) if crab else (215,212,181)
    for s in (-1.,1.):
        # A pitched extension of the existing tent. No middle pole in
        # the opening. The actor must clear the old ridge post at +1.50.
        for j in range(8):
            def edge(k,d):
                return s*k*.182,1.715-.086*k-.022*sin(k*pi/4.),d
            color=main if j in (0,7) else tuple(c+(j%2)*9 for c in light)
            panel(g,[edge(j,-.16),edge(j,1.62),edge(j+1,1.62),edge(j+1,-.16)],color)
            rod(g,edge(j,-.169),edge(j,1.54),.007,ROPE)
            rod(g,edge(j,-.163),edge(j+1,-.163),.023,main)
        panel(g,[(s*1.394,0.,.008),(s*1.394,.995,.008),(s*1.394,.995,1.582),
                   (s*1.394,0.,1.582)],light)
        panel(g,[(s*.575,0.,.008),(s*.575,1.377,.008),(s*1.394,1.039,.008),
                 (s*1.394,0.,.008)],light)
        panel(g,[(0.,1.224,.006),(0.,1.705,.006),(s*.589,1.411,.006),
                 (s*.589,1.224,.006)],light)
        for x in (.594,1.345):
            rod(g,(x*s,.001,-.025),(x*s,1.42 if x<1. else 1.065,-.025),.031,WOOD)
            for h in [.118,.164,.892,.94]:
                rod(g,(s*x,h,-.025),(s*x,h+.03,-.025),.035,ROPE)
        rod(g,(s*1.345,1.001,-.015),(s*1.779,.061,-.742),.007,ROPE)
        rod(g,(s*1.787,0.,-.747),(s*1.787,.143,-.747),.022,WOOD)
        for y,t in [(0.,.149),(.184,.026),(.934,.094)]:
            g.box("ink",min(s*.604,s*1.36),max(s*.604,s*1.36),y,y+t,-.012,.009,col=main)
    rod(g,(-.625,1.243,-.014),(.625,1.243,-.014),.026,WOOD)
    rod(g,(-.608,1.27,-.02),(.608,1.27,-.02),.013,GILT)
    for j in range(16):
        x=(j-8)*.17
        edge=lambda a:1.641-.52*abs(a)
        panel(g,[(x,0.,1.438),(x,edge(x),1.438),(x+.17,edge(x+.17),1.438),
                 (x+.17,0.,1.438)],(37,27,30))
    g.box("ink",-1.345,1.345,0.,.00018,.109,1.445,col=(78,52,39))
    return g


def tally(n):
    g=Mesh()
    col=IRON if n==4 else BLUE
    rod(g,(-.225,1.365,0.),(.225,1.365,0.),.017,WOOD)
    g.box("ink",-.176,.176,.366,1.36,-.012,0.,col=col)
    for x in (-.166,.166):
        g.box("ink",x-.007,x+.007,.388,1.352,-.017,-.011,col=GILT)
    for i in range(n):
        g.box("ink",-.089,.089,.727-i*.055,.748-i*.055,-.02,-.013,col=GILT)
    crest(g,0.,1.006,-.024,n==4)
    for i in range(14):
        rod(g,(-.157+i*.024,.366,0.),(-.157+i*.024,.304+.012*sin(i),-.012),.005,GILT)
    return g


def lantern():
    g=Mesh()
    rod(g,(0.,0.,0.),(0.,1.316,0.),.019,WOOD)
    rod(g,(0.,1.265,0.),(0.,1.265,-.228),.017,WOOD)
    rod(g,(0.,1.265,-.18),(0.,1.162,-.18),.008,ROPE)
    g.tube("ink",(0.,.839,-.18),(0.,1.171,-.18),.093,20,(245,172,81))
    for i in range(11):
        y=.824+i*.034
        thick=.024 if i in (0,10) else .004
        g.tube("ink",(0.,y,-.18),(0.,y+thick,-.18),.097,20,WOOD if thick>.01 else (175,89,44))
    rod(g,(0.,.832,-.18),(0.,.72,-.18),.009,(162,43,32))
    return g


def curtain():
    g=Mesh()
    for j in range(20):
        edge=lambda k,y:(k*.030,y,.025*cos(k*pi/2.)+.009*sin(k*pi/5.))
        for low,high,color in [(0.,.109,IRON),(.109,.132,GILT),(.132,1.218,(128,95,69))]:
            panel(g,[edge(j,low),edge(j,high),edge(j+1,high),edge(j+1,low)],color)
    return g


def assets():
    for name,g in [("blue",awning(False)),("iron",awning(True)),("lantern",lantern()),("flap",curtain()),
                   *((f"tally{n}",tally(n)) for n in range(1,5))]:
        tag="meadow_"+name
        data,lo,hi=smdl(precise(g),list(g.parts))
        yield tag+".mdl",data
        yield tag+".pm",pm(tag,lo,hi,[("ink",.48 if name=="lantern" else .86,TEX["ink"])]).encode()
    yield "meadow_night.mot",movement()


if __name__=="__main__":
    dst=Path(sys.argv[1])
    dst.mkdir(parents=True,exist_ok=True)
    for name,blob in assets():
        (dst/name).write_bytes(blob)
