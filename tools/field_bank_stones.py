"""Build M205 retaining stones inside the four original terrace footprints.

The input is the original packed joinery. A component's own bounds set its
socket. Never use a free-standing prop or change the field, stairs, collision,
water, crops, event locations or the six house foundations.
"""
import argparse
import hashlib

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from borders.world import KIT, PRJ, read, smdl
from field_strata import encode

NAME = 'm205_village_joinery'
TARGET = 'm205_terrace_joinery.mdl'
SOURCE = '86e5053e6884d11258bd77681e0bfbf5c6dce74166286d898797163f9d3a42be'
STONE = 2
ROWS = (16.,19.,22.,25.)


def sockets(ch, tri):
    # Weld only for component detection. Production UV seams stay separate.
    xyz, inverse = np.unique(ch[0],axis=0,return_inverse=True)
    t = inverse.reshape(-1)[tri]
    graph = coo_matrix((np.ones(t.size),(t.ravel(),np.roll(t,1,axis=1).ravel())),
                       shape=(len(xyz),len(xyz)))
    _, labels = connected_components(graph,directed=False)
    ids = labels[t[:,0]]
    for i in np.unique(ids):
        faces = tri[ids==i]
        p = ch[0][np.unique(faces)]
        lo, hi = p.min(0), p.max(0)
        z = .5*(lo[2]+hi[2])
        row = next((r for r in ROWS if abs(z-r)<.24),None)
        yield row, faces, lo, hi


def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-10)


def boulder(lo,hi):
    # Vary the bed angle, flattened crown and shoulder breaks independently.
    # Use the same seed for a given stone when another row changes.
    seed = np.rint(lo*2048).astype(int)
    rng = np.random.default_rng(seed)
    n = 10
    turns = np.arange(n)*(2.*np.pi/n)
    phi = turns+rng.uniform(-.135,.135,n)+rng.uniform(-np.pi,np.pi)
    eddy = rng.uniform(0.,2.*np.pi)
    radii = (1.+.085*np.sin(3.*phi+eddy)+.049*np.sin(5.*phi-eddy))
    exponent = rng.uniform(.70,1.06)
    crown = rng.uniform(-.24,.24)
    lean = rng.uniform(-.26,.26)
    points, faces, uv = [[0.,-.94,.03]], [], [[0.,0.]]
    # The low ring rests in the soil. The two outer shoulders are tilted
    # differently so the silhouettes don't form a row of flat-topped teeth.
    for i,(radius,level) in enumerate(((.69,-.73),(.99,-.30),(1.,.22),(.77,.71),(.39,.91))):
        a = phi+.048*np.sin(phi*2.+i*1.1+eddy)
        r = radius*radii*rng.uniform(.94,1.06,n)
        contour = np.column_stack((np.sin(a),np.cos(a)))
        x,z = (np.sign(contour)*np.abs(contour)**exponent*r[:,None]).T
        y = level + .075*np.sin(2.*a+eddy+i*.45)*radius + crown*x + .14*z
        x += lean*level
        z -= .075*level
        points.extend(np.column_stack((x,y,z)))
        # Polar projection from the crown. The buried underside is capped below.
        uv.extend(np.column_stack((np.sin(a),-np.cos(a)))*(1.41-.302*i))
        for k in range(n):
            j = 1+i*n+k
            l = 1+i*n+(k+1)%n
            if not i:
                faces.append((0,l,j))
            else:
                faces.extend(((j-n,l-n,j),(j,l-n,l)))
    top = len(points)
    points.append([lean,1.02,-.05])
    uv.append([0.,0.])
    for k in range(n):
        faces.append((top,top-n+k,top-n+(k+1)%n))
    p = np.asarray(points)
    shape = (p-p.min(0))/np.ptp(p,axis=0)
    # Seat small stones a little deeper. The boulder's extrema never
    # project out of the measured socket, including on a cutscene close-up.
    lift = hi-lo
    lift[1] *= rng.uniform(.90,.995)
    p = lo+shape*lift
    t = np.asarray(faces)
    q = p[t]
    arm, leg = q[:,1]-q[:,0], q[:,2]-q[:,0]
    area = np.cross(arm,leg)
    smooth = np.zeros_like(p)
    for i in range(3):
        np.add.at(smooth,t[:,i],area)
    normal = unit(smooth)
    uv = np.asarray(uv)*lift[[0,2]]*rng.uniform(.39,.60)+rng.uniform(0.,3.,2)
    u,v = uv[t[:,1]]-uv[t[:,0]], uv[t[:,2]]-uv[t[:,0]]
    sign = np.sign(u[:,0]*v[:,1]-u[:,1]*v[:,0])
    # Split only across islands with opposite UV orientation on the cap.
    unique, inverse = np.unique(t + (sign<0)[:,None]*len(p),return_inverse=True)
    indices = inverse.reshape(t.shape)
    vertex = unique % len(p)
    hand = np.where(unique<len(p),1.,-1.)[:,None]
    weighted = unit((v[:,1,None]*arm-u[:,1,None]*leg)*sign[:,None])
    weighted *= np.linalg.norm(area,axis=1,keepdims=True)
    tangent = np.zeros((len(vertex),3))
    for i in range(3):
        np.add.at(tangent,indices[:,i],weighted)
    normal = normal[vertex]
    tangent = unit(tangent-normal*np.sum(tangent*normal,axis=1,keepdims=True))
    # Subdued wet edge, warm flecks and moss close to the water.
    tone = rng.uniform(.80,1.)*rng.uniform([.94,.95,.89],[1.,1.,1.])
    moss = np.clip((.68+.15*np.sin(p[:,0]*15.+eddy)-shape[:,1])/.42,0.,1.)[:,None]
    color = tone*(1.-moss*[.20,.065,.32])
    rgba = np.column_stack((color,np.ones(len(p))))
    channels = [p[vertex],normal,rgba[vertex],uv[vertex],np.column_stack((tangent,hand))]
    return channels, indices


