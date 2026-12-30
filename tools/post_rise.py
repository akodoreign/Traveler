"""Climb the fitted Cove Fort lookout. Hands change rails while the opposite foot bears weight."""
from math import sqrt,cos,sin,pi
import numpy as np
from court_frames import PROJECT
from drop_soup_motion import aim,unit,matrix,quaternion,smooth,local_matrix
from foe_fidgets import motion_bytes
from harbour_hands import SCALE,WIDTH
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from quarry_motion import blend
from ushimo_motion import hands
from valley_hands import rig

# World Z 17.171..17.275, X 48.590/49.110. The cross pieces top out at
# 2.607 and 4.887. The wheel of the foot stays at the side of each upright.
STEP=.228
FRAMES=161
COUNT=187
LIFT=2.158


def stride(s,side):
    start=int(s)
    swing=1 if start%2==0 else -1
    if side!=swing:return float(start),0.
    u=s-start
    return start-1.+2.*smooth(u,.04,.91),sin(pi*u)**2


def reach(i,s,side,item):
    step,free=stride(s,side)
    hi=smooth(step,8.,9.)
    # Change from a vertical grip on the ladder to the rim of the platform.
    y=1.123+STEP*min(9.,step)+hi*.008-STEP*s
    x=.349+.040*hi+.022*(smooth(step,7.,8.)-hi)-.071*free
    z=side*(.246-.045*hi+.022*free)
    target=np.array([x,y,z])*(1.-item)+item*np.array([.510,5.347-LIFT-STEP*10.,side*.128])
    axis=np.array([.99,.14*(1.-hi)-.12*item,0.])
    flip=side*(1.-hi)
    turn=orientation(axis,[-.12,-.12-hi,-flip])
    along=np.array([.18,-4.88-2.*hi,.068*side])
    scale=SCALE[i]*[WIDTH[i],1.,WIDTH[i]]
    return target/scale-along@turn,turn,.54-.46*hi-.245*free


def brace(b,bones,hip,ankle,out,side):
    shin=bones["shin"+b["name"][-1]]
    foot=bones["foot"+b["name"][-1]]
    a=np.linalg.norm(shin["bind"][3,:3]-b["bind"][3,:3])
    c=np.linalg.norm(foot["bind"][3,:3]-shin["bind"][3,:3])
    axis=unit(ankle-hip)
    length=np.clip(np.linalg.norm(ankle-hip),abs(a-c)+.02,a+c-.022)
    flat=(a*a+length*length-c*c)/(2*length)
    guide=np.array([.79,.40,side*.77])
    pole=unit(guide-axis*(guide@axis))
    knee=hip+axis*flat+pole*sqrt(a*a-flat*flat)
    out[b["name"]]=aim(b,shin,hip,knee)
    out[shin["name"]]=aim(shin,foot,knee,hip+axis*length)
    out[foot["name"]]=foot["bind"].copy()


def pose(parts,i,f):
    s=min(f/16.,10.)
    item=smooth(f,163,186)
    scale=SCALE[i]*[WIDTH[i],1.,WIDTH[i]]
    goals={};keys=[];world={}
    bones={b["name"]:b for b in parts}
    grips={k:reach(i,s,side,item)for k,side in (("F",1),("N",-1))}
    shift=.028*cos(pi*s)*(1.-smooth(s,8.,10.))
    h=.591+.012*cos(2*pi*s)+.025*item+.046*(smooth(s,7.,8.)-smooth(s,9.,10.))
    for b in parts:
        name=b['name']
        k=blend(b['keys'][2186],b['keys'][2186],0.)
        parent=world.get(b['parent'],np.eye(4))
        if name in ("pelvis","sheathed"):
            k['p'][:]=[.022+.035*item,h,shift]/scale
        if name in ("spine","head"):
            nod=.266-.629*smooth(s,7.3,9.9)-.17*item if name=="head" else -.125-.146*item
            rot=(local_matrix(k)@parent)[:3,:3]@matrix(Z,nod)
            k['q']=quaternion(rot@np.linalg.inv(parent[:3,:3]))
        if name.startswith(("thigh","upper")):
            start=(local_matrix(k)@parent)[3,:3]
            side=1 if name[-1]=='F' else -1
            if name.startswith("thigh"):
                step,free=stride(s,-side)
                y=2.607-LIFT+STEP*(step-s)+5.89*scale[1]
                z=side*(.229+.046*free)
                target=np.array([.187-.073*free,y,z])/scale
                brace(b,bones,start,target,goals,side)
            else:
                hands(b,bones,start,grips[name[-1]][0],goals)
        if name in goals:
            k['q']=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
        if name.startswith(('hand',)+FINGERS):
            hand=name[-1] if name.startswith("hand") else name[-2]
            _,rot,curl=grips[hand]
            if name.startswith(FINGERS):
                sign=1. if hand=='F'else -1.
                rot=matrix(X,(.56 if name.startswith("thumb")else 1.)*curl*int(name[-1])*sign)@rot
            k['q']=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        if name.startswith(("skirt0a","skirt1a","skirt7a")):
            k['q']=quaternion(local_matrix(k)[:3,:3]@matrix(Z,1.16+.14*cos(pi*s)))
        world[b['id']]=local_matrix(k)@parent
        keys.append(k)
    return keys


def files():
    return ['cove_posts.mot']


def build(root):
    parts=rig("native_chara/town")
    tracks=[[]for b in parts]
    for i in range(1,9):
        for f in range(COUNT):
            for tr,k in zip(tracks,pose(parts,i,f)):
                if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
                tr.append(k)
    (root/'cove_posts.mot').write_bytes(motion_bytes(parts,tracks))


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
