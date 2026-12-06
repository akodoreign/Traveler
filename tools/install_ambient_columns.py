"""Sample wood and stone into the shafts of selected legacy pillars."""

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
COLUMN = RESOURCE / "vox" / "map" / "column" / "column1.vox"
MAPVOX = RESOURCE / "map_vox.json"
SOURCE = ROOT / "_art" / "sources" / "environment3d" / "legacy_column1_source.vox"
SHAFTS = (
    (30, "r1", "rough_stone", (41, 42, 43, 44, 45)),
    (33, "pillar8", "rough_stone", (41, 42, 43, 44, 45)),
    (36, "pillar7", "beam", (209, 210)),
    (25, "pillar9", "rough_stone", (52, 53, 54)),
    (66, "pillar4", "beam", (209, 210, 211)),
    (69, "pillar3", "rough_stone", (53, 54, 55, 56)),
)


def install(path=COLUMN, source=SOURCE, mapvox=MAPVOX):
    original = voxlib.read_vox(str(source))
    current = voxlib.read_vox(str(path))
    if len(original["models"]) != 74 or len(current["models"]) != 74:
        raise ValueError("Unexpected legacy pillar model layout")
    config = json.loads(mapvox.read_text(encoding="utf-8"))
    updates = {}
    for mid, parent, role, ramp in SHAFTS:
        if original["names"].get(mid) != "mid" or current["names"].get(mid) != "mid":
            raise ValueError(f"{parent} shaft changed")
        variants = [entry for group in config.values() for entry in group.values()
                    if entry.get("vp0") == ["column1", parent]]
        if not variants:
            raise ValueError(f"No map palette variants for {parent}")
        for entry in variants:
            values = entry.get("pal0", [])
            validate_ramp(dict(zip(values[::2], values[1::2])), ramp, parent)
        size, base = original["models"][mid]
        current_size, cells = current["models"][mid]
        if size != current_size or not np.array_equal(base[:, :3], cells[:, :3]):
            raise ValueError(f"{parent} geometry differs from its source")
        selected = np.isin(base[:, 3], ramp)
        if not selected.any() or not set(map(int, cells[selected, 3])).issubset(ramp):
            raise ValueError(f"{parent} surface changed outside its expected palette")
        updates[mid] = selected, sample_ramp(role, (32, 32), ramp)

    data = bytearray(path.read_bytes())
    offsets = [offset for offset in gen_terrain_tex.xyzi_offsets(data)
               if not isinstance(offset, tuple)]
    if len(offsets) != len(current["models"]):
        raise ValueError("Unexpected pillar voxel chunk layout")
    for mid, (selected, pattern) in updates.items():
        for index in np.flatnonzero(selected):
            x, y, z, _ = current["models"][mid][1][index]
            data[offsets[mid] + int(index) * 4 + 3] = pattern[31 - int(z) % 32, (int(x) + int(y)) % 32]
    path.write_bytes(data)
    print(f"Sampled ambientCG materials into {len(SHAFTS)} legacy pillar shafts")


if __name__ == "__main__":
    install()
