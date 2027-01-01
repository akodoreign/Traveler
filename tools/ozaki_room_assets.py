"""Ozaki's lacquered chest, Isawa carving, and sliding screen at the real barracks crate."""
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh, pm, smdl
from broken_shrine_assets import BLACK, BRASS, DARK, GOLD, IVORY, LACQUER, PINE, VERMILION, orb, reach, rod
from court_frames import TEX
from drop_soup_motion import local_matrix, matrix, quaternion, smooth, unit
from foe_fidgets import motion_bytes
from human_fit import mesh, motion, table
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from payroll_props import box, plane, precise

RED=(126,38,19)
PALE=(238,193,98)
INK=(32,30,28)
PAPER=(210,186,130)
STONE=(158,101,43)
GILT=(198,141,71)
WOOD=(54,27,18)
BANK="ozaki_search.mot"


def panel(g,x,z,w,moving=False):
    box(g,x,.887,z,w,1.766,.019,PAPER)
    for side in (-1,1):
        box(g,x+side*(w*.5-.018),.887,z,.036,1.774,.045,WOOD)
    for y in (.048,.350,1.443,1.729):
        box(g,x,y,z,w,.043,.046,PINE)
    box(g,x,.180,z,w-.043,.261,.032,PINE)
    box(g,x,.184,z-.017,w-.078,.209,.008,WOOD)
    box(g,x,.184,z-.023,w-.123,.164,.008,DARK)
    for j in range(5):
        box(g,x,.527+.191*j,z,w-.055,.014,.038,PINE)
    for j in range(1,5):
        box(g,x+w*(j/5-.5),.903,z,.011,1.048,.034,PINE)
    for j in range(1,8):
        box(g,x+w*(j/8-.5),1.583,z,.014,.238,.033,PINE)
    # A recessed finger plate, with two brass pins.
    if moving:
        box(g,.055,.845,-.022,.088,.232,.021,WOOD)
        box(g,.055,.845,-.034,.069,.201,.010,BRASS)
        box(g,.055,.845,-.040,.056,.159,.004,INK)
        for side in (-1,1):
            orb(g,.055,.845+.09*side,-.04,.004,.004,.002,PALE,sides=8,rings=4)


def screen():
    g=Mesh()
    panel(g,.307,0.,.614,True)
    return g


def frame():
    g=Mesh()
    for x in (-.318,.911,1.527,2.143):
        panel(g,x,.060,.617)
    for x in (-.646,2.479):
        box(g,x,.941,.025,.075,1.882,.149,WOOD)
        for y in (.12,1.718):
            box(g,x,y,.025,.082,.047,.157,BRASS)
    box(g,.916,1.827,.022,3.19,.108,.125,WOOD)
    box(g,.916,1.802,-.043,3.19,.011,.007,GOLD)
    return g


def figure(g):
    # Local figurine, kept inside the coffer. The missing tip of the halo,
    # singed folds and re-used vermilion identify the damaged shrine.
    box(g,0.,.037,0.,.223,.021,.149,GILT)
    box(g,0.,.049,0.,.207,.007,.135,STONE)
    orb(g,0.,.076,0.,.088,.036,.058,STONE)
    orb(g,0.,.121,0.,.052,.068,.041,GILT)
    orb(g,0.,.197,-.006,.035,.042,.034,GILT)
    orb(g,0.,.215,.004,.036,.029,.032,WOOD)
    orb(g,0.,.242,.014,.018,.014,.017,WOOD)
    orb(g,0.,.235,.013,.019,.004,.018,BRASS)
    orb(g,0.,.164,-.034,.021,.025,.011,WOOD)
    orb(g,0.,.193,-.039,.005,.009,.006,PALE)
    for s in (-1,1):
        orb(g,s*.034,.192,-.006,.006,.012,.006,STONE)
        orb(g,s*.015,.201,-.036,.009,.002,.002,INK,-s*.14,sides=12,rings=5)
        orb(g,s*.014,.206,-.035,.011,.0024,.002,WOOD,s*.19,sides=12,rings=5)
        orb(g,s*.009,.181,-.038,.012,.003,.004,WOOD,s*.19,sides=12,rings=5)
        # Folded robes and a small scroll held across both hands.
        orb(g,s*.052,.115,-.009,.021,.041,.025,GILT,s*.26)
        rod(g,(s*.057,.113,-.015),(s*.029,.119,-.056),.016,STONE)
        for j in range(3):
            a=.037+.006*j
            rod(g,(s*a,.116,-.049+.006*j),(s*(a-.007),.127,-.049+.006*j),.004,PALE)
        orb(g,s*.028,.119,-.052,.012,.011,.011,GILT)
        rod(g,(s*.028,.162,-.024),(s*-.009,.127,-.046),.004,PALE)
        for j in range(4):
            orb(g,s*(.023+j*.013),.077,-.037,.02,.012,.019,GILT,s*(.89-.285*j))
    rod(g,(-.041,.124,-.063),(.041,.124,-.063),.005,WOOD)
    rod(g,(-.021,.124,-.063),(.021,.124,-.063),.007,IVORY)
    for j in range(23):
        if j in (5,6):continue
        a,b=2*pi*j/23,2*pi*(j+1)/23
        pa=(.069*cos(a),.178+.076*sin(a),.042)
        pb=(.069*cos(b),.178+.076*sin(b),.042)
        rod(g,pa,pb,.0044,PALE if j not in (4,7) else INK)
        if j%2:
            rod(g,pa,(1.09*pa[0],.178+.084*sin(a),.042),.0019,BRASS)


