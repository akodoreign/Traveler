"""Light on Hiruto's wall. Motion is in the runner's local forward, up, left frame."""
from functools import lru_cache
from math import cos, floor, pi, sin
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh,pm,smdl
from chapel_cry_assets import hands
from court_frames import TEX
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from human_fit import mesh,motion
from jade_compass_assets import HARUKI,SHIZUE
from kitsuki_hands import FINGERS,X,Y,Z,orientation
from payroll_props import precise
from root_walk import legs

BANK="native_environment/over_rail"
TRACKS=("tiles","screens","stair","vault","door","uncle","run","phoenix")
STEP=.58
RISE=.18
POST=1.124
OCHRE=(196,129,61)
GILT=(237,183,76)
WOOD=(109,51,32)
LACQUER=(66,31,27)
SLATE=(54,60,75)
CLAY=(114,86,73)
PAPER=(236,204,155)


def stride(k,t):
    if k in ("door","uncle"):
        return STEP*(min(t,4.)-4.)
    retreat=0.
    if k in ("tiles","screens"):
        retreat=.274*(smooth(t,3.6,4.45)-smooth(t,4.59,7.7))
    return STEP*(t-4.)-retreat


def landing(k,j,t):
    # Each of six footfalls clears two treads. First and last on the flat.
    y=RISE*min(6,max(j-1,0)) if k=="stair" else 0.
    x=STEP*(j-4.)
    if k=="tiles" and j==4:x-=.224*smooth(t,3.8,4.33)
    if k=="screens" and j==4:x-=.207
    if k in ("door","uncle"):x=min(x,0.)
    return np.array([x,y,0.])


def feet(k,t,s):
    # 64% of a stride between planting a foot and lifting it. The brief
    # overlap in flight allows a genuine running gait instead of sliding.
    if k=="uncle" or k=="door" and t>=5.38:
        return np.array([s*.042,0.,s*.081])
    j=2*floor((t+.26-(s>0))/2.)+int(s>0)
    a=landing(k,j,t)
    b=landing(k,j+2,t)
    if k=="door":
        if j>=4:a[0]=s*.042
        if j+2>=4:b[0]=s*.042
    u=smooth(t-j,.32,1.74)
    lift=sin(pi*u)
    x=a[0]+(b[0]-a[0])*u-stride(k,t)
    y=a[1]+(b[1]-a[1])*smooth(u,0.,.73)+.136*lift
    if k=="stair":
        # Pick up the toe before the sole crosses the projecting nosing.
        y+=.136*(smooth(t-j,.18,.454)-smooth(t-j,.98,1.72))
    z=s*.074
    if k=="vault":
        u=smooth(t,2.982,3.86)-smooth(t,4.193,5.019)
        arc=max(0.,1.-((t-4.)/1.063)**2)
        y=max(y,.663*arc+.072*u)
        x=x*(1.-u)+u*(.05+s*.164)
        z-=u*.177
    return np.array([x,y,z])


def root(k,t,size,targets):
    # Thigh and shin reach 52 units together. Lower the hips with the
    # loaded knee at each plant and let the centre of mass arc over the rail.
    bend=.038*sin(pi*t)**2
    stumble=(smooth(t,3.57,4.38)-smooth(t,4.5,5.94)) if k in ("tiles","screens") else 0.
    lift=0.
    if k=="vault":lift=.492*max(0.,1.-((t-4.)/1.27)**2)
    if k=="stair":lift=RISE*max(0.,min(t-1.,6.))
    halt=1. if k=="uncle" else smooth(t,3.5,5.3) if k=="door" else 0.
    hip=np.array([0.,size[1]*(56.5+2.1*halt)+bend*(1.-halt)+lift-.076*stumble,
                  .017*cos(t*pi)*(1.-halt)])
    for i,target in enumerate(targets):
        dx,dy,dz=(target-hip)/size
        hip[1]=min(hip[1],target[1]+size[1]*(6.05+max(0.,51.83**2-dx*dx-(dz-(2*i-1)*5.6)**2)**.5))
    return hip,stumble,halt


@lru_cache(None)
def rig():
    parts=motion("native_chara/town")
    return parts,{b["name"]:b for b in parts}


