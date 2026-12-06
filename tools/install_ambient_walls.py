"""Sample architectural finishes using existing legacy wall palette variants."""

import json
import sys
from pathlib import Path

import numpy as np
import gen_terrain_tex
import voxlib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_art" / "sources" / "environment3d"))
from ambient_voxel_material import sample_ramp, validate_ramp

RESOURCE = ROOT / "_tools" / "rpgcobo-tool" / "project" / "resource"
WALL = RESOURCE / "vox" / "map" / "wall" / "wall1.vox"
MAPVOX = RESOURCE / "map_vox.json"
SOURCE = ROOT / "_art" / "sources" / "environment3d" / "legacy_wall1_source.vox"
# Model number, parent name, original infill colors, texture, darkest-to-lightest slots.
FACES = (
    (11, "stone3", (34, 36), "rough_stone", (34, 36)),
    (34, "stone2", (13, 14), "rough_stone", (13, 14)),
    (15, "wood2p", (205,), "wood_vertical", (204, 205, 206)),
    (19, "wood2v", (205,), "wood", (204, 205, 206)),
    (28, "brick4", (42, 44, 45), "rough_stone", (42, 44, 45)),
    (45, "brick3", (19,), "rough_stone", (19, 20)),
    (51, "brick2", (19,), "rough_stone", (19, 20)),
    (53, "brick1", (19,), "rough_stone", (18, 19)),
    (30, "wood2", (205,), "wood", (204, 205, 206)),
    (39, "wood1", (203, 204), "wood", (203, 204)),
    (41, "woodv", (205,), "wood", (204, 205, 206)),
    (44, "woodp", (205,), "wood_vertical", (204, 205, 206)),
)


def install(path=WALL, source=SOURCE, mapvox=MAPVOX):
    original = voxlib.read_vox(str(source))
    current = voxlib.read_vox(str(path))
    if len(original["models"]) != 57 or len(current["models"]) != 57:
        raise ValueError("Unexpected legacy wall model layout")
    config = json.loads(mapvox.read_text(encoding="utf-8"))
    patterns = {}
    for mid, parent, colors, role, slots in FACES:
        if original["names"].get(mid) != "mid" or current["names"].get(mid) != "mid":
            raise ValueError(f"Unexpected {parent} wall component")
        variants = [entry for group in config.values() for entry in group.values()
                    if entry.get("vp0") == ["wall1", parent]]
        if not variants:
            raise ValueError(f"No map palette variants for {parent}")
        for entry in variants:
            values = entry.get("pal0", [])
            palette = dict(zip(values[::2], values[1::2]))
            validate_ramp(palette, slots, parent)
        size, base = original["models"][mid]
        current_size, cells = current["models"][mid]
        if size != current_size or not np.array_equal(base[:, :3], cells[:, :3]):
            raise ValueError(f"{parent} geometry differs from its source")
        selected = np.isin(base[:, 3], colors)
        if not selected.any() or not set(map(int, cells[selected, 3])).issubset(slots):
            raise ValueError(f"{parent} infill changed outside its expected palette")
        patterns[mid] = (selected, sample_ramp(role, (32, 32), slots))

    data = bytearray(path.read_bytes())
    offsets = [offset for offset in gen_terrain_tex.xyzi_offsets(data)
               if not isinstance(offset, tuple)]
    if len(offsets) != len(current["models"]):
        raise ValueError("Unexpected voxel chunk layout")
    for mid, (selected, pattern) in patterns.items():
        for index in np.flatnonzero(selected):
            x, _, z, _ = current["models"][mid][1][index]
            data[offsets[mid] + int(index) * 4 + 3] = pattern[31 - int(z) % 32, int(x) % 32]
    path.write_bytes(data)
    print(f"Sampled ambientCG materials into {len(FACES)} legacy wall faces")


if __name__ == "__main__":
    install()
