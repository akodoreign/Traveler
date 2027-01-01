"""Kyuden Hida, the open gallery, Kage and the three guest departures."""
from io import BytesIO
from math import cos,sin,pi
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
import human_fit as h
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from lion_wood import lathe
from river_charge_assets import art,pm,precise,smdl,TEX
from root_walk import legs
from wall_rites_assets import box,rod
from winter_hearing_assets import SCALE as COURT, LIFT as FLOOR,foot,STRIDE

BANK="native_environment/verdict_witness"
SCALE=dict(COURT)
for role in ("kage","kuhime","goro","sachiko","michio"):
    SCALE[role]=.01125*np.array(h.table("native_chara/roster.json")["side_"+role]["proportions"])
LIFT=dict(FLOOR,kage=.0049,kuhime=.00478,goro=.00501,sachiko=.00509,michio=.00471)
CLIPS=(("nod","lord",39),("away","kage",53),("grief","kage",86),
       ("comfort","kuhime",86),("window","scout",35),("answer","kaiu",47),
       ("escort","goro",73),("road","sachiko",73),("names","michio",73))
INDEX={k:sum(c[2] for c in CLIPS[:i]) for i,(k,_,_) in enumerate(CLIPS)}
CLOSE=np.array([-.123,.0,.553])
GRIP=np.array([.269,.878,.0])
WIDTH=.096
INK=(64,39,42)
RED=(156,46,24)
OAK=(102,56,33)
PAPER=(232,211,159)
GILT=(200,139,58)


def hand(k,role,s,t,f):
    swing=cos(t*pi)*sin(pi*min(t,6.-t,.5))
    rest=np.array([.097-s*.064*swing,.742*SCALE[role][1]/.01125,.188*s])
    pos,axis,palm=rest,np.array([.42,-.89,0.]),Z
    curl,thumb=.209,.43
    if k=="comfort" and s<0:
        # Left on her own side until she has raised her arm, then down
        # to the rounded shoulder of Kage's robe.
        pos=rest+(np.array([.103,1.0914,-.373])-rest)*f+np.array([.073,.181,.036])*sin(pi*f)
        axis=(1.-f)*axis+np.array([.96,-.18,-.31])*f+[.51*sin(pi*f),0.,0.]
        palm=Z*(1.-f)+np.array([-.32,-1.,.0])*f
        curl=.084
    if k=="grief" and s<0:
        pos=rest+(np.array([.188,1.145,-.092])-rest)*f
        axis=axis*(1.-f)+np.array([-.42,.81,.48])*f+[1.24*sin(pi*f),0.,0.]
        palm=Z*(1.-f)-X*f
        curl=.312
    if k=="answer" and s<0:
        pos=rest+(np.array([.336,.969,-.216])-rest)*f
        axis=axis*(1.-f)+np.array([.962,.243,.212])*f
        palm=Z*(1.-f)+np.array([0.,-1.,.13])*f
        curl=.117
    if k=="road" and s>0:
        pos=rest+(np.array([.246,1.127,.282])-rest)*f
        axis=axis*(1.-f)+np.array([.43,1.,.573])*f+[.73*sin(pi*f),0.,0.]
        curl=.298
    if k=="names":
        pos=GRIP+[-.0465,0.,s*(WIDTH+.043)]
        axis=X
        curl,thumb=.548,1.057
    return pos,orientation(axis,palm),curl,thumb


