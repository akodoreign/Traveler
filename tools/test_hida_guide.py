"""The guide meets Squeak again after the battle only if both friendships happened."""
from itertools import product
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
SHARED="Squeak and Stich'Kik trot behind her, arguing about eggs."

def flags(items):
    assert all(row["op"]=="==" and isinstance(row["rvar"],bool) for row in items)
    return [(row["lvar"],row["rvar"])for row in items]

def find_pair(commands):
    for c in commands:
        for group in c.get("cmdblocks",[]):
            if c["cmd"]=="cmd_if" and any(tok.get("text")==SHARED for tok in group):
                yield c
            yield from find_pair(group)

class Guide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        room=json.loads((ROOT/"_tools/rpgcobo-tool/project/data/map.json").read_bytes())["M140"]
        cls.events=room["event"]

    def test_pair(self):
        first=self.events["#9#"]
        second=self.events["#10#"]
        self.assertEqual((first["mdlid"],second["mdlid"]),("EP351","EP357"))
        before=[("G1197",True),("G1199",False),("G051",True)]
        self.assertEqual(flags(first["reqs0"]),before+[("G1342",False)])
        self.assertEqual(flags(second["reqs0"]),before+[("G1178",True)])
        event=self.events["#11#"]["page"][1]
        branch,=find_pair(event["cmdblock"])
        self.assertEqual(flags(branch["reqs"]),[("G051",True),("G1178",True)])
        self.assertEqual([m["name"] for m in branch["cmdblocks"][0]if m.get("text")==SHARED],[""])
        for rescued,squeak,departed,asked,joined in product((0,1),repeat=5):
            v=dict(G1197=True,G1199=False,G051=squeak,G1178=rescued,G1187=departed,G1695=asked,G1342=joined)
            visible=lambda reqs:all(v[k]==truth for k,truth in flags(reqs))
            self.assertEqual(visible(first["reqs0"]),bool(squeak and not joined))
            self.assertEqual(visible(second["reqs0"]),bool(squeak and rescued))
            self.assertEqual(visible(branch["reqs"]),visible(second["reqs0"]))

if __name__=="__main__":unittest.main()
