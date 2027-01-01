"""The three existing common rooms can accept apologies on Rensei's behalf."""
import hashlib
import json
from pathlib import Path
import unittest

import gen_maps as g
from pack_voices import key

ROOT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
SITES = {
    "M202": (16, "pleasant_eaves", "G330", 50, "684811459",
             "You pay for the sake in Rensei's name. By the second jar the village has forgiven him.",
             "00e6491152a97962e53094607f16065f18b896f78b26f1954e672d28945ca339"),
    "M220": (18, "crane_port", "G404", 80, "1868724859",
             "You buy the sailors a round in Rensei's name. Someone raises a cup to him. Someone else starts a speech.",
             "c46d8a2bd4c6e9b8cace1b6ea4e66c1d8ff6e3194381bac483358415f3a4d197"),
    "M228": (10, "kyuden_doji", "G416", 150, "2084238667",
             "You buy the good sake in Rensei's name. The town decides he is a Crane after all.",
             "6b40ad6c1fa068bddb34870ca4cf17859eb32a8e1a01d7d573c571219d049120"),
}


def signature(event):
    raw = json.dumps(event, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def play(block, state, slot, choice):
    occupants = [None] * 8
    occupants[0] = "P104"
    if slot is not None:
        occupants[slot] = "P101"

    def eligible(cmd):
        for rule in cmd.get("reqs") or []:
            actual = state[rule["lvar"]]
            value = rule["rvar"]
            if not {"==": actual == value, "<=": actual <= value, ">=": actual >= value}[rule["op"]]:
                return False
        return True

    def run(commands):
        for cmd in commands:
            act = cmd["cmd"]
            if act == "cmd_showmsg":
                yield cmd["text"]
            elif act == "cmd_script":
                if cmd == g.script("::rpgstage.searchpush = 0;"):
                    state["buffer"] = 0
                else:
                    assert cmd == g.in_party("P101")
                    state["W"] = "P101" in occupants
            elif act == "cmd_compute":
                assert cmd["op"] == "="
                state[cmd["lvar"]] = cmd["rvar"]
            elif act == "cmd_moneyop":
                assert cmd["op"] == 1
                state["MONEY"] -= cmd["amount"]
            elif act == "cmd_choices":
                yield from run(cmd["cmdblocks"][choice])
            elif act == "cmd_if":
                yield from run(cmd["cmdblocks"][int(not eligible(cmd))])
            else:
                raise AssertionError(act)
    selected = next(p for p in reversed(block) if eligible(p))
    output = list(run(selected["cmdblock"]))
    state.pop("W", None)
    return output


class Amends(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((ROOT / "data/map.json").read_bytes())
        import tide_toast, village_sake
        cls.world["M202"]=village_sake.original(cls.world["M202"],"M202")
        cls.world["M220"]=tide_toast.original(cls.world["M220"])
        cls.idx = json.loads((ROOT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_source_and_original_event(self):
        for mid, (number, func, _, _, signed, silent, stamp) in SITES.items():
            with self.subTest(mid=mid):
                eid = f"#{number}#"
                event = self.world[mid]["event"][eid]
                _, source = getattr(g, func)()
                self.assertEqual(source.ev[eid]["page"], event["page"])
                old = json.loads(json.dumps(event))
                menu = old["page"][1]["cmdblock"][1]
                paid = menu["cmdblocks"][0][0]["cmdblocks"][0]
                consume, charge, restore, lookup, conditional = paid
                self.assertEqual(consume, g.script("::rpgstage.searchpush = 0;"))
                self.assertEqual(lookup, g.in_party("P101"))
                self.assertEqual(conditional["reqs"], [g.flag("W")])
                (direct,), (other,) = conditional["cmdblocks"]
                self.assertEqual(key("", direct["text"]), signed)
                self.assertIn(signed, self.idx)
                self.assertEqual(other, g.narrate(silent))
                self.assertNotIn(key("", silent), self.idx)
                paid[:] = [charge, restore, direct]
                self.assertEqual(signature(old), stamp)

    def test_standing_and_spend(self):
        for mid, (number, _, flag, price, signed, silent, _) in SITES.items():
            pages = self.world[mid]["event"][f"#{number}#"]["page"]
            first = pages[0]["cmdblock"][0]["text"]
            for slot in (None, *range(8)):
                for score in (-1, 0, 1, 3):
                    for coins in (price - 1, price, price + 1):
                        for choice in (0, 1):
                            with self.subTest(mid=mid, slot=slot, score=score, coins=coins, choice=choice):
                                state = dict(G330=2, G370=0, G404=2, G416=2, G1680=3, G293=8, G294=3, MONEY=coins)
                                state[flag] = score
                                state["buffer"] = 80
                                wanted = state.copy()
                                heard = play(pages, state, slot, choice)
                                if score > 0:
                                    self.assertEqual(heard, [first])
                                elif choice == 1:
                                    self.assertEqual(len(heard), 1)
                                elif coins < price:
                                    self.assertEqual(heard[-1], "Not enough coin.")
                                else:
                                    self.assertEqual(len(heard), 2)
                                    if slot is None:
                                        self.assertEqual(heard[-1], silent)
                                    else:
                                        self.assertEqual(key("", heard[-1]), signed)
                                    wanted[flag] = 3
                                    wanted["buffer"] = 0
                                    wanted["MONEY"] -= price
                                    self.assertEqual(play(pages, state, slot, 0), [first])
                                self.assertEqual(state, wanted)


if __name__ == "__main__":
    unittest.main()
