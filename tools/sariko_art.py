"""Cedar tablets, the little black inro, worn cord and unfolded note."""
from math import cos, sin, pi

import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box, plane, precise
from quarry_motion import blend
from ushimo_motion import hands

INK=(33,31,34)
WHITE=(245,240,218)
BRASS=(190,136,52)
RUST=(147,54,38)
GREY=(140,139,134)
WOOD=(171,104,58)
SOIL=(114,76,47)
BAND=(54,68,88)
SAND=(165,133,89)
BRIM=(179,147,85)


def stroke(g,pts,color,r):
    for a,b in zip(pts,pts[1:]):
        line(g,a,b,r,color)


def inro(lid=False):
    g=Mesh()
    # Origin on the upper rim so the lid lifts along the cord.
    a,b=(0,.021) if lid else(-.092,0.)
    box(g,0,(a+b)*.5,0,.118,b-a,.045,INK)
    for d in (-1,1):
        g.tube("ink",(.059*d,a,0.),(.059*d,b,0.),.0225,14,INK)
        g.tube("ink",(.079*d,a,0.),(.079*d,b,0.),.008,10,BRASS)
    for y in ([.003,.018] if lid else[-.002,-.089,-.064]):
        box(g,0,y,0,.129,.002,.046,BRASS)
    if lid:
        return g
    def p(x,y):
        return x,y,-.0235
    # Single folded white crane in the lacquer. The narrow red cap is inlaid.
    plane(g,[p(-.043,-.009),p(-.019,-.048),p(.011,-.038)],WHITE)
    plane(g,[p(-.029,-.043),p(.024,-.016),p(.003,-.044)],(208,213,217))
    plane(g,[p(-.052,-.033),p(-.011,-.055),p(.022,-.039)],WHITE)
    stroke(g,[p(.009,-.046),p(.024,-.036),p(.029,-.018),p(.035,-.015)],WHITE,.004)
    stroke(g,[p(.034,-.014),p(.038,-.014)],RUST,.004)
    stroke(g,[p(.036,-.017),p(.051,-.025)],BRASS,.002)
    grey=[(.079,.02,0.),(.090,.052,.012),(.068,.070,.018),(.021,.057,.028),
          (-.050,.080,.018),(-.085,.047,.0),(-.079,.012,0.)]
    stroke(g,grey,GREY,.0038)
    for d in (-1,1):
        stroke(g,[(d*.041,-.089,0.),(d*.031,-.104,-.003),(0.,-.12,0.)],GREY,.003)
    g.tube("ink",(0.,-.118,0.),(0.,-.130,0.),.009,12,RUST)
    for i in range(7):
        line(g,(0.,-.130,0.),(.004*(i-3),-.159,.003),.002,GREY)
    return g


def leaf(half):
    g=Mesh()
    x=.057*half
    box(g,x,0.,0.,.114,.003,.149,WHITE)
    box(g,x,.002,.000,.111,.001,.001,(195,167,135))
    for j in range(6):
        a=x+.041-.016*j
        for i in range(4+(j*5%8)):
            z=.063-.0112*i
            dx=.0028*sin(i*4.7+j*2.)
            stroke(g,[(a+dx,.0024,z),(a-dx,.0024,z-.004),(a+.002,.0024,z-.007)],INK,.0012)
            if not (i+j)%2:
                line(g,(a-.003,.0025,z-.001),(a+.004,.0025,z-.003),.001,INK)
    if half<0:
        box(g,-.099,.002,-.046,.019,.002,.023,RUST)
        box(g,-.096,.004,-.044,.009,.001,.008,WHITE)
    return g


def mat():
    g=Mesh()
    box(g,0.,0.,0.,.74,.037,.56,SAND)
    for i in range(23):
        box(g,0.,.019,-.25+i*.0225,.713,.003,.006,(147,115,77))
    for d in (-1,1):
        box(g,.355*d,.019,0.,.026,.004,.56,BAND)
    return g


def taper(g,y0,y1,rx0,rz0,rx1,rz1,c,dx=0.,dz=0.):
    for i in range(30):
        def p(k,y,rx,rz):
            a=k*pi/15
            return dx+rx*sin(a),y,dz+rz*cos(a)
        plane(g,[p(i,y0,rx0,rz0),p(i+1,y0,rx0,rz0),p(i+1,y1,rx1,rz1),p(i,y1,rx1,rz1)],c)


