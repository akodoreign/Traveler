"""Run a single route per game process with --engine followed by a route name."""
from pathlib import Path
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
AWAY = {"lvar": "G1345", "op": "==", "rvar": False}
HIRED = {"lvar": "G293", "op": "==", "rvar": 7}
FREE = dict(HIRED, op="!=")


class Presence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT / "data/map.json").read_bytes())

    def test_all_hired_followers(self):
        seen = 0
        for mid, area in self.maps.items():
            for eid, e in area.get("event", {}).items():
                if e.get("moveaction") != "rt_follow" or HIRED not in (e.get("reqs0") or []):
                    continue
                seen += 1
                self.assertEqual(e["mdlid"], "EP342", (mid, eid))
                self.assertEqual(e["reqs0"], [HIRED, AWAY], (mid, eid))
        self.assertGreaterEqual(seen, 500)

    def test_story_and_hire_post(self):
        for mid, event in [("M104", "#15#"), ("M170", "#6#")]:
            spot = self.maps[mid]["event"][event]
            for reqs in [spot["reqs0"], spot["page"][0]["reqs"]]:
                self.assertIn(AWAY, reqs)
                self.assertIn(FREE, reqs)
        for event in ("#7#", "#8#"):
            self.assertNotIn(FREE, self.maps["M170"]["event"][event]["reqs0"])

    def test_regenerate(self):
        import gen_maps as gm
        for mid in ("M104", "M170"):
            rebuilt = gm.make(mid)[1].ev
            active = self.maps[mid]["event"]
            if mid == "M170":
                for events in (active, rebuilt):
                    outer = events["#9#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
                    self.assertEqual(len(outer), 1)
                    rodent, other = outer[0]["cmdblocks"]
                    allies, alone = other[0]["cmdblocks"]
                    self.assertEqual(allies[1]["name"], "Gonta")
                    for branch, pos in [(rodent, 0), (allies, 2), (alone, 0)]:
                        self.assertEqual(branch[pos], gm.setf("G241"))
                        self.assertEqual(branch.count(gm.setf("G241")), 1)
            for eid, e in active.items():
                if e.get("mdlid") != "EP342" or not any(r["lvar"] == "G293" for r in e.get("reqs0") or []):
                    continue
                new = rebuilt[eid]
                self.assertEqual(new["reqs0"], e["reqs0"], (mid, eid))
                if "page" in e:
                    self.assertEqual(new["page"][0]["reqs"], e["page"][0]["reqs"], (mid, eid))


def engine(case):
    import playbot
    mid, x, z, flags = "M170", 90, 19, "G015,G240"
    name = "gonta_" + case
    party = ""
    extra = ["clock 10", "hear"]
    old = ",G293=7,G294=2"
    steps = ["wait 2650", CHECK, "shot " + name + "_before"]
    if case in ("paid", "usual", "squeak", "alone"):
        if case in ("paid", "squeak"):
            flags += old
        if case == "squeak":
            flags += ",G051"
        if case == "alone":
            flags = "G240"
        joined = {"squeak": "G256", "alone": "G241"}.get(case, "G257")
        steps += ["goto 96 19 44000", "until " + joined + " 35000",
                  "wait 2000", "goto 90 19 7600"]
    elif case in ("reentry", "release", "swap"):
        mid, x, z = "M101", 39, 39
        flags += old + ",G014,G054,G216,G249,G254,G2511,G1227=291,G1927,G1928,G257"
        party = "P100,P125"
        if case == "reentry":
            steps += ["goto 40 35 7300", "goto 60 29 9700", "goto 60 32 5500",
                      "untilmap M111 11500", "wait 1500", CHECK, "goto 27 7 9800", "untilmap M101 12000"]
        elif case == "release":
            steps += ["goto 36 36 5300", "talkto 35 33", "until G255 24000"]
        else:
            x, z = 52, 19
            extra.append("payarcher")
            steps += ["talkto 52 16", "wait 2500"]
    elif case in ("home", "cohort"):
        mid, x, z = "M104", 65, 26
        flags += ",G013,G014,G021"
        if case == "cohort":
            party = "P100,P125"
    elif case in ("gallery_hire", "gallery_party"):
        from test_gallery import GATE, RETURN
        mid, x, z = "M511", 70, 60
        flags = "G489,G1875,G1876,G1227=354" + old
        if case == "gallery_party":
            party = "P103,P125"
            flags += ",G257"
        steps += [s.replace("@name", name) for s in GATE] + ["wait 3100", CHECK] + RETURN[:-1]
    else:
        raise ValueError(case)
    steps += ["wait 1800", CHECK, "shot " + name + "_after", "pos"]
    lead = "P103" if mid == "M511" else "P100"
    _, late = playbot.launch(name, mid, x, z, steps, vars_=flags, party=party, lead=lead, lv="24",
                             extra=extra, choice="0,0", quiet=True, hidden=True,
                             fast=case not in ("paid", "usual"), secs=130)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    rows = re.findall(r"\[GONTA\] (\w+) ([\d ]+)", log)
    print(case, rows)
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread", "NOT set", "NOT reached", "BOT STUCK", " threw "))
    if case.startswith("gallery_"):
        assert [m for m, _ in rows] == ["M511", "M499", "M511"], rows
    else:
        assert len(rows) == (3 if case == "reentry" else 2)
    # Waiting prop, trailing hire, home post, party member, visible party followers,
    # contract ID, calls left, party flag, chapter-3 join flag.
    hired = "0 1 0 0 0 7 2 0 0"
    both = "0 0 0 1 1 7 2 1 1"
    guest = "0 0 0 1 1 0 0 1 0"
    post = "0 0 1 0 0 0 0 0 0"
    expected = {
        "paid": [hired, both],
        "usual": ["1 0 0 0 0 0 0 0 0", "0 0 0 1 1 0 0 1 1"],
        "squeak": [hired, "0 1 0 0 1 7 2 0 0"],
        "reentry": [both, both, both],
        "gallery_hire": [hired] * 3,
        "gallery_party": [both] * 3,
        "release": [both, "0 1 0 0 0 7 2 0 1"],
        "swap": [both, "0 0 0 1 1 1 3 1 1"],
        "home": [post, post],
        "cohort": [guest, guest],
        "alone": ["0 0 0 0 0 0 0 0 0"] * 2,
    }
    assert [v.strip() for _, v in rows] == expected[case], rows
    if case == "reentry":
        assert [m for m, _ in rows] == ["M101", "M111", "M101"]
    if case in ("paid", "usual"):
        assert "HEAR CUT" not in log and log.count("Gonta joins the party.") >= 1
    if case == "squeak":
        assert "Gonta joins the party." not in log and "Squeak joins the party." in log
    if case == "alone":
        assert "Nobody waits for her." in log and "joins the party." not in log


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--engine":
        engine(sys.argv[2])
    else:
        unittest.main()
