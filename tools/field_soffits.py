"""Return the Crane Academy roofs where the exterior exporter left open sheets.

Run python tools/field_soffits.py. The original ridges and supported posts
stay in their original mesh. Each return follows the as-built tiled eaves.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from field_furniture import Mesh, encode, box, ENV

sys.path.insert(0,str(Path(__file__).resolve().parents[1] /
                      '_art/sources/environment3d/scorpion-rework'))
import env_io
env_io.DT[5]=('u1',1)
SLATE=(40,58,83)
INK=(37,30,36)
OAK=(114,77,52)
BONE=(207,196,168)
BRONZE=(169,110,47)


def sheets(raw,tag):
    stream,groups=env_io.parse_smdl(raw)
    tri=groups[tag].reshape(-1,3)
    p=stream[0][tri].astype(float)
    n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    amp=np.linalg.norm(n,axis=1)
    mask=(n[:,1]>.45*amp)&(amp>.001)&(p[:,:,1].max(1)>3.37)
    p=p[mask]
    # Topological weld for finding continuous patches only. Preserve the
    # original positions down to the millimetre when returning the sheet.
    pts,indices=np.unique(np.rint(p.reshape(-1,3)*100),axis=0,return_inverse=True)
    idx=indices.reshape(-1,3)
    a,b=idx.ravel(),np.roll(idx,1,axis=1).ravel()
    graph=coo_matrix((np.ones(len(a)),(a,b)),shape=(len(pts),len(pts)))
    count,labels=connected_components(graph,directed=False)
    for j in range(count):
        keep=labels[idx[:,0]]==j
        if keep.sum()<24 or n[mask][keep,1].sum()<1.6:continue
        src=p[keep]
        if np.ptp(src[:,:,1])<.2:continue   # solid ridges
        keys,ids=np.unique(idx[keep].ravel(),return_inverse=True)
        place=np.zeros((len(keys),3))
        ids=ids.ravel()
        np.add.at(place,ids,src.reshape(-1,3))
        yield place/np.bincount(ids)[:,None],ids.reshape(-1,3)


def join(m,p,tri):
    # Eave thickness. Every outer edge has its own outward-facing fascia.
    thin=.062 if len(tri)<=28 else .085
    q=p-[0.,thin,0.]
    m.tris('ink',q,tri[:,::-1],q[:,[0,2]]/.85,col=OAK)
    edges=np.c_[tri.ravel(),np.roll(tri,-1,axis=1).ravel()]
    _,use,n=np.unique(np.sort(edges,axis=1),axis=0,return_index=True,return_counts=True)
    for a,b in edges[use[n==1]]:
        colour=SLATE if abs(p[a,0]-p[b,0])>.25 else INK
        m.quad('ink',[p[b],p[a],q[a],q[b]],col=colour)
    # Return the two gables into their existing end walls. A low portico
    # has no closed room underneath, just the visible eave and its rafters.
    low,high=p.min(0),p.max(0)
    if high[1]-low[1]<.45:return
    for side in (-1.,1.):
        end=low[0] if side<0 else high[0]
        row=p[abs(p[:,0]-end)<.245]
        row=row[np.argsort(row[:,2])]
        assert len(row)==15 and np.all(np.diff(row[:,2])>.05)
        x=end-side*.311
        z=row[:,2]
        y0=low[1]-.114
        zc=(z[0]+z[-1])/2
        roof=row[:,1]-.036
        for k in range(14):
            v=np.array([[x,y0,z[k]],[x,roof[k],z[k]],
                        [x,roof[k+1],z[k+1]],[x,y0,z[k+1]]])
            if side<0:v=v[::-1]
            m.quad('ink',v,v[:,[2,1]]/.82,col=BONE)
            # Soffit trim follows the original sweep, under the roof edge.
            line=[[x+side*.015,roof[i]-.056,z[i]]for i in (k,k+1)]
            m.tube('ink',*line,.044,k=6,col=SLATE)
        wx=x+side*.023
        box(m,wx,y0-.074,zc,.154,.128,z[-1]-z[0]+.08,INK)
        box(m,wx+side*.082,y0-.027,zc,.02,.023,z[-1]-z[0]+.073,BRONZE)
        for t in (-.42,0.,.42):
            mid=zc+t*(z[-1]-zc)
            h=np.interp(mid,z,roof)-y0-.021
            box(m,wx,y0,mid,.083,h,.098,INK)
            box(m,wx+side*.046,y0+.053,mid,.02,.054,.061,BRONZE)


def roofs(mid,source):
    m=Mesh()
    tag,count={'M200':(4,6),'M202':(11,3)}[mid]
    items=list(sheets(source,tag))
    if len(items)!=count:raise ValueError('Review roof positions for '+mid)
    for p,tri in items:join(m,p,tri)
    return encode('field_'+mid.lower()+'_soffits',m)


if __name__=='__main__':
    for mid in ('M200','M202'):
        raw=env_io.read('resource/native_environment/'+mid.lower()+'_crane_exterior.mdl',stage_first=False)
        for label,data in roofs(mid,raw).items():
            (ENV/label).write_bytes(data)
