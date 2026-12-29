"""Miyako's doors, their tiny scenes and the white bird at the open sill."""
from math import sin, cos, pi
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


GOLD=(247,175,48)
CREAM=(255,240,172)
PEARL=(253,254,240)
WOOD=(102,40,17)
LIGHT=(219,231,251)
SKY=(44,119,160)
NIGHT=(31,38,69)


def oval(g,x,y,z,w,h,d,c,n=9):
    # Shape each ring independently, including the throat of the bird.
    vs=[]
    for i in range(7):
        a=.001+(pi-.002)*i/6
        for j in range(n):
            b=2*pi*j/n
            vs.append((x+w*cos(b)*sin(a),y+h*cos(a),z+d*sin(b)*sin(a)))
    tris=[]
    for i in range(6):
        for j in range(n):
            p=i*n+j
            q=i*n+(j+1)%n
            tris.extend([(p,q,p+n),(p+n,q,q+n)])
    g.tris("ink",vs,tris,[(.5,.5)]*len(vs),c)


def arch():
    g=Mesh()
    box(g,0,.535,.177,.979,1.045,.036,NIGHT)
    for i in range(13):
        box(g,0,.069+.079*i,.155,.967,.081,.025,(64-3*i,122-6*i,149-5*i))
    # Two stars and a crescent visible behind the sleeping child.
    oval(g,-.219,.822,.126,.132,.132,.013,CREAM,24)
    oval(g,-.170,.854,.117,.114,.115,.013,(27,56,95),24)
    for i in range(6):
        x,z=.113+.31*((i*7%11)/11),.655+.32*((i*3%7)/7)
        line(g,(x-.014,z,.121),(x+.014,z,.121),.003,CREAM)
        line(g,(x,z-.016,.121),(x,z+.016,.121),.003,CREAM)
    for s in (-1,1):
        box(g,.51*s,.55,0,.074,1.12,.36,WOOD)
        box(g,.516*s,.55,-.189,.061,1.139,.031,GOLD)
        line(g,(.49*s,-.04,-.214),(.49*s,1.15,-.214),.014,CREAM)
        for y in (.028,.134,.615,1.015,1.085):
            box(g,.508*s,y,-.188,.092,.023,.072,CREAM)
        # Knotted cords by the lintel.
        line(g,(.57*s,1.123,-.162),(.57*s,.914,-.162),.008,CREAM)
        oval(g,.57*s,.93,-.162,.027,.034,.027,GOLD)
        for j in (-1,0,1):
            line(g,(.57*s,.905,-.162),(.57*s+.023*j,.815,-.162),.009,GOLD)
    for y in (0,1.08):
        box(g,0,y,0,1.132,.07,.423,GOLD)
        box(g,0,y+.015,-.21,1.145,.039,.026,CREAM)
        box(g,0,y-.016,-.21,1.096,.009,.025,WOOD)
    box(g,0,1.157,0,1.022,.061,.35,WOOD)
    for s in (-1,1):
        for j in range(3):
            line(g,(0,1.234-.012*j,-.196),(.53*s,1.159-.012*j,-.196),.011,(GOLD,CREAM,WOOD)[j])
    return g


def panel():
    g=Mesh()
    box(g,.235,.545,0,.469,1.01,.024,(255,217,117))
    for j in range(5):
        box(g,j*.116+.004,.543,0,.013,1.01,.035,GOLD)
    for j in range(8):
        box(g,.235,.052+j*.141,0,.468,.012,.036,CREAM)
    box(g,.231,.141,0,.448,.132,.041,WOOD)
    for i in range(3):
        x=.092+.14*i
        for side in [-1,1]:
            line(g,(x-.058,.134,.022*side),(x,.185,.022*side),.006,GOLD)
            line(g,(x+.058,.134,.022*side),(x,.185,.022*side),.006,GOLD)
    return g


