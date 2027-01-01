"""Kamatori at sunset, the book in the study, and the tray inside Hoju's chest."""
from functools import lru_cache
from math import cos,pi,sin
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh,pm,smdl
from broken_shrine_assets import reach
from court_frames import TEX
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from human_fit import motion,table
from kitsuki_hands import FINGERS,X,Y,Z,orientation
from payroll_props import precise
from quarry_motion import blend

BANK="native_environment/hoju_visit"
KINDS=("trav_haruki","side_acolyte","trav_shizue")
STEP=195
OPEN=390
STOP=574
FEET=(.0007,.0095,.0002)
TABLE=.532
HINGE=.700
DECK=.2426
GRIP=.456


def scale(n):
    dims=table("native_chara/roster.json")[KINDS[n]]["proportions"]
    return np.array(dims)*.01125


@lru_cache(None)
def rig(n):
    parts=motion("native_environment/chapel_rite" if n==2 else "native_chara/town")
    return parts,{b["name"]:b for b in parts}


def read(f):
    lift=smooth(f,38.,68.)
    wait=max(f-68.,0.)
    return (.305-.042*lift,.779+.082*lift+.003*sin(wait*.106))


def angle(f):
    return 1.677*smooth(f,32.,84.)


def tray(f):
    return (.497-.158*smooth(f,141.,177.),.186+.246*smooth(f,131.,169.))


def wrist(n,f,s):
    if n!=2:
        x,y=read(f)
        return np.array([x-.099-.043*(1.-smooth(f,12.,33.)),y-(.06974 if n==0 else .0702)-.008*(1.-smooth(f,24.,38.)),
                  s*(.201+.014*(1.-smooth(f,14.,29.)))])
    a=angle(min(f,58.))
    pull=np.array([HINGE-GRIP*cos(a)+.023*sin(a)-.065,
                   DECK+GRIP*sin(a)+.023*cos(a)-.015,-.094])
    start=np.array([.164,.275,s*.176])
    wait=np.array([.354,.345,s*.183])
    if s<0:
        start+=(pull-start)*smooth(f,0.,30.)
        start+=(wait-start)*smooth(f,58.,87.)
    else:start+=(wait-start)*smooth(f,62.,87.)
    x,y=tray(f)
    pickup=np.array([x-.087,y-.007830-.013*(1.-smooth(f,121.,131.)),
                     s*(.122+.062*(1.-smooth(f,109.,124.)))])
    start[0]+=(pickup[0]-start[0])*smooth(f,87.,100.)
    start[1]+=(pickup[1]-start[1])*smooth(f,96.,110.)
    start[2]+=(pickup[2]-start[2])*smooth(f,95.,111.)
    return start


