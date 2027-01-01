"""A folded robe, straw sandals and an unarmoured kneeling figure at the women's shrine."""
from math import cos, sin, pi, floor
from pathlib import Path
import sys

import numpy as np
import human_fit as h
from borders.mesh import Mesh
from broken_shrine_assets import orb,reach,lerp
from borrowed_body_assets import bank
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix,quaternion,matrix,smooth
from island_find_assets import stroke
from kitsuki_hands import X,Y,Z
from river_charge_assets import art
from root_walk import legs
from wall_rites_assets import box

BANK="native_environment/vigil_steps"
KNEEL="native_environment/suitengu_kneel"
KAGE="side_kage_ch3"
SIZE=np.array(h.table("native_chara/roster.json")[KAGE]["proportions"])*.01125
SNOW=(221,230,245)
STRAW=(202,165,104)
SOFT=(242,207,156)
SILK=(148,52,60)
DARK=(104,56,45)
WOOD=(118,62,34)
BRASS=(203,160,71)
INK=(38,46,77)


def sandals():
    g=Mesh()
    # Toes point to the drop at local -Z. Each rice-straw sole has an
    # individually plaited welt and a red silk thong on its own three pegs.
    for s in (-1,1):
        cx=s*.065
        def point(t,y):
            a=t*pi/24
            return (cx+.048*(1.+.103*sin(a))*cos(a), y, -.125*sin(a))
        for i in range(48):
            for y,u,c in [(0.,.009,DARK),(.009,.017,STRAW)]:
                g.quad("ink",[point(i,y),point(i+1,y),point(i+1,u),point(i,u)],col=c)
            g.tris("ink",[(cx,.017,0.),point(i,.017),point(i+1,.017)],
                   [(0,1,2)],[(0,0),(0,1),(1,1)],col=STRAW)
        for side in (.006,.016):
            stroke(g,[point(i,side) for i in range(49)],.0035,STRAW if side>.01 else DARK)
        for i in range(-23,24):
            z=.0051*i
            sx=.046*(1.-.103*z/.125)*(1.-(z/.125)**2)**.5
            stroke(g,[(cx-sx,.018,z),(cx+sx,.018,z)],.0024,SOFT if i%3 else STRAW)
        toe=(cx-.010*s,.043,-.071)
        stroke(g,[(toe[0],.017,toe[2]),toe],.0059,SILK)
        for j in (-1,1):
            points=[toe,(cx+j*.016,.052,-.046),(cx+j*.032,.054,-.019),
                    (cx+j*.039,.043,.016),(cx+j*.039,.017,.047)]
            stroke(g,points,.0069,SILK)
            stroke(g,[(x,y+.0051,z) for x,y,z in points],.0015,SOFT)
            orb(g,cx+j*.039,.022,.047,.008,.004,.007,BRASS)
    return g


def robe():
    g=Mesh()
    # Collar and two sleeves doubled back across her folded robe.
    for i in range(3):
        c=[(116,62,48),(132,59,43),(151,64,45)][i]
        box(g,0.,i*.018,.0,.347,.018,.243,c)
        stroke(g,[(-.172,.009+i*.018,-.121),(.172,.009+i*.018,-.121)],.009,c)
    box(g,0.,.054,.027,.332,.020,.179,(168,81,54))
    for s in (-1,1):
        box(g,s*.106,.074,0.,.112,.016,.235,(164,80,56))
        for x in (.067,.082,.153):
            stroke(g,[(x*s,.09,-.115),(x*s,.09,.116)],.0027,BRASS)
        stroke(g,[(.044*s,.08,-.103),(-.02*s,.08,.088)],.0073,SOFT)
        for z in (-.074,.018,.087):
            for k in range(4):
                a=k*pi/2
                orb(g,s*(.117+.009*cos(a)),.091,z+.009*sin(a),.005,.001,.005,SOFT)
    orb(g,0.,.115,0.,.072,.036,.054,(74,79,89),tilt=.137)
    orb(g,-.006,.147,.006,.040,.006,.025,(103,104,106),tilt=.115)
    return g


