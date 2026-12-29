"""Restore the paving at the Oracle's shrine without touching the doors or roofs."""
from argparse import ArgumentParser
from hashlib import sha256
import struct

import numpy as np

from borders.world import KIT, PRJ, read, smdl
from coast_road import shading

SOURCE = "m438_oracle_shrine_exterior"
DEST = "m438_oracle_paving.mdl"
ORIGINAL = "0d43f83db0dcc07df6f545223b12546bd229dea68dad45889201d0de34143e39"
ROAD, SCARLET = 7, 8
HEIGHT = 2.0185546875


def repair(data):
    if sha256(data).hexdigest() != ORIGINAL:
        raise ValueError("Review the changed shrine exterior before rebuilding the paving.")
    ch, groups = smdl(data)
    pos = ch[0]
    # Only the upward-facing street. Other levels include foundations and a lower floor.
    def street(tri):
        return np.all(pos[tri, 1] == HEIGHT, axis=1)

    scarlet = groups[SCARLET]
    road = groups[ROAD]
    red = street(scarlet)
    flat = street(road)
    patch = np.unique(scarlet[red])
    old = np.unique(road[flat])
    ids = np.union1d(old, patch)
    assert red.sum() == 20 and len(patch) == 40
    assert np.all(ch[1][ids] == [0, 1, 0])
    other = [t for i, t in enumerate(groups) if i not in (ROAD, SCARLET)]
    assert not np.intersect1d(ids, np.concatenate(other + [road[~flat], scarlet[~red]])).size
    groups[ROAD] = np.concatenate((road, scarlet[red]))
    groups[SCARLET] = scarlet[~red]

    # The flat ground has a single 84 by 31 metre texture. The old split
    # triangles sometimes stretched a single metre across hundreds of repeats.
    out = bytearray(data)
    at = 14
    for _ in range(data[9]):
        role, kind, _, width, _, _, _, count = struct.unpack_from(">6BII", data, at)
        at += 14
        dtype = {1: ">f4", 4: ">i2", 5: "u1"}[kind]
        stream = np.frombuffer(out, dtype, count * width, at).reshape(count, width)
        if role == 4:
            stream[ids] = pos[ids][:, [0, 2]] / [84, 31]
        elif role == 8:
            stream[ids] = [32767, 0, 0, -32767]
        elif role == 2:
            stream[patch] = shading(pos[old][:, [0, 2]], ch[2][old], pos[patch][:, [0, 2]])
        at += stream.nbytes
    at += 5
    result = out[:at]
    for i, tri in enumerate(groups):
        kind, size, count = struct.unpack_from(">3xBII", data, at)
        if i in (ROAD, SCARLET):
            assert kind == 7 and size == 4 * count
            result.extend(data[at:at + 4])
            result.extend(struct.pack(">II", 4 * tri.size, tri.size))
            result.extend(tri.astype(">u4").tobytes())
            result.extend(data[at + 12 + size:at + 16 + size])
        else:
            result.extend(data[at:at + 16 + size])
        at += 16 + size
    result.extend(data[at:])
    assert len(result) == len(data)
    return bytes(result)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    pm = PRJ / KIT / (SOURCE + ".pm")
    dest = PRJ / KIT / DEST
    changed = repair(read(KIT + SOURCE + ".mdl"))
    desc = pm.read_bytes().replace((SOURCE + ".mdl").encode(), DEST.encode())
    assert desc.count(DEST.encode()) == 1
    if args.apply:
        dest.write_bytes(changed)
        pm.write_bytes(desc)
    assert pm.read_bytes() == desc and dest.read_bytes() == changed
