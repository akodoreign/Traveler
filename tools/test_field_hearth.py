"""A campsite has exactly one light and each generated mesh should reproduce verbatim."""
import json
import unittest

from field_hearth import ENV, files


class FireTests(unittest.TestCase):
    def test_models(self):
        expected = dict(files())
        self.assertEqual(len(expected), 8)
        for name, data in expected.items():
            self.assertEqual(data, (ENV/name).read_bytes(), name)
        for name in ("field_embers", "field_flame", "field_kindling"):
            self.assertEqual(expected[name+".pm"].count(b"0xff560000"), 1)
        self.assertNotIn(b"0xff560000", expected["field_fire_ring.pm"])

    def test_actors(self):
        maps = json.loads((ENV.parents[1]/"data/map.json").read_bytes())
        checked = []
        for mid, row in maps.items():
            events = row.get("event", {})
            for key, event in events.items():
                if event.get("mdlid") != "EP355":
                    continue
                self.assertEqual(event.get("role"), "villager")
                self.assertFalse(event.get("mdl"))
                self.assertEqual(event["moveaction"], "stop")
                light = events[f"#{int(key.strip('#'))+1}#"]
                self.assertEqual(light["role"], "light")
                self.assertEqual(light["pos"][0:3:2], event["pos"][0:3:2])
                self.assertEqual(light["pos"][1], event["pos"][1]+1)
                checked.append(mid)
        self.assertGreaterEqual(len(checked), 12)
        self.assertEqual(checked.count("M421"), 1)
        self.assertEqual(checked.count("M451"), 1)


if __name__ == "__main__":
    unittest.main()
