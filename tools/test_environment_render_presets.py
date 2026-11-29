import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gen_render


PROJECT = Path(__file__).resolve().parents[1] / "_tools" / "rpgcobo-tool" / "project"


class EnvironmentRenderPresetTests(unittest.TestCase):
    def test_environment_presets_exist(self):
        settings = json.loads((PROJECT / "resource" / "renderset.json").read_bytes())
        presets = {item["id"] for item in settings["rendersets"]}
        maps = json.loads((PROJECT / "resource" / "native_environment" / "index.json").read_bytes())
        missing = {}
        for map_id, row in maps.items():
            for variant in (row, row.get("siege", {})):
                preset = variant.get("renderPreset")
                if preset and preset not in presets:
                    missing.setdefault(preset, []).append(map_id)
        self.assertEqual(missing, {})

    def test_map_presets_exist(self):
        settings = json.loads((PROJECT / "resource" / "renderset.json").read_bytes())
        presets = {item["id"] for item in settings["rendersets"]}
        maps = json.loads((PROJECT / "data" / "map.json").read_bytes())
        missing = {}
        for map_id, row in maps.items():
            preset = row.get("rsetid")
            if preset and preset not in presets:
                missing.setdefault(preset, []).append(map_id)
        self.assertEqual(missing, {})

    def test_generator_preserves_custom_presets(self):
        settings = json.loads((PROJECT / "resource" / "renderset.json").read_bytes())
        base = next(row for row in settings["rendersets"] if row["id"] == "pbr_df-4-1-1")
        custom = {"id": "rt_hd2d_oracle_arena", "name": {"en": "reviewed"}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            (project / "resource").mkdir(parents=True)
            (project / "data").mkdir()
            (project / "resource" / "renderset.json").write_text(
                json.dumps({"rendersets": [base, custom]}), encoding="utf-8")
            (project / "data" / "map.json").write_text("{}", encoding="utf-8")
            with patch.object(gen_render, "PROJ", str(project)), \
                 patch.object(gen_render, "BACKUP", str(root / "backup")), \
                 patch.object(gen_render, "make_vignette"):
                gen_render.main()
                first = json.loads((project / "resource" / "renderset.json").read_bytes())
                gen_render.main()
                second = json.loads((project / "resource" / "renderset.json").read_bytes())
            self.assertEqual(first, second)
            self.assertEqual([row for row in second["rendersets"] if row["id"] == custom["id"]], [custom])


if __name__ == "__main__":
    unittest.main()
