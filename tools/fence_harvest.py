"""Isao lays the mallet down first, then offers a split-bamboo tray."""
from math import sin,cos,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import matrix,quaternion,local_matrix,smooth
from foe_fidgets import motion_bytes
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from payroll_props import box,plane,precise
from quarry_motion import blend
from ushimo_motion import hands
from valley_hands import rig
from harbour_hands import grip,SCALE

FARM=.01125*np.array([1.027,1.03,1.027])
BARK=(105,65,39)
GRAIN=(198,149,87)
GOLD=(249,201,99)
EARTH=(122,86,59)
BAMBOO=(171,109,59)
STEEL=(89,97,106)
GREENS=((75,126,55),(123,151,59),(48,104,52))
WHITE=(250,244,214)
SAGE=(206,221,136)


def block():
    g=Mesh()
    g.tube('ink',(0.,0.,0.),(0.,.557,0.),.116,15,BARK)
    for i in range(15):
        x=.113*cos(i*2*pi/15);z=.113*sin(i*2*pi/15)
        g.tube('ink',(x,.009,z),(x,.553,z),.006,4,EARTH)
    for i,r in enumerate((.116,.089,.085,.06,.057,.033,.03)):
        g.tube('ink',(0.,.556+i*.002,0.),(0.,.558+i*.002,0.),r,18,GRAIN if i%2==0 else EARTH)
    return g


def mallet():
    g=Mesh()
    # The carpenter sets it upright on the broad cheek of the head.
    box(g,0.,.038,0.,.162,.076,.063,STEEL)
    box(g,.071,.038,0.,.028,.076,.065,(122,137,142))
    box(g,-.071,.038,0.,.028,.076,.065,(122,137,142))
    g.tube('ink',(0.,.065,0.),(0.,.344,0.),.016,12,GRAIN)
    for i in range(6):
        lo=.179+.017*i
        g.tube('ink',(0.,lo,0.),(0.,lo+.015,0.),.017,12,BARK)
    return g


def daikon(g,i):
    x=(i-1.5)*.049
    curve=sin(i*2.84)
    def v(t,rad,j):
        a=j*.2*pi
        return (x+rad*cos(a)+.008*curve*t*t,.025+rad*sin(a)+.004*t*t,.109-.225*t)
    sections=((0.,.018),(.19,.0225),(.69,.0192),(.87,.0147),(.98,.0045),(1.05,.001))
    for j in range(10):
        for k,((t,r),(u,s))in enumerate(zip(sections,sections[1:])):
            plane(g,[v(t,r,j),v(u,s,j),v(u,s,j+1),v(t,r,j+1)],SAGE if k==0 else WHITE)
    for t,r in (sections[0],sections[-1]):plane(g,[v(t,r,j)for j in range(10)],SAGE if t==0 else WHITE)
    for j in (-1,0,1):
        a=np.array([x,.025,.109])
        b=a+[.033*j,.05+.034*(1-abs(j)),.062+.007*curve]
        mid=(a+b)*.5
        g.tube('ink',a,mid,.0024,5,SAGE)
        plane(g,[a,mid-X*.017,b,mid+X*.017],GREENS[(i+j)%3])
        g.tube('ink',mid,b,.0009,4,SAGE)


def tray():
    g=Mesh()
    box(g,0.,-.004,0.,.228,.011,.327,BAMBOO)
    for i in range(12):
        box(g,(i-5.5)*.0181,.0018,0.,.017,.002,.308,GRAIN)
    for side in (-1,1):
        box(g,.111*side,.007,0.,.006,.021,.326,BARK)
        box(g,0.,.007,.161*side,.215,.021,.006,BARK)
        for j in range(14):box(g,.111*side,.018,.021*(j-6.5),.0062,.003,.006,GOLD)
    for i in range(4):daikon(g,i)
    return g


def pose(parts,f):
    names={b['name']:b for b in parts}
    world={};goals={};keys=[]
    t=max(f-90.,0.)
    place=smooth(f,7,42)
    release=smooth(f,42,56)
    serve=smooth(f,51,90)
    look=smooth(f,2,33)-smooth(f,50,86)
    target={}
    for side in ('N','F'):
        wrist,rot,reach=grip(t,0,side)
        tip=np.array([.81,-7.31,-.149 if side=='N'else .149])@rot
        wrist=(wrist+tip)*SCALE[0]/FARM-tip
        if side=='F' and f<90:
            hand=np.array([.208+.064*place,.799+.14*(1-place),.312])
            hand[0]-=.088*release
            hand[1]+=.103*release
            turn=orientation([.971,.227,.036],[0.,0.,-1.])
            wrist=(hand/FARM-np.array([.29,-4.69,.06])@turn)*(1.-serve)+wrist*serve
            rot=orientation(-turn[1]*(1.-serve)-rot[1]*serve,turn[2]*(1.-serve)+rot[2]*serve)
        target[side]=(wrist,rot,reach)
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2186],0.)
        if n in ('spine','head'):
            nod=-.083-.172*look if n=='head' else -.035-.151*(smooth(t,4,52)-smooth(t,96,144))
            turn=(local_matrix(k)@parent)[:3,:3]@matrix(Z,nod)
            if n=='head':turn=turn@matrix(Y,-.253*look)
            k['q']=quaternion(turn@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            s=n[-1]
            wrist=target[s][0]
            hands(b,names,(local_matrix(k)@parent)[3,:3],wrist,goals)
            fore=goals['fore'+s]
            fore[:3,:3]=fore[:3,:3]@matrix(wrist-fore[3,:3],.73 if s=='N' else -.73*serve)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            s=n[-1] if n.startswith('hand') else n[-2]
            _,rot,u=target[s]
            if n.startswith(FINGERS):
                angle=.07 if n.startswith('thumb') else .043+.16*(1.-u)
                if s=='F':angle+=(1.-release)*(.27 if n.startswith('thumb') else .58)
                rot=matrix(X,angle*int(n[-1])*(-1. if s=='N'else 1.))@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        keys.append(k)
    return keys


ART={'mallet':mallet,'block':block,'tray':tray}


def files():
    return ['harvest_'+tag+ext for tag in ART for ext in ('.mdl','.pm')]+['harvest_gift.mot']


def build(root):
    for name,g in ART.items():save(root,'harvest_'+name,precise(g()))
    parts=rig('native_chara/town')
    tracks=[[]for b in parts]
    for i in range(238):
        for tr,k in zip(tracks,pose(parts,i)):
            if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
            tr.append(k)
    (root/'harvest_gift.mot').write_bytes(motion_bytes(parts,tracks))


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
