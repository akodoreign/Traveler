"""Naohida's Support panel. --engine checks a disposable battle and --check reads its log."""
import re
import subprocess
import sys
import time
import unittest

from pack_voices import key
from test_nezumi_guards import PROJECT, ROOT, VO, load

NOTICE = ("(Naohida's Powder Charge hits all enemies with Fire. He can answer three calls in all. "
          "Iuchi Karasu still travels with you and sends notes.)")


class PowderCalls(unittest.TestCase):
    def test_notice_after_both_truces(self):
        import gen_maps as gm

        page = load(PROJECT / "data/map.json")["M408"]["event"]["#3#"]["page"][1]
        self.assertEqual(page["reqs"], [gm.flag("G1022", False), gm.flag("G1010")])
        scene = page["cmdblock"][0]["cmdblocks"][0]
        truce = next(i for i, c in enumerate(scene) if c.get("reqs") == [gm.flag("G983")])
        self.assertEqual(len(scene[truce]["cmdblocks"]), 2)
        join = gm.guest_join(13)
        self.assertEqual(join[:2], [gm.setf("G1036"), dict(cmd="cmd_compute", lvar="G232", op="=", rvar=13)])
        self.assertIn("Support, a free action once a round", join[2]["text"])
        self.assertEqual(key("", join[2]["text"]), "1603864743")
        for commands in [gm.S01_UNI4, scene]:
            at = commands.index(join[0])
            self.assertEqual(commands[at:at+4], join + [gm.narrate(NOTICE)])
        self.assertLess(truce, scene.index(join[0]))

    def test_panel_stays_silent(self):
        lines = load(VO / "index.json")["lines"]
        self.assertIn("1603864743", lines)
        self.assertNotIn(key("", NOTICE), lines)

    def test_guest_skill_and_save_scope(self):
        skill = load(PROJECT / "data/skill.json")["S565"]
        self.assertEqual((skill["name"], skill["rt_gnum"], skill["rt_gmdl"]),
                         ("Naohida: Powder Charge", 13, "EP1101"))
        self.assertTrue(skill["rt_guest"] and skill["rt_aoe"])
        self.assertEqual((skill["cmdtgt"], skill["elembits"]), (7, 64))
        ai = (PROJECT / "plugin/rokugan/RokuganAI.sk").read_text(encoding="utf-8")
        lifetime = int(re.search(r"::Rokugan\.GUEST_LIFE\s*<-\s*(\d+);", ai)[1])
        self.assertEqual(skill["rt_uses"] * lifetime, 3)
        data = load(PROJECT / "data/gvar.json")
        for flag in ["G1036", "G232", "G1362", "G1377", "G1397", "G1448"]:
            self.assertFalse(data[flag].get("shared"))
            self.assertFalse(data[flag]["defval"])


def battle(check):
    log = ROOT / "_art/preview/powder_calls.log"
    if not check:
        import engine_lock

        tool = PROJECT.parent
        script = "wait,2300|evalf,../../tools/test_powder_calls.sk|wait,600"
        args = [str(tool / "rpgcobo.exe"), "-testplay", "-battle", "M001", "3", "-debuglv", "20",
                "-rtparty", "P106", "-rtvar", "G1036,G232=13", "-rtbot", script]
        log.parent.mkdir(parents=True, exist_ok=True)
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
        with log.open("w") as out:
            proc = engine_lock.launch(args, cwd=tool, log=out, startupinfo=startup)
            try:
                deadline = time.monotonic() + 80
                while proc.poll() is None and time.monotonic() < deadline:
                    if re.search(r"BOT finished|\[POWDER\] three spent", log.read_text(errors="replace")):
                        break
                    time.sleep(.3)
            finally:
                engine_lock.stop(proc)
    text = log.read_text(errors="replace")
    assert not re.search("BOT evalf .* threw |AN ERROR|Exception in thread", text)
    rows = re.findall(r"\[POWDER\] (.+)", text)
    assert rows == ["free action, once this round, two left", "displaced with two left, cannot rejoin",
                    "reloaded and reselected with two left", "three spent, still gone on reload and re-entry"], rows
    print(*rows, sep="\n")


if __name__ == "__main__":
    if sys.argv[1:] in (["--engine"], ["--check"]):
        battle(sys.argv[1] == "--check")
    else:
        unittest.main()
