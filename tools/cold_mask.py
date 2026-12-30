"""The stage borrows the Empress's bones for inlaid blue crescents and a pulsing seam."""
import struct
from math import sin,cos,pi,sqrt
import numpy as np
from borders.mesh import Mesh,pm
import human_fit as h
from court_frames import PROJECT,save
from payroll_props import precise
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from drop_soup_motion import matrix,local_matrix,quaternion,smooth
from quarry_motion import blend
from ushimo_motion import hands

class Face:
    def __init__(self):
        m=self.mesh=h.Mesh(h.read("resource/native_human/side_empress_modelled_portrait_face.mdl"))
        # The second surface is the native eye. First is the face including the neck.
        self.tri=np.vstack((m.faces[0],m.faces[2]))
        a,b,c=np.swapaxes(m.points[self.tri],0,1)
        self.a=a
        self.g=b-a
        self.k=c-a
        self.det=self.g[:,1]*self.k[:,2]-self.g[:,2]*self.k[:,1]
        self.weights=m.weights()
    def at(self,y,z):
        a,g,k=self.a,self.g,self.k
        dy=y-a[:,1];dz=z-a[:,2]
        with np.errstate(divide='ignore',invalid='ignore'):
            v=(dy*k[:,2]-dz*k[:,1])/self.det
            w=(g[:,1]*dz-g[:,2]*dy)/self.det
        ok=(v>=0.)&(w>=0.)&(v+w<=1.)
        i=np.argmax(np.where(ok,a[:,0]+v*g[:,0]+w*k[:,0],-100.))
        assert ok[i] and a[i,0]+v[i]*g[i,0]+w[i]*k[i,0]>.6
        mix=np.array([1.-v[i]-w[i],v[i],w[i]])
        p=mix@self.mesh.points[self.tri[i]]
        return p,mix@self.weights[self.tri[i]]

def shell(face,eyes):
    # Apply barycentric skin weights from the exact region of the original face.
    pos=[];tri=[];rgb=[];skin=[]
    steps=38
    rings=9
    eyePalette=[(197,249,255),(142,242,255),(101,225,255),(70,193,255),(35,164,255),
                (25,98,234),(20,53,131),(12,19,53),(14,10,25),(22,17,31)]
    redPalette=[(255,234,141),(255,184,77),(255,92,37),(248,54,31),(213,22,19),
                (169,10,28),(91,9,25),(17,9,25),(14,9,20),(30,11,17)]
    for side in ([-1.,1.]if eyes else [1.]):
        def vertex(j,n):
            theta=2*pi*j/steps
            r=n/rings
            t=cos(theta)*r
            if eyes:
                z=side*(2.106+t*1.454)
                y=107.795+.135*t+.515*r*sin(theta)
            else:
                z=1.185*t
                y=99.71+.377*t+.059*sin(t*8.)+.516*r*sin(theta)*(.932+.146*cos(t*12.))
            loc,w=face.at(y,z)
            loc[0]+=(.094+.072*(1.-r))if eyes else(.087+.051*(1.-r))
            pos.append(loc)
            skin.append(w)
            rgb.append((eyePalette if eyes else redPalette)[n]+(255,))
        origin=len(pos)
        vertex(0,0)
        for n in range(1,rings+1):
            for j in range(steps):
                vertex(j,n)
            for j in range(steps):
                a=origin+(n-1)*steps+1+j
                b=origin+(n-1)*steps+1+(j+1)%steps
                if n==1:tri.append((origin,a,b))
                else:tri.extend([(a-steps,a,b),(a-steps,b,b-steps)])
    p=np.asarray(pos)
    normals=np.tile([1.,0.,0.],(len(pos),1))
    t=np.asarray(tri)
    xyz=p[t]
    area=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)
    assert np.min(area)>1e-6
    f=np.concatenate((t,t[:,::-1]),axis=0).astype(">u2")
    skin=np.asarray(skin)
    ids=(-skin).argsort(axis=1)[:,:4]
    w=np.take_along_axis(skin,ids,axis=1)
    w=np.rint(w*255./w.sum(1,keepdims=True)).astype(int)
    w[:,0]+=255-w.sum(1)
    assert np.all((w>=0)&(w<=255))
    count=len(p)
    streams=[(0,1,0,3,p.astype(">f4")),(1,4,1,3,np.rint(normals*32765).astype(">i2")),
             (2,5,1,4,np.array(rgb,dtype="u1")),(4,1,0,2,np.full((count,2),.5,dtype=">f4")),
             (6,5,0,4,ids.astype("u1")),(7,5,1,4,w.astype("u1"))]
    raw=bytearray(b"SMDL\0\1\0\0\0")+bytes((len(streams),))+struct.pack(">I",count*40)
    for role,kind,norm,width,block in streams:
        offset={0:0,1:12,4:20,2:28,6:32,7:36}[role]
        raw.extend(struct.pack(">6BII",role,kind,norm,width,40,0,offset,count))
        raw.extend(block.tobytes())
    bones=face.mesh.bones
    raw+=bytes(4)+bytes((1,))+struct.pack(">4BII",4,0,0,3,f.nbytes,f.size)+f.tobytes()+bytes(8)
    raw+=bytes((len(bones),))+b"".join(struct.pack(">H",len(x))+x.encode()for x in bones)+bytes(9)
    check=h.Mesh(raw)
    assert check.bones==bones and check.faces[0].max()<count
    np.testing.assert_array_equal(check.faces[0],f)
    np.testing.assert_allclose(check.points,p,atol=1.e-5)
    np.testing.assert_allclose(check.weights().sum(axis=1),1.,atol=1.e-5)
    name="court_jade_"+("sockets"if eyes else "ember")
    spec=pm(name,np.array([-19.,-4.,-22.]),np.array([24.,122.,22.]),[("light",.99,"mini_paper.png")])
    return name,bytes(raw),spec.encode()

