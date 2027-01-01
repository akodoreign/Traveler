"""A single stick scrapes the route shown on the native M203 grade."""
from math import sin,cos,pi
from pathlib import Path
from random import Random
import sys

import numpy as np
from borders.mesh import Mesh,pm,smdl
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from court_frames import TEX
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from human_fit import motion
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from payroll_props import precise

SCALE=.01125*np.array([.96,1.,.96])
FLOOR=2.0126953125
OFFSET=.00488
TILT=.606
GRIP=.246
RADIUS=.0075
LENGTH=.288
N=193
BASE="native_environment/chapel_rite"
# Ground coordinates relative to Ebisu. The drover's right hand sits on
# the west. Draw north from x40.5, west at z10.5, north at x34.5, then
# curl round the glade (x36 z18.5) and add the falling water.
PATH=[
    (0,-.082,.315,-.446),(21,-.089,.075,-.558),(30,-.09,0.,-.59),
    (39,-.090,0.,-.537),(47,-.087,0.,-.485),(54,-.090,0.,-.446),
    (62,-.129,0.,-.443),(68,-.168,0.,-.447),(73,-.198,0.,-.446),
    (80,-.202,0.,-.397),(87,-.198,0.,-.349),(94,-.196,0.,-.320),
    (100,-.179,0.,-.306),(104,-.166,0.,-.301),
    (110,-.158,.034,-.292),(115,-.164,0.,-.271),
    (118,-.184,0.,-.276),(121,-.198,0.,-.297),(124,-.184,0.,-.316),
    (128,-.155,0.,-.320),(132,-.137,0.,-.303),(135,-.14,0.,-.28),
    (138,-.164,0.,-.271),
    (143,-.169,.021,-.258),(146,-.175,0.,-.246),(150,-.175,0.,-.288),
    (154,-.161,.028,-.268),(157,-.158,0.,-.235),(161,-.158,0.,-.292),
    (165,-.141,.026,-.268),(168,-.14,0.,-.248),(172,-.14,0.,-.286),
    (178,-.118,.095,-.296),(192,-.076,.264,-.393)]
PATH=[(f,round(x-.074,6),lift,round(z*.80-.08,6)) for f,x,lift,z in PATH]
HEIGHT=.011


def tip(f):
    for (a,*v),(b,*w) in zip(PATH,PATH[1:]):
        if f<=b:
            t=(f-a)/(b-a)
            if v[1] or w[1]:t=t*t*(3.-2.*t)
            return np.array(v)+(np.array(w)-v)*t+[0.,HEIGHT,0.]


