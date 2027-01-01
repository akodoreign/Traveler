"""Verify all eight duels against the authored pages without rebuilding the world."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import iaijutsu_advice as a
from pack_voices import key


PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"


class Advice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        world = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.maps = {mid: world[mid] for mid in ("M200", "M208", "M209", "M235", "M507")}
        cls.extra = {mid: world[mid] for mid in ("M001", "M415", "M201", "M214", "M424")}
        cls.voice = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_only_the_seven_instruction_slots_change(self):
        expected = deepcopy(self.maps)
        def page(mid, number, index=1):
            return expected[mid]["event"][f"#{number}#"]["page"][index]["cmdblock"]
        def scene(mid, number):
            return page(mid, number)[0]["cmdblocks"][0]
        academy = scene("M200", 6)
        yard = scene("M209", 15)[2]["cmdblocks"]
        letter = page("M507", 97, 0)
        self.assertEqual(key(letter[15]["name"], letter[15]["text"]), "1478074988")
        self.assertIn("1478074988", self.voice)
        for command, text in (
            (academy[13], a.SCHOOL), (academy[14], a.PRACTICE),
            (scene("M208", 5)[9], a.YASURUGI),
            (yard[0][12], a.YASURUGI), (yard[1][9], a.YASURUGI),
            (scene("M235", 8)[14], a.MASANORI), (letter[16], a.CHALLENGE),
        ):
            self.assertEqual(command["name"], "")
            self.assertNotIn(key("", text), self.voice)
            command["text"] = text
        projected = deepcopy(self.maps)
        a.stage(projected)
        self.assertEqual(projected, expected)
        a.stage(projected)
        self.assertEqual(projected, expected)

    def test_school_and_rematch(self):
        staged = deepcopy(self.extra)
        a.stage(staged)
        self.assertEqual(staged, self.extra)
        dock = staged["M415"]["event"]["#2#"]["page"][1]["cmdblock"]
        school, = [c for c in a._walk(dock) if c["cmd"]=="cmd_choices" and "Wind Technique" in c["text1"]]
        def bouts(rows):
            return [c["gid"] for c in a._walk(rows) if c["cmd"]=="cmd_battle1" and c.get("gid") in range(177,181)]
        self.assertEqual([bouts(b) for b in school["cmdblocks"]], [[], [177], []])
        actor = staged["M424"]["event"]["#25#"]
        page = actor["page"][-1]
        self.assertEqual(page["reqs"], actor["reqs0"]+[dict(lvar="G1039",op="==",rvar=2)])
        self.assertEqual(actor["reqs0"], [dict(lvar="G293",op="!=",rvar=65),
                                          dict(lvar="G1066",op="==",rvar=True)])
        # Project the earlier shipped one-condition page and a clean page zero.
        for clean in (True, False):
            projected = deepcopy(staged)
            pages = projected["M424"]["event"]["#25#"]["page"]
            if clean:
                pages.pop()
            else:
                pages[-1]["reqs"] = pages[-1]["reqs"][-1:]
            a.extra_bouts(projected)
            self.assertEqual(projected, staged)
        self.assertEqual(bouts(page["cmdblock"]), [180])
        for mid, n, gid in (("M214",9,178),("M201",85,179)):
            self.assertEqual(bouts(staged[mid]["event"][f"#{n}#"]["page"][0]["cmdblock"]), [gid])

    def test_bouts_and_school_are_distinct(self):
        for text in (a.PRACTICE, a.YASURUGI, a.MASANORI):
            self.assertIn("Tap Action to build Focus", text)
            self.assertIn("Red wins cleanly", text)
            self.assertIn("green misses", text)
        self.assertIn("Outside duels", a.SCHOOL)
        self.assertIn("three stacks", a.SCHOOL)
        self.assertIn("One touch", a.PRACTICE)
        self.assertIn("free", a.PRACTICE)
        self.assertIn("ends the game", a.YASURUGI)
        self.assertIn("first blood", a.MASANORI)
        self.assertIn("alone", a.CHALLENGE)
        self.assertIn("short blade", a.CHALLENGE)


if __name__ == "__main__":
    unittest.main()
