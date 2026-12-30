"""An invitation, a dipped muzzle and the small kindness below the banquet."""
from math import pi,cos,sin
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from court_frames import PROJECT
from human_fit import read
from motfile import load
from drop_soup_motion import smooth,matrix,quaternion,local_matrix
from quarry_motion import blend
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from ushimo_motion import hands
from foe_fidgets import motion_bytes

SCALE=.01125*np.array([[1.14,1.0959,1.075],[.991,1.03,.991],[.982,1.012,.982]])
WIDTH=(1.14,1.,1.)
CENTRE=(-.435,.435)
HEIGHT=(.0095,.0044,.005)
PORTIONS=224
def lift(f):
    return smooth(f,21.,67.)*(1.-smooth(f,91.,129.))
def bowl(f):
    u=lift(f)
    return np.array([.051+.016*u,.35+.12675*u,.021*(1.-u)])
def pass_progress(f):
    return smooth(f,146.,176.)+smooth(f,188.,219.)
def cake(f):
    u=pass_progress(f)
    return np.array([-.171+.171*u,.281+.004*u*(2.-u),-.243])
def world(a,j):
    return (a-[CENTRE[j],HEIGHT[j],0.])*([-1.,1.,-1.]if j else [1.,1.,1.])
def turn(a,b,t):
    if not t:return a
    if t==1.:return b
    k=blend(dict(p=X,q=quaternion(a),s=Y),dict(p=X,q=quaternion(b),s=Y),t)
    return local_matrix(dict(k,s=np.ones(3)))[:3,:3]
def goal(f,j,s):
    near=s=='N'
    sign=1 if near else -1
    mirror=np.diag([1.,1.,sign])
    palm=orientation([.91,-.33,-.24],[0.,-1.,0.])
    grip=np.array([.81,-7.2,-.149])
    if j==2:
        # On foot the lord offers an outstretched sleeve. Keep his fingers tucked back.
        t=smooth(f,6.,35.)*(1.-smooth(f,67.,101.))
        if near:
            v=np.array([.171+.148*t,.852+.146*t,-.204-.038*t])
            return v,orientation([.145-.42*t,-.85+.88*t,-.39-.55*t],[.79,.38,-.41]),.153
        return np.array([.18,.847,.166]),mirror@palm@mirror,.077
    if j==1:
        local=world(bowl(f),j)
        # Curl both hands round the outside of the rim.
        c=local+[.004,.044,-.090]
        r=orientation([.98,.12,.061],[.06,.25,.968])
        w=c-grip@r*SCALE[j]
        if near:return w,r,.087
        w[2]*=-1
        w[2]+=2*local[2]
        r=mirror@r@mirror
    else:
        # Wait quietly, leaving the first bowl untouched.
        w=np.array([.253,.428,-.141*sign])
        r=mirror@palm@mirror
        if not near:return w,r,.119
    v=world(cake(f),j)
    # One palm supports each half while the rice cake changes hands.
    sup=orientation([.979,.056,.01],[0.,1.,0.])
    centre=v+[-.048,-(.02756 if j else .0296),0.]
    q=centre-(grip@sup)*SCALE[j]*np.array([WIDTH[j],1.,WIDTH[j]])
    sup=mirror@sup@mirror
    if j:
        a=smooth(f,130.,170.)
        rest=np.array([.154,.197,.272])
        if f<150:
            u=smooth(f,130.,150.)
            # Skirt the table corner after placing the bowl.
            return w+(rest-w)*u+np.array([-.064,.097,.167])*4*u*(1.-u),turn(r,sup,u),.057
        u=smooth(f,155.,176.)
        return rest+(q-rest)*u,sup,.043
    u=smooth(f,182.,205.)
    return q+(np.array([.153,.205,-.265])-q)*u,sup,.043