def quilt(upper):
    g=Mesh()
    color=(151,47,59) if upper else (46,116,139)
    box(g,0,.042,-.016,.927,.086,.306,CREAM)
    box(g,0,.087,-.016,.899,.024,.304,(180,109,67))
    oval(g,-.31,.125,-.04,.143,.057,.105,PEARL)
    # Cover the sleeper to the shoulders.
    def drape(i):
        x=-.194+.033*i
        h=.324+.007*cos(i*.59)-.067*(i/19)**2
        return [(x,.094,-.196),(x,h-.109,-.193),(x,h-.04,-.156),(x,h-.008,-.102),
                (x,h,-.056),(x,h-.017,.073),(x,h-.064,.124),(x,.094,.128)]
    for i in range(19):
        c=CREAM if i in (0,1,16) else color
        a,b=drape(i),drape(i+1)
        for j in range(len(a)-1):
            plane(g,[a[j],b[j],b[j+1],a[j+1]],c)
        if i>2 and i%2:
            line(g,a[1],b[2],.004,GOLD)
        if i==0 or i==18:
            r=a if i==0 else b
            for j in range(1,7):
                plane(g,[r[0],r[j],r[j+1],r[0]],c)
    line(g,(-.194,.106,-.198),(.433,.106,-.198),.005,GOLD)
    return g


def nezumi():
    g=Mesh()
    fur=(124,84,59)
    cheek=(207,156,111)
    oval(g,.09,-.034,0,.16,.064,.076,(123,39,29))
    oval(g,.004,0.,0,.087,.09,.088,fur,14)
    oval(g,-.035,.058,-.002,.078,.057,.071,fur)
    oval(g,-.044,.095,-.008,.061,.044,.058,cheek)
    oval(g,-.051,.132,-.017,.019,.016,.016,NIGHT)
    for s in (-1.,1.):
        oval(g,.061,.034,s*.076,.047,.046,.023,fur,14)
        oval(g,.061,.038,s*.085,.036,.034,.018,(195,128,107),14)
        for i in range(3):
            line(g,(-.058,.091,s*.041),(-.11+i*.039,.101+.016*i,s*.109),.0017,(225,203,154))
        line(g,(-.024,.056,s*.067),(-.006,.047,s*.076),.004,NIGHT)
        line(g,(-.006,.047,s*.076),(.016,.061,s*.071),.004,NIGHT)
    line(g,(.085,.035,-.076),(.078,.038,.072),.008,GOLD)
    return g


def bird():
    g=Mesh()
    oval(g,0,0,0,.076,.071,.145,PEARL,13)
    oval(g,0,.038,.086,.062,.07,.076,PEARL)
    oval(g,0,.096,.142,.053,.053,.054,PEARL,13)
    for s in (-1,1):
        oval(g,s*.046,.106,.16,.007,.008,.007,(24,26,49))
        for i in range(4):
            x=s*(.042+.013*i)
            plane(g,[(0,.02,-.06),(x*.32,0,-.06),(x,.04,-.246+i*.01),
                     (x*.72,.04,-.25+i*.01)],LIGHT if i%2 else PEARL)
    line(g,(0,.09,.167),(0,.083,.22),.012,WOOD)
    return g


def wing(side):
    g=Mesh()
    for i in range(11):
        left=.016+i*.019
        right=left+.024
        edge=.015+.052*sin(.27*i)
        tip=min(.15+.017*i,.291)
        plane(g,[(left*side,.002,edge),(right*side,.002,edge),
                 (tip*side,.013,-.091-i*.009),((tip-.023)*side,.009,-.114-i*.009)],
              PEARL if i%2 else LIGHT)
    line(g,(0,0,.05),(.155*side,0,.064),.022,PEARL)
    line(g,(.155*side,0,.064),(.266*side,.011,-.024),.014,PEARL)
    return g