def tablet(word):
    g=Mesh()
    gnd=.130 if word=="MORISHU" else .079
    base=.42 if word=="MORISHU" else .31
    taper(g,-.032,.033,base+.12,.64,base+.04,.57,SOIL)
    taper(g,.033,gnd,base+.04,.57,base*.7,.40,(139,94,57))
    taper(g,gnd,gnd+.034,base*.7,.4,0.,0.,(143,98,55))
    for j in range(15):
        a=j*2*pi/15
        x,z=(base*.73+.014*(j%3))*cos(a),(.41+.024*(j%3))*sin(a)
        taper(g,.025,gnd-.022,.038+.01*(j%3),.037,.023,.022,(87+j%3*7,68+j%2*7,46),x,z)
    box(g,0.,.36,.13,.216,.68,.061,WOOD)
    box(g,0.,.710,.13,.225,.02,.069,(194,138,82))
    for j in range(4):
        x=(1 if j%2 else-1)*(.084+.008*(j//2))
        line(g,(x,.125,.099),(x+.007,.66,.099),.0017,(120,72,37))
    strokes={"U":["04004044"],"K":["0400","440240"],"A":["002440","1141"],"T":["0444","2420"],
             "M":["0004224440"],"O":["0004444000"],"R":["0004444202","2240"],
             "I":["0444","2420","0040"],"S":["440402424000"],"H":["0004","4044","0242"]}
    for j,ch in enumerate(word):
        y=.627-.063*j
        for seq in strokes[ch]:
            pts=[((int(x)-2)*.011,y+(int(h)-2)*.011,.096)for x,h in zip(seq[::2],seq[1::2])]
            stroke(g,pts,(62,35,24),.0043)
    return g


def swept():
    g=Mesh()
    taper(g,-.032,.019,.58,.71,.53,.61,(145,115,76))
    taper(g,.019,.022,.53,.61,0.,0.,(167,135,93))
    for j in range(9):
        x=-.408+.099*j
        stroke(g,[(x+.01*i,.023,-.29+i*.115) for i in range(6)],(151,120,82),.004)
    line(g,(.45,.025,-.165),(.56,.63,.31),.013,WOOD)
    for j in range(-8,9):
        line(g,(.466,.105,-.091),(.426+j*.014,.04,-.33),.009,BRIM)
    return g


def candle():
    g=Mesh()
    for a,b,r,c in ((0,.04,.098,INK),(.04,.223,.023,INK),(.223,.24,.065,BRASS),
                    (.24,.346,.027,WHITE),(.346,.36,.003,INK),(.361,.383,.011,(245,152,38))):
        g.tube("ink",(0.,a,0.),(0.,b,0.),r,14,c)
    taper(g,.383,.417,.011,.011,.0003,.0003,(254,218,108))
    return g


def straw():
    g=Mesh()
    taper(g,-.012,.153,.292,.292,.071,.071,BRIM)
    taper(g,.153,.188,.071,.071,.012,.012,WOOD)
    g.tube("ink",(0.,.134,0.),(0.,.193,0.),.026,18,BRIM)
    for j in range(30):
        h=2*pi*j/30
        line(g,(.071*sin(h),.155,.071*cos(h)),(.292*sin(h),-.011,.292*cos(h)),.0026,(135,103,62))
    for j in range(4):
        a=.063-.009*j
        y=.159+.005*j
        g.tube("ink",(0.,y,0.),(0.,y+.002,0.),a,18,(124,90,51))
    return g



def seedlings():
    g=Mesh()
    for j in range(8):
        h=pi*j/4
        line(g,(.004*cos(h),-.082,.004*sin(h)),(.007*cos(h),.054,.007*sin(h)),
             .0034,(151,166,54))
        stroke(g,[(.007*cos(h),.054,.007*sin(h)),(.016*cos(h),.106,.017*sin(h)),
                  (.054*cos(h),.126+.017*(j%3),.041*sin(h))],(119,168,61),.0044)
    return g


def movements():
    """Offer with both hands, open the case, read and bow, plant and rise."""
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for i in range(304):
        if i<70:
            reach=smooth(i,0,62)
            gap=5.+2.*reach
            lean=.048+.096*reach
            head=.058+.104*reach
            far,near=(19.+21.*reach,61.+16.*reach),None
        elif i<140:
            open_case=smooth(i,70,102)-smooth(i,109,138)
            gap=6.
            lean=.127
            head=.139+.121*open_case
            far=(28.,75.+11.*open_case)
            near=(29.,73.-6.*open_case)
        elif i<190:
            read=smooth(i,140,178)
            gap=5.+6.*read
            head=.109+.133*read
            lean=.04+.106*read
            far,near=(23.+9.*read,77.+5.*read),None
        elif i<245:
            deep=smooth(i,190,213)-smooth(i,220,244)
            lean=.057+.688*deep
            head=.039+.222*deep
            gap=14.
            far,near=(7.+20.*deep,53.-12.*deep),None
        else:
            plant=smooth(i,245,276)-smooth(i,278,303)
            lean=.55+1.19*plant
            head=.315-.163*plant
            gap=9.
            far,near=(43.+2.*plant,40.-40.*plant),(26.+5.*plant,49.-7.*plant)
        world={};goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            a={"spine":-lean,"head":-head}.get(name,0.)
            if a:
                rot=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),a)@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(rot/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1 if name[-1]=="F" else -1
                x,y=(near or far) if side==-1 else far
                hands(b,named,(local_matrix(key)@p)[3,:3],np.array([x,y,gap*side]),goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            rows[j].append(key)
            world[b["id"]]=local_matrix(key)@p
    return motion_bytes(parts,rows)


ART={"grave":lambda:tablet("MORISHU"),"name":lambda:tablet("KAKITA"),"ground":swept,
     "hat":straw,"seed":seedlings,"mat":mat,"inro":inro,"cap":lambda:inro(True),"light":candle,
     "first":lambda:leaf(-1),"last":lambda:leaf(1)}


def build(root):
    for name,source in ART.items():
        save(root,"cedar_"+name,precise(source()))
    write(root/"cedar_read.mot",movements())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
