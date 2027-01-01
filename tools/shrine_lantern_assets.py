"""A laced washi lamp and wick for the women's shrine."""
from math import cos,pi,sin
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from river_charge_assets import art
from wall_rites_assets import rod
from island_return_assets import SCALE,WIDTH,ROLES
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
import human_fit as h
from kitsuki_hands import X,Y,Z,FINGERS,orientation


GOLD=(194,125,63)
RED=(146,40,29)
INDIGO=(47,54,75)
WOOD=(77,43,32)
INK=(41,24,31)
PAPER=(200,176,142)
SILK=(235,194,108)
BASE=.018
TOP=.213
HANDLE=.307
RADIUS=.0143
GRIP=.053


def rim(g,y,a,b,r,col,n=24):
    for i in range(n):
        def at(t):return (r*sin(t),y,r*cos(t))
        rod(g,at(2*pi*i/n),at(2*pi*(i+1)/n),a,col,b)


def profile(y):
    return .062+.015*sin(pi*(y-BASE)/(TOP-BASE))


def shade(lit):
    g=Mesh()
    def point(y,t):
        r=profile(y)+(.00062 if lit else 0.)
        return (r*sin(t),y,r*cos(t))
    for j in range(16):
        low=BASE+j*(TOP-BASE)/16
        high=BASE+(j+1)*(TOP-BASE)/16
        for k in range(24):
            a,b=2*pi*k/24,2*pi*(k+1)/24
            heat=sin((j+.5)*pi/16)**.54*(.95+.05*sin(4.*a))
            col=np.array((251,131,51))+np.array((3,89,78))*heat if lit else np.array(PAPER)
            col=tuple(np.minimum(255,np.round(col+4.*sin(k*2.+j*23.))).astype(int))
            row=[point(low,a),point(low,b),point(high,b),point(high,a)]
            g.quad("ink",row,col=col)
            g.quad("ink",row[::-1],col=col)
    return g


def paper():
    g=shade(False)
    rod(g,(0,0,0),(0,.012,0),.069,WOOD,24)
    rod(g,(0,.012,0),(0,.018,0),.067,INDIGO,24)
    rim(g,.015,.0013,6,.067,GOLD)
    rim(g,.222,.009,10,.059,WOOD)
    rim(g,.218,.0012,6,.068,GOLD)
    for j in range(17):
        y=BASE+(TOP-BASE)*j/16.
        rim(g,y,.00124 if j not in (1,15) else .002,6,profile(y)+.0015,
            RED if j in (1,15) else GOLD if j%4 else INDIGO)
    for k in range(4):
        a=pi/4+k*pi/2
        def at(y):return ((profile(y)+.003)*sin(a),y,(profile(y)+.003)*cos(a))
        for j in range(8):
            low=BASE+(TOP-BASE)*j/8.
            rod(g,at(low),at(low+(TOP-BASE)/8),.0025,WOOD,7)
    for s in (-1,1):
        rod(g,(s*.061,.223,0.),(s*.061,HANDLE,0.),.004,INK,8)
        rod(g,(s*.061,.222,0.),(s*.061,.242,0.),.007,GOLD,10)
    rod(g,(-.061,HANDLE,0.),(.061,HANDLE,0.),.004,INK,10)
    rod(g,(-GRIP,HANDLE,0.),(GRIP,HANDLE,0.),RADIUS,WOOD,16)
    for x in (-.049,.049):rod(g,(x-.002,HANDLE,0.),(x+.002,HANDLE,0.),.015,GOLD,16)
    rod(g,(0,.014,0),(0,.188,0),.018,(214,179,122),14)
    rod(g,(0,.188,0),(0,.245,0),.0025,INK,9)
    return g


def fire():
    g=shade(True)
    rod(g,(0.,.241,0.),(0.,.262,0.),.006,(255,169,40),12)
    rod(g,(0.,.259,0.),(.002,.276,0.),.003,(255,244,177),10)
    return g


def taper():
    g=Mesh()
    rod(g,(0.,0.,-.081),(0.,0.,.127),RADIUS,(208,170,103),16)
    for dz in (-.072,-.055,.054,.101):
        rod(g,(0.,0.,dz),(0.,0.,dz+.004),.015,RED,12)
    rod(g,(0.,0.,.127),(0.,0.,.173),.004,INK,8)
    return g


