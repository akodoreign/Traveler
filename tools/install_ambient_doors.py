"""Sample wood grain into legacy exterior doors while retaining their frames."""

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
DOOR = RESOURCE / "vox" / "map" / "door" / "exdoor1.vox"
MAPVOX = RESOURCE / "map_vox.json"
SOURCE = ROOT / "_art" / "sources" / "environment3d" / "legacy_exdoor1_source.vox"
PARTS = {0: "door6", 1: "door6", 13: "door1", 14: "door1"}
RAMPS = ((201, 202, 203), (204, 205, 206))


def install(path=DOOR, source=SOURCE, mapvox=MAPVOX):
    original = voxlib.read_vox(str(source))
    current = voxlib.read_vox(str(path))
    if len(original["models"]) != 15 or len(current["models"]) != 15:
        raise ValueError("Unexpected exterior door model layout")
    config = json.loads(mapvox.read_text(encoding="utf-8"))
    patterns = {ramp: sample_ramp("wood_vertical", (32, 32), ramp) for ramp in RAMPS}
    regions = {}
    for mid, parent in PARTS.items():
        if original["names"].get(mid) != current["names"].get(mid):
            raise ValueError(f"{parent} door component changed")
        variants = [entry for group in config.values() for entry in group.values()
                    if entry.get("vp0") == ["exdoor1", parent]]
        if not variants:
            raise ValueError(f"No map palette variants for {parent}")
        for entry in variants:
            values = entry.get("pal0", [])
            palette = dict(zip(values[::2], values[1::2]))
            for ramp in RAMPS:
                validate_ramp(palette, ramp, parent)
        size, base = original["models"][mid]
        current_size, cells = current["models"][mid]
        if size != current_size or not np.array_equal(base[:, :3], cells[:, :3]):
            raise ValueError(f"{parent} geometry differs from its source")
        for ramp in RAMPS:
            selected = np.isin(base[:, 3], ramp)
            if not selected.any() or not set(map(int, cells[selected, 3])).issubset(ramp):
                raise ValueError(f"{parent} wood changed outside its expected palette")
            regions.setdefault(mid, []).append((selected, patterns[ramp]))

    data = bytearray(path.read_bytes())
    offsets = [offset for offset in gen_terrain_tex.xyzi_offsets(data)
               if not isinstance(offset, tuple)]
    if len(offsets) != len(current["models"]):
        raise ValueError("Unexpected exterior door voxel chunk layout")
    for mid, items in regions.items():
        for selected, pattern in items:
            for index in np.flatnonzero(selected):
                x, _, z, _ = current["models"][mid][1][index]
                data[offsets[mid] + int(index) * 4 + 3] = pattern[31 - int(z) % 32, int(x) % 32]
    path.write_bytes(data)
    print("Sampled ambientCG wood into two legacy exterior doors")


if __name__ == "__main__":
    install()