def pose(k,role,n,last):
    parts,named=rig()
    scale=SCALE[role]
    walk=k in ("escort","road","names")
    t=n/12. if walk else 0.
    u=n/last
    f=smooth(u,0.,.42)-smooth(u,.57,1.)
    if k in ("away","window"):f=smooth(u,.05,.93)
    if k in ("grief","comfort"):f=smooth(u,.023,.465)
    turn=smooth(u,.544,.826)
    tilt={"nod":.247*f,"away":.431*f,"grief":.431+.046*f+.027*sin(u*pi*6),
          "comfort":.193-.641*turn,"window":.32*f,"answer":.077*f,"names":.139}.get(k,.0)
    spin={"away":.591*f,"grief":.591-.557*f,"comfort":.978*(1.-turn),
          "road":-.392*f,"answer":.31*f}.get(k,.0)
    rock=cos(pi*t)
    hip=np.array([0.,(56.75+1.03*rock*rock)*scale[1],-.012*rock])
    hands=[hand(k,role,s,t,f) for s in (-1,1)]
    frames,world,aims=[],{},{}
    for b in parts:
        name=b["name"]
        key=dict(b["keys"][2186])
        p=world.get(b["parent"],np.eye(4))
        side=1 if name.endswith("F") else -1
        if walk:
            if name in ("pelvis","sheathed"):key["p"]=hip/scale
            if name.startswith("thigh"):
                ankle=foot(t,side,6.)/scale+Y*(6.018-.018*side)
                legs(b,named,(local_matrix(key)@p)[3,:3],ankle,aims,side,0.)
        if name in ("spine","head"):
            pitch=tilt if name=="head" else (.042 if k=="grief" else .0)
            yaw=spin if name=="head" else (.034*rock if walk else 0.)
            rot=(local_matrix(key)@p)[:3,:3]@matrix(Z,-pitch)@matrix(Y,yaw)
            key["q"]=quaternion(rot@p[:3,:3].T)
        if name.startswith("upper"):
            target=hands[int(side>0)][0]
            guide=[-.62,-.72,.465*side]
            if k=="comfort" and side<0:guide=[-.27,-.94,.38]
            reach(b,named,(local_matrix(key)@p)[3,:3],(target-LIFT[role]*Y)/scale,aims,np.array(guide))
        if name in aims:key["q"]=quaternion((aims[name]@np.linalg.inv(p))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            s=1 if name[-1 if name.startswith("hand") else -2]=="F" else -1
            _,rot,curl,thumb=hands[int(s>0)]
            if name.startswith(FINGERS):
                if name.startswith("thumb"):curl=thumb
                rot=matrix(X,s*curl*int(name[-1]))@rot
            key["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(key)@p
        frames.append(key)
    return frames


def motion():
    return bank(rig()[0],(pose(k,r,i,n-1) for k,r,n in CLIPS for i in range(n)))


def window():
    g=Mesh()
    # One bay over the audience floor, with a broad open sightline down
    # from the balustrade. The Wall runs into the hills behind the gallery.
    box(g,0.,-.119,-.672,5.05,.12,1.77,INK)
    box(g,0.,-1.06,.023,5.03,.954,.203,OAK)
    box(g,0.,-.23,.051,5.04,.078,.227,INK)
    for j in range(10):
        box(g,0.,-.018,.094-.173*j,5.025,.019,.17,(113+5*(j%3),71,46))
    for x in (-2.4,-1.27,1.27,2.4):
        box(g,x,-.167,.087,.127,2.427,.159,OAK)
        for y in (.0,.682,1.914):
            box(g,x,y,.087,.146,.071,.184,INK)
            box(g,x,y+.026,.087,.15,.013,.186,GILT)
    for y,w,c in ((.014,.193,INK),(.577,.071,OAK),(.651,.023,GILT),(.681,.048,INK),(2.014,.22,OAK)):
        box(g,0.,y,.087,5.02,w,.167,c)
    for j in range(17):
        box(g,(j-8)*.14,.17,.087,.039,.429,.042,OAK)
    for s in (-1,1):
        x=s*1.832
        for i in range(3):
            z=.071 if i==0 else (-1.549 if i==1 else -.737)
            xx=x if i<2 else s*2.406
            w,d=(1.052,.013) if i<2 else (.013,1.652)
            box(g,xx,.0,z,w,.689,d,OAK)
            box(g,xx,.684,z,w,1.335,d,(168,137,96))
            for j in range(8):
                box(g,xx,.728+.165*j,z,w+.021,.017,d+.025,OAK)
            for j in range(6):
                box(g,xx+(.164 if i<2 else 0.)*(j-2.5),.684,
                    z+(.25 if i==2 else 0.)*(j-2.5),.031,1.335,.031,OAK)
    # Continuous ridge profiles avoid vertical joints in the distant snow.
    for far in (True,False):
        pos,col,tris=[],[],[]
        for j in range(231):
            x=(j-115)*.035
            edge=1.32+.13*sin(2.1*x)+.15*cos(4.1*x)+.017*sin(24*x)
            z=-2.765 if far else -2.62
            pos.extend([(x,-.62,z),(x,3.58 if far else edge,z)])
            col.extend([(152,169,180),(40,64,99)] if far else [(98,111,128),(48,65,81)])
            if j:
                h=2*j
                tris.extend([(h-2,h,h+1),(h-2,h+1,h-1)])
        g.tris("ink",pos,tris,[(0.,0.)]*len(pos),col=col)
    for j in range(39):
        x=(j-19)*.169
        y=.918+x*.052
        box(g,x,-.342,-2.298,.175,y+.342,.185,(42,57,73))
        box(g,x,y,-2.298,.174,.055,.224,(101,114,123))
        box(g,x,y+.052,-2.3,.084,.087,.133,(46,60,75))
    for x in (-1.166,1.785):
        y=.918+x*.052
        box(g,x,y-.31,-2.296,.273,.607,.266,(38,47,60))
        for k in range(7):
            box(g,x,y+.277+.023*k,-2.26,.456-.053*k,.026,.388-.038*k,(21,34,45))
        for k in range(3):box(g,x-.078+.078*k,y+.172,-2.16,.029,.053,.007,GILT)
    return g


def lamp():
    g=Mesh()
    lathe(g,[(.136,.0),(.142,.035),(.103,.082),(.044,.106),(.037,.739),(.114,.77)],
          [INK,OAK,GILT],18)
    lathe(g,[(.147,.76),(.149,.791),(.117,.812)],[INK,GILT],16)
    lathe(g,[(.111,1.158),(.131,1.169),(.134,1.2),(.0,1.209)],[GILT,INK,INK],16)
    shade=Mesh()
    lathe(shade,[(.117,.812),(.117,.869),(.116,.919),(.114,1.052),(.112,1.11),(.111,1.158)],
          [(215,129,48),(233,153,54),(240,182,86),(230,154,54),(214,127,47)],24)
    g.parts["paper"]=shade.parts["ink"]
    for j in range(8):
        x,z=.118*cos(j*pi/4),.118*sin(j*pi/4)
        rod(g,(x,.79,z),(x,1.17,z),.006,OAK,7)
    for y in (.846,1.108):
        lathe(g,[(.12,y),(.12,y+.009)],[RED],16)
    return g


def names():
    g=Mesh()
    for s in (-1.,1.):
        x=s*WIDTH
        rod(g,(x,-.089,0.),(x,.162,0.),.01628,OAK,18)
        rod(g,(x,.034,0.),(x,.145,0.),.017,PAPER,18)
        for y in (-.073,.028,.134):
            rod(g,(x,y,0.),(x,y+.006,0.),.015,GILT,18)
    box(g,0.,.034,0.,WIDTH*2,.111,.004,PAPER)
    for z in (.0021,-.0021):
        for x in (-.062,-.033,-.005,.023,.05,.068):
            for j in range(5):
                box(g,x,.119-.014*j,z,.012,.0037,.001,INK)
                box(g,x-.002,.116-.014*j,z,.002,.012,.001,INK)
        box(g,-.074,.045,z,.013,.015,.001,RED)
    return g


def eyes():
    # The native portrait's third material also owns the pin and lips.
    # Rebuild only the two iris regions for this local material, retaining
    # the native pupil, highlights, edge shadows and all expression UVs.
    _,materials=h.mesh("native_human/side_kuhime_modelled_portrait_face")[:2]
    assert materials[2]["name"]=="eyes"
    src=Image.open(BytesIO(h.read(materials[2]["texture"]))).convert("RGBA")
    assert src.size==(1024,1024)
    atlas=np.array(src)
    for x in (415.5,652.5):
        a=atlas[848:975,int(x)-42:int(x)+43,:3]
        y,u=np.mgrid[848:975,int(x)-42:int(x)+43]
        r,g,b=a.astype(float).transpose(2,0,1)
        d=((u-x)/39.8)**2+((y-911.)/62.)**2
        w=np.clip((1.-d)*11.,0.,1.)*np.clip((r-g-13.)/37.,0.,1.)*np.clip((144.-b)/58.,0.,1.)
        light=np.clip((r+g*.2)/169.,.12,1.28)
        rgb=np.array([60.,120.,236.])*light[:,:,None]
        a[:]=np.clip(a*(1.-w[:,:,None])+rgb*w[:,:,None],0,255).round().astype('uint8')
    return Image.fromarray(atlas)


def build(folder):
    (folder/"tex").mkdir(parents=True,exist_ok=True)
    for make in (window,names):art(folder,"verdict_"+make.__name__,make())
    data,lo,hi=smdl(precise(lamp()),["ink","paper"])
    meta=pm("verdict_lamp",lo,hi,[("ink",.76,TEX["ink"]),("paper",.9,TEX["ink"])])
    a,tail=meta.split('name = "paper"')
    (folder/"verdict_lamp.pm").write_text(a+'name = "paper"'+tail.replace("0xff000000","0xff780000"),newline="\n")
    (folder/"verdict_lamp.mdl").write_bytes(data)
    eyes().save(folder/"tex/verdict_eyes.png")
    (folder/"verdict_witness.mot").write_bytes(motion())


if __name__=="__main__":
    build(Path(sys.argv[1]))
