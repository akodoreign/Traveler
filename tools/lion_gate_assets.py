"""Haruki's bows, Shizue's steps and physical props at Hiruto's gate."""
from math import pi, sin, cos, sqrt
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from lion_wood import lathe
from river_charge_assets import art
from drop_soup_motion import matrix, smooth, quaternion, local_matrix
from foe_fidgets import motion_bytes
from human_fit import motion
from kitsuki_hands import X,Y,Z,orientation,FINGERS
from quarry_motion import blend
from root_walk import legs
from ushimo_motion import hands


SHIZUE=.01125*np.array([1.005*1.045,.9265,1.035*1.045])
HARUKI=.01125*np.array([.955,.9715,.955])

# World distance from z14.745 and height above the flagstones. Each stair has
# a short tread and a 25 cm rise. Close the feet on each before stepping again.
LANDINGS=((0.,.4981),(.265,.2482),(.265,.2482),(.538,0.),(.538,0.),(.833,0.),(1.135,0.),(1.135,0.))


def downstep(index,t,side):
    moving=1 if index%2==0 else -1
    k=index+1 if side==moving else index
    last=max(0,k-2)
    start=np.array(LANDINGS[last])
    stop=np.array(LANDINGS[k])
    if side!=moving:
        return stop
    u=smooth(t,.08,.81)
    v=smooth(t,.53,1.) if stop[1]<start[1] else u
    point=start+(stop-start)*np.array([u,v])
    point[1]+=(.038 if stop[1]<start[1] else .071)*sin(pi*t)**2
    return point


def stance(t):
    index=int(min(6,t))
    u=t-index
    a=downstep(index,u,1)
    b=downstep(index,u,-1)
    forward=(a[0]+b[0])*.5
    height=LANDINGS[index][1]
    floor=height+(LANDINGS[index+1][1]-height)*smooth(u,.08,.96)
    cap=min(y+SHIZUE[1]*(8.+sqrt(51.9**2-((x-forward)/SHIZUE[0])**2-3.7**2)) for x,y in (a,b))
    hip=min(cap,floor+.604+.016*cos(pi*t)*(1.-smooth(t,6.,7.))+.013*smooth(t,6.,7.))-.008*sin(pi*t)**2
    return forward,hip,a,b

def steps(parts,f):
    t=f/12.
    forward,hip,near,far=stance(t)
    name={b['name']:b for b in parts}
    gmat={}
    solve={}
    keys=[]
    for b in parts:
        n=b['name']
        base=b['keys'][2186]
        key=blend(base,base,0.)
        parent=gmat.get(b['parent'],np.eye(4))
        side=1 if n.endswith('F') else -1
        if n in ('pelvis','sheathed'):
            key['p'][:]=[forward/SHIZUE[0],hip/SHIZUE[1],-1.4*sin(pi*t)]
        if n.startswith('thigh'):
            p=(local_matrix(key)@parent)[3,:3]
            x,y=near if side>0 else far
            ankle=np.array([x/SHIZUE[0],6.+y/SHIZUE[1],side*8.])
            legs(b,name,p,ankle,solve,side,0.)
        if n.startswith('upper'):
            p=(local_matrix(key)@parent)[3,:3]
            goal=np.array([forward/SHIZUE[0]+6.+6.*side*cos(pi*t),hip/SHIZUE[1]+3.,side*17.])
            hands(b,name,p,goal,solve)
        if n in solve:
            key['q']=quaternion((solve[n]@np.linalg.inv(parent))[:3,:3])
        if n=='head':
            tilt=-.195*smooth(t,0.,1.)*(1.-smooth(t,4.,6.))
            key['q']=quaternion(b['bind'][:3,:3]@matrix(Z,tilt)@np.linalg.inv(parent[:3,:3]))
        gmat[b['id']]=local_matrix(key)@parent
        keys.append(key)
    return keys,gmat

def bow_angle(f):
    def pulse(a,b,c,d):
        return smooth(f,a,b)-smooth(f,c,d)
    return (.462*pulse(3.,13.,15.,24.)+.526*pulse(26.,35.,37.,47.)
           +.585*pulse(49.,58.,60.,69.)+.646*pulse(97.,110.,115.,130.))


