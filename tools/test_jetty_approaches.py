"""Footing checks and repeatable walk-ins for the Floating Flowers and Wounded Lion chests."""
import json
from pathlib import Path
import sys

import numpy as np

from egg_calcite import ENV, heights, nearby, triangles

# Event and a reachable approach in built half-metre cells.
CASES = {'M175': (6, 78, 26), 'M385': (9, 55, 23), 'M397': (8, 56, 35),
         'M410': (8, 56, 18), 'M420': (10, 86, 21), 'M424': (22, 82, 12),
         'M429': (12, 115, 28), 'M468': (5, 46, 16), 'M489': (3, 55, 34)}
ROOTS = {'M175': [4], 'M385': [28, 29, 30], 'M420': [127], 'M468': [8], 'M489': [0, 1]}


def model(name):
    return np.concatenate(list(triangles(name)))


def placed(row, sign=1):
    prop, x, y, z, size, yaw, *_ = row
    c, s = np.cos(yaw), np.sin(yaw)*sign
    v = model(prop).reshape(-1, 3)
    return v @ [[c, 0, -s], [0, 1, 0], [s, 0, c]] * size + [x, y, z]


def check():
    env = json.loads((ENV / 'index.json').read_bytes())
    maps = json.loads((ENV.parent.parent / 'data/map.json').read_bytes())
    blocks = np.load(Path(__file__).parent / 'borders/blocks.npz')
    for mid, (num, ax, az) in CASES.items():
        d = env[mid]
        rows = d['placements']
        mesh = model(d['terrain'])
        ev = maps[mid]['event'][f'#{num}#']
        x, y, z, _ = ev['pos']
        assert ev['mdlid'] == 'CV036' and blocks[mid][3, az, ax], mid
        assert np.hypot(x-ax, z-az) <= 2.25, mid
        for i, row in enumerate(rows):
            if np.hypot(row[1]-x/2, row[3]-z/2) > 5 and i not in ROOTS.get(mid, []):
                continue
            for sign in (1, -1):
                v = placed(row, sign)
                # Earlier rubble and props passed through either the lid or the front lip.
                dists = abs(v-[x/2, y/2+.34, z/2])
                assert not np.all(dists < [.61, .34, .50], axis=1).any(), (mid, i, 'chest')
                if i in ROOTS.get(mid, []):
                    feet = np.unique(v[v[:, 1] <= v[:, 1].min()+.006], axis=0)
                    gap = feet[:, 1] - heights(nearby(mesh, row[1], row[3], 1.5), feet[:, [0, 2]])
                    assert gap.max() <= .004 and gap.min() >= -.1, (mid, i, gap.min(), gap.max())
        if mid == 'M385':
            for sign in (1, -1):
                rubble = placed(rows[18], sign)
                for idx in ROOTS[mid]:
                    r = rows[idx]
                    dists = abs(rubble - [r[1], 2.065, r[3]])
                    assert not np.all(dists < [.86, .58, .5], axis=1).any(), (mid, idx, 'shrine')
        if mid in ('M424', 'M429'):
            seat = np.array([[x/2+dx, z/2+dz] for dx in (-.59, 0, .59) for dz in (-.47, 0, .47)])
            h = heights(nearby(mesh, x/2, z/2, 1), seat)
            assert abs(h-y/2).max() < .1 and np.ptp(h) < .015, (mid, h)
    dock = env['M424']
    boat = placed(dock['placements'][24])
    # The pier starts at X=42 m. The old stern projected two metres into it.
    assert 41.6 < boat[:, 0].max() <= 41.99
    water = heights(nearby(model(dock['water']), 39.5, 3, 1), np.array([[39.5, 3.]]))[0]
    assert boat[:, 1].min() < water < boat[:, 1].max()
    print('Nine clear chest approaches, eight grounded props, three unobstructed shrines and one floating skiff')


def rebuild():
    import gen_maps
    maps = json.loads((ENV.parent.parent / 'data/map.json').read_bytes())
    for mid, key in (('M424', '#22#'), ('M429', '#12#')):
        m, ev = gen_maps.make(mid)
        target = maps[mid]['event'][key]
        assert ev.ev[key] == target, mid
        x, _, z, _ = target['pos']
        # A hidden stock tree still occupies (118,32) in the snow den.
        assert all(np.hypot(x-o['x'], z-o['z']) >= 3.5 for o in m.objs
                   if o['t'] == 'fb' and o['fbtype'] == 20), mid
    print('Both chest events rebuilt with matching IDs, rewards and locations')


def native():
    import playbot
    name = 'jetty_approaches'
    steps = ['wait 1200', 'hold up 850', 'untilmap M424 12000', 'wait 2800', 'pos',
             'goto 85 11 5800', 'goto 81.8 12 5800', 'face 80 12', 'wait 400',
             'shot jetty_approaches_landing', 'tap z', 'wait 1800',
             'goto 85 11 5800', 'goto 85 8.5 5800', 'face 86 7', 'tap z', 'wait 2000',
             'hold down 1250', 'untilmap M649 9000', 'pos',
             'warp M429 101 19', 'wait 1550', 'goto 115 19 5800', 'goto 115 28.4 5800',
             'face 115 30', 'wait 320', 'shot jetty_approaches_snow', 'tap z', 'wait 1750']
    _, late = playbot.launch(name, 'M649', 74, 72, steps, lead='P103', vars_='G000', lv='45',
                            secs=145, fast=True, quiet=True, hidden=True,
                            extra=['clock 12.0', 'clockspeed 0.01', 'clock0'])
    log = (Path(__file__).parent.parent / '_art/preview/bot' / name / 'log.txt').read_text(errors='replace')
    assert not late and 'BOT finished' in log
    for fault in ('BOT STUCK', 'BOT NOT', 'BOT jump', 'Exception in thread', 'compile error in /plugin'):
        assert fault not in log, fault
    for expected in ('BOT reached M424', 'Got 600 zeni!', 'MSG Boatman:', 'BOT reached M649', 'Rusty Blade!'):
        assert expected in log, expected
    print('Walked both dock transitions, talked to the boatman and collected both rewards')


if __name__ == '__main__':
    check()
    if '--rebuild' in sys.argv:
        rebuild()
    if '--engine' in sys.argv:
        native()
