"""Every authored panorama loads from the active game at full remaster resolution."""
from io import BytesIO
import json
from pathlib import Path

from PIL import Image

import human_fit as hf


def test_panoramas():
    maps = json.loads((hf.PROJECT / "data/map.json").read_bytes())
    tagged = [m["bg"]["tex"].lstrip("/") for m in maps.values()
              if (m.get("bg") or {}).get("tex", "").startswith("/resource/mapbg/")]
    files = set(tagged) | {"resource/mapbg/" + p.name for p in (hf.PROJECT / "resource/mapbg").glob("*.webp")}
    assert files and tagged
    for name in files:
        with Image.open(BytesIO(hf.read(name))) as image:
            assert image.width >= 3072 and image.height >= 1280, (name,image.size)
            image.load()
    print(len(files), "panoramas decoded,", len(tagged), "live map references")


if __name__ == "__main__":
    test_panoramas()