def pose(parts,f):
    by,goals={},{}
    named={b['name']:b for b in parts}
    x,y,z=tip(f)
    lean=smooth(f,0.,27.)-smooth(f,173.,192.)
    sit=.407+.205*smooth(-z,.391,.574)
    turn=matrix(Y,-.42)@matrix(Z,TILT)
    wrist=([-z,y-OFFSET,x]+np.array([0.,GRIP,0.])@matrix(Z,TILT)+[-.0471,0.,-.0362]@turn)/SCALE
    keys=[]
    for b in parts:
        n=b["name"]
        p=by.get(b["parent"],np.eye(4))
        k=dict(b["keys"][43])
        if n in ("spine","head"):
            tilt=-sit*lean if n=="spine" else -.135-.291*lean+.288*smooth(f,173.,192.)
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,tilt)@matrix(Y,.31 if n=='spine' else 0.)
            if n=="head":rot=rot@matrix(Y,.241*lean+.311*smooth(f,175.,189.))
            k["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            s=1. if n[-1]=="F" else -1.
            start=(local_matrix(k)@p)[3,:3]
            target=wrist if s<0. else np.array([.178+.078*lean,.258-.074*lean,.156])/SCALE
            reach(b,named,start,target,goals,[-.76,-.31,s*.72])
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            s=n[-1] if n.startswith("hand") else n[-2]
            rot=orientation([1.,0.,0.],[0.,0.,1.])@turn if s=="N" else orientation([1.,-.44,0.],[0.,1.,0.])
            if n.startswith(FINGERS):
                curl=(1.06 if n.startswith("thumb") else .62) if s=="N" else .157
                rot=matrix(X,(-1. if s=="N" else 1.)*curl*int(n[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(p[:3,:3]))
        by[b["id"]]=local_matrix(k)@p
        keys.append(k)
    err=np.linalg.norm((by[named["handN"]["id"]][3,:3]-wrist)*SCALE)
    return keys,{b["name"]:by[b["id"]] for b in parts},err


def twig():
    g=Mesh()
    for i,(lo,hi,color) in enumerate([
            (0.,.020,(63,39,23)),(.020,.044,(187,133,77)),(.044,.131,(112,70,35)),
            (.131,.209,(140,85,46)),(.209,.284,(129,74,38)),(.284,LENGTH,(199,148,79))]):
        g.tube("ink",(0.,lo,0.),(0.,hi,0.),RADIUS if i else .0051,13,color)
    for i in range(5):
        theta=2*pi*i/5.
        x,z=.0073*sin(theta),.0073*cos(theta)
        g.tube("ink",(x,.051,z),(x,.195,z),.00065,6,(169,117,57))
    g.tube("ink",(0.,.141,0.),(.017,.163,.008),.0038,9,(129,78,39))
    g.tube("ink",(.017,.163,.008),(.018,.164,.008),.0037,9,(205,159,86))
    return g


def soil():
    g=Mesh()
    rnd=Random(322)
    # The wet center is level with the point of the stick. A low bank of
    # pebbles and sedge tapers down to the existing rendered path.
    x,z=-.211,-.411
    # Irregular staggered triangles avoid spokes from the center of the
    # patch. Dark flecks and broken horizontal veins vary across triangles.
    cols,rows=73,56
    pts=[];rgb=[];faces=[]
    for j in range(rows):
        for i in range(cols):
            a=(i-cols*.5+.5*(j%2)+rnd.uniform(-.25,.25))*.0134
            b=(j-rows*.5+rnd.uniform(-.23,.23))*.0134
            rho=((a/.397)**2+(b/.295)**2)**.5
            edge=rho+.051*sin(20*a+9*b)+.041*sin(54*b-7*a)+.037*cos(34*b+16*a)
            # Retain an absolutely level drawing surface under every point.
            blend=smooth(edge,.638,1.024)
            cy=HEIGHT*(1.-blend)+.00052*blend
            if edge>.638:cy+=rnd.uniform(0.,.001)*sin(pi*blend)
            dirt=sin(154*b+6*sin(12*a+5*b))+sin(57*b-26*a)+2.*sin(21*b+11*a)
            raw=np.array([144,100,66])*(1.-blend)+np.array([173,151,97])*blend
            raw+=dirt*2.61+rnd.uniform(-8.,8.)
            rgb.append(raw)
            pts.append((x+a,cy,z+b))
            if i and j and edge<1.038+rnd.uniform(-.032,.032):
                n=len(pts)-1
                if j%2:
                    faces.extend([[n-cols-1,n-1,n-cols],[n-cols,n-1,n]])
                else:
                    faces.extend([[n-cols-1,n-1,n],[n-cols-1,n,n-cols]])
    g.tris("ink",pts,faces,np.zeros((len(pts),2)),col=rgb)
    for i in range(1170):
        a,b=rnd.uniform(-.231,.231),rnd.uniform(-.181,.181)
        if (a/.231)**2+(b/.181)**2>1.:continue
        w=rnd.uniform(.0004,.0031)
        s=rnd.uniform(.21,.71)
        c=rnd.choice([(122,79,46),(168,121,79),(127,91,65),(157,115,73)])
        g.quad("ink",[(x+a+u,HEIGHT+.00029,z+b+v) for u,v in
                      [(-w,.0),(.24*w,s*w),(w,.0),(-.23*w,-.52*s*w)]],col=c)
    for i in range(315):
        a,b=rnd.uniform(-.306,.306),rnd.uniform(-.223,.223)
        rho=(a/.397)**2+(b/.295)**2
        if rho>.59:continue
        r=rnd.uniform(.001,.0034) if rho<.32 else rnd.uniform(.003,.012)
        cy=HEIGHT if rho<=.398 else HEIGHT-.002
        g.tube("ink",(x+a,cy-.003,z+b),(x+a,cy+r*.34,z+b),r,7,
               rnd.choice([(122,87,57),(172,131,86),(101,77,60),(184,139,97)]),squash=.63)
    for t in (2.56,.97,4.48,5.21,3.37):
        a=x+.326*cos(t)
        b=z+.251*sin(t)
        for _ in range(6):
            dx,dz=rnd.uniform(-.023,.023),rnd.uniform(-.021,.021)
            g.tube("ink",(a+dx,.001,b+dz),(a+dx*2.67,rnd.uniform(.022,.058),b+dz*1.87),
                   .0022,5,rnd.choice([(142,123,54),(143,137,61),(104,117,48)]))
    return g


def furrow():
    g=Mesh()
    # Compressed dark channel with displaced clay on both sides. Its
    # positive Z extent scales from the last point to the current tip.
    # Round the beginning and end of the dark groove, so the newest
    # stroke joins the last one cleanly even at the two right-angle turns.
    segments=15
    def row(i):
        t=i/segments
        a=.00482+.00024*sin(15*t)
        return t,a,.0016+.00042*sin(11*t)
    for i in range(segments):
        a,u,m=row(i)
        b,v,n=row(i+1)
        g.quad("ink",[(-u,.00053,a),(-v,.00053,b),(v,.00053,b),(u,.00053,a)],col=(60,34,20))
        for s in (-1.,1.):
            p,q=(u+.0019)*s,(v+.0019)*s
            face=[(u*s,.00045,a),(v*s,.00045,b),(q,n,b),(p,m,a)]
            back=[(p,m,a),(q,n,b),((v+.0038)*s,-.0006,b),((u+.0038)*s,-.0006,a)]
            if s<0.:face.reverse();back.reverse()
            g.quad("ink",face,col=(89,55,32))
            g.quad("ink",back,col=(177,121,77))
    for sign,center in [(-1.,0.),(1.,1.)]:
        arc=[(.00485*cos(pi*i/12),.00083,center+sign*.139*sin(pi*i/12)) for i in range(13)]
        if sign>0.:arc.reverse()
        g.tris("ink",[(0.,.00083,center),*arc],[(0,i,i+1) for i in range(1,13)],
               np.zeros((14,2)),col=(60,34,20))
    return g


def assets():
    for name,make in [("stick",twig),("mud",soil),("mark",furrow)]:
        tag="ebisu_"+name
        g=precise(make())
        data,lo,hi=smdl(g,list(g.parts))
        yield tag+".mdl",data
        yield tag+".pm",pm(tag,lo,hi,[("ink",.82,TEX["ink"])]).encode()
    parts=motion(BASE)
    rows=[]
    for f in range(N):
        keys,_,miss=pose(parts,f)
        assert miss<.0005,(f,miss)
        rows.append(keys)
    yield "ebisu_draw.mot",bank(parts,rows)


if __name__=="__main__":
    dst=Path(sys.argv[1])
    dst.mkdir(exist_ok=True,parents=True)
    for name,blob in assets():
        (dst/name).write_bytes(blob)
