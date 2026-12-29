"""Restore the two ash banks on the M896 champion crossing.

Read the unmodified pack, preserving all other material slots and their
per-corner attributes. The ash slices follow arena_crossing() in
_art/sources/environment3d/volcanic-route/layered-basalt/build_layered_basalt.py.
At the water the bank shares exact coordinates with the baked glass lip.
Keep the dry causeway, and roll its four ends down into the existing river.
"""
import argparse
import hashlib

import numpy as np
from scipy.spatial import cKDTree

from borders.world import PRJ, KIT, read, smdl
from field_strata import encode

LAND = 'm896_oracle_cooling_banks'
BAKE = 'm896_fitted_ash.mdl'
SOURCE = 'cbfeacfd45387b8991e1f061422cc07ceaae0c6b2dbecc4371e463f929b48a05'
ASH = 4


def river(section):
    rows = {}
    for z in np.unique(section[:,2]):
        points = np.unique(section[section[:,2] == z], axis=0)
        if len(points) != 4:
            raise ValueError('Review the crossing lip')
        rows[z] = points[:, :2]
    return rows


def bank(old, groups):
    glass, oxide = [river(old[0][np.unique(t)]) for t in groups[5:7]]
    if glass.keys() != oxide.keys() or len(glass) != 92:
        raise ValueError('Review the two wet sections')
    # Use exactly the packed rows on both shores. At each end the dry
    # surface shares all six rim vertices, including the two at lava height.
    dry = np.linspace(0., 46., 216)
    dry = dry[(dry < 21.5) | ((dry > 29.5) & (dry < 34.5)) | (dry > 45.5)]
    zs = np.sort(np.r_[dry, list(glass)])
    v, faces = [], []
    last = None
    steps = (23, 4, 2, 1, 1, 1, 1, 1, 2, 4, 23)
    first, end = sum(steps[:3]), sum(steps[:8])
    for z in zs:
        c = 32.05 + .65*np.sin(z*.38) + .28*np.cos(z*.84)
        envelope = .28 + .72*np.clip(min(z-21.5, 45.5-z), 0., 1.7)/1.7
        width = max(.05, (.57+.11*np.cos(z*.46))*envelope +
                    .08*np.sin(z*3.69) + .052*np.cos(z*4.82))
        lo, hi = c-width, c+width
        shoulder = .46 + .16*np.cos(z*1.28)
        if z in glass:
            a, b, f, g = glass[z]
            left, d, e, right = oxide[z]
            if not np.array_equal([b, f], [left, right]):
                raise ValueError('Unpaired rim vertices')
            rim = [a,b,d,e,f,g]
            surface = [.547,.546,.548,.547,.548,.547]
        else:
            rim = [(x, .547) for x in (lo-shoulder, lo-.10, lo, hi, hi+.09, hi+shoulder+.10)]
            surface = [.547]*6
        keys = [(0., surface[0]),
                (c-6.9-.56*np.sin(z*.72), surface[1]),
                (lo-1.87-.36*np.cos(z*.38), surface[2]),
                *rim,
                (hi+2.06+.34*np.sin(z*.86), surface[3]),
                (c+7.2+.53*np.cos(z*.67), surface[4]),
                (64., surface[5])]
        coords = np.vstack([np.linspace(a,b,n,endpoint=False)
                            for a,b,n in zip(keys,keys[1:],steps)] + [keys[-1]])
        if np.min(np.diff(coords[:,0])) <= 0:
            raise ValueError('Bank order')
        row = len(v)
        v.extend((x,y,z) for x,y in coords)
        if last is not None:
            wet = 21.5 < z <= 29.5 or 34.5 < z <= 45.5
            for i in range(len(coords)-1):
                if wet and first <= i < end:
                    continue
                x,y = last+i, row+i
                faces.extend(((x,y,y+1),(x,y+1,x+1)))
        last = row
    take, remap = np.unique(faces,return_inverse=True)
    xyz, tri = np.asarray(v)[take], remap.reshape(-1,3)
    face = xyz[tri]
    weight = np.cross(face[:,1]-face[:,0], face[:,2]-face[:,0])
    if weight[:,1].min() <= 0:
        raise ValueError('Inverted ash face')
    n = np.zeros_like(xyz)
    for j in range(3):
        np.add.at(n, tri[:,j], weight)
    n /= np.linalg.norm(n,axis=1)[:,None]
    # Project on the original dry plane. Feeding the steep terminal
    # shoulders into V inverts the texture across both ends of the river.
    x,_,z = xyz.T
    uv = np.column_stack(((x+.29*z)/3.05, 1.-(.68*z+.547)/3.05))
    tangent = np.cross([0.,0.,-1.],n)
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    return xyz, n, uv, np.column_stack((tangent,np.ones_like(x))), tri


def bake(raw):
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise ValueError("Review the original M896 crossing")
    old, groups = smdl(raw)
    xyz, normal, uv, tangent, tri = bank(old, groups)
    samples = np.unique(groups[ASH])
    dist, near = cKDTree(old[0][samples]).query(xyz, k=4)
    weights = 1./(dist*dist+.001)
    light = np.sum(old[2][samples[near]]*weights[:,:,None], axis=1)/weights.sum(1)[:,None]
    keep = groups[:ASH]+groups[ASH+1:]
    extra, remap = np.unique(np.concatenate(keep),return_inverse=True)
    output = np.split(remap.reshape(-1,3)+len(xyz),np.cumsum([len(t) for t in keep])[:-1])
    output.insert(ASH,tri)
    channels = [np.vstack((a, old[k][extra])) for k,a in
                ((0,xyz),(1,normal),(2,light),(4,uv),(8,tangent))]
    for k, scale in ((1,32767.),(2,255.),(4,32767.)):
        channels[k] = np.rint(channels[k]*scale)
    return encode(channels,output)


def files():
    src = LAND+'.mdl'
    key = LAND+'.pm'
    pm = (PRJ/KIT/key).read_bytes().replace(src.encode(),BAKE.encode())
    if pm.count(BAKE.encode()) != 1:
        raise ValueError('Check M896 model binding')
    return {BAKE:bake(read(KIT+src)), key:pm}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    args = parser.parse_args()
    for name, data in files().items():
        path = PRJ/KIT/name
        if args.apply:
            temp = path.with_suffix(path.suffix+'.new')
            with temp.open('xb') as output:
                output.write(data)
            temp.replace(path)
        if data != path.read_bytes():
            raise ValueError('Rebuild '+name)
        print(name, 'verified')


if __name__ == '__main__':
    main()
