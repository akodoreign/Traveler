"""Regression checks for map selection, capture provenance and colour profiles."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from PIL import Image

import map_colours
import map_photos as survey


class SurveyTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.preview = self.root / "_art/preview/bot/test"
        self.preview.mkdir(parents=True)
        self.out = self.root / "maps"
        self.maps = self.root / "map.json"
        settings = patch.multiple(survey, HERE=self.root / "tools", OUT=self.out, MAPS=self.maps)
        settings.start()
        self.addCleanup(settings.stop)

    def test_redirects_and_tides(self):
        move = {"cmd": "cmd_mapmove", "dest": {"mapid": "M509"}}
        def room(reqs):
            page = {"trigger": 6, "cmdblock": [move], "reqs": reqs}
            return {"size": [32, 64, 32], "event": {"#1#": {"page": [page]}}}
        shore = {"size": [172, 64, 52]}
        self.maps.write_text(json.dumps({
            "M000": shore, "M229": room(None), "M509": room([{"lvar": "G1"}]),
            "M212": shore, "M236": shore, "M654": {"size": [36, 64, 32]}
        }))
        self.assertEqual(survey.places(), {
            "M509": (8, 8), "M654": (9, 8), "M212": (40, 10.5), "M236": (15, 10)
        })

    def test_start_avoids_automatic_exit_and_enemy(self):
        room = {"size": [64,64,64], "event": {
            "1": {"role": "portal", "pos": [32,2,32]},
            "2": {"role": "enemy", "pos": [30,2,32]},
            "3": {"role": "villager", "pos": [16,2,16]},
        }}
        self.maps.write_text(json.dumps({"M213": room}))
        self.assertEqual(survey.places()["M213"], (8,8))
        room["entrance"] = {"dest": {"mapid": "M213", "pos": [16,None,16]}}
        self.maps.write_text(json.dumps({"M213": room}))
        self.assertEqual(survey.places()["M213"], (16,19))

    def test_missing_capture_rejects_stale_preview(self):
        Image.new("RGB", (2, 2)).save(self.preview / "test_M800.png")
        with patch.dict(sys.modules, playbot=Mock()):
            with self.assertRaisesRegex(RuntimeError, "M800"):
                survey.take("test", [("M800", (32, 24))])
        self.assertFalse((self.out / "M800.png").exists())

    def test_imported_map_uses_fixed_start_and_warp(self):
        def launch(name, start, x, z, steps, **kwargs):
            self.assertEqual(start, "M101")
            self.assertIn("warp M980 64 64", steps)
            self.assertIn('st.mapid != "M980"', (self.out / "scripts/test_M980.sk").read_text())
            Image.new("RGB", (2, 2), "blue").save(self.preview / "test_M980.png")
        with patch.dict(sys.modules, playbot=Mock(launch=launch)):
            survey.take("test", [("M980", (32, 32))])
        with Image.open(self.out / "M980.png") as shot:
            self.assertEqual(shot.getpixel((0, 0)), (0, 0, 255))

    def test_snow_arenas_and_caves(self):
        self.assertEqual(map_colours.place("M892", {"name": "Battle: the mountain snow"}), "snow")
        self.assertEqual(map_colours.place("M855", {"rsetid": "rt_arena_cave", "name": "Winter"}), "cave")
        self.assertEqual(map_colours.place("M855", {"rsetid": "rt_arena_day"}), "arena")


if __name__ == "__main__":
    unittest.main()
