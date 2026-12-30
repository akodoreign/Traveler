"""Kitsuki's count, the hanging portrait and an empty leaf. No stock track edits."""
from math import cos,sin,pi
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np

from court_frames import PROJECT
from drop_soup_motion import local_matrix,matrix,quaternion,smooth,unit
from foe_fidgets import motion_bytes
from human_fit import read
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands

FINGERS=('thumb','index','middle','ring','little')
X=np.array([1.,0.,0.])
Y=np.array([0.,1.,0.])
Z=np.array([0.,0.,1.])
RIG=X*.01063125+Y*.011593125+Z*.0106875

def orientation(up,normal):
    # local -Y runs out along the fingers, local Z traverses the palm
    v=-unit(np.array(up))
    a=unit(np.cross(v,normal))
    return np.array([a,v,np.cross(a,v)])

def frame(parts,t,picture=False):
    named={b['name']:b for b in parts}
    standing=202<=t<311
    book=t>=311
    up=smooth(t,0.,24.)
    start=smooth(t,39.,83.)
    lower=smooth(t,137.,182.)
    blink=smooth(t,141.,161.)
    grin=smooth(t,155.,189.)
    # Stand at the framed scroll, catch its right edge, then let the
    # revolving panel coast the last few inches on the two pintles.
    reach=smooth(t,214.,244.)-smooth(t,278.,310.)
    swing=pi*smooth(t,247.,300.)
    letgo=smooth(t,272.,281.)
    page=smooth(t,331.,382.)
    leave=smooth(t,386.,410.)
    glance=smooth(t,414.,471.)
    goal={}
    tilt={}
    keys=[]
    world={}
    for b in parts:
        name=b['name']
        i=2186 if standing else 162
        key=blend(b['keys'][i],b['keys'][i],0.)
        p=world.get(b['parent'],np.eye(4))
        if name in ('spine','head'):
            w=(local_matrix(key)@p)[:3,:3]
            head=name=='head'
            if standing:
                pitch=(-.11-.063*reach if head else -.213*reach)
                yaw=(.15+.116*reach if head else .114*reach)
            elif book:
                pitch=(-.20+.52*glance if head else .086+.21*glance)
                yaw=(-.15+.976*glance if head else -.21+.425*glance)
            else:
                pitch=(.11*up-.125*start+.168*lower-.124*blink+.227*grin if head else .136+.091*up-.076*start+.07*grin)
                yaw=.198*smooth(t,42.,75.)-.368*smooth(t,76.,95.)+.48*grin if head else .053*grin
            if picture:
                pitch=.416 if head else .298
                yaw=.44 if head else .218
            w=w@matrix(Z,pitch)@matrix(Y,yaw)
            key['q']=quaternion((w@np.linalg.inv(p[:3,:3]))/np.array(key['s'])[:,None])
        if name.startswith('foot') and not standing:
            # Fold the toes back far enough for the lacquered sandals to
            # touch the raised tatami instead of continuing through it.
            basis=b['bind'][:3,:3]@matrix(Z,-2.086)
            key['q']=quaternion((basis@np.linalg.inv(p[:3,:3]))/np.array(key['s'])[:,None])
        if name.startswith('upper'):
            side=name[-1]
            s=1. if side=='F' else -1.
            hand='hand'+side
            arm=(local_matrix(key)@p)[3,:3]
            if standing:
                lift=reach if s<0 else .0
                x=(.1927-.00082*sin(2.*swing))*cos(swing)+.096
                z=.378-(.1927-.00082*sin(2.*swing))*sin(swing)
                # The hand leaves the rail as it passes the centre.
                goalpos=np.array([(z-.033)/RIG[0],(1.001-.048)/RIG[1],-(x-.013)/RIG[2]])
                goalpos+=np.array([-3.46,1.,-2.36])*letgo
                rest=arm+np.array([3.1,-30.,s*3.6])
                target=rest*(1.-lift)+goalpos*lift
                if s<0:
                    a=min(1.,swing*.79)
                    tilt[hand]=orientation([.24+sin(lift*pi),2.*lift-1.,-.08],
                            [-sin(a)*lift,.04,-cos(a)*lift-.259])
                else:tilt[hand]=np.eye(3)
            elif book:
                if s>0:
                    target=np.array([22.75+.073/(RIG[0]*1.025)-.056+.22*sin(pi*page),47.45+9.44*sin(pi*page)-.42*page,7.96-10.04*cos(pi*page)])
                    target+=(np.array([21.4,42.7,17.])-target)*leave+Y*1.91*sin(pi*leave)
                    tilt[hand]=orientation([1.,-.085,.041],[.034,1.,.16])
                else:
                    target=np.array([27.,42.74,-15.])
                    tilt[hand]=orientation([1.,-.026,.19],[.046,-1.,.013])
            else:
                # Seven fingers on the first two hands. He pauses before
                # letting the final finger open on the word 'one'.
                lift=(.46+.54*smooth(t,43.+(5. if s<0 else .0),63.))* (1.-lower)
                u=smooth(t,53.,74.)
                target=np.array([23.3+1.1*lift, 42.+(3.98 if s>0 else 1.34)*lift+up*1.68,
                                 s*(13.7-6.52*lift+u*2.)])
                tilt[hand]=orientation([1.12-.97*lift,.96*lift-.071,-.22*s],
                    [s*(-.07-.91*lift),s*(1.-lift),.078])
            hands(b,named,arm,target,goal)
        if name in goal:key['q']=quaternion((goal[name]@np.linalg.inv(p))[:3,:3])
        if name.startswith('hand') or name.startswith(FINGERS):
            hand=name.startswith('hand')
            side=name[-1] if hand else name[-2]
            s=1. if side=='F' else -1.
            basis=tilt['hand'+side]
            if not hand:
                finger=FINGERS.index(name[:-2])
                joint=int(name[-1])
                if standing:
                    curl=.31 if s>0 else .356+.30*reach-.24*letgo
                elif book:
                    curl=.18+.041*sin(pi*page)
                else:
                    opening=(50.,57.,64.,71.,78.) if s>0 else (300.,85.,92.,114.,300.)
                    n=smooth(t,opening[finger],opening[finger]+5.)
                    curl=.127+(.941-.876*n)*smooth(t,33.,48.)*(1.-lower)+.143*lower
                a=(.95,1.36,.90)
                rot=s*sum(a[:joint])*curl
                if finger==0:
                    basis=matrix(Y,.41*s*curl)@matrix(X,s*curl*.516*joint)@basis
                else:
                    basis=matrix(X,rot)@matrix(Z,(2.26-finger)*.054*(1.-curl))@basis
            angle=b['bind'][:3,:3]@basis
            key['q']=quaternion((angle@np.linalg.inv(p[:3,:3]))/np.array(key['s'])[:,None])
        w=world[b["id"]]=local_matrix(key)@p
        assert np.isfinite(w).all(),(name,t)
        keys.append(key)
    return keys

def motion():
    with TemporaryDirectory()as folder:
        path=Path(folder)/'town.mot'
        path.write_bytes(read('resource/native_chara/town.mot'))
        parts=load(path)["parts"]
    tracks=[[]for b in parts]
    for f in range(475):
        keys=frame(parts,201,True) if f==474 else frame(parts,f)
        for track,pose in zip(tracks,keys):
            if track and pose['q']@track[-1]['q']<0:pose['q']=-pose['q']
            track.append(pose)
    return motion_bytes(parts,tracks)

def build(out):
    (out/'kitsuki_count.mot').write_bytes(motion())

if __name__=='__main__':build(PROJECT/'resource/native_environment')