def pin():
    m=Mesh()
    for a in (0.,pi/4):
        side=.003 if a else .01
        for j in range(4):
            b=a+pi/2*j
            x,y=cos(b),sin(b)
            verts=[(0.,0.,0.),(.116*x*side*100,.116*y*side*100,0.),(-.019*y,.019*x,0.)]
            m.tris("ink",verts,[(0,2,1),(0,1,2)],[(.5,.5)]*3,[(249,252,255),(86,115,182),(145,193,255)],[(0.,0.,-1.)]*3)
    return m


def track():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for _ in parts]
    for i in range(156):
        turn=smooth(i,0,38)
        recoil=smooth(i,21,52)
        breath=sin(max(0.,i-56)*.144)
        cry=smooth(i,96,138)
        bow=.151*(1.-turn)-.078*recoil+.019*breath+.227*cry
        world,out={},{}
        for j,b in enumerate(parts):
            p=world.get(b.get("parent"),np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            if name in ("spine","head"):
                angle=bow if name=="spine"else (.131*(1.-turn)-.206*recoil-.016*breath+.121*cry)
                rot=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),angle)
                key["q"]=quaternion(rot@np.linalg.inv(p[:3,:3])/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1. if name.endswith("F")else -1.
                strike=cry*(1. if side>0 else .469)
                x=5.+4.*turn+21.*strike
                y=58.+4.*recoil+23.*strike
                z=side*(13.+7.*turn+5.*recoil-18.*strike)
                hands(b,named,(local_matrix(key)@p)[3,:3],np.array([x,y,z]),out)
            if name in out:key["q"]=quaternion((out[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)

def build(root):
    face=Face()
    for side in (True,False):
        name,mesh,header=shell(face,side)
        write(root/(name+".mdl"),mesh)
        write(root/(name+".pm"),header)
    save(root,"court_jade_pin",precise(pin()))
    write(root/"court_jade_mask.mot",track())
if __name__=="__main__":build(PROJECT/"resource/native_environment")
