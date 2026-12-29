"""Join the broken ridge above Gusai's east winding road after the border build.

Keep the original quarter-metre terrain and entrance clearances. In the
overlying border, neighbouring coarse and half-size cells disagree on
five corners and lack shared midpoints at the changes of resolution.
Use the high-resolution contact points to split the opposing spans
instead of stretching a second shoulder over the first one.
"""
import argparse
from collections import defaultdict
import hashlib

import numpy as np

from borders import world
from field_furniture import ENV
from field_surface import basic_mesh

SOURCE="bdr_M310"
FITTED="field_gusai_road_edge"
STOCK="05b9a28f3e37176aa72454726766564252864a711f43e1f522cb41b33da55af9"
# At the forks, retain the surveyed corner on the rail-side surface,
# above the walk mesh. At the portal keep its raised cut edge.
CORNERS={(50.,7.):2.1328125,(52.,13.):3.296875,(52.5,12.5):3.15625,
         (53.,12.5):3.578125,(64.625,12.):2.3828125}


def road(p):
    return 48.<p[0]<65. and 6.<p[2]<16.


def key(p):
    return p[0],p[2]


def fitted(raw):
    if hashlib.sha256(raw).hexdigest()!=STOCK:
        raise ValueError("Recheck the Gusai border cross sections")
    a,parts=world.smdl(raw)
    pos=a[0]
    xy=defaultdict(list)
    for i in np.unique(np.concatenate(parts[:2])):
        if road(pos[i]):
            xy[key(pos[i])].append(int(i))
    duplicates={k for k,ids in xy.items() if np.ptp(pos[ids,1])>0}
    if duplicates!=set(CORNERS):
        raise ValueError("Unexpected ridge corners")
    changed=set()
    for k,y in CORNERS.items():
        ids=xy[k]
        if y not in pos[ids,1]:
            raise ValueError("Missing original corner")
        pos[ids,1]=y
        changed.update(ids)
    # Copy each coarse face's UVs at the split so texture seams stay
    # where the original author placed them.
    attrs={c:list(ch) for c,ch in a.items()}
    joined=set()
    for mat in (0,1):
        out=[]
        for tri in parts[mat]:
            ring=[]
            for u,v in zip(tri,[tri[1],tri[2],tri[0]]):
                ring.append(u)
                k=key((pos[u]+pos[v])*.5)
                if k not in xy:
                    continue
                # Two spans alongside the tunnel lip have one further
                # subdivision, at a quarter of the coarse edge.
                for scale in (.25,.5,.75):
                    k=key(pos[u]*(1.-scale)+pos[v]*scale)
                    if k not in xy:
                        continue
                    if k in joined:
                        raise ValueError("Unexpected third edge at a join")
                    joined.add(k)
                    i=len(attrs[0])
                    for c,ch in a.items():
                        x=pos[xy[k][0]] if c==0 else ch[u]*(1.-scale)+ch[v]*scale
                        attrs[c].append(x)
                    changed.update([i,u,v,*xy[k]])
                    ring.append(i)
            if len(ring)==3:
                out.append(tri)
            else:
                # A fan covers corners where two sides need a split.
                i=len(attrs[0])
                for c,ch in a.items():
                    attrs[c].append(ch[tri].mean(axis=0))
                changed.add(i)
                out.extend((u,v,i) for u,v in zip(ring,ring[1:]+ring[:1]))
        parts[mat]=np.asarray(out,dtype=int)
    if len(joined)!=43:
        raise ValueError("Changed border tessellation")
    out={c:np.asarray(d) for c,d in attrs.items()}
    v=out[0]
    triangles=np.concatenate(parts[:2])
    weld={tuple(v[i]):[] for i in changed}
    for i in np.unique(triangles):
        if tuple(v[i]) in weld:
            weld[tuple(v[i])].append(i)
    n=np.zeros_like(v)
    A,B,C=v[triangles].transpose(1,0,2)
    cross=np.cross(B-A,C-A)
    for i in range(3):
        np.add.at(n,triangles[:,i],cross)
    for ids in weld.values():
        avg=n[ids].sum(axis=0)
        if np.linalg.norm(avg)<1e-8:
            raise ValueError("Degenerate shoulder")
        out[1][ids]=avg/np.linalg.norm(avg)
    append_lip(out,parts)
    return basic_mesh(out,parts)


def append_lip(attrs,parts):
    """Follow both open outlines of the overhanging map border.

    The upper hills overshoot the road surface by 297 mm. Join the
    broken underside to the actual cell rim. Leave the tunnel clear.
    """
    points=attrs[0]
    cells=[]
    def edge(x,start,stop):
        rows={}
        for i,(px,y,z) in enumerate(points):
            if px==x and start<=z<=stop and 1.5<y<8. and z!=.296875:
                if z not in rows or y>points[rows[z],1]:
                    rows[z]=i
        return [rows[z] for z in sorted(rows)]
    for lo,hi in ((0.,9.),(13.,24.)):
        a=edge(65.703125,lo,hi)
        b=edge(66.,lo,hi)
        # Keep the foreground edge at its surveyed height. The outside
        # skirt originally hung above it, showing the dark underside
        # against the grass. Bring it into the hill on the near side,
        # using the untouched inner profile to close the overlap.
        line=points[b][:,[2,1]]
        shoulder=a[:-1] if lo==13. else a[1:-1]
        for idx in shoulder:
            q=points[idx]
            ref=np.interp(q[2],line[:,0],line[:,1])
            points[(points==q).all(1),1]=min(q[1],ref-.092)
        i=j=0
        while i<len(a)-1 or j<len(b)-1:
            u,v=a[i],b[j]
            if j==len(b)-1 or (i<len(a)-1 and points[a[i+1],2]<=points[b[j+1],2]):
                i+=1
                w=a[i]
            else:
                j+=1
                w=b[j]
            cells.append([u,v,w])
    if len(cells)!=35:
        raise ValueError("Check the outline of the Gusai border")
    q=points[np.array(cells)]
    # Project each face along its short dimension to keep close textures
    # consistent even where a horizontal joint turns into a vertical one.
    source=np.array(cells)
    for sign in (-1,1):
        pos=q[:,::sign,:]
        cross=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0])
        normal=cross/np.linalg.norm(cross,axis=1)[:,None]
        uv=pos[:,:,[2,1]].copy()
        top=abs(normal[:,1])>abs(normal[:,0])
        uv[top,:,1]=pos[top,:,0]
        uv*=.55
        i=len(attrs[0])
        parts[0]=np.vstack((parts[0],np.arange(i,i+pos.shape[0]*3).reshape(-1,3)))
        for c,channel in ((0,pos),(1,np.repeat(normal[:,None,:],3,axis=1)),
                          (2,attrs[2][source[:,::sign]]),(4,uv)):
            attrs[c]=np.vstack((attrs[c],channel.reshape(-1,channel.shape[-1])))



def files(read):
    pm=read(SOURCE+".pm")
    swap=pm.replace((SOURCE+".mdl").encode(),(FITTED+".mdl").encode())
    if swap.count((FITTED+".mdl").encode())!=1:
        raise ValueError("Check the border descriptor")
    return {SOURCE+".pm":swap,FITTED+".mdl":fitted(read(SOURCE+".mdl"))}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    for name,data in files(lambda n:world.read(world.KIT+n)).items():
        dst=ENV/name
        if dst.exists() and dst.read_bytes()==data:
            continue
        if not args.apply:
            raise SystemExit("Rebuild "+name)
        with dst.with_suffix(".gusai.tmp").open("xb") as output:
            output.write(data)
        dst.with_suffix(".gusai.tmp").replace(dst)
