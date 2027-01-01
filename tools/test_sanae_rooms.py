"""Sanae waits at Garden only during Rensei's border chapter."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import apply_dialog_fixes as fixes
import gen_maps as g
import border_report
import sanae_recall
import port_boarding
import test_dialog_reconciliation as reconciliation
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "f6306ed46864e9d75c5accd1180abfd1946da6485f3d919af061eef1a169b744"


def enabled(conditions, state):
    return all(c["op"] == "==" and state[c["lvar"]] == c["rvar"] for c in conditions or ())


def phase(events):
    return border_report.scene(border_report.original(events))


class SanaeRooms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        places = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.room = places["M217"]["event"]
        cls.port = places["M220"]["event"]
        cls.sanae = cls.room["#6#"]
        cls.meeting = cls.room["#4#"]["page"][1]

    def test_one_lady(self):
        self.assertNotIn("#3#", self.room)
        self.assertEqual([k for k, e in self.room.items() if e.get("mdlid") == "EP305"], ["#6#"])
        self.assertEqual(self.room["#5#"]["pos"][::2], [28, 16])
        self.assertEqual(self.sanae["pos"][::2], [19, 16])
        # A guard on the autorun itself matters for partially restored saves.
        self.assertEqual(self.meeting["reqs"], self.meeting["cmdblock"][0]["reqs"])
        self.assertEqual(self.meeting["trigger"], 6)
        fields = ("G1321", "G351", "G352", "G379", "G1649", "G358", "G361", "G362",
                  "G385", "G434", "G1207")
        for bits in product((False, True), repeat=len(fields)):
            state = dict(zip(fields, bits))
            present = bits[0] and not any(bits[5:])
            self.assertEqual(enabled(self.sanae["reqs0"], state), present)
            self.assertEqual(enabled(self.meeting["reqs"], state),
                             present and state["G351"] and not (state["G352"] or state["G379"]))
            chosen = [i for i, page in enumerate(self.sanae["page"]) if enabled(page["reqs"], state)]
            if present:
                self.assertEqual(chosen[-1], 2 if state["G1649"] else int(state["G352"]))
            else:
                self.assertEqual(chosen, [])

    def test_early_fetch_and_late_port(self):
        # The choreography must invert to the same voiced invitation.
        room = sanae_recall.original({"event": self.room}, "M217")
        quay = port_boarding.original({"event": self.port}, "M220")
        first, go, fetch = room["event"]["#6#"]["page"]
        boarding = quay["event"]["#3#"]["page"][1]
        box = phase(self.room)
        self.assertEqual(box[3]["reqs"], [g.flag("G1649")])
        self.assertEqual(box[3]["cmdblocks"][1], [])
        greeting, = box[3]["cmdblocks"][0]
        self.assertEqual(greeting["text"], fetch["cmdblock"][0]["text"])
        self.assertEqual(greeting["name"], "Doji Sanae")
        self.assertEqual(fetch["cmdblock"][-1], g.script("::rpgstage.searchpush = 0;"))
        for command in (box[4], fetch["cmdblock"][1], boarding["cmdblock"][1]):
            self.assertEqual((command["lvar"], command["rvar"]), ("G1649", False))
        self.assertEqual(box[5]["name"], "Kakita Rensei")
        self.assertEqual(box[13]["cmd"], "cmd_choices")
        self.assertEqual(box[16]["rvar"], 27)
        self.assertEqual(go["cmdblock"][-1]["dest"], box[-1]["dest"])
        self.assertEqual(box[-1]["dest"]["mapid"], "M214")
        lines = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]
        for line in (greeting, box[5], first["cmdblock"][0], go["cmdblock"][0], fetch["cmdblock"][2]):
            self.assertIn(key(line["name"], line["text"]), lines)

    def test_generated_and_reapplied(self):
        with patch.dict(g.DOOR_EV):
            events = g.sanae_rooms()[1].ev
        self.assertNotIn("#3#", events)
        relevant = [f for f in fixes.FIXES if "M217" in str(f[1])]
        for source in (events, self.room):
            data = {"M217": {"event": {k: deepcopy(source[k]) for k in ("#4#", "#6#")}}}
            result = reconciliation.DialogReconciliationTest().run_pass(data, relevant)["M217"]["event"]
            self.assertEqual(result["#6#"]["reqs0"], self.sanae["reqs0"])
            self.assertEqual([p["reqs"] for p in result["#6#"]["page"]],
                             [p["reqs"] for p in self.sanae["page"]])
            self.assertEqual(result["#4#"]["page"][1]["reqs"], self.meeting["reqs"])
            self.assertEqual(phase(result)[3], phase(self.room)[3])
            self.assertEqual(phase(result)[5]["text"], phase(self.room)[5]["text"])
            self.assertEqual(len(result["#6#"]["page"]), 3)
            if source is self.room:
                plain = sanae_recall.original({"event": result}, "M217")
                cmds = deepcopy(plain["event"]["#6#"]["page"][2]["cmdblock"])
                sanae_recall.stage({"M217": plain})
                self.assertEqual(plain["event"], result)
            else:
                cmds = result["#6#"]["page"][2]["cmdblock"]
            self.assertEqual(cmds[-1], g.script("::rpgstage.searchpush = 0;"))
            self.assertEqual(cmds[0]["text"], phase(result)[3]["cmdblocks"][0][0]["text"])
            if source is self.room:
                self.assertEqual(result, data["M217"]["event"])

    def test_original_conversations(self):
        # Only the outer party/chapter filters, conditional welcome and release changed.
        room = sanae_recall.original({"event": self.room}, "M217")["event"]
        events = border_report.original({k: deepcopy(room[k]) for k in ("#4#", "#6#")})
        for p in events["#6#"]["page"]:
            p["reqs"] = p["reqs"][len(events["#6#"]["reqs0"]):] or None
        events["#6#"]["reqs0"] = None
        events["#6#"]["page"][2]["cmdblock"].pop()
        meet = events["#4#"]["page"][1]
        meet["reqs"] = meet["reqs"][:2]
        meet["cmdblock"][0]["reqs"] = meet["reqs"]
        scene = border_report.scene(events)
        scene[3] = scene[3]["cmdblocks"][0][0]
        scene[3]["rtfx"] = scene[5]["rtfx"] = "66175e8e75ad"
        encoded = json.dumps(events, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(encoded.encode()).hexdigest(), ORIGINAL)


if __name__ == "__main__":
    unittest.main()
