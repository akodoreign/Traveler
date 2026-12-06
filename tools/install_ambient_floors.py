"""Sample building floor finishes into existing map-specific palette ramps."""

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
FLOOR = RESOURCE / "vox" / "map" / "floor" / "pave1.vox"
MAPVOX = RESOURCE / "map_vox.json"
SOURCE = ROOT / "_art" / "sources" / "environment3d" / "legacy_pave1_source.vox"
# Each ramp uses only existing colors with the same material in every map variant.
FLOORS = {
    "stone1": ("rough_stone", ((28, 45, 29, 46),)),
    "stone4": ("paving", ((26, 27),)),
    "darkfloor1": ("wood", ((26, 27, 28),)),
    "tilefloor2": ("parquet", ((227, 228), (229, 230))),
    "tilefloor3": ("stone_slab", ((16, 15), (19, 20), (29, 31))),
    "tilefloor4": ("stone_slab", ((20, 21), (54, 55))),
    "wood1": ("floor", ((206, 207, 221, 222), (212, 213))),
}


def install(path=FLOOR, source=SOURCE, mapvox=MAPVOX):
    original = voxlib.read_vox(str(source))
    current = voxlib.read_vox(str(path))
    if len(original["models"]) != 14 or len(current["models"]) != 14:
        raise ValueError("Unexpected legacy floor model layout")
    config = json.loads(mapvox.read_text(encoding="utf-8"))
    updates = {}
    for name, (role, ramps) in FLOORS.items():
        ids = [i for i, part in original["names"].items() if part == name]
        if len(ids) != 1 or current["names"].get(ids[0]) != name:
            raise ValueError(f"Unexpected {name} floor component")
        mid = ids[0]
        size, base = original["models"][mid]
        current_size, cells = current["models"][mid]
        if size != current_size or not np.array_equal(base[:, :3], cells[:, :3]):
            raise ValueError(f"{name} geometry differs from its source")
        variants = [entry for group in config.values() for entry in group.values()
                    if entry.get("vp1") == ["pave1", name]]
        if not variants:
            raise ValueError(f"No map palette variants for {name}")
        for entry in variants:
            if entry.get("pal1"):
                raise ValueError(f"{name} no longer inherits its wall palette")
            values = entry.get("pal0", [])
            palette = dict(zip(values[::2], values[1::2]))
            for ramp in ramps:
                validate_ramp(palette, ramp, name)
        for ramp in ramps:
            selected = (base[:, 2] == base[:, 2].max()) & np.isin(base[:, 3], ramp)
            if not selected.any() or not set(map(int, cells[selected, 3])).issubset(ramp):
                raise ValueError(f"{name} surface changed outside its expected palette")
            updates.setdefault(mid, []).append((selected, sample_ramp(role, size[:2], ramp)))

    data = bytearray(path.read_bytes())
    offsets = [offset for offset in gen_terrain_tex.xyzi_offsets(data)
               if not isinstance(offset, tuple)]
    if len(offsets) != len(current["models"]):
        raise ValueError("Unexpected voxel chunk layout")
    for mid, regions in updates.items():
        for selected, pattern in regions:
            for index in np.flatnonzero(selected):
                x, y, _, _ = current["models"][mid][1][index]
                data[offsets[mid] + int(index) * 4 + 3] = pattern[int(y), int(x)]
    path.write_bytes(data)
    print(f"Sampled ambientCG materials into {len(FLOORS)} legacy floor models")


if __name__ == "__main__":
    install()
