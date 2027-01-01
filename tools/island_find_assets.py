"""The eleven island finds in the field and the same objects in the giver's hands."""
from math import cos, sin, pi
from pathlib import Path
import sys
import numpy as np

from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import orb, reach
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from human_fit import motion, frame, table
from kitsuki_hands import X, Y, Z, FINGERS, orientation
from port_cargo_assets import box
from river_charge_assets import art

OCHRE=(173,111,46)
GILT=(226,171,64)
SUN=(255,221,122)
STRAW=(206,160,89)
PAPER=(239,221,181)
INK=(48,34,36)
BARK=(94,51,34)
CORD=(189,48,30)
BRICK=(142,37,20)
BLUE=(30,72,103)
FOAM=(159,212,211)
TEAL=(52,130,121)
RICE=(255,247,219)
SILVER=(173,201,213)


def line(g,a,b,r,c,n=8):
    g.tube("ink",a,b,r,n,col=c)


def rod(g,a,b,y,z,r,c,n=16):
    line(g,(a,y,z),(b,y,z),r,c,n)


def stroke(g,points,r,c):
    for a,b in zip(points,points[1:]):
        line(g,a,b,r,c)


def loop(g,x,y,z,w,h,r,c):
    stroke(g,[(x+w*cos(i*pi/10.),y+h*sin(i*pi/10.),z) for i in range(21)],r,c)


def net(g):
    # The floats and weighted edge are tied around the folded mesh.
    for j in range(3):
        x=.084-.004*j
        for i in range(9):
            z=(i-4)*.012
            rod(g,-x,x,.009+.008*j,z,.0059,TEAL if (i+j)%2 else BLUE,7)
    for i in range(11):
        x=-.076+i*.0152
        for s in (-1,1):
            stroke(g,[(x+.012*s*(2*(j%2)-1),.030+.001*(j%2),-.046+j*.023)
                      for j in range(5)],.00195,FOAM)
    for s in (-1,1):
        box(g,.052*s,0.,0.,.009,.035,.111,OCHRE)
        box(g,.052*s,.003,0.,.004,.032,.112,SUN)
        rod(g,-.095,.095,.011,.053*s,.0037,STRAW)
        for i in range(6):
            c=(CORD if i%2 else PAPER) if s<0 else (70,80,81)
            orb(g,i*.033-.0825,.011,.052*s,.0106,.011,.0106,c,sides=10,rings=6)


def cedar(g):
    for j in range(3):
        for i in range(5):
            x=.094+.002*((j*5+i)%5)
            y=.0171+.0093*j
            z=(i-2)*.009
            rod(g,-x,x,y,z,.0048,(96+13*i,54+13*j,26),9)
            rod(g,x-.022,x+.001,y,z,.0049,BRICK,9)
    rod(g,-.038,.041,.027,0.,.0266,TEAL)
    for s in (-1,1):
        rod(g,.037*s-.004,.037*s+.004,.027,0.,.027,GILT)
        rod(g,.049*s-.006,.049*s+.006,.027,0.,.027,CORD)
    box(g,0.,.052,0.,.052,.002,.02,PAPER)
    for j in range(4):
        box(g,-.016+.011*j,.0539,0.,.004,.0012,.009+.002*(j%2),INK)


def chart(g):
    box(g,0.,0.,0.,.21,.005,.143,(182,145,92))
    box(g,0.,.004,0.,.206,.003,.141,PAPER)
    for i in (-1,0,1):
        box(g,0.,.007,.044*i,.194,.0005,.0018,(192,156,104))
    for j in range(3):
        orb(g,.062+j*.01,.007,.024-j*.009,.022,.0013,.018,(174,134,81))
    for s in (-1,1):
        x=-.079 if s<0 else .048
        for j in range(3):
            c=(125,156,128) if s<0 else TEAL
            orb(g,x+.014*j,.008,.025*s+.013*j,.019,.0015,.014,c)
    stroke(g,[(-.072,.010,.008),(-.056,.010,.034),(-.022,.010,.038),
              (.016,.010,-.003),(.047,.010,-.019)],.0018,BLUE)
    for i in range(4):
        a=i*pi*.5
        line(g,(.019,.0098,-.039),(.019+.019*cos(a),.0098,-.039+.019*sin(a)),.002,BRICK)
    line(g,(.019,.009,-.039),(.019,.012,-.039),.0056,CORD)
    for z in (-.065,.065):
        rod(g,-.105,.105,.008,z,.008,STRAW)