def chest():
    g=Mesh()
    box(g,0.,.009,0.,.396,.018,.281,WOOD)
    box(g,0.,.021,0.,.379,.011,.262,RED)
    # Four square feet land between the two curved bands on the old box.
    for s in (-1,1):
        for edge in (-1,1):
            box(g,s*.172,-.008,edge*.112,.016,.016,.016,WOOD)
        box(g,s*.190,.070,0.,.014,.105,.278,LACQUER)
        box(g,s*.192,.12,0.,.017,.005,.281,GOLD)
        box(g,0.,.070,s*.133,.377,.105,.014,LACQUER)
        box(g,0.,.12,s*.134,.371,.005,.017,GOLD)
        for x in (.127,.175):
            box(g,s*x,.066,-.141,.013,.096,.005,BRASS)
            for y in (.035,.097):
                orb(g,s*x,y,-.145,.003,.003,.002,PALE,sides=8,rings=5)
    for y in (.023,.108):
        box(g,0.,y,-.142,.345,.004,.004,VERMILION)
    # A burned triskelion and the snapped rim of the fire crest.
    for j in range(18):
        a=2*pi*j/18
        orb(g,.032*cos(a),.068+.032*sin(a),-.143,.006,.006,.002,GOLD,sides=8,rings=5)
    for j in range(3):
        a=2*pi*j/3
        orb(g,.015*cos(a),.068+.015*sin(a),-.143,.011,.006,.002,PALE,a+.79,sides=10,rings=6)
    figure(g)
    return g


def lid():
    g=Mesh()
    # The axis is on the rear edge. Domed cover to clear the topknot.
    for j in range(28):
        a,b=j*pi/28,(j+1)*pi/28
        for x,w,r,c in [(0.,.197,.139,RED),(-.165,.012,.142,BRASS),(.165,.012,.142,BRASS)]:
            def p(t,s):
                return x+s*w,r*sin(t),r*cos(t)-.139
            plane(g,[p(a,-1),p(a,1),p(b,1),p(b,-1)],c)
        for s in (-1,1):
            x=s*.197
            plane(g,[(x,0.,-.139),(x,.139*sin(b),.139*cos(b)-.139),(x,.139*sin(a),.139*cos(a)-.139)],LACQUER)
    box(g,0.,.005,-.278,.396,.01,.005,GOLD)
    # Projecting gilt handle on the near edge of the cover.
    rod(g,(-.119,.013,-.328),(.007,.013,-.328),.008,PALE)
    for x in (-.116,.004):
        rod(g,(x,.013,-.278),(x,.013,-.328),.005,BRASS)
    return g

SLIDE=range(29,74)
LIFT=range(129,161)
LAST=319
BASE=1.0004
BIN=1.510
HINGE=BIN+.123
HANDLE=.008
SCREEN=7.78
LEFT=14.178
PLAYER=(14.348,7.418)
OPEN=(14.055,8.314)


def panel_x(f):
    return LEFT+.515*smooth(f,29.,73.)


def tilt(f):
    return 1.806*smooth(f,129.,185.)


def pull(f):
    a=tilt(f)
    return np.array([8.889-.328*cos(a)+.013*sin(a),HINGE+.328*sin(a)+.013*cos(a),14.194])


@lru_cache(None)
def rig():
    # In the native body, +X is forward and +Z is to her left.
    scale=np.array(table("native_chara/roster.json")["trav_shizue"]["proportions"])*.01125
    parts=motion("native_chara/town")
    return parts,{p["name"]:p for p in parts},scale


def stance(f):
    if f<100:
        u=smooth(f,1.,28.)-smooth(f,73.,99.)
        turn=smooth(f,29.,73.)
        return .346*u,(.437-.779*turn)*u,.107*u,.354-.648*turn
    if f<213:
        u=smooth(f,102.,128.)
        lift=smooth(f,129.,165.)
        return (.541-.179*lift)*u,.024*u,.17*u,-.291*u
    if f<268:
        u=smooth(f,213.,243.)
        return .362-.242*u,.024+.254*u,.17-.164*u,-.291+.571*u
    u=smooth(f,268.,306.)
    return .362-.248*u,.024,.17+.067*u,-.291+.177*u


