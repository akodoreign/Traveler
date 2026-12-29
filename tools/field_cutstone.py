"""Seal the interiors exposed by the player cutaway in eight deep mazes.

The corridor floor and each cliff are outer faces only. Where the camera
cuts the cliff away, the sky can shine up through the shell. Add two rock
triangles inside the lowest solid layer. These rooms have no caves or
open water below the path. Use the surveyed dimensions for the footprint
and the surrounding red cliff material for the cut.

Run python -B tools/field_cutstone.py to verify, or add --apply to bake.
"""
import argparse
import re

import numpy as np

from borders.world import PRJ, KIT, blocks, text
from field_strata import encode

ROOMS = ('M458', 'M459', 'M460', 'M465', 'M466', 'M467', 'M468', 'M469')


def section(mid):
    spec = blocks(mid)
    width, depth = spec['W'], spec['D']
    base = int(spec['top'].min())
    if (width, depth, base) not in ((164, 68, 4), (164, 70, 3), (124, 64, 4)):
        raise ValueError('Survey new cutaway limits for '+mid)
    key = f'field_cutstone_{width}_{depth}_{base}'
    # Stay inside the rounded exterior and below the floor at all heights.
    inset = .2
    y = base * .5 - .075
    x, z = width * .5 - inset, depth * .5 - inset
    p = np.array([[inset, y, inset], [inset, y, z], [x, y, z], [x, y, inset]])
    n = np.tile([0, 32767, 0], (4, 1))
    color = np.tile([207, 207, 207, 255], (4, 1))
    uv = p[:, [0, 2]] / [1.96, -1.96] + [0., 1.]
    tangent = np.tile([32767, 0, 0, 32767], (4, 1))
    mdl = encode([p, n, color, uv, tangent], [np.array([[0, 1, 2], [0, 2, 3]])])

    desc = text(mid.lower()+'_deep_maze_lit')
    material, = [s for s in re.findall(r'\{\s*name\s*=.*?\}', desc, re.S)
                 if 'name = "waste_taint"' in s]
    center = (p.min(0)+p.max(0))*.5
    box = np.r_[center, np.ptp(p, axis=0)*.5+.025].round(4).tolist()
    pm = ('return {\nmodeldata = "'+key+'.mdl"\nbnd = '+str(box)
          +'\nmaterial = [\n  '+material+'\n]\n}\n')
    return key, {key+'.mdl': mdl, key+'.pm': pm.encode()}


