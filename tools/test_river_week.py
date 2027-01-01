"""Run --engine for Shizue's normal battle and checkpoint continuation."""
import json
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RiverWeek(unittest.TestCase):
    def test_rebuild_and_repeat(self):
        from unittest.mock import patch
        import checkpoint_objectives
        import gen_maps as g
        import river_charge
        import lion_gate
        from io import StringIO

        project = ROOT / "_tools/rpgcobo-tool/project"
        maps = json.loads((project / "data/map.json").read_bytes())
        expected = maps["M240"]["event"]["#5#"]
        numbers = (project / "plugin/rokugan/RokuganResumeData.sk").read_text(encoding="utf8")
        # Start with the raw chapter and repeat with already-staged commands.
        maps["M240"]["event"]["#5#"] = g.make("M240")[1].ev["#5#"]
        castle = maps["M242"]["event"]
        entrance = {key: castle[key] for key in ("#12#", "#20#")}
        raw = g.make("M242")[1].ev
        castle.update({key: raw[key] for key in entrance})
        # Rebuild the west tower objective without rewriting the live registry.
        def scratch(path, mode="r", **kwargs):
            return StringIO() if "w" in mode else open(path, mode, **kwargs)

        with patch.object(g, "open", scratch, create=True):
            g.objective_pass({"M242": maps["M242"]})
        for _ in range(2):
            with patch.object(g, "write_text_locked") as writer, patch.object(g, "RESUME", []):
                g.resume_pass(maps)
                writer.assert_called_once()
                self.assertEqual(writer.call_args.args[1], numbers)
            checkpoint_objectives.apply(maps)
            river_charge.stage(maps)
            lion_gate.stage(maps)
            for key in entrance:
                self.assertEqual(castle[key], entrance[key])
            self.assertEqual(maps["M240"]["event"]["#5#"], expected)

    def test_after_checkpoint(self):
        path = ROOT / "_tools/rpgcobo-tool/project/data/map.json"
        seq = json.loads(path.read_bytes())["M240"]["event"]["#5#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        start = next(i for i,c in enumerate(seq) if c.get("code")=='::rpgvar["G1398"] = 2;')
        self.assertEqual(seq[start+1]["cmd"], "cmd_choices")
        self.assertEqual(seq[start+2]["code"], '::rpgvar["G1398"] = 0;')
        self.assertEqual(seq[start+3]["text"], "A week later.")
        week = seq[start+4]["code"]
        self.assertIn("clock.total() + 7. * 24.",week)
        self.assertEqual(sum(c.get("code")==week for c in seq),1)
        self.assertEqual(seq[-1]["dest"]["mapid"],"M242")


def engine():
    import playbot
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    for case in ("resume","continue"):
        name = "week224_" + case
        steps = ["untilmap M242 95000","wait 2100",check,"pos","vars G1398 G442 G443","shot "+name+"_done"]
        flags = "G441,G442,G443,G1398=2" if case=="resume" else "G441"
        _,late = playbot._launch(name,"M240",70,10,steps,vars_=flags,lead="P103",lv="70",choice="1",
                                 extra=["clock 22","clockspeed 0"],hidden=True,quiet=True,secs=170)
        log = (ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
        assert not late and "BOT finished" in log and "Exception in thread" not in log
        assert "[RIVER] M242 190.0000 7 22.0000 0" in log
        assert log.count("A week later.")==1
        assert ("victory bonus:" in log)==(case=="continue")
        assert all("BOT var "+v+" = true" in log for v in ("G442","G443"))
        print(case,"reached M242 on day seven at 22:00")
        time.sleep(2)


if __name__=="__main__":
    engine() if "--engine" in sys.argv else unittest.main()
