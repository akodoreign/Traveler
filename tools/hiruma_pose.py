"""Hands for Natsuko's map, the four memorial tablets and the returned blade."""
from math import pi, sin, cos
from pathlib import Path
import sys
import numpy as np
from desk_pose import desk_keys
from drop_soup_motion import smooth, matrix, quaternion, local_matrix
from foe_fidgets import motion_bytes
from hiruma_props import HOME
from human_fit import motion
from kitsuki_hands import X, Y, Z, FINGERS, orientation
from ushimo_motion import hands

SCALE = .01125*np.array([.99,1.1483,1.025])
WIDTH = np.array([1.075,1.,1.075])
NEAR = .460
LAST = 680


def point(*v):
    return np.array(v, float)


def arc(a,b,u,r=.0):
    return a+(b-a)*u+4.*r*u*(1.-u)*Y


def scroll(f):
    # Follow the oilskin up from the open pack, then separate the two handles.
    u=smooth(f,26.,66.)
    spread=smooth(f,71.,127.)
    return arc(point(.31,.426,-.061),point(0.,.49,.36),u,.176),.03+.181*spread


def tablet(f,i):
    u=smooth(f,180.+43*i,205.+43*i)
    angle=(1.-u)*pi*.5
    return point((i-1.5)*.103,.460+.018*sin(angle),.451),angle


def blade(f):
    return point(-.143,.497+.178*smooth(f,382.,424.),.355), pi*smooth(f,432.,481.)


def coal(f):
    rest=point(.186,.468,.319)
    if f<548:
        return arc(rest,point(HOME[0][0],.468,HOME[0][1]),smooth(f,520.,548.),.072)
    if f>=620:
        return arc(point(HOME[-1][0],.468,HOME[-1][1]),rest,smooth(f,620.,650.),.07)
    i=int((f-548)//18)
    a,b=HOME[i:i+2]
    return arc(point(a[0],.468,a[1]),point(b[0],.468,b[1]),(f-548-i*18)/18.)


def palm(f,side):
    n=side=="N"
    sign=1 if n else -1
    rest=point(sign*.185,NEAR+.004,.291)
    if f<=159:
        c,w=scroll(f)
        if n:
            grab=c+point(w,.029,.0)
            return arc(point(.184,.391,.154),grab,smooth(f,0.,21.),.079)
        grab=point(-w,.519,.36)
        return arc(rest,grab,smooth(f,29.,64.),.139)
    if f<360:
        home=point(sign*.223,NEAR+.006,.331)
        for i in ([2,3] if n else [0,1]):
            t=f-180.-43.*i
            if not -17.<=t<=43.:continue
            a,v=tablet(f,i)
            p=a+point(0.,.124*cos(v)+.015*sin(v),-.124*sin(v)-.015*cos(v))
            if t<0:return arc(home,p,smooth(t,-17.,0.),.091)
            if t<25:return p
            if i in (0,2):
                home=point((i-.5)*.103,.493,.327)
            return arc(p,home,smooth(t,25.,43.),.127)
        return home
    if f<500:
        a,_=blade(f)
        p=a+point(.267 if n else .0,.005 if n else .014,0.)
        return arc(rest,p,smooth(f,360.,380.),.084)
    if not n:return point(-.211,.519,.36)
    a=coal(f)+point(0.,.09,-.063)
    return a+Y*(.077*(1.-smooth(f,500.,518.))+.082*smooth(f,651.,668.))


def pose(parts,f,errors):
    named={b["name"]:b for b in parts}
    mat,goals,targets,angles={},{},{},{}
    for side in ("N","F"):
        n=side=="N"
        p=palm(f,side)
        sign=1 if n else -1
        pinch=1. if f>=500 and n else 0.
        tilt=.0
        if 160<=f<360:
            for i in ([2,3] if n else [0,1]):
                t=f-180.-43.*i
                tilt+=smooth(t,0.,25.)*(1.-smooth(t,25.,42.))
        rot=orientation([.97,-.24,.0],[0.,-1.,0.]) @ matrix(X,.131*sign) @ matrix(Z,-.88*tilt)
        grip=point(.81,-8.05,-.149*sign)
        if pinch:
            rot=np.array([Y,-X,Z])
            grip=point(.03,-4.8332,3.5188)
        else:
            p+=point(0.,.014,-.0075)
        targets[side]=(point(p[2],p[1],-p[0])/SCALE-grip@rot)/WIDTH
        angles[side]=(rot,pinch)
    turn=smooth(f,134.,156.) if f<160 else smooth(f,470.,497.) if 360<=f<500 else 0.
    bow=sin(pi*smooth(f,341.,359.)) if 341<=f<360 else 0.
    gaze=(smooth(f,650.,678.) if f>=500 else 0.)
    keys=[]
    for b,k in desk_keys(parts,lift=9.):
        name=b["name"]
        parent=mat.get(b["parent"],np.eye(4))
        if name in ("spine","head"):
            head=name=="head"
            yaw=.57*turn if head else .14*turn
            pitch=(-.222+.41*turn+.49*gaze-.17*bow if head else -.084+.098*turn+.118*gaze-.102*bow)
            axes=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            k["q"]=quaternion(axes@np.linalg.inv(parent[:3,:3]))
        if name.startswith("foot"):
            k["q"]=quaternion(b["bind"][:3,:3]@matrix(Z,-1.976)@np.linalg.inv(parent[:3,:3]))
        if name.startswith("upper"):
            side=name[-1]
            arm=(local_matrix(k)@parent)[3,:3]
            hands(b,named,arm,targets[side],goals)
            fore=goals["fore"+side]
            fore[:3,:3]=fore[:3,:3]@matrix(targets[side]-fore[3,:3],-.93 if side=="N" else .93)
        if name in goals:k["q"]=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            side=name[-1] if name.startswith("hand") else name[-2]
            r,pinch=angles[side]
            if name.startswith(FINGERS):
                j=int(name[-1])
                curl=.118 if name.startswith(("ring","little")) else .077
                grasp=.3986 if name.startswith("thumb") else .6036 if name.startswith("index") else .735
                r=matrix(X,(-1. if side=="N" else 1.)*(pinch*grasp+(1.-pinch)*curl)*j)@r
            k["q"]=quaternion(b["bind"][:3,:3]@r@np.linalg.inv(parent[:3,:3]))
        mat[b["id"]]=local_matrix(k)@parent
        if name.startswith("hand"):
            delta=(mat[b["id"]][3,:3]-targets[side])*SCALE*WIDTH
            errors.append((float(np.linalg.norm(delta)),f,side))
        keys.append(k)
    return keys


def build(overlay):
    parts=motion("native_chara/town")
    tracks=[[] for _ in parts]
    errors=[]
    for f in range(LAST+1):
        for track,k in zip(tracks,pose(parts,f,errors)):
            if track and track[-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            track.append(k)
    for start,end in [(0,159),(160,359),(360,499),(500,680)]:
        print(start,end,max(t for t in errors if start<=t[1]<=end))
    assert max(errors)[0] < .001, max(errors)
    folder=Path(overlay)/"resource/native_environment"
    folder.mkdir(parents=True,exist_ok=True)
    (folder/"heir_hands.mot").write_bytes(motion_bytes(parts,tracks))
    return errors


if __name__=="__main__":
    build(sys.argv[1])
