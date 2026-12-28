"""One Yasuki Tessai, his original agreement and both independently claimed chests."""
from copy import deepcopy
import hashlib
from itertools import product
import json
from pathlib import Path
import unittest

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = {6: '23ab9f6f262a0ecc93cc02cbf893b2a4084c2f3cf3a6cf64431beeaef00decfd', 7: '5ee99cfb0841daa1f3977db96c9462a8228b43b95a578ce059fc0d9f8f074da6', 8: 'd1cc95fd92bb27798ac3ad320d717072f4656c51dcbde52e5f00fcb8f2fe32af'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def present(terms, flags):
    return all(t["op"] == "==" and flags[t["lvar"]] == t["rvar"] for t in terms or [])


def interact(event, flags):
    if not present(event.get("reqs0"), flags):
        return []
    commands = list(next(p["cmdblock"] for p in reversed(event["page"]) if present(p.get("reqs"), flags)))
    result = []
    while commands:
        cmd = commands.pop(0)
        op = cmd["cmd"]
        if op == "cmd_if":
            cmdlist = cmd["cmdblocks"][int(not present(cmd["reqs"], flags))]
            commands[:0] = cmdlist
        elif op == "cmd_script":
            assert cmd == g.script("::rpgstage.searchpush = 0;")
        elif op == "cmd_compute":
            assert cmd["op"] == "=" and cmd["lvar"] in ("G410", "G411")
            flags[cmd["lvar"]] = cmd["rvar"]
        else:
            assert op in ("cmd_showmsg", "cmd_itemop", "cmd_moneyop")
            result.append(cmd)
    return result


class TessaiInTheShrine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = json.loads((PROJECT / "data/map.json").read_bytes())["M226"]["event"]
        cls.voice = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_only_one_tessai_and_stable_numbers(self):
        generated = g.squid_shrine_1()[1].ev
        for table in (self.events, generated):
            self.assertNotIn("#5#", table)
            self.assertEqual([n for n, e in table.items() if e.get("mdlid") == "EP487"], ["#6#"])
            self.assertEqual(table["#6#"]["reqs0"], [g.flag("G387")])
            self.assertEqual(table["#6#"]["page"][0]["trigger"], 2)
            for i in (6, 7, 8):
                name = f"#{i}#"
                self.assertEqual(table[name]["page"], self.events[name]["page"])
        for i, old in ORIGINAL.items():
            e = deepcopy(self.events[f"#{i}#"])
            if i == 6:
                first, switch = e["page"][0]["cmdblock"]
                self.assertEqual(switch["reqs"], [g.flag("G1321")])
                line, = switch["cmdblocks"][0]
                e["page"][0]["cmdblock"] = [first, line]
            else:
                for branch in e["page"][0]["cmdblock"][0]["cmdblocks"]:
                    self.assertEqual(branch.pop(-2), g.script("::rpgstage.searchpush = 0;"))
            self.assertEqual(digest(e), old)

    def test_one_press_opens_only_once(self):
        clear = g.script("::rpgstage.searchpush = 0;")
        for i, flag in [(7, "G410"), (8, "G411")]:
            event = self.events[f"#{i}#"]
            opening, followup = event["page"]
            condition, = opening["cmdblock"]
            self.assertEqual(condition["reqs"], [g.flag("G387")])
            self.assertEqual(len(condition["cmdblocks"]), 2)
            for branch in condition["cmdblocks"]:
                self.assertEqual([cmd["cmd"] for cmd in branch[-3:]], ["cmd_showmsg", "cmd_script", "cmd_compute"])
                self.assertEqual(branch[-2:], [clear, g.setf(flag)])
                self.assertEqual(branch.count(clear), 1)
            self.assertEqual(followup["cmdblock"], [g.narrate("An empty loot chest.")])

    def test_visitor_reserve_and_the_original_voices(self):
        for member in ("visitor", "reserve", *range(8)):
            for ally, returned in product((False, True), repeat=2):
                flags = dict(G387=ally, G402=returned, G1321=isinstance(member, int), G1160=int(member == "reserve") * 2)
                before = flags.copy()
                talk = interact(self.events["#6#"], flags)
                self.assertEqual(flags, before)
                if not ally:
                    self.assertEqual(talk, [])
                    continue
                self.assertEqual([c["name"] for c in talk], ["Yasuki Tessai"] * 2)
                heard = [key(c["name"], c["text"]) for c in talk]
                self.assertEqual(heard[0], "-1787339900")
                self.assertIn(heard[0], self.voice)
                if flags["G1321"]:
                    self.assertEqual(heard[1], "-953171976")
                    self.assertIn(heard[1], self.voice)
                else:
                    self.assertEqual(talk[1]["text"], "Those two chests are mine. Ask Captain Kakita.")
                    self.assertNotIn(heard[1], self.voice)

    def test_two_independent_chests_and_old_visits(self):
        for ally, one, two, inside, returned, reverse in product((False, True), repeat=6):
            flags = dict(G387=ally, G410=one, G411=two, G1321=inside, G402=returned)
            loot = []
            for i in ([8, 7] if reverse else [7, 8]):
                event = self.events[f"#{i}#"]
                was_empty = flags["G410" if i == 7 else "G411"]
                result = interact(event, flags)
                loot += [a for a in result if a["cmd"] != "cmd_showmsg"]
                if was_empty:
                    self.assertEqual(result[0]["text"], "An empty loot chest.")
                elif ally:
                    self.assertIn("Tessai's men", result[0]["text"])
                repeat = interact(event, flags)
                self.assertEqual([a["text"] for a in repeat], ["An empty loot chest."])
            self.assertTrue(flags["G410"] and flags["G411"])
            earned = [("W121", 1)] if not ally and not one else []
            if not ally and not two:
                earned.append(("zeni", 1500))
            self.assertCountEqual([(a.get("itemid", "zeni"), a.get("num", a.get("amount"))) for a in loot], earned)


if __name__ == "__main__":
    unittest.main()