def pose(k,f):
    parts,named=rig()
    size=HARUKI if k=="phoenix" else SHIZUE
    t=f/12.
    feetpos=[feet(k,t,s) for s in (-1,1)]
    hip,stumble,halt=root(k,t,size,feetpos)
    bound=smooth(t,2.99,3.94)-smooth(t,4.1,5.11) if k=="vault" else 0.
    touch=smooth(t,3.31,3.79)-smooth(t,4.118,4.66) if k=="vault" else 0.
    point=smooth(t,.03,1.57)-.46*smooth(t,5.,8.) if k=="uncle" else 0.
    pitch=.062+.19*(1.-halt)+.19*stumble+.18*bound+.11*point
    slope=cos(pi*t)*(1.-halt)
    world,goals={},{}
    for b in parts:
        n=b["name"]
        key=dict(b["keys"][2186])
        parent=world.get(b["parent"],np.eye(4))
        s=1 if n[-1]=="F" else -1
        if n in ("pelvis","sheathed"):key["p"]=hip/size
        if n.startswith("thigh"):
            ankle=feetpos[int(s>0)]/size+Y*(6.001-.018*s)
            legs(b,named,(local_matrix(key)@parent)[3,:3],ankle,goals,s,0.)
        if n.startswith("skirt") and n.endswith("a"):
            theta=int(n[-2])*pi/4.
            swing=(feetpos[1]-feetpos[0])[0]/.59
            fold=.32*abs(swing)*cos(theta)+.35*swing*sin(theta)
            local=(local_matrix(key)@parent)[:3,:3]@matrix(Z,fold)@matrix(X,.27*bound)@parent[:3,:3].T
            key["q"]=quaternion(local/np.array(key["s"])[:,None])
        if n in ("spine","head"):
            turn=.04*slope if n=="spine" else .13*stumble
            angle=-pitch if n=="spine" else pitch*.74-.099*stumble+.132*point
            local=(local_matrix(key)@parent)[:3,:3]@matrix(Z,angle)@matrix(Y,turn)@parent[:3,:3].T
            key["q"]=quaternion(local)
        if n.startswith("upper"):
            shoulder=(local_matrix(key)@parent)[3,:3]
            if s<0 and k!="run":
                target=hip+np.array([.306+.018*slope,.235+.029*slope,-.215])
            else:
                target=hip+np.array([.134-s*.161*slope,.125-.042*slope*s,s*(.201+.115*stumble)])
                target+=np.array([.245,.212,-.062])*point
                if k=="vault" and s>0:
                    target[1]+=.195*(smooth(t,2.53,3.06)-smooth(t,3.31,3.84))
                if touch and s>0:
                    post=np.array([-stride(k,t)-.063,POST+.017,.265])
                    target+=(post-target)*touch
            hands(b,named,shoulder,target/size,goals,.1)
        if n in goals:
            key["q"]=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            side=s if n.startswith("hand") else (1 if n[-2]=="F" else -1)
            if side<0 and k!="run":
                palm=orientation([1.,.269,.03],[0.,-1.,0.])
                curl=-.640
            else:
                palm=orientation([1.,.14-.14*touch,.026],[0.,-1.,0.])
                curl=side*.292*(1.-touch)*(1.-point)
            if n.startswith(FINGERS):palm=matrix(X,curl*int(n[-1]))@palm
            key["q"]=quaternion(b["bind"][:3,:3]@palm@np.linalg.inv(parent[:3,:3]))
        world[b["id"]]=local_matrix(key)@parent
        yield key


def bank():
    source=rig()[0]
    tracks=[[] for _ in source]
    for k in TRACKS:
        for f in range(97):
            for track,key in zip(tracks,pose(k,f),strict=True):
                if track and np.dot(track[-1]["q"],key["q"])<0:key["q"]=-np.asarray(key["q"])
                track.append(key)
    return motion_bytes(source,tracks)

def bar(g,x0,x1,y0,y1,z0,z1,c):
    g.box("ink",x0,x1,y0,y1,z0,z1,col=c,faces="nsewtb")


def plaster():
    g=Mesh()
    bar(g,-8.,8.,-2.,5.,.95,1.04,(216,180,134))
    for i in range(-5,6):
        x=i*1.55
        bar(g,x-.047,x+.047,-2.,4.,.911,.973,WOOD)
        for h in (1.82,2.09,2.74):
            bar(g,x-.076,x+.076,h,h+.08,.88,.94,OCHRE)
    for h in (-.39,2.127,2.81,3.39):
        bar(g,-8.,8.,h,h+.096,.84,1.,LACQUER)
        bar(g,-8.,8.,h+.016,h+.028,.832,.841,GILT)
    return g


def walk():
    g=Mesh()
    for i in range(-18,18):
        x=.29*i
        bar(g,x+.001,x+.289,-.095,0.,-1.52,.95,(145+6*(i%3),89,54))
    bar(g,-5.,5.,-.465,-.069,-1.496,.88,WOOD)
    return g


def roofs(slide=False):
    g=Mesh()
    for i in range(-17,18):
        for j in range(-4,4):
            if slide!=(i==0 and j==0) or (i==-1 and j==0):continue
            x=i*.29;z=j*.32
            tint=tuple(v+6*((i+j)%3) for v in SLATE)
            bar(g,x-.1445,x+.1445,-.059,0.,z-.159,z+.159,tint)
            g.tube("ink",(x-.144,-.002,z+.147),(x+.144,-.002,z+.147),.013,10,col=tint)
    if not slide:
        # A missing tile leaves the loose one room to skid backwards.
        bar(g,-5.,5.,-.154,-.062,-1.39,.98,LACQUER)
        bar(g,-.434,-.374,-.059,-.004,-.159,.159,SLATE)
    return g


def screen():
    g=Mesh()
    bar(g,-.015,.015,0.,1.74,-.49,.49,PAPER)
    for z in (-.484,-.163,.163,.484):
        bar(g,-.024,.024,0.,1.74,z-.009,z+.009,WOOD)
    for i in range(10):
        y=i*.19
        bar(g,-.027,.027,y,y+.019,-.49,.49,WOOD)
    bar(g,-.035,.035,0.,.176,-.49,.49,LACQUER)
    bar(g,-.038,.038,.132,.138,-.49,.49,GILT)
    return g


