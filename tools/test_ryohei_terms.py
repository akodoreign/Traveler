"""The white flag gives Ryohei's crews safe passage and opens a shortcut for Rensei."""
import json
import re
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pack_voices import key
from test_nezumi_guards import PROJECT, ROOT, VO, load

TOOLS = ROOT / "tools"
LABELS = ("Grant safe passage.", "Refuse him.")
TITLE = "Reach the White Squid shrine."


def condition(name, value=True):
    return dict(lvar=name, op="==", rvar=value)


class SafePassage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = load(PROJECT / "data/map.json")
        cls.island = cls.world["M225"]["event"]
        cls.shrine = cls.world["M227"]["event"]
        cls.offer = cls.island["#4#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]

    def test_offer_and_story(self):
        choice = self.offer[5]
        self.assertFalse(choice["backenable"])
        self.assertEqual((choice["text0"], choice["text1"]), LABELS)
        yes, no = choice["cmdblocks"]
        flag = dict(cmd="cmd_compute", lvar="G397", op="=", rvar=True)
        self.assertEqual(yes[-1], flag)
        self.assertEqual([c["name"] for c in yes[:-1] if c["cmd"] == "cmd_showmsg"], ["Kakita Rensei", "Ryohei the Eldest", ""])
        self.assertEqual([c["name"] for c in no if c["cmd"] == "cmd_showmsg"], ["Kakita Rensei", "Ryohei the Eldest", ""])
        self.assertIn("hidden cove", yes[2]["text"])
        self.assertIn("cliff path", no[2]["text"])
        self.assertEqual(self.offer[7]["text"], "Objective: " + TITLE)
        self.assertNotIn(key("", self.offer[7]["text"]), load(VO / "index.json")["lines"])
        self.assertEqual(self.offer[8], dict(cmd="cmd_compute", desc="RT objective",
                                              lvar="G1227", op="=", rvar=33))
        self.assertEqual(load(TOOLS / "_objectives.json")[32], TITLE)
        hud = (PROJECT / "plugin/rokugan/RokuganObjectives.sk").read_text("utf8")
        values = [json.loads(s) for s in re.findall(r'^\t(".*"),$', hud, re.M)]
        self.assertEqual(values[32], TITLE)
        self.assertEqual(values.count(TITLE), 1)

    def test_cove_cliff_and_battle(self):
        self.assertEqual(self.island["#1#"]["dest"]["mapid"], "M226")
        closed, opened = self.island["#6#"]["page"]
        self.assertFalse(closed["reqs"])
        self.assertEqual([c["cmd"] for c in closed["cmdblock"]], ["cmd_showmsg"])
        self.assertEqual(opened["reqs"], [condition("G397")])
        enter, stay = opened["cmdblock"][-1]["cmdblocks"]
        self.assertEqual([c["cmd"] for c in enter], ["cmd_script", "cmd_wait", "cmd_mapmove"])
        self.assertEqual(enter[-1]["dest"]["mapid"], "M227")
        self.assertFalse(stay)
        self.assertEqual(self.shrine["#4#"]["reqs0"],
                         [condition(k, False) for k in ("G397", "G400", "G401", "G415", "G402")])
        gate = self.shrine["#5#"]["page"][0]["cmdblock"][0]["cmdblocks"][0][8]
        self.assertEqual(gate["reqs"], [condition("G397")])
        for choice, group in zip(gate["cmdblocks"], (38, 39)):
            self.assertEqual(choice[0]["gid"], group)
            foes = self.world["M001"]["encount"][group]["enemies"]
            self.assertEqual([f["id"] for f in foes],
                             ["E330", "E332" if group == 38 else "E331", "E332"])

    def test_old_save_and_regeneration(self):
        import gen_maps as gm
        event = gm.heavenly_sheen_isle()[1].ev["#4#"]
        data = {"M225": {"event": {"#4#": deepcopy(event)}}}
        cmds = data["M225"]["event"]["#4#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual((cmds[5]["text0"], cmds[5]["text1"]), LABELS)
        self.assertEqual(cmds[7]["text"], "Objective: " + TITLE)
        with TemporaryDirectory() as folder:
            registry = Path(folder) / "_objectives.json"
            registry.write_bytes((TOOLS / registry.name).read_bytes())
            previous = load(registry)
            (Path(folder) / "plugin/rokugan").mkdir(parents=True)
            with patch.object(gm, "HERE", folder), patch.object(gm, "PROJ", folder):
                for _ in range(2):
                    gm.objective_pass(data)
                    self.assertEqual(cmds[8], self.offer[8])
                    self.assertEqual(load(registry), previous)
                    self.assertEqual(len(cmds), 9)


if __name__ == "__main__":
    unittest.main()