def seal(g):
    box(g,0.,0.,0.,.102,.009,.096,TEAL)
    box(g,0.,.009,0.,.079,.068,.075,BRICK)
    for y in (.011,.064):
        box(g,0.,y,0.,.081,.006,.077,GILT)
    box(g,0.,.024,-.038,.042,.032,.002,INK)
    for i in (-1,0,1):
        box(g,.01*i,.031,-.039,.0035,.019,.002,GILT)
    # Seated gilt guardian lion.
    orb(g,-.008,.089,.006,.027,.019,.021,GILT)
    orb(g,.013,.106,-.006,.021,.023,.021,OCHRE)
    for s in (-1,1):
        orb(g,.012+.015*s,.122,-.005,.008,.008,.007,SUN)
        orb(g,.013+.009*s,.11,-.025,.003,.003,.002,INK)
        orb(g,.013+.011*s,.082,-.018,.009,.006,.011,SUN)
    orb(g,.014,.102,-.023,.012,.009,.01,SUN)
    orb(g,.014,.105,-.032,.004,.003,.003,INK)


def bell(g):
    radii=[(.004,.045),(.014,.046),(.032,.04),(.048,.034),(.064,.033),
           (.091,.029),(.101,.023),(.108,.013)]
    # A flared, dark bronze mouth, struck brass bands and a top ring.
    for (a,r),(b,s) in zip(radii,radii[1:]):
        for j in range(24):
            u=j*pi/12.;v=(j+1)*pi/12.
            def p(t,h,d):return d*cos(t),h,d*sin(t)
            g.quad("ink",[p(u,a,r),p(u,b,s),p(v,b,s),p(v,a,r)],col=GILT if b<.04 else OCHRE)
    for y,r in ((0.,.045),(.017,.044),(.061,.034),(.089,.031),(.104,.018)):
        line(g,(0.,y,0.),(0.,y+.005,0.),r,SUN,24)
    loop(g,0.,.124,0.,.016,.017,.0046,GILT)
    line(g,(-.012,.11,0.),(.013,.11,0.),.006,CORD)
    for i in range(12):
        a=i*pi/6.
        orb(g,.033*cos(a),.05,.033*sin(a),.0036,.004,.0036,SUN,sides=8,rings=6)


def notes(g):
    for i in range(7):
        box(g,.002*sin(2.*i),.004*i+.002,.001*cos(2.*i),.188,.004,.121,
            SILVER if i%2 else PAPER)
    for j in range(5):
        for i in (-1,1):
            stroke(g,[(i*(.025+.014*k),.0305,-.042+j*.021+.004*sin(2*k+j))
                      for k in range(5)],.0015,BLUE)
    box(g,0.,0.,0.,.027,.034,.127,CORD)
    box(g,0.,.034,0.,.009,.002,.127,GILT)
    for sign in (-1,1):
        loop(g,.011*sign,.041,0.,.014,.006,.0027,CORD)


def tube(g):
    rod(g,-.102,.102,.029,0.,.024,STRAW,22)
    for s in (-1,1):
        x=.106*s
        rod(g,x-.012,x+.012,.029,0.,.029,BRICK,22)
        rod(g,x-.003,x+.003,.029,0.,.0292,GILT,22)
        rod(g,.057*s-.006,.057*s+.006,.029,0.,.025,BLUE,20)
    box(g,0.,.052,0.,.064,.001,.017,PAPER)
    orb(g,.019,.055,0.,.012,.004,.012,CORD)


