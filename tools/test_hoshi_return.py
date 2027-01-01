"""Checkpoint and dialogue invariants for the eight road endings."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import hoshi_return as h
from pack_voices import key


PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"


def commands(maps, mid):
    event = maps[mid]["event"][f"#{h.SITES[mid][0]}#"]
    return event["page"][0]["cmdblock"]


def voices(block, index):
    for cmd in block:
        if cmd["cmd"] == "cmd_showmsg":
            k = key(cmd["name"], cmd["text"])
            if k in index:
                yield k
        for arm in cmd.get("cmdblocks", []):
            yield from voices(arm, index)


class ReturnToHoshi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.original = {m: h.original(maps[m], m) for m in h.SITES}
        cls.current = deepcopy(cls.original)
        h.stage(cls.current)
        cls.index = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_checkpoints_and_first_meetings(self):
        restored = deepcopy(self.current)
        h.stage(restored)
        self.assertEqual(restored, self.current)
        h.unstage(restored)
        self.assertEqual(restored, self.original)
        h.stage(restored)
        self.assertEqual(restored, self.current)
        for mid, (_, _, checkpoint) in h.SITES.items():
            old = commands(self.original, mid)
            new = commands(self.current, mid)
            self.assertEqual(new[:3], old[:3])
            self.assertEqual(new[3]["cmdblocks"][1], old[3:4])
            save, direct, decline = new[4]["cmdblocks"]
            self.assertEqual(save[0]["code"], f'::rpgvar["G1398"] = {checkpoint};')
            self.assertEqual(save[1]["key"], "menu_save")
            self.assertEqual(save[2]["code"], '::rpgvar["G1398"] = 0;')
            self.assertEqual(save[3:], direct)
            self.assertEqual(decline, old[4]["cmdblocks"][2])
            old_loop = old[4]["cmdblocks"][1][-1]["cmdblocks"][0]
            for path in (save, direct):
                prompt, paths = path[-1]["cmdblocks"][0]
                self.assertEqual(prompt["cmdblocks"][1], old_loop[:1])
                self.assertEqual(paths, old_loop[1])
            self.assertEqual(json.dumps(new).count("G1398"), 2)

    def test_only_after_the_meeting_without_reserves(self):
        for mid in h.SITES:
            body = commands(self.current, mid)
            gates = [body[3]] + [path[-1]["cmdblocks"][0][0] for path in body[4]["cmdblocks"][:2]]
            for gate in gates:
                self.assertEqual(gate["cmd"], "cmd_if")
                self.assertEqual(len(gate["reqs"]), 10)
                self.assertTrue(all(q["op"] == "==" for q in gate["reqs"]))
                self.assertEqual(gate["reqs"], gates[0]["reqs"])
            for mask, met, reserve in product(range(256), (False, True), (0, 30, 225)):
                flags = {f"G{1234+i}": bool(mask & (1 << i)) for i in range(8)}
                flags.update(G1801=met, G1160=reserve)
                self.assertEqual(all(flags[q["lvar"]] == q["rvar"] for q in gates[0]["reqs"]),
                                 met and mask == 255 and not reserve, (mid, mask, met, reserve))

    def test_travel_save_or_stay_without_falling_through(self):
        for mid in h.SITES:
            body = commands(self.current, mid)
            save, direct, decline = body[4]["cmdblocks"]
            move = direct[-1]["cmdblocks"][0][1]["cmdblocks"][8][1]["cmdblocks"][0][-1]
            self.assertEqual(move["dest"], {"mapid": "M120", "pos": [10.5, None, 6., 0.]})
            for resume, gate in [(False, body[3]), (True, save[-1]["cmdblocks"][0][0])]:
                message, menu, exit_cmd = gate["cmdblocks"][0]
                self.assertEqual(message["text"], h.HOME)
                self.assertEqual(menu["cmd"], "cmd_choices")
                self.assertFalse(menu["backenable"])
                labels = [menu[f"text{i}"] for i in range(len(menu["cmdblocks"]))]
                expected = [("Return to the inn.", [move]), ("Stay here.", decline)]
                if not resume:
                    expected.insert(0, ("Save here.", [save[1]]))
                self.assertEqual(list(zip(labels, menu["cmdblocks"])), expected)
                self.assertEqual(exit_cmd, {"cmd": "cmd_ret"})

    def test_all_recordings_preserved_and_no_new_voice(self):
        self.assertNotIn(key("", h.HOME), self.index)
        for mid in h.SITES:
            mark = "-2137068140" if mid in ("M509", "M529") else "-660144759"
            keys = [mark, "554120084", "-312077657", "554120084", "-312077657"]
            for maps in (self.original, self.current):
                self.assertEqual(list(voices(commands(maps, mid), self.index)), keys, mid)

    def test_do_not_remove_a_different_menu(self):
        altered = deepcopy(self.current)
        commands(altered, "M151")[3]["cmdblocks"][0][1]["text0"] = "Other"
        with self.assertRaisesRegex(ValueError, "M151"):
            h.unstage(altered)

    def test_generator_keeps_all_existing_save_numbers(self):
        import checkpoint_objectives
        import gen_maps as g
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        # Start with raw chapter endings. Then rerun the same checkpoint
        # registration on the installed, already-numbered representation.
        for mid, (eid, _, _) in h.SITES.items():
            events = g.Events(SimpleNamespace(mid=mid))
            events.n = eid - 1
            events.pos = lambda *args: [0, 0, 0, 0]
            g.finale_gate(events, *g.FINALE_GATES[mid])
            raw = events.ev[f"#{eid}#"]["page"][0]["cmdblock"]
            commands(maps, mid)[:] = raw
        expected = (PROJECT / "plugin/rokugan/RokuganResumeData.sk").read_text(encoding="utf8")
        for _ in range(2):
            with patch.object(g, "write_text_locked") as writer, patch.object(g, "RESUME", []):
                g.resume_pass(maps)
                writer.assert_called_once()
                self.assertEqual(writer.call_args.args[1], expected)
            checkpoint_objectives.apply(maps)
            for mid in h.SITES:
                self.assertEqual(commands(maps, mid), commands(self.current, mid), mid)


if __name__ == "__main__":
    unittest.main()