def bake(raw):
    if hashlib.sha256(raw).hexdigest()!=SOURCE:
        raise ValueError('Review M205 original terrace mesh')
    ch, groups = smdl(raw)
    blocks, kept = [], []
    counts = dict.fromkeys(ROWS,0)
    for row,faces,lo,hi in sockets(ch,groups[STONE]):
        if row is None:
            kept.append(faces)
        else:
            counts[row] += 1
            blocks.append(boulder(lo,hi))
    if len(kept)!=6 or list(counts.values())!=[78,122,113,102]:
        raise ValueError('Review M205 stone courses')
    groups[STONE] = np.concatenate(kept)
    original, remap = np.unique(np.concatenate(groups),return_inverse=True)
    t = np.split(remap.reshape(-1,3),np.cumsum([len(g) for g in groups])[:-1])
    channels = [np.concatenate([ch[k][original],*(b[i] for b,_ in blocks)])
                for i,k in enumerate((0,1,2,4,8))]
    for k,scale in ((1,32767.),(2,255.),(4,32767.)):
        channels[k] = np.rint(channels[k]*scale)
    offsets = np.cumsum([len(original)]+[len(b[0]) for b,_ in blocks])
    t[STONE] = np.concatenate([t[STONE],*(faces+offset for (_,faces),offset
                                          in zip(blocks,offsets[:-1]))])
    return encode(channels,t)


def files():
    key = NAME+'.pm'
    pm = (PRJ/KIT/key).read_bytes().replace((NAME+'.mdl').encode(),TARGET.encode())
    if pm.count(TARGET.encode())!=1:
        raise ValueError('Review the village joinery binding')
    return {key:pm,TARGET:bake(read(KIT+NAME+'.mdl'))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    args = parser.parse_args()
    for key, data in files().items():
        p = PRJ/KIT/key
        if args.apply:
            temp = p.with_suffix(p.suffix+'.new')
            with temp.open('xb') as handle:
                handle.write(data)
            temp.replace(p)
        if p.read_bytes()!=data:
            raise ValueError('Rebuild '+key)
        print(key,'verified')


if __name__=='__main__':
    main()
