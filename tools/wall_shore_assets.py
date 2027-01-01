"""A short descent on the Coast Road. Hands, foreshortened steps and a cushioned landing."""
from math import cos, sin, pi
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import orb
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from island_find_assets import SCALE, WIDTH, line, stroke, FINGERS
from kitsuki_hands import X, Z, orientation
from port_cargo_assets import box
from post_rise import brace
from quarry_motion import blend
from river_charge_assets import art
from ushimo_motion import hands
from valley_hands import rig

FRAMES=128
TOP=.917
STEP=.408
SOLE=(.07545,.06876,.0701,.06306,.06572,.06589,.07399,.0643)
BARK=(111,70,44)
KNOT=(77,44,30)
LIGHT=(206,166,102)
STONE=(101,104,103)
GREEN=(74,106,65)
GILT=(230,173,56)
RED=(175,50,30)


def between(f,*points):
    for (t,a),(t2,b) in zip(points,points[1:]):
        if f<=t2:return np.array(a)+(np.array(b)-a)*smooth(f,t,t2)
    return np.array(points[-1][1])


def stance(i,f):
    normal=55.9*SCALE[i,1]
    return between(f,(0,(.54,TOP+normal,0)),(12,(.476,TOP+.389,.045)),
                   (26,(.347,TOP+.204,.065)),(43,(.202,TOP+.145,.016)),
                   (55,(.061,TOP+.022,-.031)),(74,(-.09,.881,-.048)),
                   (85,(-.134,.789,-.035)),(98,(-.24,.392,.011)),
                   (104,(-.252,.349,.015)),(126,(-.246,normal,0)))


def foot(f,side):
    if side<0:
        return between(f,(0,(.514,TOP,-.095)),(12,(.5,TOP,-.112)),
                       (24,(.194,TOP+.103,-.207)),(30,(.092,TOP+.07,-.217)),
                       (50,(.077,STEP,-.172)),(84,(.077,STEP,-.172)),
                       (96,(-.185,.115,-.156)),(100,(-.207,0,-.112)))
    return between(f,(0,(.537,TOP,.107)),(39,(.537,TOP,.107)),
                   (54,(.185,TOP+.088,.204)),(62,(.059,TOP+.032,.217)),
                   (79,(-.122,.364,.147)),(98,(-.265,0,.127)))


def drop(parts,bones,i,f):
    origin=stance(i,f)
    scale=SCALE[i]*[WIDTH[i],1.,WIDTH[i]]
    grip=smooth(f,7,27)-smooth(f,71,88)
    shift=smooth(f,66,83)-smooth(f,102,126)
    dip=smooth(f,0,19)-smooth(f,48,71)+.68*(smooth(f,76,98)-smooth(f,98,126))
    out,world,goals=[],{},{}
    for b in parts:
        name=b['name']
        key=blend(b['keys'][2186],b['keys'][2186],0.)
        parent=world.get(b['parent'],np.eye(4))
        if name in ("pelvis","sheathed"):key["p"]=origin/scale
        if name in ("spine","head"):
            angle=(-.41*dip if name=="spine" else -.116-.119*dip+.22*shift)
            turn=(local_matrix(key)@parent)[:3,:3]@matrix(Z,angle)
            key["q"]=quaternion(turn@np.linalg.inv(parent[:3,:3]))
        if name.startswith(("upper","thigh")):
            start=(local_matrix(key)@parent)[3,:3]
            side=-1 if name.endswith("N") else 1
            if name.startswith("thigh"):
                target=foot(f,side)
                target[1]+=SOLE[i]
                brace(b,bones,start,target/scale,goals,side)
            else:
                rim=np.array([.328,TOP+.042,side*.253])
                free=origin+np.array([.106+.163*shift,.082+.143*shift,side*(.214+.113*shift)])
                hands(b,bones,start,((1.-grip)*free+grip*rim)/scale,goals)
        if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            sgn=-1 if (name[-1] if name.startswith("hand") else name[-2])=="N" else 1
            turn=orientation([1.,-.2,0.],[0.,-1.,0.])@matrix(Z,-1.03*(1.-grip))
            if not name.startswith("hand"):
                turn=matrix(X,sgn*(.085+.25*(1.-grip))*int(name[-1]))@turn
            key["q"]=quaternion(b["bind"][:3,:3]@turn@np.linalg.inv(parent[:3,:3]))
        if name.startswith(("skirt0a","skirt1a","skirt7a")):
            key["q"]=quaternion(local_matrix(key)[:3,:3]@matrix(Z,.19+1.045*dip+.33*grip))
        world[b['id']]=local_matrix(key)@parent
        out.append(key)
    return out


