"""Read native environment assets (loose first, then the active pack): SMDL models, .pm materials, textures."""
from functools import lru_cache
import io
import json
from pathlib import Path
import re
import struct
import zlib

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
PROJ = REPO / "_tools/rpgcobo-tool/project"
ENV = "resource/native_environment/"
STAGE = HERE / "stage"


@lru_cache(None)
def _active():
    a = json.loads((PROJ / "rtpacks/active.json").read_text())
    return a, PROJ / "rtpacks" / a["generation"]


def read(rel, stage_first=True):
    """rel like 'resource/native_environment/x.pm'. Staged > loose > packed."""
    for base in ((STAGE,) if stage_first else ()) + (PROJ,):
        p = base / rel
        if p.is_file():
            return p.read_bytes()
    a, gen = _active()
    e = a["entries"].get(rel)
    if e is None:
        raise FileNotFoundError(rel)
    with (gen / e[0]).open("rb") as f:
        f.seek(e[1])
        return zlib.decompress(f.read(e[2]))


def exists(rel):
    try:
        read(rel)
        return True
    except FileNotFoundError:
        return False


DT = {1: (">f4", 4), 4: (">i2", 2), 3: (">u2", 2), 7: (">u4", 4)}


def parse_smdl(b):
    assert b[:4] == b"SMDL", b[:8]
    n = b[9]
    pos = 14
    ch = {}
    for _ in range(n):
        role, kind, norm, width, stride, _z, offset, count = struct.unpack(">6BII", b[pos:pos + 14])
        pos += 14
        dt, size = DT[kind]
        arr = np.frombuffer(b, dtype=dt, count=count * width, offset=pos).reshape(count, width)
        pos += count * width * size
        ch[role] = arr
    pos += 4
    ng = b[pos]
    pos += 1
    groups = []
    for _ in range(ng):
        _a, _b, _c, kind, rawlen, count = struct.unpack(">4BII", b[pos:pos + 12])
        pos += 12
        dt, _ = DT[kind]
        groups.append(np.frombuffer(b, dtype=dt, count=count, offset=pos).astype(np.int64))
        pos += rawlen + 4
    return ch, groups


def parse_pm(text):
    mats = []
    for block in re.findall(r"\{\s*name = \"([^\"]+)\".*?texture0 = (null|\"[^\"]*\")", text, re.S):
        mats.append((block[0], None if block[1] == "null" else block[1].strip('"')))
    model = re.search(r'modeldata = "([^"]+)"', text).group(1)
    return model, mats


@lru_cache(256)
def texture(rel):
    try:
        im = Image.open(io.BytesIO(read(ENV + rel))).convert("RGB")
    except FileNotFoundError:
        im = Image.new("RGB", (4, 4), (255, 0, 255))
    w, h = im.size
    if max(w, h) > 512:
        im = im.resize((min(w, 512), min(h, 512)))
    return np.asarray(im, dtype=np.uint8)


@lru_cache(512)
def model(name):
    """-> list of (positions Nx3 world-local metres y-up, faces Kx3, uv Nx2, texture array or None)."""
    model_file, mats = parse_pm(read(ENV + name + ".pm").decode("utf-8", "replace"))
    ch, groups = parse_smdl(read(ENV + model_file))
    pos = ch[0].astype(np.float32)
    uv = ch.get(4)
    out = []
    for (mname, tex), ix in zip(mats, groups):
        tri = ix.reshape(-1, 3)
        out.append((pos, tri, None if uv is None else uv.astype(np.float32), texture(tex) if tex else None))
    return out
