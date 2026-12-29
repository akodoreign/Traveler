"""Bayushi hedge collision, display mesh and optional player routes. Run with --engine for both directions."""
import json
from pathlib import Path
import re
import sys

import numpy as np

from egg_calcite import ENV, heights, nearby, triangles


def static():
    with np.load(Path(__file__).parent / 'borders/blocks.npz') as grids:
        block = grids['M586']
    env = json.loads((ENV / 'index.json').read_bytes())
    mesh = np.concatenate(list(triangles(env['M586']['terrain'])))
    for x in (53, 59, 65):
        for z in (10, 11):
            assert block[:, z, x].tolist() == [4, 4, 2, 1], (x, z)
        local = nearby(mesh, x/2, 5.6, 1.2)
        points = np.array([[a, b] for a in np.arange(x/2-.03, x/2+.54, .03) for b in np.arange(5.08, 6.45, .03)])
        assert np.allclose(heights(local, points), 2.), x
        assert heights(local, np.array([[x/2+.25, 4.8]]))[0] > 4., x
    print('M586 has a continuous floor and retains the hedge behind all three openings')


def check_handoff(log):
    # Both a successful and a failed rumour roll count as a visit. G833 records
    # successes, while G835 and G836 record the actual conversations.
    for expected in ('var G835 = true', 'var G836 = false', 'var G836 = true', 'var G837 = true', 'BOT reached M588'):
        assert expected in log, expected
    assert log.index('var G836 = false') < log.index('var G836 = true')


def native():
    import playbot
    def test(name, x, z, steps, flags, lead):
        _, late = playbot.launch(name, 'M586', x, z, steps, vars_=flags, lead=lead,
                                choice='0,0,1,0', lv='45', secs=130, quiet=True, hidden=True,
                                extra=['clock 12.0', 'clockspeed 0.01', 'clock0'])
        log = (Path(__file__).parent.parent / '_art/preview/bot' / name / 'log.txt').read_text(errors='replace')
        assert not late and 'BOT finished' in log, name
        for fault in ('BOT jump', 'BOT STUCK', 'BOT NOT', 'Exception in thread', 'BOT warped', 'compile error in /plugin'):
            assert fault not in log, (name, fault)
        return log

    route = [(74, 11.5), (62, 11.5), (57, 11.5), (50, 11.5), (38, 11.5), (74, 11.5)]
    steps = ['wait 1400'] + [f'goto {x} {z} 6000' for x, z in route]
    log = test('bayushi_path', 74, 5, steps, 'G000,G1767', 'P103')
    walked = re.findall(r'BOT at M586 ([\d.]+) ([\d.]+) y([\d.]+)', log)
    assert len(walked) == len(route), walked
    for (x, z), (a, b, y) in zip(route, walked):
        assert np.hypot(float(a)-x, float(b)-z) <= 1.0 and abs(float(y)-4.8) < .2, walked

    start = 'G831,G832,G834,G833=1,G1227=197,G060=46,G1244=2'
    steps = ['wait 1300', 'pos', 'shot bayushi_memorial_before', 'goto 57 11.7 4600', 'pos',
             'shot bayushi_memorial_mantis', 'talkto 57 10', 'wait 1150', 'vars G833 G835 G836',
             'goto 62 11.7 4500', 'pos', 'talkto 62 10', 'until G837 12000', 'untilmap M588 18000', 'wait 1350',
             'vars G833 G835 G836 G837 G838 G839']
    log = test('bayushi_memorial', 50, 11, steps, start, 'P105')
    check_handoff(log)
    print('Walked M586 in both directions and completed both conversations through M588 without a jump')


if __name__ == '__main__':
    static()
    if '--engine' in sys.argv:
        native()