def spark():
    g=Mesh()
    rod(g,(0.,0.,0.),(0.,.025,0.),.008,(255,151,28))
    rod(g,(0.,.006,-.005),(.003,.04,-.004),.004,(255,244,166))
    return g


BANK="native_environment/shrine_tend"
FRAMES=221
SIZE=SCALE[:8]*np.array([(w,1.,w) for w in WIDTH[:8]])
LIFT=np.array([-.0031,-.01235,-.0029,-.0025,-.0027,-.0026,-.0079,-.00255])
KEEL=h.motion("native_environment/suitengu_kneel")


def path(i,f):
    # Carry the lit taper across the upper rim first, then move the lamp
    # alone. Wait for it to touch stone before opening the second hand.
    u=smooth(f,17,43)-smooth(f,54,81)
    v=smooth(f,70,112)
    extra=.078 if i==6 else 0.  # Tamotsu's thicker knees
    lamp=np.array([.414+extra+.038*v,.088*(1.-v)+.028*sin(pi*v),.128])
    wand=np.array([.339+(.075+extra)*u,.373-.040*u,-.203+.158*u])
    return lamp,wand


# Millimetre offsets from the two grip axes to fit the knuckles at
# each Traveler's native build, including field width and armor.
GRASP=np.array([(7.558,9.120),(1.028,1.519),(1.154,1.596),(-.535,7.231),
                (-.226,-1.959),(-2.300,-1.780),(14.029,12.918),(-4.253,.471)])*.001


def goals(i,f):
    lamp,wand=path(i,f)
    def fist(s,point,turn):
        return (point+[-.0465,0.,s*.039]@turn,
                orientation([1.,0.,0.],[0.,0.,1.])@turn,.548,1.057)
    near=fist(-1,wand+GRASP[i,0]*Y,matrix(X,pi/2))
    wrist,rot,curl,thumb=fist(1,lamp+HANDLE*Y+GRASP[i,1]*Z,matrix(Z,-pi/2))
    open_hand=smooth(f,112,124)
    rest=smooth(f,123,153)
    wrist=wrist+[0.,.036*open_hand,0.]
    home=np.array([.206,.363,.117])
    rot=rot@matrix(Z,rest*1.172)
    return near,(wrist+(home-wrist)*rest+[0.,.046*sin(pi*rest),0.],
                 rot,curl-.46*open_hand,thumb-.98*open_hand)


def pose(i,f):
    parts,named=rig()
    aims=goals(i,f)
    gaze=smooth(f,0,42)-smooth(f,51,85)
    bend=.282+.151*smooth(f,77,110)-.369*smooth(f,117,153)
    respect=smooth(f,160,185)-smooth(f,194,220)
    bend+=.285*respect
    dip=.17+.091*gaze+.115*respect
    world,targets={},{}
    row=[]
    for b,base in zip(parts,KEEL,strict=True):
        n=b["name"]
        assert n==base["name"]
        k=dict(base["keys"][125 if i==1 else 377 if i==6 else 251])
        p=world.get(b["parent"],np.eye(4))
        if n in ("spine","head"):
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,-bend if n=="spine" else -dip)
            k["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            s=1 if n.endswith("F") else -1
            target=aims[s>0][0]
            reach(b,named,(local_matrix(k)@p)[3,:3],(target-LIFT[i]*Y)/SIZE[i],targets,
                  np.array([-.54,-.74,.48*s]))
        if n in targets:
            k["q"]=quaternion((targets[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            s=1 if n[-1 if n.startswith("hand") else -2]=="F" else -1
            _,rot,other,thumb=aims[s>0]
            if n.startswith(FINGERS):
                curl=thumb if n.startswith("thumb") else other
                rot=matrix(X,s*curl*int(n[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for item in (paper,fire,taper,spark):
        art(folder,"shrine_"+item.__name__,item(),item in (fire,spark))
    rows=(pose(i,f)[0] for i in range(8) for f in range(FRAMES))
    (folder/"shrine_tend.mot").write_bytes(bank(rig()[0],rows))


if __name__=="__main__":
    build(Path(sys.argv[1]))
