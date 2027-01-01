"""Winter Court. Unoccupied Unicorn mats, paired scroll rollers and court movements."""
from math import cos,sin,floor,pi
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
import human_fit as h
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from river_charge_assets import art
from root_walk import legs
from wall_rites_assets import box,rod

SCALE={k:.01125*np.array(h.table("native_chara/roster.json")[key]["proportions"])*
       ([1.075,1.,1.075] if k=="scout" else [1.,1.,1.]) for k,key in {
       "scout":"trav_natsuko","lord":"side_kisada","kaiu":"side_takakana","guard":"side_townguard","chief":"side_sergeant",
       "yogo":"side_shigeru","bride":"side_mutsuye","shield":"side_noboru"}.items()}
LIFT={"scout":-.00254,"lord":.0061,"kaiu":.0049,"guard":.00471,"chief":.00471,"yogo":.00465,"bride":.00479,"shield":.00477}
BANK="native_environment/hearing_winter"
GILT=(224,182,99)
INK=(59,38,67)
PAPER=(223,203,161)
SILK=(99,54,120)
RED=(152,39,32)
WIDTH=.176
HANDLE=.0143
CENTER=np.array([.268,.867,0.])


def mat():
    # Plain rush mats edged in purple damask, hoof embroidered at the head.
    g=Mesh()
    box(g,0.,0.,0.,1.12,.022,.74,INK)
    box(g,0.,.022,0.,1.113,.009,.727,SILK)
    for j in range(45):
        value=sin(1.5*j)
        colour=tuple(round(c+value*7) for c in (182,154,110))
        box(g,0.,.031,.014*j-.308,1.,.002,.0138,colour)
    for s in (-1,1):
        for x in (.501,.544):
            box(g,s*x,.031,0.,.006,.0015,.718,GILT)
        box(g,0.,.031,s*.328,1.,.0015,.004,GILT)
        for j in range(22):
            box(g,s*.522,.031,j*.031-.326,.012,.002,.013,(169,112,142))
    for i in range(14):
        def hoop(k):
            angle=(k/14.-.5)*pi*1.25
            return (.4+.079*cos(angle),.037,.08*sin(angle))
        rod(g,hoop(i),hoop(i+1),.005,SILK)
    for s in (-1.,1.):
        rod(g,(.369,.037,s*.073),(.322,.037,s*.073),.005,SILK)
        rod(g,(.322,.037,s*.067),(.322,.037,s*.081),.005,SILK)
    return g


def scroll():
    # The written side faces the reader. Both free dowels extend below
    # the paper. Hands hold the handles outside the written panel.
    g=Mesh()
    for s in (-1.,1.):
        x=s*WIDTH
        rod(g,(x,-.098,0.),(x,.163,0.),HANDLE,(116,63,41),16)
        rod(g,(x,.038,0.),(x,.151,0.),.017,PAPER,16)
        for j in (-.089,-.067,.038,.148):
            rod(g,(x,j,0.),(x,j+.005,0.),.016,GILT,16)
    box(g,0.,.043,0.,WIDTH*2,.104,.003,PAPER)
    for z in (-.002,.002):
        for y in (.049,.141):box(g,0.,y,z,.341,.002,.0012,(183,127,69))
    for j in range(16):
        n=6+j*13%4
        for i in range(n):
            x=.133-.018*j
            y=.13-.009*i
            box(g,x,y,-.002,.006,.003,.0015,INK)
            box(g,x-.002,y-.002,-.002,.001,.008,.0015,INK)
    box(g,-.142,.062,-.002,.017,.017,.0015,RED)
    return g


# One bank shared by the hearing portraits, the walk to the duelling
# space, the two escorts and the court turning to look at Natsuko.
CLIPS=(
    ("lean","kaiu",47),("think","scout",43),("shrug","scout",43),("point","scout",39),
    ("scratch","scout",44),("bow","scout",39),("blood","shield",39),("thanks","bride",39),
    ("scroll","kaiu",45),("voice","yogo",43),("still","scout",15),("turn","guard",34),
    ("step","scout",49),("defend","shield",73),("go","bride",73),("watch","guard",73),
    ("pull","yogo",73),("east","guard",73),("west","chief",73),
)
INDEX={k:sum(c[2] for c in CLIPS[:j]) for j,(k,_,_) in enumerate(CLIPS)}
STRIDE=.309
SIDE=.515
TIME=12.
ROLL_Y=(.00415,.00415)


def foot(t,s,last=6.):
    # The first and last feet close under the actor. While loaded, the
    # world position of each foot stays fixed as the torso moves past.
    j=2*floor((t+.51-(s>0))*.5)+int(s>0)
    u=smooth(t,max(0.,j+.51),min(last,j+1.49))
    v=max(0.,j)*(1.-u)+min(last,j+2)*u
    return np.array([(v-t)*STRIDE,.059*sin(pi*u),s*.067])


def scroll_target(s,u):
    grip=CENTER+np.array([-.032*(1.-u),-.053*(1.-u),s*WIDTH])
    hand=grip+np.array([-.0465,0.,s*(.039+ROLL_Y[int(s>0)])])
    return grip,hand


