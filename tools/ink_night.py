"""Sky surrounding the glade. Held constellations and a separate field of nearer stars."""
from math import sin,cos,sqrt,pi
from random import Random
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import precise
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from drop_soup_motion import matrix,local_matrix,quaternion,smooth,unit
from quarry_motion import blend
from ushimo_motion import hands

def point(a,y):
    return np.array([cos(a)*cos(y),sin(y),sin(a)*cos(y)])

def sky():
    """Inward-facing shared ring vertices keep the gas clouds continuous."""
    m=Mesh()
    width,height=224,102
    pos,colors,faces=[],[],[]
    def vertex(a,y):
        pos.append(point(a,y)*10.5)
        h=y+.094-.313*sin(2*a+1.05)+.07*sin(a*5+2*y)
        band=.79+.21*sin(8*a+9*y+1.6*sin(4*a))+.096*cos(27*y-13*a)
        gas=np.exp(-h*h*7.6)*band
        light=np.exp(-(h+.17)**2*114.)*(.7+.18*sin(18*a+3*y)+.12*sin(41*a+12*y))
        dust=np.exp(-(h+.108+.038*sin(27*a+15*y))**2*318.)*max(0.,.42+.29*sin(8*a)+.21*cos(17*a+4*y))
        colors.append((6+27*gas+10*light-7*dust,8+24*gas+6*light-8*dust,22+45*gas+14*light-18*dust))
    vertex(0.,-pi/2)
    for n in range(1,height):
        for i in range(width):
            vertex(2*pi*i/width,(n/height-.5)*pi)
    vertex(0.,pi/2)
    pole=len(pos)-1
    for i in range(width):
        a,b=i+1,(i+1)%width+1
        faces.append((0,b,a))
        for n in range(1,height-1):
            faces.extend(((a,b,b+width),(a,b+width,a+width)))
            a+=width
            b+=width
        faces.append((a,b,pole))
    pts=np.asarray(pos)
    faces=np.asarray(faces)
    corners=pts[faces]
    assert np.all(np.sum(np.cross(corners[:,1]-corners[:,0],corners[:,2]-corners[:,0])*corners[:,0],axis=1)<0.)
    m.tris("ink",pts,faces,np.zeros((len(pos),2)),col=np.rint(colors),nor=-pts)
    return m


def stars():
    m=Mesh()
    rng=Random(1192)
    colors=[(202,194,239),(151,181,250),(242,223,178),(166,161,204)]
    for i in range(2380):
        a=rng.random()*pi*2.
        y=.395*sin(a*2.)+rng.gauss(-.14,.125)if i%3==1 else rng.uniform(-1.25,1.3)
        d=point(a,y)
        o=d*(6.1+3.*rng.random())
        vx=point(a+pi*.5,0.)
        vy=point(a,y+pi*.5)
        radius=(.004+.022*rng.random()**3)
        tint=colors[rng.randrange(len(colors))]
        for scale in ([1.,3.] if i%31==1 else [1.]):
            for x,v in ((1.,.12),(.12,1.))if scale!=1. else ((1.,1.),):
                r=vx*radius*x*scale
                t=vy*radius*v*scale
                m.quad("ink",[tuple(o-r),tuple(o-t),tuple(o+r),tuple(o+t)],col=tint)
    return m

def track():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for _ in parts]
    for frame in range(164):
        lift=smooth(frame,0,51)
        turn=smooth(frame,53,100)
        sink=smooth(frame,103,163)
        world={};out={}
        for i,b in enumerate(parts):
            parent=world.get(b["parent"],np.eye(4))
            k=blend(b["keys"][2186],b["keys"][2186],0.)
            name=b["name"]
            full=local_matrix(k)@parent
            if name in ("head","spine"):
                a=(.087 if name=="spine"else .275)*(lift-turn)-(.119 if name=="spine"else .36)*turn
                yaw=.197*turn if name=="head"else 0.
                q=full[:3,:3]@matrix(np.array([0.,0.,1.]),a)@matrix(np.array([0.,1.,0.]),yaw)
                k["q"]=quaternion(q@np.linalg.inv(parent[:3,:3])/np.array(k["s"])[:,None])
            if name.startswith("upper"):
                side=1. if name.endswith("F")else -1.
                see=turn*(1.-.54*sink)if side>0. else .142*turn
                x=4.+.92*lift+18.7*see
                y=58.+1.5*lift+25.8*see
                z=side*(13.+4.*lift-9.97*see)
                hands(b,named,full[3,:3],np.array([x,y,z]),out)
            if name in out:k['q']=quaternion((out[name]@np.linalg.inv(parent))[:3,:3])
            if rows[i] and rows[i][-1]['q']@k['q']<0:k['q']=-k['q']
            world[b["id"]]=local_matrix(k)@parent
            rows[i].append(k)
    return motion_bytes(parts,rows)

def build(root):
    save(root,"court_jade_night",precise(sky()))
    save(root,"court_jade_stars",precise(stars()))
    write(root/"court_jade_time.mot",track())
if __name__=="__main__":build(PROJECT/"resource/native_environment")
