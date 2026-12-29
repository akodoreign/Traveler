"""White Squid testimony for a party with or without Rensei aboard."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import apply_dialog_fixes as fixes
import gen_maps as g
import test_dialog_reconciliation as reconciliation
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "104b2472d997894c39a04c8d53ea7a87f760ca4a356b964abfbf9abeeadadf2b"


def primary(world):
    return world["M220"]["event"]["#4#"]


class QuayWitness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        events = json.loads((PROJECT / "data/map.json").read_bytes())["M220"]["event"]
        cls.data = {"M220": {"event": {"#4#": events["#4#"]}}}
        cls.index = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_original_party_page_and_guard(self):
        original = deepcopy(self.data)
        ev = primary(original)
        self.assertEqual(ev["mdlid"], "EP332")
        self.assertEqual(ev["reqs0"], [g.flag("G385")])
        self.assertEqual(len(ev["page"]), 2)
        self.assertEqual(ev["page"].pop()["reqs"], [g.flag("G1321", False)])
        blob = json.dumps(original, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(blob.encode()).hexdigest(), ORIGINAL)

    def test_witness_alone_or_answering_rensei(self):
        full, witness = primary(self.data)["page"]
        self.assertEqual([full["trigger"], witness["trigger"]], [2, 2])
        self.assertIsNone(full["reqs"])
        visitor = witness["cmdblock"]
        group = full["cmdblock"]
        self.assertEqual([key(c["name"], c["text"]) for c in group],
                         ["-290382027", "-1334815121", "-504597873", "977677598"])
        self.assertTrue(all(key(c["name"], c["text"]) in self.index for c in group))
        self.assertEqual((group[1]["name"], group[1]["act"], group[1]["emo"]),
                         ("Kakita Rensei", "think", "surprised"))
        self.assertIn("three brothers and their sister", group[2]["text"])
        self.assertEqual([c["name"] for c in visitor], ["Fishwife"] * 3)
        self.assertEqual([key(c["name"], c["text"]) for c in visitor],
                         ["-290382027", "743105208", "977677598"])
        self.assertNotIn("743105208", self.index)
        self.assertIn("each of the three brothers and one for their sister", visitor[1]["text"])

    def test_authoring_and_repeat_pass(self):
        with patch.dict(g.DOOR_EV):
            event = g.crane_port()[1].ev["#4#"]
        generated = {"M220": {"event": {"#4#": event}}}
        expected = deepcopy(primary(self.data)["page"])
        for page in expected:
            for cmd in page["cmdblock"]:
                cmd.pop("rtfx", None)
        self.assertEqual(event["page"], expected)
        relevant = [f for f in fixes.FIXES if "M220" in str(f[1])]
        for source in (self.data, generated):
            for _ in range(2):
                observed = reconciliation.DialogReconciliationTest().run_pass(deepcopy(source), relevant)
                self.assertEqual(source, observed)


if __name__ == "__main__":
    unittest.main()