def pose(n,f,bad=None):
    parts,named=rig(n)
    world={}
    solve={}
    pickup=n==2
    size=scale(n)
    span=1.045 if pickup else 1.
    if pickup:
        push=smooth(f,0.,26.)-smooth(f,40.,83.)
        low=smooth(f,69.,105.)-smooth(f,133.,173.)
        lean=.146+.035*push+.151*smooth(f,45.,63.)+.396*low
        nod=.326-.28*low-.127*push-.061*smooth(f,163.,181.)
        twist=-.179*push
    else:
        weight=smooth(f,0.,22.)-smooth(f,40.,73.)
        lean=.118+.133*weight+.026*smooth(f,131.,157.)
        nod=.497+.09*weight+.039*sin(.169*f)+.114*smooth(f,148.,178.)
        twist=.162-.276*smooth(f,70.,99.)+.222*smooth(f,106.,135.)-.204*smooth(f,145.,175.)
    for b in parts:
        name=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        orig=b["keys"][43 if pickup else 2186]
        k=dict(orig)
        if name in ("head","spine"):
            r=matrix(Z,-(nod if name=="head" else lean))
            if name=="head":r=r@matrix(Y,twist)
            turn=(local_matrix(k)@parent)[:3,:3]@r@np.linalg.inv(parent[:3,:3])
            k["q"]=quaternion(turn/np.array(k["s"])[:,None])
        if name.startswith("upper"):
            s=1 if name[-1]=="F" else -1
            shoulder=(local_matrix(k)@parent)[3,:3]
            target=(wrist(n,f,s)-Y*FEET[n])/size/np.array([span,1.,span])
            if pickup:
                d=smooth(f,64.,88.)
                guide=[-.32+.69*d,.3*d,s*(1.-.4*d)]
            else:guide=[cos(3.79),-.15,s*sin(3.79)]
            reach(b,named,shoulder,target,solve,np.array(guide))
        if name in solve:
            k["q"]=quaternion((solve[name]@np.linalg.inv(parent))[:3,:3])
            if not pickup:k=blend(orig,k,smooth(f,0.,14.))
        if name.startswith(("hand",)+FINGERS):
            side=name[-1] if name.startswith("hand") else name[-2]
            s=1 if side=="F" else -1
            rot=orientation([1.,0.,0.] if pickup else [1.,1.57,-1.42*s],[0.,-s,0.])
            k["q"]=quaternion(b["bind"][:3,:3]@rot@parent[:3,:3].T)
            k=blend(orig,k,smooth(f,0.,18.) if s<0 or not pickup else smooth(f,55.,86.))
        world[b["id"]]=local_matrix(k)@parent
        if bad is not None and name in ("handF","handN") and (pickup or f>=14):
            s=1 if name=="handF" else -1
            got=world[b["id"]][3,:3]*size*np.array([span,1.,span])+Y*FEET[n]
            err=np.linalg.norm(got-wrist(n,f,s))
            if err>.0005:bad.append((n,f,side,round(float(err),5)))
        yield k


def poses(n,f):
    world={}
    result={}
    for b,k in zip(rig(n)[0],pose(n,f),strict=True):
        result[b["name"]]=world[b["id"]]=local_matrix(k)@world.get(b["parent"],np.eye(4))
    return result


def bank():
    parts=rig(0)[0]
    tracks=[[] for b in parts]
    errors=[]
    for n in range(3):
        assert [b["name"] for b in parts]==[b["name"] for b in rig(n)[0]]
        for f in range(STEP if n<2 else STOP-OPEN+1):
            for a,k in zip(tracks,pose(n,f,errors),strict=True):
                if a and np.dot(a[-1]["q"],k["q"])<0:k["q"]=-np.array(k["q"])
                a.append(k)
    assert not errors,errors[:9]
    return motion_bytes(parts,tracks)

WOOD=(149,78,38)
DARK=(74,39,25)
GOLD=(225,162,79)
INLAY=(125,64,31)
INK=(64,40,33)
PAPER=(249,226,181)
SILK=(44,78,106)


def desk():
    # Reader at -0.36, Shizue at +0.38; local origin on the floor.
    g=Mesh()
    for x in (-.85,.85):
        for z in (-.155,.155):
            g.box("wood",x-.041,x+.041,0,.707,z-.038,z+.038,col=DARK)
            g.box("ink",x-.045,x+.045,.056,.077,z-.04,z+.04,col=GOLD)
    # A low writing board on the left, the taller tea shelf above the box.
    g.box("wood",-.92,-.037,TABLE-.043,TABLE,-.225,.225,col=WOOD,faces="nsewtb")
    g.box("wood",-.046,.925,.743,.786,-.17,.21,col=WOOD,faces="nsewtb")
    for x in (.0,.845):
        g.box("wood",x-.044,x+.044,0,.759,.13,.202,col=DARK)
    g.box("ink",-.905,-.026,TABLE-.022,TABLE-.017,-.226,-.224,col=GOLD)
    g.box("ink",-.046,.925,.752,.761,-.171,-.169,col=GOLD)
    # A narrow book stand leaves space on both sides for the reader’s fingers.
    for x in (-.412,-.308):
        g.box("wood",x-.011,x+.011,TABLE,.765,-.153,-.053,col=DARK)
    g.box("wood",-.44,-.28,.761,.779,-.198,-.03,col=WOOD)
    for x in (.114,.679):
        g.tube("ink",(x,.786,.083),(x,.861,.083),.044,28,col=(181,97,54))
        g.tube("ink",(x,.858,.083),(x,.862,.083),.045,28,col=GOLD)
        g.tube("ink",(x,.862,.083),(x,.863,.083),.039,28,col=DARK)
    return g


