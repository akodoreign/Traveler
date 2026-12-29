"""Pictures of finished art as WebP under their old names (the game looks at a file's content): colour 93, relief 96, shine 88 of 100.
    venv/Scripts/python -X utf8 -E tools/art_shrink.py native_human native_tailoring ...      in remaster/out/resource; what is WebP already stays"""
from concurrent.futures import ProcessPoolExecutor
import io
from pathlib import Path
import re
import sys

from PIL import Image

OUT = Path("E:/TravelerStage/remaster/out/resource")


def one(path):
    data = path.read_bytes()
    if data[:4] == b"RIFF":
        return 0, 0
    im = Image.open(io.BytesIO(data))
    alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
    quality = 96 if re.search(r"_(n|sfn|nrm|normal)\.", path.name) else 88 if re.search(r"_(s|sfs|m|matter|orm)\.", path.name) else 93
    out = io.BytesIO()
    im.convert("RGBA" if alpha else "RGB").save(out, format="WEBP", quality=quality, method=4, exact=True)
    if len(out.getvalue()) < len(data):
        path.write_bytes(out.getvalue())
        return len(data), len(out.getvalue())
    return 0, 0


if __name__ == "__main__":
    files = [p for d in sys.argv[1:] for p in (OUT / d).rglob("*.png")]
    with ProcessPoolExecutor(5) as pool:
        done = [r for r in pool.map(one, files, chunksize=4) if r[0]]
    print(len(done), "pictures,", round(sum(a for a, _ in done) / 1e6), "MB ->", round(sum(b for _, b in done) / 1e6), "MB")
