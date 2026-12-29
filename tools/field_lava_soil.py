"""Bake a continuous M450 path and shoulders under the five lava pools.

The original land mask and rise are in
_art/sources/environment3d/volcanic-route/lava-trees-glade/build_lava_glade.py.
Retessellate the damaged soil, reusing the unmodified lava lips, painted
atlas and baked vertex lighting. Read the source SMDL from the pack,
never the previous result. Use --apply to rebuild instead of verify.
"""
import argparse
import hashlib

import numpy as np
from scipy.spatial import cKDTree

from borders.world import PRJ, KIT, read, smdl
from field_strata import encode

LAND = 'm450_lava_glade'
BAKE = 'm450_fitted_soil.mdl'
SOURCE = 'd812135aae710a108e3dbb732a2c9bd547ddeab4f1c03ddb057351c7b63cd9c6'
POOLS = (
    (41.63, 6.47, 1.44, .67), (44.59, 6.22, 1.02, .61),
    (44.18, 12.62, 2.14, .88), (48.33, 12.84, 1.77, .79),
    (51.32, 13.26, .85, .54),
)


def soil():
    # One shared edge between every adjacent pair of half-metre cells.
    z, x = np.indices((73, 169))
    x, z = x*.5-4., z*.5-6.
    u, v = x[:-1,:-1]+.25, z[:-1,:-1]+.25
    wet = np.zeros_like(u, dtype=bool)
    for a, b, rx, rz in POOLS:
        wet |= ((u-a)/rx)**2 + ((v-b)/rz)**2 < 1.10
    if wet.sum() != 73:
        raise ValueError("Review the five pool openings")
    ids = np.arange(x.size).reshape(x.shape)[:-1,:-1]
    corners = ids[~wet, None] + [0,169,170,1]
    triangles = corners[:, [0,1,2,0,2,3]].reshape(-1,3)
    # The fifth pool has a rounded basalt rim. One corner of the wet mask
    # at x51.5, z13.5 reaches past that rim. Keep only the covered half open.
    index, = ids[(u == 51.75) & (v == 13.75)]
    triangles = np.vstack([triangles,index+np.array([169,170,1])])
    take, inverse = np.unique(triangles.ravel(),return_inverse=True)
    x, z = x.ravel()[take], z.ravel()[take]
    a = np.clip((z-18.9)/6.1,0.,1.)
    lift = a*a*(3.-2.*a)
    depth = .58+.20*np.sin(x*.51)+.18*np.cos(x*.237)
    y = 2.052+lift*depth
    dx = lift*(.20*.51*np.cos(x*.51)-.18*.237*np.sin(x*.237))
    dz = depth*6.*a*(1.-a)/6.1
    normal = np.column_stack((-dx, np.ones_like(x), -dz))
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    tangent = np.column_stack((np.ones_like(x),dx,np.zeros_like(x)))
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    # The packed V axis is inverted by the source export.
    uv = np.clip(np.column_stack((x/76.,1.-z/25.)),.003,.997)
    return (np.column_stack((x,y,z)), normal, uv,
            np.column_stack((tangent,np.ones_like(x))), inverse.reshape(-1,3))


def bake(raw):
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise ValueError("Review the original M450 soil and volcanic rims")
    old, groups = smdl(raw)
    xyz, normal, uv, tangent, tri = soil()
    samples = np.unique(groups[0])
    dist, near = cKDTree(old[0][samples]).query(xyz, k=4)
    weights = 1./(dist*dist+.001)
    light = np.sum(old[2][samples[near]]*weights[:,:,None], axis=1)/weights.sum(1)[:,None]
    extra, remap = np.unique(np.concatenate(groups[1:]),return_inverse=True)
    rims = np.split(remap.reshape(-1,3)+len(xyz), [len(groups[1])])
    channels = [np.vstack((a, old[k][extra])) for k,a in
                ((0,xyz),(1,normal),(2,light),(4,uv),(8,tangent))]
    for k, scale in ((1,32767.),(2,255.),(4,32767.)):
        channels[k] = np.rint(channels[k]*scale)
    return encode(channels,[tri,*rims])


def files():
    src = LAND+'.mdl'
    key = LAND+'.pm'
    pm = (PRJ/KIT/key).read_bytes().replace(src.encode(),BAKE.encode())
    if pm.count(BAKE.encode()) != 1:
        raise ValueError('Check M450 model binding')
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
