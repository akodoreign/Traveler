"""The final pearl scout. Private instance buffer and motion for one field appearance."""
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from court_frames import PROJECT
from human_fit import Mesh,read
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from quarry_motion import blend

FILE="resource/native_foe/EP107"
ARM="arm1"
PIVOT=np.array([-.85,54.34,-13.])
AXIS=np.array([-.244,.347,1.]);AXIS/=np.linalg.norm(AXIS)
CUT=23.9

def serial(g,streams,faces):
    """Keep EP107's original material, bone names, stream format and padding."""
    n=len(streams[0])
    assert n<65536 and faces.min()>=0 and faces.max()<n
    assert len(g.faces)==1 and len(g.points)==39322 and len(g.faces[0])==66000
    body=bytearray(g.data[:10])
    body.extend(struct.pack(">i",48*n))
    pos=14
    for a,old in g.stream.items():
        stream=streams[a].astype(old.dtype)
        assert stream.shape==(n,old.shape[1])
        body.extend(g.data[pos:pos+10]+struct.pack(">i",n))
        body.extend(stream.tobytes())
        pos+=14+old.nbytes
    i,j=g.face_offsets
    body.extend(g.data[pos:i+4])
    count=faces.size
    body.extend(struct.pack(">ii",count*2,count))
    body.extend(faces.astype(">u2").tobytes())
    body.extend(g.data[j-4:])
    check=Mesh(body)
    for k,t in check.stream.items():assert np.array_equal(t,streams[k].astype(t.dtype))
    assert np.array_equal(check.faces[0],faces)and check.bones==g.bones
    return check

