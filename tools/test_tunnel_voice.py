"""Shiro Iuchi tunnel. Run --engine [cases] or --check for the existing booth traces."""
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

CLOSED, MOUTH, OUT = ORDER = ["512494314", "1112292243", "869195208"]
WAX = {"M399": "#11#", "M403": "#9#", "M404": "#18#", "M408": "#19#"}
TIP = " (The quartermaster sells Spare Wax: in battle, it puts an ally's wax back in.)"
OBJECTIVE = "Follow the camp road east to the wind tunnel, then on to Shiro Iuchi's gate." + TIP
CASES = {"closed": CLOSED, "later": MOUTH, "enter": MOUTH, "return": OUT}


def line(cmd):
    assert cmd["cmd"] == "cmd_showmsg" and not cmd["name"]
    return key("", cmd["text"])


class WindTunnel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = load(PROJECT / "data/map.json")
        cls.camp = cls.maps["M408"]["event"]

    def test_voice(self):
        check_pack(self, 95, "4a10dfc5b36351a0d39e1eb9b108fcdd511a3415f9bbb0e38f874e310aa4dd2f", ORDER)
        self.assertIn("-2042291642", load(VO / "index.json")["lines"])

    def test_army(self):
        gate = self.camp["#2#"]
        closed, ready = gate["page"]
        self.assertEqual([closed["trigger"], ready["trigger"]], [5, 5])
        self.assertFalse(closed["reqs"])
        self.assertEqual(ready["reqs"], [dict(lvar="G1022", op="==", rvar=True)])
        before, back = closed["cmdblock"]
        self.assertEqual(line(before), CLOSED)
        self.assertEqual(back["pos"], [-2.0, 0])
        intro, menu = ready["cmdblock"]
        self.assertEqual(line(intro), MOUTH)
        yes, no = menu["cmdblocks"]
        self.assertEqual(no, [back])
        self.assertEqual(yes[0], dict(cmd="cmd_compute", lvar="G999", op="=", rvar=True))
        self.assertEqual(line(yes[1]), "663372270")
        self.assertEqual(yes[-1]["dest"]["mapid"], "M409")
        self.assertEqual(self.camp["#1#"]["pos"][2], gate["pos"][2])
        self.assertLess(self.camp["#1#"]["pos"][0], gate["pos"][0])

    def test_old_save_objective(self):
        intro = self.camp["#3#"]["page"][1]
        text, stored = intro["cmdblock"][0]["cmdblocks"][0][-2:]
        self.assertEqual(text["text"], "Objective: " + OBJECTIVE)
        self.assertEqual((stored["lvar"], stored["rvar"]), ("G1227", 145))
        self.assertEqual(load(ROOT / "tools/_objectives.json")[144], OBJECTIVE)
        self.assertIn(OBJECTIVE, (PROJECT / "plugin/rokugan/RokuganObjectives.sk").read_text(encoding="utf-8"))

    def test_wax(self):
        for m, number in WAX.items():
            e = self.maps[m]["event"][number]
            page, = e["page"]
            self.assertEqual(page["trigger"], 6)
            self.assertEqual(page["reqs"], [dict(lvar="G999", op="==", rvar=True)])
            cleared, response = page["cmdblock"]
            self.assertEqual(cleared, dict(cmd="cmd_compute", lvar="G999", op="=", rvar=False))
            self.assertEqual(line(response), OUT)
        count = [key(c["name"], c["text"]) for c in messages(self.maps)]
        self.assertEqual([count.count(k) for k in ORDER], [1, 1, len(WAX)])


def run(case, check):
    name = "tunnel_booth_" + case
    if not check:
        import playbot
        flags = "" if case == "closed" else "G1022"
        if case == "return":
            flags += ",G999"
        steps = ["wait 6900"]
        if case != "return":
            steps += ["hold right 1180", "wait 650"]
        steps += ["shot " + name + "_scene"]
        steps += ["untilmap M409 97000", "wait 1600"] if case == "enter" else ["wait 15100"]
        steps += ["vars G999"]
        _, late = playbot.launch(name, "M408", 33 if case == "return" else 132.5, 20, steps, lead="P106", lv="42",
                                 vars_=flags, choice="0" if case == "enter" else "1", extra=["hear", "clock 11"],
                                 fast=False, hidden=True, quiet=True, secs=155)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |NOT set|NOT reached|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in ORDER]
        assert heard == ([] if tag == "CUT" else [CASES[case]]), (case, tag, heard)
    assert "BOT var G999 = " + ("true" if case == "enter" else "false") in log
    print(case, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
