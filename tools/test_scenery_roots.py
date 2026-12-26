"""Check rendered prop roots, chest floors, pickup approaches and regeneration."""
import json
from pathlib import Path
import sys

import numpy as np

from egg_calcite import ENV, nearby, heights, triangles


ROOTS = {'M148': [1], 'M157': [7], 'M182': [1, 3, 5], 'M364': [33, 38, 98, 99, 149],
         'M382': [12], 'M384': [3, 5, 7], 'M385': [1, 2], 'M425': [14], 'M427': [4],
         'M481': [1, 2], 'M483': [9]}
CASES = """M131,12,90,19 M318,80,59,28 M425,84,70,40 M428,85,51,38 M254,4,68,10
M387,11,64,25 M430,21,23,33 M364,21,131,40 M384,11,40,27 M384,12,85,17
M425,10,86,21 M157,1,66,36 M432,9,94,17 M148,10,83,21 M382,13,56,26
M398,7,82,33 M405,11,56,35 M405,86,41,35 M483,82,145,35 M481,2,74,20
M481,4,86,35""".split()


def model(name):
    return np.concatenate(list(triangles(name)))


def check():
    env = json.loads((ENV / 'index.json').read_bytes())
    maps = json.loads((ENV.parent.parent / 'data/map.json').read_bytes())
    grids = np.load(Path(__file__).parent / 'borders/blocks.npz')
    for mid, ids in ROOTS.items():
        mesh = model(env[mid]['terrain'])
        for i in ids:
            prop, x, y, z, scale, yaw, *_ = env[mid]['placements'][i]
            v = model(prop).reshape(-1, 3)
            foot = np.unique(v[v[:, 1] <= v[:, 1].min() + .01], axis=0)
            for angle in (yaw, -yaw):
                c, s = np.cos(angle), np.sin(angle)
                pts = foot[:, [0, 2]] @ [[c, -s], [s, c]] * scale + [x, z]
                gap = y + scale * foot[:, 1] - heights(nearby(mesh, x, z, 3), pts)
                assert gap.max() <= .003 and np.median(gap) >= -.1, (mid, i, gap.min(), gap.max())
    for case in CASES:
        mid, k, ax, az = case.split(',')
        ev = maps[mid]['event'][f'#{k}#']
        x, y, z, _ = ev['pos']
        assert ev['role'] == 'itemchest' and ev['mdlid'] == 'CV036', case
        grid = grids[mid]
        assert grid[3, z, x] and grid[3, int(az), int(ax)], case
        assert np.hypot(x-int(ax), z-int(az)) <= 2.24, case
        seat = np.array([[x/2+dx, z/2+dz] for dx in (-.54, 0, .54) for dz in (-.44, 0, .44)])
        mesh = model(env[mid]['terrain'])
        h = heights(nearby(mesh, x/2, z/2, 1), seat)
        assert abs(h-y/2).max() < .1, (case, h)
        for prop, px, py, pz, scale, yaw, *_ in env[mid]['placements']:
            if np.hypot(px-x/2, pz-z/2) > 5:
                continue
            c, s = np.cos(yaw), np.sin(yaw)
            v = model(prop).reshape(-1, 3) @ [[c, 0, -s], [0, 1, 0], [s, 0, c]] * scale
            delta = v + [px-x/2, py-y/2-.34, pz-z/2]
            assert not np.all(abs(delta) < [.61, .34, .50], axis=1).any(), (case, prop)
    print(sum(map(len, ROOTS.values())), 'rendered roots and', len(CASES), 'clear chest seats and approaches')
    if '--rebuild' in sys.argv:
        import gen_maps
        for mid, (key, _, target) in gen_maps._CHEST_FOOTINGS.items():
            _, events = gen_maps.make(mid)
            assert events.ev[key]['pos'] == maps[mid]['event'][key]['pos'], mid
            assert events.ev[key]['pos'][:3] == target, mid
        print('Rebuilt', len(gen_maps._CHEST_FOOTINGS), 'chest locations')


if __name__ == '__main__':
    check()
