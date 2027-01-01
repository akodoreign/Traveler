"""Open stave box, four hand-pressed portions and Imuro's invitation."""
from math import cos,pi,sin
from pathlib import Path
from random import Random
import sys

import numpy as np
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from human_fit import motion
from kitsuki_hands import FINGERS,X,Y,Z,orientation
from port_cargo_assets import box
from river_charge_assets import art
from valley_hands import turn


SPOTS=[(-.123,-.096),(.123,-.096),(-.123,.096),(.123,.096)]
STRAW=.349
BASE=STRAW-.021
RIM=.408
END=126


def nest(x,z):
    r=min(((x-a)/.091)**2+((z-b)/.078)**2 for a,b in SPOTS)
    return STRAW-.024*(1-min(r,1.))**1.4


def crate():
    g=Mesh()
    iron=(74,65,56)
    wood=(137,79,36)
    light=(179,114,52)
    box(g,0.,-.005,0.,.593,.064,.47,wood)
    for sign in (-1,1):
        for j in range(4):
            tint=(wood,(152,90,39),wood,light)[j]
            box(g,0.,.05+.089*j,.211*sign,.564,.087,.023,tint)
            box(g,.273*sign,.05+.089*j,0.,.026,.087,.401,tint)
        box(g,0.,RIM-.013,.21*sign,.592,.013,.03,light)
        box(g,.277*sign,RIM-.013,0.,.03,.013,.397,light)
        for side in (-1,1):
            box(g,side*.269,.027,.214*sign,.048,.365,.041,iron)
            for y in (.068,.192,.35):
                g.tube("ink",(side*.268,y,.233*sign),(side*.268,y,.24*sign),.008,9,col=light)
            box(g,side*.224,.036,.224*sign,.021,.368,.008,(199,144,81))
    # Straw is pressed into four shallow pockets. Keep this part of the
    # crate when the original itemchest has already been emptied.
    pts=[]; faces=[]; colors=[]
    rand=Random(205)
    for j in range(33):
        for i in range(45):
            x,z=(i-22)*.012,(j-16)*.01255
            y=nest(x,z)
            pts.append((x,y,z))
            tint=1.-(STRAW-y)*18.+rand.uniform(-.052,.044)
            colors.append(np.array([182,132,67])*tint)
            if i and j:
                n=len(pts)-1
                faces.extend([(n-46,n-1,n-45),(n-45,n-1,n)])
    g.tris("ink",pts,faces,[(0.,0.)]*len(pts),col=colors)
    for _ in range(280):
        x=rand.uniform(-.229,.229)
        z=rand.uniform(-.173,.173)
        dx=rand.uniform(.011,.027)
        dz=rand.uniform(-.022,.022)
        color=rand.choice([(212,167,98),(167,112,43),(225,189,119)])
        a=(x-dx,nest(x-dx,z-dz)+.001,z-dz)
        b=(x+dx,nest(x+dx,z+dz)+.001,z+dz)
        g.tube("ink",a,b,.0015,4,col=color)
    # The loose lid lies on the ground to the left of the crate.
    for i in range(5):
        box(g,-.55,.002,(i-2)*.115,.42,.023,.114,light if i%2 else (167,98,48))
    for sign in (-1,1):
        box(g,-.55,.024,sign*.171,.442,.019,.041,wood)
    return g


