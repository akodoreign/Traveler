import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

import install_ambient_walls as walls
import voxlib


class AmbientWallTests(unittest.TestCase):
    def test_only_selected_infill_changes_and_install_is_repeatable(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "wall1.vox"
            shutil.copyfile(walls.SOURCE, path)
            before = voxlib.read_vox(str(path))
            walls.install(path)
            after = voxlib.read_vox(str(path))
            self.assertEqual(before["palette"], after["palette"])
            selected = {mid: colors for mid, _, colors, _, _ in walls.FACES}
            for mid, (size, cells) in enumerate(before["models"]):
                self.assertEqual(size, after["models"][mid][0])
                actual = after["models"][mid][1]
                np.testing.assert_array_equal(cells[:, :3], actual[:, :3])
                keep = ~np.isin(cells[:, 3], selected.get(mid, ()))
                np.testing.assert_array_equal(cells[keep], actual[keep])
            first = path.read_bytes()
            walls.install(path)
            self.assertEqual(first, path.read_bytes())

    def test_incompatible_map_palette_is_rejected_without_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "wall1.vox"
            config = Path(temp) / "map_vox.json"
            shutil.copyfile(walls.SOURCE, path)
            data = json.loads(walls.MAPVOX.read_text(encoding="utf-8"))
            entry = next(entry for group in data.values() for entry in group.values()
                         if entry.get("vp0") == ["wall1", "wood2p"])
            pairs = entry["pal0"]
            pairs[pairs.index(204) + 1] ^= 0x01000000
            config.write_text(json.dumps(data), encoding="utf-8")
            before = path.read_bytes()
            with self.assertRaises(ValueError):
                walls.install(path, mapvox=config)
            self.assertEqual(before, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
