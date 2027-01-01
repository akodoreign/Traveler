"""Deck staging. Run plain for in-memory checks, --engine first for X173."""
from copy import deepcopy
import itertools
import json
from pathlib import Path
import re
import sys
import unittest

import orochi_water as scene

ROOT = Path(__file__).resolve().parent.parent
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
OUT = ROOT / "_art/preview/bot"
TRACE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))


def engine(k):
    import playbot
    assert k in ("first", "retry", "stop", "loss", "wait", "calm", "rail", "wreck", "eight", "muster")
    tag = "deep_" + k
    flags = "G060=22,G1207,G1801,G1227=14"
    if k in ("eight","muster"):
        flags += ",G1162=1"
    retry = k in ("retry", "wait", "calm", "rail", "wreck")
    if retry:
        flags += ",G1220"
    if k == "calm":
        flags += ",G1221"
    steps = ["wait 6521", TRACE, "warp M464 " + ("72 18" if retry else "56 16")]
    if retry:
        steps += ["wait 3960", "face 72 16", "wait 781", "hold z 104", "wait 2086"]
    else:
        steps += ["until G1220 25000", "wait 4980"]
    win = k in ("first", "retry", "stop", "rail", "wreck", "eight")
    if win:
        steps += ["until G1221 318000"]
    steps += ["untilmap M464 150000", "wait 1382", TRACE, "shot " + tag + "_field", "wait 629"]
    _, late = playbot._launch(tag, "M903", 27.5, 22.5, steps, vars_=flags, lead="P107",
                              party="" if k in ("loss", "eight", "muster") else "P100,P102,P104",
                              lv={"loss":"1", "eight":"98"}.get(k,"99"),
                              choice="1" if k == "wait" else "0", fast=True, hidden=True, laptop=True,
                              quiet=True, extra=[tag, "clock 22.", "encinc 0"] + (["tank"] if win and k!="eight" else []), secs=520)
    assert not late
    verify(k)


def verify(k):
    tag = "deep_" + k
    folder = OUT / tag
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable", log)
    rows = re.findall(r"^\[DEEP\] (.+)$", log, re.M)
    assert rows and " A0 P0 Q0 M1 " in rows[-1], rows[-1:]
    logged = {row.split()[0] for row in rows}
    probe = k in ("rail", "wreck", "muster")
    won = k in ("first", "retry", "stop", "rail", "wreck", "eight")
    assert log.count("[DEEP-PROBE]") == int(probe)
    assert log.count("[RT] ARRIVE M809") == int(k in ("first", "retry", "stop", "loss","eight"))
    if k in ("eight","muster"):
        assert all(row.endswith(" CP107P100P101P102P103P104P105P106") for row in rows)
        assert any(row.startswith("storm810 ") and " A8 " in row for row in rows),rows[0]
        assert log.count("[RT] reunion M809 X173 E607")==int(k=="eight")
        if k=="muster":
            for cue in ("rise1270","challenge946"):
                assert any(row.startswith(cue+" ") and " A9 " in row for row in rows),rows[:7]
        assert not any("tank" in line for line in log.splitlines() if "[RT] arg " in line)
    if k in ("retry", "rail", "wreck", "wait"):
        assert log.count("The sea is very still, and very dark.") == 1
        assert ("CHOICE 1: Not yet." if k == "wait" else "CHOICE 0: Call to it.") in log
    if k == "calm":
        assert "Calm water, all the way to the horizon." in log
    assert (" G11" if won or k == "calm" else " G10") in rows[-1]
    assert log.count("Nobody said it talks.") == int(k in ("first", "loss", "stop","eight","muster"))
    assert log.count("Got 20000 zeni.") == int(won)
    expected = set()
    if k in ("first", "loss", "stop","eight","muster"):
        expected.update(("storm810", "rise1270"))
        if k == "stop":
            assert any("stopped M464 G100 A0 P0 Q0 M1" in row for row in rows)
        else:
            expected.update("rise2220 rise2580 watch817 sayo886 challenge946".split())
    elif k == "retry" or probe:
        expected.add("call1981")
    if k in ("loss","muster"):
        expected.add("patience1459")
        assert "The sea is patient." in log
    if won:
        dead = " G111" in rows[-1]
        if probe:
            assert dead == (k == "wreck")
        assert log.count("Got an Orochi Scale.") == 1
        assert ("Enough. You fight well." in log) == (not dead)
        expected.update("given351 landed545 home1845".split())
        if dead:
            expected.update("wreck1220 salvage1583 still1580".split())
        else:
            expected.update("rail380 rail1040 rail2120 enough996 scale925 chest920 sink465 sink1717 sink3216".split())
    assert expected == logged - {"field", "stopped"}, (expected - logged, logged - expected)
    for key in expected:
        assert (folder / f"{tag}_{key}.png").stat().st_size > 4096, key
    poses = re.findall(r"^\[CHIN\] (\w+) (x\S+ y\S+ z\S+) f(\S+)", log, re.M)
    fixed = [xyz for key, xyz, f in poses if not key.startswith(("rise", "sink"))]
    assert len(set(fixed)) <= 1, fixed
    if "rail2120" in expected:
        held = [float(f) for key, xyz, f in poses if key in ("rail2120", "enough996", "given351", "landed545")]
        assert held == [68.25] * 4, held
    print(tag, len(expected), rows[-1], flush=True)


