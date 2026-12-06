import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import apply_dialog_fixes as dialog


class Output(io.StringIO):
    def reconfigure(self, **kwargs):
        pass


def event(commands, reqs=None):
    return {"page": [{"reqs": reqs, "cmdblock": commands}]}


class DialogReconciliationTest(unittest.TestCase):
    def run_pass(self, maps, fixes):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "map.json"
            path.write_text(json.dumps(maps), encoding="utf-8")
            with patch.object(dialog, "DATA", directory), patch.object(dialog, "FIXES", fixes), \
                    patch.object(dialog, "REGEX", []), patch("sys.argv", ["apply_dialog_fixes.py"]), \
                    contextlib.redirect_stdout(Output()):
                dialog.main()
                once = json.loads(path.read_text(encoding="utf-8"))
                dialog.main()
                twice = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(once, twice)
            return once

    def test_insert_with_shared_command_is_repeat_safe_across_events(self):
        command = {"cmd": "cmd_compute", "lvar": "G1649", "op": "=", "rvar": True}
        fixes = [("after", "M220", "anchor", [("Sanae", "Wait here."), command])]
        maps = {"M220": {"event": {
            "#1#": event([dialog.msg("", "anchor")]),
            "#2#": event([dialog.msg("", "anchor")]),
        }}}
        result = self.run_pass(maps, fixes)
        for ev in result["M220"]["event"].values():
            self.assertEqual(len(ev["page"][0]["cmdblock"]), 3)
        self.assertNotIn("rtfx", command)

    def test_existing_page_with_revised_opening_is_not_duplicated(self):
        reqs = [{"lvar": "G1649", "op": "==", "rvar": True}]
        reset = {"cmd": "cmd_compute", "lvar": "G1649", "op": "=", "rvar": False}
        fixes = [("page", "M217/#6#", reqs, [("Sanae", "Old opening"), reset, ("", "She rejoins.")])]
        maps = {"M217": {"event": {"#6#": event(
            [dialog.msg("Sanae", "Revised opening"), dict(reset, rtfx="old"), dialog.msg("", "She rejoins.")],
            reqs,
        )}}}
        result = self.run_pass(maps, fixes)
        self.assertEqual(len(result["M217"]["event"]["#6#"]["page"]), 1)

    def test_removes_only_legacy_duel_before_generated_party_safe_duel(self):
        line = "A duel: first blood, no seconds. (Win or lose, fight it honorably.)"
        battle = {"cmd": "cmd_battle1", "mapid": "M001", "gid": 52}
        generated = [dialog.msg("", line), {"cmd": "cmd_script", "code": 'playermap["P132"]'},
                     {"cmd": "cmd_if"}, battle]
        anchor = dialog.msg("Ashimita", "If she can stand against me, she's earned her day.")
        old = [dict(dialog.msg("", line), rtfx="old"), dict(battle, rtfx="old")]
        block = [anchor] + old + generated
        self.assertEqual(dialog.remove_legacy_ashimita_duel(block), 1)
        self.assertEqual(block, [anchor] + generated)
        self.assertEqual(dialog.remove_legacy_ashimita_duel(block), 0)
        other = [anchor] + old + [dialog.msg("", "Different scene")]
        self.assertEqual(dialog.remove_legacy_ashimita_duel(other), 0)

    def test_installed_ashimita_duels_run_once_with_guest_handling(self):
        maps = json.loads((Path(dialog.DATA) / "map.json").read_bytes())
        found = 0
        for mid in ("M242", "M243", "M245", "M246"):
            for block in dialog.blocks(maps[mid]["event"]):
                for i, command in enumerate(block):
                    if not dialog.is_msg(command) or command["text"] != \
                            "If she can stand against me, she's earned her day.":
                        continue
                    found += 1
                    following = block[i + 1:i + 7]
                    battles = [c for c in following if c.get("cmd") == "cmd_battle1" and c.get("gid") == 52]
                    self.assertEqual(len(battles), 1, mid)
                    self.assertTrue(any(c.get("cmd") == "cmd_script" and 'playermap["P132"]' in c.get("code", "")
                                        for c in following), mid)
        self.assertEqual(found, 7)


if __name__ == "__main__":
    unittest.main()
