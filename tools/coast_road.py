"""Rebuild the flat path surfaces in the coast temple town and on the cliff path.

The original ground lost small triangles at edge joins. Fourteen of its cells
also used the shrine's red material. Keep the packed original as input.
The loose descriptor selects the repaired model on rebuilds and updates.
"""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import struct

import numpy as np

from borders.world import KIT, PRJ, read, smdl


@dataclass(frozen=True)
class Surface:
    prefix: str
    digest: str
    xsize: int
    zsize: int
    start: int
    height: float
    red: int
    path: int
    pads: tuple
    paint: int

    @property
    def source(self):
        return self.prefix + "_phoenix_coast.mdl"

    @property
    def dest(self):
        return self.prefix + "_phoenix_road.mdl"


# Half-metre cells. Preserve the scriptorium, inn, outfitter and inset jetty.
TOWN = Surface("m297", "7398e2e096440118932862564722f19eca5aa60c6ae0123b5bd011b3c65ef794",
               162, 56, 13, 2.0185546875, 8, 9,
               ((34, 50, 26, 34), (56, 66, 26, 32), (72, 82, 26, 32), (109, 110, 13, 15)), 10)
CLIFF = Surface("m298", "c54160f34e229f8c1d248bdc6fa1246ce9516a1958ff179ae7e0bc92be27aef4",
                132, 52, 0, 1.5185546875, 3, 4, (), 4)


def walkway(surface):
    width = surface.xsize + 1
    x, z = np.meshgrid(np.arange(width), np.arange(surface.start, surface.zsize+1))
    vertex = np.column_stack([x.ravel(), z.ravel()]) / 2.
    valid = np.ones((surface.zsize-surface.start, surface.xsize), dtype=bool)
    for x0, x1, z0, z1 in surface.pads:
        valid[z0-surface.start:z1-surface.start, x0:x1] = False
    a = np.arange(x.size).reshape(x.shape)[:-1, :-1][valid]
    faces = (a[:, None] + [0, width, width+1, 0, width+1, 1]).reshape(-1, 3)
    used, index = np.unique(faces, return_inverse=True)
    return vertex[used], index.reshape(-1, 3)


def shading(old, colors, grid):
    """Resample the baked shadow tints from adjacent vertices in world space."""
    # The old top surface has multiple copies of the same vertex at seams.
    # Average their colors before weighting by distance.
    pos, idx, counts = np.unique(old, axis=0, return_inverse=True, return_counts=True)
    avg = np.zeros((len(pos), 4))
    np.add.at(avg, idx.ravel(), colors)
    avg /= counts[:, None]
    result = np.empty((len(grid), 4))
    for start in range(0, len(grid), 96):
        stop = start + 96
        delta = pos[None, :, :] - grid[start:stop, None, :]
        sq = np.einsum("ijk,ijk->ij", delta, delta)
        ii = np.argpartition(sq, 3, axis=1)[:, :4]
        weights = 1. / (.003 + np.take_along_axis(sq, ii, axis=1))
        result[start:stop] = np.einsum("ij,ijk->ik", weights, avg[ii]) / weights.sum(1)[:, None]
    return np.rint(result * 255).astype("u1")


def rebuild(surface, data, *, tiered=False):
    if sha256(data).hexdigest() != surface.digest:
        raise ValueError("Inspect the changed coast before rebuilding the path.")
    ch, groups = smdl(data)
    p = ch[0]
    red = np.all(p[groups[surface.red], 1] == surface.height, axis=1)
    assert red.sum() == 2 * surface.paint
    groups[surface.red] = groups[surface.red][~red]
    # The Oracle street shares a material with its lower promenade and
    # underside. Keep those triangles and their original attribute streams.
    road = groups[surface.path]
    level = np.all(p[road, 1] == surface.height, axis=1)
    if not tiered and not np.all(level):
        raise ValueError("Review the additional levels of this road")
    old = np.unique(road[level])
    assert np.all(p[old, 1] == surface.height)
    assert all(not len(np.intersect1d(old, t)) for i, t in enumerate(groups) if i != surface.path)
    coords, faces = walkway(surface)
    offset = len(p)
    groups[surface.path] = np.concatenate((road[~level], faces + offset))
    positions = np.column_stack([coords[:, 0], np.full(len(coords), surface.height), coords[:, 1]])
    attrs = {0: positions, 1: [0, 32767, 0], 4: coords / [surface.xsize/2, surface.zsize/2],
             2: shading(p[old][:, [0, 2]], ch[2][old], coords), 8: [32767, 0, 0, -32767]}
    # Retain the five original vertex streams and their native encodings.
    # Drop the unused vertices of the old road and leave all other parts intact.
    used = np.unique(np.concatenate(groups))
    new = used[used >= offset] - offset
    orig = used[used < offset]
    assert np.array_equal(new, np.arange(len(coords)))
    out = bytearray(data[:10])
    out.extend(struct.pack(">I", 44 * len(used)))
    at = 14
    for _ in range(data[9]):
        role, kind, norm, width, stride, _, _, count = struct.unpack_from(">6BII", data, at)
        assert stride == 44 and count == len(p)
        out.extend(data[at:at+10] + struct.pack(">I", len(used)))
        at += 14
        dt = {1: ">f4", 4: ">i2", 5: "u1"}[kind]
        stream = np.frombuffer(data, dtype=dt, count=width*count, offset=at).reshape(count, width)
        out.extend(stream[orig].tobytes())
        out.extend(np.broadcast_to(np.asarray(attrs[role], dtype=dt), (len(new), width)).tobytes())
        at += stream.nbytes
    out.extend(data[at:at+5])
    at += 5
    for faces in groups:
        kind, size, n = struct.unpack_from(">3xBII", data, at)
        dtype = np.dtype({3: ">u2", 7: ">u4"}[kind])
        assert size == n*dtype.itemsize and len(used) - 1 <= np.iinfo(dtype).max
        remap = np.searchsorted(used, faces).astype(dtype)
        out.extend(data[at:at+4] + struct.pack(">II", remap.nbytes, remap.size))
        out.extend(remap.tobytes())
        out.extend(data[at+12+size:at+16+size])
        at += size+16
    out.extend(data[at:])
    return bytes(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    path = PRJ / KIT
    for surface in (TOWN, CLIFF):
        descriptor = (path / surface.source).with_suffix(".pm")
        model = rebuild(surface, read(KIT + surface.source))
        old = descriptor.read_bytes()
        result = old.replace(surface.source.encode(), surface.dest.encode())
        assert result.count(surface.dest.encode()) == 1
        if args.apply:
            (path / surface.dest).write_bytes(model)
            if result != old:
                descriptor.write_bytes(result)
        assert (path / surface.dest).read_bytes() == model and descriptor.read_bytes() == result


if __name__ == "__main__":
    main()