def cloud():
    g=Mesh()
    for i in range(7):
        a=2*pi*i/7
        oval(g,.17*cos(a),.15*sin(a),.044*cos(3*a),.163,.119,.122,(213,223,245) if i%2 else PEARL)
    oval(g,0,0,0,.197,.182,.14,PEARL)
    return g


def glint():
    g=Mesh()
    for i in (0,1):
        pts=[(.029*cos(i*pi/2+j*pi/2),.072*sin(i*pi/2+j*pi/2),0) for j in range(4)]
        if not i:plane(g,pts,CREAM)
        else:plane(g,[(z,y,x) for x,y,z in pts],GOLD)
    return g


def folds():
    # The field robe hangs straight. Carry the outer layer over the knees while seated.
    g=Mesh()
    levels=[(1.927,-.096,.114),(1.903,-.306,.166),(1.881,-.408,.184),
            (1.802,-.443,.188),(1.632,-.462,.185),(1.391,-.475,.189),(1.246,-.461,.186)]
    def row(i):
        y,z,w=levels[i]
        return [(w*sin(a),y+.009*cos(4*a),z*cos(a)-.011*cos(7*a)) for a in
                (-pi/2+j*pi/20 for j in range(21))]
    for i in range(len(levels)-1):
        a,b=row(i),row(i+1)
        for j in range(20):
            l=round(6*sin(j*2.5))
            c=(101,149,169) if i==5 else (32+l,74+l,120+l)
            plane(g,[a[j],a[j+1],b[j+1],b[j]],c)
            if i==5:
                line(g,a[j],a[j+1],.003,(211,172,101))
    return g


def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for i in range(270):
        # Sit at the sill, offer the choice, laugh and rise.
        lift=smooth(i,12,58)-smooth(i,86,127)
        laugh=smooth(i,72,92)-smooth(i,98,122)
        stand=smooth(i,123,179)
        lean=smooth(i,102,137)-smooth(i,138,168)
        guard=smooth(i,180,243)
        stride=smooth(i,182,209)-smooth(i,212,236)
        world,goals={},{}
        for j,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            if n in ("pelvis","sheathed"):key["p"][1]+=9.*(1.-stand)
            tilt={"spine":-.042*lift+.139*laugh-.214*lean,
                  "head":-.147+.246*laugh+.071*stand}.get(n)
            if n.startswith("thigh"):tilt=1.521*(1.-stand)
            if n.startswith("shin"):tilt=-1.462*(1.-stand)
            if i>=180:
                if n=="thighN":tilt=.16*guard+.164*stride
                if n=="thighF":tilt=-.136*guard
                if n=="shinN":tilt=-.247*stride-.033*guard
                if n=="spine":tilt=-.073*guard
            if tilt:
                mat=(local_matrix(key)@parent)[:3,:3]
                desired=mat@matrix(np.array([0.,0.,1.]),tilt)
                relative=desired@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(relative/np.array(key["s"])[:,None])
            if n in ("upperF","upperN"):
                side=1. if n=="upperF" else -1.
                p=(local_matrix(key)@parent)[3,:3]
                goal=np.array([14.+9.*lift,76.+21.*lift+11.*laugh,side*(9.+18.*lift)])
                rest=np.array([7.,62.,side*16.])
                if i>=180:
                    grip=np.array([19.,73.,-6.]) if n=="upperF" else np.array([2.,69.,-18.])
                    rest=grip*guard+rest*(1.-guard)
                hands(b,named,p,(1.-stand)*goal+stand*rest,goals)
            if n in goals:key["q"]=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[j].append(key)
    return motion_bytes(parts,rows)


NAMES=("arch","panel","blue","red","bird","left","right","cloud","spark","mouse","folds")


def build(root):
    for name,mesh in zip(NAMES,[arch(),panel(),quilt(False),quilt(True),bird(),wing(-1),wing(1),cloud(),glint(),nezumi(),folds()]):
        save(root,"luminous_"+name,precise(mesh))
    write(root/"luminous_sill.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
