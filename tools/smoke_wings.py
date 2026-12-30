"""Two rising coils of dense ink, fraying tips and an open-armed ascent."""
from math import cos,sin,sqrt,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import local_matrix,matrix,quaternion,smooth,unit
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import precise
from quarry_motion import blend
from ushimo_motion import hands

def coil(g,side,path,radius,steps,mist):
    # Continuous rings with asymmetric bulges around a curved centreline.
    pts=np.array([path(i/steps)for i in range(steps+1)])
    prev=None
    rim=(125,105,157)if mist else(64,52,86)
    low=(40,31,61)if mist else(22,17,37)
    for i,p in enumerate(pts):
        u=i/steps
        v=unit(pts[min(i+1,steps)]-pts[max(i-1,0)])
        n=unit(np.cross(v,[0.,0.,1.]))
        b=np.cross(v,n)
        ring=[]
        for j in range(11):
            a=j*2*pi/11
            d=cos(a)*n+sin(a)*b
            k=radius(u)*(1.+.092*sin(3*a+u*12)+.074*sin(7*a-u*21))
            pt=(p+k*d)*np.array([side,1.,1.])
            ring.append(tuple(pt))
        if prev:
            for j in range(11):
                a=(j-.5)*2*pi/11
                t=max(0.,min(1.,.42+.32*(cos(a)*n[1]+sin(a)*b[1])+.17*u+.055*sin(u*37.+a)))
                tint=tuple(round(x+(y-x)*t)for x,y in zip(low,rim))
                quad=[prev[j-1],prev[j],ring[j],ring[j-1]]
                g.quad("ink",quad if side>0 else quad[::-1],col=tint)
        prev=ring

def wing(side,mist):
    g=Mesh()
    # The two layers open at different speeds, meeting at the shoulder blade.
    for n in range(4 if mist else 6):
        theta=n*(.231 if mist else .222)
        reach=(1.87 if mist else 1.79)-.16*n
        tilt=1.018-theta-.32*mist
        def trail(t):
            roll=t*6.25+.44*n
            return (.044+reach*(t+.079*sin(t*pi)),
                    t*tilt+.134*sin(roll)*t+.065*sin(7*t)+(.018 if mist else .085),
                    .085+.143*t+.061*n+.078*sin(t*10.+n)+(.199 if mist else 0.))
        def size(t):
            return .003+(.034 if mist else .101)*sin(t*pi)**.765*(1.+.37*sin(t*27+n*1.4))
        coil(g,side,trail,size,38,mist)
        cent=trail(.63)
        def wisp(u):
            phi=-pi*.674+u*pi*(1.47+.31*(n%3))
            a=(.335-.264*u)*(1.-.045*n)
            return (cent[0]+.021+a*cos(phi),cent[1]+.116+a*sin(phi),cent[2]-.157+.11*u)
        coil(g,side,wisp,lambda u:.004+(.019 if mist else .054)*sin(pi*u)**.83*(1.-.61*u),29,mist)
    return g

def track():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for _ in parts]
    for i in range(131):
        lift=smooth(i,9,65)
        point=smooth(i,67,112)
        world,out={},{}
        for j,b in enumerate(parts):
            p=world.get(b.get("parent"),np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            if name in ("spine","head"):
                angle=(.087 if name=="spine"else -.228)*lift-.086*point
                r=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),angle)
                key["q"]=quaternion(r@np.linalg.inv(p[:3,:3])/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1. if name.endswith("F")else -1.
                accuse=point if side>0 else .024*point
                target=(7.+4.*lift+17.*accuse,60.+25.*lift-5.*accuse,side*(15.+23.*lift-27.*accuse))
                hands(b,named,(local_matrix(key)@p)[3,:3],np.array(target),out)
            if name in out:key["q"]=quaternion((out[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)

FORMS=["smokeL","smokeR","curlL","curlR"]
def build(root):
    for i,name in enumerate(FORMS):
        save(root,"court_jade_"+name,precise(wing(1. if i%2 else -1.,i>=2)))
    write(root/"court_jade_rise.mot",track())

if __name__=="__main__":build(PROJECT/"resource/native_environment")
