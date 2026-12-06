import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

import install_ambient_grass as grass
import voxlib


class AmbientGrassTests(unittest.TestCase):
    def test_install_changes_only_grass1_and_is_repeatable(self):
        with tempfile.TemporaryDirectory() as directory:
            floor = Path(directory) / "floor1.vox"
            mapvox = Path(directory) / "map_vox.json"
            shutil.copyfile(grass.FLOOR, floor)
            shutil.copyfile(grass.MAPVOX, mapvox)
            before_vox = voxlib.read_vox(str(floor))
            before_map = json.loads(mapvox.read_text(encoding="utf-8"))
            grass.install(grass.SOURCE, floor, mapvox, grass.ORIGINAL_MAPVOX)
            after_vox = voxlib.read_vox(str(floor))
            after_map = json.loads(mapvox.read_text(encoding="utf-8"))

            for mid, (size, cells) in enumerate(before_vox["models"]):
                new_size, new_cells = after_vox["models"][mid]
                self.assertEqual(size, new_size)
                np.testing.assert_array_equal(cells[:, :3], new_cells[:, :3])
                if before_vox["names"].get(mid) != "grass1":
                    np.testing.assert_array_equal(cells, new_cells)
                else:
                    pattern, _ = grass.grass_sample(grass.SOURCE)
                    for x, y, z, color in new_cells:
                        if z >= size[2] - 2:
                            self.assertEqual(color, grass.INDICES[pattern[y, x]])
            for group, entries in before_map.items():
                for key, entry in entries.items():
                    if group == "floor0" and entry.get("vp1") == ["floor1", "grass1"]:
                        self.assertEqual(entry.keys(), after_map[group][key].keys())
                        self.assertEqual({k: v for k, v in entry.items() if k != "pal1"},
                                         {k: v for k, v in after_map[group][key].items() if k != "pal1"})
                    else:
                        self.assertEqual(entry, after_map[group][key])

            pairs = after_map["floor0"]["#10#"]["pal1"]
            pairs = dict(zip(pairs[::2], pairs[1::2]))
            actual = np.mean([voxlib.decode_col(pairs[i]) for i in grass.INDICES], axis=0)
            original = json.loads(grass.ORIGINAL_MAPVOX.read_text(encoding="utf-8"))
            pairs = original["floor0"]["#10#"]["pal1"]
            original_color = voxlib.decode_col(dict(zip(pairs[::2], pairs[1::2]))[83])
            np.testing.assert_allclose(actual, original_color, atol=1)

            first = floor.read_bytes(), mapvox.read_bytes()
            grass.install(grass.SOURCE, floor, mapvox, grass.ORIGINAL_MAPVOX)
            self.assertEqual(first, (floor.read_bytes(), mapvox.read_bytes()))


if __name__ == "__main__":
    unittest.main()
