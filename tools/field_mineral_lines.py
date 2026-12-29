"""Follow the rock beds beside M472's two branch mine entrances.

A real mineral seam splits its host faces, sharing their positions and UVs.
Leave both cave mouths, path, grass and all authored structures in place.
This is a build step in field_route_uv, after its two ground projections.
"""
import numpy as np
from scipy.spatial import cKDTree

from borders.world import smdl
from field_strata import encode


def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-12)


def relief(p, tri):
    unique,flat = np.unique(p[tri].reshape(-1,3),axis=0,return_inverse=True)
    ids = flat.reshape(-1,3)
    edges = np.column_stack((flat.ravel(),np.roll(ids,1,1).ravel()))
    edges,count = np.unique(np.sort(edges,1),axis=0,return_counts=True)
    rim = edges[count==1]
    # Retain the stone arch, all recesses, and the map edge as authored.
    free = ((unique[:,1] == 2.005859375) & (unique[:,2]<27.7) &
            ~((unique[:,0]>30.5)&(unique[:,0]<61.)&(unique[:,2]<17.5)))
    if len(rim)!=628 or np.max(count)!=2:
        raise ValueError('Review the field and walls of M472')
    near = np.r_[rim,rim[:,::-1]]
    i = np.unique(near[:,0])
    n = near[np.argsort(near[:,0]),1].reshape(-1,2)
    if len(i)!=len(n):
        raise ValueError('Check the boundary junctions of M472')
    outer = np.zeros(len(unique),bool)
    outer[i] = True
    u = unique.copy()
    # Smooth the old half-metre stair pattern only where the bank tapers
    # into the field. This is a closed ring solve on the original border.
    for _ in range(3):
        smooth = .54*u[i]+.23*(u[n[:,0]]+u[n[:,1]])
        mask = free[i] & free[n].all(1)
        u[i[mask],0] = smooth[mask,0]
        u[i[mask],2] = smooth[mask,2]
    x,y,z = unique.T
    contact = free&outer
    u[contact,1] -= (.058+.024*np.sin(x*2.6+z*.7)+.013*np.cos(x*.3-z*3.9))[contact]
    # A face wholly under the grass is not a new terrace or stair.
    # A few tight U turns use the two halves of one square. Limit only
    # those corners that reverse a face or leave a near-zero triangle.
    def face_normals(xyz):
        a,b,c = np.moveaxis(xyz[ids],1,0)
        return np.cross(b-a,c-a)
    original = face_normals(unique)
    for _ in range(10):
        dot = np.sum(original*face_normals(u),axis=1)
        bad = dot<.18*np.sum(original*original,axis=1)
        if not bad.any():
            return u, ids, outer
        back = np.unique(ids[bad])
        u[back] = .5*(unique[back]+u[back])
    raise ValueError('Review tight corners in the cliff footprint')


def split(poly, values):
    low, high = [], []
    last = poly[-1]
    v = last@values
    for cur in poly:
        w = cur@values
        if (v<0) != (w<0):
            cross = last+(cur-last)*(v/(v-w))
            low.append(cross)
            high.append(cross)
        (low if w<0 else high).append(cur)
        last,v = cur,w
    return low,high


def veins(xyz, ids, nrock):
    # The source mineral slot is the geological survey. A vein thickens
    # close to those deposits, and thins to a hairline in unmined stone.
    x,y,z = xyz.T
    source = xyz[np.unique(ids[nrock:])]
    distance = cKDTree(source).query(xyz)[0]
    bed = (y+.185*x-.137*z+.272*np.sin(.53*x+.81*z)
           +.084*np.sin(1.92*x-.81*z)+.045*np.cos(2.6*z+.9*x))
    width = (.007+.114*np.exp(-(distance/1.35)**2))*(.69+.31*np.sin(.7*z+1.13*x))
    # Keep cuts away from coincident source vertices.
    pitch = 1.34
    margin = np.abs(bed-pitch*np.rint(bed/pitch))
    width = np.where(np.abs(width-margin)<.004,margin+.004,width)
    split_faces = [[],[]]
    eye = np.eye(3)
    for i,t in enumerate(ids):
        b = bed[t]
        w = width[t]
        later = list(eye)
        def emit(group, poly):
            for j in range(1,len(poly)-1):
                split_faces[group].append((i,(poly[0],poly[j],poly[j+1])))
        lo = int(np.ceil((b-w).min()/pitch))
        hi = int(np.floor((b+w).max()/pitch))
        for k in range(lo,hi+1):
            d = b-pitch*k
            stone,remain = split(later,d+w)
            emit(0,stone)
            vein,later = split(remain,d-w)
            emit(1,vein)
            if not later:
                break
        emit(0,later)
    return split_faces


