"""Kite mirror and feather exchange, a hinged lacquer coffer and its contents."""
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import orb, reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
import human_fit as h
from kitsuki_hands import FINGERS, Y, Z, orientation
from river_charge_assets import art
from wall_rites_assets import box, rod

ROLES = ("trav_natsuko", "side_kitechild")
WIDTH = (1.075,1.)
SCALE = .01125*np.array([h.table("native_chara/roster.json")[r]["proportions"] for r in ROLES])
LIFT = (-.00254,.00395)
PALM = (.03196,.02339)
N = 180
LACQUER=(99,24,30)
DARK=(44,24,27)
GOLD=(227,160,77)
COPPER=(177,91,42)
CORD=(184,36,29)
INK=(37,40,56)
CREAM=(234,214,168)
TEAL=(30,97,127)


def parcel(feather,f):
    # A still interval while both palms touch. The other hand stays clear.
    if feather:
        a,b=smooth(f,91,125),smooth(f,143,177)
        return np.array([.137*(1-a)-.086*b,.908-.230*(1-a)+.051*b,.126+.054*(1-a)])
    a,b=smooth(f,1,36),smooth(f,55,90)
    return np.array([-.126*(1-a)+.098*b,.911+.057*(1-a)-.103*b,-.123-.052*b])


def wrist(i,f,s):
    feather = (s==1) != bool(i)
    x,y,z=parcel(feather,(min(143,f) if i else max(125,f)) if feather else
                 (max(36,f) if i else min(55,f)))
    direction=1.-2.*i
    if feather:
        rest,clear=((smooth(f,143,179),smooth(f,135,143)) if i else
                    (1.-smooth(f,92,116),1.-smooth(f,116,125)))
    else:
        rest,clear=((1.-smooth(f,3,26),1.-smooth(f,26,36)) if i else
                    (smooth(f,55,87),smooth(f,46,55)))
    grip=np.array([.409+direction*x-.128,y-PALM[i]-.028*clear,z*direction-.0274*s])
    home=np.array([.099,.739*SCALE[i,1]/.01125,.205*s])
    return grip+(home-grip)*rest+np.array([-.019,.021,s*.033])*sin(pi*rest),rest


