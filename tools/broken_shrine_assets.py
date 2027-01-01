"""Lacquer, split jade and the small green stone on the Magonojo.
Write only the dedicated overlay directory supplied by the caller.
"""
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh, pm, smdl
from court_frames import TEX
from drop_soup_motion import aim, local_matrix, matrix, quaternion, smooth, unit
from foe_fidgets import motion_bytes
from human_fit import motion, table as actors
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from payroll_props import box, plane, precise
from root_walk import legs



BLACK = (29,19,24)
LACQUER = (99,22,19)
VERMILION = (146,40,28)
PINE = (108,58,33)
GOLD = (218,148,61)
BRASS = (153,91,32)
IVORY = (220,193,146)
BONE = (183,145,91)
DARK = (49,35,28)
JADE = (48,144,103)
CLOUD = (103,192,137)
CLOTH = (228,201,158)
GREEN = (78,120,78)
TOP = .601
TABLE = .411


def export(folder,name,g):
    tag = "relic_"+name
    data,lo,hi = smdl(precise(g),["ink"])
    (folder/(tag+".mdl")).write_bytes(data)
    (folder/(tag+".pm")).write_text(pm(tag,lo,hi,[("ink",.78,TEX["ink"])]),encoding="utf8")


def orb(g,x,y,z,rx,ry,rz,color,tilt=0.,sides=20,rings=12):
    """Smooth ellipsoid, including the tilted brows and recessed eye sockets."""
    pos,normal,faces = [],[],[]
    def sample(a,b,c):
        return (a*cos(tilt)-b*sin(tilt),a*sin(tilt)+b*cos(tilt),c)
    for j in range(rings+1):
        v=pi*j/rings
        for i in range(sides):
            u=2*pi*i/sides
            a,b,c=sin(v)*cos(u),cos(v),sin(v)*sin(u)
            pos.append(np.array([x,y,z])+sample(rx*a,ry*b,rz*c))
            normal.append(sample(a/rx,b/ry,c/rz))
            h=j*sides+i
            e=j*sides+(i+1)%sides
            if j<rings:
                if j: faces.append((h,e,h+sides))
                if j+1<rings: faces.append((h+sides,e,e+sides))
    g.tris("ink",pos,faces,[(0.,0.)]*len(pos),col=color,nor=normal)


def rod(g,p,q,r,c):
    g.tube("ink",p,q,r,10,col=c)


def table():
    g=Mesh()
    box(g,0.,TOP-.022,0.,.812,.044,.426,LACQUER)
    box(g,0.,TOP-.028,0.,.814,.006,.429,BRASS)
    box(g,0.,TOP-.002,0.,.76,.004,.39,BLACK)
    for sign in (-1,1):
        for edge in (-1,1):
            x,z=.327*sign,.152*edge
            box(g,x,.284,z,.061,.568,.052,PINE)
            for y in (.044,.51):
                box(g,x,y,z,.069,.025,.057,BRASS)
        box(g,0.,.482,.154*sign,.721,.132,.034,LACQUER)
        box(g,0.,.481,.174*sign,.548,.071,.007,BLACK)
        for j in range(7):
            a=(j-3)*.079
            rod(g,(a-.022,.461,.18*sign),(a,.5,.18*sign),.002,GOLD)
            rod(g,(a,.5,.18*sign),(a+.022,.461,.18*sign),.002,GOLD)
            orb(g,a,.468,.18*sign,.007,.007,.005,BRASS,sides=9,rings=6)
    return g


def encasement(sign):
    g=Mesh()
    x=sign*.071
    box(g,x,.227,0.,.142,.017,.236,LACQUER)
    box(g,sign*.138,.108,0.,.009,.216,.218,LACQUER)
    for edge in (-1,1):
        box(g,x,.11,edge*.113,.142,.220,.010,VERMILION)
        box(g,sign*.074,.114,edge*.118,.113,.135,.003,BLACK)
        for y in (.017,.199,.221):
            box(g,x,y,edge*.118,.142,.006,.006,GOLD)
        for xx in (.017,.125):
            box(g,sign*xx,.114,edge*.121,.004,.138,.004,BRASS)
            for yy in (.048,.181):
                orb(g,sign*xx,yy,edge*.124,.005,.005,.003,GOLD,sides=9,rings=6)
    # A pair of halves of a gilded sun. They separate with the fracture.
    for i in range(16):
        a=(i/16.-.5)*pi
        b=((i+1)/16.-.5)*pi
        rod(g,(sign*.054*cos(a),.114+.054*sin(a),-.123),
            (sign*.054*cos(b),.114+.054*sin(b),-.123),.003,GOLD)
    for i in range(5):
        u=.025+.019*i
        box(g,sign*u,.238,0.,.008,.004,.213,BRASS if i%2 else LACQUER)
    for z in (.029,.109):
        rod(g,(sign*.139,.107,z),(sign*.184,.107,z),.007,BRASS)
    rod(g,(sign*.184,.107,.026),(sign*.184,.107,.112),.009,GOLD)
    # Jagged cedar splinters project from the opened seam.
    for i in range(4):
        y=.025+.047*i
        plane(g,[(sign*.007,y,-.113),(sign*.007,y+.021,-.113),(-sign*.014,y+.002,-.112)],PINE)
    return g


