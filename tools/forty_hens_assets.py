"""Hoshi-no-Ichi and the quarry. An empty coop, a miniature pack saddle,
articulated foreground hens and small batches of birds for the back rows.
Metres, +X forward. The field director scales the exported props by 1/32.
"""
from math import sin,cos,pi
from pathlib import Path
import sys
import numpy as np

import human_fit as h
from borders.mesh import Mesh
from broken_shrine_assets import orb,reach
from borrowed_body_assets import bank
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from river_charge_assets import art
from wall_rites_assets import rod,box as beam
from wall_watch_assets import cord

OAK=(123,68,38)
BARK=(76,42,32)
STRAW=(225,179,93)
RICE=(248,221,156)
INDIGO=(37,56,89)
BRASS=(232,168,65)
CARMINE=(190,31,29)
RUST=(193,94,42)
DAWN=(232,159,65)
INK=(32,27,29)
CHAR=(36,50,51)
YOLK=(240,148,38)
CREAM=(248,235,196)
PLUMAGE=((RUST,DAWN,CHAR), (CREAM,STRAW,(154,107,62)), (CHAR,(103,90,76),RUST),
         ((141,59,29),RUST,INK),((221,182,113),CREAM,CHAR))
LID=.401
STEPS=.495
GONBEI=.01125*np.array([1.114,.976,1.044])


def box(g,x,y,z,w,h,d,col):
    beam(g,x,y-h*.5,z,w,h,d,col)


def coop():
    g=Mesh()
    # The sliding slats stop short of the empty opening, left of his knees.
    for s in (-1,1):
        for t in (-1,1):
            box(g,s*.533,.197,t*.313,.046,.394,.046,OAK)
        for h0 in (.052,.359):
            box(g,0.,h0,s*.313,1.12,.046,.048,OAK)
            box(g,s*.533,h0,0.,.045,.046,.653,OAK)
        for j in range(8):
            box(g,s*.531,.209,-.254+.072*j,.024,.295,.029,STRAW)
        for j in range(16):
            if s<0 and 2<=j<=6:continue
            box(g,-.47+j*.063,.209,s*.314,.023,.286,.021,STRAW)
        box(g,.06,.211,s*.316,.044,.295,.032,BARK)
    for j in range(10):
        x=-.493+.109*j
        box(g,x,LID-.01,0.,.107,.02,.665,OAK if j%2 else (152,92,52))
        box(g,x,.061,0.,.109,.014,.649,(109,61,38))
    for x in (-.533,.533,.06):
        for y in (.054,.357):
            for j in range(3):
                rod(g,(x-.031,y+.009*j,-.341),(x+.031,y+.009*j,-.341),.0045,STRAW)
    # Weave one broken-edged nesting pad. The egg is a separate reveal.
    rng=np.random.default_rng(329)
    for j in range(67):
        x,z=rng.uniform((-.459,-.414),(-.192,-.304))
        v=.128*rng.random()
        rod(g,(x,.004,z),(x+v,.006,z-.077),.0035,DAWN if j%2 else STRAW,4)
    return g


def feather():
    g=Mesh()
    pts=[(-.061*u-.017*u*u,.217*u,.021*u*u) for u in np.linspace(0.,1.,21)]
    cord(g,pts,.0021,STRAW,5)
    for i in range(3,20):
        v=np.array(pts[i])
        for s in (-1,1):
            if (i,s) in ((7,1),(15,-1)):continue
            width=(.019 if s>0 else .013)*sin(i*pi/20)
            end=v+[s*width,.026-.008*s,.0024]
            face=[v,pts[i+1],end+[.0,.012,.003],end]
            c=CREAM if i<15 else DAWN if i<17 else CHAR
            g.quad("ink",face,col=c)
            g.quad("ink",face[::-1],col=c)
    return g


def egg():
    g=Mesh()
    orb(g,0.,.045,0.,.032,.042,.033,CREAM,.53)
    orb(g,-.011,.065,0.,.025,.028,.025,CREAM,.53)
    for i in range(9):
        a=i*2.33
        orb(g,.031*cos(a),.035+.0026*i,.032*sin(a),.0017,.0013,.0017,OAK,sides=6,rings=4)
    return g


