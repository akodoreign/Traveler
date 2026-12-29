"""Check Mieko's cliff choices, reunification, dawn, jetty and doorstep offline."""
import hashlib
import json
from itertools import product
import unittest

from pack_voices import key
from test_gallery import PROJECT, ROOT, commands

VO = PROJECT / "resource/voice_en"
ACTOR = "isawa_mieko"
DARK = "Mieko (dark)"
WHOLE = "Isawa Mieko"
LABELS = {WHOLE, "Mieko", "Gentle Mieko", "Dark Mieko", "Child-Mieko"}

DAWN = ["-1167086985", "-1357926143", "1664378466", "1395232044"]
CLIFF = ["-743696875", "-1540045825", "19152149"]
FINISH, GIVE, WHO, YET, STONE = "-249167030", "-1561972511", "28797201", "1237144708", "176985548"
JETTY = ["-256048090", "1602895380", "1538726925"]
DOOR = "1786745747"
PACK = DAWN + CLIFF + [FINISH, GIVE, WHO, YET, STONE] + JETTY + [DOOR]


def lines(obj):
    return [(key(c["name"], c["text"]), c) for c in commands(obj)
            if c.get("cmd") == "cmd_showmsg" and (c.get("name") or "").split(" (")[0] in LABELS]


class MiekoVoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.index = json.loads((VO / "index.json").read_bytes())["lines"]

    def test_shared_identity(self):
        for table in (json.loads((ROOT / "tools/_speaker_voices.json").read_bytes()),
                      json.loads((ROOT / "tools/voice_recorder/cast.json").read_bytes())["map"]):
            self.assertEqual({name for name, role in table.items() if role == ACTOR}, LABELS)
            self.assertNotEqual(table["Kansen-Hana"], ACTOR)
        for label in (DARK, "Mieko (???)"):
            self.assertEqual(key(label, "Hello, little Void."), key("Mieko", "Hello, little Void."))
        self.assertEqual(key(DARK, "And who would give anything for me?"), GIVE)

    def test_playback_locations(self):
        locations = {
            ("M302", "#3#", 1): CLIFF,
            ("M302", "#4#", 1): [FINISH, GIVE, GIVE, WHO, YET, STONE],
            ("M297", "#17#", 1): DAWN,
            ("M297", "#137#", 0): JETTY,
            ("M297", "#140#", 0): [DOOR],
        }
        routes = json.loads((VO / "events.json").read_bytes())
        moods = dict(zip(JETTY, ("sad", "determined", "determined")))
        found = {}
        for mid, area in self.world.items():
            for eid, event in area.get("event", {}).items():
                for i, page in enumerate(event.get("page", [])):
                    for k, cmd in lines(page):
                        if k not in PACK:
                            continue
                        found.setdefault((mid, eid, i), []).append(k)
                        self.assertEqual(cmd["name"], DARK if k in CLIFF + [FINISH, GIVE] else WHOLE)
                        actors = routes.get(mid, {}).get(eid.strip("#"), {}).get(str(i), {})
                        self.assertNotIn(cmd["name"].split(" (")[0], actors)
                        self.assertEqual(cmd.get("emo", "neutral"), moods.get(k, "neutral"))
                        self.assertEqual(cmd.get("act"), "rei" if k in (DAWN[0], JETTY[2]) else None)
        self.assertEqual(found, locations)

    def test_scene_gates(self):
        conditions = {
            ("M302", "#3#"): {"G694": True, "G704": False, "G695": False, "G696": False},
            ("M302", "#4#"): {"G695": True, "G705": False, "G696": False},
            ("M297", "#17#"): {"G696": True, "G701": False, "G1857": 0, "G1859": True},
            ("M297", "#137#"): {"G701": True, "G1731": False, "G1920": False},
            ("M297", "#140#"): {"G701": True, "G1731": False, "G1920": True, "G1925": False},
        }
        for (mid, eid), expected in conditions.items():
            event = self.world[mid]["event"][eid]
            talk = eid in ("#137#", "#140#")
            page = event["page"][0 if talk else 1]
            self.assertEqual(page["trigger"], 2)
            self.assertCountEqual(page["reqs"], [{"lvar": var, "op": "==", "rvar": state}
                                                 for var, state in expected.items()])
            if mid=="M302":
                self.assertEqual(event["reqs0"], page["reqs"])
            if talk:
                self.assertEqual(event["mdlid"], "EP582")
                self.assertEqual(event["reqs0"], page["reqs"])
            else:
                self.assertEqual(page["cmdblock"][0]["reqs"], page["reqs"])

    def test_both_choices(self):
        page = self.world["M302"]["event"]["#4#"]["page"][1]
        scene = page["cmdblock"][0]["cmdblocks"][0]
        for gesture, reply in product((0, 1), repeat=2):
            with self.subTest(gesture=gesture, reply=reply):
                choices = iter((gesture, reply))
                path = []
                for c in scene:
                    if c["cmd"] == "cmd_choices":
                        path.extend(c["cmdblocks"][next(choices)])
                    else:
                        path.append(c)
                self.assertEqual([k for k, _ in lines(path)], [FINISH, GIVE, WHO, (YET, STONE)[reply]])
                writes = {c["lvar"]: c["rvar"] for c in path if c["cmd"] == "cmd_compute"}
                self.assertEqual(writes["G697"], reply + 1)
                self.assertIs(writes["G696"], True)
                self.assertEqual(path[-1]["dest"]["mapid"], "M297")

    def test_pack(self):
        self.assertEqual({k for k, v in self.index.items() if v[0] == 60}, set(PACK))
        data = (VO / "voice60.pak").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "595634bf7aab29a74f9d8de61868986f0719c84a2b725893a0c351356d47226d")
        pos = 0
        for k in PACK:
            bank, offset, size = self.index[k]
            self.assertEqual((bank, offset), (60, pos))
            self.assertEqual(data[offset:offset+4], b"OggS")
            pos += size
        self.assertEqual(pos, len(data))


if __name__ == "__main__":
    unittest.main()