def bows(parts,f):
    dip=bow_angle(f)
    look=smooth(f,72.,83.)-smooth(f,89.,99.)
    slip=smooth(f,65.,72.)
    pull=smooth(f,73.,93.)
    name={b['name']:b for b in parts}
    gmat={}
    solve={}
    keys=[]
    for b in parts:
        n=b['name']
        base=b['keys'][2186]
        key=blend(base,base,0.)
        parent=gmat.get(b['parent'],np.eye(4))
        if n=='spine' or n=='head':
            angle=-dip if n=='spine' else -.29*dip-.376*look
            raw=(local_matrix(key)@parent)[:3,:3]
            key['q']=quaternion(raw@matrix(Z,angle)@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            right=n.endswith('N')
            p=(local_matrix(key)@parent)[3,:3]
            goal=(np.array([14.+4.*slip-12.*pull+dip*12.,76.-dip*11.-6.*pull,-19.])
                  if right else np.array([11.+dip*10.,65.-dip*7.,15.]))
            hands(b,name,p,goal,solve)
        if n in solve:
            key['q']=quaternion((solve[n]@np.linalg.inv(parent))[:3,:3])
        if n=='handN' or (n.startswith(FINGERS) and n[-2]=='N'):
            r=orientation([1.,.0,.0],[0.,0.,1.])@matrix(Z,-.95*pull)
            if n!='handN':
                curl=.146 if n.startswith('thumb') else .563-.449*slip+.106*pull
                r=matrix(X,-curl*int(n[-1]))@r
            key['q']=quaternion(b['bind'][:3,:3]@r@np.linalg.inv(parent[:3,:3]))
        gmat[b['id']]=local_matrix(key)@parent
        keys.append(key)
    return keys,gmat


def objects(dst):
    wood=(96,40,25)
    cord=(189,35,31)
    brass=(242,167,67)
    paper=(253,229,179)
    scroll=Mesh()
    lathe(scroll,[(0.,-.153),(.013,-.153),(.016,-.15),(.016,-.136),(.009,-.135),
        (.009,-.111),(.0192,-.11),(.0192,.11),(.009,.111),(.009,.135),(.016,.136),
        (.016,.15),(.013,.153),(0.,.153)],
        [wood,brass,wood,wood,wood,paper,paper,paper,wood,wood,wood,brass,wood],20)
    for y in (-.102,.081):
        for offset,colour in ((0.,brass),(.003,cord),(.008,cord),(.013,brass)):
            scroll.tube("ink",(0.,y+offset,0.),(0.,y+offset+.004,0.),.0202,20,col=colour)
    art(dst,"embassy_scroll",scroll)

    pole=Mesh()
    def rod(x,y,z,a,b,c,r,tint):
        pole.tube("ink",(x,y,z),(a,b,c),r,12,col=tint)
    rod(0.,-.14,0.,0.,1.581,0.,.015,wood)
    rod(-.257,1.516,-.011,.257,1.516,-.011,.015,wood)
    rod(0.,1.548,0.,0.,1.591,0.,.022,brass)
    for sign in (-1,1):
        rod(.236*sign,1.516,-.011,.264*sign,1.516,-.011,.019,brass)
    # Two tied crosspieces run from the standard to the back plate. They
    # also separate the silk from the rear brim of the archer's hat.
    for y in (-.03,.222):
        rod(0.,y,0.,0.,y,.232,.019,wood)
        rod(0.,y-.036,0.,0.,y+.036,0.,.024,cord)
    art(dst,"embassy_mast",pole)


def build(root):
    dst=Path(root)/"resource/native_environment"
    dst.mkdir(exist_ok=True,parents=True)
    objects(dst)
    parts=motion("native_chara/town")
    tracks=[[] for _ in parts]
    # f0..84 descending the stoop, 85..215 three bows, a slip and a deeper bow.
    for action,count in ((steps,85),(bows,131)):
        for f in range(count):
            pose,_=action(parts,f)
            for track,k in zip(tracks,pose):
                if track and track[-1]["q"]@k["q"]<0:
                    k["q"]=-k["q"]
                track.append(k)
    (dst/"embassy_gate.mot").write_bytes(motion_bytes(parts,tracks))


if __name__=="__main__":
    build(sys.argv[1])
