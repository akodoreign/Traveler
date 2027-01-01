"""Check all road endings. Run --engine [M151 M509 ...] to decline and then return."""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
ROADS = ("M151", "M509", "M529", "M273", "M297", "M379", "M413", "M438")


def gates():
    maps = json.loads((PROJECT / "data/map.json").read_bytes())
    for i, mid in enumerate(ROADS):
        (key, e), = [(key, e) for key, e in maps[mid]["event"].items()
                     if "Eight roads meet" in str(e) and "G1398" in str(e)]
        yield i, mid, int(key.strip("#")), e


class RoadEnd(unittest.TestCase):
    def test_searchable_finales(self):
        code = (PROJECT / "plugin/rokugan/RokuganSceneProps.sk").read_text(encoding="utf8")
        table = code.split("local roadEnds = {")[1].split("};")[0]
        installed = {mid: (int(n), gate) for mid, n, gate in
                     re.findall(r'(M\d+) = \[(\d+), "(G\d+)"\]', table)}
        self.assertEqual(set(installed), set(ROADS))
        for i, mid, n, e in gates():
            gate, = e["reqs0"]
            self.assertEqual(installed[mid], (n, gate["lvar"]))
            self.assertEqual((gate["op"], gate["rvar"]), ("==", True))
            page, = e["page"]
            self.assertEqual(page["trigger"], 1)
            line = page["cmdblock"][0]["text"]
            self.assertIn("letter on the table" if mid in ("M509", "M529") else "road-marker", line)
            self.assertEqual(page["cmdblock"][2]["lvar"], f"G{1234+i}")
            # The Lion camp clears the original Check on declining.
            clear = {"cmd": "cmd_script", "code": "::rpgstage.searchpush = 0;", "desc": "SCRIPT"}
            self.assertEqual(page["cmdblock"][-1]["cmdblocks"][2], [clear] if mid == "M273" else [])
        packed = json.loads((PROJECT / "rtpacks/active.json").read_bytes())["entries"]
        for model in ("hoshi_tea_table", "willow_papers", "scorp2_m_ojatara_stone_waypost"):
            path = PROJECT / "resource/native_environment" / model
            for suffix in (".pm", ".mdl"):
                asset = path.with_suffix(suffix)
                self.assertTrue(asset.is_file() or asset.relative_to(PROJECT).as_posix() in packed, model)


def engine(only):
    import playbot
    for i, mid, n, e in gates():
        if only and mid not in only:
            continue
        name = "road_end_" + mid
        x, _, z, _ = e["pos"]
        gate = e["reqs0"][0]["lvar"]
        flag = f"G{1234+i}"
        # Walk away from the optional traveler menu, then return to the
        # same object. Always choose a traveler whose road is still open.
        pick, dest = (1, "M200") if i == 0 else (0, "M100")
        # Natsuko enters M100, fights the ambush, then reaches M110
        # before field controls return. Check both the entry and the landing.
        landing = "M110" if dest == "M100" else dest
        steps = ["wait 2610", "shot " + name + "_object", f"talkto {x} {z}",
                 f"until {flag} 8000", "wait 1600", "shot " + name + "_stay",
                 f"goto {x} {z-3} 4600", "wait 590", f"talkto {x} {z}",
                 f"untilmap {landing} 46000", "wait 1350", f"vars {flag} G1398", "pos"]
        _, late = playbot._launch(name, mid, x, z-(3 if mid == 'M379' else 2), steps,
                                  vars_=gate, lead=f"P{100+i}",
                                  choice=f"2,1,{pick}", lv="55", extra=["clock 14"],
                                  quiet=True, hidden=True, secs=95)
        log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
        print(mid, n, dest, log.count("Eight roads meet"), flush=True)
        assert not late and "BOT finished" in log
        assert not any(s in log for s in ("Exception in thread", "NOT set", "NOT reached", "STUCK", " threw "))
        assert log.count("Eight roads meet") == 2 and log.count("CHOICE 2: Not yet.") == 1
        assert "BOT MAP " + dest in log and "BOT MAP " + landing in log
        assert "BOT var " + flag + " = true" in log
        assert "BOT var G1398 = 0" in log


if __name__ == "__main__":
    if sys.argv[1:2] == ["--engine"]:
        engine(sys.argv[2:])
    else:
        unittest.main()
