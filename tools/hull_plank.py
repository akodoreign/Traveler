"""Starboard waterline seen between the two moored sampans by the working pier."""
from math import cos,sin,pi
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

BODY=.01125*np.array([.955,.962,.955])
TAR=(49,31,38)
NAIL=(82,76,72)
BAND=(77,103,114)
PINE=(148,72,35)
WOOD=(104,50,24)
FIX=(220,132,62)
CORD=(221,181,126)
START=.686
RISE=.188
N=165


def segment():
    m=Mesh()
    # Beneath a single joined cedar cap, with a treenail line low on the strake.
    for i in range(10):
        col=((100,54,37),(116,60,39),(135,72,44),(119,56,29))[i%4] if i>0 else BAND
        y=-.217-i*.186
        box(m,0.,y,-.102,4.94,.185,.187,col)
        box(m,0.,y+.089,-.009,4.94,.007,.007,WOOD)
        for j in range(9):
            x=(j-4)*.582
            m.tube('ink',(x,y,-.012),(x,y,.001),.016,9,NAIL)
    for s in (-1,1):
        box(m,s*1.402,-.058,-.096,2.149,.115,.192,PINE)
        for j in range(11):
            x=(.431+.189*j)*s
            box(m,x,-.002,-.081,.123,.005,.005,WOOD)
        for x in (.612,1.89):
            box(m,s*x,-.688,-.227,.114,1.859,.089,WOOD)
            box(m,s*x,-.040,-.23,.127,.079,.102,BAND)
    # The splice enters from above, between two narrow bedding cuts.
    for side in (-1.,1.):box(m,.322*side,-.061,-.096,.011,.109,.192,TAR)
    box(m,0.,-.12,-.096,4.94,.009,.192,TAR)
    # Deck boards and paired rope bitts set back from the rail.
    for i in range(11):
        box(m,0.,-.694,-.328-.227*i,4.94,.119,.225,(144+i%3*7,86+i%4*7,51))
    for i in (-1,1):
        for j in range(2):
            x=i*(.917+j*.217)
            box(m,x,-.231,-.573,.127,.816,.127,WOOD)
            box(m,x,.169,-.573,.143,.04,.143,BAND)
            for k in range(6):
                y=.031+k*.017
                m.tube('ink',(x,y,-.573),(x,y+.016,-.573),.089,13,CORD)
    return m


def splice():
    m=Mesh()
    box(m,0.,-.058,-.096,.633,.115,.192,FIX)
    for side in (-1.,1.):
        for z in (-.034,-.156):
            m.tube('ink',(side*.275,-.012,z),(side*.275,.002,z),.012,9,NAIL)
    for j in range(9):
        x=.208*sin(j*2.681)
        box(m,x,-.001,-.014-.019*j,.059+.017*(j%3),.0024,.0015,(172,90,44))
    return m


def pad():
    m=Mesh()
    box(m,0.,.011,0.,.079,.022,.118,(166,117,59))
    box(m,0.,.002,0.,.082,.004,.121,TAR)
    for i in range(7):box(m,0.,.013,-.054+.017*i,.081,.015,.003,(116,65,36))
    return m


def pitch():
    m=Mesh()
    box(m,0.,.001,0.,.013,.002,.029,TAR)
    return m


def height(f):
    return START+RISE*smooth(f,88.,152.)


def seat(f):
    return .101*(1.-smooth(f,6.,38.))


def spread(f):
    return .25*smooth(f,45.,86.)-.159*smooth(f,94.,117.)



def touch(f,s):
    # Forward = local +X; upper rail 30–49 cm ahead.
    lift=1.-(smooth(f,127.,158.) if s=="N" else smooth(f,130.,151.))
    slide=sin(lift*pi)
    push=smooth(f,97.,108.)-smooth(f,115.,126.)
    direction=1 if s=="F"else -1
    x=.153+.208*lift+(.019*push if s=="F" else 0.)
    y=(.696 if s=="N"else .693)*(1.-lift)+(height(f)+seat(f)+(.0245 if s=="N" else .0378))*lift+.179*slide
    z=.187*direction*(1.-lift)+(-.113 if s=="N"else .039+spread(f))*lift
    aim=orientation([1.,.044,0.],[0.,-1.,0.])
    offset=np.array([-.104,-5.831,.034*direction])
    return np.array([x,y,z])/BODY-offset@aim,aim,lift


def pose(parts,f):
    bones={b['name']:b for b in parts}
    world={};goals={};keys=[]
    target={s:touch(f,s)for s in ("N","F")}
    push=smooth(f,70.,87.)-smooth(f,93.,115.)
    share=1.-smooth(f,127.,161.)
    for b in parts:
        name=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2186],0.)
        if name in ('spine','head'):
            tilt=-.062-.258*share-.093*push if name=='spine' else -.103-.329*share
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,tilt)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if name.startswith("upper"):
            start=(local_matrix(k)@parent)[3,:3]
            hands(b,bones,start,target[name[-1]][0],goals)
        if name in goals:
            k['q']=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
        if name.startswith(('hand',)+FINGERS):
            s=name[-1]if name.startswith("hand")else name[-2]
            _,rot,t=target[s]
            if name.startswith(FINGERS):
                bend=.027+.19*(1.-t)
                rot=matrix(X,bend*int(name[-1])*(-1. if s=='N'else 1.))@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        keys.append(k)
    return keys


def files():
    return ['quay_'+k+e for k in ('patch','pad','splice','pitch') for e in ('.mdl','.pm')]+['quay_check.mot']


def build(root):
    for key,fn in (('patch',segment),('pad',pad),('splice',splice),('pitch',pitch)):
        save(root,'quay_'+key,precise(fn()))
    parts=rig("native_chara/town")
    tracks=[[] for _ in parts]
    for f in range(N):
        for b,k in zip(tracks,pose(parts,f)):
            if b and k['q']@b[-1]['q']<0:k['q']=-k['q']
            b.append(k)
    (root/'quay_check.mot').write_bytes(motion_bytes(parts,tracks))


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
