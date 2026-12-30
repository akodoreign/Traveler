"""Kagehisa's brush follows the strokes on the existing council table."""
from math import pi,sin
import numpy as np
from court_frames import save,PROJECT
from borders.mesh import Mesh
from payroll_props import box,precise
from sleet_tube import BLACK,LAC,GOLD,PAPER,MARK
from kitsuki_hands import X,Y,Z,FINGERS
from phoenix_brush import basis
from ushimo_motion import hands
from valley_hands import rig
from quarry_motion import blend
from drop_soup_motion import local_matrix,quaternion,smooth,matrix
from foe_fidgets import motion_bytes

SCALE=.01125*np.array([1.045,.964,1.045])
ACTOR=np.array([13.415,5.0597,11.587])
BOARD=np.array([13.318,5.503,11.244])
# In millimetres from the middle of the writing surface.
STROKES=[(-11,38,28,38),(8,46,8,14),(-13,26,27,26),(-14,16,30,16),
         (8,14,8,-16),(-11,-2,28,-2),(-9,-19,26,-19),(8,-19,8,-47),
         (-11,-33,26,-33),(-17,-48,31,-48)]


def tablet():
    g=Mesh()
    box(g,0.,.003,0.,.171,.006,.161,BLACK)
    box(g,0.,.007,0.,.17,.002,.16,GOLD)
    box(g,0.,.009,0.,.17,.002,.16,LAC)
    box(g,0.,.011,0.,.142,.002,.139,PAPER)
    for i in range(2):
        for j in range(6-i):
            x=-.034-i*.019
            z=(2.5-j)*.016
            box(g,x,.0123,z,.003,.0006,.013,MARK)
            box(g,x,.0123,z-.002,.011,.0006,.003,MARK)
    box(g,.052,.0126,.047,.017,.0012,.018,LAC)
    return g


def stroke():
    g=Mesh()
    box(g,0.,.00038,0.,.0029,.00076,.0029,MARK)
    return g


def tip(f):
    i=min(int(f)//12,9)
    u=(f-i*12)/8.
    x,z,a,b=STROKES[i]
    f0=np.array([x,0.,z])
    f1=np.array([a,0.,b])
    if u<=1.:
        pt=f0+(f1-f0)*smooth(u,0.,1.)
    else:
        v=(u-1.)*2
        end=STROKES[i+1]if i<9 else [49,-33]
        pt=f1+(np.array([end[0],0.,end[1]])-f1)*smooth(v,0.,1.)
        pt[1]+=sin(v*pi)*7. if i<9 else smooth(v,0.,1.)*19.
    return pt*.001+BOARD+.012*Y


def wrist(f,s):
    if s=='N':
        rot=np.array([Y,-X,Z])
        delta=tip(f)+Y*.105-ACTOR
        return np.array([-delta[2],delta[1],delta[0]])/SCALE-np.array([.03,-4.8332,3.5188])@rot,rot
    rot=basis(False,'F',320.)
    return np.array([.168,.261,.178])/SCALE-np.array([.81,-8.05,.149])@rot,rot


def pose(parts,f):
    world={};goals={};dirs={}
    bind={b['name']:b for b in parts}
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][162],b['keys'][162],0.)
        if n in ('spine','head'):
            pitch=-.365 if n=='head'else -.044
            yaw=.201 if n=='head'else 0.
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith('foot'):
            mat=b['bind'][:3,:3]@matrix(Z,-1.911)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            a=(local_matrix(k)@parent)[3,:3]
            s=n[-1];root,dirs[s]=wrist(f,s)
            hands(b,bind,a,root,goals)
            arm=goals['fore'+s]
            arm[:3,:3]=arm[:3,:3]@matrix(root-arm[3,:3],-.98 if s=='N'else .91)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            s=n[-1]if n.startswith('hand')else n[-2]
            r=dirs[s]
            if n.startswith(FINGERS):
                angle=(.398605 if n.startswith('thumb')else .603611 if n.startswith('index')else .655615 if n.startswith('middle')else .882210)if s=='N'else .10
                r=matrix(X,(-1. if s=='N'else 1.)*angle*int(n[-1]))@r
            k['q']=quaternion(b['bind'][:3,:3]@r@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        yield k


def files():
    return ['office_'+s+'.'+ext for s in ('stroke','tablet')for ext in ('mdl','pm')]+['office_write.mot']


def build(root):
    save(root,'office_tablet',precise(tablet()))
    save(root,'office_stroke',precise(stroke()))
    parts=rig('native_chara/town')
    rows=[[]for b in parts]
    for f in range(121):
        for tr,k in zip(rows,pose(parts,f)):
            if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
            tr.append(k)
    (root/'office_write.mot').write_bytes(motion_bytes(parts,rows))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
