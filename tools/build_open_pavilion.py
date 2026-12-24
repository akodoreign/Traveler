"""The judges' pavilion of the Council court (M653) with its front open. The model came as a closed house, so Isawa Rujo, Isawa Uona,
their desk and the phoenix screen stood unseen behind a paper wall. The front panels between the pillars are folded away (their
triangles become points, the file keeps its shape); a new name, because a packed file always wins over a loose one.
python -X utf8 -E tools/build_open_pavilion.py      (needs _art/sources; reads the packed model)"""
import os
import re
import struct
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_art", "sources", "environment3d", "scorpion-rework"))
import env_io  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "resource", "native_environment"))
OLD, NEW = "court_judges_pavilion", "court_judges_pavilion_open"
AT = (28.25, 2.0, 24.75)                                                  # where M653 has it, turned half round
BOX = ((26.42, 30.12), (3.05, 5.24), (23.05, 23.95))                       # the four front panels, between pillars, floor and beam


def main():
    pm = env_io.read(env_io.ENV + OLD + ".pm").decode("utf-8")
    ref = re.search(r'modeldata = "([^"]+)"', pm).group(1)
    raw = bytearray(env_io.read(env_io.ENV + ref if not ref.startswith("/") else ref))
    ch, groups = env_io.parse_smdl(bytes(raw))
    v = env_io.model(OLD)[0][0].astype(float)
    w = np.stack((AT[0] - v[:, 0], v[:, 1] + AT[1], AT[2] - v[:, 2]), 1)
    ok = np.all([(w[:, i] > lo) & (w[:, i] < hi) for i, (lo, hi) in enumerate(BOX)], 0)
    t = groups[0].reshape(-1, 3)
    c, n = w[t].mean(1), np.cross(w[t[:, 1]] - w[t[:, 0]], w[t[:, 2]] - w[t[:, 0]])
    flat = np.abs(n[:, 1]) > .8 * np.linalg.norm(n, axis=1) + 1e-12             # (floor and underside of the beam stay)
    mid = np.all([(c[:, i] > lo) & (c[:, i] < hi) for i, (lo, hi) in enumerate(BOX)], 0)
    gone = ok[t].all(1) | (mid & ~flat)                                         # (also the ones that reach past the panels)
    print(len(t), "triangles,", int(gone.sum()), "folded away;", len(groups), "group(s)")
    # the index block sits at the end: 12 bytes of head, the numbers, 4 bytes of check
    kind = np.uint16 if len(v) < 65536 else np.uint32
    for size, code in ((2, ">u2"), (4, ">u4"), (2, "<u2"), (4, "<u4")):
        old = t.astype(code).tobytes()
        i = raw.find(old)
        if i > 0:
            break
    assert i > 0, "index block not found"
    head = struct.unpack(">4BII", raw[i - 12:i])
    tail = bytes(raw[i + len(old):i + len(old) + 4])
    print("index block", code, "head", head, "tail", tail.hex(), "crc", "%08x" % zlib.crc32(old), "adler", "%08x" % zlib.adler32(old), "left", len(raw) - i - len(old) - 4)
    q = t.copy()
    q[gone] = q[gone][:, :1]
    raw[i:i + len(old)] = q.astype(code).tobytes()
    if tail == struct.pack(">I", zlib.crc32(old)):
        raw[i + len(old):i + len(old) + 4] = struct.pack(">I", zlib.crc32(q.astype(code).tobytes()))
    new = ref.replace(OLD, NEW)
    assert new != ref, ref
    print(ref, "->", new)
    if "--write" in sys.argv:
        open(os.path.join(OUT, os.path.basename(new)), "wb").write(raw)
        open(os.path.join(OUT, NEW + ".pm"), "w", encoding="utf-8", newline="\n").write(pm.replace(ref, new))


if __name__ == "__main__":
    main()
