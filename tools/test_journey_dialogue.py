"""Follow the well and garden in either order, including the return to the glade."""
from copy import deepcopy
from itertools import product
import unittest

import well_and_petal
from pack_voices import key
from test_nezumi_guards import PROJECT, VO, load, messages


def visit(world, mid, state, answer="win"):
    """Follow one #500 interaction and return the spoken keys and any transfer."""
    def eligible(reqs):
        return all(r["op"] == "==" and state.get(r["lvar"], False) == r["rvar"] for r in reqs or [])

    event = world[mid]["event"]["#500#"]
    if not eligible(event["reqs0"]):
        return []
    lines = []

    def play(block):
        for cmd in block:
            op = cmd["cmd"]
            if op == "cmd_showmsg":
                lines.append(key(cmd["name"], cmd["text"]))
            elif op == "cmd_compute" and cmd["op"] == "=":
                state[cmd["lvar"]] = cmd["rvar"]
            elif op == "cmd_if":
                if eligible(cmd["reqs"]):
                    play(cmd["cmdblocks"][0])
                elif len(cmd["cmdblocks"]) == 2:
                    play(cmd["cmdblocks"][1])
            elif op == "cmd_choices":
                play(cmd["cmdblocks"][int(answer == "decline")])
            elif op == "cmd_battle1":
                lines.append(cmd["gid"])
                state["RESULT"] = 1 if answer == "win" else 2
            elif op == "cmd_mapmove":
                lines.append(cmd["dest"]["mapid"])
            elif op != "cmd_script" or not (cmd["code"].startswith(well_and_petal.PREFIX)
                                             or cmd["code"] == "::rpgstage.searchpush = 0;"):
                raise AssertionError(cmd)

    page = next(p for p in reversed(event["page"]) if eligible(p["reqs"]))
    play(page["cmdblock"])
    return lines


class JourneyDialogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        world = load(PROJECT / "data/map.json")
        cls.before = {mid: well_and_petal.original(world[mid], mid) for mid in ("M418", "M421", "M615")}
        cls.scenes = deepcopy(cls.before)
        well_and_petal.stage(cls.scenes)

    def test_bindings(self):
        voices = load(VO / "index.json")["lines"]
        overrides = load(VO / "events.json")
        for mid, count in (("M418", 6), ("M421", 9), ("M615", 7)):
            self.assertNotIn("500", overrides.get(mid, {}))
            old = list(messages(self.before[mid]["event"]["#500#"]))
            new = list(messages(self.scenes[mid]["event"]["#500#"]))
            self.assertEqual(new, old)
            self.assertEqual(len(new), count)
            silent = [k for c in new if (k := key(c["name"], c["text"])) not in voices]
            self.assertEqual(silent, ["752114184"] if mid == "M418" else [])  # objective notice

    def test_access_and_reminders(self):
        for open_, tomie, asked, cured, answered in product((False, True), repeat=5):
            state = dict(G1801=open_, G1054=tomie, G1802=asked, G1803=cured, G1804=answered)
            for mid, available in (("M418", open_ and tomie), ("M421", open_ and asked), ("M615", open_)):
                reply = visit(self.scenes, mid, state.copy(), "decline")
                self.assertEqual(bool(reply), available)
                if available and mid == "M418" and (asked or cured):
                    self.assertEqual(reply, ["-220626479" if cured else "-762021767"])
                if available and mid == "M421" and cured:
                    self.assertEqual(reply, ["-1907659209"])
                if available and mid == "M615" and answered:
                    self.assertEqual(reply, ["857061520"])

    def test_first_last_and_retry(self):
        for modern, nashiko, okura, orochi, coda, garden_first in product((False, True), repeat=6):
            flags = dict(G1800=modern, G1197=nashiko, G1218=okura, G1221=orochi, G1208=coda,
                         G1801=True, G1054=True, G1378=4, G1227=220)
            with self.subTest(flags=flags.copy(), garden_first=garden_first):
                self.assertEqual(visit(self.scenes, "M418", flags),
                                 ["-85275858", "1272253305", "1339483223", "752114184"])
                self.assertEqual((flags["G1802"], flags["G1227"]), (True, 249))
                finish = modern and nashiko and okura and orochi and not coda
                route = ("M615", "M421") if garden_first else ("M421", "M615")
                for mid in route:
                    exit_ = ["1815941470", "M453"] if finish and mid == route[-1] else []
                    if mid == "M615":
                        expected = ["-1486523735", "-1264262053", "324210505", "1479793484", "155216466"]
                    else:
                        intro = ["-851652324", "1280156224"]
                        before = flags.copy()
                        self.assertEqual(visit(self.scenes, mid, flags, "decline"), intro)
                        self.assertEqual(flags, before)
                        self.assertEqual(visit(self.scenes, mid, flags, "loss"), intro + [175, "-590919257"])
                        self.assertEqual(flags, dict(before, RESULT=2))
                        expected = intro + [175, "1437160935", "22894376", "1198316844", "-1487099475"]
                    self.assertEqual(visit(self.scenes, mid, flags), expected + exit_)
                self.assertTrue(flags["G1803"] and flags["G1804"])
                self.assertEqual(flags["G1378"], 4)  # Four calls spent before the cure remain spent.


if __name__ == "__main__":
    unittest.main()
