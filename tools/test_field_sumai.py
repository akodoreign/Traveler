"""Outdoor Sumai regressions. Run --engine fit or --engine M104 (one map or all)."""
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import field_sumai as fs

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "_tools/rpgcobo-tool/project"
SCENES = {
    "M104": (40, 23, "win", {4:342, 15:342, 93:342, 95:342}),
    "M101": (40, 40, "lose", {40:387}),
    "M103": (30, 11, "win", {8:334, 28:391}),
    "M172": (44, 16, "win", {11:393}),
    "M141": (66, 35, "win", {20:389, 21:392}),
    "M151": (88, 35, "lose", {14:389, 15:392}),
    "M500": (66, 26, "win", {26:395}),
    "M535": (32, 32, "win", {10:334, 87:334}),
}


def calls(commands):
    for i, c in enumerate(commands):
        if "::Rokugan.fieldSumai(" in c.get("code", ""):
            yield commands[i-1:i+3]
        for children in c.get("cmdblocks", []):
            yield from calls(children)


def bouts(maps):
    for mid, town in maps.items():
        for key, event in town.get("event", {}).items():
            for page in event.get("page", []):
                for block in calls(page.get("cmdblock") or []):
                    yield mid, int(key.strip("#")), block


class TestOutdoor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((P/"data/map.json").read_bytes())

    def test_opponents_and_one_verdict(self):
        found = Counter()
        for mid, event, (reset, call, branch, verdict) in bouts(self.maps):
            opponent = SCENES[mid][3][event]
            self.assertIn(f'"EP{opponent}"', call["code"])
            self.assertEqual(reset, fs.setv(fs.LAST, 0))
            self.assertEqual(branch["reqs"], fs.is_result(0))
            fallback, played = branch["cmdblocks"]
            self.assertEqual(played, [fs.code('W = ::rpgvar["G1231"] == 1;')])
            self.assertEqual(verdict["reqs"], [fs.flag("W")])
            setup, battle, cleanup, result = fallback
            story = mid == "M104" and event != 15
            self.assertEqual(battle["cmd"], "cmd_battle1")
            self.assertEqual(battle["gid"], 6 if story else 900)
            if story:
                self.assertEqual(setup["code"], fs.STORY)
                self.assertIn('quarryBeat("yield")', str(verdict))
            else:
                self.assertIn(f'"EP{opponent}"', setup["code"])
            self.assertIn("sumaiEnd", cleanup["code"])
            self.assertEqual(result["reqs"], [fs.flag("RESULT", 1)])
            self.assertEqual(result["cmdblocks"], [[fs.code("W = true;")], [fs.code("W = false;")]])
            found[mid, event] += 1
        self.assertEqual(found, Counter((m, e) for m, (_, _, _, events) in SCENES.items() for e in events))

    def test_rebuild_preserves_played_pages(self):
        before = json.dumps({m:self.maps[m] for m in SCENES})
        self.assertEqual(fs.apply(self.maps), 0)
        self.assertEqual(before, json.dumps({m:self.maps[m] for m in SCENES}))

    def test_ground_marks(self):
        from build_field_sumai import assets, RADIUS
        from human_fit import read
        script = (P/"plugin/rokugan/RokuganFieldSumai.sk").read_text()
        for path, data in assets().items():
            self.assertEqual(read(f"resource/native_environment/{path}"), data)
        self.assertNotIn("sumai_dohyo", script)
        self.assertIn(f"edge>={RADIUS}", script)
        self.assertIn('ctl("back")', script)
        self.assertIn('ctl("fire")', script)
        self.assertNotIn("mawashiPick", script)

    def test_rig_and_fall(self):
        import numpy as np
        import human_fit as hf
        from PIL import Image
        bank = "native_chara/sumai"
        joints = hf.motion(bank)
        self.assertEqual(len(joints), 50)
        for bone, rest in zip(joints, hf.motion("native_chara/town")):
            for k in ("name", "id", "parent", "bind"):
                np.testing.assert_equal(bone[k], rest[k])
        kit = hf.Mesh(hf.read("resource/native_tailoring/mawashi_hiruma.mdl"))
        # Wear the actual Traveler under a single cotton shell.
        self.assertEqual(len(kit.faces), 1)
        self.assertGreater(len(kit.faces[0]), 140000)
        from io import BytesIO
        folder = "resource/native_tailoring"
        material = hf.read(f"{folder}/mawashi_hiruma.pm").decode("utf8")
        self.assertIn('"Crab_cotton"', material)
        self.assertNotIn('Hiruma_athlete', material)
        body = "trav_natsuko_female_kit_body"
        source = hf.Mesh(hf.read(f"resource/native_human/{body}.mdl"))
        cut = source.under(hf.read(f"resource/native_human/under/mawashi_hiruma~{body}.tri"))
        self.assertLess(len(cut.faces[0]), len(source.faces[0]))
        self.assertGreater(len(cut.faces[0]), len(source.faces[0]) // 2)
        for slot, suffix in enumerate(("", "_n", "_s")):
            texture = f"tex/crab/mawashi_hiruma{suffix}.png"
            self.assertIn(f'texture{slot} = "{texture}"', material)
            with Image.open(BytesIO(hf.read(f"{folder}/{texture}"))) as dye:
                self.assertEqual(dye.size, (4096, 4096))
        # A missed ray in the open armhole used to pull the binding into a spike.
        for start in (13786, 17905):
            strap = kit.points[start:start+1105].reshape(65, 17, 3)
            self.assertLess(np.linalg.norm(np.diff(strap, axis=1), axis=2).max(), 1.)
        self.assertTrue(set(kit.bones) <= {b["name"] for b in joints})
        self.assertFalse(any(b.startswith("skirt") for b in kit.bones))
        self.assertTrue(np.all(kit.stream[hf.WEIGHT].sum(1) == 255))
        pos = kit.stream[hf.POSITION].astype(float)
        waist = (pos[:,1] >= 40) & (pos[:,1] < 64)
        for f in (590, 602, 637):
            down = hf.skin(pos[waist], kit.weights()[waist], kit.bones, hf.frame(bank, f))
            self.assertLess(down[:,1].max(), 26)


def native(case):
    import playbot
    fit = case == "fit"
    mid = "M104" if fit else case
    name = "fit244" if fit else "ring_" + mid
    x, z, mode, events = SCENES[mid]
    extra = [] if fit else ["mini " + mode, "minishot " + name]
    with TemporaryDirectory() as tmp:
        path = Path(__file__).resolve().with_suffix(".sk")
        if not fit:
            maps = json.loads((P/"data/map.json").read_bytes())
            call = next(b[1]["code"] for m, e, b in bouts(maps)
                        if m == mid and e == next(iter(events)))
            path = Path(tmp)/"bout.sk"
            path.write_text(call + '\nif(::Rokugan.ringWear || ::Rokugan.fieldBout) throw "belt leak";\n'
                            'printf("[FIT] result %d\\n", ::rpgvar["G1231"]);\n', encoding="utf8")
        _, late = playbot._launch(name, mid, x, z, ["wait 1150", "evalf "+str(path)],
                                  vars_="G100,G101", lead="P100", party="P103" if fit else "",
                                  lv="12", extra=extra, quiet=True, hidden=True, secs=95)
        log = (ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
        expected = "both restored" if fit else "result " + ("1" if mode == "win" else "2")
        assert not late and "[FIT] "+expected in log and "BOT finished" in log, name
        assert "Exception in thread" not in log and "BOT threw" not in log, name
        print(name, expected, flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--engine":
        for test in (["fit", *SCENES] if sys.argv[2] == "all" else [sys.argv[2]]):
            native(test)
    else:
        unittest.main()