def ledges():
    """Join the displaced riser faces to the ash on the stepped route."""
    from borders.world import read, smdl
    desc = text('m460_deep_maze_lit')
    raw = read(KIT+re.search(r'modeldata = "([^"]+)"', desc).group(1))
    ch, groups = smdl(raw)
    materials = re.findall(r'\{\s*name\s*=.*?\}', desc, re.S)
    p, n = ch[0], ch[1]
    # Walls have island normals. Merge material/UV seams before finding
    # exposed edges so two neighboring risers never acquire duplicate caps.
    edges, parts = [], []
    for slot, g in enumerate(groups):
        if 'name = "waste_taint"' in materials[slot]:
            continue
        side = g[(np.abs(n[g][:, :, 1]) < .0001).all(1)]
        edges.append(np.column_stack((side.ravel(), np.roll(side, -1, 1).ravel())))
        parts.append(np.full(3*len(side), slot))
    e, part = np.concatenate(edges), np.concatenate(parts)
    _, inverse = np.unique(p, axis=0, return_inverse=True)
    _, first, count = np.unique(np.sort(inverse.ravel()[e], axis=1), axis=0,
                                return_index=True, return_counts=True)
    boundary = first[count == 1]
    e, part = e[boundary], part[boundary]
    a, b = p[e[:, 0]], p[e[:, 1]]
    normal = n[e[:, 0]]
    # Winding B,A,A',B' closes the outer lip and its ends. Leave the
    # underside empty. Original cliff base and step height stay unchanged.
    up = np.cross(a-b, -normal)[:, 1]
    keep = ((np.maximum(a[:, 1],b[:, 1]) > 1.4) & (up >= 0.)
            & (np.minimum(a,b)[:, 0] > .1) & (np.maximum(a,b)[:, 0] < 81.9)
            & (np.minimum(a,b)[:, 2] > .1) & (np.maximum(a,b)[:, 2] < 34.9))
    e, part, normal = e[keep], part[keep], normal[keep]
    # At T junctions a long vertical edge can meet two shorter ones.
    # Split it where those endpoints fall, then discard matching pairs.
    lines = {}
    for i, j in e:
        if p[i,1] != p[j,1]:
            levels = lines.setdefault((p[i,0], p[i,2]), {})
            levels[p[i,1]], levels[p[j,1]] = i, j
    intervals, slots = [], []
    for (i, j), slot in zip(e, part):
        lo, hi = sorted((p[i,1],p[j,1]))
        levels = lines.get((p[i,0], p[i,2]), {})
        ids = [levels[y] for y in sorted(levels) if lo < y < hi]
        if p[i,1] > p[j,1]:
            ids.reverse()
        intervals.extend(zip([i]+ids, ids+[j]))
        slots.extend([slot]*(1+len(ids)))
    intervals = np.asarray(intervals)
    _, first, count = np.unique(np.sort(inverse.ravel()[intervals], axis=1),
                                axis=0, return_index=True, return_counts=True)
    exposed = first[count == 1]
    e, part = intervals[exposed], np.asarray(slots)[exposed]
    normal = n[e[:,0]]
    ab = p[e]
    rim = ab.copy()
    axis = np.abs(normal[:, None, :]) > .99
    rim = np.where(axis, np.round(rim*2)*.5, rim)
    offset = np.sum((ab-rim)*normal[:, None, :], axis=2)
    if not ((offset >= .018) & (offset <= .020)).all():
        raise ValueError('Review exposed ash offsets')
    rim[:, :, 1] += .0185546875
    xyz = np.concatenate([ab[:, ::-1], rim], axis=1)
    width = xyz[:, 1]-xyz[:, 0]
    ortho = np.cross(width, xyz[:, 2]-xyz[:, 1])
    ortho /= np.linalg.norm(ortho, axis=1)[:, None]
    tangent = width/np.linalg.norm(width, axis=1)[:, None]
    c = ch[2][e[:, [1,0,0,1]]] * 255.
    # Keep the edge's original UVs, with one texture-space bevel width
    # across the narrow returns. Copy the material and vertex lighting.
    uv = ch[4][e[:, [1,0,0,1]]].copy()
    along = uv[:, 1]-uv[:, 0]
    across = np.stack([-along[:, 1], along[:, 0]], axis=1)
    across *= (.026/2.6)/np.maximum(np.linalg.norm(across, axis=1)[:, None], 1.e-7)
    uv[:, 2:] += across[:, None]
    ids = np.arange(xyz.size//3).reshape(-1,4)
    slots = np.unique(part)
    faces = [ids[part == k][:, [0,1,2,0,2,3]].reshape(-1,3) for k in slots]
    flat = xyz.reshape(-1,3)
    t = np.c_[tangent, np.ones(len(tangent))]
    mdl = encode([flat, ortho.repeat(4, axis=0)*32767., c.reshape(-1,4),
                  uv.reshape(-1,2), t.repeat(4, axis=0)*32767.], faces)
    key = 'field_ash_ledges_m460'
    center = (flat.min(0)+flat.max(0))*.5
    box = np.r_[center, np.ptp(flat, axis=0)*.5+.025].round(4).tolist()
    pm = ('return {\nmodeldata = "'+key+'.mdl"\nbnd = '+str(box)
          +'\nmaterial = [\n'+''.join('  '+materials[k]+'\n' for k in slots)+']\n}\n')
    return key, {key+'.mdl': mdl, key+'.pm': pm.encode()}



def files():
    _, assets = ledges()
    for mid in ROOMS:
        key, batch = section(mid)
        for name, data in batch.items():
            if assets.setdefault(name, data) != data:
                raise ValueError('Inconsistent rock material for '+mid)
    return assets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    import json
    index = json.loads((PRJ / KIT / 'index.json').read_bytes())
    for mid in ROOMS:
        expected = [section(mid)[0]]
        if mid == 'M460':
            expected.append('field_ash_ledges_m460')
        installed = [row for row in index[mid]['placements']
                     if row[0].startswith(('field_cutstone_', 'field_ash_ledges_'))]
        if (index[mid]['terrain'] != mid.lower()+'_deep_maze_lit' or
                installed != [[key, 0., 0., 0., 1., 0.] for key in expected]):
            raise ValueError('Check native environment placements on '+mid)
    for name, data in files().items():
        target = PRJ / KIT / name
        if args.apply:
            tmp = target.with_suffix(target.suffix+'.new')
            with tmp.open('xb') as out:
                out.write(data)
            tmp.replace(target)
        if target.read_bytes() != data:
            raise ValueError("Rebuild "+name)
        print(name, 'verified')


if __name__ == '__main__':
    main()
