"""Sealed dispatches and a four-step sidestep for the inspector at the ford."""
from math import cos,pi,sin
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import box,precise
from foe_fidgets import motion_bytes
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from drop_soup_motion import smooth,matrix,quaternion,local_matrix
from quarry_motion import blend
from valley_hands import rig
from ushimo_motion import hands
from post_rise import brace

SCALE=.01125*np.array([.991,.978,.991])
PAPER=(235,221,183)
CORD=(119,39,37)
STRAP=(62,68,109)
BRASS=(224,177,79)


def papers():
    g=Mesh()
    box(g,0.,.005,0.,.204,.01,.314,(107,59,38))
    for i in range(4):
        y=.01+i*.009
        x=(.008,-.004,.005,-.006)[i]
        box(g,x,y+.004,0.,.188,.008,.292,PAPER)
        for side in (-1,1):
            box(g,x+.091*side,y+.004,0.,.003,.0017,.29,(176,126,73))
    for z in (.066,-.065):
        box(g,0.,.048,z,.208,.005,.012,STRAP)
        for side in (-1,1):
            box(g,.103*side,.025,z,.003,.049,.012,STRAP)
    box(g,0.,.051,0.,.012,.004,.299,CORD)
    g.tube("ink",(0.,.049,0.),(0.,.058,0.),.029,20,CORD)
    for i in range(14):
        a=i*pi/7
        g.tube("ink",(.012*sin(a),.058,.012*cos(a)),(.024*sin(a),.058,.024*cos(a)),.0017,7,BRASS)
    g.tube("ink",(0.,.058,0.),(0.,.061,0.),.01,14,BRASS)
    for j in range(4):
        for i in range(5-j%2):
            box(g,-.068+.016*j,.046,.125-.009*i,.007,.0018,.003,(65,47,42))
    return g


def center(f):
    u=smooth(f,8.,54.)-.84*smooth(f,81.,126.)
    return np.array([.286+.047*u,.844+.111*u,0.])


def wrist(f,s):
    sign=1 if s=='F'else -1
    turn=orientation([.99,.045,.012],[0.,1.,0.])
    if sign==1:
        flip=np.diag([1.,1.,-1.])
        turn=flip@turn@flip
    point=center(f)+np.array([-.014,-.02742,sign*.089])
    return point/SCALE-np.array([.81,-7.31,.149*sign])@turn,turn


def sidestep(f,s):
    progress=0.
    lift=0.
    for i in range(4):
        t=smooth(f,77.+10*i,87.+10*i)
        if (s=='N')==(i%2==0):
            progress+=.446*t
            lift+=.062*sin(pi*t)
    return progress,lift


def pose(parts,f):
    names={b['name']:b for b in parts}
    gs={};world={}
    step=(sidestep(f,'N')[0]+sidestep(f,'F')[0])*.5
    contact={s:wrist(f,s)for s in 'NF'}
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2186],0.)
        if n=='pelvis':
            k['p']=np.array(k['p'])-Y*(.083+.012*sin(pi*step/.223)**2)/SCALE[1]
        if n in ('spine','head'):
            pitch=(-.069-.128*smooth(f,8.,34.)+.137*smooth(f,36.,65.)) if n=='head'else -.048
            yaw=.136*smooth(f,79.,110.)-.473*smooth(f,129.,165.) if n=='head'else .0
            a=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            k['q']=quaternion(a@np.linalg.inv(parent[:3,:3]))
        if n.startswith(('thigh','upper')):
            origin=(local_matrix(k)@parent)[3,:3]
            side=n[-1]
            if n.startswith('upper'):
                hands(b,names,origin,contact[side][0],gs)
            else:
                sign=1. if side=='F'else -1.
                along,lift=sidestep(f,side)
                foot=np.array([.034*sign,5.98*SCALE[1]+lift,.087*sign+step-along])/SCALE
                brace(b,names,origin,foot,gs,sign)
        if n in gs:k['q']=quaternion((gs[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith('foot'):
            k['q']=quaternion(b['bind'][:3,:3]@np.linalg.inv(parent[:3,:3]))
        if n.startswith(('hand',)+FINGERS):
            side=n[-1]if n.startswith('hand')else n[-2]
            rot=contact[side][1]
            if n.startswith(FINGERS):
                a=(.082 if n.startswith('thumb')else .063)*int(n[-1])
                rot=matrix(X,a if side=='F'else -a)@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        yield k


def files():
    return ['miya_bundle.mdl','miya_bundle.pm','miya_papers.mot']


def build(root):
    save(root,'miya_bundle',precise(papers()))
    parts=rig("native_chara/town")
    tracks=[[]for b in parts]
    for f in range(186):
        for tr,k in zip(tracks,pose(parts,f)):
            if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
            tr.append(k)
    (root/'miya_papers.mot').write_bytes(motion_bytes(parts,tracks))


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
