"""Three different pairs of hands raising the shallow lacquer bowls."""
from math import sin,pi
import numpy as np
from court_frames import PROJECT,save
from drop_soup_motion import local_matrix,smooth,matrix,quaternion
from foe_fidgets import motion_bytes
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from quarry_motion import blend
from valley_hands import rig
from ushimo_motion import hands
from borders.mesh import Mesh
from payroll_props import precise,box

N=128
SCALE=.01125*np.array([[.97*1.045,1.0106,.99*1.045],[.973,.97,.973],[1.036,.994,1.036]])
RISE=(.368,.332,.354)
WIDTH=(.066,.0658,.0662)


def tray():
    g=Mesh()
    wood=(115,66,47)
    trim=(237,192,104)
    for s in (-1,1):
        box(g,.169*s,.311,0.,.052,.622,.268,wood)
    box(g,0.,.556,0.,.315,.096,.138,wood)
    box(g,0.,.627,0.,.463,.057,.304,(161,94,39))
    box(g,0.,.658,0.,.421,.018,.266,(73,42,37))
    box(g,0.,.669,0.,.405,.004,.254,trim)
    def jar(x,z,s):
        for i,(r,a,b) in enumerate(((.05,0.,.014),(.063,.014,.12),(.057,.12,.137),(.043,.137,.154),
                                   (.032,.154,.17),(.023,.17,.228),(.029,.228,.24))):
            g.tube("ink",(x,.671+a*s,z),(x,.671+b*s,z),r*s,18,trim if i==6 else (226,219,199))
        g.tube("ink",(x,.671+.24*s,z),(x,.671+.241*s,z),.018*s,16,wood)
        for y in (.04,.05,.109,.187):
            g.tube("ink",(x,.671+y*s,z),(x,.671+(y+.005)*s,z),(.024 if y>.165 else .064)*s,18,(52,91,124))
    jar(-.104,.011,.963)
    jar(.093,-.014,.816)
    return g


def center(f,i):
    raiseup=smooth(f,9.,61.)-smooth(f,89.,126.)
    return np.array([.253+.061*raiseup,.801+.018*i+RISE[i]*raiseup,0.])


def hands_at(i,f,s):
    side=-1. if s=='N'else 1.
    turn=orientation([1.,.119,-.128],[0.,0.,-1.])
    if side<0:
        flip=np.diag([1.,1.,-1.])
        turn=flip@turn@flip
    aim=center(f,i)+np.array([-.007,.024,side*WIDTH[i]])
    return aim/SCALE[i]-np.array([0.,-5.932,0.])@turn,turn


def pose(parts,i,f):
    names={b['name']:b for b in parts}
    world={};goals={};keys=[]
    contact={s:hands_at(i,f,s)for s in 'NF'}
    rise=smooth(f,6.,68.)-smooth(f,79.,122.)
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2186],0.)
        if n in ('spine','head'):
            tilt=-.059-.033*rise if n=='spine'else -.121+.299*rise-.115*sin(smooth(f,76.,110.)*pi)
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,tilt)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith("upper"):
            loc=(local_matrix(k)@parent)[3,:3]
            hands(b,names,loc,contact[n[-1]][0],goals)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            s=n[-1]if n.startswith('hand')else n[-2]
            rot=contact[s][1]
            if n.startswith(FINGERS):
                angle=.08 if n.startswith('thumb')else .218
                rot=matrix(X,angle*int(n[-1])*(1 if s=='F'else -1))@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        keys.append(k)
    return keys


def files():
    return ['quay_refreshment.mdl','quay_refreshment.pm','quay_salute.mot']


def build(root):
    save(root,'quay_refreshment',precise(tray()))
    parts=rig("native_chara/town")
    tracks=[[]for b in parts]
    for i in range(3):
        for f in range(N):
            for tr,k in zip(tracks,pose(parts,i,f)):
                if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
                tr.append(k)
    (root/'quay_salute.mot').write_bytes(motion_bytes(parts,tracks))


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
