"""The cracked fence, healing drink, crate lid and ward at Osano-Wo."""
from math import pi,sin,cos
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box,precise
from quarry_motion import blend
from ushimo_motion import hands
from ram_art import ring,timbers
from shrine_watch import lid

SALT=(211,223,220)
WATER=(65,163,212)
SILK=(225,208,159)
INDIGO=(40,62,102)
RED=(154,47,29)
GOLD=(234,190,70)
WOOD=(116,82,51)
GRAIN=(186,134,90)
BIND=(64,47,36)


def tonic():
    g=Mesh()
    box(g,0.,0.,0.,.274,.013,.185,BIND)
    for i in (-1,1):
        box(g,.129*i,.015,0.,.011,.031,.179,WOOD)
        box(g,0.,.015,.084*i,.271,.031,.011,WOOD)
    for k in (-1.,0.,1.):
        x=.078*k
        line(g,(x,.012,0.),(x,.108,0.),.031,(112,59,30))
        line(g,(x,.078,0.),(x,.144,0.),.017,(105,58,12))
        line(g,(x,.035,0.),(x,.079,0.),.0325,SILK)
        line(g,(x,.108,0.),(x,.131,0.),.022,RED)
        line(g,(x,.131,0.),(x,.139,0.),.024,GOLD)
        for d in (-1.,1.):
            line(g,(x+d*.032,.045,0.),(x+d*.032,.071,0.),.003,RED)
    return g


def shawl():
    g=Mesh()
    for i in range(9):
        d=i/9.
        line(g,(-.026,.004-.054*d,.027-.052*d),(.034,-.011-.028*d,.06-.071*d),.028,(68+i*2,28,31))
    return g


def shield():
    g=Mesh()
    for i in range(-2,3):
        z=.099*i
        x=-.023*i*i
        box(g,x,.025,z,.048,1.044-.024*abs(i),.105,WOOD if i%2 else BIND)
        for h in (.423,-.355):
            box(g,x+.028,h,z,.024,.067,.113,INDIGO)
            line(g,(x+.029,h,z),(x+.047,h,z),.009,GOLD)
        box(g,x+.026,.116,z,.012,.222,.099,RED)
    for i in (-1.,1.):
        box(g,-.054,.014,.072*i,.105,.047,.025,GRAIN)
    box(g,-.104,.014,0.,.034,.032,.173,BIND)
    return g


def bow():
    g=Mesh()
    def arc(k):
        t=k/20.
        return (.183*sin(pi*t)+.039*sin(t*2*pi)-.183,(t-.4)*1.384,0.)
    for i in range(20):line(g,arc(i),arc(i+1),.013,INDIGO if i in (1,3,4,6,7,8,16,19)else SILK)
    line(g,arc(0),arc(20),.0028,SALT)
    line(g,(-.16,.05,0.),(.527,.092,0.),.0088,WOOD)
    line(g,(.502,.09,0.),(.56,.095,0.),.016,SALT)
    return g


def spear():
    g=Mesh()
    line(g,(-.355,0.,0.),(1.124,0.,0.),.016,BIND)
    for i in range(5):
        line(g,(.851+.035*i,0.,0.),(.867+.035*i,0.,0.),.019,GRAIN)
    line(g,(1.103,0.,0.),(1.22,0.,0.),.032,SALT)
    line(g,(1.22,0.,0.),(1.278,0.,0.),.019,INDIGO)
    return g


def ward():
    g=Mesh()
    for i in range(3):
        ring(g,(0.,.375,0.),0,.601+.081*i,.008,(WATER,SALT,GOLD)[i],40)
    for j in range(8):
        a=j*pi/4
        line(g,(0.,.375+.665*cos(a),.665*sin(a)),(0.,.375+.86*cos(a),.86*sin(a)),.018,GOLD)
    for i in range(12):
        a=i*pi/6
        box(g,0.,.375+.571*cos(a),.571*sin(a),.013,.026,.031,WATER)
    return g


def radiance():
    g=Mesh()
    for j in range(18):
        a=2*pi*j/18
        x,z=cos(a),sin(a)
        for d in range(3):
            h=.021+.163*d+.182*(.5+.5*sin(a*7+d))
            line(g,(x*.31,h,z*.31),(x*.31,h+.071,z*.31),.007,(SALT,WATER,GOLD)[d])
    return g


FORMS={"wood":timbers,"bottles":tonic,"wound":shawl,"lid":lid,"shield":shield,"bow":bow,
       "spear":spear,"seal":ward,"heal":radiance}

def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for i in range(60*11):
        shot,step=divmod(i,60)
        t=smooth(step,2,55)
        pulse=sin(pi*t)
        bend,turn=0.,0.
        wrist=lambda s:(8.,61.+.8*pulse,s*14.)
        if shot==0:
            # Jinnai throws an arm across the abbot's path.
            bend=.148*pulse
            turn=.241*t
            wrist=lambda s:(21.,73.+7.*t,16.+18.*t)if s>0 else(9.,55.,-12.)
        if shot==1:
            bend=.24+.211*t
            turn=-.16
            wrist=lambda s:(14.,71.-14.*t,s*26.)
        if shot==2:
            bend=.219*pulse
            wrist=lambda s:(23.+4.*t,67.+5.*t,s*6.5)
        if shot==3:
            turn=-.361*pulse
            wrist=lambda s:(16.+5.*t,67.+11.*t,s*12.)
        if shot==4:
            bend=.121*pulse
            wrist=lambda s:(19.+9.*t,60.+14.*t,9.)if s>0 else (12.,64.,-18.)
        if shot==5:
            bend=.061
            wrist=lambda s:(28.+5.*t,76.,12.)if s>0 else(11.,76.,-13.)
        if shot==6:
            bend=.078
            wrist=lambda s:(32.,74.,9.)if s>0 else(8.,75.,-9.)
        if shot==7:
            bend=-.108*pulse
            wrist=lambda s:(19.+5.*t,72.+25.*t,s*(7.+13.*t))
        if shot==8:
            bend=.131*t
            turn=.194*pulse
            wrist=lambda s:(21.,69.+3.*t,s*7.)
        if shot==9:
            turn=.232*t
            wrist=lambda s:(18.+9.*pulse,67.+6.*pulse,12.-6.*pulse)if s>0 else(9.,62.,-14.)
        if shot==10:
            bend=.137*pulse
            turn=-.168*t
            wrist=lambda s:(14.,66.+7.*pulse,s*12.)
        world,out={},{}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            if name in ("spine","head"):
                r=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),-bend*(.33 if name=="head"else .67))
                if name=="head":r=r@matrix(np.array([0.,1.,0.]),turn)
                key["q"]=quaternion(r@np.linalg.inv(p[:3,:3])/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1. if name[-1]=="F"else -1.
                origin=(local_matrix(key)@p)[3,:3]
                hands(b,named,origin,np.array(wrist(side)),out)
            if name in out:key["q"]=quaternion((out[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


def build(root):
    for tag,fn in FORMS.items():
        save(root,"shrine_relief_"+tag,precise(fn()))
    write(root/"shrine_relief.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
