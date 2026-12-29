"""A pair of yari, Imuro's staff, and the green glaze Sariko drops."""
from math import cos, sin, pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import line
from payroll_props import precise

TAU = pi*2.
WOOD, CORD, RED = (123,77,46), (66,40,24), (156,51,32)
STEEL, PALE = (123,146,157), (209,226,233)
WHITE, GLAZE, TEA = (236,225,199), (84,146,133), (143,103,51)


def pole(staff=False):
    g=Mesh()
    tip=.882 if staff else .971
    line(g,(0.,0.,-tip),(0.,0.,tip),.022,WOOD)
    for d in (1.,-1.):
        for j in range(5):
            a=d*(tip-.071+.014*j)
            line(g,(0.,0.,a),(0.,0.,a+.009*d),.0235,RED if j==2 else CORD)
    if not staff:
        line(g,(0.,0.,tip),(0.,0.,tip+.088),.025,STEEL)
        point=(0.,0.,tip+.397)
        outline=[(.055,0.),(0.,.023),(-.055,0.),(0.,-.023)]
        for j,(x,y) in enumerate(outline):
            u,v=outline[(j+1)%4]
            a,b=(x,y,tip+.123),(u,v,tip+.123)
            g.tris("ink",[a,b,point],[(0,1,2)],[(0,0),(1,0),(.5,1)],col=(STEEL if j%2 else PALE))
            g.tris("ink",[b,a,(0.,0.,tip+.04)],[(0,1,2)],[(0,0),(1,0),(.5,1)],col=STEEL)
    return g


def porcelain(piece=None):
    g=Mesh()
    rings=[(.031,0.),(.034,.011),(.039,.014),(.054,.035),
           (.059,.062),(.061,.073),(.057,.074),(.051,.055),(.039,.024)]
    colors=(GLAZE,WHITE,GLAZE,GLAZE,WHITE,GLAZE,GLAZE,WHITE)
    def vertex(i,j):
        # Uneven seams meet exactly on the unbroken bowl.
        base=TAU*i/30.
        r,h=rings[j]
        t=base+.094*sin(base*5.+.88*j)
        return (r*cos(t), h, r*sin(t))
    for i in range(30):
        if piece is not None and i//6!=piece:continue
        for j,c in enumerate(colors):
            p=[vertex(k,l) for k,l in [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]]
            g.quad("ink",p,col=(WHITE if j==3 and i%6==0 else c))
            if i%6 in (0,5):
                side=i if i%6==0 else i+1
                if 1<=j<4:
                    g.quad("ink",[vertex(side,r) for r in (j,j+1,8-j,9-j)],col=WHITE)
    if piece is None:
        g.tube("ink",(0.,.019,0.),(0.,.025,0.),.039,20,WHITE)
        g.tube("ink",(0.,.05,0.),(0.,.056,0.),.053,24,TEA)
    return g


def water():
    g=Mesh()
    for i in range(9):
        a=TAU*i/9.
        x=.076*cos(a)*(.66+i*.071)
        z=.058*sin(a)
        g.tube("ink",(x,0.,z),(x,.0038,z),.041+.009*cos(2.36*i),10,TEA)
    return g


FORMS=dict(yari=pole, bo=lambda:pole(True), cup=porcelain, splash=water)
FORMS.update({f"piece{i}":lambda i=i:porcelain(i) for i in range(5)})


def poses():
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from foe_fidgets import motion_bytes
    from motfile import load
    from quarry_motion import blend
    from ushimo_motion import hands
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for i in range(301):
        head=turn=0.
        seated = i>=150
        if i<50:
            # The haft crosses the body. First held upright, then levelled.
            t=smooth(i,0,45)
            lean=.075+.117*t
            wrist=lambda side:(22.+4.*side+(8.+8.*side)*t,
                               72.+side*15.*(1.-t)-6.*t,side*(7.8-2.6*t))
        elif i<95:
            # Across both shoulders. Imuro turns toward his guests.
            t=smooth(i,55,85)
            turn=.284*t
            lean=-.049+.066*t
            wrist=lambda side:(-4.,87.,side*33.)
        elif i<150:
            # A quick bow with a hand on the knee for breath.
            t=smooth(i,95,128)-.39*smooth(i,130,149)
            lean=.063+t*.601
            head=.31*t
            wrist=lambda side:(11.+t*11.,64.-t*(25. if side>0 else 7.),side*17.)
        elif i<221:
            # Lift, offer, hold, lose the grip.
            t=smooth(i,150,181)
            drop=smooth(i,193,214)
            lean=.115+.177*t-.182*drop
            head=.153*t-.13*drop
            turn=-.717*smooth(i,183,194)
            shake=.57*sin(i*1.69)
            wrist=lambda side:(22.+17.*t-6.*drop+shake,33.+10.*t-4.*drop+shake,side*(6.+12.*drop))
        else:
            # Seated conversation. Address the swordsman and then his wife.
            t=smooth(i,221,254)
            sideglance=smooth(i,264,298)
            turn=.292*t-.849*sideglance
            lean=.103+.105*t
            head=.028*t
            wrist=lambda side:(20.+(14.*t if side>0 else 1.),25.+(21.*t if side>0 else 4.),side*16.)
        world={};goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2360 if seated else 2186]
            key=blend(base,base,0.)
            if name in ("spine","head"):
                a=(local_matrix(key)@p)[:3,:3]
                rot=a@matrix(np.array([0.,0.,1.]),-lean if name=="spine"else head)
                if name=="head":rot=rot@matrix(np.array([0.,1.,0.]),turn)
                rot=rot@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(rot/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                loc=(local_matrix(key)@p)[3,:3]
                goal=wrist(1. if name[-1]=="F" else -1.)
                hands(b,named,loc,np.array(goal),goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


def build(root):
    from hoshi_roofs import write
    for key,make in FORMS.items():
        save(root,"village_"+key,precise(make()))
    write(root/"village_mats.mot",poses())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
