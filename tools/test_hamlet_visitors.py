"""Check who the residents of Pleasant Eaves are addressing on a late visit."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

import gen_maps as g
from pack_voices import key
import people_quests

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
SITES = {"M202": (156, 157, 158), "M201": (85,), "M203": (87,), "M204": (128,)}
ORIGINAL = "e204446a0056e834c4e26444f7b4015ceb51f5cb63c50b424a0d035947942538"


def offers(maps):
    return {mid: {"event": {f"#{n}#": deepcopy(maps[mid]["event"][f"#{n}#"]) for n in ids}}
            for mid, ids in SITES.items()}


class Eaves(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.lines = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def check_voice(self, block, i, recorded, new):
        self.assertEqual(block[i]["reqs"], [g.flag("G1321")])
        (active,), (visit,) = block[i]["cmdblocks"]
        self.assertEqual(active["name"], visit["name"])
        self.assertEqual({**active, "text": visit["text"]}, visit)
        self.assertRegex(active["text"], "Kakita|Rensei")
        self.assertNotRegex(visit["text"], "Kakita|Rensei")
        self.assertEqual(key(active["name"], active["text"]), recorded)
        self.assertEqual(key(visit["name"], visit["text"]), new)
        self.assertIn(recorded, self.lines)
        self.assertNotIn(new, self.lines)
        block[i] = active

    def test_commands_except_for_address_gesture_and_input(self):
        source = offers(self.maps)
        home = source["M202"]["event"]
        for slot in ("#156#", "#157#", "#158#"):
            yes, no = home[slot]["page"][1]["cmdblock"][-1]["cmdblocks"]
            self.assertEqual(no, [])
            self.assertEqual(yes.pop(), g.script("::rpgstage.searchpush = 0;"))
            self.assertEqual(yes[-1]["cmd"], "cmd_showmsg")
        for slot in ("#157#", "#158#"):
            claim = home[slot]["page"][3]["cmdblock"]
            self.assertEqual(claim.pop(), g.script("::rpgstage.searchpush = 0;"))
            self.assertEqual(claim[-1]["cmd"], "cmd_showmsg")
        for event, page, i, recorded, new in (
            (156, 0, 0, "-1271137528", "-616873853"),
            (156, 1, 2, "423940582", "507763103"),
            (157, 0, 0, "1860530245", "529793217"),
            (158, 1, 2, "1472262168", "-1572541035"),
        ):
            self.check_voice(home[f"#{event}#"]["page"][page]["cmdblock"], i, recorded, new)
        for mid, n, recorded, new in (
            ("M201", 85, "679344228", "-296741884"),
            ("M203", 87, "-1089033972", "620256321"),
            ("M204", 128, "1994131815", "731986501"),
        ):
            result = source[mid]["event"][f"#{n}#"]["page"][0]["cmdblock"][2]
            self.assertEqual(result["reqs"], [{"lvar": "RESULT", "op": "==", "rvar": 1}])
            self.check_voice(result["cmdblocks"][0], 0, recorded, new)
        response = home["#156#"]["page"][3]["cmdblock"]
        self.assertEqual(response.pop(0), g.script('W = ("widowPat" in ::Rokugan) && ::Rokugan.widowPat();'))
        self.assertEqual(response.pop(0), g.if_([g.flag("W")], [{"cmd": "cmd_wait", "time": 1840}]))
        self.assertEqual(key(response[0]["name"], response[0]["text"]), "1545523886")
        self.assertIn("1545523886", self.lines)
        exact = json.dumps(source, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(exact.encode()).hexdigest(), ORIGINAL)

    def test_player_choice_then_victory_then_one_claim(self):
        for i, (mid, eid, pay, limit) in enumerate((
            ("M203", 87, 300, 12), ("M201", 85, 500, 15), ("M204", 128, 800, 18)
        )):
            take, win, done = [f"G{2529 + 3*i + j}" for j in range(3)]
            giver = self.maps["M202"]["event"][f"#{156+i}#"]["page"]
            self.assertIn(g.flag(f"G{2528 + 3*i}" if i else "G321"), giver[1]["reqs"])
            choice = giver[1]["cmdblock"][-1]
            self.assertEqual((choice["text0"], choice["text1"]), ('"I\'ll go."', '"Not yet."'))
            yes, no = choice["cmdblocks"]
            self.assertEqual(no, [])
            self.assertEqual(yes[0], g.setf(take))
            self.assertEqual((yes[1]["lvar"], yes[1]["rvar"]), ("G1244", 0))
            hunt = self.maps[mid]["event"][f"#{eid}#"]
            self.assertEqual(hunt["reqs0"], [g.flag(take), g.flag(win, False)])
            result = hunt["page"][0]["cmdblock"]
            self.assertEqual(result[1]["gid"], 6+i)
            self.assertEqual(result[2]["cmdblocks"][0][1], g.setf(win))
            self.assertEqual(giver[3]["reqs"], [g.flag(win), g.flag(done, False)])
            claim = giver[3]["cmdblock"][2 if i == 0 else 0:]
            self.assertEqual(claim[1], g.setf(done))
            self.assertEqual((claim[2]["itemid"], claim[2]["num"]), ("N000", pay))
            self.assertEqual((claim[4]["itemid"], claim[4]["num"]), ("I001", 2))
            self.assertEqual(claim[6], g.script(f"::Rokugan.peopleExp( {limit});"))
            self.assertEqual(giver[4]["reqs"], [g.flag(done)])

    def test_local_caption_fallback(self):
        script = (PROJECT / "plugin/rokugan/RokuganPeople.sk").read_bytes().decode("utf8")
        wrapper = script.split("::RPGStageEventRunner.showMessage <- function(cmd){")[1].split("\n};", 1)[0]
        original = self.maps["M202"]["event"]["#156#"]["page"][3]["cmdblock"][2]
        self.assertIn(original["text"], wrapper)
        self.assertIn('this.stage.mapid == "M202"', wrapper)
        self.assertIn("this.stage.getEvent(156) == this", wrapper)
        self.assertIn("this.pagelist.indexOf(this.page) == 3", wrapper)
        self.assertIn('local pat = this.stage["rtWidowPat"]', wrapper)
        self.assertIn('if(pat || !::rpgvar["G1321"])', wrapper)
        self.assertIn("cmd = clone cmd", wrapper)
        self.assertIn('pat ? "" : "(she pats your sleeve) "', wrapper)

    def test_regenerate_twice_after_kiku(self):
        work = deepcopy(self.maps)
        for _ in range(2):
            people_quests.apply(work, g)
            self.assertEqual(offers(work), offers(self.maps))
            self.assertEqual(work["M202"]["event"].keys(), self.maps["M202"]["event"].keys())


if __name__ == "__main__":
    unittest.main()