def leaves():
    g=Mesh()
    g.box("ink",-.146,.146,0,.005,-.098,.098,col=(65,42,47),faces="nsewtb")
    for s in (-1,1):
        x=s*.072
        g.box("silk",x-.070,x+.070,.005,.019,-.096,.096,col=PAPER)
        for i in range(5):
            for j in range(14 if i or s>0 else 6):
                dz=.076-j*.011
                dx=x-.05+i*.024
                off=((i*7+j*11)%5)*.0006
                g.box("ink",dx,dx+.009+off,.019,.0197,dz,dz+.0018,col=INK)
                g.box("ink",dx+off,dx+.002+off,.019,.0198,dz-.003,dz+.005,col=INK)
        g.box("ink",x+.045,x+.061,.019,.020,-.087,-.071,col=(179,35,20))
    return g


def tray_mesh():
    g=Mesh()
    g.box("wood",-.123,.123,0,.008,-.060,.060,col=INLAY,faces="nsewtb")
    g.box("silk",-.12,.12,.008,.014,-.058,.058,col=SILK)
    for z in (-.058,.058):
        g.box("ink",-.123,.123,.008,.016,z-.002,z+.002,col=GOLD)
    return g


def lining():
    g=Mesh()
    g.box("silk",-.292,.292,.031,.094,-.15,.15,col=(100,33,24))
    g.box("wood",-.059,.059,.094,.186,-.052,.052,col=DARK)
    return g


def handle():
    g=Mesh()
    for x in (.051,.137):
        g.tube("ink",(x,.023,-.378),(x,.023,-GRIP),.0043,12,col=GOLD)
    g.tube("ink",(.046,.023,-GRIP),(.142,.023,-GRIP),.00415,16,col=GOLD)
    return g


def sky():
    # Facing south behind the Phoenix roofs; no tint on the actual room or clock.
    g=Mesh()
    bands=((-8,(173,64,28)),(2,(230,106,47)),(8,(255,173,64)),(12,(246,104,53)),
           (18,(145,72,87)),(25,(62,46,82)))
    for (y,a),(v,b) in zip(bands,bands[1:]):
        g.quad("ink",[(-28,y,0),(-28,v,0),(28,v,0),(28,y,0)],col=[a,b,b,a])
    x,h=-2.15,9.116
    for i in range(64):
        pos=[(x,h,-.04)]+[(x+1.60*cos(-j*pi/32.),h+1.60*sin(-j*pi/32.),-.04) for j in (i,i+1)]
        g.tris("ink",pos,[(0,1,2)],[(0,0)]*3,col=(255,239,151))
    return g


ART={"kamatori_dusk":sky,"hoju_ledger":leaves,"hoju_caddy":tray_mesh,
     "hoju_stand":desk,"hoju_insert":lining,"hoju_pull":handle}


def assets():
    for name,build in ART.items():
        g=precise(build())
        data,lo,hi=smdl(g,list(g.parts))
        yield name+".mdl",data
        yield name+".pm",pm(name,lo,hi,[(k,.65,TEX[k]) for k in g.parts]).encode()
    yield "hoju_visit.mot",bank()


if __name__=="__main__":
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    for name,data in assets():
        (out/name).write_bytes(data)
        print(name,len(data))