def beads():
    g=Mesh()
    for s in (-1,1):
        box(g,.34*s,0.,0.,.084,.45,.077,WOOD)
        box(g,.34*s,.391,0.,.087,.021,.080,BRASS)
        box(g,.34*s,.455,0.,.074,.057,.071,WOOD)
        orb(g,.34*s,.52,0.,.037,.022,.035,BRASS)
    box(g,0.,.371,0.,.756,.07,.071,WOOD)
    box(g,0.,.441,0.,.763,.013,.078,(157,95,62))
    # Saffron cord draped over the offering rail with bright jade beads.
    points=[(.246*sin(a*pi/24),.471-.241*max(0.,cos(a*pi/24)), -.055*cos(a*pi/24)-.013)
            for a in range(49)]
    stroke(g,points,.0037,BRASS)
    for i,(x,y,z) in enumerate(points[:-1]):
        orb(g,x,y,z,.0158,.0158,.0158,(94,199,125) if i%2 else (72,165,126))
        orb(g,x-.005,y+.009,z-.01,.005,.005,.004,(195,243,165))
    stroke(g,[(0.,.234,-.066),(0.,.188,-.068)],.004,BRASS)
    for j in range(-2,3):
        stroke(g,[(0.,.190,-.068),(.007*j,.122,-.068)],.0045,SILK)
    return g

def flake():
    g=Mesh()
    orb(g,0.,0.,0.,.0062,.0052,.0062,SNOW,sides=6,rings=4)
    return g


def snow():
    # A little bank below the hall and snow in the corners of the treads.
    g=Mesh()
    for n,(r,y,z) in enumerate(((.167,-.079,13.864),(.201,-.157,13.612),(.403,-.642,12.56),
                              (.432,-.875,12.09),(.388,-1.127,11.552),(.401,-1.355,11.092))):
        for s in (-1,1):
            for j in range(8):
                u=sin(6.424*n-1.92*j+s)
                x=s*(1.179-.054*j)
                orb(g,x,y-.003+.002*u,z-14.35+r*.101*u,.108,.023+.008*u,r*(.335+.076*u),SNOW)
    for i in range(27):
        orb(g,-1.32+.113*i,-.004,.306,.101,.025+.013*cos(i),.049,SNOW)
    return g


def shoulder():
    # A cluster on each fold of Kage's coat, attached to his chest.
    g=Mesh()
    for s in (-1,1):
        for j in range(8):
            orb(g,.014*cos(5.59*j),.011*sin(j*3.721),s*(.048+.013*j),
                .022,.011,.022,SNOW)
    return g


def kneel(f):
    # Flare each pair of robe panels from the hips and spread the hem
    # on the tread rather than letting the long shugenja coat sink.
    steps=h.motion(KNEEL)
    keys=[]
    for b in steps:
        n=b["name"]
        k=dict(b["keys"][126+f])
        if n.startswith("skirt"):
            j=min(int(n[5]),8-int(n[5]))
            a,bend=[(.075,.058),(.202,.109),(.211,.241),(.251,.396),(.36,.352)][j]
            theta=(a if n.endswith("a") else bend)*smooth(f,3.,52.)
            k["q"]=quaternion(matrix(Z,theta)@local_matrix(k)[:3,:3]/k["s"][0])
        keys.append(k)
    return keys


# Joint origins in metres below the upper tread. X is travel, +X mapped to -Z.
HEIGHT=6.19678
LAND=((14.35,HEIGHT),(14.125,HEIGHT),(13.853,6.1147),(13.594,6.0406),
      (13.235,5.864),(12.993,5.767),(12.578,5.563),(12.095,5.3306),
      (11.59,5.0758),(11.105,4.8505),(10.625,4.5888),(10.14,4.3706),(9.65,4.1019))
STEPS=15


def foot(t,s):
    # Root travel is baked into the downhill motion, so each planted
    # foot stays on its own riser even as Kage shortens a step.
    j=2*floor((t-(s>0))/2.)+int(s>0)
    a,b=LAND[max(0,j)],LAND[min(len(LAND)-1,j+2)]
    u=smooth(t-j,1.,2.)
    diff=a[1]-b[1]
    z=a[0]+(b[0]-a[0])*u
    y=a[1]-diff*smooth(u,.86 if j<=1 else .59,1.)+.121*sin(pi*u)
    return np.array([14.35-z,y-HEIGHT,.072*s])


