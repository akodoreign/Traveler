"""Fitted Kaiu forge tools, club rest and jade bowl."""
from math import sin, cos, pi
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
import human_fit as h
from island_return_assets import parcel
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from river_charge_assets import art


ROLE="side_townguard"
SCALE=np.array(h.table("native_chara/roster.json")[ROLE]["proportions"])*.01125
OFFSET=.00512
PALM=.0385
GRIP=(.0465,.039)
RAD=.0143
ANVIL=.773
IRON=.052
IMPACT=ANVIL+IRON+.091
BANK="native_environment/rites_hands"


def swing(f):
    # A long lift, short downstroke and small rebound. One cycle, 900 ms.
    up=smooth(f,0.,24.)-smooth(f,24.,39.)
    kick=smooth(f,39.,42.)-smooth(f,42.,46.)
    grip=np.array([.301-.109*up,IMPACT+.409*up+.026*kick,-.136])
    return grip,1.132*up+.086*kick,up


def targets(f):
    if f<120:
        x,y,_=parcel(f)
        rest=1.-smooth(f,0.,38.)
        lift=1.-smooth(f,34.,43.)
        def open_palm(s):
            grip=np.array([.413-x-.165,y-PALM-.044*lift,s*.049])
            home=np.array([.109,.716*SCALE[1]/.01125,s*.173])
            hand=grip+(home-grip)*rest+np.array([-.033,.005,s*.022])*sin(pi*rest)
            rot=orientation([1.,.07-.88*rest,0.],[0.,-s*(1.-rest),-rest])
            return hand,rot,.058+.086*rest,.035
        return open_palm(-1),open_palm(1)
    grip,angle,_=swing(f-120)
    # Right fist about a hickory haft; left hand steadies the cool end
    # of the tongs. Their jaws and the iron are stationary on the face.
    def fist(s,point,turn):
        wrist=point+[-GRIP[0],0.,s*GRIP[1]]@turn
        rot=orientation([1.,0.,0.],[0.,0.,1.])@turn
        return wrist,rot,.548,1.057
    return (fist(-1,grip,matrix(Z,angle-pi/2)),
            fist(1,np.array([.333,.881,.235]),matrix(X,-pi/2)))


