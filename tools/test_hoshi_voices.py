"""Speaker identity and quest directions in Hoshi-no-Ichi."""
import json
from pathlib import Path
import unittest

from pack_voices import key
from test_old_ito_voice import spoken

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "_tools/rpgcobo-tool/project"
TOOLS = ROOT / "tools"
VO = P / "resource/voice_en"


class HoshiVoices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = json.loads((P / "data/map.json").read_bytes())["M103"]["event"]

    def test_cast_and_clips(self):
        cues = {"Hida Taneo": ("#10#", "hida_taneo", 1), "Crab bushi": ("#23#", "hida_taneo", 6),
                "Hida yojimbo": ("#101#", "hida_yojimbo", 9),
                "Cart Driver": ("#14#", "hoshi_cart_driver", 2), "Merchant": ("#14#", "hoshi_merchant", 2)}
        assignments = json.loads((TOOLS / "_speaker_voices.json").read_bytes())
        emotions = json.loads((TOOLS / "bust_emotions.json").read_bytes())
        table = json.loads((VO / "index.json").read_bytes())["lines"]
        seen = set()
        for name, (event, role, n) in cues.items():
            self.assertEqual(assignments[name], role)
            self.assertEqual({actor for actor, voice in assignments.items() if voice == role},
                             {actor for actor, (_, voice, _) in cues.items() if voice == role})
            lines = [c for c in spoken(self.events[event]) if c["name"] == name]
            self.assertEqual(len(lines), n)
            for c in lines:
                self.assertEqual(c["emo"], emotions[name + "\t" + c["text"]])
                k = key(name, c["text"])
                seen.add(k)
                pack, start, size = table[k]
                with (VO / f"voice{pack:02}.pak").open("rb") as f:
                    f.seek(start)
                    data = f.read(size)
                self.assertTrue(data.startswith(b"OggS") and len(data) == size)
        self.assertEqual(len(seen), 19)  # the two payouts share a return greeting

    def test_linked_hunts(self):
        import gen_maps as gm
        guard = "Hida yojimbo"
        chain = [q for q in gm.SIDE_QUESTS if q[7] == guard]
        self.assertEqual([q[0] for q in chain], ["sq_salt", "sq_nest"])
        actual = [c["text"] for c in spoken(self.events["#101#"]) if c["name"] == guard]
        self.assertEqual(len(actual), 9)
        for offset, q in zip((1, 5), chain):
            self.assertEqual(actual[offset:offset + 3], [q[11], gm.SQ_SPOKEN_REMINDERS.get(q[0], q[13]), q[14]])
        self.assertEqual(actual[4], actual[8])
        self.assertEqual(chain[1][13], "The Coast Road again: the tide-crab nest.")
        self.assertIn("west", actual[6].lower())
        self.assertNotEqual(chain[1][13], actual[6])


if __name__ == "__main__":
    unittest.main()
