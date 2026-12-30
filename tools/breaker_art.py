"""Control the Crane junk's first rudder, breaking wave and leaking plank."""
from math import sin,cos,pi
from random import Random
import numpy as np

from borders.mesh import Mesh
from court_frames import PROJECT, save
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box, precise
from quarry_motion import blend
from squall_models import panel
from ushimo_motion import hands

WATER=(23,70,89)
FOAM=(211,235,235)
SEA=(68,145,154)
GOLD=(209,163,71)
TEAK=(128,68,33)
TAR=(41,35,31)
BONE=(223,190,131)


def tone(a,b,t):
    return tuple(round(x+(y-x)*min(1.,max(0.,t)))for x,y in zip(a,b))


def wave():
    g=Mesh()
    r=Random(221)
    # South of the ship the lip curls north as the front rises.
    def p(u,t):
        y=-.114+t*8.95
        z=2.82*(1.-t)**5+1.576*t**7
        y+=t*(.573*sin(u*1.12)+.412*sin(u*1.795)+.188*cos(u*5.27))
        z+=.279*sin(u*.744+t*6.556)+.137*cos(u*7.42-t*3.69)
        return (u,y,z)
    for j in range(132):
        u=(j-66)*.144
        for k in range(20):
            t=k/20.
            c=tone(WATER,SEA,.176+.535*t+.104*sin(u*4.927+t*3.9)+r.uniform(-.065,.065))
            if k>=17:c=tone(c,FOAM,.4*(k-17)+.13*sin(u*4.531))
            panel(g,[p(u,t),p(u+.144,t),p(u+.144,t+.05),p(u,t+.05)],c)
        # Fine streaks of foam are dragged up the flank of the breaker.
        for i in range(10):
            t=r.uniform(.031,.987)
            x,y,z=p(u,t)
            a,b,c=p(u+.047,min(1.,t+r.uniform(.022,.161)))
            if r.random()<t:
                panel(g,[(x,y,z+.014),(x+.026,y,z+.019),(a+.016,b,c+.026),(a,b,c+.031)],
                      tone(SEA,FOAM,r.uniform(.15,.86)))
        for i in range(6):
            a,b,c=p(u+r.uniform(-.082,.082),r.uniform(.936,1.))
            d=r.uniform(.062,.496)
            line(g,(a,b,c),(a+.135,b+d,c+d*.86),r.uniform(.042,.126),tone(SEA,FOAM,r.uniform(.55,1.)))
    return g


def tiller():
    g=Mesh()
    # The rudder has its own pivot, fastened to the planks.
    box(g,0.,.031,.342,.242,.062,.257,TEAK)
    line(g,(0.,.056,.342),(0.,.831,.342),.074,TAR)
    for h in (.063,.147,.743,.819):line(g,(0.,h,.342),(0.,h+.028,.342),.081,GOLD)
    for d in (-1,1):
        line(g,(.102*d,.052,.342),(0.,.25,.342),.026,TEAK)
        for s in (-1,1):box(g,.089*d,.069,.342+s*.094,.021,.021,.021,GOLD)
    line(g,(0.,.829,.481),(0.,.829,-.449),.031,TEAK)
    for a in (-.442,.237,.449):line(g,(0.,.829,a),(0.,.829,a+.029),.037,GOLD)
    for i in range(41):
        z=-.401+i*.0149
        line(g,(0.,.829,z),(0.,.829,z+.009),.0335,BONE if i%4 else TAR)
    return g


def seam():
    g=Mesh()
    r=Random(421)
    path=[(-.817+.084*i,.004,.019*sin(i*.703)+r.uniform(-.006,.006))for i in range(21)]
    for i,(x,y,z) in enumerate(path[:-1]):
        u,v,w=path[i+1]
        c=.06*sin((i+.5)*pi/20.)
        for d in (-1.,1.):
            panel(g,[(x,y,z),(u,v,w),(u,v,w+c*d),(x,y,z+c*d)],TAR)
            lift=r.uniform(.005,.044)
            panel(g,[(x,y+lift,z+.56*c*d),(u,y+lift,w+.56*c*d),
                     (u+.022,v,w+.121*d),(x-.003,y,z+.121*d)],(188,141,97))
        if i in (4,11,17):line(g,(x,y+.009,z),(x+.092,y+.094,z-.223),.007,TEAK)
    return g


def spurt():
    g=Mesh()
    r=Random(214)
    for i in range(47):
        x=r.uniform(-.608,.608)
        y=r.uniform(.15,.66)*(1.15-abs(x))
        h=r.uniform(-.24,.24)
        d=r.uniform(-.14,.14)
        for j in range(6):
            def p(t):return (x+t*d,y*(1.-(2.*t-1.)**2),h*t)
            line(g,p(j/6.),p((j+1)/6.),.004+.012*(1.-j/6.),tone(SEA,FOAM,.17+j*.151))
        for j in range(4):
            a=x+r.uniform(-.18,.18)
            b=y*r.uniform(.39,1.221)
            c=h+r.uniform(-.104,.104)
            line(g,(a,b,c),(a+.007,b+.017,c),.008,FOAM)
    return g


def rain():
    g=Mesh()
    r=Random(3322)
    for i in range(252):
        x=r.uniform(-4.5,4.5)
        z=r.uniform(-3.,1.7)
        y=r.uniform(0.,5.)
        line(g,(x,y,z),(x+.066,y+.155,z-.027),.0022,tone(WATER,FOAM,r.uniform(.35,.86)))
    return g


def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    # Double hands on a horizontal tiller. The master releases one, then the
    # other, as the helmsman takes up the strain. A final look at the seam.
    for i in range(310):
        t=i%155
        master=i>=155
        turn=smooth(t,43,78)
        heave=smooth(t,78,110)
        brace=smooth(t,110,142)
        leaned=turn if master else smooth(t,0,42)
        world,active={},{}
        for j,b in enumerate(parts):
            name=b["name"]
            key=blend(b["keys"][2186],b["keys"][2186],0.)
            parent=world.get(b["parent"],np.eye(4))
            angle={"spine":-.087-.111*leaned-.091*heave+.039*brace,
                   "head":-.157+.49*heave-.702*brace}.get(name)
            if angle:
                v=(local_matrix(key)@parent)[:3,:3]
                v=v@matrix(np.array([0.,0.,1.]),angle)@np.linalg.inv(parent[:3,:3])
                if name=="head":
                    v=v@parent[:3,:3]@matrix(np.array([0.,1.,0.]),(-1. if master else 1.)*.74*turn)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(v/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1. if name[-1]=="F"else -1.
                joint=(local_matrix(key)@parent)[3,:3]
                grip=np.array([25.,72.9,side*6.])
                free=np.array([11.,66.+17.*heave,side*(17.+7.*heave)])
                u=1.-smooth(t,42+8*side,72+6*side)if master else smooth(t,3+5*side,38+5*side)
                hands(b,named,joint,free*(1.-u)+grip*u,active)
            if name in active:key["q"]=quaternion((active[name]@np.linalg.inv(parent))[:3,:3])
            if rows[j]and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[j].append(key)
    return motion_bytes(parts,rows)


FORMS={"tiller":tiller,"wave":wave,"seam":seam,"spurt":spurt,"rain":rain}


def build(root):
    for name,make in FORMS.items():
        save(root,"swell_"+name,precise(make()))
    write(root/"swell_helm.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
