"""Follow both trees from the first drop through the return to the road."""
from pathlib import Path
from math import sin
import json
import re
import sys
import unittest

from test_pearl_road import travel,check,CAMP,FULL,OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
LOAD={"return":"turn","again":"legacy"}
CASES="turn return pending legacy again clear old left east"
ACTIVE=set(CASES.split())-set(LOAD)-{"old"}

def engine(k):
    assert k in CASES.split()
    if k in LOAD:verify(LOAD[k])
    prior="ember_"+LOAD[k]if k in LOAD else None
    flags=CAMP+",G1179,G1180,G1181"
    party=FULL
    if k not in ("clear","pending"):flags+=",G1178"
    if k=="pending":flags+=",G1695"
    if k=="legacy":
        flags=flags.replace("G1801,","")+",G1160=240"
        party="P101,P102,P103"
    if k=="left":flags+=",G1184,G1187,G1227=179"
    elif k in ("clear","pending"):flags+=",G1227=176"
    else:flags+=",G1227=177"
    if k=="old":flags+=",G1183"
    pos=("M450",94 if k=="east"else 78,18.17)
    steps=["hold left 1181"if k=="east"else"hold right 1181"]
    if k in ACTIVE:steps+=["until G1183 51000","wait 14232","untilmap M450 226000","wait 2190"]
    travel("ember_"+k,pos,TRACE,flags,party,steps,save=k in LOAD.values(),prior=prior,
           level="69",seconds=340)
    verify(k)

def verify(k):
    s=check("ember_"+k)
    readings=re.findall(r"^\[EMBER\] reading (.+)$",s,re.M)
    print(k,*readings,sep="\n",flush=True)
    assert len(readings)==3 and all(" E0 M1 A0 "in row for row in readings)
    start,end=readings[0],readings[-1]
    assert start.split(" G")[0]==end.split(" G")[0]
    assert start.split(" O")[1].split()[0]==end.split(" O")[1].split()[0]
    old=start.split(" G")[1].split()[0]
    new=end.split(" G")[1].split()[0]
    assert new==old[:2]+"1"+old[3:]
    guide=old.startswith("10")
    assert " V00"+str(int(guide))in end
    if k in LOAD:assert "LOADSAVE done"in s
    wins=re.findall(r"^\[RT\] BOT battle shot \d+ M899: (.*)$",s,re.M)
    assert len(wins)==s.count("VICTORY!!!!!!!!!!!!!!!")==int(k in ACTIVE)
    if k not in ACTIVE:
        assert "[EMBER-ACT]"not in s and "Two of them turn around."not in s
        return
    assert old[2]=="0" and " V11"in start
    assert wins==["Lava Tree Dryad, Lava Tree Dryad, Toothed Poppy, Toothed Poppy"]
    assert s.count("Two of them turn around.")==1
    assert s.count("She brought them from the Shadowlands.")==1
    assert s.count("[EMBER-ACT] warning658 guide ")==int(guide)
    assert "[EMBER-ACT] warning658 crab "in s
    for n in ("left","right"):
        turns=[float(re.search(r"^\[EMBER-ACT\] "+tag+" "+n+r" \S+ H(-?[\d.]+)",s,re.M)[1])for tag in ("dripping456","turn545" if n=="left"else "turn964","turn1698")]
        assert sin(turns[0])>.91 and sin(turns[2])<-.91
        assert abs(sin(turns[1]))<.90
    assert "[EMBER-PROP] dripping"in s and "[EMBER-PROP] embers"in s

class Dryad(unittest.TestCase):
    def test_original(self):
        import walking_fire as w
        room=json.loads((PROJ/"data/map.json").read_bytes())["M450"]
        restored=w.original(room)
        assert {i for i,e in room["event"].items()if restored["event"][i]!=e}=={"#5#"}
        line=w.route(restored,"#5#")
        self.assertEqual((len(line),line[0]["lvar"],line[4]["gid"]),(5,"G1183",165))
        self.assertEqual(line[2]["name"],"Hiruma Natsuko")
        stages={"M450":restored}
        for _ in range(2):
            w.stage(stages)
            self.assertEqual(stages["M450"],room)
        path=w.route(room,"#5#")
        self.assertEqual(path[-2],w.beat("end")[0])

if __name__=="__main__":
    for case in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(case)
