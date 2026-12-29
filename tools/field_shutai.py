"""Realign Shutai's two rear houses with tools/gen_maps.py.

For the old scenery pack only. Run python tools/field_shutai.py from the
repository root. The old source mesh stays in its immutable art pack. New
exports from the new map already have these positions. The runtime colliders
are generated independently by gen_maps. See also shutai.sk for reproducing
the exact cell delta on the shipped 1.02 data without remaking other maps.
"""
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '_art/sources/environment3d/scorpion-rework'))
import env_io

SOURCE = 'm349_rs1_town'
OUTPUT = 'm349_shutai_houses'


def translate(mdl, pm):
    buf = bytearray(mdl)
    env_io.DT.setdefault(5, ('u1', 1))
    attrs, groups = env_io.parse_smdl(buf)
    triangles = np.concatenate(groups).reshape(-1, 3)
    xyz = attrs[0]
    for cx in (30.5, 57.5):
        select = (abs(xyz[:, 0] - cx) < 3.8) & (xyz[:, 2] > 16.76)
        # Never shear a triangle or reapply the move to an updated export.
        if (select.sum() != 2479 or xyz[select, 2].max() > 20.72
                or np.any(np.ptp(select[triangles].astype(int), axis=1))):
            raise ValueError('Expected the unshifted rear house in the old pack')
        xyz[select, 2] += 2.5
    lo, hi = xyz.min(0), xyz.max(0)
    bounds = np.r_[.5 * (lo + hi), .5 * (hi - lo) + .005].tolist()
    desc = re.sub(r'bnd = \[.*?\]', 'bnd = ' + str(bounds), pm.decode('utf8'))
    return bytes(buf), desc.replace(SOURCE + '.mdl', OUTPUT + '.mdl').encode()


if __name__ == '__main__':
    result = translate(*(env_io.read(env_io.ENV + SOURCE + ext, False) for ext in ('.mdl', '.pm')))
    for ext, b in zip(('.mdl', '.pm'), result):
        (env_io.PROJ / env_io.ENV / (OUTPUT + ext)).write_bytes(b)
