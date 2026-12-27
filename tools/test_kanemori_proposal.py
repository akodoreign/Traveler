"""python -E tools/test_kanemori_proposal.py [--engine [--resume]]"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import kanemori_proposal as proposal

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"


def commands(value):
    if isinstance(value, dict):
        if "cmd" in value:
            yield value
        for v in value.values():
            yield from commands(v)
    if isinstance(value, list):
        for v in value:
            yield from commands(v)


class Proposal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.town = json.loads((PROJECT / "data/map.json").read_bytes())["M424"]
        cls.flags = json.loads((PROJECT / "data/gvar.json").read_bytes())

    def test_rebuild(self):
        import gen_maps
        for fresh in (False, True):
            m = {"M424": deepcopy(self.town)}
            if fresh:
                m["M424"]["event"] = gen_maps.make("M424")[1].ev
            before = deepcopy(m)
            proposal.apply(m, self.flags)
            once = deepcopy(m)
            proposal.apply(m, self.flags)
            self.assertEqual(m, once)
            if not fresh:
                self.assertEqual(m, before)
            for key in proposal.FLAGS:
                self.assertIs(self.flags[key]["defval"], False)
            ev, prev = m["M424"]["event"], before["M424"]["event"]
            for key in ("#7#", "#9#", "#16#", "#19#"):
                self.assertEqual(ev[key], prev[key])
            for old, new in (("#12#", "#191#"), ("#15#", "#192#")):
                for who in (old, new):
                    self.assertEqual(ev[who]["page"][-1]["cmdblock"], prev[old]["page"][-1]["cmdblock"])
            def speech(value):
                return {(c["name"], c["text"]) for c in commands(value) if c["cmd"] == "cmd_showmsg"}
            self.assertEqual(speech(ev), speech(prev))

    def test_costs_and_rewards(self):
        events = self.town["event"]
        selected = [events[f"#{n}#"] for n in (12, 15, *range(190, 201))]
        items = [(c["itemid"], c["num"], c["op"]) for c in commands(selected) if c["cmd"] == "cmd_itemop"]
        self.assertCountEqual(items, [("I423", 1, 1), ("I436", 1, 1), ("I421", 1, 1),
                                      ("I435", 1, 0), ("I101", 5, 0)])
        self.assertNotIn("G1227", str(selected))
        self.assertNotIn("G1244", str(selected))
        speaker = events["#191#"]["page"]
        self.assertIn(proposal.flag("G1984"), speaker[-2]["reqs"])
        self.assertIn(proposal.flag("G1082", False), speaker[-2]["reqs"])
        self.assertIn(proposal.setv("G1082"), list(commands(speaker[-2])))
        for n, key, value in ((12, "G1981", False), (15, "G1981", False), (190, "G1981", True),
                              (190, "G1982", False), (191, "G1982", True), (192, "G1981", True)):
            for pg in events[f"#{n}#"]["page"]:
                self.assertIn(proposal.flag(key, value), pg["reqs"])
        self.assertEqual(events["#192#"]["mdlid"], events["#15#"]["mdlid"])
        self.assertEqual(events["#191#"]["mdlid"], events["#12#"]["mdlid"])
        self.assertEqual(events["#190#"]["mdlid"], events["#12#"]["mdlid"])

    def test_props_and_route_marker(self):
        plugin = PROJECT / "plugin/rokugan"
        self.assertIn(proposal.MARKER, (plugin / "RokuganMarker.sk").read_text(encoding="utf8"))
        self.assertIn("!storyOnly && !tid", proposal.MARKER)
        self.assertTrue((PROJECT / "resource/native_environment/flowers_oyuki_kasa.mdl")
                        .read_bytes().startswith(b"SMDL"))
        self.assertIn('joint("head")', (plugin / "RokuganSceneProps.sk").read_text(encoding="utf8"))

    def test_preexisting_save(self):
        # Pre-conversion completions still talk at the shop and the hut. Old
        # intermediate saves resume at pilfer or wine without a second remedy.
        def visible(n, flags):
            actor = self.town["event"][f"#{n}#"]
            for i in reversed(range(len(actor["page"]))):
                pg = actor["page"][i]
                reqs = pg.get("reqs") or actor.get(f"reqs{i}") or []
                if all((r["lvar"] in flags) == r["rvar"] for r in reqs):
                    return pg
        for flags in (set(), {"G1080"}, {"G1081"}, {"G1082"}):
            self.assertIsNone(visible(12, flags))
        flags = {"G1067", "G1080"}
        for pg, reward in ((1, "G1081"), (2, "G1082"), (3, None)):
            self.assertEqual(visible(12, flags), self.town["event"]["#12#"]["page"][pg])
            self.assertTrue(visible(15, flags))
            self.assertFalse(any(visible(n, flags) for n in range(190, 201)))
            if reward:
                flags.add(reward)


def engine(resume=False):
    import playbot
    name = "proposal_return" if resume else "proposal_full"
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    steps = ["wait 1000", check, f"shot {name}_start"]

    def visit(x, z, tx, tz, tag, flag=""):
        steps.extend([f"goto {x} {z} 12000", "wait 260", f"talkto {tx} {tz}"])
        if flag:
            steps.append(f"until {flag} 10000")
        steps.extend(["untilmap M424 10000", "wait 610", check, f"shot {name}_{tag}"])

    flags = "G1067,G1068,G1069,G060=11,G1227=155"
    if resume:
        flags += ",G1080,G1081,G1980,G1981,G1982,G1983"
        choices = "0,0,0"
    else:
        visit(140, 22, 140, 25, "brewed", "G1980")
        visit(140, 22, 140, 25, "drink", "G1080")
        visit(106, 18, 106, 21, "failed")
        visit(106, 18, 106, 21, "letter", "G1081")
        visit(106, 18, 106, 21, "wait")
        visit(106, 18, 106, 21, "street", "G1981")
        visit(119, 20, 119, 17, "jetty", "G1982")
        visit(130, 17, 130, 14, "proposal", "G1983")
        choices = "0,0,0,0,0,1,0,0,0,0,0,0,0,0"
    visit(135, 17, 135, 14, "answer", "G1984")
    visit(130, 17, 130, 14, "reward", "G1082")
    visit(130, 17, 130, 14, "husband")
    visit(135, 17, 135, 14, "wife")
    steps += ["vars G1080 G1081 G1082 G1980 G1981 G1982 G1983 G1984", "wait 750"]
    _, late = playbot.launch(name, "M424", 135 if resume else 140, 17 if resume else 22, steps,
                             vars_=flags, choice=choices, lead="P107", lv="27", hidden=True, quiet=True,
                             extra=["clock 11" if resume else "clock 21"], secs=195)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[MATCH\] (.*)", log)]
    print(*rows, sep="\n")
    assert not late and "BOT finished" in log and "NOT set" not in log
    assert not any(err in log for err in ("missing scene actor", "Exception in thread", "NOT reached",
                                          "BOT STUCK", " threw "))
    assert len(rows) == (5 if resume else 13)
    assert all(r[8:11] == ["155", "0", "M424"] for r in rows)
    assert all(r[6:8] == ["0", "0"] for r in rows[:-3])
    assert all(r[6:8] == ["1", "5"] for r in rows[-3:])
    assert rows[-5][11:] == ["67.5", "7.0", "0.00"]
    assert rows[-4][11:] == ["65.0", "7.0", "1.00"]
    assert rows[-1][11:13] == ["41.5", "12.5"]
    cast = [set(map(int, line.split())) for line in re.findall(r"\[CAST\] (.*)", log)]
    assert len(cast) == len(rows)
    assert cast[-5:] == [{191, 192, 197, 198, 199, 200}] * 2 + [{191, 192}] * 3
    hats = [list(map(float, s.split())) for s in re.findall(r"\[KASA\] (.*)", log)]
    assert hats[-5][1] > 3.25 and 2.5 < hats[-4][1] < 3.1
    if resume:
        assert all(r[:3] == ["0", "11", "11"] for r in rows)
    else:
        assert rows[0][3:6] == ["1", "1", "1"]
        assert all(r[3:6] == ["0", "0", "1"] for r in rows[1:6])
        assert all(r[:2] == ["0", "21"] for r in rows[:6])
        assert all(r[:6] == ["1", "7", "10", "0", "0", "0"] for r in rows[6:])
        assert [r[2] for r in rows[:6]] == ["11"] * 3 + ["10"] * 3
        assert rows[1][11:13] == ["70.0", "12.5"]
        assert rows[6][11:13] == ["59.5", "8.5"]
        assert rows[7][11:13] == ["65.0", "7.0"]
        assert all({190, 191, 192}.isdisjoint(m) for m in cast[:6])
        assert cast[6] == {190, 192} and cast[7] == {191, 192, 193, 194, 195, 196}


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine("--resume" in sys.argv)
    else:
        unittest.main()