def pose(parts,f,j):
    scale=SCALE[j]
    width=np.array([WIDTH[j],1.,WIDTH[j]])
    bind={b['name']:b for b in parts}
    goals={}
    wrists={}
    angles={}
    for side in ('N','F'):
        v,rot,curl=goal(f,j,side)
        wrists[side]=v/(scale*width)
        angles[side]=(rot,curl)
    rest=162 if j!=2 else 0
    dip=lift(f)
    delight=smooth(f,102.,121.)*(1.-smooth(f,190.,220.))
    shake=(.04+.065*cos(.225*f))*delight
    keys=[]
    worldpose={}
    for b in parts:
        n=b['name']
        parent=worldpose.get(b['parent'],np.eye(4))
        k=blend(b['keys'][rest],b['keys'][rest],0.)
        if n in ('spine','head'):
            head=n=='head'
            down=(-.155 if head else 0.)
            glance=0.
            if j==2:
                down+=(.334*delight+shake if head else .037-shake*.48)
                glance=(.16-.34*delight if head else .0)
            elif j==1:
                down+=(-.153+.135*dip-.123*smooth(f,134.,170.) if head else -.031)
                glance=-.514*smooth(f,132.,179.) if head else -.058
            else:
                down+=(-.07+.137*smooth(f,142.,180.)if head else 0.)
                glance=.599*smooth(f,137.,198.) if head else .08
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,down)@matrix(Y,glance)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if j==0 and n.startswith('thigh'):
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,.149)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if j!=2 and n.startswith('foot'):
            mat=b['bind'][:3,:3]@matrix(Z,-1.932 if j else -1.936)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            v=(local_matrix(k)@parent)[3,:3]
            s=n[-1]
            hands(b,bind,v,wrists[s],goals)
            a=goals['fore'+s]
            axis=wrists[s]-a[3,:3]
            a[:3,:3]=a[:3,:3]@matrix(axis,-.842 if s=='N'else .89)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            s=n[-1] if n.startswith('hand')else n[-2]
            rot,curl=angles[s]
            if n.startswith(FINGERS):
                rot=matrix(X,(-1. if s=='N'else 1.)*curl*int(n[-1]))@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        worldpose[b['id']]=local_matrix(k)@parent
        keys.append(k)
    return keys

def pony(parts,f):
    keys=[]
    dip=smooth(f,8.,38.)*(1.-smooth(f,65.,94.))
    chew=(1.-cos(.441*(f-35.)))*.5*dip
    for b in parts:
        k=blend(b['keys'][0],b['keys'][0],0.)
        n=b['name']
        if n=='head' or n=='neck':
            a=np.array([23.,65.,0.])
            arc=-.185*dip+.014*chew
            k['p']=a+(k['p']-a)@matrix(Z,arc)
            k['q']=quaternion(local_matrix(dict(k,s=np.ones(3)))[:3,:3]@matrix(Z,arc+(.01*chew if n=='head'else .0)))
        elif n.startswith('tail'):
            t=int(n[-1])
            turn=(.058+.068*t)*sin(f*.065)
            a=parts[3]['bind'][3,:3]
            k['p']=a+(k['p']-a)@matrix(Y,turn)
            k['q']=quaternion(local_matrix(dict(k,s=np.ones(3)))[:3,:3]@matrix(Y,turn))
        keys.append(k)
    return keys

def rig(path):
    with TemporaryDirectory()as folder:
        tmp=Path(folder)/'pose.mot'
        tmp.write_bytes(read('resource/'+path+'.mot'))
        return load(tmp)['parts']
def compile_tracks(parts,passes):
    tracks=[[]for _ in parts]
    for passage in passes:
        for f in range(PORTIONS):
            for tr,k in zip(tracks,passage(parts,f)):
                if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
                tr.append(k)
    return motion_bytes(parts,tracks)
def build(root):
    actor=rig('native_chara/town')
    ponybank=rig('native_foe/EP172')
    (root/'valley_welcome_courtesy.mot').write_bytes(compile_tracks(actor,[lambda b,f,j=j:pose(b,f,j)for j in (0,1,2)]))
    (root/'valley_welcome_pony.mot').write_bytes(compile_tracks(ponybank,[pony]))
if __name__=='__main__':build(PROJECT/'resource/native_environment')
