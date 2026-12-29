"""Check the custom motion and props of the misfiled Doji archive drawer."""
from pathlib import Path
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
ROOM = PROJECT / "resource/native_environment"
SCRIPTS = PROJECT / "plugin/rokugan"


class ThreeYears(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.story = (SCRIPTS / "RokuganMisfiled.sk").read_text("utf8")
        cls.events = json.loads((PROJECT / "data/map.json").read_bytes())["M508"]["event"]

    def test_three_drawers(self):
        family = ["year_" + n for n in ("rack", "box", "ink", "sheet")]
        for n in family:
            for ext in (".mdl", ".pm"):
                self.assertTrue((ROOM / (n+ext)).is_file(), n+ext)
        self.assertTrue((ROOM / "ninth_lift.mot").is_file())
        loader = (SCRIPTS / "plugin.sk").read_text("utf8")
        self.assertEqual(loader.count("RokuganMisfiled.sk"), 1)
        self.assertLess(loader.index("RokuganShelf.sk"), loader.index("RokuganMisfiled.sk"))

    def test_hooks(self):
        # An old map without the editor's companion patch must not ship.
        event = self.events["#15#"]
        self.assertEqual(event["pos"], [14, 10, 38, 2])
        code = str(event)
        self.assertEqual(code.count("misfiledBeat"), 2)
        seek = code.index('misfiledBeat("label")')
        read = code.index('misfiledBeat("sort")')
        move = code.index("stowPaperOverflow")
        self.assertLess(seek, read)
        self.assertLess(read, move)
        self.assertEqual(code.count("'itemid': 'I280'"), 1)
        self.assertLess(move, code.index("'itemid': 'I280'"))

    def test_storage(self):
        h = self.story.split("local m=", 1)[0]
        self.assertIn('countItems("I280",false)+3-a.data.stacknum', h)
        self.assertIn('r.reduceItemID("I280",n);', h)
        self.assertIn("r.storage .. extra;", h)
        self.assertIn("if(n<=0)return false", h)
        for count in range(100):
            excess = max(0, count+3-99)
            self.assertEqual(min(99,count+3), count-excess+3)
            self.assertLessEqual(excess, count)

    def test_closure(self):
        for part in ('p.dataid=="P102"', 'ninth_lift.mot', 'if(q.owner && q.owner!=mainevent)',
                     'q.restore=null', 'rt_misfiled', 'p.setVisible(false)', 'if(::rpgvar["G1679"])continue;'):
            self.assertIn(part, self.story)
        self.assertEqual(self.story.count("done?1.:0."), 2)


def verify(k):
    path = ROOT / "_art/preview/bot" / ("crane_paper_" + k)
    s = (path / "log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(r"BOT (?:jump|detour|NOT reached|STUCK)|AN ERROR|\(auto\)", s)
    shots = re.findall(r"^\[YEAR-CAM\] (\w+) (\d) (\d)", s, re.M)
    tags = ("label780","label1470","sort510","sort910","sort1840")
    assert shots == ([] if k=="reload" else [(tag,"1","1" if k=="lead" else "0") for tag in tags])
    for tag, _, _ in shots:
        assert (path / (path.name+"_"+tag+".png")).is_file()
    states = [line for line in s.splitlines() if line.startswith("[YEAR] ")]
    assert states[-1].endswith(" P1 O220 I3/0" if k=="lead" else " P1 O220 I99/3")
    assert s.count("[RT] MSG : Got Old Paper x3.") == int(k!="reload")
    assert s.count("The lining is folded back. The box is empty.") == 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--verify"]:
        for k in sys.argv[2:] or ("paired", "reload", "lead"):
            verify(k)
    else:
        unittest.main()