def split():
    """Cut only the closed ring where the bronze shaft was welded to the coil."""
    g=Mesh(read(FILE+".mdl"))
    v=g.points
    f=g.faces[0].astype(int)
    x,y,z=v[f].mean(1).T
    heights=v[f,1]
    border=(x>-7.8)&(x<-1.3)&(z>-11)&(z<-5)&(heights.min(1)<CUT)&(heights.max(1)>CUT)
    assert border.sum()==50
    extra={n:[]for n in g.stream}
    faces=[]
    seam=[]
    def add(a,b,t):
        for k,data in g.stream.items():
            value=(1.-t)*data[a].astype(float)+t*data[b].astype(float)
            if k in (1,8):value[:3]*=32767./np.linalg.norm(value[:3])
            if k:value=np.rint(value)
            extra[k].append(value)
        return len(v)+len(extra[0])-1
    for tri in f[border]:
        halves=[[],[]]
        cap={}
        for j,a in enumerate(tri):
            b=tri[(j+1)%3]
            lower=int(v[a,1]<CUT)
            halves[lower].append(a)
            if lower==int(v[b,1]<CUT):continue
            t=(CUT-v[a,1])/(v[b,1]-v[a,1])
            cap[lower]=[]
            for side in (0,1):
                i=add(a,b,t)
                halves[side].append(i)
                cap[lower].append(i)
        for poly in halves:
            for j in range(2,len(poly)):faces.append([poly[0],poly[j-1],poly[j]])
        seam.append([cap[0],cap[1]])
    edge=np.array(seam)-len(v)
    ring=np.array(extra[0])[edge]
    # Inconsistent seam endpoints would leave a hole beneath the moving spear.
    points=lambda r:{tuple(p.round(5))for p in r}
    assert points(ring[:,0,0])==points(ring[:,1,0])and len(points(ring[:,0,0]))==50
    center=ring[:,0,0].mean(0)
    caps=[]
    for side in (0,1):
        # Ease the stationary stump into the existing high spot of the coil.
        dy=0. if side==0 else -.422
        normal=np.array([0.,1. if side else -1.,0.])
        for a,b in edge[:,:,side]:
            extra[0][a][1]+=dy
            extra[0][b][1]+=dy
            # Hard rim on the metal end and a rounder crown on the scales.
            tri=[]
            for j in (a,b,a):
                for k in extra:extra[k].append(extra[k][j].copy())
                extra[1][-1]=32767.*normal
                extra[8][-1][:3]=[32767,0,0]
                if side:
                    crown=extra[1][j]*.47+normal*32767.
                    extra[1][j]=np.round(crown*32767./np.linalg.norm(crown))
                    extra[1][-1]=extra[1][j].copy()
                tri.append(len(v)+len(extra[0])-1)
            extra[4][-1]=np.round(.5*(extra[4][a]+extra[4][b]))
            extra[0][-1]=center+[0.,dy+(.097 if side else 0.),0.]
            if not side:tri.reverse()
            caps.append(tri)
    fs=np.vstack((f[~border],np.array(faces),np.array(caps)))
    streams={k:np.vstack((data,extra[k]))for k,data in g.stream.items()}
    # Compress the short stationary collar continuously into the scales.
    # Shifting only the last ring instead would fold the adjacent triangles.
    x,y,z=streams[0][:len(v)].T
    area=(y>22.7)&(y<CUT)&(x>-7.8)&(x<-1.3)&(z>-11)&(z<-5)
    y[area]-=.422*(y[area]-22.7)/(CUT-22.7)
    # The lower side of the original welded haft has metal and leather UVs.
    # Round off the short collar without disturbing the moving shaft. Compress
    # the whole upper slope monotonically and soften the cap toward its apex.
    pos=streams[0]
    xp,yp,zp=pos.T
    dist=np.hypot(xp-center[0],zp-center[2])
    still=(yp<23.76)&(yp>19.5)&(dist<3.15)
    before=pos.copy()
    taper=np.clip((2.6-dist)/.83,0.,1.)
    slope=np.clip((yp-21.09)/(23.478-21.09),0.,1.)
    yp[still]-=.769*slope[still]*taper[still]
    yp[still&(dist<.015)]=23.506
    def normals(points):
        a,b,c=points[fs].transpose(1,0,2)
        v=np.cross(b-a,c-a)
        assert np.linalg.norm(v,axis=1).min()>1.e-9
        return v
    def normalized(v):
        return v/np.linalg.norm(v,axis=1)[:,None]
    n=normals(pos)
    assert np.min(np.sum(normalized(normals(before))*normalized(n),axis=1))>.71
    # Smooth the shading across the two UV seams of each scale. Keep all
    # inherited vertex positions and normal-map bindings outside the patch.
    _,weld=np.unique(pos.round(5),axis=0,return_inverse=True)
    weld=weld.ravel()
    acc=np.zeros_like(pos)
    for i in range(3):np.add.at(acc,weld[fs[:,i]],n)
    vi=np.flatnonzero(still)
    plane=normalized(acc[weld[vi]])
    streams[1][vi]=np.rint(32767.*plane)
    # Sample scales from this very scout's own teal flank. Split only shared
    # UV indices at the perimeter so no triangle stretches across the atlas.
    patch=still[fs].all(axis=1)
    patchids=np.unique(fs[patch])
    shared=np.intersect1d(patchids,fs[~patch].ravel())
    order=np.arange(len(pos))
    order[shared]=len(pos)+np.arange(len(shared))
    fs[patch]=order[fs[patch]]
    streams={i:np.vstack([s,s[shared]])for i,s in streams.items()}
    vi=order[patchids]
    x,y,z=pos[patchids].T
    uv=np.column_stack((1357.5+19.*(x-center[0]),1387.5+19.*(z-center[2])-.9*(y-22.)))
    assert np.max(np.linalg.norm(uv-[1357.5,1387.5],axis=1))<72.
    streams[4][vi]=np.rint(uv*(65535./2048.))
    axis=normalized(streams[1][vi].astype(float))
    tangent=np.array([1.,0.,0.])-axis*axis[:,0,None]
    streams[8][vi,:3]=np.rint(32767.*normalized(tangent))
    body=serial(g,streams,fs)
    a,b,c=body.points[fs[-100:]].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    assert np.all(n[:50,1]<0.)and np.all(n[50:,1]>0.)
    return body

def rebind():
    g=split()
    x,y,z=g.points.T
    # The hand and the whole spear turn together. Spread just the wrist twist
    # across the sleeve. All other original vertices use their existing bindings.
    shaft=(x>-7.8)&(x<2.)&(z<-5.8)&(y>CUT-.01)&(y<=47.4)
    wrist=(y>46.5)&(z<-12.91)
    palm=wrist|shaft
    loose=(~palm)&(y>47.34)&(y<62.4)&(z<-3.95)&(x<3.32)
    # Distance along the sleeve avoids a hard crease at the shoulder.
    pts,ids=np.unique(g.points.round(4),axis=0,return_inverse=True)
    ids=ids.ravel()
    tri=ids[g.faces[0]].astype(int)
    triangles=tri[np.isin(tri,ids[loose]).any(1)]
    edges=np.vstack([triangles[:,[i,(i+1)%3]] for i in range(3)])
    cost=np.linalg.norm(pts[edges[:,0]]-pts[edges[:,1]],axis=1)
    def dist(mask):
        d=np.full(len(pts),10000.)
        d[ids[mask]]=0.
        for _ in range(46):
            for i in (0,1):np.minimum.at(d,edges[:,i],d[edges[:,1-i]]+cost)
        return d[ids]
    free=dist(palm)
    still=dist(~(loose|palm))
    f=np.where(palm,1.,np.where(loose,still/np.maximum(free+still,.001),0.))
    f=f**.994/(f**.994+(1.-f)**1.087)
    w=g.weights()
    arm=g.bones.index(ARM)
    use=(f>0.)|(w[:,arm]>0.)|(np.arange(len(x))>=39322)
    w[use]=0.
    w[use,g.bones.index("root")]=1.-f[use]
    w[use,arm]=f[use]
    g.set_weights(w,use)
    return g


