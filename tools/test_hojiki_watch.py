"""The original barracks Check moves with its speaker for one interval."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest

import borrowed_body
import hiruto_stones
from hojiki_watch import CELL,LINE,home,original,stage

ROOT=Path(__file__).resolve().parents[1]
MAP=ROOT/"_tools/rpgcobo-tool/project/data/map.json"


def allows(req,flags):
    if req==home():
        assert req["lvar"]=="\treturn ::rpgvar.G468 && ::rpgvar.G469 && !::rpgvar.G487 && !::rpgvar.G486 && !::rpgvar.G1668;"
        return not (flags["G468"] and flags["G469"] and not any(flags[k] for k in ("G487","G486","G1668")))
    assert req["op"]=="=="
    return flags[req["lvar"]]==req["rvar"]


def select(e,flags):
    for i,p in reversed(list(enumerate(e["page"]))):
        reqs=p.get("reqs") or e.get("reqs"+str(i)) or []
        if all(allows(r,flags) for r in reqs):return i


class GuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps=json.loads(MAP.read_bytes())
        cls.before={k:original(maps[k],k) for k in ("M245","M246")}
        cls.rooms=deepcopy(cls.before)
        stage(cls.rooms)
        court=hiruto_stones.original(maps["M248"],"M248")
        court=borrowed_body.original(court,"M248")
        cls.hall=court["event"]["#4#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]

    def test_stage_twice_and_reverse(self):
        rooms=deepcopy(self.rooms)
        stage(rooms)
        self.assertEqual(self.rooms,rooms)
        for mid,room in rooms.items():
            self.assertEqual(original(room,mid),self.before[mid])
            events=room["event"]
            self.assertEqual([events[f"#{i}#"]["reqs0"][:1] for i in range(10,82)],
                             [[dict(lvar="G293",op="==",rvar=n)] for n in range(1,73)])
            self.assertTrue(all(events[f"#{i}#"]["moveaction"]=="rt_follow" for i in range(10,82)))
        e=rooms["M246"]["event"]
        self.assertNotIn(CELL,self.before["M246"]["event"])
        self.assertEqual(e[CELL]["pos"],[29,2,18,2])
        self.assertEqual(e[CELL]["mdlid"],"EP556")
        self.assertEqual(e[CELL]["page"][0]["trigger"],2)
        self.assertEqual(e[CELL]["page"][0]["cmdblock"],
                         self.before["M245"]["event"]["#4#"]["page"][2]["cmdblock"])
        self.assertEqual(e[CELL]["page"][0]["cmdblock"][0]["text"],LINE)
        first=self.before["M245"]["event"]["#4#"]["page"]
        now=rooms["M245"]["event"]["#4#"]["page"]
        for i in (1,3,4):self.assertEqual(first[i],now[i])
        self.assertEqual(self.hall[0]["lvar"],"G487")
        self.assertIn("Hojiki under guard",self.hall[1]["text"])
        self.assertEqual(self.hall[47]["lvar"],"G486")

    def test_one_speaker_including_old_roads(self):
        names="G463 G468 G469 G487 G486 G1668 G481 G585 G484".split()
        before=self.before["M245"]["event"]
        barracks=self.rooms["M245"]["event"]
        wing=self.rooms["M246"]["event"]
        for bits in product((False,True),repeat=len(names)):
            f=dict(zip(names,bits))
            # A Phoenix-first G481 or G484 does not release a prisoner.
            in_custody=all(f[k] for k in ("G468","G469")) and not any(
                f[k] for k in ("G487","G486","G1668"))
            self.assertEqual(select(barracks["#3#"],f),None if in_custody else 0)
            self.assertEqual(select(barracks["#4#"],f),
                             None if in_custody else select(before["#4#"],f))
            self.assertEqual(select(wing[CELL],f),0 if in_custody else None)
            self.assertEqual(sum(select(e,f) is not None for e in (barracks["#3#"],wing[CELL])),1)


if __name__=="__main__":
    unittest.main()
