"""The guide alone lost his near hand. Preserve the native ratling body and its motion bank."""
from hashlib import sha256
from math import sin, cos, pi
from pathlib import Path
import struct

import numpy as np

import human_fit as h
from borders.mesh import pm

MODEL="cfada3a0a8307e2f06dcef0b73f06d7fcbf56bdf405f7df338fae38ee0e3dc5e"
STICH="fe6f06a131e64f11a6183eae5ae4a16ebe64023740b1276aa71d7d374bb7b9ad"
WRAP="stich_kik_cuff"
AXIS="arm1"


def source():
    skin=h.read("resource/native_foe/tex/ep357_stichkik_srgb.webp")
    assert sha256(skin).hexdigest()==STICH
    m=h.Mesh(h.read("resource/native_foe/EP101.mdl"))
    assert sha256(m.data).hexdigest()==MODEL and len(m.faces)==1
    return m


def band(m):
    # Below the forearm, select only the right palm, fingers and their tufts.
    # Connectivity avoids selecting the adjacent belt with its blended weights.
    p=m.points
    _,lookup=np.unique(p,axis=0,return_inverse=True)
    lookup=lookup.ravel()
    faces=m.faces[0]
    low=p[:,1]<40.95
    near=m.weights()[:,m.bones.index(AXIS)]
    table=lookup[faces[low[faces].all(1)]]
    group=np.arange(max(lookup)+1)
    for _ in range(200):
        new=group.copy()
        small=group[table].min(1)
        for k in range(3):np.minimum.at(new,table[:,k],small)
        if np.array_equal(group,new):break
        group=new[new]
    else:raise AssertionError("The paw did not separate")
    body=group[lookup]
    trim=np.isin(body,body[low&(near>.89)])
    assert trim.sum()==1311
    ends=trim[faces]
    open_edge=np.unique(faces[ends.any(1)&~ends.all(1)])
    lip=open_edge[~trim[open_edge]]
    assert len(lip)==45 and near[lip].min()>.95 and p[lip,1].min()>40.95
    kept=faces[~ends.any(1)]
    index=kept.astype(">u2").tobytes()
    data=bytes((1,1))+struct.pack(">4BII",4,0,0,3,len(index),kept.size)+index+bytes(4)
    assert np.array_equal(m.under(data).faces[0],kept)
    return data,kept,lip


def center(y):
    return 4.93-.606*(y-41.5), -16.876+.303*(y-41.5)


def cuff(m,lip):
    # A rounded cap with rolled edges under three slanting strips of woven linen.
    # Their ridges and the discoloured underside retain relief in the distant view.
    palette=[(121,91,60),(163,135,94),(185,158,111),(223,196,148),(204,175,129),(236,213,172)]
    courses=[(37.50,.29,1),(37.73,.54,1),(38.04,.73,2),(38.51,.89,3),(39.11,.98,3),
             (39.71,1.03,4),(39.82,.99,1),(39.95,1.055,5),(40.79,1.047,3),
             (41.03,1.021,2),(41.125,1.064,5),(42.02,1.083,4),(42.20,1.042,2),
             (42.34,1.112,5),(43.13,1.097,4),(43.43,1.05,3),(43.59,.99,1),(43.70,.61,0)]
    n=36
    points=[]
    indices=[]
    colors=[]
    uv=[]
    def vert(x,y,z,light,u):
        points.append((x,y,z))
        colors.append((*light,255))
        uv.append((u,(y-36.)*.25))
    for i,(y,r,c) in enumerate(courses):
        for j in range(n):
            a=2*pi*j/n
            hgt=y+min(1.,i/5.)*(.302*cos(a)+.214*sin(a)+.06*cos(4*a))
            x,z=center(hgt)
            shade=.967+.032*sin(7*a+.30*i)+.018*cos(i*.82+2*a)
            value=np.clip(np.array(palette[c])*shade,0,255)
            vert(x+4.04*r*cos(a),hgt,z+3.55*r*sin(a),value,j/n*3)
            if i:
                u,v=(i-1)*n+j,(i-1)*n+(j+1)%n
                indices.extend([(u,u+n,v),(v,u+n,v+n)])
    for y,i,side in ((37.4,0,-1),(43.67,len(courses)-1,1)):
        x,z=center(y)
        o=len(points)
        vert(x,y,z,palette[1],0.)
        for j in range(n):
            u,v=i*n+j,i*n+(j+1)%n
            indices.append((o,u,v) if side<0 else (o,v,u))
    pos=np.array(points)
    f=np.array(indices,dtype=">u2")
    tri=pos[f]
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    assert np.linalg.norm(normals,axis=1).min()>.009
    vn=np.zeros_like(pos)
    for i in range(3):np.add.at(vn,f[:,i],normals)
    vn/=np.linalg.norm(vn,axis=1)[:,None]
    # Each rim vertex lies inside the dressing, with room for its residual upper-arm blend.
    for x,y,z in m.points[lip]:
        x0,z0=center(y)
        assert ((x-x0)/4.04)**2+((z-z0)/3.55)**2<1
    count=len(pos)
    weights=np.zeros((count,4),"u1")
    weights[:,0]=255
    idx=np.zeros((count,4),"u1")
    idx[:,0]=m.bones.index(AXIS)
    streams=[(0,1,0,3,pos.astype(">f4")),(1,4,1,3,np.rint(vn*32765).astype(">i2")),
             (2,5,1,4,np.array(colors,dtype="u1")),(4,1,0,2,np.array(uv,dtype=">f4")),
             (6,5,0,4,idx),(7,5,1,4,weights)]
    raw=bytearray(b"SMDL\0\1\0\0\0")+bytes((len(streams),))+struct.pack(">I",count*40)
    # Match the rider's aligned skin. The unlit colour takes the 4 bytes before the bone indices.
    for role,kind,norm,width,block in streams:
        offset={0:0,1:12,4:20,2:28,6:32,7:36}[role]
        raw.extend(struct.pack(">6BII",role,kind,norm,width,40,0,offset,count))
        raw.extend(block.tobytes())
    raw+=bytes(4)+bytes((1,))+struct.pack(">4BII",4,0,0,3,f.nbytes,f.size)+f.tobytes()+bytes(8)
    raw+=bytes((len(m.bones),))+b"".join(struct.pack(">H",len(x))+x.encode() for x in m.bones)+bytes(9)
    check=h.Mesh(raw)
    assert check.bones==m.bones and np.all(check.weights()[:,m.bones.index(AXIS)]==1.)
    spec=pm(WRAP,pos.min(0),pos.max(0),[("linen",.94,"mini_paper.png")])
    return bytes(raw),spec.encode()


def assets():
    body=source()
    index,_,edge=band(body)
    data,descriptor=cuff(body,edge)
    return {WRAP+".tri":index,WRAP+".mdl":data,WRAP+".pm":descriptor}


def build(root):
    for name,data in assets().items():
        (Path(root)/name).write_bytes(data)


if __name__=="__main__":
    build(h.PROJECT/"resource/native_environment")