def portions():
    g=Mesh()
    rand=Random(100)
    for j,(cx,cz) in enumerate(SPOTS):
        # Rounded triangular onigiri, slightly different seams on each.
        yaw=(-.11,.15,.23,-.21)[j]
        def p(x,y,z):
            return (cx+x*cos(yaw)-z*sin(yaw),BASE+y,cz+x*sin(yaw)+z*cos(yaw))
        n=32
        faces=[];pts=[];colors=[]
        rings=[(.001,.042,.03),(.008,.064,.044),(.018,.073,.056),
               (.032,.075,.06),(.052,.067,.059),(.074,.055,.053),
               (.092,.045,.045),(.112,.032,.034),(.127,.019,.022),
               (.132,.01,.012),(.134,.001,.001)]
        for i,(h,w,d) in enumerate(rings):
            for k in range(n):
                a=k*2*pi/n
                jitter=rand.uniform(-.0018,.0018)
                x=w*cos(a)+.005*h/.134
                z=d*sin(a)
                pts.append(p(x,h+jitter,z))
                colors.append(np.array([248,241,224])*rand.uniform(.91,1.0))
                next_=(k+1)%n
                if i:
                    a=(i-1)*n+k
                    b=(i-1)*n+next_
                    faces.extend([(a,a+n,b),(b,a+n,b+n)])
        faces.extend((0,i,i+1) for i in range(1,n-1))
        g.tris("ink",pts,faces,[(0.,0.)]*len(pts),col=colors)
        for sign in (-1,1):
            for i in range(1,6):
                h0,_,z0=rings[i-1]
                h1,_,z1=rings[i]
                pts=[p(-.024,h0,sign*(z0+.002)),p(.024,h0,sign*(z0+.002)),
                     p(.024,h1,sign*(z1+.002)),p(-.024,h1,sign*(z1+.002))]
                g.quad("ink",pts if sign>0 else pts[::-1],col=(29,52+i,42))
        # A few distinct grains along the pressed shoulders and a toasted
        # sesame garnish, supported on the rice surface.
        for i in range(1,9):
            h,w,d=rings[i]
            for k in range(7):
                a=rand.random()*2*pi
                if i<6 and abs(cos(a))*w<.029:continue
                x=w*cos(a)+.005*h/.134
                z=d*sin(a)
                g.tube("ink",p(x-.0017,h,z-.0011),p(x+.0017,h+.0015,z+.0011),
                       .0029,6,col=(204,155,66) if i>6 and k%2 else (255,249,232))
    return g


def pose(parts,f,named):
    invite=smooth(f,7,41)-smooth(f,91,123)
    out=smooth(f,40,72)-smooth(f,91,119)
    bow=.079+.245*invite-.208*out
    glance=.255*smooth(f,2,33)-.294*smooth(f,37,66)
    nod=.119*(smooth(f,65,73)-smooth(f,77,88))
    goals={}; world={}
    for b in parts:
        name=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        key=dict(b["keys"][2186])
        side=1 if name.endswith("F") else -1
        if name in ("spine","head"):
            rot=matrix(Z,-bow if name=="spine" else -glance-nod)
            if name=="head":rot=rot@matrix(Y,-.451*out)
            key["q"]=quaternion((local_matrix(key)@parent)[:3,:3]@rot@parent[:3,:3].T)
        if name.startswith("upper"):
            wrist=np.array([7.+4.*invite,62.,18.*side])
            if side>0:wrist+=[20.*invite+3.*out,7.*invite+13.*out,-7.*invite+9.*out]
            reach(b,named,(local_matrix(key)@parent)[3,:3],wrist,goals,np.array([-.6,-.71,.52*side]))
        if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            sign=side if name.startswith("hand") else (1 if name[-2]=="F" else -1)
            offer=invite if sign==1 else 0.
            palm=orientation([.18,-1.,0.],[0.,0.,1.])
            open_=orientation([1.,-.67+.801*out,-.07],[0.,-.47,1.])
            rot=turn(palm,open_,offer)
            if name.startswith(FINGERS):
                curl=.049 if name.startswith("thumb") else .194-.13*offer
                rot=matrix(X,sign*int(name[-1])*curl)@rot
            key["q"]=quaternion(b["bind"][:3,:3]@rot@parent[:3,:3].T)
        world[b["id"]]=local_matrix(key)@parent
        yield key


def build(out):
    out.mkdir(parents=True,exist_ok=True)
    parts=motion("native_chara/town")
    named={p["name"]:p for p in parts}
    (out/"granary_offer.mot").write_bytes(bank(parts,[list(pose(parts,f,named)) for f in range(END+1)]))
    art(out,"granary_bin",crate())
    art(out,"granary_onigiri",portions())


if __name__=="__main__":
    build(Path(sys.argv[1]))
