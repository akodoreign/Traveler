"""Repair texture projection on the single shared day and night Coast Road surface."""
from argparse import ArgumentParser
from hashlib import sha256
import struct

import numpy as np

from borders.world import KIT, PRJ, read, smdl

ORIGINAL = "m102_sculpted_coastal_bluffs_limestone_dressed.mdl"
SOURCE_SHA = "b017c6a2495c7025e94c388f02a77a94cf920d73e442db27f8a3740ed6650c39"
DESCRIPTOR = "m102_cm_ground.pm"
DEST = "m102_gravel_verge.mdl"


def project(points):
    # The atlas follows the original 96-metre shore. Keep the original
    # quantized edge samples from x=0 and 96, z=7 and 13.5. The brown
    # footpath up to the cave is painted into this same tile at x=48.
    return ((points[:, [0, 2]] - [0., 7.]) * [16372. / 96., 4615. / 6.5] + [6., 31.]) / 16384.


def repair(data):
    if sha256(data).hexdigest() != SOURCE_SHA:
        raise ValueError("Recheck the ground material and its edge samples against the changed source.")
    ch, groups = smdl(data)
    ids = np.unique(groups[0])
    assert len(ids) == 34500 and np.all(ch[1][ids] == [0, 1, 0])
    assert not np.intersect1d(ids, np.vstack(groups[1:])).size
    # Rebuild only the diffuse and normal map coordinates of the upper
    # surface. The bad unwrap also reversed the tangent on 9,893 vertices.
    out = bytearray(data)
    at = 14
    for _ in range(data[9]):
        role, kind, _, width, _, _, _, count = struct.unpack_from(">6BII", data, at)
        at += 14
        dtype = {1: ">f4", 4: ">i2", 5: "u1"}[kind]
        stream = np.frombuffer(out, dtype, count * width, at).reshape(count, width)
        if role == 4:
            stream[ids] = project(ch[0][ids])
        elif role == 8:
            stream[ids] = [32767, 0, 0, -32767]
        at += stream.nbytes
    return bytes(out)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    desc = PRJ / KIT / DESCRIPTOR
    dest = PRJ / KIT / DEST
    fixed = repair(read(KIT + ORIGINAL))
    updated = desc.read_bytes().replace(ORIGINAL.encode(), DEST.encode())
    assert updated.count(DEST.encode()) == 1
    if args.apply:
        dest.write_bytes(fixed)
        desc.write_bytes(updated)
    assert dest.read_bytes() == fixed and desc.read_bytes() == updated