def walk(f):
    t=f/STEPS
    parts,named=rig()
    goals,world,rows={},{},[]
    feet=[foot(t,s) for s in (-1,1)]
    hip=(feet[0]+feet[1])*.5+[.046*sin(t*pi)**2,.653,.013*sin(t*pi)]
    for j,p in enumerate(feet):
        dx,dy,dz=(p-hip)/SIZE
        hip[1]=min(hip[1],p[1]+SIZE[1]*(5.94+max(0.,51.36**2-dx**2-(dz-(2*j-1)*5.6)**2)**.5))
    for b in parts:
        n=b["name"]
        k=dict(b["keys"][2186])
        parent=world.get(b["parent"],np.eye(4))
        s=1 if n.endswith("F") else -1
        if n=="pelvis":k["p"]=hip/SIZE
        if n.startswith("thigh"):
            ankle=feet[int(s>0)]/SIZE+Y*(6.001-.018*s)
            legs(b,named,(local_matrix(k)@parent)[3,:3],ankle,goals,s,0.)
        if n.startswith("skirt"):
            theta=int(n[5])*pi/4
            delta=(feet[1]-feet[0])[0]
            # Keep the rear hem clear of the tread above his heels.
            angle=(.109-.044*cos(theta)+.073*sin(theta)*delta)*smooth(t,0.,4.)
            if n.endswith("a"):angle+=.475*delta*sin(theta)
            else:angle*=.46
            k["q"]=quaternion(matrix(Z,angle)@local_matrix(k)[:3,:3]/k["s"][0])
        if n in ("head","spine"):
            k["q"]=quaternion(local_matrix(k)[:3,:3]@matrix(Z,-.176 if n=="head" else -.062))
        if n.startswith("upper"):
            swing=(feet[0]-feet[1])[0]*.212*s
            hand=hip+np.array([.072+swing,.013,.193*s])
            reach(b,named,(local_matrix(k)@parent)[3,:3],hand/SIZE,goals,np.array([-.89,-.21,.13*s]))
        if n in goals:
            k["q"]=quaternion(goals[n][:3,:3]@parent[:3,:3].T/k["s"][0])
        world[b['id']]=local_matrix(k)@parent
        rows.append(k)
    return rows,{b['name']:world[b['id']] for b in parts}


def stairs():
    # Top support profile beneath the central flight. Keep the back
    # panels trailing up the stairs while the forward hem hangs freely.
    for f in range(181):
        keys,w=walk(f)
        parts,_=rig()
        for j in range(8):
            i=50+2*j
            t=f/STEPS
            k=keys[i+1]
            theta=j*pi/4
            boost=sin(theta)**2
            lift=(.095+.156*max(0.,-cos(theta))
                  +.167*smooth(t,3.5,6.)*boost)
            lift*=smooth(t,.15,2.)*(.71+.29*abs(cos(pi*t)))
            shift=np.array([.055*max(0.,-cos(theta)),lift,0.])
            k["p"]=np.asarray(k["p"])+(shift/SIZE)@w[parts[i]["name"]][:3,:3].T
        # Recenter the parent with the body to keep it inside the moving view.
        keys[0]["p"]=np.asarray(keys[0]["p"]) - np.array([4.7,-2.09488,0.])*(f/180.)/SIZE
        yield keys


def response(k,j):
    # In seated close-ups Kage lifts his gaze and drops it again without
    # unseating either knee. The standing scout bows and listens.
    parts=h.motion(KNEEL)
    keys=kneel(125 if k==0 else 0)
    u=j/66.
    nod=sin(pi*u)
    bow=sin(pi*smooth(j,0.,66.))**2 if k==2 else 0.
    angle=.044*sin(2*pi*u)
    for b,key in zip(parts,keys,strict=True):
        n=b["name"]
        if n not in ("spine","head","neck"):continue
        pitch=-(.025*nod+.423*bow) if n=="spine" else .099*nod if k==0 else -.071*nod
        if n=="neck":pitch*=.55
        key["q"]=quaternion(local_matrix(key)[:3,:3]@matrix(Z,pitch)@matrix(Y,angle)/key["s"][0])
    return keys


def poses():
    for i in range(126):yield kneel(i)
    yield from stairs()
    for role in range(3):
        for f in range(67):yield response(role,f)


def build(folder):
    folder.mkdir(exist_ok=True,parents=True)
    for maker in (sandals,robe,beads,flake,snow,shoulder):
        art(folder,"vigil_"+maker.__name__,maker(),maker==flake)
    (folder/"vigil_steps.mot").write_bytes(bank(rig()[0],poses()))


if __name__=="__main__":build(Path(sys.argv[1]))
