import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

import install_ambient_columns as columns
import voxlib


class AmbientColumnTests(unittest.TestCase):
    def test_only_selected_shafts_change_and_are_repeatable(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "column1.vox"
            shutil.copyfile(columns.SOURCE, path)
            before = voxlib.read_vox(str(path))
            columns.install(path)
            after = voxlib.read_vox(str(path))
            self.assertEqual(before["palette"], after["palette"])
            selected = {mid: ramp for mid, _, _, ramp in columns.SHAFTS}
            for mid, (size, cells) in enumerate(before["models"]):
                self.assertEqual(size, after["models"][mid][0])
                actual = after["models"][mid][1]
                np.testing.assert_array_equal(cells[:, :3], actual[:, :3])
                keep = ~np.isin(cells[:, 3], selected.get(mid, ()))
                np.testing.assert_array_equal(cells[keep], actual[keep])
            first = path.read_bytes()
            columns.install(path)
            self.assertEqual(first, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