def close_north(ch, groups):
    # The two distant ridge crests stop in the air above the in-map
    # hills. Stitch the open lip down behind the visible face to hide
    # patches of sky, keeping the intervening road completely clear.
    xyz, inv = np.unique(ch[0],axis=0,return_inverse=True)
    tri = inv.reshape(-1)[np.concatenate(groups)]
    edges = np.column_stack((tri.ravel(),np.roll(tri,1,1).ravel()))
    edges, count = np.unique(np.sort(edges,1),axis=0,return_counts=True)
    lip = xyz[edges[count==1]]
    lip = lip[(lip[:,:,2]==27.171875).all(1)]
    if len(lip)!=26:
        raise ValueError('Review both open ridge edges')
    steps = {a[0]:a for a,b in lip if a[0]==b[0]}
    panels = []
    for a,b in lip:
        if a[0]==b[0]:
            continue
        if not (20.5<=a[0]<b[0]<=32. or 58.5<=a[0]<b[0]<=70.5):
            raise ValueError('Rock face outside the ridge')
        line = [a,b]
        if b[0] in steps and steps[b[0]][1]<b[1]:
            line.append(steps[b[0]])
        line += [[b[0],2.,b[2]], [a[0],2.,a[2]]]
        if a[0] in steps and steps[a[0]][1]<a[1]:
            line.append(steps[a[0]])
        center = np.mean(line,axis=0)
        panels.extend((center,v,line[(i+1)%len(line)]) for i,v in enumerate(line))
    base = len(ch[0])
    p = np.array(panels).reshape(-1,3)
    n = np.tile([0.,0.,-1.],(len(p),1))
    uv = p[:,[0,1]]*[.292,-.3]
    c = np.tile([.78,.745,.72,1.],(len(p),1))
    for role, values in ((0,p),(1,n),(2,c),(4,uv)):
        ch[role] = np.vstack((ch[role],values))
    groups[0] = np.vstack((groups[0],base+np.arange(len(p)).reshape(-1,3)))


def strata(model, ridge=False):
    ch, groups = smdl(model)
    if ridge:
        close_north(ch,groups)
    slot = 0 if ridge else 2
    rock, ore = groups[slot], groups[3]
    both = np.concatenate((rock,ore))
    if ridge:
        points, inverse = np.unique(ch[0][both].reshape(-1,3),axis=0,return_inverse=True)
        ids = inverse.reshape(-1,3)
    else:
        points, ids, _ = relief(ch[0],both)
    q = points[ids]
    area = np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    normal = np.zeros_like(points)
    for i in range(3):
        np.add.at(normal,ids[:,i],area)
    # Break only genuinely sharp edges. Keep the granular rock visible.
    face = unit(area)[:,None]
    normal = unit(normal)[ids]
    normal = unit(.42*face+.58*normal)
    normal = np.where(np.sum(normal*face,axis=-1,keepdims=True)>.23,normal,face)
    pieces = veins(points, ids, len(rock))
    stone_count = len(pieces[0])
    rows = pieces[0]+pieces[1]
    orig = np.array([i for i,_ in rows])
    bary = np.asarray([q for _,q in rows])
    pos = np.round(bary@q[orig],9)
    n = unit(bary@normal[orig])
    color = bary@ch[2][both[orig]]
    uv = bary@ch[4][both[orig]]
    a,b = q[:,1]-q[:,0], q[:,2]-q[:,0]
    uv0 = ch[4][both]
    u,v = uv0[:,1]-uv0[:,0], uv0[:,2]-uv0[:,0]
    hand = np.where(u[:,0]*v[:,1]-u[:,1]*v[:,0]>0,1.,-1.)
    vec = ((v[:,1,None]*a-u[:,1,None]*b)*hand[:,None])[orig,None]
    tangent = unit(vec-n*np.sum(n*vec,axis=2,keepdims=True))
    tangent = np.concatenate((tangent,np.broadcast_to(hand[orig,None,None],(*n.shape[:2],1))),axis=2)
    others = np.concatenate([t for j,t in enumerate(groups) if j not in (slot,3)])
    keep = np.unique(others)
    for j,t in enumerate(groups):
        if j not in (slot,3):
            groups[j] = np.searchsorted(keep,t)
    # Reuse identical vertices within a material. UV edges stay split.
    if ridge:
        from field_surface import basic_mesh
        extra = np.concatenate((pos,n,color,uv),axis=-1).reshape(-1,12)
        _, keys, inverse = np.unique(extra.astype('>f4'),axis=0,return_index=True,return_inverse=True)
        fresh = extra[keys]
        layers = {k:np.vstack((ch[k][keep],v))
                  for k,v in zip((0,1,2,4),np.split(fresh,[3,6,10],axis=1))}
        groups[slot],groups[3] = np.split(len(keep)+inverse.reshape(-1,3),[stone_count])
        return basic_mesh(layers,groups)
    pieces = [pos,n,color,uv,tangent]
    arrays = [np.concatenate([ch[k][keep],a.reshape(-1,a.shape[-1])])
              for k,a in zip((0,1,2,4,8),pieces)]
    for j,m in ((1,32767.),(2,255.),(4,32767.)):
        arrays[j] = np.rint(arrays[j]*m)
    extra = np.column_stack([v[len(keep):] for v in arrays]).astype('>f4')
    _, keys, inverse = np.unique(extra, axis=0, return_index=True, return_inverse=True)
    selected = np.r_[np.arange(len(keep)), len(keep)+keys]
    arrays = [a[selected] for a in arrays]
    groups[2:4] = np.split(len(keep)+inverse.reshape(-1,3),[stone_count])
    return encode(arrays,groups)


def border():
    from borders.world import read, KIT, PRJ
    import hashlib
    old = 'bdr_M472.mdl'
    target = 'bdr_M472_strata.mdl'
    pm = 'bdr_M472.pm'
    raw = read(KIT+old)
    if hashlib.sha256(raw).hexdigest()!='c90e8f2d5869a8d5a882d8f2063e4a478b570395e8d3f2dd5669534c6d92ef1a':
        raise ValueError('Review the M472 background ridge')
    desc = (PRJ/KIT/pm).read_bytes().replace(old.encode(),target.encode())
    if desc.count(target.encode())!=1:
        raise ValueError('Check M472 ridge binding')
    return {pm:desc,target:strata(raw,ridge=True)}
