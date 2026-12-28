"""Late arrivals at Kyuden Doji. Keep both named greetings for a present Rensei."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "7dfc2959164e6f0752f16391c4acfc472052a19b6fe2252b9b202d41e920519f"
MODEL = {15: "EP550", 17: "EP551"}
BINDINGS = {15: ("167741108", "-764815816"), 17: ("-181120804", "-1179228852")}


def read(event, flags):
    # RPGEvent.selectPage checks pages from last to first and falls back to
    # reqs0 when there is no explicit page condition.
    for i in (1, 0):
        page = event["page"][i]
        reqs = page.get("reqs") or event.get("reqs" + str(i)) or []
        if all(q["op"] == "==" and flags[q["lvar"]] == q["rvar"] for q in reqs):
            return event[page["wvarmap"]["W"]]


class DojiVisitors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = json.loads((PROJECT / "data/map.json").read_bytes())["M228"]["event"]

    def test_town(self):
        original = {}
        raw = g.kyuden_doji()[1].ev
        for i in MODEL:
            k = f"#{i}#"
            a = self.events[k]
            self.assertEqual(dict(raw[k], pos=a["pos"]), a)
            self.assertEqual((a["role"], a["mdlid"]), ("villager", MODEL[i]))
            original[k] = {n: v for n, v in a.items() if n not in ("visitor", "page")}
            self.assertEqual(len(a["page"]), 2)
            for page in a["page"]:
                self.assertEqual(page["trigger"], 2)
                self.assertEqual(page["cmdblock"], [{"cmd": "cmd_macro", "macroid": "X012", "retvar": None}])
        content = json.dumps(original, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(sha256(content.encode()).hexdigest(), ORIGINAL)

    def test_address(self):
        voices = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]
        for i, keys in BINDINGS.items():
            a = self.events[f"#{i}#"]
            self.assertEqual(tuple(key("", a[field]) for field in ("msg", "visitor")), keys)
            self.assertFalse(set(keys) & set(voices))
            for open_, done, reserve, place in product((False, True), (False, True), (0, 2), (-1, 0, 1, 7)):
                flags = dict(G417=open_, G434=done, G1160=reserve, G1321=place >= 0)
                line = None if i == 17 and not open_ else a["msg" if place >= 0 else "visitor"]
                self.assertEqual(read(a, flags), line, (flags, place))


if __name__ == "__main__":
    unittest.main()
