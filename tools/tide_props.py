"""Ritual basin, wind-tossed prayers, tide-marked pile and the rider's letter."""
from math import cos, sin, pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save, GOLD, BRONZE, RED
from stacks_props import IVORY, BLACK, CEDAR, WALNUT, INK, INDIGO, JADE, line, box
from drop_soup_motion import local_matrix, matrix, quaternion
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands

ROPE=(206,158,88)
STONE=(104,106,117)
RIM=(155,155,158)
WHITE=(248,241,209)


def hoop(m,x,y,z,r,w,c,stretch=1.):
    def at(i):return (x+r*cos(i*pi/13),y,z+stretch*r*sin(i*pi/13))
    for i in range(26):line(m,at(i),at(i+1),w,c)


def basin():
    m=Mesh()
    for x,z,y,h,c in [(.48,.29,0,.09,STONE),(.42,.25,.09,.14,RIM),(.35,.19,.14,.31,STONE),
                      (.46,.25,.31,.4,RIM),(.51,.28,.4,.542,STONE)]:
        box(m,-x,x,y,h,-z,z,c)
    for z in (-.247,.247):box(m,-.516,.516,.54,.6,z-.033,z+.033,RIM)
    for x in (-.48,.48):box(m,x-.035,x+.035,.54,.6,-.22,.22,RIM)
    box(m,-.451,.451,.541,.56,-.22,.22,(72,170,191))
    for i in range(3):
        x=-.19+.19*i
        for j in range(5):line(m,(x-.046,.562,-.12+.027*j),(x+.031,.562,-.12+.027*j),.004,(118,211,217))
    # Bamboo dipper on the left lip.
    line(m,(-.45,.62,-.32),(-.36,.62,.146),.019,ROPE)
    m.tube("ink",(-.36,.598,.142),(-.36,.702,.142),.069,16,col=ROPE)
    m.tube("ink",(-.36,.699,.142),(-.36,.708,.142),.052,16,col=BLACK)
    return m


def cord():
    m=Mesh()
    for i in range(63):
        def at(u):return (-1.34+2.68*u, .4*(u-.5)**2,-.02*cos(9*u))
        a=at(i/63)
        line(m,a,at((i+1)/63),.024,ROPE if i%2 else BRONZE)
    for x in (-1.32,1.32):
        line(m,(x,.104,-.085),(x,.104,.176),.045,GOLD)
    return m


def prayer():
    m=Mesh()
    box(m,-.072,.072,-.424,0,-.006,.006,WHITE)
    for y in (-.376,-.351):
        box(m,-.069,.069,y,y+.009,-.008,.008,RED)
    for i in range(4):
        y=-.248+.051*i
        box(m,-.027,.025,y,y+.019,-.008,.008,INK)
        box(m,-.009,.009,y-.008,y+.031,-.009,.009,INK)
    box(m,-.026,.026,-.044,.032,-.019,.019,RED)
    return m


def pile():
    m=Mesh()
    m.tube("ink",(0.,-.86,0.),(0.,.095,0.),.107,11,col=WALNUT)
    m.tube("ink",(0.,-.86,0.),(0.,-.45,0.),.112,11,col=(64,53,52))
    for i in range(5):hoop(m,0.,-.112+i*.032,0.,.111,.016,ROPE)
    return m


def chest(lid):
    m=Mesh()
    if not lid:
        box(m,-.24,.24,0,.043,-.156,.156,WALNUT)
        for z in (-.146,.146):
            box(m,-.24,.24,.036,.242,z-.013,z+.013,CEDAR)
            for y in (.025,.188):box(m,-.243,.243,y,y+.045,z-.02,z+.02,BLACK)
        for x in (-.227,.227):box(m,x-.014,x+.014,.035,.236,-.148,.148,CEDAR)
        box(m,-.044,.044,.135,.214,-.173,-.164,GOLD)
        box(m,-.012,.012,.162,.196,-.177,-.172,BLACK)
    else:
        box(m,-.246,.246,0.,.053,-.338,0.,CEDAR)
        for x in (-.181,.181):
            box(m,x-.023,x+.023,-.004,.058,-.339,0.,BLACK)
            line(m,(x,.056,-.288),(x,.065,-.288),.014,GOLD)
    return m