def slab(g,x,z,rx,rz,y,base,color,n=13,seed=22):
    rng=np.random.default_rng(seed)
    angles=np.arange(n)*2*pi/n
    ring=np.array([[x+rx*cos(a)*rng.uniform(.93,1.),y,z+rz*sin(a)*rng.uniform(.91,1.)] for a in angles])
    last=None
    for s,h,c in ((1.02,base,.71),(1.07,y-.09,.87),(1.,y-.031,1.),(.91,y,1.17)):
        row=ring.copy()
        row[:,0]=x+(row[:,0]-x)*s
        row[:,2]=z+(row[:,2]-z)*s
        row[:,1]=h
        if last is not None:
            for i in range(n):
                col=np.clip(np.array(color)*c*rng.uniform(.91,1.1),0,255).astype(int)
                g.quad("ink",[last[i-1],row[i-1],row[i],last[i]],col=col)
        last=row
    g.tris("ink",last,[(0,i+1,i) for i in range(1,n-1)],[(0.,0.)]*n,col=color)


def rock():
    g=Mesh()
    slab(g,.62,-.16,2.34,1.19,0.,-.53,(142,139,124),22)
    # Flat edge under the boots with irregular granite flanks.
    box(g,0.,-.025,.79,1.18,TOP+.025,.96,STONE)
    # Native near foot maps to world +X when facing the land.
    box(g,.172,.032,.144,.24,STEP-.032,.36,(145,138,123))
    slab(g,.17,.158,.194,.222,STEP,-.034,(154,151,133),11)
    for n,(x,z,rx,rz,h) in enumerate([(-.97,.78,.76,.7,.862),(.91,.926,.54,.59,.825),
            (1.85,.842,.73,.41,.582),(-.953,.26,.54,.46,.557),
            (-1.36,-.027,.412,.415,.202),(-.56,.351,.18,.147,.713),
            (.482,.339,.219,.097,.50),(1.95,-.2,.24,.31,.201)]):
        slab(g,x,z,rx,rz,h,-.38,STONE,seed=n+128)
    rng=np.random.default_rng(76)
    for i in range(68):
        x,z=rng.uniform(-1.18,2.13),rng.uniform(-.71,.09)
        if -.545<x<1.68: continue
        size=rng.uniform(.016,.061)
        orb(g,x,.002,z,size,.37*size,.7*size,(95+i%46,103,77),sides=7,rings=4)
    return g


def post():
    g=Mesh()
    line(g,(0,-.12,.187),(.021,.745,.172),.055,(153,107,60),11)
    line(g,(0,.339,.168),(-.104,.564,.191),.029,BARK)
    for j in range(10):
        a=j*pi*.2
        line(g,(.054*cos(a),.012,.19+.054*sin(a)),(.02+.053*cos(a),.724,.173+.053*sin(a)),.0024,KNOT)
    for j in range(7):
        y=.339+j*.013
        line(g,(.012,y,.183),(.012,y+.011,.182),.066,LIGHT,18)
    # Split driftwood fork. Oilcloth rests along the narrow forward lip.
    line(g,(.013,.314,.157),(0.,.445,-.052),.026,BARK)
    line(g,(-.067,.453,0),(.067,.453,0),.021,LIGHT)
    for j in (-1,1):
        stroke(g,[(j*.037,.444,-.032),(j*.073,.503,-.083),(j*.053,.567,-.052)],.0067,KNOT)
    return g


def bow():
    g=Mesh()
    for n in range(34):
        x=-.697+.041*n
        def point(t):return (t,.044+.019*cos(t*6.1),-.102*(abs(t)/.70)**2+.013*sin(6*t))
        p,q=point(x),point(x+.044)
        # Rolled oiled linen follows the curve of the bamboo stave.
        col=[(179,133,73),(190,147,82),(164,119,56)][n%3] if abs(x)<.586 else LIGHT
        line(g,p,q,.037-.018*abs(x),col,13)
        if abs(x)<.586:
            def edge(t,angle):
                xx,yy,zz=point(t)
                r=.036-.018*abs(t)
                return xx,yy+r*sin(angle),zz+r*cos(angle)
            stroke(g,[edge(x+.041*t/8.,pi*t/4.)for t in range(9)],.0018,(213,169,91))
        if n in (2,3,10,11,15,16,17,18,24,25,31,32):
            line(g,p,point(x+.016),.037-.018*abs(x),KNOT if n%2 else RED,12)
    # A loose fold over the grip gives both hands clearance under the parcel.
    orb(g,0.,.023,0.,.211,.027,.084,(183,134,64))
    box(g,0.,0.,0.,.259,.021,.137,(174,131,72))
    for j in (-1,1):
        stroke(g,[(j*.071,.005,-.072),(j*.061,.037,-.076),(j*.055,.087,-.037),
                  (j*.058,.096,.0),(j*.06,.076,.049),(j*.075,.017,.072)],.006,RED)
        line(g,(j*.068,.073,-.055),(j*.08,.091,-.016),.007,GILT)
    return g


