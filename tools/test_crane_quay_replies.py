"""The White Squid commission and the people on the quay after it ends."""
import copy
import hashlib
from itertools import product
import json
from pathlib import Path
import unittest

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
PROOF = {2: 'e6fd009629f4693c453990abeebafb815e66f5bd710452541156a6e818bf1f88', 8: '600594987d46b8baa5fa559c537373c3b2ca50f8ff354a337e8867bc4f03ca5c', 9: 'baeff0521a936b499e528876e012178ca977a3e9ec039d0575be9e31e9792043'}
OUTSIDE = "Lady Sanae's quarters. Please wait outside."
HUNT = {
    (2, 0): "-686789068", (2, 2): "12648688",
    (8, 1): "-237541156", (8, 2): "709835413",
}
LATER = {
    (2, 2): "You brought Katsuo back alive, Kakita-sama. No need for the wrapping, then.",
    (8, 1): "Loot first, compliments after. You run a fine ship, Kakita-sama.",
    (8, 2): "You brought Katsuo back alive? I'd have charged him for the passage.",
}
GUEST = {
    (2, 0): OUTSIDE, (2, 2): OUTSIDE,
    (8, 1): "Captain Kakita took my offer. A man who knows a bargain.",
    (8, 2): "Kakita turned me down. Saved me a ship, at least.",
}
PORTER = "Mind your back. These crates don't care about rank."


def digest(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def allowed(reqs, state):
    return all(x["op"] == "==" and state[x["lvar"]] == x["rvar"] for x in reqs or [])


def reply(block, state):
    if block[-1]["cmd"] == "cmd_script":
        assert block[-1] == g.script("::rpgstage.searchpush = 0;")
        block = block[:-1]
    message, = block
    if message["cmd"] == "cmd_if":
        part = 0 if allowed(message["reqs"], state) else 1
        return reply(message["cmdblocks"][part], state)
    assert message["cmd"] == "cmd_showmsg"
    return message


class PortReplies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = json.loads((PROJECT / "data/map.json").read_bytes())["M220"]["event"]
        cls.voice = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]
        # The pending messenger page has its own full branch test.
        import port_dispatch
        import white_squid_port
        for number in (2,8):
            cls.port[f"#{number}#"] = white_squid_port.original(cls.port,number)
        assert cls.port["#2#"]["page"][-1]["reqs"] == port_dispatch.HERE
        cls.port["#2#"]["page"].pop()
        assert cls.port["#2#"]["page"][1]["reqs"].pop() == port_dispatch.flag("G401",False)

    def test_original_commands_and_voices(self):
        # Restore the offer, the four repeats and the porter's text, then
        # check the entire events including the commission and the bargain.
        generated = g.crane_port()[1].ev
        dock = {i: copy.deepcopy(self.port[f"#{i}#"]) for i in PROOF}
        # The same button must not advance from the offer into either repeat.
        opening = dock[8]["page"][0]["cmdblock"]
        self.assertEqual(opening[3]["cmd"], "cmd_choices")
        self.assertEqual(opening[5:7], [g.setf("G388"), g.setf("G389")])
        release = g.script("::rpgstage.searchpush = 0;")
        self.assertEqual(generated["#8#"]["page"][0]["cmdblock"][4], release)
        self.assertEqual(opening.pop(4), release)
        for (i, p), signed in HUNT.items():
            page = dock[i]["page"][p]
            self.assertEqual(page, generated[f"#{i}#"]["page"][p])
            self.assertEqual(page["cmdblock"][-1], g.script("::rpgstage.searchpush = 0;"))
            line = reply(page["cmdblock"], dict(G1321=True, G400=False, G401=False, G402=False))
            self.assertEqual(key(line["name"], line["text"]), signed)
            self.assertIn(signed, self.voice)
            page["cmdblock"] = [line]
        self.assertEqual(dock[9]["msg"], PORTER)
        self.assertEqual(generated["#9#"]["msg"], PORTER)
        self.assertNotIn(key("", PORTER), self.voice)
        dock[9]["msg"] = "Mind your back, Kakita-sama. These crates don't care about rank."
        for i in PROOF:
            self.assertEqual(digest(dock[i]), PROOF[i])

    def test_standing_visitor_and_living_prisoner(self):
        # G1321 is the current party flag. G1160's reserve bit alone does
        # not let the servant address Rensei off the quay.
        flags = ("G362", "G385", "G387", "G388", "G396", "G397", "G398", "G400", "G401", "G402", "G415")
        for arrangement in ("away", "reserve", *range(8)):
            party = ["P104"] + [None] * 7
            if isinstance(arrangement, int):
                party[arrangement] = "P101"
            for values in product((False, True), repeat=len(flags)):
                s = dict(zip(flags, values), G1321="P101" in party, G1160=2 if arrangement == "reserve" else 0)
                for i in (2, 8):
                    e = self.port[f"#{i}#"]
                    if not allowed(e["reqs0"], s):
                        self.assertTrue(i == 8 and not s["G385"])
                        continue
                    page, data = next((p, e["page"][p]) for p in reversed(range(len(e["page"])))
                                      if allowed(e["page"][p]["reqs"], s))
                    addr = (i, page)
                    if addr not in HUNT:
                        self.assertTrue(addr == (2, 1) and s["G362"] and not s["G385"]
                                        or addr == (8, 0) and not s["G388"])
                        continue
                    line = reply(data["cmdblock"], s)
                    self.assertEqual(line["name"], "Doji servant" if i == 2 else "Yasuki Tessai")
                    k = key(line["name"], line["text"])
                    if s["G1321"] and (addr == (2, 0) or not any(s[q] for q in ("G400", "G401", "G402"))):
                        self.assertEqual(k, HUNT[addr])
                    else:
                        delivered = s["G1321"] and s["G401"] and s["G402"]
                        self.assertEqual(line["text"], (LATER if delivered else GUEST)[addr])
                        self.assertNotIn(k, self.voice)


if __name__ == "__main__":
    unittest.main()
