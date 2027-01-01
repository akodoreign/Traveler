"""The tax record, inro and Spilled Tea when Rensei returns to the first Crane road."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import apply_dialog_fixes as fixes
import gen_maps as g
import moss_case
import test_dialog_reconciliation as reconciliation
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "e7c4bf492476a65a388060ad7fd0f4cbfb5bf3f271a193ae47b693677c4f672a"
SITES = {"M202": "#20#", "M203": "#11#", "M205": "#12#"}


def page(data, mid):
    return data[mid]["event"][SITES[mid]]["page"][1]


class Keepsakes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.visits = {k: {"event": {v: maps[k]["event"][v]}} for k, v in SITES.items()}
        # Compare the underlying dialogue to the generator, then prove its
        # camera and prop cues reconstruct the installed waterfall scene.
        cls.waterfall = cls.visits["M203"]
        cls.visits["M203"] = moss_case.original(cls.waterfall)
        cls.voices = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_waterfall_staging_round_trip(self):
        maps = {"M203": deepcopy(self.visits["M203"])}
        for _ in range(2):
            moss_case.stage(maps)
            self.assertEqual(maps["M203"], self.waterfall)

    def test_readings_and_replies(self):
        for mid, slot, speakers in (("M202", 7, 2), ("M203", 6, 1)):
            commands = page(self.visits, mid)["cmdblock"]
            note, reply = commands[slot - 1:slot + 1]
            self.assertEqual(note["name"], "")
            self.assertIn(key("", note["text"]), self.voices)
            self.assertEqual(reply["reqs"], [g.flag("G1321")])
            original, *fallback = reply["cmdblocks"]
            absent = fallback[0] if fallback else []
            self.assertEqual(len(original), speakers)
            for line in original:
                self.assertEqual(line["name"], "Kakita Rensei")
                self.assertIn(key(line["name"], line["text"]), self.voices)
            if mid == "M202":
                self.assertEqual(absent, [g.narrate("(In three years, the tax has tripled.)")])
                self.assertNotIn(key("", absent[0]["text"]), self.voices)
            else:
                self.assertEqual(absent, [])
                self.assertIn("Please do not let Father send anyone.", note["text"])

    def test_guest_must_still_be_here(self):
        mat, scene = self.visits["M205"]["event"]["#12#"]["page"]
        self.assertEqual(scene["reqs"], [g.flag("G313"), g.flag("G327", False),
                                        {"lvar": "G232", "op": "==", "rvar": 6}, g.flag("G1321")])
        check, choose = scene["cmdblock"]
        self.assertEqual(check, g.script("W = ::Rokugan.canAskGuest(6);"))
        active, away = choose["cmdblocks"]
        self.assertEqual(choose["reqs"], [g.flag("W")])
        self.assertEqual(away, mat["cmdblock"])
        self.assertEqual(active[-1], g.setf("G327"))
        self.assertEqual([r["name"] for r in active[1:-2]], ["Matsu Kiku", "Kakita Rensei"] * 2 + ["Matsu Kiku"])

    def test_existing_gates_directions_and_rewards(self):
        visits = deepcopy(self.visits)
        release = g.script("::rpgstage.searchpush = 0;")
        for mid, idx in (("M202", 7), ("M203", 6)):
            lines = page(visits, mid)["cmdblock"]
            self.assertEqual(lines.pop(-1 if mid == "M202" else -2), release)
            lines[idx:idx + 1] = lines[idx]["cmdblocks"][0]
        scene = page(visits, "M205")
        scene["reqs"].pop()
        scene["cmdblock"] = scene["cmdblock"][1]["cmdblocks"][0]
        self.assertEqual(scene["cmdblock"].pop(-2), release)
        self.assertEqual(visits["M205"]["event"]["#12#"]["page"][0]["cmdblock"].pop(), release)
        blob = json.dumps(visits, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(blob.encode()).hexdigest(), ORIGINAL)

    def test_source_and_reconciliation(self):
        generated = {}
        with patch.dict(g.DOOR_EV):
            for mid, build in (("M202", g.pleasant_eaves), ("M203", g.mountains_cloak_1),
                               ("M205", g.green_ronin_village)):
                generated[mid] = {"event": {SITES[mid]: build()[1].ev[SITES[mid]]}}
        relevant = [f for f in fixes.FIXES if any(mid in str(f[1]) for mid in SITES)]
        for source in (generated, self.visits):
            data = reconciliation.DialogReconciliationTest().run_pass(source, relevant)
            for mid, idx in (("M202", 7), ("M203", 6), ("M205", 1)):
                installed = page(self.visits, mid)
                rebuilt = page(data, mid)
                self.assertEqual(rebuilt["reqs"], installed["reqs"])
                a, b = (v["cmdblock"] for v in (rebuilt, installed))
                # The two narration inserts now live in the map generator.
                # The previous insert tags remain in old exports only.
                for actual, expected in zip(a, b, strict=True):
                    self.assertEqual({k: v for k, v in actual.items() if k != "rtfx"},
                                     {k: v for k, v in expected.items() if k != "rtfx"})
                self.assertEqual(a[idx]["reqs"], b[idx]["reqs"])
                self.assertEqual(a[idx]["cmdblocks"][1:], b[idx]["cmdblocks"][1:])
                self.assertEqual([l.get("text") for l in a[idx]["cmdblocks"][0]],
                                 [l.get("text") for l in b[idx]["cmdblocks"][0]])
                if mid != "M205":
                    self.assertEqual(a[idx - 1]["text"], b[idx - 1]["text"])
                else:
                    self.assertEqual(a[0], b[0])
            if source is self.visits:
                self.assertEqual(data, self.visits)


if __name__ == "__main__":
    unittest.main()
