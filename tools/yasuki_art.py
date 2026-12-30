"""Lacquer cups, knotted straw, a handful of sawdust and Akuja's tray."""
from math import sin, cos, pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import line
from payroll_props import box, precise

TAU = 2.*pi
WOOD = (162,107,62)
CORD = (194,145,81)
RED = (145,33,20)
GOLD = (228,180,92)
INK = (39,26,31)
BONE = (224,217,174)


def cup():
    g = Mesh()
    rim=[(.023,0.),(.026,.009),(.042,.014),(.061,.037),(.064,.049),
         (.061,.052),(.057,.040),(.032,.018),(.001,.018)]
    colors=[INK,GOLD,RED,RED,GOLD,INK,INK,RED]
    for i in range(26):
        for j,c in enumerate(colors):
            verts=[]
            for k,r in ((i,j),(i,j+1),(i+1,j+1),(i+1,j)):
                a=TAU*k/26.
                x,y=rim[r]
                verts.append((x*sin(a),y,x*cos(a)))
            g.quad("ink",verts,col=c)
    g.tube("ink",(0.,0.,0.),(0.,.005,0.),.023,18,INK)
    return g


def ring():
    from random import Random
    rng = Random(181)
    g=Mesh()
    for i in range(96):
        a=TAU*i/96.
        b=a+TAU/96.
        for d,off,color,size in [(.003,0.,WOOD,.021),(.02,-.006,CORD,.009),(.014,.016,GOLD,.009)]:
            x=1.085+off
            line(g,(x*sin(a),d,x*cos(a)),(x*sin(b),d,x*cos(b)),size,color)
        if i%4==0:
            line(g,(1.059*sin(a),.021,1.059*cos(a)),(1.103*sin(a),.021,1.103*cos(a)),.012,INK)
        for j in range(5):
            r=rng.random()**.51*1.04
            t=rng.random()*TAU
            box(g,r*sin(t),.005,r*cos(t),.013+rng.random()*.019,.006,.009+rng.random()*.008,
                rng.choice((WOOD,CORD,GOLD)))
    return g


def tray():
    g=Mesh()
    box(g,0.,0.,0.,.288,.016,.179,INK)
    for d in (-1.,1.):
        box(g,.141*d,.009,0.,.007,.017,.176,RED)
        box(g,0.,.009,.087*d,.288,.017,.007,RED)
    # A matching pair of fragments, one broken somen and the other a brass eye.
    for i in range(11):
        a=-1.2+i*.204
        b=a+.204
        u=(-.047+.069*sin(a),.025+.016*sin(3.*a),-.034+.071*cos(a))
        v=(-.047+.069*sin(b),.025+.016*sin(3.*b),-.034+.071*cos(b))
        line(g,u,v,.013,GOLD if i%3==0 else BONE)
    for i in range(20):
        a=TAU*i/20.
        b=TAU*(i+1)/20.
        line(g,(.068+.039*sin(a),.017,.055*cos(a)),(.068+.039*sin(b),.017,.055*cos(b)),.007,GOLD)
    box(g,.063,.019,-.002,.024,.022,.039,RED)
    return g


FORMS=dict(cup=cup, straw=ring, tray=tray)


def poses():
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from foe_fidgets import motion_bytes
    from motfile import load
    from quarry_motion import blend
    from ushimo_motion import hands
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for i in range(324):
        head=turn=0.
        if i<90:
            # The first sip and the same expression after the final swallow.
            t=smooth(i,3,34)-smooth(i,60,85)
            tip=smooth(i,33,55)-smooth(i,57,75)
            lean=.016+.07*t-.171*tip
            head=.038*t-.241*tip
            wrist=lambda side:(22.-7.*t+1.93*tip,79.+17.2*t+2.8*tip,side*6.)
        elif i<130:
            t=smooth(i,91,111)-.24*smooth(i,115,128)
            lean=.039+.172*t
            head=.287*t
            turn=-.4*t
            wrist=lambda side:(23.+8.*t,78.-8.*t,side*6.)
        elif i<199:
            # Akuja supports the tray on a single palm, his other cuff tucked in.
            t=smooth(i,133,162)
            lean=.071+.044*t
            head=.194*t
            turn=-.61*smooth(i,167,197)
            wrist=lambda side:(27.+6.*t,71.+19.*t,6.) if side>0 else (-4.,64.,-4.)
        elif i>=240:
            # Natsuko stops the challenge with a question. Masakazu
            # drops his guard while she offers an open hand.
            rise=smooth(i,241,269)-.5*smooth(i,270,279)
            ask=i<280
            t=rise if ask else 1.-smooth(i,280,318)
            lean=.064+.127*t
            head=.066+(0.0 if ask else .289*(1.-t))
            turn=0.
            wrist=lambda side:(10.+21.*t,63.+20.*t,side*(17.-8.*t)) if side>0. or not ask else (8.,61.,-17.)
        else:
            t=smooth(i,204,232)
            lean=.034+.045*t
            turn=.542*t
            wrist=lambda side:(9.,61.,17.*side)
        world={};goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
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
        save(root,"yasuki_"+key,precise(make()))
    write(root/"yasuki_cups.mot",poses())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