def motion():
    with TemporaryDirectory()as directory:
        f=Path(directory)/'scout.mot'
        f.write_bytes(read(FILE+".mot"))
        parts=load(f)["parts"]
    assert all(b["parent"]==-1 for b in parts)
    tracks=[[]for _ in parts]
    for frame in range(91):
        t=smooth(frame,8,80)
        for b,track in zip(parts,tracks):
            k=blend(b["keys"][0],b["keys"][0],0.)
            # Set the exact bind scales first. The source .mot rounds scale
            # to .9995 on frame zero although its base geometry uses 1.
            r=b["bind"][:3,:3].copy()
            k["s"]=np.sign(k["s"])*np.linalg.norm(r,axis=1)
            k["p"]=b["bind"][3,:3].copy()
            if b["name"]==ARM:
                turn=matrix(AXIS,-1.188*t)
                k["p"]=(k["p"]-PIVOT)@turn+PIVOT
                r=r@turn
            k['q']=quaternion(r/k['s'][:,None])
            if track and track[-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            track.append(k)
    return motion_bytes(parts,tracks)

def inspect(folder):
    body=Mesh((folder/"court_jade_spear.mdl").read_bytes())
    rig=load(folder/"court_jade_spear.mot")["parts"]
    source=Mesh(read(FILE+".mdl"))
    # Only the stationary closure uses the existing teal flank UVs.
    changed=np.flatnonzero((body.stream[4][:len(source.points)]!=source.stream[4]).any(1))
    x,y,z=body.points[changed].T
    assert len(changed)>40 and np.all((y>19.48)&(y<23.76))
    assert np.max(np.hypot(x+4.39681,z+8.26125))<3.16
    assert np.max(np.linalg.norm(body.stream[4][changed]*(2048./65535.)-[1357.5,1387.5],axis=1))<72.
    assert np.all(body.weights()[changed,body.bones.index(ARM)]==0.)
    faces=body.faces[0]
    assert len(np.unique(faces))==len(body.points)
    assert np.array_equal(body.stream[2][:len(source.points)],source.stream[2])
    assert body.bones==source.bones
    idx=body.bones.index(ARM)
    wt=body.weights()[:,idx]
    xyz=body.points
    x,y,z=xyz.T
    shaft=(z<-12.91)&(y>46.5)
    hand=shaft&(y<55.)&(y>47.5)
    assert np.all(wt[shaft]==1.)and hand.sum()>200
    tip=np.argmax(y*shaft)
    butt=body.faces[0][-100][0]
    assert wt[butt]==1. and 23.89<y[butt]<23.91
    still=body.faces[0][-50:].ravel()
    assert np.all(wt[still]==0.)
    faces=body.faces[0].astype(int)
    edges=np.concatenate([faces[:,[j,(j+1)%3]]for j in range(3)],axis=0)
    sleeve=edges[np.ptp(wt[edges],axis=1)>.001]
    palm=edges[hand[edges].all(1)]
    def length(e,pts):return np.linalg.norm(pts[e[:,0]]-pts[e[:,1]],axis=1)
    def scale(e,pts):return length(e,pts)/length(e,xyz)
    lengths=[]
    band=[]
    names={b["name"]:b for b in rig}
    for frame in range(0,91):
        world={n:np.linalg.inv(b["bind"])@local_matrix(b["keys"][frame])for n,b in names.items()}
        posed=xyz.copy()
        for n in (ARM,"root"):
            m=world[n]
            posed+=(xyz@m[:3,:3]+m[3,:3]-xyz)*(wt if n==ARM else 1.-wt)[:,None]
        lengths.append(np.linalg.norm(posed[tip]-posed[butt])*.016)
        ratio=scale(sleeve,posed)
        band.append((float(ratio.min()),float(ratio.max())))
        assert np.max(np.abs(scale(palm,posed)-1.))<.002
        if frame in (0,45,90):
            print("EP107",frame,round(lengths[-1],5),"m",np.round(band[-1],3),"sleeve",np.round(posed[[tip,butt]],3))
    assert np.ptp(lengths)<.001
    assert np.min(band)>.58 and np.max(band)<1.605

def build(folder):
    write(folder/"court_jade_spear.mdl",bytes(rebind().data))
    write(folder/"court_jade_spear.mot",motion())
    inspect(folder)

if __name__=="__main__":build(PROJECT/"resource/native_environment")