def stair():
    g=Mesh()
    for i in range(13):
        x=STEP*(-3.25+.5*i);y=.09*i
        a=x if i else -5.;b=x+.29 if i!=12 else 5.
        bar(g,a,b,-.41,y-.027,-.836,.95,WOOD)
        bar(g,a-.013,b,y-.027,y,-.855,.95,(190,134,86))
        bar(g,a-.018,a-.013,y-.026,y-.019,-.855,.95,OCHRE)
    return g


def rail():
    g=Mesh()
    for z in (-.795,.265):
        bar(g,-.104,.014,0.,1.086,z-.057,z+.057,LACQUER)
        bar(g,-.126,.036,1.068,1.107,z-.08,z+.08,OCHRE)
        bar(g,-.043,.046,1.107,1.130,z-.063,z+.063,WOOD)
        bar(g,-.12,.03,.107,.152,z-.074,z+.074,GILT)
    for y in (.103,.412):
        bar(g,-.074,-.016,y,y+.044,-1.44,.91,WOOD)
        bar(g,-.079,-.011,y+.044,y+.053,-1.44,.91,OCHRE)
    for i in range(-10,7):
        z=i*.121
        bar(g,-.064,-.026,.13,.42,z-.013,z+.013,LACQUER)
    return g


def threshold():
    g=Mesh()
    # The front wall is a cutaway, as in the native hall.
    bar(g,.48,.59,0.,2.35,.46,.96,(236,189,129))
    bar(g,.438,.609,0.,2.35,.35,.461,LACQUER)
    bar(g,.452,.59,1.795,2.02,-1.01,.378,WOOD)
    bar(g,.45,.595,1.78,1.798,-1.03,.461,GILT)
    bar(g,.62,3.117,.001,.007,-1.21,.912,(198,168,116))
    for x in (.66,1.79,2.988):bar(g,x,x+.026,.007,.013,-1.21,.89,(64,78,60))
    return g


def shadow(part):
    """Project the game's Red-shadow Oni onto a vertical plane in the hall.

    Cast from slightly off its right side so the head faces the approaching
    door. Separate shoulder pivots let the claws crawl across the plaster.
    """
    g=Mesh()
    body=mesh("native_foe/EP134")[0]
    bones=np.array(body.bones)[body.weights().argmax(axis=1)]
    mask=np.where(bones=="arm1",-1,np.where(bones=="arm-1",1,0))
    x,y,z=body.points.T
    projected=np.column_stack((.57*x+.822*z,y))*.011
    # Sample the projected mesh by intersecting horizontal lines with its
    # triangles. Each strip is subdivided at gaps between the legs or horns.
    tri=body.faces[0]
    tri=tri[np.median(mask[tri],axis=1)==part]
    p=projected[tri]
    lo=p[:,:,1].min(axis=1);hi=p[:,:,1].max(axis=1)
    origin=(part*.226,.913 if part else 0.)
    for j in range(-6,249):
        h=j*.005
        active=p[(lo<=h)&(hi>h)]
        if not len(active):continue
        x,y=active.transpose(2,0,1)
        u,v=np.roll(x,-1,1),np.roll(y,-1,1)
        hit=(y>h)!=(v>h)
        xx=x[hit]+(u[hit]-x[hit])*(h-y[hit])/(v[hit]-y[hit])
        spans=sorted(map(tuple,np.sort(xx.reshape((-1,2)),axis=1)))
        merged=[]
        for a,b in spans:
            if not merged or a>merged[-1][1]+.014:merged.append([a,b])
            else:merged[-1][1]=max(merged[-1][1],b)
        for a,b in merged:
            a-=origin[0];b-=origin[0]
            if b-a<.001:continue
            # A warm fringe shows the moving edge against the dark panels.
            for i,(pad,shade) in enumerate(((.014,(165,18,35)),(0.,(48,10,23)))):
                base=h-origin[1];depth=i*-.001
                g.quad("ink",[(a-pad,base,depth),(a-pad,base+.0051,depth),
                              (b+pad,base+.0051,depth),(b+pad,base,depth)],col=shade)
    return g


ART={"wall":plaster,"boards":walk,"roofs":roofs,"slip":lambda:roofs(True),"paper":screen,
     "stair":stair,"rail":rail,"sill":threshold,
     "spirit":lambda:shadow(0),"near":lambda:shadow(-1),"far":lambda:shadow(1)}


def assets():
    for name,source in ART.items():
        name="outrun_"+name
        g=precise(source())
        raw,lo,hi=smdl(g,list(g.parts))
        yield name+".mdl",raw
        yield name+".pm",pm(name,lo,hi,[(k,.63,TEX[k]) for k in g.parts]).encode()
    yield "over_rail.mot",bank()


if __name__=="__main__":
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True,parents=True)
    for name,data in assets():
        (folder/name).write_bytes(data)
        print(name,len(data))