def link(g,x,y,z,theta,tilt,broken=False):
    def point(u):
        a=.018*cos(u)
        b=.010*sin(u)
        return (x+a*cos(theta)-b*sin(theta)*cos(tilt),y+b*sin(tilt),
                z+a*sin(theta)+b*cos(theta)*cos(tilt))
    for k in range(4 if broken else 0,20):
        rod(g,point(k*pi/10.),point((k+1)*pi/10.),.0037,JADE if k<13 else CLOUD)


def reliquary():
    # A jaw, the sockets and brow and a snapped chain in a carved wooden nest.
    g=Mesh()
    box(g,0.,.007,0.,.240,.014,.203,PINE)
    box(g,0.,.016,0.,.235,.009,.198,(96,39,46))
    orb(g,0.,.128,.011,.075,.078,.084,IVORY)
    orb(g,0.,.090,-.032,.059,.057,.057,IVORY)
    orb(g,0.,.046,-.029,.052,.026,.053,BONE)
    box(g,0.,.061,-.078,.074,.022,.022,DARK)
    for side in (-1,1):
        orb(g,side*.051,.089,-.057,.015,.015,.016,BONE)
        rod(g,(side*.045,.040,-.032),(side*.058,.089,-.043),.009,BONE)
        orb(g,side*.029,.115,-.065,.024,.024,.015,DARK,side*.16)
        orb(g,side*.028,.142,-.063,.030,.009,.011,IVORY,side*.19)
        orb(g,side*.005,.087,-.088,.0055,.011,.004,DARK,side*.18,sides=12)
        for i in range(4):
            for j in range(2):
                orb(g,side*(.004+.009*i),.055+.012*j,-.091+.001*i*i,
                    .0043,.0065,.005,IVORY if j else BONE,sides=10,rings=6)
    for j in range(13):
        th=.64+.38*j
        link(g,.090*cos(th),.035+.004*(j%2),.077*sin(th),th+pi/2.,.09+1.4*(j%2),j in (0,12))
    link(g,.05,.027,-.084,.2,.2,True)
    link(g,.088,.032,-.080,-.43,.38,True)
    return g


def shard():
    g=Mesh()
    for j in range(5):
        a=j*2*pi/5
        b=(j+1)*2*pi/5
        plane(g,[(.007*cos(a),0.,.014*sin(a)),(.007*cos(b),0.,.014*sin(b)),
                 (.009,.067,.002)],CLOUD if j%2 else JADE)
    return g


def splinters():
    g=Mesh()
    for i in range(26):
        theta=i*2.4
        x=.23*sin(theta)+(.27 if i%2 else -.27)
        z=.33*cos(theta)
        rod(g,(x,.012,z),(x+.05+.057*sin(i),.012,z+.13*cos(i*2)),.006+i%3*.003,PINE if i%3 else GOLD)
    return g


def screen(sign):
    # A separate lattice panel is struck out of the shrine doorway.
    g=Mesh()
    for y in (.04,.5,1.25,1.55):
        box(g,0.,y,0.,.483,.04,.039,VERMILION)
    for a in (-1,1):
        box(g,.211*a,.78,0.,.045,1.56,.048,LACQUER)
    for i in range(5):
        box(g,(i-2)*.076,.778,0.,.018,1.472,.019,PINE)
    box(g,0.,.255,0.,.408,.362,.018,PINE)
    orb(g,sign*.182,.709,-.028,.021,.021,.015,GOLD,sides=12,rings=8)
    return g