def feather(g):
    def pt(t,s,k):
        x=.233*t-.117
        w=.029*sin(pi*t)**.69 if t>0 else 0.
        y=.005+.031*t*t
        z=.008*sin(pi*t)
        return x,y-.004*k*sin(pi*t),z+s*w*k
    for i in range(22):
        a,b=i/22.,(i+1)/22.
        line(g,pt(a,0,0),pt(b,0,0),.0025,STRAW)
        for s in (-1,1):
            c=INK if i>=18 else (PAPER if i%2 else RICE)
            d=min(1.,b+.037)
            p=[pt(a,s,0),pt(b,s,0),pt(d,s,1),pt(min(1.,a+.037),s,1)]
            g.quad("ink",p,col=c)
            g.quad("ink",p[::-1],col=c)
    rod(g,-.119,-.092,.003,0.,.003,STRAW)


def wicks(g):
    box(g,0.,0.,0.,.143,.012,.098,BARK)
    for sign in (-1,1):
        box(g,.068*sign,.01,0.,.007,.04,.098,BRICK)
        box(g,0.,.01,.045*sign,.143,.04,.007,OCHRE)
        box(g,0.,.045,.045*sign,.143,.006,.007,GILT)
    for i in range(5):
        x=-.048+i*.024
        for j in range(5):
            loop(g,x,.034,j*.014-.028,.0095,.02,.0034,RICE if j%2 else PAPER)
        box(g,x,.01,0.,.005,.048,.071,TEAL)


def hook(g):
    # A single turned, barbed hook with a braided eye.
    pts=[(-.028,.004,.019),(.019,.004,.019)]
    pts.extend((.019+.021*cos(t),.004,-.002+.021*sin(t)) for t in np.linspace(1.49,-1.99,19))
    stroke(g,pts,.004,SILVER)
    line(g,pts[-1],(-.005,.004,-.015),.0031,(220,231,239))
    line(g,(-.005,.004,-.015),(.005,.004,-.013),.002,SILVER)
    rod(g,-.029,-.017,.005,.019,.005,CORD)
    stroke(g,[(-.035+.007*cos(t),.004,.019+.006*sin(t)) for t in np.linspace(0.,2*pi,15)],.0029,GILT)


def flute(g):
    rod(g,-.133,.133,.019,0.,.016,STRAW,24)
    for x in (-.111,.018,.11):
        rod(g,x-.007,x+.007,.019,0.,.019,BRICK)
        rod(g,x-.002,x+.002,.019,0.,.019,GILT)
    for i in range(6):
        x=-.082+i*.028
        line(g,(x,.033,0.),(x,.036,0.),.005,INK)
    for sign in (-1,1):
        rod(g,sign*.133-.0008,sign*.133+.0008,.019,0.,.012,INK)


FINDS=(net,cedar,chart,seal,bell,notes,tube,feather,wicks,hook,flute)


