"""Join and texture the single shared day and night Coast Road surface."""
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


def road_edge(points, triangles, level):
    """Ordered outer chain between the path and grass, ignoring split UV indices."""
    faces = triangles[(points[triangles, 1] == level).all(axis=1)]
    edges = np.stack((faces, np.roll(faces, -1, axis=1)), axis=2).reshape(-1, 2)
    z = points[edges, 2]
    edges = edges[((z > 12) & (z < 13)).all(axis=1)]
    coords, indices = np.unique(points[edges].reshape(-1, 3), axis=0, return_inverse=True)
    pairs, counts = np.unique(np.sort(indices.reshape(-1, 2), axis=1), axis=0, return_counts=True)
    boundary = pairs[counts == 1]
    if (len(boundary) != 128 or not np.array_equal(boundary[:-1, 1], boundary[1:, 0])):
        raise ValueError("Expected one continuous Coast Road edge")
    return coords[np.unique(boundary)]


def join_verge(points, triangles):
    # The two separately tessellated edges have the same 128 segments but
    # differ in all three axes. Match every pair, including at the bends.
    road = road_edge(points, triangles, 2.0185546875)
    grass = road_edge(points, triangles, 2.091796875)
    ids = np.unique(triangles)
    ids = ids[points[ids, 1] == grass[0, 1]]
    x, _, z = points[ids].T
    edge_x = np.interp(x, grass[:, 0], road[:, 0])
    edge_z = np.interp(x, grass[:, 0], road[:, 2])
    grass_z = np.interp(x, grass[:, 0], grass[:, 2])
    # Ease the rise into the turf over 60 cm, leaving the cliff and cave
    # footings at their original heights. Zero slope at both ends.
    width = .60
    t = np.clip((z - grass_z) / width, 0., 1.)
    weight = (1. - t)**2 * (1. + 2. * t)
    points[ids, 0] += (edge_x - x) * weight
    points[ids, 2] += (edge_z - grass_z) * weight
    points[ids, 1] += (road[0, 1] - grass[0, 1]) * weight
    # Project UVs from the same float32 positions the engine will read.
    points[ids] = points[ids].astype('f4')
    dz = 6. * t * (1. - t) * (grass[0, 1] - road[0, 1]) / width
    dx = -dz * np.interp(points[ids, 0], road[:, 0], np.gradient(road[:, 2], road[:, 0]))
    normal = np.column_stack((-dx, np.ones_like(dx), -dz))
    tangent = np.column_stack((np.ones_like(dx), dx, np.zeros_like(dx)))
    def pack(v):
        return np.rint(v * (32767 / np.linalg.norm(v, axis=1, keepdims=True)))
    return ids, pack(normal), pack(tangent)


def repair(data):
    if sha256(data).hexdigest() != SOURCE_SHA:
        raise ValueError("Recheck the ground material and its edge samples against the changed source.")
    ch, groups = smdl(data)
    ids = np.unique(groups[0])
    assert len(ids) == 34500 and np.all(ch[1][ids] == [0, 1, 0])
    assert not np.intersect1d(ids, np.vstack(groups[1:])).size
    turf, normals, tangents = join_verge(ch[0], groups[0])
    # Reproject from final positions. The bad unwrap also reversed the
    # tangent on 9,893 vertices.
    out = bytearray(data)
    at = 14
    for _ in range(data[9]):
        role, kind, _, width, _, _, _, count = struct.unpack_from(">6BII", data, at)
        at += 14
        dtype = {1: ">f4", 4: ">i2", 5: "u1"}[kind]
        stream = np.frombuffer(out, dtype, count * width, at).reshape(count, width)
        if role == 0:
            stream[turf] = ch[0][turf]
        elif role == 1:
            stream[turf] = normals
        elif role == 4:
            stream[ids] = project(ch[0][ids])
        elif role == 8:
            stream[ids] = [32767, 0, 0, -32767]
            stream[turf, :3] = tangents
        at += stream.nbytes
    return bytes(out)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    desc = PRJ / KIT / DESCRIPTOR
    dest = PRJ / KIT / DEST
    fixed = repair(read(KIT + ORIGINAL))
    updated = read(KIT + DESCRIPTOR).replace(ORIGINAL.encode(), DEST.encode())
    assert updated.count(DEST.encode()) == 1
    if args.apply:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(fixed)
        desc.write_bytes(updated)
    else:
        assert read(KIT + DEST) == fixed and read(KIT + DESCRIPTOR) == updated
