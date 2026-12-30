"""Laced hide envelope, folded verse sheet and hands for the stolen packet."""
from math import sin,cos,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import smooth,matrix,quaternion,local_matrix
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from payroll_props import box,plane,precise
from quarry_motion import blend
from sariko_art import stroke
from ushimo_motion import hands
from valley_hands import rig

HIDE=(114,60,36)
SEAM=(74,38,34)
LACE=(192,141,84)
GILT=(225,168,76)
INK=(33,66,84)
LINEN=(230,209,155)


def satchel():
    g=Mesh()
    box(g,0,.042,0,.21,.084,.309,HIDE)
    for s in (-1,1):
        box(g,s*.104,.045,0,.007,.073,.305,SEAM)
        for i in range(18):
            box(g,s*.108,.064,-.141+.0165*i,.002,.004,.008,LACE)
        box(g,0,.046,s*.151,.21,.086,.008,SEAM)
        for k in range(8):
            line(g,(-.085+.024*k,.006,s*.156),(-.073+.024*k,.015,s*.156),.0015,LACE)
    box(g,.008,.087,0,.198,.011,.321,(143,80,44))
    for z in (-.156,.156):box(g,.008,.093,z,.198,.002,.004,LACE)
    box(g,-.064,.094,0,.05,.004,.314,INK)
    for z in (-.131,.131):
        g.tube("ink",(-.064,.095,z),(-.064,.098,z),.007,12,GILT)
    # The long shoulder strap wraps over the packet. It never dangles through the hands.
    for z in (-.094,.094):
        box(g,0,.098,z,.222,.005,.022,SEAM)
        for s in (-1,1):box(g,s*.11,.049,z,.004,.094,.022,SEAM)
        box(g,.036,.102,z,.028,.006,.027,GILT)
        box(g,.036,.106,z,.019,.002,.016,SEAM)
    for s in (-1,1):
        line(g,(0,.102,s*.096),(-.03,.116,0.),.004,GILT)
        line(g,(-.03,.116,0.),(.043,.115,s*.041),.004,GILT)
    g.tube("ink",(-.03,.108,0.),(-.03,.122,0.),.012,14,(164,47,38))
    return g


def fold():
    g=Mesh()
    # Blank outward side. Nothing is legible over the patrolman's shoulder.
    for i in range(3):
        x=(i-1)*.074
        box(g,x,.0,0,.074,.002,.269,LINEN)
        box(g,x+.036,.0001,0,.002,.0024,.268,(202,178,139))
        for side in (-1,1):box(g,x,.0013,.128*side,.074,.0006,.003,INK)
    for i in range(6):
        x=.086-.033*i
        for j in range(11-i%4):
            z=.105-.015*j
            line(g,(x,.0012,z),(x+.003,.0012,z-.007),.00155,(96,73,58))
    return g


def receive(j,f,side):
    near=side=="N"
    u=smooth(f,8,62)
    v=smooth(f,85,141)
    scale=.01125*np.array([.961,1.017,.961]) if not j else np.array([.013*1.07,.013,.013*1.07])
    rot=orientation([.99,.045,.012],[0.,1.,0.])
    if j:
        tilt=.176+.153*smooth(f,18,72)
        rot=rot@matrix(Z,tilt)
        pt=np.array([.37,1.05+.087*u,-.112 if near else .112])
    else:
        x=.107*(1.-u)-.096*v
        y=.846+.054*u-.021*v
        pt=np.array([.430-.072-x,y-.017,-.104 if near else .104])
        pt=pt*(1.-v)+np.array([.147,.627,-.174 if near else .174])*v
        pt[1]-=.046*sin(pi*v)
    if not near:
        flip=np.diag([1.,1.,-1.])
        rot=flip@rot@flip
    return pt/scale-np.array([.81,-7.31,-.149 if near else .149])@rot,rot


def pose(parts,j,f):
    names={b["name"]:b for b in parts}
    world={};goals={};keys=[]
    target={s:receive(j,f,s) for s in ('N','F')}
    release=smooth(f,85,141)
    laugh=(smooth(f,70,88)-smooth(f,126,147))*(.16+.065*sin(.486*f))
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2186],0.)
        if n in ('spine','head'):
            tilt=(-.142+.089*release) if n=='spine'else (-.184-.135*smooth(f,5,58))
            if j:tilt+=laugh*(1.7 if n=='head' else .55)
            k['q']=quaternion((local_matrix(k)@parent)[:3,:3]@matrix(Z,tilt)@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            arm=(local_matrix(k)@parent)[3,:3]
            s=n[-1]
            wrist,rot=target[s]
            hands(b,names,arm,wrist,goals)
            fore=goals['fore'+s]
            fore[:3,:3]=fore[:3,:3]@matrix(wrist-fore[3,:3],.71 if s=='N' else -.71)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            s=n[-1]if n.startswith('hand')else n[-2]
            _,rot=target[s]
            if n.startswith(FINGERS):
                a=.086 if n.startswith('thumb')else .061
                rot=matrix(X,a*int(n[-1])*(-1. if s=='N' else 1.))@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        keys.append(k)
    return keys


def files():
    return ['letter_close.mot']+['letter_'+tag+ext for tag in ('packet','verse') for ext in ('.mdl','.pm')]


def build(root):
    save(root,'letter_packet',precise(satchel()))
    save(root,'letter_verse',precise(fold()))
    bones=rig('native_chara/town')
    tracks=[[]for b in bones]
    for i in range(2):
        for f in range(148):
            for tr,k in zip(tracks,pose(bones,i,f)):
                if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
                tr.append(k)
    (root/'letter_close.mot').write_bytes(motion_bytes(bones,tracks))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
