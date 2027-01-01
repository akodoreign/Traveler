"""Six Crane shrines and their existing port counterpart."""
import hashlib
import json
from pathlib import Path
import unittest

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
SITES = {
    "M202": (21, "pleasant_eaves", "You kneel on the mud-stained step. For a moment all is still.", "361917364", "-687898867",
             "f779777469ae71403eaecb5ace6981aa70c21d6afb240eaaecf3f42c2d7722f6"),
    "M205": (15, "green_ronin_village", "You kneel. Somewhere a child is laughing at a chicken.", "1924525320", "1608199214",
             "f33804114816bcc91a1e7aa39728837a30128313ff67c7473b2529dc1d9d2457"),
    "M210": (17, "garden_port", "You kneel and listen to the tide come in and go out.", "-1836501092", "-316077988",
             "da536a1b3012ce1791bcc2fc141be6815daefa869815168fcba9f6a727b5b2bd"),
    "M213": (9, "yasuki_yashiki", "You kneel. The Kuni chant softly behind the screens.", "-1831255251", "-1632365638",
             "d498bff5e66a75bdd4b342c139d5925556a869daa07d95a74fb7247f83ff2023"),
    "M223": (5, "temples_of_sun", "You kneel in the sunlight and feel the salt dry on your skin.", "-1533409710", "1739502183",
             "aa29b414c489efe58cae0a5a70d5d39562675372e69420e88cd3b5241f7aff4e"),
    "M228": (23, "kyuden_doji", "You kneel before the polished bronze mirror.", "387303280", "1877808316",
             "65481dd32be35e304bd8ceaeb58f09dd9893c8c1d677cfd6c8a52abbb28bd3b4"),
}


def sig(event):
    data = json.dumps(event, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf8")).hexdigest()


class Prayers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT / "data/map.json").read_bytes())
        import sun_altar
        cls.maps["M223"] = sun_altar.original(cls.maps["M223"], "M223")
        cls.idx = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_all_rites(self):
        for mid, (n, _, text, spoken, quiet, original) in SITES.items():
            with self.subTest(mid=mid):
                entry = self.maps[mid]["event"]["#%d#" % n]
                _, menu, *tail = entry["page"][0]["cmdblock"]
                self.assertEqual(tail, [g.script("::rpgstage.searchpush = 0;")] if mid == "M205" else [])
                pray, meditate, leave = menu["cmdblocks"]
                restore, present, reflection = meditate
                self.assertEqual(restore, dict(cmd="cmd_hpmp", charaid="P000", cmdtgt=11, hp1=True,
                                               op=1, pid="MP", val=100))
                self.assertEqual(present, g.in_party("P101"))
                self.assertEqual(reflection["reqs"], [g.flag("W")])
                a, b = reflection["cmdblocks"]
                self.assertEqual(len(a), 1)
                self.assertEqual(key("", a[0]["text"]), spoken)
                self.assertIn(spoken, self.idx)
                self.assertEqual(b, [g.narrate(text + " (MP restored.)")])
                self.assertEqual(key("", b[0]["text"]), quiet)
                self.assertNotIn("Rensei", b[0]["text"])
                self.assertEqual(leave, [])
                self.assertEqual(pray[0], g.script("W = ::Rokugan.cleanseTaint();"))
                legacy = json.loads(json.dumps(entry))
                del legacy["page"][0]["cmdblock"][2:]
                legacy["page"][0]["cmdblock"][1]["cmdblocks"][1] = [restore, a[0]]
                self.assertEqual(sig(legacy), original)

    def test_builders(self):
        import apply_dialog_fixes as fixes

        for mid, (n, make, *_) in SITES.items():
            with self.subTest(mid=mid):
                _, ev = getattr(g, make)()
                exported = self.maps[mid]["event"][f"#{n}#"]
                actual = ev.ev[f"#{n}#"]
                # The shipped prayer wording is applied after map generation.
                menu = actual["page"][0]["cmdblock"][1]
                menu["text0"] = dict(fixes.CHOICE_SUBS).get(menu["text0"], menu["text0"])
                water = menu["cmdblocks"][0][1]["cmdblocks"][0][0]
                for action, where, old, new, *_ in fixes.STAGED_FIXES:
                    if action == "sub" and not where and old == water["text"]:
                        water["text"] = new
                self.assertEqual(actual["page"][0]["cmdblock"], exported["page"][0]["cmdblock"])


if __name__ == "__main__":
    unittest.main()
