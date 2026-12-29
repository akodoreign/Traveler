"""Check live shoreline coverage, painted frames and the two tidal crossing masks."""
from io import BytesIO
import re
from pathlib import Path

import numpy as np
from PIL import Image

import human_fit as hf
import water_forge as wf


def test_waters():
    rows = re.findall(r'\["(M\d+)"\] = (\{.*\})', wf.DATA.read_text(encoding="utf8"))
    expected = {k: v for k, v in hf.table("native_environment/index.json").items() if v.get("water")}
    assert len(rows) == len(expected) and set(dict(rows)) == set(expected)
    tex = wf.ENV + "tex/"
    assert hf.exists(tex + "nw_ripple.png")
    live = 0
    frames = set()
    for m, row in rows:
        item = expected[m]
        kind = wf.kind_of(item)
        assert f'kind = "{kind}"' in row, m
        if kind in ("lava", "chart", "still", "blood"):
            assert "rect" not in row
            continue
        seq = item.get("waterSequence") or {}
        prefix = seq.get("prefix", "storm" if kind == "storm" else "surf")
        n = seq.get("frames", 16 if kind == "storm" else 32)
        assert n > 0
        for i in range(n):
            path = tex + f"{prefix}{i:02d}.png"
            assert hf.exists(path), path
            frames.add(path)
        name = tex + "nw_" + m + ".webp"
        image = np.asarray(Image.open(BytesIO(hf.read(name))))
        assert max(image.shape) <= 1024 and image[..., 2].max() == 255, name
        assert image[..., 0].min() < image[..., 0].max(), name
        a, b, w, h = (float(x) for x in re.search(r'rect = \[(.*)\]', row)[1].split(","))
        assert w > 0 and h > 0
        if m in ("M212", "M236"):
            def pixel(x, z):
                return image[int((z-b)/h*len(image)), int((x-a)/w*image.shape[1])]
            assert pixel(43, 10)[2] == (0 if m == "M212" else 255)
            assert pixel(15, 10)[2] == 0
            assert pixel(30, 3)[2] == 255
        live += 1
    print(f"{live} animated shoreline maps, {len(rows)-live} special sequences and {len(frames)} distinct source frames checked")


if __name__ == "__main__":
    test_waters()