def pose(i,f):
    parts,named=rig()
    size=SCALE[i]*[WIDTH[i],1.,WIDTH[i]]
    offer=smooth(f,1,27)-smooth(f,62,89)
    give=smooth(f,88,122)-smooth(f,146,177)
    nod=smooth(f,63,70)-smooth(f,70,83)
    bend=.029+.178*offer+.167*give if not i else .035+.068*give
    glance=(.223+.154*(give+offer)+.097*nod if not i else
            -.176+.355*offer+.353*give+.132*nod)
    world,goals,row={},{},[]
    for b in parts:
        n=b["name"]
        key=dict(b["keys"][2186])
        p=world.get(b["parent"],np.eye(4))
        if n in ("spine","head"):
            rot=(local_matrix(key)@p)[:3,:3]@matrix(Z,-bend if n=="spine" else -glance)
            key["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            s=1 if n.endswith("F") else -1
            target,_=wrist(i,f,s)
            reach(b,named,(local_matrix(key)@p)[3,:3],(target-LIFT[i]*Y)/size,goals,
                  np.array([-.49,-.79,.369*s]))
        if n in goals:key["q"]=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            s=1 if n[-1 if n.startswith("hand") else -2]=="F" else -1
            _,rest=wrist(i,f,s)
            rot=orientation([1.,.07-.88*rest,0.],[0.,-s*(1.-rest),-rest])
            if n.startswith(FINGERS):
                bend_digit=.035 if n.startswith("thumb") else .058+.086*rest
                rot=matrix(np.array([1.,0.,0.]),s*bend_digit*int(n[-1]))@rot
            key["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(key)@p
        row.append(key)
    return row,{b["name"]:world[b["id"]] for b in parts}


def path(g,points,r,c):
    for a,b in zip(points,points[1:]):
        rod(g,a,b,r,c,8)


def mirror():
    g=Mesh()
    # The small bronze signal mirror rests in a red, kite-shaped mount.
    # The two plain ends give the child room to take it with the other palm.
    box(g,0.,0.,0.,.201,.009,.034,LACQUER)
    box(g,0.,.009,0.,.202,.003,.035,GOLD)
    box(g,0.,.012,0.,.205,.004,.036,CORD)
    for x in (-.088,.088):
        box(g,x,.016,0.,.004,.003,.035,CREAM)
    ring=[(-.072,.019,0.),(.0,.019,.065),(.072,.019,0.),(.0,.019,-.078)]
    g.quad("ink",ring,col=CORD)
    g.quad("ink",ring[::-1],col=LACQUER)
    path(g,ring+[ring[0]],.002,GOLD)
    rod(g,(0.,.018,0.),(0.,.024,0.),.056,COPPER,36)
    rod(g,(0.,.024,0.),(0.,.026,0.),.053,GOLD,36)
    rod(g,(0.,.026,0.),(0.,.027,0.),.048,(150,190,197),36)
    for x,r in ((-.021,.003),(-.01,.0011)):
        rod(g,(x-.018,.027,-.014),(x+.024,.027,.031),r,(240,246,237),8)
    for i in (-1,0,1):
        path(g,[(0.,.02,-.078),(.004*i,.014,-.085),(.015*i,.006,-.102)],.0017,CORD)
    return g


def feather():
    g=Mesh()
    def shaft(t):
        return np.array([-.124+.249*t,.002+.033*max(0.,(t-.843)/.157)**2,0.])
    # Quill across the two upturned hands, with a split in the longer vane.
    for i in range(36):
        a,b=i/36.,(i+1)/36.
        rod(g,shaft(a),shaft(b),.002 if a<.84 else .0014,
            (195,178,139) if i<7 else (77,87,114),8)
        if i<6:continue
        for sign in (-1,1):
            if (sign,i) in ((1,21),(-1,31),(-1,16)):continue
            def vane(t):
                w=max(.056,sin(pi*(t-1/6.)*1.20))**.66
                return shaft(t)+np.array([.024,.024,.012*sign])*w
            c=(27,30,44) if sign<0 else (33,44,65)
            quad=[shaft(a),shaft(b),vane(b),vane(a)]
            g.quad("ink",quad,col=c)
            g.quad("ink",quad[::-1],col=c)
            if not i%3:
                rod(g,shaft(a),vane(a),.0005,(66,64,93),6)
    return g


def coffer():
    g=Mesh()
    box(g,0.,0.,0.,.381,.016,.215,DARK)
    box(g,0.,.016,0.,.374,.008,.212,(138,68,47))
    for s in (-1,1):
        box(g,0.,.016,s*.102,.38,.094,.012,LACQUER)
        box(g,s*.184,.016,0.,.012,.094,.196,LACQUER)
        box(g,0.,.109,s*.102,.38,.002,.012,GOLD)
        box(g,s*.184,.109,0.,.012,.002,.196,GOLD)
        for t in (-1,1):
            x,z=s*.184,t*.104
            box(g,x,.007,z,.016,.102,.011,COPPER)
            for y in (.021,.084):
                orb(g,x,y,t*.110,.003,.003,.002,GOLD,0.,8,5)
        rod(g,(s*.122-.027,.113,.107),(s*.122+.027,.113,.107),.005,COPPER)
    box(g,0.,.044,-.11,.045,.061,.005,GOLD)
    box(g,0.,.067,-.113,.012,.018,.003,DARK)
    for s in (-1,1):
        for i in range(4):
            x=s*(.05+.027*i)
            rod(g,(x-s*.021,.043,-.109),(x,.06,-.109),.00175,GOLD)
            orb(g,x,.063,-.11,.004,.008,.0015,GOLD,.17*s,8,5)
    return g


def lid():
    g=Mesh()
    box(g,0.,0.,-.107,.384,.017,.219,LACQUER)
    box(g,0.,.017,-.107,.38,.003,.214,COPPER)
    box(g,0.,.020,-.107,.374,.005,.208,DARK)
    for s in (-1,1):
        box(g,s*.172,.024,-.107,.003,.002,.18,GOLD)
        box(g,0.,.024,-.107+.089*s,.344,.002,.003,GOLD)
        for i in range(6):
            x,z=s*(.041+.024*i),-.153+.011*i
            rod(g,(x-.018*s,.026,z-.013),(x,.026,z),.00135,COPPER,6)
            orb(g,x,.026,z,.004,.0015,.008,GOLD,0.,8,5)
    return g


def seal(broken):
    g=Mesh()
    # The severed cords are still tied around the top board. Two distinct
    # pieces of the seal sit either side of the pale cut.
    for s in (-1,1):
        for j in (-1,1):
            side=s*(.033 if broken else .0025)
            path(g,[(s*.193,.007,-.107+j*.003),(s*.193,.029,-.107+j*.003),
                    (side,.031,-.107+j*.003)],.0027,(178,64,32))
            if broken:
                path(g,[(side,.031,-.107+j*.003),(s*.022,.030,-.103+j*.009),
                        (s*.008,.028,-.111+j*.026)],.0023,CREAM)
        x=.024*s if broken else 0.
        if broken or s>0:
            rad=.015 if broken else .024
            rod(g,(x,.032,-.107),(x,.040,-.107),rad,CORD,16)
            for i in (-1,1):
                box(g,x+i*.34*rad,.040,-.107,.0016,.0012,rad,CREAM)
            box(g,x,.040,-.107,rad,.0012,.0018,CREAM)
    return g


def paper():
    g=Mesh()
    box(g,0.,0.,-.064,.188,.002,.128,CREAM)
    for j,n in enumerate((6,5,6,2,5,2,4)):
        z=-.023
        for i in range(n):
            x=.073-.021*j
            c=INK if j<6 else LACQUER
            rod(g,(x-.004,.002,z),(x+.003,.002,z+.002),.00072,c,6)
            rod(g,(x+.002,.002,z+.002),(x-.002,.002,z-.009),.00078,c,6)
            if (i+j)%3:
                rod(g,(x-.004,.002,z-.004),(x+.005,.002,z-.006),.00065,c,6)
            z-=.015
    box(g,-.066,.002,-.106,.021,.001,.021,CORD)
    for i in (-1,1):
        box(g,-.066+.004*i,.003,-.106,.002,.001,.014,CREAM)
    return g


def coins():
    g=Mesh()
    for j in range(2):
        z=-.056+j*.039
        for i in range(19):
            x=-.16+.008*i
            color=(182+21*(i%3),109+12*(i%3),42)
            rod(g,(x,.018,z),(x+.0068,.018,z),.0175,color,18)
        rod(g,(-.174,.018,z),(-.002,.018,z),.0027,INK,8)
    for x in (-.17,-.003):
        rod(g,(x,.018,-.056),(x,.018,-.017),.0027,INK,8)
    return g


def key():
    g=Mesh()
    alloy=(71,84,98)
    loop=[(-.053+.014*cos(t*pi/13),.004,.014*sin(t*pi/13)) for t in range(27)]
    path(g,loop,.0038,alloy)
    rod(g,(-.041,.004,0.),(.060,.004,0.),.004,alloy)
    for x,d in ((.047,.013),(.056,.022)):
        box(g,x,0.,d/2.,.006,.008,d,alloy)
    for s in (-1,1):
        path(g,[(-.064,.005,0.),(-.069,.008,s*.006),(-.088,.004,s*.023)],.0026,TEAL)
        orb(g,-.064,.006,0.,.007,.005,.006,(51,128,173),0.,10,6)
    return g


def egg():
    g=Mesh()
    # Soft pleats fold around the base, leaving the painted bands visible.
    indigo=(65,74,132)
    for i in range(18):
        a=2.*pi*i/18
        u,v=.042*cos(a),.043*sin(a)
        orb(g,u,.014+.003*cos(4*a),v,.019,.011,.017,
            indigo if i%2 else (89,104,166),0.,12,7)
    orb(g,0.,.008,0.,.055,.008,.051,indigo)
    orb(g,0.,.044,0.,.036,.041,.034,(249,223,166),0.,28,18)
    for j,r in enumerate((CORD,(120,68,139))):
        def at(t):
            a=2*pi*t
            y=.011-.020*j+(.005*(1 if t*24%2<1 else -1) if not j else .004*cos(6*a))
            scale=(1-(y/.041)**2)**.5
            return (.036*scale*cos(a),.044+y,.034*scale*sin(a))
        samples=24 if not j else 60
        path(g,[at(i/samples) for i in range(samples+1)],.0023,r)
    for x in (-.009,.009):
        orb(g,x,.081,-.012,.0035,.0025,.0032,TEAL)
    return g


MODELS={"mirror":mirror,"feather":feather,"box":coffer,"lid":lid,"seal":lambda:seal(False),
        "cut":lambda:seal(True),"note":paper,"coins":coins,"egg":egg,"key":key}


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for name,make in MODELS.items():
        art(folder,"hoshi_gift_"+name,make())
    rows=(pose(i,f)[0] for i in range(2) for f in range(N))
    (folder/"hoshi_gift_hands.mot").write_bytes(bank(rig()[0],rows))


if __name__=="__main__":
    build(Path(sys.argv[1]))