def saddle():
    g=Mesh()
    # A lacquered pack-tree with brass pommels, quilted pad, girth tabs
    # and two opposing carrying loops. The bird passes under the middle.
    for j in range(17):
        x=(j-8)*.015
        y=.039-.046*(x/.12)**2
        box(g,x,y,0.,.0153,.031,.19,INDIGO if j not in (1,15) else BRASS)
        for s in (-1,1):
            box(g,x,y+.028,.085*s,.0153,.036,.022,OAK)
            rod(g,(x-.008,y+.046,s*.085),(x+.008,y+.046,s*.085),.004,BRASS)
    for s in (-1,1):
        x=s*.113
        box(g,x,.03,0.,.018,.054,.045,OAK)
        cord(g,[(x,.02,0.),(s*.213,.074,-.185*s),(s*.213,.155,-.292*s),
                (s*.21,.18,-.39*s),(s*.196,.126,-.39*s),(s*.148,.032,-.085*s)],.009,BARK)
        rod(g,(x,.008,-.024),(x,.008,.024),.015,BRASS)
        for i in (0,1):
            y=.024+.045*i
            box(g,s*.122,y,.012*s,.017,.01,.06,BRASS)
        rod(g,(s*.085,.029,0.),(s*.099,.096,0.),.035,RUST)
        rod(g,(s*.098,.089,0.),(s*.10,.101,0.),.039,BRASS)
    return g