def hand_props(root):
    g=Mesh()
    orb(g,0.,0.,0.,.018,.009,.013,GREEN,.13)
    export(root,"stone",g)
    g=Mesh()
    rod(g,(-.009,0.,.003),(.008,.001,-.004),.00185,(128,34,23))
    export(root,"nick",g)
    # Wrapping lies along the base of the fingers, overlapping at the edges.
    for k in range(3):
        g=Mesh()
        z=(k-1)*.015
        for i in range(24):
            def point(n):
                a=2*pi*n/24
                return (.029*cos(a),.021*sin(a)+.007,z+.006*cos(a))
            a,b=point(i),point(i+1)
            plane(g,[(x,y,w+r) for (x,y,w),r in
                     ((a,-.009),(a,.009),(b,.009),(b,-.009))],CLOTH if k!=1 else (250,227,187))
            rod(g,(a[0],a[1],a[2]+.008),(b[0],b[1],b[2]+.008),.00084,PINE)
        if k==2:
            orb(g,-.001,.03,.006,.008,.006,.012,CLOTH)
            for j in (-1,1):
                rod(g,(0.,.031,.007),(j*.016,.034,.003),.0038,CLOTH)
        export(root,"tie"+str(k),g)


def lerp(a,b,u):
    return np.array(a)*(1.-u)+np.array(b)*u


def points(f,*nodes):
    for i,(k,point) in enumerate(nodes[1:]):
        if f<=k:
            return lerp(nodes[i][1],point,smooth(f,nodes[i][0],k))
    return np.array(nodes[-1][1])


def case_position(f):
    return .143*smooth(f,42.,82.),.069*(smooth(f,5.,39.)-smooth(f,56.,81.))


def wounded(f):
    dx,h=case_position(f)
    return points(f,(88.,(.184+dx,TOP+.079+h,TABLE-.082)),
        (100.,(.319,.680,.259)),(109.,(.253,.699,.217)),
        (128.,(.083,.866,.268)),(184.,(.069,.877,.263)),
        (222.,(.051,.883,.236)),(260.,(.057,.842,.253)),(293.,(.042,.857,.252)),
        (332.,(.043,.831,.235)))


def pebble(f):
    a=wounded(f)
    return points(f,(125.,(-.087,TOP+.01,.228)),(145.,(-.052,.838,.216)),
                  (158.,a+[0.,.045,0.]),(169.,a+[0.,.0221,0.]))


def hand(f,sign):
    # Palm location in screen-right, up, forward metres. The incoming
    # cloth crosses the wound after the other hand sets down the pebble.
    dx,h=case_position(f)
    if sign>0:
        return wounded(f)
    p=pebble(f)
    return points(f,(85.,(-.184-dx,TOP+.079+h,TABLE-.082)),(102.,(-.248,.665,.222)),
        (115.,(-.137,.697,.217)),(122.,p+[0.,.0228,0.]),(169.,p+[0.,.0182,0.]),
        (176.,(.012,.922,.256)),(185.,(.062,.923,.262)),(193.,(.012,.924,.261)),
        (204.,(.06,.934,.26)),(224.,(-.128,.782,.202)),(264.,(-.126,.743,.168)),
        (298.,(-.114,.706,.187)),(332.,(-.108,.747,.163)))


def holder(f):
    bow=smooth(f,259.,294.)-smooth(f,303.,332.)
    up=smooth(f,208.,247.)
    posture=.308+.208*(1.-smooth(f,90.,130.))-.209*up+.462*bow
    lower=53.35+2.55*up-2.61*bow
    bend=.122-.245*up+.125*bow
    gaze=.41*smooth(f,230.,255.)-.33*smooth(f,257.,283.)
    return posture,lower,bend,gaze


def impact(f):
    # A swing into the wooden lattice, followed by a short recoil.
    return points(f,(0.,(.173,.85,.19)),(20.,(.156,1.203,.109)),
                  (33.,(.115,.966,.376)),(36.,(.113,.948,.373)),
                  (52.,(.135,.831,.23)),(76.,(.159,.719,.188)))


