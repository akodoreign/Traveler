"""Restore the ash tile projection along the pilgrim road and the crater lip."""
import argparse
from hashlib import sha256
import struct

import numpy as np
from borders.world import KIT, PRJ, read, smdl

# Both flat ash layers use the same repeating 4.6-metre square, north edge at v=1.
TILES = (
    ("m437_oracle_lit", "m437_oracle", "m437_pilgrim_path",
     "47bfda131a5cea88df9b9eef1af51088be0993cd0c58c6e8026c7fed2761b5e8"),
    ("m443_oracle_cooling_banks", "m443_oracle_cooling_banks", "m443_crater_path",
     "9589f90f13a4ff53555e547228c9aec82eed72febf628d99920c1e09908d1e37"),
)


def repair(raw, expected):
    if sha256(raw).hexdigest() != expected:
        raise ValueError("Review the ash layer in the updated model.")
    ch, groups = smdl(raw)
    ids = np.unique(groups[0])
    assert not np.intersect1d(ids, np.vstack(groups[1:])).size
    assert np.all(ch[1][ids] == [0, 1, 0])
    uv = ch[0][ids][:, [0, 2]] / [4.6, -4.6] + [0, 1]
    # Verify the scale, direction and alignment against the undamaged
    # regions of the packed surface before rebuilding the projection.
    error = np.max(np.abs(ch[4][ids] - uv), axis=1)
    assert np.mean(error < .01) > .68 and error.max() > 10000.
    out = bytearray(raw)
    at = 14
    for _ in range(raw[9]):
        role, kind, _, width, _, _, _, count = struct.unpack_from(">6BII", raw, at)
        at += 14
        dtype = {1: ">f4", 4: ">i2", 5: "u1"}[kind]
        stream = np.frombuffer(out, dtype, count * width, at).reshape(count, width)
        if role == 4:
            stream[ids] = uv
        elif role == 8:
            stream[ids] = [32767, 0, 0, 32767]
        at += stream.nbytes
    return bytes(out)


def install(apply=False):
    for descriptor, source, target, digest in TILES:
        pm = PRJ / KIT / (descriptor + ".pm")
        dest = PRJ / KIT / (target + ".mdl")
        old = source + ".mdl"
        fixed = repair(read(KIT + old), digest)
        desc = pm.read_bytes().replace(old.encode(), dest.name.encode())
        assert desc.count(dest.name.encode()) == 1
        if apply:
            dest.write_bytes(fixed)
            pm.write_bytes(desc)
        assert dest.read_bytes() == fixed and pm.read_bytes() == desc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    install(parser.parse_args().apply)
