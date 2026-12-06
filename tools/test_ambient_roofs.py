import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

import install_ambient_roofs as roofs
import voxlib


class AmbientRoofTests(unittest.TestCase):
    def test_preserves_palette_trim_and_other_models_and_is_repeatable(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "roof1.vox"
            shutil.copyfile(roofs.ROOF, path)
            before = voxlib.read_vox(str(path))
            roofs.install(path)
            after = voxlib.read_vox(str(path))
            self.assertEqual(before["palette"], after["palette"])
            for mid, (size, cells) in enumerate(before["models"]):
                new_size, new_cells = after["models"][mid]
                self.assertEqual(size, new_size)
                np.testing.assert_array_equal(cells[:, :3], new_cells[:, :3])
                if mid not in roofs.MODELS:
                    np.testing.assert_array_equal(cells, new_cells)
                else:
                    slots = roofs.MODELS[mid][1]
                    unchanged = ~np.isin(cells[:, 3], slots)
                    np.testing.assert_array_equal(cells[unchanged], new_cells[unchanged])
                    self.assertTrue(set(map(int, new_cells[:, 3])) <=
                                    set(map(int, cells[:, 3])) | set(slots))
            first = path.read_bytes()
            roofs.install(path)
            self.assertEqual(first, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
