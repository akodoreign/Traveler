"""A sleeve pulled twice, then a rice cake balanced on a small palm."""
from math import sin, pi
from pathlib import Path
import sys

import numpy as np

from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from foe_fidgets import motion_bytes
from human_fit import motion
from kitsuki_hands import X, Y, Z, FINGERS, orientation
from ushimo_motion import hands
from valley_hands import turn
from borders.mesh import Mesh, smdl, pm
from court_frames import TEX
from valley_dishes import GREEN, lathe
from payroll_props import precise


COUNT = 236
SCALE = .01125 * np.array([[1.14,1.0959,1.075], [1.015,.799,1.015],
                         [1.14,1.0959,1.075], [.955,1.036,.955]])
WIDTH = np.array([[1.14,1.,1.14], [1.,1.,1.]]*2)
CENTRE = np.array([[0.,0.,0.], [.129,.004,.638], [0.,0.,0.], [0.,.004,.70]])
FORWARD = np.array([[1.,1.,1.], [-1.,1.,-1.]]*2)


def lerp(a,b,u):
    return np.array(a)*(1.-u)+np.array(b)*u


def cake(f):
    # Keep the under-leaf in her hand when the rice is gone.
    offer = smooth(f,116,149)
    arc = 4.*offer*(1.-offer)
    p = lerp([-.047,.984,.307], [.266,.823,.318], offer)+[.057*arc,.209*arc,.058*arc]
    carry = smooth(f,177,199)
    settle = smooth(f,205,227)
    return lerp(p,[.135,.914,.514],carry)+[.047*settle,-.183*settle,-.081*settle]


def tuning(f):
    front, take = smooth(f,8,43), smooth(f,56,88)
    return np.array([.0, .898+.088*front-.084*take, .494-.144*front-.131*take])


def hand(f,j,s):
    # World x right, y up, z down the road. Normal along signed palm Z.
    if j>=2:
        giver = j==3
        side = -1 if giver else 1
        rest = CENTRE[j]+np.array([.202 if s=="N" else -.208,.745,.115])*FORWARD[j]
        rot = orientation([.424,-.83,-.073], [.0,.0,1.])
        if s=="F":
            return rest,rot,.124
        u = 1.-smooth(f,53,83) if giver else smooth(f,6,42)
        target = tuning(min(f,56) if giver else max(f,43))+[side*.104,-.0444 if giver else -.033,0.]
        pos = lerp(rest,target,u)
        pos[1] -= .082*u*(1-u)*4
        return pos,turn(rot,orientation([1.,.0,.0],[.0,1.,.0]),u),.198
    sign = 1. if s=="N" else -1.
    pull = sum(sin(pi*smooth(f,a,b))**2 for a,b in ((15,31),(31,47)))
    pluck = smooth(f,0,15)*(1.-smooth(f,47,71))
    draw = smooth(f,90,116)
    grip = .121
    if not j and s=="F":
        # Show an empty hand, then let the opposite fingers reach the cuff.
        d = draw*(1.-smooth(f,121,153))
        p = lerp([-.252,.783,.136],[.078,.953,.301],d)
        rot = orientation([.254+.701*d,-.85+.87*d,.408], [0.,-1.,.12])
        return p,rot,.148
    if not j:
        p = np.array([.29+.007*pull,.824-.029*pull,.330+.038*pull])
        rest = orientation([.62,-.77,.075],[0.,.18,1.])
        rot = turn(rest,orientation([1.,-.08,.009],[0.,-1.,0.]),draw)
        carry = cake(min(f,177))+[0.,.055,0.]
        p = lerp(p,carry,draw)
        away = smooth(f,153,177)
        p = lerp(p,[.288,.828,.159],away)+np.array([.056,.128,.0])*4*away*(1-away)
        return p,turn(rot,rest,away),.153+.085*(draw-away)
    if s=="N":
        return np.array([-.047,.596,.502]),orientation([.54,-.82,.0],[0.,.01,1.]),grip
    # Catch the top of the light cuff rather than the extended wrist.
    touch = [.313+.007*pull,.993-.012*pull,.285+.038*pull]
    wait = np.array([.325,.642,.5])
    p = lerp(wait,touch,pluck)
    up = smooth(f,47,71)
    p = lerp(p,cake(max(f,149))-[0.,.03713,-.003],up)
    p[0] += .06*sin(pi*up)
    p[1] -= .022*sin(pi*up)
    rot = turn(orientation([.78,.221,.527],[.17,1.,-.06]),
               orientation([1.,.221,.01],[0.,-1.,-.174]),up)
    return p,rot,grip+.255*pluck+.024*up