def body(index=0,small=False):
    g=Mesh()
    c,collar,tail=PLUMAGE[index]
    n,l=(9,5) if small else (17,10)
    orb(g,-.008,.188,0.,.146,.109,.101,c,-.11,n,l)
    orb(g,.081,.219,0.,.081,.093,.078,collar,.12,n,l)
    for side in (-1,1):
        for i in range(2 if small else 3):
            orb(g,-.139-.007*i,.233+.022*i,.024*side,.089-.009*i,.021,.023,
                tail if i!=1 else c,-.38-.271*i,n//2+2,4)
    return g


def wing(index=0,small=False):
    g=Mesh()
    c,collar,tail=PLUMAGE[index]
    shade=tuple(int(.73*x) for x in c)
    n,l=(7,4) if small else (12,7)
    for s in (-1,1):
        orb(g,-.024,.199,s*.086,.105,.058,.026,shade,-.23,n,l)
        for j in range(2 if small else 5):
            orb(g,-.067+j*.018,.212-j*.012,s*.105,.064-j*.003,.016,.011,
                c if j%2 else collar,.24+.066*j,n,4)
    return g


def head(index=0,small=False):
    g=Mesh()
    c,collar,tail=PLUMAGE[index]
    n,l=(8,5) if small else (16,9)
    orb(g,.121,.28,0.,.058,.082,.053,collar,.0,n,l)
    orb(g,.142,.336,0.,.059,.055,.054,c,-.06,n,l)
    for i in range(3):
        orb(g,.102+.027*i,.379+.005*i,0.,.024,.028,.014,CARMINE,.0,7,4)
    for s in (-1,1):
        orb(g,.165,.346,.047*s,.012,.012,.007,INK,.0,n,5)
        if not small:orb(g,.169,.35,.053*s,.004,.004,.002,CREAM,.0,7,4)
        orb(g,.185,.301,.011*s,.012,.024,.01,CARMINE,.26,7,4)
    # Four facets give the beak its tapered shape.
    tip=(.241,.326,0.)
    edge=[(.182,.341,0.),(.182,.323,.026),(.182,.308,0.),(.182,.323,-.026)]
    for a,b in zip(edge,edge[1:]+edge[:1]):
        g.tris("ink",[tip,a,b],[(0,1,2),(2,1,0)],[(0,0)]*3,YOLK)
    return g


def foot():
    g=Mesh()
    rod(g,(-.014,.125,0.),(-.006,.016,0.),.009,YOLK,6)
    for j in (-1,0,1):
        rod(g,(-.006,.013,0.),(.056-.011*abs(j),.006,j*.027),.0055,YOLK,5)
    rod(g,(-.006,.013,0.),(-.031,.006,0.),.005,YOLK,4)
    return g


def file_of_six(legs=False):
    g=Mesh()
    for i in range(3):
        for s in (-1,1):
            at=(-STEPS*i,0.,.196*s)
            if legs:g.add(foot(),at=at)
            else:
                n=(i+(3 if s>0 else 0))%5
                g.add(body(n,True),at=at)
                g.add(head(n,True),at=at,yaw=-.084*s)
                g.add(wing(n,True),at=at)
    return g


def watchers():
    g=Mesh()
    for i in range(13):
        x=(i-6)*.346
        v=Mesh()
        n=(i*3+1)%5
        v.add(body(n,True));v.add(head(n,True),yaw=.089*sin(i));v.add(wing(n,True))
        for s in (-1,1):v.add(foot(),at=(.019*s,0.,.04*s))
        g.add(v,at=(x,0.,.041*sin(2.*i)),yaw=pi/2+.187*x)
    return g

# The saddle drops, rises when the bird flaps and makes a second attempt.
# At either end, the grip on EP106's arm-1 stays on a carrying loop.
HAND=np.array([7.5,19.,23.75])
SPAN=.603
HEEL=.0008
GRIP=.18


def goblins(parts,f):
    y=.538-.198*f/60.
    d=HAND-np.array([0.,43.,16.])
    point=np.array([SPAN-.21,y+GRIP-HEEL,.38])/.016
    angle=np.arctan2(point[1]-43.,point[0])-np.arctan2(d[1],d[0])
    row=[]
    for b in parts:
        n=b["name"]
        t=b["bind"]
        rot=np.eye(3)
        p=t[3,:3]
        if n=="arm-1":
            rot=matrix(Z,angle)
            p=point-(HAND-p)@rot
        elif n=="arm1":rot=matrix(Z,.104+.215*f/60.)
        elif n=="head":rot=matrix(Z,-.155-.199*f/60.)
        q=quaternion(-t[:3,:3]@rot)
        if f==0 and q[np.argmax(np.abs(q))]<0:q=-q
        row.append(dict(q=q,s=(-1.,-1.,-1.),p=p))
    return row


def farmer(parts,names,f):
    # Seated on his heels. His hands drop beside his knees, open in appeal,
    # then single out the final pair, in turn, and the egg beneath them.
    listen=smooth(f,20.,71.)
    show=smooth(f,86.,121.)-smooth(f,147.,183.)
    count=f>=184
    point=smooth(f,190.,226.)-smooth(f,301.,348.)
    twice=sin((f-211.)*.123)*point
    turn=.16*twice-.11*listen if count else .174*(1.-listen)
    bend=.199-.125*listen+.104*show+.176*point
    goals,world,keys={},{},[]
    for b in parts:
        n=b["name"]
        k=dict(b["keys"][2360])
        p=world.get(b["parent"],np.eye(4))
        if n in ("footN","footF"):
            goals[n]=(local_matrix(k)@p)[:3,:3]@matrix(Z,-.68)
        if n in ("spine","head"):
            angle=-bend if n=="spine" else -.295+.374*listen-.399*point
            goals[n]=(local_matrix(k)@p)[:3,:3]@matrix(Z,angle+.014*sin(.087*f))
            if n=="head":goals[n]=goals[n]@matrix(Y,turn)
        if n.startswith(("upper","hand")+FINGERS):
            s=1 if n[-2 if n.startswith(FINGERS) else -1]=="F" else -1
            call=point if s>0 else 0.
            if n.startswith("upper"):
                target=np.array([17.+8.*show+12.*call,22.+13.*show+3.*call+1.4*twice,
                                 s*(13.+6.*show)-5.*call])
                reach(b,names,(local_matrix(k)@p)[3,:3],target,goals,
                      np.array([-.54,-.389,.67*s]))
            else:
                rot=orientation([1.,-.21+.52*show-.326*call,-.07*s],[0.,-1.+.53*show,s*(.35+.64*show)])
                if n.startswith(FINGERS):
                    curl=.11-.08*show+(.0 if n.startswith(("index","thumb")) else .44)*call
                    rot=matrix(X,curl*s*int(n[-1]))@rot
                goals[n]=b["bind"][:3,:3]@rot
        if n in goals:
            k["q"]=quaternion((goals[n][:3,:3]@np.linalg.inv(p[:3,:3]))/np.array(k["s"])[:,None])
            if f==0 and k["q"][np.argmax(np.abs(k["q"]))]<0:k["q"]=-k["q"]
        world[b["id"]]=local_matrix(k)@p
        keys.append(k)
    return keys


PIECES={"coop":coop,"feather":feather,"egg":egg,"saddle":saddle,"body":body,
        "head":head,"wing":wing,"foot":foot,"file":file_of_six,
        "feet":lambda:file_of_six(True),"row":watchers}


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for k,make in PIECES.items():art(folder,"hens_"+k,make())
    parts=h.motion("native_foe/EP106")
    (folder/"hens_grip.mot").write_bytes(bank(parts,(goblins(parts,f) for f in range(61))))
    parts=h.motion("native_chara/town")
    names={p["name"]:p for p in parts}
    (folder/"hens_owner.mot").write_bytes(bank(parts,(farmer(parts,names,f) for f in range(349))))


if __name__=="__main__":
    build(Path(sys.argv[1]))
