"""Offer the painted chart across both palms. Keep the receipt pose for each traveler."""
from math import sin, pi
import numpy as np
from court_frames import PROJECT
from drop_soup_motion import smooth,matrix,quaternion,local_matrix
from quarry_motion import blend
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from valley_hands import rig
from ushimo_motion import hands
from foe_fidgets import motion_bytes

# First the harbour master, then P100–P107. Offsets in the current native kit.
SCALE=.01125*np.array([[1.105,1.012,1.035],[.99,1.1483,1.025],[.97,1.0106,.99],
                     [.945,1.0305,.95],[1.005,.9265,1.035],[.955,.9715,.955],
                     [.965,.968,.965],[1.14,1.0959,1.075],[1.,.947,1.015]])
WIDTH=(1.,1.075,1.045,1.025,1.045,1.,1.045,1.14,1.)
LENGTH=148


def sheet(f):
    u=smooth(f,8,62)
    v=smooth(f,85,141)
    return .107*(1.-u)-.096*v,.846+.054*u-.021*v


def grip(f,j,s):
    near=s=='N'
    orient=orientation([.99,.032,.012],[0.,1.,0.])
    flip=np.diag([1.,1.,-1.])
    if not near:orient=flip@orient@flip
    x,y=sheet(f)
    margin=.107 if j else .070
    aim=np.array([.430-margin+(x if j else -x),y-.017,-.113 if near else .113])
    reach=smooth(f,38,64) if j else 1.-smooth(f,82,110)
    down=np.array([.147,.627,-.174 if near else .174])
    target=down*(1.-reach)+aim*reach
    # Approach below the paper, then lift into it.
    target[1]-=.046*sin(pi*reach)
    # Let the hand hang with the forearm between offers. Turn palm-up
    # as the elbow rises, before the fingers meet the sheet.
    orient=orient@matrix(Z,-1.30*(1.-smooth(reach,.0,.82)))
    tip=np.array([.81,-7.31,-.149 if near else .149])
    wrist=target/(SCALE[j]*[WIDTH[j],1.,WIDTH[j]])-tip@orient
    return wrist,orient,reach


def pose(parts,j,f):
    names={b["name"]:b for b in parts}
    world={};goals={};keys=[]
    target={s:grip(f,j,s) for s in ('N','F')}
    share=smooth(f,5,54)-smooth(f,97,144)
    glance=smooth(f,35,72) if j else 1.-smooth(f,27,68)
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2186],0.)
        if n in ('spine','head'):
            tilt=-.057-.127*share if n=='spine' else -.082-.203*glance
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,tilt)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            arm=(local_matrix(k)@parent)[3,:3]
            s=n[-1]
            wrist,rot,u=target[s]
            hands(b,names,arm,wrist,goals)
            fore=goals['fore'+s]
            fore[:3,:3]=fore[:3,:3]@matrix(wrist-fore[3,:3],.73 if s=='N' else -.73)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            s=n[-1] if n.startswith('hand') else n[-2]
            _,rot,t=target[s]
            if n.startswith(FINGERS):
                a=.07 if n.startswith('thumb') else .043+.16*(1.-t)
                rot=matrix(X,a*int(n[-1])*(-1. if s=='N' else 1.))@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        keys.append(k)
    return keys


def files():
    return ['harbour_hand.mot']


def build(root):
    (root/'harbour_hand.mot').write_bytes(motion())


def motion():
    bones=rig('native_chara/town')
    tracks=[[]for b in bones]
    for i in range(len(SCALE)):
        for f in range(LENGTH):
            for tr,k in zip(tracks,pose(bones,i,f)):
                if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
                tr.append(k)
    return motion_bytes(bones,tracks)


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
