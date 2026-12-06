import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

import install_ambient_doors as doors
import voxlib


class AmbientDoorTests(unittest.TestCase):
    def test_only_door_wood_changes_and_is_repeatable(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "exdoor1.vox"
            shutil.copyfile(doors.SOURCE, path)
            before = voxlib.read_vox(str(path))
            doors.install(path)
            after = voxlib.read_vox(str(path))
            self.assertEqual(before["palette"], after["palette"])
            slots = [value for ramp in doors.RAMPS for value in ramp]
            for mid, (size, cells) in enumerate(before["models"]):
                self.assertEqual(size, after["models"][mid][0])
                actual = after["models"][mid][1]
                np.testing.assert_array_equal(cells[:, :3], actual[:, :3])
                selected = np.isin(cells[:, 3], slots) if mid in doors.PARTS else np.zeros(len(cells), dtype=bool)
                np.testing.assert_array_equal(cells[~selected], actual[~selected])
            first = path.read_bytes()
            doors.install(path)
            self.assertEqual(first, path.read_bytes())

    def test_rejects_changed_palette_before_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "exdoor1.vox"
            config = Path(temp) / "map_vox.json"
            shutil.copyfile(doors.SOURCE, path)
            data = json.loads(doors.MAPVOX.read_text(encoding="utf-8"))
            entry = next(entry for group in data.values() for entry in group.values()
                         if entry.get("vp0") == ["exdoor1", "door1"])
            values = entry["pal0"]
            values[values.index(201) + 1] ^= 0x01000000
            config.write_text(json.dumps(data), encoding="utf-8")
            before = path.read_bytes()
            with self.assertRaises(ValueError):
                doors.install(path, mapvox=config)
            self.assertEqual(before, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
