"""Bring the M306 timber frame clear of the plaster after dressing the room."""
import hashlib
from pathlib import Path
import struct

import numpy as np

from borders.world import smdl


ROOM = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/resource/native_environment/m306_rs1_room.mdl"
SOURCE = "68d970435bf94497d6df4f5de89f440ef7792015f54176184ec10d032308a552"
FINISHED = "5d6b28abda70503c38925f2f8d6d9d2489eafc5f9895b8af6a3f80ece94a1cc5"
PROJECTION = 1 / 32  # metres, larger than the bevel on the timber edges


def frame(raw):
    channels, groups = smdl(raw)
    xyz = channels[0]
    wood = np.unique(groups[0])
    if np.intersect1d(wood, np.concatenate(groups[1:])).size:
        raise ValueError("Timber shares vertices with another material")
    if struct.unpack_from(">4B", raw, 14) != (0, 1, 0, 3):
        raise ValueError("Expected float32 positions first")
    out = bytearray(raw)
    points = np.frombuffer(out, ">f4", xyz.size, 28).reshape(-1, 3)
    # Taper along the sill and lintel where they join a post. Keep the floor
    # and the submerged doorway frame exactly where they were.
    timber = wood[xyz[wood, 1] > .94]
    for axis, centre in ((0, 2.75), (0, 13.25), (2, 10.25)):
        d = xyz[timber, axis] - centre
        weight = np.clip((.5 - np.abs(d)) / .25, 0, 1)
        points[timber, axis] += np.clip(d / .25, -1, 1) * PROJECTION * weight
    # The two end posts also show their cut face and top under the eaves.
    side = (xyz[timber, 0] <= 3.02) | (xyz[timber, 0] >= 12.98)
    tips = timber[side & (xyz[timber, 2] <= 5.5)]
    points[tips, 2] -= (5.5 - xyz[tips, 2]) * (PROJECTION / .5) * np.clip(xyz[tips, 1] - 1.5, 0, 1)
    cap = tips[xyz[tips, 1] > 3.25]
    points[cap, 1] += (xyz[cap, 1] - 3.25) * (PROJECTION / .25)
    return bytes(out)


def finish(raw):
    # The input is the dressed, optimized room shipped in v212. Never compound edits.
    digest = hashlib.sha256(raw).hexdigest()
    if digest == FINISHED:
        return raw
    if digest != SOURCE:
        raise ValueError("M306 layout has changed, check post and wall positions")
    result = frame(raw)
    if hashlib.sha256(result).hexdigest() != FINISHED:
        raise ValueError("Unexpected M306 output")
    return result


if __name__ == "__main__":
    raw = ROOM.read_bytes()
    result = finish(raw)
    if result != raw:
        ROOM.write_bytes(result)