def rope():
    m=Mesh()
    for x in (-.145,.145):
        line(m,(x,.306,-.179),(x,.306,.206),.018,ROPE)
        line(m,(x,.306,-.179),(x,0.,-.177),.018,ROPE)
        line(m,(x,0.,-.177),(x,0.,.19),.017,ROPE)
        line(m,(x,.306,.206),(0.,.481,.32),.017,ROPE)
    return m


def scale():
    m=Mesh()
    for i in range(6):
        m.tube("ink",(0.,.005*i,.015*i),(0.,.005*i+.006,.015*i),.119-i*.012,9,
               col=[GOLD,INDIGO,JADE,(77,193,171),JADE,INDIGO][i],squash=.86)
    return m


def letter():
    m=Mesh()
    box(m,-.201,.201,-.019,.019,-.119,.119,WHITE)
    box(m,-.215,.215,-.023,-.016,-.127,.127,INDIGO)
    box(m,-.014,.014,-.023,.026,-.123,.123,RED)
    box(m,-.203,.203,-.025,.025,-.011,.011,RED)
    m.tube("ink",(0,.024,0),(0,.045,0),.047,12,col=(171,32,28))
    m.tube("ink",(0,.044,0),(0,.047,0),.031,5,col=GOLD)
    return m


def point(parts):
    names={b["name"]:b for b in parts}
    assert sum(not n.startswith("skirt") for n in names)==50
    rows=[[] for b in parts]
    for i in range(41):
        world,targets={},{}
        f=.5-.5*cos(i*pi/40.)
        for b,out in zip(parts,rows):
            base=b["keys"][2186]
            name=b["name"]
            key=blend(base,base,0.)
            parent=world.get(b["parent"],np.eye(4))
            if name in ("spine","neck"):
                tilt=-.31*f if name=="spine" else -.21-.24*f
                basis=local_matrix(key)@parent
                basis[:3,:3]=basis[:3,:3]@matrix(np.array([0.,0.,1.]),tilt)
                key["q"]=quaternion((basis@np.linalg.inv(parent))[:3,:3])
            if name.startswith("upper"):
                at=(local_matrix(key)@parent)[3,:3]
                aim=[21.+54.*f,68.-18.*f,12.] if name=="upperF" else [11.,65.,-17.]
                hands(b,names,at,np.array(aim),targets)
            if name in targets:
                key["q"]=quaternion((targets[name]@np.linalg.inv(parent))[:3,:3])
            if out and out[-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            out.append(key)
    return rows


def build():
    root=PROJECT/"resource/native_environment"
    tether=Mesh()
    line(tether,(0.,0.,0.),(0.,0.,1.),.014,ROPE)
    save(root,"tide_tether",tether)
    ripple=Mesh()
    hoop(ripple,0.,0.,0.,.158,.009,(219,254,250),.79)
    mist=Mesh()
    for i in range(6):
        x,z=cos(i*pi/3)*.078,sin(i*pi/3)*.038
        mist.tube("ink",(x,0.,z),(x,.004+i*.001,z),.096,17,col=(92-7*i,52-6*i,91+4*i),squash=.6)
    for name,m in {"basin":basin(),"ripple":ripple,"mist":mist,"cord":cord(),"prayer":prayer(),
                   "pile":pile(),"rope":rope(),"box":chest(False),"lid":chest(True),
                   "scale":scale(),"letter":letter()}.items():
        save(root,"tide_"+name,m)
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    write(root/"tide_point.mot",motion_bytes(parts,point(parts)))


if __name__=="__main__":build()
