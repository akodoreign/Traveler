"""Hand and stage props for the performance of The Empress of Nothing."""
from math import sin,cos,pi,sqrt
from random import Random
from borders.mesh import Mesh
from payroll_props import box,plane,precise
from court_frames import save
from fallen_maps_props import line

SILK=(240,222,173)
RUST=(157,69,29)
INK=(48,34,41)
GOLD=(220,158,70)
CUT=(160,21,28)
SCARLET=(117,21,27)


def fan():
    g=Mesh()
    for i in range(14):
        def edge(j,r):
            a=(j-7)*.142
            return sin(a)*r,cos(a)*r,(-1 if j%2 else 1)*.007
        for a,b,c in ((.08,.127,(197,59,34)),(.127,.173,(252,233,190)),
                      (.173,.196,(201,60,31)),(.196,.206,GOLD)):
            plane(g,[edge(i,a),edge(i+1,a),edge(i+1,b),edge(i,b)],c)
        for j in (i,i+1):
            line(g,(0,0,0),edge(j,.204),.0034 if j in (0,14) else .0019,INK)
    line(g,(0,-.035,0),(0,.017,0),.007,INK)
    box(g,0,0,.006,.009,.009,.008,GOLD)
    return g


def wick():
    g=Mesh()
    box(g,0,.02,0,.225,.04,.225,INK)
    box(g,0,.254,0,.178,.408,.178,(248,195,98))
    for s in (-1,1):
        for t in (-1,1):
            box(g,.092*s,.25,.092*t,.017,.47,.017,INK)
        for i in (.106,.121,.397,.411):
            box(g,.089*s,i,0,.008,.01,.184,RUST)
            box(g,0,i,.089*s,.184,.01,.008,RUST)
        box(g,.089*s,.26,0,.012,.07,.024,RUST)
        box(g,0,.26,.089*s,.024,.07,.012,RUST)
    for y,d,c in [(.464,.23,INK),(.055,.207,RUST),(.475,.20,GOLD),(.495,.189,INK)]:
        box(g,0,y,0,d,.024,d,c)
    return g


def blood():
    g=Mesh()
    path=[(-.056,-.017,0),(-.022,-.013,.013),(.018,-.004,.014),(.046,.017,0)]
    for i in range(3):
        line(g,path[i],path[i+1],(.003,.005,.004)[i],CUT)
    line(g,(-.014,-.011,.014),(-.009,-.039,.015),.003,CUT)
    return g


def pool():
    g=Mesh()
    rng=Random(3758)
    for j in range(19):
        r=.117 if not j else rng.uniform(.009,.021)
        x=0 if not j else rng.uniform(-.325,.16)
        z=0 if not j else rng.uniform(-.104,.11)
        for i in range(9):
            a,b=2.*pi*i/9,2.*pi*(i+1)/9
            y=.005+j*.00014
            plane(g,[(x,y,z),(x+r*cos(a),y,z+.47*r*sin(a)),(x+r*cos(b),y,z+.47*r*sin(b))],
                  CUT if j else SCARLET)
    return g


def wing():
    g=Mesh()
    # Nine curled primary vanes, opening progressively from the shoulders.
    for j in range(9):
        shade=(40+(j%3)*7,28+(j%3)*7,51+(j%3)*6)
        w=1.36-.053*j
        def points(t,side):
            return (t*w,.098+.49*sin(2.9*t)+(.44-j*.126)*t-side*.166*sin(pi*t),
                    .024*j+.166*sin(4.5*t+.23*j))
        for i in range(11):
            a,b=i/11,(i+1)/11
            plane(g,[points(a,0),points(b,0),points(b,1),points(a,1)],shade)
            line(g,points(a,0),points(b,0),.0035,(104,66,79))
    return g


def curl():
    g=Mesh()
    # Thin wisps with tapered open tips, rising from the stage.
    for i in range(31):
        def p(n,side):
            t=n/31.
            a=1.9*pi*t
            r=.39*sqrt(t)+side*(.003+.036*sin(pi*t))
            return (r*cos(a),.5*r*sin(a)+t*.81-.31,.13*sin(2*a))
        plane(g,[p(i,-1),p(i+1,-1),p(i+1,1),p(i,1)],(60,58,70))
    return g


def script():
    g=Mesh()
    paper=(234,209,152)
    for x in (-.093,.093):
        box(g,x,0.,0.,.182,.021,.213,INK)
        box(g,x,.015,.003,.178,.014,.211,paper)
        for j in range(5):
            for n in range(7):
                a=x-.057+.029*j
                b=-.065+n*.023
                line(g,(a-.005,.024,b),(a+.004,.024,b+.008),.002,INK)
    for n in range(2):
        z=-.048+.077*n
        box(g,.168,.025,z,.012,.003,.053,RUST)
    return g


ART={"script":script,"fan":fan,"wick":wick,"pool":pool,"scar":blood,"wing":wing,"curl":curl}


def applause():
    import numpy as np
    from court_frames import PROJECT
    from drop_soup_motion import local_matrix,quaternion,smooth
    from foe_fidgets import motion_bytes
    from motfile import load
    from quarry_motion import blend
    from ushimo_motion import hands
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for i in range(91):
        amount=smooth(i,0,24)
        separate=1.+9.5*(.5+.5*cos((i-23.)*pi/16.))
        world={};targets={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            rest=b["keys"][2186]
            k=blend(rest,rest,0.)
            if name.startswith("upper"):
                side=1 if name[-1]=="F" else -1
                shoulder=(local_matrix(k)@p)[3,:3]
                goal=[23.6+.92*side,55.+.55*side,separate*side]
                hands(b,named,shoulder,np.array(goal),targets)
            if name in targets:
                k["q"]=quaternion((targets[name]@np.linalg.inv(p))[:3,:3])
                k=blend(rest,k,amount)
            if rows[j] and rows[j][-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            world[b["id"]]=local_matrix(k)@p
            rows[j].append(k)
    return motion_bytes(parts,rows)


def build(root):
    from hoshi_roofs import write
    write(root/"garden_mirror_clap.mot",applause())
    for name,source in ART.items():
        save(root,"garden_mirror_"+name,precise(source()))