class Water(unittest.TestCase):
    def setUp(self):
        room = json.loads((PROJECT / "data/map.json").read_bytes())["M464"]
        if scene.routes(room)[0][1] == scene.cue("storm"):
            self.old = scene.original(room)
            self.new = room
        else:
            self.old, self.new = room, deepcopy(room)
            scene.stage({"M464": self.new})

    def test_restore(self):
        self.assertEqual(scene.original(self.new), self.old)
        test = deepcopy(self.old)
        # Reproduce the generator's shared OROCHI[-2:] before JSON serialisation.
        first, retry = scene.routes(test)
        retry[:] = first[-2:]
        shared = retry[-1]
        for _ in range(2):
            scene.stage({"M464": test})
        self.assertEqual(test, self.new)
        self.assertEqual(shared, scene.routes(self.old)[0][-1])

    def test_all_results(self):
        for old, new in zip(scene.routes(self.old), scene.routes(self.new)):
            self.assertEqual(new[-2], old[-2])
            self.assertEqual(new[-2]["gid"], 173)
            self.assertEqual(new[-1]["reqs"], old[-1]["reqs"])
            for victory, fatal in itertools.product((False, True), repeat=2):
                body = new[-1]["cmdblocks"][int(not victory)]
                flat = []
                for c in body:
                    if c.get("reqs") == [scene.flag("G1222")]:
                        flat.extend(c["cmdblocks"][int(not fatal)])
                    else:
                        flat.append(c)
                prior = old[-1]["cmdblocks"][int(not victory)]
                if victory and fatal:
                    prior = [prior[i] for i in (3, 4, 6, 7, 9, 10, 11)]
                self.assertEqual([c for c in flat if c["cmd"] != "cmd_script"], prior)
                self.assertEqual(flat[0], scene.cue("patience" if not victory else "wreck" if fatal else "rail"))
                self.assertEqual(flat[-3 if victory else -1], scene.cue("end"))
                if victory:
                    for op, mark in (("cmd_itemop", "given"), ("cmd_moneyop", "landed")):
                        i, = [j for j, c in enumerate(flat) if c["cmd"] == op]
                        self.assertEqual(flat[i-1], scene.cue(mark))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("--engine", "--verify"):
        for name in sys.argv[2:]:
            (engine if sys.argv[1] == "--engine" else verify)(name)
    else:
        unittest.main()
