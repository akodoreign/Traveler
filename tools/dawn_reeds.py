"""Ijako's own mask, lifted from her lap at the camp shrine."""
from math import pi,sin,cos
import numpy as np
from court_frames import save,PROJECT
from borders.mesh import Mesh
from payroll_props import box,precise
from sleet_tube import IJAKO,STONE,PAPER,TIMBER,LAC
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from ushimo_motion import hands
from valley_hands import rig
from post_rise import brace
from quarry_motion import blend
from drop_soup_motion import local_matrix,quaternion,smooth,matrix
from foe_fidgets import motion_bytes


def plinth():
    g=Mesh()
    for k in (-1,1):
        box(g,.392*k,.026,0.,.782,.052,1.133,STONE)
        box(g,.392*k,.057,0.,.762,.010,1.122,(141,150,156))
        box(g,.713*k,.18,.606,.062,.36,.053,TIMBER)
    g.tube("ink",(-.713,.327,.595),(.713,.327,.595),.015,7,(157,112,51))
    for j in range(7):
        x=-.609+j*.203
        for i in range(4):
            box(g,x+.015*(i%2),.314-.024*i,.576,.033,.024,.006,PAPER)
    for x,h in ((-.584,.664),(-.321,.591),(-.056,.907),(.241,.536),(.533,.716)):
        g.tube("ink",(x,0.,.763),(x+.031,h,.775),.136,6,(103,111,123))
        g.tube("ink",(x+.022,h-.158,.753),(x+.027,h-.112,.754),.143,8,LAC)
    return g


def shift(f):
    v=smooth(f,8.,91.)
    return np.array([9.471*(1.-v)+6.4*sin(pi*v),-30.05*(1.-v),0.])


def maskhand(f,s,frame):
    head=frame[3,:3]
    sign=1 if s=='F'else -1
    turn=orientation([.33,.964,.08],[-.12,.0,1.])
    if sign==1:
        flip=np.diag([1.,1.,-1.])
        turn=flip@turn@flip
    basis=np.stack([frame[2,:3],frame[1,:3],frame[0,:3]])
    turn=turn@basis
    point=head[:3]+np.array([4.082,8.556,sign*5.975])@basis+shift(f)
    point-=np.array([.81,-7.31,.149*sign])@turn
    rest=smooth(f,96.,141.)
    return point*(1.-rest)+np.array([17.,24.,sign*13.])*rest+np.array([5.,0.,3.*sign])*sin(rest*pi),turn


def pose(parts,f):
    names={b['name']:b for b in parts}
    gs={};world={};points={}
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2360],b['keys'][2360],0.)
        if n in ('spine','head'):
            pitch=(-.239+.187*smooth(f,7.,62.))if n=='head'else -.036
            a=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)
            k['q']=quaternion(a@np.linalg.inv(parent[:3,:3]))
        if n.startswith('thigh'):
            sign=1 if n[-1]=='F'else -1
            origin=(local_matrix(k)@parent)[3,:3]
            brace(b,names,origin,np.array([0.,5.955,sign*6.12]),gs,sign*.062)
        if n.startswith('upper'):
            side=n[-1]
            origin=(local_matrix(k)@parent)[3,:3]
            points[side]=maskhand(f,side,world[names['head']['id']])
            hands(b,names,origin,points[side][0],gs)
        if n in gs:k['q']=quaternion((gs[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith('foot'):
            k['q']=quaternion(b['bind'][:3,:3]@np.linalg.inv(parent[:3,:3]))
        if n.startswith(('hand',)+FINGERS):
            side=n[-1]if n.startswith('hand')else n[-2]
            rot=points[side][1]
            if n.startswith(FINGERS):
                a=(.082 if n.startswith('thumb')else .063)*int(n[-1])
                rot=matrix(X,a if side=='F'else -a)@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        yield k


def files():return ["riverside_kneel.mdl","riverside_kneel.pm","riverside_kneel.mot"]


def build(root):
    save(root,"riverside_kneel",precise(plinth()))
    parts=rig("native_chara/town")
    rows=[[]for _ in parts]
    for f in range(146):
        for tr,k in zip(rows,pose(parts,f)):
            if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
            tr.append(k)
    (root/"riverside_kneel.mot").write_bytes(motion_bytes(parts,rows))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
