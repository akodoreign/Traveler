"""Guest 14, Sayo's village. --engine runs the lifetime counter and save/load test."""
import re
import subprocess
import sys
import time
import unittest

from pack_voices import key
from test_nezumi_guards import PROJECT, ROOT, VO, load

NOTICE = "(Hiro's No-dachi Sweep hits all enemies. He starts with six calls in all.)"


class SweepCalls(unittest.TestCase):
    def test_silent_notice(self):
        import gen_maps as gm

        world = load(PROJECT / "data/map.json")
        bank = world["M418"]["event"]["#3#"]["page"][1]["cmdblock"][0]
        self.assertEqual(bank["reqs"], [gm.flag("G1045", False), gm.flag("G1043")])
        join = gm.guest_join(14)
        self.assertEqual(join[:2], [gm.setf("G1056"), dict(cmd="cmd_compute", lvar="G232", op="=", rvar=14)])
        self.assertEqual(key("", join[2]["text"]), "274953977")
        self.assertIn("Support, a free action once a round", join[2]["text"])
        for cmds in (gm.S04_RON1, bank["cmdblocks"][0]):
            pos = cmds.index(join[0])
            self.assertEqual(cmds[pos:pos+4], join + [gm.narrate(NOTICE)])
        lines = load(VO / "index.json")["lines"]
        self.assertNotIn(key("", NOTICE), lines)
        self.assertIn("274953977", lines)
        self.assertIn("-1487099475", lines)

    def test_upgrade_after_victory(self):
        import gen_maps as gm

        choice = gm.HIRO_WELL[2]["cmdblocks"]
        fight, outcome = choice[0]
        self.assertEqual(fight["gid"], 175)
        self.assertEqual(outcome["reqs"], [dict(lvar="RESULT", op="==", rvar=1)])
        win, lose = outcome["cmdblocks"]
        self.assertEqual(win[3], gm.setf("G1803"))
        self.assertEqual(key("", win[4]["text"]), "-1487099475")
        self.assertNotIn("G1803", str(lose + choice[1]))
        self.assertNotIn("G1378", str(choice))

    def test_one_lifetime_counter(self):
        skills = load(PROJECT / "data/skill.json")
        ai = (PROJECT / "plugin/rokugan/RokuganAI.sk").read_text("utf8")
        multiplier = int(re.search(r"::Rokugan\.GUEST_LIFE\s*<-\s*(\d+);", ai)[1])
        for sid, limit in [("S588", 6), ("S646", 9)]:
            skill = skills[sid]
            self.assertEqual((skill["rt_gnum"], skill["rt_gmdl"], skill["cmdtgt"]), (14, "EP325", 7))
            self.assertTrue(skill["rt_guest"] and skill["rt_aoe"])
            self.assertEqual(skill["rt_uses"] * multiplier, limit)
        flags = load(PROJECT / "data/gvar.json")
        for name in ("G1056", "G1378", "G1448", "G1803"):
            self.assertFalse(flags[name]["defval"])
            self.assertFalse(flags[name].get("shared"))


def battle(check):
    log = ROOT / "_art/preview/sweep_calls.log"
    if not check:
        import engine_lock

        tool = PROJECT.parent
        script = "wait,2300|evalf,../../tools/test_sweep_calls.sk|wait,600"
        args = [str(tool / "rpgcobo.exe"), "-testplay", "-battle", "M001", "3", "-debuglv", "20",
                "-rtparty", "P107", "-rtvar", "G1056,G232=14", "-rtbot", script]
        log.parent.mkdir(parents=True, exist_ok=True)
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
        with log.open("w") as out:
            proc = engine_lock.launch(args, cwd=tool, log=out, startupinfo=startup)
            try:
                deadline = time.monotonic() + 80
                while proc.poll() is None and time.monotonic() < deadline:
                    if re.search(r"BOT finished|\[SWEEP\] nine spent", log.read_text(errors="replace")):
                        break
                    time.sleep(.3)
            finally:
                engine_lock.stop(proc)
    text = log.read_text(errors="replace")
    assert not re.search("BOT evalf .* threw |AN ERROR|Exception in thread", text)
    rows = re.findall(r"\[SWEEP\] (.+)", text)
    assert rows == ["six at join", "two calls leave four", "six spent across turns",
                    "cure after two leaves seven", "nine spent across turns and reload"], rows
    print(*rows, sep="\n")


if __name__ == "__main__":
    if sys.argv[1:] in (["--engine"], ["--check"]):
        battle(sys.argv[1] == "--check")
    else:
        unittest.main()
