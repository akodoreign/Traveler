"""Ensure the visible gate, playable entrance and navigation agree."""
import json
from pathlib import Path
import unittest


PROJ = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
APPROACH = ("M585", "M607", "M618")
CHECKED = {
    "M211": [11], "M213": [2], "M242": [3, 4], "M282": [94], "M288": [3],
    "M351": [2, 3, 4], "M362": [2], "M369": [2], "M375": [2], "M380": [2],
    "M387": [1], **{mid: [5] for mid in APPROACH}
}


class DoorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJ/"data/map.json").read_bytes())
        env = PROJ/"resource/native_environment"
        cls.index = json.loads((env/"index.json").read_bytes())
        for override in (env/"rows").glob("*.json"):
            cls.index[override.stem] = json.loads(override.read_bytes())
        cls.routes = (PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf-8")

    def test_registered_portals(self):
        for mid, row in self.index.items():
            for door in row.get("doors", []):
                n = door["event"]
                if n is None:
                    continue
                with self.subTest(mid=mid, event=n):
                    e = self.maps[mid]["event"][f"#{n}#"]
                    if e["role"] != "portal":  # scripted siege and duel entrances
                        continue
                    self.assertAlmostEqual(door["x"]+.5, e["pos"][0]*.5)
                    self.assertEqual(e["pos"][3], 0)
                    if "dest" in door:
                        self.assertEqual(door["dest"], e["dest"]["mapid"])

    def test_active_leaves(self):
        for mid, keys in CHECKED.items():
            for n in keys:
                with self.subTest(mid=mid, event=n):
                    door, = [r for r in self.index[mid]["doors"] if r["event"] == n]
                    e = self.maps[mid]["event"][f"#{n}#"]
                    self.assertEqual(door["dest"], e["dest"]["mapid"])
                    self.assertGreater(door["swing"], 0)
                    dest = self.maps[door["dest"]]["event"]
                    self.assertIn(f"#{e['dest']['evid']}#", dest)
                    self.assertTrue(any(a.get("role") == "portal" and
                                        a["dest"].get("mapid") == mid for a in dest.values()))
                    gate = {"M211": "G347", "M242": "G444"}.get(mid)
                    if gate:
                        self.assertIn({"lvar":gate, "op":"==", "rvar":True}, e["reqs0"])

    def test_marker_centres(self):
        for mid, n in (("M242", 3), ("M242", 4), ("M282", 94)):
            route, = [line for line in self.routes.splitlines() if line.strip().startswith(mid+" = [[")]
            e = self.maps[mid]["event"][f"#{n}#"]
            x, _, z, _ = e["pos"]
            self.assertIn(f'["{e["dest"]["mapid"]}", {x*.5}, {z*.5}, 1.4, 0.8]', route)


if __name__ == "__main__":
    unittest.main()