def mix(start,end,u):
    return np.array(start)+(np.array(end)-start)*u


def place(f,side,delta):
    # World space offsets from her own root, converted before solving.
    s=1 if side=="F" else -1
    base=np.array([.043,.675,s*.182])
    wrist=base
    curl=.095
    rotation=-1.46
    if s>0:
        wrist[0]+=.096*stance(f)[0]
    elif f<100:
        v=smooth(f,3.,25.)-smooth(f,75.,99.)
        u=smooth(f,0.,29.)-smooth(f,73.,99.)
        p=[SCREEN-.042-PLAYER[1]-.105-delta,.844,PLAYER[0]-panel_x(f)-.055]
        wrist=mix(base,p,u)
        curl=.095*(1.-v)
        rotation+=1.46*v
    elif f<213:
        u=smooth(f,100.,129.)-smooth(f,160.,197.)
        v=smooth(f,101.,124.)-smooth(f,166.,198.)
        # Release before the lid coasts through the balance point.
        p=pull(min(f,160))-np.array([OPEN[1]+.080,BASE+.028+delta,OPEN[0]])
        p[2]=-p[2]
        wrist=mix(base,p,u)
        wrist[1]-=.028*u*sin(pi*u)
        curl=.095*(1.-v)
        rotation+=1.46*v
    elif f<268:
        u=smooth(f,214.,243.)
        wrist=mix(base,[.354,.924,-.084],u)
        rotation+=1.48*u
    else:
        u=smooth(f,268.,301.)
        wrist=mix(base,[.139,.902,-.071],u)
        rotation+=2.423*u
    rot=orientation([cos(rotation),sin(rotation),0.],[0.,0.,1.])
    return wrist,rot,curl


def pose(f,delta=0.,errors=None):
    parts,named,scale=rig()
    pitch,yaw,nod,turn=stance(f)
    frames={};targets={}
    for b in parts:
        k=dict(b["keys"][2186])
        n=b["name"]
        parent=frames.get(b["parent"],np.eye(4))
        if n in ("spine","head"):
            rot=matrix(Z,-(pitch if n=="spine" else nod))@matrix(Y,-(yaw if n=="spine" else turn))
            k["q"]=quaternion((local_matrix(k)@parent)[:3,:3]@rot@parent[:3,:3].T)
        if n.startswith("upper"):
            s=1 if n[-1]=="F" else -1
            wrist=place(f,n[-1],delta)[0]/scale
            reach(b,named,(local_matrix(k)@parent)[3,:3],wrist,targets,np.array([-.64,-1.,s*.463]))
        if n in targets:
            k["q"]=quaternion((targets[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            side=n[-1] if n.startswith("hand") else n[-2]
            wrist,rot,curl=place(f,side,delta)
            if n.startswith(FINGERS):
                if 213<=f<268 and side=="N" and not n.startswith(("thumb","index")):
                    curl+=.545*smooth(f,221.,245.)
                rot=matrix(X,(1 if side=="F" else -1)*curl*int(n[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@parent[:3,:3].T)
        frames[b["id"]]=local_matrix(k)@parent
        if n.startswith("hand") and errors is not None:
            errors.append((np.linalg.norm(frames[b["id"]][3,:3]*scale-wrist),f,n))
        yield k


@lru_cache(None)
def hand_vertices():
    body=mesh("native_human/trav_shizue")[0]
    n=[i for i,b in enumerate(body.bones) if b=="handN" or b.startswith(FINGERS) and b[-2]=="N"]
    weights=body.weights()
    use=weights[:,n].sum(axis=1)>.8
    return body.points[use],weights[use],body.bones


def movement(offsets=(.004,.0008)):
    parts=rig()[0]
    rows=[[] for p in parts]
    errors=[]
    for f in range(LAST+1):
        for row,k in zip(rows,pose(f,offsets[int(f>=100)],errors),strict=True):
            if row and np.dot(row[-1]["q"],k["q"])<0:k["q"]=-np.array(k["q"])
            row.append(k)
    return motion_bytes(parts,rows),errors


def publish(folder):
    folder.mkdir(exist_ok=True,parents=True)
    for name,model in (("travel",chest()),("arch",lid()),("sliding",screen()),("lintel",frame())):
        tag="ozaki_"+name
        data,lo,hi=smdl(precise(model),["ink"])
        (folder/(tag+".mdl")).write_bytes(data)
        (folder/(tag+".pm")).write_text(pm(tag,lo,hi,[("ink",.72,TEX["ink"])]),encoding="utf8")
    data,errors=movement()
    print("Wrist error",max(errors))
    (folder/BANK).write_bytes(data)


if __name__=="__main__":
    publish(Path(sys.argv[1]))
