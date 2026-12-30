"""Return as a visitor, then with Rensei in every possible travelling slot."""
import hashlib
import json
from pathlib import Path
import unittest

import gen_maps as g
import sariko_cedar
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
BOARD = "(Bring Rensei to the dojo for a lesson.)"
SEND = "If you see young Kakita Rensei, send him my way, would you? I'll be here, under the cedar."
LATER = "Come back in the rice season. The cedar's best then."
OLD_BOARD = "e2dd617c877d7a018761a71af4bfda158a1aaaa7f5593a90504dee196dd4697b"
OLD_CEDAR = "c990cdc8c2cafb60a61188a47675537249b5cf9ce42c6b4f22449b7f76980421"


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def visit(event, s, slot):
    # G1160 bit 1 means the character is in the reserve, separate from the travelling party.
    members = [None] * 8
    members[0] = "P104"
    if slot is not None:
        members[slot] = "P101"
    s["G1321"] = "P101" in members
    out = []

    def eligible(obj):
        for f in obj or []:
            x, y = s[f["lvar"]], f["rvar"]
            if not {"==": x == y, "<=": x <= y}[f["op"]]:
                return False
        return True

    def run(commands):
        for c in commands:
            t = c["cmd"]
            if t == "cmd_if":
                run(c["cmdblocks"][int(not eligible(c["reqs"]))])
            elif t == "cmd_compute":
                assert c["op"] == "=" and c["rvar"] is True and c["lvar"] in ("G1225", "G1670")
                assert not s[c["lvar"]]
                s[c["lvar"]] = True
            elif t == "cmd_showmsg":
                out.append((c.get("name", ""), c["text"]))
            elif t == "cmd_script":
                assert c == g.script("::rpgstage.searchpush = 0;")
            else:
                raise AssertionError(t)
    if eligible(event.get("reqs0")):
        page = next(p for p in reversed(event["page"]) if eligible(p["reqs"]))
        commands = page["cmdblock"]
        if commands and commands[0] == sariko_cedar.beat("cedar")[0]:
            commands = sariko_cedar.authored(commands)
        run(commands)
    return out


class Returns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        world = json.loads((PROJECT / "data/map.json").read_bytes())
        import first_stance
        cls.board = first_stance.authored(world["M200"]["event"]["#11#"])
        cls.cedar = world["M205"]["event"]["#128#"]
        cls.idx = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_build_and_preserve(self):
        # The Green Ronin village shifts from #16 to #128 during export.
        academy = g.kakita_academy()[1].ev["#11#"]
        cedar, = [v for v in g.green_ronin_village()[1].ev.values() if '"G1670"' in json.dumps(v)]
        for actual, built, before in ((self.board, academy, OLD_BOARD), (self.cedar, cedar, OLD_CEDAR)):
            self.assertEqual(actual["page"], built["page"])
            old = json.loads(json.dumps(actual))
            self.assertEqual(len(old["page"]), 3)
            old["page"].pop()
            if actual is self.cedar:
                opening = old["page"][0]
                opening["cmdblock"] = sariko_cedar.authored(opening["cmdblock"])
            index = 2 if actual is self.board else 7
            self.assertEqual(old["page"][0]["cmdblock"].pop(index), g.script("::rpgstage.searchpush = 0;"))
            if actual is self.cedar:
                lines = old["page"][0]["cmdblock"]
                self.assertEqual((lines[6]["act"], lines[6]["zoom"], lines[6]["text"]),
                                 ("rei_full", True, "I noticed, Sariko-san."))
                # The old automatic gesture was always applied to the field lead.
                lines.insert(6, g.gesture("rei"))
                lines.insert(8, g.gesture("stand"))
            self.assertEqual(digest(old), before)
        self.assertEqual(self.cedar["reqs0"], [g.flag("G321")])
        for name, words in (("", BOARD), ("Sariko", SEND), ("Sariko", LATER)):
            self.assertNotIn(key(name, words), self.idx)

    def test_board(self):
        board = ("", self.board["page"][1]["cmdblock"][0]["text"])
        self.assertEqual(key(*board), "-2101766711")
        for reserve in (0, 2, 254):
            for slot in range(8):
                s = dict(G1225=False, G1235=True, G1160=reserve)
                self.assertEqual(visit(self.board, s, None), [board, ("", BOARD)])
                self.assertFalse(s["G1225"])
                self.assertEqual(s["G1160"], reserve)
                s["G1160"] &= ~2
                self.assertEqual([key(*m) for m in visit(self.board, s, slot)],
                                 ["-2101766711", "206464615", "1042111100"])
                self.assertTrue(s["G1225"])
                self.assertEqual(visit(self.board, s, slot), [board])
                self.assertEqual(visit(self.board, s, None), [board])

    def test_cedar(self):
        words = {1: "a low mound", 2: "a low mound", 3: "there is no grave", 4: "a little mound"}
        for route, place in words.items():
            for reserve in (0, 2, 254):
                for slot in range(8):
                    s = dict(G321=False, G319=route, G1670=False, G1160=reserve, G1235=True)
                    self.assertFalse(visit(self.cedar, s, None))
                    self.assertFalse(visit(self.cedar, s, slot))
                    s["G321"] = True
                    self.assertEqual(visit(self.cedar, s, None), [("Sariko", SEND)])
                    self.assertFalse(s["G1670"])
                    self.assertEqual(s["G1160"], reserve)
                    s["G1160"] &= ~2
                    gift = visit(self.cedar, s, slot)
                    self.assertIn(place, gift[0][1])
                    self.assertEqual(gift[-1], ("Kakita Rensei", "I noticed, Sariko-san."))
                    codes = [key(*m) for m in gift]
                    self.assertTrue(all(k in self.idx for k in codes))
                    self.assertEqual(codes[-6:], ["1759616082", "967509940", "1636014686", "1689028730",
                                                 "-147672328", "1618956729"])
                    self.assertTrue(s["G1670"])
                    self.assertEqual([key(*m) for m in visit(self.cedar, s, slot)], ["-253941120"])
                    self.assertEqual(visit(self.cedar, s, None), [("Sariko", LATER)])
                    self.assertTrue(s["G1670"])
                    self.assertEqual(s["G319"], route)


if __name__ == "__main__":
    unittest.main()