def items(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for i,fn in enumerate(FINDS):
        g=Mesh()
        fn(g)
        art(folder,"island_i"+str(560+i),g)


def stand(bamboo):
    # Reproduce the offering plinth only where one already stands.
    # Elsewhere a low fishing creel takes its place on this stretch of shore.
    g=Mesh()
    if bamboo:
        box(g,0.,-.043,0.,.638,.364,.514,OCHRE)
        for i in range(14):
            y=.011+i*.023
            c=STRAW if i%2 else (189,131,64)
            box(g,0.,y,0.,.65,.017,.523,c)
        for sign in (-1,1):
            for i in range(-4,5):
                box(g,i*.072,0.,sign*.262,.017,.327,.009,BARK if i%3==0 else STRAW)
            for i in range(-3,4):
                box(g,sign*.325,0.,i*.074,.01,.327,.018,BARK if i%3==0 else STRAW)
        box(g,0.,.323,0.,.727,.018,.644,BARK)
        box(g,0.,.341,.026,.724,.027,.632,STRAW)
        box(g,0.,.368,.026,.717,.012,.637,OCHRE)
        for sign in (-1,1):
            box(g,sign*.23,.376,.026,.045,.005,.638,BLUE)
            box(g,sign*.23,.319,-.294,.045,.062,.006,BLUE)
    else:
        box(g,0.,-.044,0.,.68,.344,.52,BRICK)
        box(g,0.,.3,.028,.92,.06,.66,CORD)
        box(g,0.,.36,.012,.8,.02,.59,PAPER)
        box(g,0.,.318,0.,.924,.005,.724,GILT)
    # A fitted wooden tray, wide behind the parcel. The two side notches
    # let the fingers slide under the linen without going through wood.
    box(g,0.,.38,-.255,.306,.066,.092,BARK)
    box(g,0.,.446,-.255,.316,.016,.094,OCHRE)
    box(g,0.,.321,-.373,.128,.122,.157,BARK)
    box(g,0.,.443,-.374,.136,.019,.175,OCHRE)
    box(g,0.,.449,-.462,.136,.006,.003,GILT)
    for sign in (-1,1):
        box(g,sign*.139,.392,-.302,.016,.042,.003,GILT)
    return g


TRAVELERS=("natsuko","rensei","gendo","shizue","haruki","mitsue","tamotsu","sayo")
WIDTH=(1.075,1.045,1.025,1.045,1.,1.045,1.14,1.)
SCALE=np.array([table("native_chara/roster.json")["trav_"+n]["proportions"] for n in TRAVELERS])*.01125
COUNT=188
PALM=(.04525,.0415,.0426,.0384,.0405,.0396,.0443,.0388)


def parcel(f):
    u=smooth(f,116,155)
    return np.array([.456-.113*u,.472+.118*u,0.])


def pose(parts,named,i,f):
    # Use the already fitted kneel, including the two long coat variants.
    start=0 if i==1 else 252 if i==6 else 126
    n=start+min(105,f)
    width=WIDTH[i]
    scale=SCALE[i]*[width,1.,width]
    drop=-.0015 if i==0 else 0.
    lean=smooth(f,38,94)-1.12*smooth(f,115,158)
    move=smooth(f,54,105)
    close=smooth(f,94,115)
    # Tamotsu's wider riding coat needs an extra handbreadth at the knee.
    t=parcel(f)+[.116 if i==6 else 0.,0.,0.]
    world={};goals={};row=[]
    for b in parts:
        k=dict(b["keys"][n]);name=b["name"]
        p=world.get(b["parent"],np.eye(4))
        if name in ("spine","head"):
            pitch=-.25*lean if name=="spine" else -.103-.124*smooth(f,121,175)
            tilt=matrix(Z,pitch)
            k["q"]=quaternion((local_matrix(k)@p)[:3,:3]@tilt@p[:3,:3].T)
        if name.startswith("upper"):
            s=1 if name.endswith("F") else -1
            shoulder=(local_matrix(k)@p)[3,:3]
            wrist=shoulder*scale+[.09,-.235,.08*s]
            center=t+[-.084,-drop-PALM[i]-(1.-close)*.024,s*.102]
            goal=((1.-move)*wrist+move*center+[0.,0.,s*.073*sin(move*pi)])/scale
            reach(b,named,shoulder,goal,goals,np.array([-.48,-.64,.39*s]))
        if name in goals:k["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            s=1 if (name[-1] if name.startswith("hand") else name[-2])=="F" else -1
            mat=orientation([1.,.111-.765*(1.-move),0.],[0.,-s,.58*(1.-move)])
            if name.startswith(FINGERS):
                curl=.047 if name.startswith("thumb") else .095
                mat=matrix(X,s*curl*int(name[-1]))@mat
            k["q"]=quaternion(b["bind"][:3,:3]@mat@p[:3,:3].T)
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}


def build(folder):
    items(folder)
    for tag,bamboo in (("creel",True),("stand",False)):
        art(folder,"island_"+tag,stand(bamboo))
    parts=motion("native_environment/suitengu_kneel")
    named={b["name"]:b for b in parts}
    frames=(pose(parts,named,i,f)[0] for i in range(8) for f in range(COUNT))
    (folder/"island_lift.mot").write_bytes(bank(parts,frames))


if __name__=="__main__":
    build(Path(sys.argv[1]))