def act(parts,j,f):
    named={b['name']:b for b in parts}
    by_id={b['id']:b['bind'] for b in parts}
    goals,targets,angles,mat={},{},{},{}
    for side in ('N','F'):
        contact,rot,curl=hand(f,j,side)
        local=(contact-CENTRE[j])*FORWARD[j]
        v=local[[2,1,0]]*[1,1,-1]
        targets[side]=(v/SCALE[j]-np.array([0.,-5.,0.])@rot)/WIDTH[j]
        angles[side]=rot,curl
    keys=[]
    look=smooth(f,3,29)
    dip=smooth(f,83,111)-smooth(f,117,142)
    sing=smooth(f,204,214)*sin((f-204)*pi/10.)
    for b in parts:
        n=b['name']
        parent=mat.get(b['parent'],np.eye(4))
        m=b['bind']@np.linalg.inv(by_id.get(b['parent'],np.eye(4)))
        scale=np.sign(b['keys'][0]['s'])
        k=dict(p=m[3,:3].copy(),s=scale,q=quaternion(m[:3,:3]/scale[:,None]))
        if n in ('spine','head'):
            if j>=2:
                nod = sin(pi*smooth(f,51,86))
                pitch, yaw = (-.085,.0) if n=='spine' else (-.095-.186*nod,.025)
            elif j:
                pitch,yaw=(-.029,.0) if n=='spine' else (.311-.378*smooth(f,90,140)+.024*sing,.079*sing-.056)
            else:
                pitch,yaw=(-.129-.08*look-.114*dip,.056) if n=='spine' else (-.037-.325*look-.177*dip,.19*look-.325*dip)
            r=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            k['q']=quaternion(r@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            s=n[-1]
            hands(b,named,(local_matrix(k)@parent)[3,:3],targets[s],goals)
        if n in goals:
            k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            s=n[-1] if n.startswith('hand') else n[-2]
            r,curl=angles[s]
            if n.startswith(FINGERS):
                r=matrix(X,(-1. if s=='N' else 1.)*curl*int(n[-1]))@r
            k['q']=quaternion(b['bind'][:3,:3]@r@np.linalg.inv(parent[:3,:3]))
        mat[b['id']]=local_matrix(k)@parent
        keys.append(k)
    errors=[np.linalg.norm((mat[named['hand'+s]['id']][3,:3]-v)*SCALE[j]*WIDTH[j])
            for s,v in targets.items()]
    return keys,max(errors)


def build(overlay):
    folder=Path(overlay)/'resource/native_environment'
    folder.mkdir(parents=True,exist_ok=True)
    def save(name,g):
        data,lo,hi=smdl(precise(g),["ink"])
        (folder/(name+".mdl")).write_bytes(data)
        desc=pm(name,lo,hi,[("ink",.72,TEX["ink"])])
        (folder/(name+".pm")).write_bytes(desc.encode())
    parts=motion('native_chara/town')
    tracks=[[] for b in parts]
    for j in range(4):
        errors=[]
        for f in range(COUNT if j<2 else 96):
            ks,miss=act(parts,j,f)
            errors.append((float(miss),f))
            for track,k in zip(tracks,ks):
                if track and track[-1]['q']@k['q']<0:
                    k['q']=-k['q']
                track.append(k)
        print('wrist error',j,max(errors))
        assert max(errors)[0]<.001
    (folder/'shahai_sleeve.mot').write_bytes(motion_bytes(parts,tracks))
    # Keep the same green wrapping as the cake carried below the banquet table.
    leaf=Mesh()
    lathe(leaf,[(0.,-.019),(.035,-.019),(.043,-.016),(.045,-.011),
                (.045,.003),(.041,.0),(.035,-.012),(0.,-.014)],
          [GREEN,GREEN,(68,124,52),(96,146,61),GREEN,(114,151,76),GREEN],24)
    save('shahai_leaf',leaf)
    fork=Mesh()
    def rod(start,end,r,tint):
        fork.tube("ink",np.array(start),np.array(end),r,12,col=tint)
    iron=(106,126,151)
    rod([-.171,0.,0.],[.009,0.,0.],.012,iron)
    for x in (-.161,-.028,-.014):
        rod([x,0.,0.],[x+.007,0.,0.],.0133,(194,172,103))
    for side in (-1.,1.):
        rod([.0,0.,0.],[.032,0.,side*.029],.011,iron)
        rod([.029,0.,side*.029],[.158,0.,side*.029],.009,(164,181,195))
    save('shahai_fork',fork)


if __name__=='__main__':
    build(sys.argv[1])
