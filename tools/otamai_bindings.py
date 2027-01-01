"""Three fitted jade bindings for O-Tamai's Lion and Phoenix encounters. Build in the private overlay."""
from pathlib import Path
from math import sin,cos,pi
import struct
import sys

import numpy as np
from borders.mesh import Mesh,pm
from court_frames import TEX
from drop_soup_motion import unit
from jade_compass_assets import oval,lock
from human_fit import Mesh as Model


def chain(n):
    # The first bind cinches the sash, the others cross his robe at opposing angles.
    g=Mesh()
    def centre(t):
        x=cos(t)
        z=sin(t)
        if n==1:return np.array([9.9*x-.6,66.8-1.25*x,11.2*z])
        return np.array([10.4*x+1.,77.8+(7.5 if n==2 else -7.5)*z,12.2*z])
    for i in range(16):
        t=i*pi/8
        a=centre(t-pi/16)
        b=centre(t+pi/16)
        u=unit(b-a)
        v=unit(np.cross(u,[cos(t),0.,sin(t)]))
        if i%2:v=unit(np.cross(u,v))
        tint=(227,177,68) if i%4==0 else (64,232,166) if i%2 else (36,192,135)
        oval(g,centre(t),u,v,.5*np.linalg.norm(b-a)+.86,1.62,.62,tint)
    if n==3:
        # Seal faces forward on the final crossing.
        seal=lock()
        for part in seal.parts.values():
            for stream in part[:2]:
                for block in stream:
                    block[:]=block[:,[2,1,0]]*[1,1,-1]
                    if stream is part[0]:block*=132
        g.add(seal,at=(13.1,77.8,0.))
    return g


def build(n):
    name=f"otamai_bind{n}"
    row=chain(n).parts["ink"]
    p,norm,_,rgb,tri=(np.concatenate(rows) for rows in row[:5])
    count=len(p)
    # Skin like the L_ronin and L_road layers, in rest coordinates.
    pelvis=np.interp(p[:,1],[67,71,76,81,84],[1.,.85,.45,.14,0.])
    chest=np.interp(p[:,1],[81,86,90],[.02,.39,.84])
    chest[p[:,1]<81]=0.
    weights=np.zeros((count,4),dtype="u1")
    weights[:,:2]=np.rint(np.stack((pelvis,chest),axis=1)*255.)
    weights[:,2]=255-weights[:,:2].sum(axis=1)
    ids=np.tile([0,1,2,0],(count,1)).astype("u1")
    rgba=np.column_stack((rgb,np.full(count,255))).astype("u1")
    streams=[(0,1,0,3,0,p.astype(">f4")),(1,4,1,3,12,np.rint(norm*32765).astype(">i2")),
             (2,5,1,4,28,rgba),(4,1,0,2,20,np.full((count,2),.5,dtype=">f4")),
             (6,5,0,4,32,ids),(7,5,1,4,36,weights)]
    raw=bytearray(b"SMDL\0\1\0\0\0")+bytes((len(streams),))+struct.pack(">I",count*40)
    for role,kind,normalized,width,offset,stream in streams:
        raw+=struct.pack(">6BII",role,kind,normalized,width,40,0,offset,count)+stream.tobytes()
    assert count<65536 and tri.max()<count
    f=tri.astype(">u2")
    raw+=bytes(4)+bytes((1,))+struct.pack(">4BII",4,0,0,3,f.nbytes,f.size)+f.tobytes()+bytes(8)
    bones=["pelvis","chest","spine"]
    raw+=bytes((len(bones),))+b"".join(struct.pack(">H",len(x))+x.encode() for x in bones)+bytes(9)
    check=Model(raw)
    assert check.bones==bones and np.allclose(check.points,p) and np.allclose(check.weights().sum(axis=1),1.)
    spec=pm(name,p.min(0),p.max(0),[("ink",.42,TEX["ink"])])
    return name,bytes(raw),spec.encode()


if __name__=="__main__":
    dest=Path(sys.argv[1])
    dest.mkdir(exist_ok=True,parents=True)
    for i in (1,2,3):
        base,mesh,desc=build(i)
        (dest/(base+".mdl")).write_bytes(mesh)
        (dest/(base+".pm")).write_bytes(desc)