def reach(b,named,shoulder,wrist,out,guide):
    side=b["name"][-1]
    fore,palm=(named[n+side] for n in ("fore","hand"))
    a=np.linalg.norm(fore["bind"][3,:3]-b["bind"][3,:3])
    c=np.linalg.norm(palm["bind"][3,:3]-fore["bind"][3,:3])
    direction=unit(wrist-shoulder)
    span=min(np.linalg.norm(wrist-shoulder),a+c-.015)
    run=(a*a+span*span-c*c)/(2*span)
    swing=unit(guide-direction*(direction@guide))
    elbow=shoulder+run*direction+np.sqrt(a*a-run*run)*swing
    out[b["name"]]=aim(b,fore,shoulder,elbow)
    out[fore["name"]]=aim(fore,palm,elbow,shoulder+span*direction)


def fit(parts,role,f,errors):
    size=.01125*np.array(actors("native_chara/roster.json")[role]["proportions"])
    named={p["name"]:p for p in parts}
    if role=="side_hojiki":
        pitch,hip,nod,turn=holder(f)
        palms={s:hand(f,s) for s in (-1,1)}
    else:
        pitch=.10+.297*(smooth(f,18,32)-smooth(f,40,67))
        hip=55.-2.5*sin(pi*f/76.)**2
        nod,turn=.07,.065
        palms={1:impact(f),-1:np.array([-.208,.716,.068])}
    rotation={}
    intent={}
    for side,c in (("N",-1),("F",1)):
        if role=="side_hojiki":
            if c>0:
                rot=orientation([1.,0.,0.],[0.,-1.,0.])
            else:
                u=smooth(f,94,120)-smooth(f,202,222)
                rot=orientation([1.,0.,0.],[0.,1.,0.])@matrix(Y,-1.19*u)@matrix(Z,pi*u)
        else:
            rot=orientation([1.,.3,0.],[0.,0.,-1.]) if c>0 else np.eye(3)
        rotation[side]=rot
        x,y,z=palms[c]
        intent[side]=np.array([z,y,x])/size-np.array([0.,-4.,0.])@rot
    world={};targets={}
    for b in parts:
        k=dict(b["keys"][2186])
        n=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        if n in ("pelvis","sheathed"):
            k["p"]=np.array([0.,hip,0.])
        if n in ("spine","head"):
            rot=matrix(Z,-pitch if n=="spine" else -nod)
            if n=="head":rot=rot@matrix(Y,turn)
            k["q"]=quaternion((local_matrix(k)@parent)[:3,:3]@rot@parent[:3,:3].T)
        if n.startswith("thigh"):
            c=1 if n.endswith("F") else -1
            legs(b,named,(local_matrix(k)@parent)[3,:3],np.array([1.-c*2.,6.47,c*8.2]),targets,c,0.)
        if n.startswith("upper"):
            s=1. if n.endswith("F") else -1.
            grip=1.-smooth(f,90.,119.) if role=="side_hojiki" else 0.
            guide=lerp([-.65,-1.,s*.08],[-.08,.18,s],grip)
            reach(b,named,(local_matrix(k)@parent)[3,:3],intent[n[-1]],targets,guide)
        if n in targets:
            k["q"]=quaternion((targets[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            side=n[-1] if n.startswith("hand") else n[-2]
            rot=rotation[side]
            if n.startswith(FINGERS):
                curl=.146 if role=="side_hojiki" else .38
                rot=matrix(X,(1 if side=="F" else -1)*curl*int(n[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@parent[:3,:3].T)
        m=local_matrix(k)@parent
        world[b["id"]]=m
        if n.startswith("hand"):
            errors.append((np.linalg.norm((m[3,:3]-intent[n[-1]])*size),role,n,f))
        yield k


def movements():
    parts=motion("native_chara/town")
    rows=[[] for b in parts]
    errors=[]
    for role,frames in (("side_hojiki",333),("side_lionrider",77)):
        for f in range(frames):
            for row,k in zip(rows,fit(parts,role,f,errors),strict=True):
                if row and np.dot(row[-1]["q"],k["q"])<0:k["q"]=-np.array(k["q"])
                row.append(k)
    return motion_bytes(parts,rows),errors


def build(root):
    root.mkdir(parents=True,exist_ok=True)
    for side,name in ((-1,"left"),(1,"right")):
        export(root,name,encasement(side))
        export(root,"gate_"+name,screen(side))
    for name,fn in (("nest",reliquary),("shard",shard),("altar",table),("bits",splinters)):
        export(root,name,fn())
    hand_props(root)
    data,errors=movements()
    assert max(errors)[0]<.001,max(errors)
    (root/"relic_hands.mot").write_bytes(data)


if __name__=="__main__":
    build(Path(sys.argv[1]))
