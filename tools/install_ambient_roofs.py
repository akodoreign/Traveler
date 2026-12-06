"""Sample ambientCG roof materials into the legacy roof models' existing palette."""

import sys
from pathlib import Path

import gen_terrain_tex
import voxlib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_art" / "sources" / "environment3d"))
from ambient_voxel_material import sample_ramp

ROOF = ROOT / "_tools" / "rpgcobo-tool" / "project" / "resource" / "vox" / "map" / "roof" / "roof1.vox"
MODELS = {
    **{i: ("roof", (44, 45)) for i in range(8)},
    **{i: ("roof", (196, 197, 198)) for i in range(9, 17)},
    **{i: ("thatch", (220, 221, 222, 223)) for i in range(17, 25)},
    **{i: ("roof", (163, 164, 165)) for i in range(25, 48)},
}


def install(path=ROOF):
    vox = voxlib.read_vox(str(path))
    if len(vox["models"]) != 48 or vox["names"].get(46) != "mid":
        raise ValueError("Unexpected legacy roof model layout")
    patterns = {}
    for role, indices in set(MODELS.values()):
        patterns[role, indices] = sample_ramp(role, (32, 32), indices)

    data = bytearray(path.read_bytes())
    offsets = [offset for offset in gen_terrain_tex.xyzi_offsets(data)
               if not isinstance(offset, tuple)]
    if len(offsets) != len(vox["models"]):
        raise ValueError("Unexpected voxel chunk layout")
    for mid, (role, indices) in MODELS.items():
        pattern = patterns[role, indices]
        for index, (x, y, z, color) in enumerate(vox["models"][mid][1]):
            if color in indices:
                data[offsets[mid] + index * 4 + 3] = pattern[(int(z) + int(y)) % 32, int(x) % 32]
    path.write_bytes(data)
    print("Sampled ambientCG materials into legacy roof palette colors")


if __name__ == "__main__":
    install()
