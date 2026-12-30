"""Shinomen rescue. Rope around both shoulders and a small work knife."""
from math import sin,cos,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box,precise
from quarry_motion import blend
from ushimo_motion import hands

FIBER=(171,110,59)
SUN=(239,190,103)
BARK=(120,71,42)


def rope(g,points,width=.012,finish=FIBER):
    # A single winding, light falling on the upper strand of the twist.
    for i,(p,q) in enumerate(zip(points,points[1:])):
        line(g,p,q,width,finish)
        a=np.array(p)
        b=np.array(q)
        axis=(b-a)/np.linalg.norm(b-a)
        normal=np.cross(axis,[0.,1.,0.])
        if np.linalg.norm(normal)<1e-5:
            normal=np.cross(axis,[0.,0.,1.])
        normal/=np.linalg.norm(normal)
        side=np.cross(axis,normal)
        steps=max(2,round(np.linalg.norm(b-a)/.009))
        for j in range(steps):
            def tuck(k):
                u=6.283*(i+k/5.)
                return a+(b-a)*k/steps+.73*width*(cos(u)*side+sin(u)*normal)
            line(g,tuck(j),tuck(j+1),width*.31,SUN)


def bound():
    g=Mesh()
    for i in (-1,0,1):
        path=[]
        for j in range(43):
            a=2.*pi*j/42.
            x=.296*cos(a)-.022
            z=.176*sin(a)+.006
            path.append((x,.698+.021*i+.021*cos(a),z))
        rope(g,path,.0115,FIBER if i else BARK)
    return g


def square():
    g=Mesh()
    for j in (-1,0,1):
        y=.697+.025*j
        rope(g,[(.362,y,.236),(.352,y,.207),(.352,y,-.21),(.365,y,-.247),
                (.396,y,-.261),(.823,y,-.261),(.855,y,-.238),(.869,y,-.21),
                (.869,y,.215),(.855,y,.25),(.824,y,.264),(.396,y,.264),(.362,y,.236)])
    return g


def tether():
    g=Mesh()
    for k in (-1,1):
        rope(g,[(.183,.719,.126),(.239,.701+k*.011,.207),(.296,.697+k*.012,.271),
                (.348,.697+k*.012,.269),(.409,.697+k*.016,.261)],.013)
    for j in range(4):
        x=.216+.008*j
        rope(g,[(x,.704+.027*cos(pi*k/7.),.191+.028*sin(pi*k/7.)) for k in range(15)],.009,BARK)
    return g


def severed():
    g=Mesh()
    for i in range(2):
        rope(g,[(.43,.697+i*.02,.263),(.377,.69,.271),(.352,.656,.28),
                (.347,.559,.283),(.356+.013*i,.475,.309),(.329+.026*i,.384+.047*i,.323)])
    return g


def end():
    g=Mesh()
    for i in (0,1):
        rope(g,[(.14+.322*cos(pi*j/17.),.016+.022*i,.123+.208*sin(pi*j/17.))for j in range(33)],.012)
    return g


def knife():
    g=Mesh()
    line(g,(-.073,0.,0.),(.058,0.,0.),.0147,(61,47,39))
    for i in range(7):
        p=-.064+.017*i
        line(g,(p,0.,0.),(p+.005,0.,0.),.016,BARK)
    line(g,(.058,0.,0.),(.073,0.,0.),.026,(221,169,91))
    edge=[(.072,-.009,0.),(.266,-.008,0.),(.291,.007,0.),(.073,.013,0.)]
    for s in (-1,1):
        for i in range(3):
            a=edge[i]
            b=edge[i+1]
            c=(.143,.002,.003*s)
            g.tris("ink",[a,b,c],[(0,1,2) if s>0 else(2,1,0)],[(.5,.5)]*3,
                   (239,244,245) if i==0 else (130,152,165))
    return g


FORMS={"bindings":bound,"turn":square,"knot":tether,"loose":severed,"discarded":end,"knife":knife}


def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for i in range(240):
        shot,step=divmod(i,60)
        t=smooth(step,1,56)
        pulse=sin(pi*t)
        bend=.071+.036*pulse
        turn=0.
        wrist=lambda s:(8.,62.+pulse,14.*s)
        if shot==1:
            bend=.084*t
            turn=.473*pulse
            wrist=lambda s:(14.+16.*t,67.+14.*t,7.) if s>0 else (6.,60.,-13.)
        if shot>=2:
            u=t if shot==2 else 1.
            v=smooth(step,6,33) if shot==3 else 0.
            away=smooth(step,35,57) if shot==3 else 0.
            bend=(.319+.071*v)*u-.317*away
            wrist=lambda s:(9.+22.*u-24.*away,62.+12.*u-15.*v+2.*away,-13.+1.*u) if s<0 else (
                8.+14.*u,61.+7.*u-5.*v,14.*s)
        world,out={},{}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            if name in ("spine","head"):
                r=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),-bend*(.33 if name=="head"else .67))
                if name=="head":r=r@matrix(np.array([0.,1.,0.]),turn)
                key["q"]=quaternion(r@np.linalg.inv(p[:3,:3])/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1. if name[-1]=="F"else -1.
                origin=(local_matrix(key)@p)[3,:3]
                hands(b,named,origin,np.array(wrist(side)),out)
            if name in out:key["q"]=quaternion((out[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


def build(root):
    for tag,fn in FORMS.items():
        save(root,"shinomen_"+tag,precise(fn()))
    write(root/"shinomen_hands.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
