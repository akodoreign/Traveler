"""Check the midnight and estate recordings. Use --story-ref REV to check another revision's maps."""
import hashlib
import json
import subprocess
import sys
import unittest

from pack_voices import key
from test_gallery import PROJECT, ROOT, commands


VO = PROJECT / "resource/voice_en"
NIGHT = ["323917428", "-1951650719", "224518631"]
ESTATE = ["1163101209", "816609276", "1334675176", "-1685301306"]
PACK = NIGHT + ESTATE
DISPLAY = ["Mieko (???)", "Mieko (???)", "Isawa Mieko"] + ["Mieko (dark)"] * 4
STORY_REF = None


def spoken(items):
    return [key(cmd["name"], cmd["text"]) for cmd in commands(items)
            if cmd.get("cmd") == "cmd_showmsg" and cmd.get("name") in DISPLAY]


class MiekoRestored(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = PROJECT / "data/map.json"
        if STORY_REF:
            ref = STORY_REF + ":" + path.relative_to(ROOT).as_posix()
            raw = subprocess.check_output(["git", "show", ref], cwd=ROOT)
        else:
            raw = path.read_bytes()
        cls.world = json.loads(raw)
        cls.index = json.loads((VO / "index.json").read_bytes())["lines"]

    def scene(self, mid, number, page, start, done):
        entry = self.world[mid]["event"][number]["page"][page]["cmdblock"][0]
        self.assertEqual(entry["cmd"], "cmd_if")
        self.assertCountEqual(entry["reqs"], [{"lvar": start, "op": "==", "rvar": True},
                                             {"lvar": done, "op": "==", "rvar": False}])
        return entry["cmdblocks"][0]

    def test_one_actor(self):
        routes = json.loads((VO / "events.json").read_bytes())
        for table in (json.loads((ROOT / "tools/_speaker_voices.json").read_bytes()),
                      json.loads((ROOT / "tools/voice_recorder/cast.json").read_bytes())["map"]):
            self.assertEqual(table["Mieko"], "isawa_mieko")
            self.assertEqual(table["Isawa Mieko"], table["Mieko"])
            self.assertNotEqual(table["Kansen-Hana"], table["Mieko"])
        expected = [("M286", "#3#", 1)] * 3 + [("M294", "#7#", 0)] * 4
        found = []
        for mid, area in self.world.items():
            for eid, actor in area.get("event", {}).items():
                for i, page in enumerate(actor.get("page", [])):
                    for cmd in commands(page):
                        if cmd.get("cmd") != "cmd_showmsg" or "Mieko" not in (cmd.get("name") or ""):
                            continue
                        k = key(cmd["name"], cmd["text"])
                        if k in PACK:
                            found.append((k, cmd["name"], (mid, eid, i)))
                            page_routes = routes.get(mid, {}).get(eid.strip("#"), {}).get(str(i), {})
                            self.assertNotIn(cmd["name"].split(" (")[0], page_routes)
                            self.assertEqual(cmd.get("emo", "neutral"), "neutral")
        self.assertCountEqual(found, zip(PACK, DISPLAY, expected))

    def test_midnight(self):
        scene = self.scene("M286", "#3#", 1, "G621", "G622")
        choices = next(c for c in scene if c["cmd"] == "cmd_choices")
        self.assertEqual([choices["text0"], choices["text1"]], ["Tell Keiki.", "Say nothing."])
        self.assertEqual(spoken(scene[:scene.index(choices)]), NIGHT)
        for branch in choices["cmdblocks"]:
            self.assertEqual(spoken(branch), [])

    def test_estate(self):
        scene = self.scene("M294", "#7#", 0, "G665", "G669")
        fight = next(c for c in scene if c.get("gid") == 84)
        scroll = next(c for c in scene if c.get("cmd") == "cmd_if")
        self.assertLess(scene.index(fight), scene.index(scroll))
        self.assertEqual(spoken(scene[:scene.index(fight)]), ESTATE[:2])
        self.assertEqual(scroll["reqs"], [{"lvar": "G629", "op": "==", "rvar": True}])
        choice = scroll["cmdblocks"][0][0]
        self.assertEqual((choice["text0"], choice["text1"]), ("Show her the scroll.", "Don't."))
        before = scene[:scene.index(scroll)]
        after = scene[scene.index(scroll)+1:]
        for show, branch in [(True, choice["cmdblocks"][0]), (False, choice["cmdblocks"][1]), (False, [])]:
            expected = ESTATE if show else ESTATE[:2] + ESTATE[3:]
            self.assertEqual(spoken(before + branch + after), expected)
            self.assertEqual(any(c.get("lvar") == "G670" and c["rvar"] is True for c in branch), show)

    def test_packed_bytes(self):
        self.assertEqual({k for k, row in self.index.items() if row[0] == 61}, set(PACK))
        data = (VO / "voice61.pak").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "46295512b2f24f54685379359006eed3648d923d825a79d50f28f63c3faf9c2d")
        offset = 0
        for k in PACK:
            number, pos, size = self.index[k]
            self.assertEqual((number, pos), (61, offset))
            self.assertEqual(data[pos:pos+4], b"OggS")
            offset += size
        self.assertEqual(offset, len(data))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--story-ref"]:
        STORY_REF = sys.argv[2]
        del sys.argv[1:3]
    unittest.main()
