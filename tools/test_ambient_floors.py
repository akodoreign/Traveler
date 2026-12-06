import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

import install_ambient_floors as floors
import voxlib


class AmbientFloorTests(unittest.TestCase):
    def test_only_selected_top_layers_change_and_install_is_repeatable(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "pave1.vox"
            shutil.copyfile(floors.SOURCE, path)
            before = voxlib.read_vox(str(path))
            floors.install(path)
            after = voxlib.read_vox(str(path))
            self.assertEqual(before["palette"], after["palette"])
            for mid, (size, cells) in enumerate(before["models"]):
                self.assertEqual(size, after["models"][mid][0])
                actual = after["models"][mid][1]
                np.testing.assert_array_equal(cells[:, :3], actual[:, :3])
                name = before["names"].get(mid)
                ramps = floors.FLOORS.get(name, (None, ()))[1]
                slots = [value for ramp in ramps for value in ramp]
                selected = (cells[:, 2] == cells[:, 2].max()) & np.isin(cells[:, 3], slots)
                np.testing.assert_array_equal(cells[~selected], actual[~selected])
            first = path.read_bytes()
            floors.install(path)
            self.assertEqual(first, path.read_bytes())

    def test_rejects_changed_material_before_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "pave1.vox"
            config = Path(temp) / "map_vox.json"
            shutil.copyfile(floors.SOURCE, path)
            data = json.loads(floors.MAPVOX.read_text(encoding="utf-8"))
            entry = next(entry for group in data.values() for entry in group.values()
                         if entry.get("vp1") == ["pave1", "wood1"])
            values = entry["pal0"]
            values[values.index(206) + 1] ^= 0x01000000
            config.write_text(json.dumps(data), encoding="utf-8")
            before = path.read_bytes()
            with self.assertRaises(ValueError):
                floors.install(path, mapvox=config)
            self.assertEqual(before, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
