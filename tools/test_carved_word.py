"""Check all eight speakers and the north face of the tree on return."""
from pathlib import Path
import json
import re
import sys
import unittest

from test_pearl_road import travel,check,CAMP,FULL,OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
LOAD={"read":"first","bark":"split"}
CASES="first read split bark miss later ease empty"
NEW={"first","split","miss","later","ease"}

def engine(k):
    assert k in CASES.split()
    flags=CAMP+",G1179"
    party=FULL
    if k in ("first","read","split","bark","later"):
        flags+=",G1178,G1227=177"
    else:
        flags+=",G1227=176"
    if k=="later":flags+=",G1187,G1184,G1227=179"
    if k=="empty":flags+=",G1180"
    if k=="split":
        flags=flags.replace("G1801,","")+",G1160=240"
        party="P101,P102,P103"
    if k=="miss":flags+=",G1695"
    pos=("M448",84 if k=="ease"else 68,14.93)
    steps=[]
    if k in NEW:steps+=["hold left 1088"if k=="ease"else"hold right 1118","until G1180 53000","wait 23200"]
    if k in LOAD:
        verify(LOAD[k])
        steps+=["goto 76 15.4","face 76 13","wait 1238",TRACE,"hold z 72","wait 3490"]
    if k=="empty":steps+=["hold right 1375","wait 3310"]
    name="carving_"
    travel(name+k,pos,TRACE,flags,party,steps,save=k in LOAD.values(),
         prior=name+LOAD[k]if k in LOAD else None)
    verify(k)

def verify(k):
    s=check("carving_"+k)
    rows=re.findall(r"^\[CARVE\] read (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)==(4 if k in LOAD else 3)
    assert all(" E0 M1 A0 "in r for r in rows)
    assert " C01 "in rows[-1]
    assert rows[0].split(" G")[0]==rows[-1].split(" G")[0] and rows[0].split(" O")[1].split()[0]==rows[-1].split(" O")[1].split()[0]
    if k in LOAD:
        assert "LOADSAVE done"in s and " D4"in rows[1] and s.count("The sap has dried.")==1
    if k not in NEW:
        assert "[CARVE-ACT]"not in s and "I've seen better propaganda"not in s
        return
    assert " C10 "in rows[0] and s.count("She walks past. One by one, so do the others.")==1
    assert " C10 "in re.search(r"^\[CARVE\] words674 (.+)$",s,re.M)[1]
    assert " C10 "in re.search(r"^\[CARVE\] onward1927 (.+)$",s,re.M)[1]
    seen={}
    for beat,name,look,x in re.findall(r"^\[CARVE-ACT\] (\w+) (\w+) (\w+) ([0-9.]+)",s,re.M):
        seen.setdefault(beat,{})[name]=float(x)
    team={f"P{n}"for n in range(100,108)}
    if k in ("first","split"):team.add("guide")
    for beat in ("bark727","words674","crab378","crane387","dragon396","lion405","phoenix414","scorpion423","unicorn432","walker560","onward473","onward1927","onward3970"):
        assert set(seen[beat])==team,beat
    assert seen["onward473"]["P107"]>seen["walker560"]["P107"]+.42
    for role in team:assert seen["onward3970"][role]-seen["walker560"][role]>3.72

class EightAtTheCarving(unittest.TestCase):
    def test_carving(self):
        import carved_word as w
        room=json.loads((PROJ/"data/map.json").read_bytes())["M448"]
        before=w.original(room)
        self.assertEqual([k for k,v in before["event"].items()if v!=room["event"][k]],["#3#"])
        self.assertEqual(w.route(before,"#3#")[0]["lvar"],"G1180")
        self.assertTrue(before["event"]["#4#"]["reqs0"][0]["rvar"])
        for _ in range(2):
            w.stage({"M448":before})
            self.assertEqual(room,before)

if __name__=="__main__":
    for name in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(name)