def tracks():
    g=Mesh()
    for row in range(2):
        for i in range(6):
            x=-1.95+i*.584+.154*row
            z=.414*row+.081*sin(i*1.6)+.087*(-1)**i+.041*i
            # Toe prints taper ahead of a rounded heel and two small dewclaws.
            for side in (-1,1):
                for n,(scale,col) in enumerate(((1.1,(102,106,51)),(.9,(82,64,37)),(.72,(44,38,23)))):
                    ring=[(-.071,.045),(-.066,.066),(-.026,.079),(.025,.064),
                          (.088,.013),(.073,.006),(.006,.013),(-.057,.022)]
                    p=[(x+scale*xx,.009+.003*n,z+side*(scale*zz+.002*n)) for xx,zz in ring]
                    g.tris("ink",p,[(0,u,u+1) if side>0 else (0,u+1,u) for u in range(1,7)],[(0.,0.)]*8,col=col)
                orb(g,x-.103,.007,z+side*.056,.019,.005,.013,(81,66,39),sides=8,rings=4)
    return g


def pine():
    g=Mesh()
    a,b=(-1.63,.107,.521),(1.6,1.113,.465)
    line(g,a,b,.159,KNOT,17)
    for t in (a,b):
        line(g,t,(t[0]+(.017 if t==b else -.017),t[1],t[2]),.12,LIGHT,16)
    rng=np.random.default_rng(67)
    for j in range(135):
        center=np.array(a)+rng.uniform(.024,.977)*(np.array(b)-a)
        angle=rng.uniform(0,2*pi)
        # Short split scales of bark with alternating exposed heartwood.
        center+=.156*np.array([-.297*cos(angle),.955*cos(angle),sin(angle)])
        orb(g,*center,rng.uniform(.042,.109),.012,.019,
            [(119,71,43),(77,51,37),(98,61,42),(66,45,39)][j%4],.3,sides=7,rings=4)
    for x,tip in ((-.97,(-1.36,.909,.163)),(-.89,(-.616,.674,.356)),
                  (.272,(.606,1.072,.306)),(.962,(.772,.537,.14))):
        line(g,(x,.107+.31*(x+1.63),.488),tip,.028,KNOT)
        for j in range(7):
            end=np.array(tip)+rng.uniform([-.167,-.025,-.151],[.118,.137,.16])
            line(g,tip,end,.007,BARK)
            for _ in range(12):
                axis=end+rng.uniform([-.124,-.047,-.081],[.070,.113,.092])
                line(g,end,axis,.0041,GREEN if j%2 else (44,79,63),5)
    # Barrel-shaped canvas, rolled collar, curved webbing, leather end caps.
    orb(g,0.,.208,.078,.22,.227,.184,(108,100,62),sides=28)
    orb(g,0.,.083,.08,.203,.086,.155,(79,54,35))
    orb(g,0.,.35,.065,.235,.12,.181,(144,121,71))
    line(g,(-.239,.409,.024),(.234,.409,.024),.063,(176,148,93),19)
    for i in (-1,1):
        x=.128*i
        line(g,(x-.013,.409,.024),(x+.013,.409,.024),.066,KNOT,16)
        stroke(g,[(x,.428,-.033),(x,.376,-.081),(x,.319,-.092),(x,.236,-.077),
                  (x,.123,-.070),(x,.006,-.041)],.016,BARK)
        box(g,x,.273,-.097,.044,.027,.014,GILT)
        stroke(g,[(i*.163,.292,.06),(i*.294,.109,-.135),
                  (i*.228,.014,-.193),(i*.088,.053,-.018)],.021,KNOT)
    return g


def pack():
    g=Mesh()
    orb(g,0.,.012,0.,.163,.016,.089,(173,138,77))
    box(g,0.,0.,0.,.254,.009,.143,(152,112,65))
    orb(g,.041,.057,.001,.063,.048,.054,(108,42,36))
    line(g,(.041,.088,.001),(.041,.107,.001),.032,GILT)
    stroke(g,[(.071,.101,.001),(.105,.122,-.016),(.091,.133,-.02),(.051,.104,-.018)],.005,GILT)
    for j in (-1,1):
        line(g,(-.051,.023,.032*j),(-.051,.096,.032*j),.028,(143,177,135))
        line(g,(-.051,.094,.032*j),(-.051,.109,.032*j),.022,BARK)
        line(g,(-.051,.041,.032*j),(-.051,.058,.032*j),.029,(228,212,159))
    return g


def build(root):
    root.mkdir(parents=True,exist_ok=True)
    for fn in (rock,post,bow,tracks,pine,pack):
        art(root,"shore_"+fn.__name__,fn())
    parts=rig("native_chara/town")
    bones={b["name"]:b for b in parts}
    (root/"shore_drop.mot").write_bytes(bank(parts,(drop(parts,bones,i,f)
                                                   for i in range(8) for f in range(FRAMES))))


if __name__=="__main__":
    build(Path(sys.argv[1]))
