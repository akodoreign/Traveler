"""The first marker on the Hida road. Use --engine or --check with truth, kind and skip."""
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages


KAGE = ("-127836", "-1059116047")
NATSUKO = ("2023702921", "-553143651")
PAUSE = "-889907522"
TROTTING = "-1296314922"
CASES = ("truth", "kind", "skip")


def body(events):
    return events["#11#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def flatten(block, flags):
    for c in block:
        if c["cmd"] != "cmd_if":
            yield c
            continue
        assert all(r["op"] == "==" for r in c["reqs"])
        hit = all((r["lvar"] in flags) == r["rvar"] for r in c["reqs"])
        groups = c["cmdblocks"]
        if hit or len(groups) == 2:
            yield from flatten(groups[0 if hit else 1], flags)


def spoken(commands):
    return [key(c["name"], c["text"]) for c in commands if c["cmd"] == "cmd_showmsg"]


class RoadPromise(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = load(PROJECT / "data/map.json")
        cls.events = cls.maps["M140"]["event"]
        cls.script = body(cls.events)

    def test_both_recollections(self):
        for truth in (True, False):
            for rats in (True, False):
                with self.subTest(truth=truth, rats=rats):
                    flags = {f for f, active in (("G285", truth), ("G051", rats)) if active}
                    commands = list(flatten(self.script, flags))
                    self.assertEqual(spoken(commands), [
                        "1348482976", "-2120034125", KAGE[0 if truth else 1],
                        *NATSUKO, "-829353932", *([TROTTING] if rats else [])])
                    part = commands[5:13]
                    self.assertEqual([c["cmd"] for c in part], [
                        "cmd_script", "cmd_wait", "cmd_script", "cmd_wait",
                        "cmd_showmsg", "cmd_script", "cmd_wait", "cmd_showmsg"])
                    self.assertEqual([c["time"] for c in part if c["cmd"] == "cmd_wait"], [320, 460, 760])
                    self.assertEqual([part[i]["emo"] for i in (4, 7)], ["determined"] * 2)
                    self.assertIn("lord.dir = -Math.PI", part[0]["code"])
                    self.assertIn("scout.dir = -Math.PI", part[2]["code"])
                    self.assertIn("::aimdir(scout.pos,lord.pos)", part[5]["code"])
                    self.assertIn("::aimdir(lord.pos,scout.pos)", part[5]["code"])
                    for i in (0, 2, 5):
                        code = part[i]["code"]
                        self.assertIn('st.mapid=="M140"', code)
                        self.assertIn('ev.data["mdlid"]!="EP301"', code)
                        self.assertNotRegex(code, r"thread|sleep|while|::rpgvar|setManualAction")
                    self.assertEqual(commands[-1]["dest"]["mapid"], "M200")
                    self.assertTrue(any('fLead( "P101")' in c.get("code", "") for c in commands))

    def test_actor_and_reentry(self):
        self.assertEqual([n for n, e in self.events.items() if e.get("mdlid") == "EP301"], ["#8#"])
        event = self.events["#11#"]["page"][1]
        self.assertEqual(event["trigger"], 6)
        expected = {"G1198": False, "G1197": True, "G1208": True}
        for cond in (event["reqs"], event["cmdblock"][0]["reqs"]):
            self.assertEqual({r["lvar"]: r["rvar"] for r in cond}, expected)
        self.assertEqual(self.script[0]["lvar"], "G1198")
        self.assertIs(self.script[0]["rvar"], True)
        self.assertEqual(list(flatten(event["cmdblock"], set(expected))), [])

    def test_generated_and_exported(self):
        import gen_maps
        generated = body(gen_maps.make("M140")[1].ev)
        self.assertEqual(generated[5:9], self.script[5:9])
        self.assertEqual(generated[10:12], self.script[10:12])
        for flags in (set(), {"G285", "G051"}):
            self.assertEqual(spoken(flatten(generated, flags)), spoken(flatten(self.script, flags)))

    def test_audio_references(self):
        self.assertNotIn(PAUSE, spoken(messages(self.script)))
        rows = load(VO / "index.json")["lines"]
        for k in (*KAGE, *NATSUKO, PAUSE, TROTTING):
            self.assertIn(k, rows)
        self.assertTrue(any(m["name"] == "" and m["text"] == "A pause."
                            for mid, area in self.maps.items() if mid != "M140" for m in messages(area)))


def engine(case, check):
    assert case in CASES
    name = "marker_" + case
    folder = ROOT / "_art/preview/bot" / name
    skip = case == "skip"
    truth = case == "truth"
    if not check:
        import playbot
        flags = "G100,G101,G1197,G1208,G286" + (",G285,G051" if truth else "")
        probe = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
        steps = ([] if skip else ["wait 650", probe]) + ["until G1199 70000", "vars G1198 G1199"]
        _, late = playbot.launch(name, "M140", 53, 19, steps, vars_=flags, lead="P100", lv="55",
                                 extra=[] if skip else ["hear"], fast=skip, quiet=True, hidden=True, secs=115)
        assert not late
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and "BOT var G1198 = true" in log and "BOT var G1199 = true" in log
    assert not any(s in log for s in ("AN ERROR", "BOT threw ", "NOT reached", "NOT set", "[RT] voice:"))
    if not skip:
        assert re.findall(r"\[MARKER\] (\w+)", log) == ["lord", "scout", "promise"]
        assert (folder / (name + "_road.png")).is_file()
        expected = [KAGE[0 if truth else 1], *NATSUKO, *([TROTTING] if truth else [])]
        for tag in ("SAY", "END", "CUT"):
            heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log)
                     if k in (*KAGE, *NATSUKO, TROTTING, PAUSE)]
            assert heard == ([] if tag == "CUT" else expected), (case, tag, heard)
    print(case, "ok")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