def pose(f):
    parts,named=rig()
    aims=targets(f)
    if f<120:
        interested=smooth(f,0,41)-smooth(f,70,114)
        dip=smooth(f,65,85)-smooth(f,85,116)
        bend=.042+.162*interested+.054*dip
        glance=.255+.126*interested-.204*smooth(f,38,60)+.245*dip+.211*smooth(f,68,111)
    else:
        up=swing(f-120)[2]
        bend=.233-.165*up
        glance=.334-.073*up
    world,goals={},{}
    row=[]
    for b in parts:
        n=b["name"]
        k=dict(b["keys"][2186])
        p=world.get(b["parent"],np.eye(4))
        if n in ("spine","head"):
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,-bend if n=="spine" else -glance)
            k["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            sign=1 if n.endswith("F") else -1
            target=aims[sign>0][0]
            reach(b,named,(local_matrix(k)@p)[3,:3],(target-OFFSET*Y)/SCALE,goals,
                  np.array([-.54,-.74,.48*sign]))
        if n in goals:
            k["q"]=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            sign=1 if n[-1 if n.startswith("hand") else -2]=="F" else -1
            _,rot,other,thumb=aims[sign>0]
            if n.startswith(FINGERS):
                curl=thumb if n.startswith("thumb") else other
                rot=matrix(X,sign*curl*int(n[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}


INK=(31,42,66)
GOLD=(223,173,87)
CEDAR=(119,71,45)
STEEL=(82,94,107)
LIGHT=(181,193,196)


def box(g,x,y,z,w,h,d,col):
    g.box("ink",x-.5*w,x+.5*w,y,y+h,z-.5*d,z+.5*d,col=col,faces="nsewtb")


def rod(g,a,b,r,col,sides=12):
    g.tube("ink",a,b,r,sides,col)


def plan():
    g=Mesh()
    # Indigo drafting paper, unfolded margins and the three rivet patterns.
    box(g,0.,-.010,0.,.296,.010,.153,(43,65,98))
    box(g,0.,0.,0.,.275,.002,.144,(38,77,122))
    chalk=(209,227,211)
    for s in (-1,1):
        box(g,0.,.002,.064*s,.258,.0005,.001,chalk)
        box(g,.123*s,.002,0.,.001,.0005,.128,chalk)
        rod(g,(.136*s,.007,-.072),(.136*s,.007,.072),.0066,CEDAR)
        for end in (-.073,.073):
            rod(g,(.136*s,.007,end-.005),(.136*s,.007,end+.005),.005,GOLD)
        y=.0026
        box(g,.018,y,.019+.013*s,.162,.0006,.0017,chalk)
        box(g,-.084,y,.019+.006*s,.04,.0006,.0015,chalk)
    for x in [-.104,-.066,-.056,.095,.099]:
        box(g,x,.0026,.019,.0019,.0006,.027,chalk)
    for j in range(7):
        x=-.045+.021*j
        for k in range(3):box(g,x,.0026,.011+.008*k,.0027,.0006,.0027,chalk)
        box(g,x,.0026,.047,.0015,.0006,.007,chalk)
    box(g,.017,.0026,.047,.143,.0006,.0011,chalk)
    for x in [-.033,.021,.075]:
        for j in range(8):
            pts=[(x+.014*cos(v*pi/4.),.003,-.027+.014*sin(v*pi/4.)) for v in [j,j+1]]
            rod(g,*pts,.00084,chalk,6)
        box(g,x,.0027,-.027,.013,.0008,.002,chalk)
        box(g,x,.0027,-.027,.002,.0008,.013,chalk)
    box(g,-.092,.002,-.029,.024,.0009,.024,(181,52,39))
    for j in range(3):box(g,-.092,.003,-.036+j*.006,.014,.0004,.002,GOLD)
    return g


def hammer():
    g=Mesh()
    rod(g,(-.089,0.,0.),(.25,0.,0.),RAD,(128,72,40),20)
    for x in (-.079,-.063,.063,.132,.162):
        rod(g,(x-.004,0.,0.),(x+.004,0.,0.),.0161,INK)
    for y,width,height,c in [(-.091,.083,.011,LIGHT),(-.080,.079,.033,STEEL),
                             (-.047,.075,.109,(56,65,79)),(.062,.062,.015,STEEL)]:
        box(g,.212,y,0.,width,height,width,c)
    for x in (.198,.226):
        rod(g,(x,0.,-.038),(x,0.,.038),.006,GOLD)
    return g


def hearth():
    g=Mesh()
    # Riveted oak stump and a flat iron anvil at the working shoulder.
    x=.513
    rod(g,(x,0.,-.094),(x,.54,-.094),.18,(105,66,45),24)
    for j in range(14):
        a=j*pi/7.
        u,v=x+.177*sin(a),-.094+.177*cos(a)
        rod(g,(u,.019,v),(u,.515,v),.005,(76,42,27),6)
    for y in (.032,.424):rod(g,(x,y,-.094),(x,y+.057,-.094),.186,STEEL,24)
    for y,w,d,h,c in [(.54,.258,.294,.059,INK),(.599,.122,.159,.101,STEEL),
                      (.7,.212,.354,.059,(62,72,81)),(.759,.214,.354,.014,LIGHT)]:
        box(g,x,y,-.104,w,h,d,c)
    # Fixed charcoal bed behind the smith, with a stone back and air gap.
    for j in range(6):
        for k in range(4):
            box(g,.414+k*.27,j*.115,.822,.265,.114,.482,
                [(113,83,65),(103,73,61),(131,94,74)][(7*j+k)%3])
    box(g,.814,.689,.822,1.09,.05,.506,INK)
    for j in range(5):
        for k in range(4):
            box(g,.414+k*.27,.739+j*.094,1.014,.266,.093,.114,(87+4*j,68,57))
        for x in (.336,1.297):
            box(g,x,.739+j*.094,.745,.121,.093,.41,(120,79,65))
    box(g,.814,1.209,1.014,1.105,.063,.14,(60,50,49))
    for i in range(11):
        rod(g,(.44+i*.075,.764,.59),(.458+i*.075,.802,.933),.043,(54,40,41),8)
    for j in range(23):
        x=.442+.035*j
        rod(g,(x,.822,.605),(x+.022,.849,.928),.015,(185+3*j,48+4*j,21),7)
    return g


def billet():
    g=Mesh()
    for j,c in enumerate(((239,102,34),(250,145,50),(255,178,54),(229,91,35),(209,66,33))):
        box(g,.513,ANVIL,-.273+.069*j,.073,IRON,.069,c)
    # The tongs bear only on the cool end of the bar. The pivot, both
    # jaws, and the wood-wrapped handle all move with the left palm.
    for s in (-1,1):
        x=.513+.044*s
        rod(g,(x,.797,-.035),(x,.807,.083),.009,STEEL)
        rod(g,(x,.807,.083),(.422,.853,.144),.012,INK)
        rod(g,(.422,.853,.144),(.333,.881,.164),.009,STEEL)
    rod(g,(.333,.881,.16),(.333,.881,.349),RAD,CEDAR,20)
    rod(g,(.422,.846,.144),(.422,.865,.144),.014,GOLD)
    return g


def ember():
    g=Mesh()
    rod(g,(0.,-.011,0.),(0.,.011,0.),.0046,(255,201,88),6)
    return g


def rest():
    g=Mesh()
    # A flat cypress board rests on the palms. The iron stays off the
    # hands, with separate blocks under the grip and studded head.
    box(g,0.,-.010,0.,.296,.012,.159,INK)
    box(g,0.,.002,0.,.201,.005,1.22,CEDAR)
    box(g,0.,.007,0.,.18,.007,1.187,(180,118,67))
    for s in (-1,1):
        box(g,.095*s,.007,0.,.011,.019,1.22,INK)
        for z in (-.554,-.487,.324,.419):
            box(g,.095*s,.026,z,.011,.001,.016,GOLD)
    p=h.mesh("native_weapons/W120")[0].points*.01125
    for z in (-.495,.310):
        # World z is the weapon axis; its butt is towards the camera.
        vertices=p[abs((p[:,1]-.435)-z)<.032]
        top=.074-vertices[:,2].max()-.00024
        box(g,0.,.014,z,.132,top-.014,.064,(68,47,42))
        for s in (-1,1):
            box(g,.062*s,top,z,.011,.029,.064,INK)
            box(g,.062*s,top+.029,z,.011,.001,.064,GOLD)
    return g


def jade():
    g=Mesh()
    # Foot ring, celadon shell, gilt inlay, a thin inner band and a
    # still plane just below the lip. Body extends above the water.
    for y,r0,hgt,r1,c in ((0.,.046,.011,.046,INK),(.011,.046,.006,.051,GOLD),
                           (.017,.051,.021,.083,(29,112,92)),(.038,.083,.024,.099,(46,149,111)),
                           (.062,.099,.013,.102,(86,189,136)),(.075,.102,.004,.103,GOLD),
                           (.079,.103,.006,.104,(116,210,154)),(.085,.104,0.,.096,(173,226,165)),
                           (.085,.096,-.014,.093,(45,142,99))):
        for j in range(48):
            a,b=pi*j/24,pi*(j+1)/24
            def point(theta,r,y):return (r*sin(theta),y,r*cos(theta))
            g.quad("ink",[point(a,r0,y),point(b,r0,y),point(b,r1,y+hgt),point(a,r1,y+hgt)],
                   col=tuple(min(255,x+int(7*sin(3*a)*cos(5*a))) for x in c))
    rod(g,(0.,.067,0.),(0.,.072,0.),.094,(90,193,179),48)
    for x,z,w in ((-.057,.034,.027),(-.044,.041,.039),(.029,-.061,.031)):
        rod(g,(x-w/2,.0722,z),(x+w/2,.0722,z),.00075,(191,245,228),6)
    return g


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for maker in (plan,hearth,hammer,billet,ember,rest,jade):
        art(folder,"rites_"+maker.__name__,maker(),maker in (ember,billet))
    (folder/"rites_hands.mot").write_bytes(bank(rig()[0],(pose(f)[0] for f in range(167))))


if __name__=="__main__":
    build(Path(sys.argv[1]))
