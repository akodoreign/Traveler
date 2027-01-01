"""M453. All phase controls, the joined approach and genuine two-party trades."""
import json
from pathlib import Path
from hashlib import sha256
import unittest

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
CHANGED = (2, 3, 11, 12, 13, 21, 23)
ORIGINAL = "26b07098246138849ce0a06861d99c2dcf3fdefa4c9dd07ebb676d20e927edc2"


def path(steps, bits, trade_count):
    ready = False
    choices = []
    calls = []
    flags = []
    messages = []

    def follow(commands):
        nonlocal ready
        for c in commands:
            if c["cmd"] == "cmd_if":
                guard, = c["reqs"]
                assert guard in (g.flag("G1160", 0), g.flag("G1196", False))
                ok = bits == 0 if guard["lvar"] == "G1160" else not ready
                b = int(not ok)
                if b < len(c["cmdblocks"]):
                    follow(c["cmdblocks"][b])
            elif c["cmd"] == "cmd_compute":
                flags.append((c["lvar"], c["rvar"]))
                if c["lvar"] == "G1196":
                    ready = c["rvar"]
            elif c["cmd"] == "cmd_choices":
                use_trade = len(choices) < trade_count
                choices.append(c["text1" if use_trade else "text0"])
                if use_trade:
                    assert c["cmdblocks"][1] == g.TRADE_ONE
                else:
                    follow(c["cmdblocks"][0])
            elif c["cmd"] == "cmd_script":
                calls.append(c["code"])
            elif c["cmd"] == "cmd_showmsg":
                messages.append(c["text"])

    follow(steps[1:33])
    return ready, choices, calls, flags, messages


class FinalRoster(unittest.TestCase):
    def test_confirmation_and_six_original_decisions(self):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        from smoke_court import original
        from damned_time import original as before_time
        import last_orbit, crane_return
        def before_mask(room):
            import flight_road
            import plum_field
            import votive_road,valley_road,last_roads,falling_glaze,morning_root
            return last_orbit.original(crane_return.original(flight_road.original(plum_field.original(votive_road.original(valley_road.original(last_roads.original(falling_glaze.original(morning_root.original(room)))))))))
        import nashiko_flight
        court = nashiko_flight.original(maps["M453"], "M453")
        evt = original(before_time(before_mask(court)))["event"]["#3#"]
        steps = evt["page"][1]["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(82, len(steps))
        for place in CHANGED:
            self.assertEqual(steps[place], g.F09_FINAL[place - 1])
        self.assertEqual([steps[i]["gid"] for i in (8, 17, 31)], [167, 168, 169])
        self.assertEqual([steps[i]["lvar"] for i in (9, 18, 32, 80)], ["G1192", "G1193", "G1194", "G1197"])
        yes, accepted, swapped, flags, messages = path(steps, 0, 0)
        self.assertTrue(yes)
        self.assertEqual(accepted, ["Begin."])
        self.assertEqual(swapped, [])
        self.assertTrue(any("Shields broken in the debate" in t for t in messages))
        self.assertFalse(any("Party B" in t or "fFight(" in t or "choose your best four" in t for t in messages))
        self.assertEqual(flags, [("G1192", True), ("G1193", True), ("G1196", False),
                                 ("G1196", True), ("G1194", True)])
        for bits in range(1, 256):
            for offers in range(7):
                ready, menu, calls, updates, words = path(steps, bits, offers)
                self.assertEqual(ready, offers < 6)
                self.assertEqual(menu, ["Trade one traveler."] * offers + ["These four. (Begin.)"] * int(ready))
                self.assertEqual(calls, ["::Rokugan.fSwapAll();"])
                self.assertEqual(updates, flags if ready else flags[:3] + flags[-1:])
                self.assertEqual(words.count("Party B steps in."), 1)
        for place in CHANGED:
            original, = steps[place]["cmdblocks"][1]
            steps[place] = original
        self.assertEqual(str(key("", steps[12]["text"])), "-1798671821")
        baseline = {"M453": {"event": {"#3#": evt}}}
        self.assertEqual(sha256(json.dumps(baseline, ensure_ascii=False, sort_keys=True,
                                           separators=(",", ":")).encode()).hexdigest(), ORIGINAL)


if __name__ == "__main__":
    unittest.main()