def target(k,role,s,t,f,roll):
    walk=k in ("defend","step","go","watch","pull","east","west")
    swing=cos(pi*t)*sin(pi*min(t,(4. if k=='step' else 6.)-t,.5)) if walk else 0.
    y=.742*SCALE[role][1]/.01125
    relaxed=np.array([.093-s*.062*swing,y,.188*s])
    wrist=relaxed
    fingers,thumb=.226,.478
    axis=np.array([.446,-.934,0.])
    palm=np.array([0.,0.,1.])
    hit=None
    if k=="scroll":
        hit=scroll_target(s,f)[1]
        fingers,thumb=.548,1.057
        axis=X
    elif k=="pull":
        hit=np.array([.187,.83+.012*roll,.208*s])
        axis=[1.,.25,.09*s]
    elif k=="east" and s<0 or k=="west" and s>0:
        hit=np.array([.080,.83+.012*roll,.212*s])
        axis=[.64,-.08,.8*s]
        fingers=.403
    elif k=="voice":
        hit=np.array([.326,.924+.146*(s>0),s*.203])
        axis=np.array([1.,.68,.31*s]);fingers=.086
    elif k in ("bow","blood","thanks"):
        hit=np.array([.277,.637*SCALE[role][1]/.01125,s*.114])
        axis=np.array([.32,-1.,-.07*s])
        fingers=.112
    elif k=="lean" and s<0:
        hit=np.array([.247,1.063,-.074])
        axis=np.array([-.17,1.,.18])
        fingers=.125
    elif k=="think" and s<0:
        hit=np.array([.235,1.162,-.037])
        axis=np.array([-.306,1.,.36])
    elif k=="shrug":
        hit=np.array([.24,.965,s*.282])
        axis=np.array([1.,.283,s*.372])
        palm=np.array([0.,-s,0.]);fingers=.092
    elif k=="point" and s<0:
        hit=np.array([.349,1.017,-.217])
        axis=np.array([.93,-.521,-.218])
        fingers=.498
    elif k=="scratch" and s<0:
        hit=np.array([.188,1.213,-.194])
        axis=np.array([-.41,1.,.31])
        fingers=.382
    if hit is not None:
        # Rotating in the vertical plane avoids turning the palms
        # inside out as the speaker raises or lowers a hand.
        u=1. if walk or k=="scroll" else f
        wrist=relaxed+(hit-relaxed)*u
        axis=np.array([.46,-.96,0.])*(1.-u)+np.array(axis)*u+[.82*sin(pi*u),0.,0.]
        palm=np.array(palm)*u+np.array([0.,0.,1.])*(1.-u)
    return wrist,orientation(axis,palm),fingers,thumb


def pose(k,role,n,last):
    parts,named=rig()
    scale=SCALE[role]
    frames,world,aims=[],{},{}
    walk=k in ("defend","step","go","watch","pull","east","west")
    t=n/TIME if walk else 0.
    u=n/last
    f=smooth(u,.0,.46)-smooth(u,.61,1.)
    if k in ("lean","scroll","still"):f=smooth(u,0.,.82)
    if k=="scratch":f+=.025*sin(6.*pi*u)
    bend={"lean":.223,"think":.059,"bow":.435,"blood":.524,
          "thanks":.624,"voice":-.118,"pull":-.166,"scroll":.071}.get(k,0.)
    glance={"think":.201,"still":.327,"lean":-.046,"scroll":.226,"point":.112}.get(k,.066)
    turn=.46*f if k=="turn" else 0.
    rock=cos(pi*t)
    hip=np.array([0.,(56.75+1.03*rock*rock)*scale[1],-.012*rock])
    hands=[target(k,role,s,t,f,rock) for s in (-1,1)]
    for b in parts:
        name=b["name"]
        key=dict(b["keys"][2186])
        p=world.get(b["parent"],np.eye(4))
        side=1 if name.endswith("F") else -1
        if walk:
            if name in ("pelvis","sheathed"):key["p"]=hip/scale
            if name.startswith("thigh"):
                ankle=foot(t,side,last/TIME)/scale+Y*(6.018-.018*side)
                legs(b,named,(local_matrix(key)@p)[3,:3],ankle,aims,side,0.)
        if name in ("spine","head"):
            pitch=bend*(1. if walk else f) if name=="spine" else glance*f
            spin=turn*(.37 if name=="spine" else 1.)+(.034*rock if walk and name=="spine" else 0.)
            rot=(local_matrix(key)@p)[:3,:3]@matrix(Z,-pitch)@matrix(Y,spin)
            key["q"]=quaternion(rot@p[:3,:3].T)
        if name.startswith("upper"):
            target_pos=hands[int(side>0)][0]
            reach(b,named,(local_matrix(key)@p)[3,:3],(target_pos-LIFT[role]*Y)/scale,aims,
                  np.array([-.64,-.72,.465*side]))
        if name in aims:key["q"]=quaternion((aims[name]@np.linalg.inv(p))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            s=1 if name[-1 if name.startswith("hand") else -2]=="F" else -1
            _,rot,curl,thumb=hands[int(s>0)]
            if name.startswith(FINGERS):
                if name.startswith("index") and k=="point" and s<0:curl=.047
                if name.startswith("thumb"):curl=thumb
                rot=matrix(X,s*curl*int(name[-1]))@rot
            key["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(key)@p
        frames.append(key)
    return frames,{b["name"]:world[b["id"]] for b in parts}


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for maker in (mat,scroll):art(folder,"hearing_"+maker.__name__,maker())
    rows=(pose(k,r,i,n-1)[0] for k,r,n in CLIPS for i in range(n))
    (folder/"hearing_winter.mot").write_bytes(bank(rig()[0],rows))


if __name__=="__main__":
    build(Path(sys.argv[1]))
