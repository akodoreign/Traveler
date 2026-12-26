"""Check the Shadowlands crystal roots against the actual rendered cliff triangles."""
from collections import defaultdict
import json
from pathlib import Path

import numpy as np

from egg_calcite import ENV, heights, nearby, triangles


NAME = 'shadowlands_shards_story_palette'


def pieces():
    # A single model includes 13 separate blades and 12 small perimeter stones.
    mesh = np.concatenate(list(triangles(NAME)))
    vertices, ids = np.unique(mesh.reshape(-1, 3), axis=0, return_inverse=True)
    edges = defaultdict(set)
    for a, b, c in ids.reshape(-1, 3):
        edges[a].update([b, c])
        edges[b].update([a, c])
        edges[c].update([a, b])
    pending = set(edges)
    components = []
    while pending:
        group = [pending.pop()]
        for vertex in group:
            adj = edges[vertex] & pending
            pending.difference_update(adj)
            group.extend(adj)
        components.append(vertices[group])
    assert len(components) == 25, 'review changed model components'
    return np.concatenate(components), np.cumsum([0] + [len(c) for c in components[:-1]])


def check():
    env = json.loads((ENV / 'index.json').read_bytes())
    maps = json.loads((ENV.parent.parent / 'data/map.json').read_bytes())
    grids = np.load(Path(__file__).parent / 'borders/blocks.npz')
    verts, starts = pieces()
    blades = np.maximum.reduceat(verts[:, 1], starts) > .28
    assert blades.sum() == 13
    count = 0
    ridges = {'M173': 3, 'M458': 10, 'M460': 9}
    counts = {f'M{j}': 4 for j in range(465, 470)}
    counts.update(ridges)
    counts.update({'M172': 5, 'M176': 6, 'M459': 4})
    for mid, expected in counts.items():
        mesh = np.concatenate(list(triangles(env[mid]['terrain'])))
        rows = env[mid]['placements']
        ids = [i for i, row in enumerate(rows) if row[0] == NAME]
        assert len(ids) == expected, (mid, ids)
        for i in ids:
            _, x, y, z, size, yaw = rows[i]
            # The plain has two larger formations on wide outcrops.
            assert .25 <= size <= (1.27 if mid == 'M176' else 1.15), (mid, i, size)
            grid = grids[mid]
            ix, iz = int(x*2), int(z*2)
            if mid in ridges:
                # Some cliffs on the Fallen and Hiruma roads can be climbed.
                # Keep each crystal on high rock, clear of the road below.
                assert grid[0, iz, ix] >= 7 and grid[2, iz, ix] == 2, (mid, i, 'off ridge')
            else:
                assert not grid[3, iz, ix], (mid, i, 'on route')
            for key, e in maps[mid]['event'].items():
                if e.get('pos'):
                    ex, _, ez, *_ = e['pos']
                    assert np.hypot(ex/2-x, ez/2-z) > 1.55, (mid, i, key)
            local = nearby(mesh, x, z, 1.3)
            for angle in (yaw, -yaw):
                c, s = np.cos(angle), np.sin(angle)
                pts = verts[:, [0, 2]] @ [[c, -s], [s, c]] * size + [x, z]
                gap = y + size*verts[:, 1] - heights(local, pts)
                per_piece = np.minimum.reduceat(gap, starts)
                assert per_piece.max() < 0, (mid, i, 'floating', per_piece.max())
                assert per_piece.min() >= -.35*size, (mid, i, 'buried', per_piece.min())
                assert gap.max() > 1.4*size, (mid, i, 'hidden peak')
                tips = np.maximum.reduceat(gap, starts)[blades]
                assert tips.min() > .08*size, (mid, i, 'hidden blade', tips.min())
            count += 1
    print(count, 'crystal clusters and', count*len(starts), 'individually grounded pieces in both orientations')


if __name__ == '__main__':
    check()
