"""Install ambientCG Grass004 on the engine's legacy grass1 voxel tile."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import gen_terrain_tex
import voxlib

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "_art" / "sources" / "environment3d" / "surface_sources" / "ambientcg_Grass004_1K_Color.jpg"
RESOURCE = ROOT / "_tools" / "rpgcobo-tool" / "project" / "resource"
FLOOR = RESOURCE / "vox" / "map" / "floor" / "floor1.vox"
MAPVOX = RESOURCE / "map_vox.json"
ORIGINAL_MAPVOX = ROOT / "_tools" / "data_orig" / "vox_map" / "map_vox.json"
INDICES = (83, 131, 132, 133, 134)


def grass_sample(source):
    with Image.open(source) as image:
        image = image.convert("RGB")
        # A small central patch retains visible blades at the engine's 8×8 voxel resolution.
        side = min(image.width, image.height) // 8
        left, top = (image.width - side) // 2, (image.height - side) // 2
        image = image.crop((left, top, left + side, top + side)).resize((8, 8), Image.Resampling.BOX)
        indexed = image.quantize(colors=len(INDICES), method=Image.Quantize.MEDIANCUT,
                                 dither=Image.Dither.NONE)
        palette = np.array(indexed.getpalette()[:len(INDICES) * 3]).reshape(-1, 3)
        return np.array(indexed), palette


def install(source=SOURCE, floor=FLOOR, mapvox=MAPVOX, original_mapvox=ORIGINAL_MAPVOX):
    pattern, colors = grass_sample(source)
    vox = voxlib.read_vox(str(floor))
    ids = [i for i, name in vox["names"].items() if name == "grass1"]
    if len(ids) != 1:
        raise ValueError("Expected exactly one grass1 voxel model")
    mid = ids[0]
    size, cells = vox["models"][mid]
    if size != (8, 8, 3):
        raise ValueError(f"Unexpected grass1 dimensions: {size}")
    data = bytearray(floor.read_bytes())
    offsets = [o for o in gen_terrain_tex.xyzi_offsets(data) if not isinstance(o, tuple)]
    for i, (x, y, z, _) in enumerate(cells):
        if z >= size[2] - 2:
            data[offsets[mid] + i * 4 + 3] = INDICES[int(pattern[y, x])]

    original = json.loads(original_mapvox.read_text(encoding="utf-8"))
    raw = mapvox.read_bytes()
    current = json.loads(raw.decode("utf-8"))
    sample_rgb = colors.mean(axis=0)
    if np.any(sample_rgb == 0):
        raise ValueError("Grass source has a zero color channel")
    updated = 0
    for key, entry in current["floor0"].items():
        if entry.get("vp1") != ["floor1", "grass1"]:
            continue
        old = original["floor0"][key]["pal1"]
        old = dict(zip(old[::2], old[1::2]))
        factor = (np.ones(3) if key == "#0#" else
                  np.array(voxlib.decode_col(old[83]), dtype=float) / sample_rgb)
        pairs = dict(zip(entry["pal1"][::2], entry["pal1"][1::2]))
        high = old[83] & ~0xffffff
        for index, rgb in zip(INDICES, colors):
            r, g, b = np.clip(np.rint(rgb * factor), 0, 255).astype(int)
            pairs[index] = high | (int(b) << 16) | (int(g) << 8) | int(r)
        entry["pal1"] = [value for index in sorted(pairs) for value in (index, pairs[index])]
        updated += 1
    if not updated:
        raise ValueError("No map_vox grass1 entries found")
    text = json.dumps(current, ensure_ascii=False, indent="\t")
    if b"\r\n" in raw:
        text = text.replace("\n", "\r\n")
    floor.write_bytes(data)
    mapvox.write_bytes(text.encode("utf-8"))
    print(f"Installed Grass004 on grass1 and {updated} palette variants")


if __name__ == "__main__":
    install()
