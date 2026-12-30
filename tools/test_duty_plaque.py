"""Both of Stich'Kik's replies, both absent histories and the single plaque."""
from pathlib import Path
import json
import re
import sys
import unittest

from test_pearl_road import travel,check,CAMP,FULL,OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
LOAD={"return":"eggs","bare":"dry","owed":"pending","alone":"skipped","crew":"legacy"}
CASES="eggs return dry bare pending owed skipped alone legacy crew east old"
NEW=set(CASES.split())-set(LOAD)-{"old"}

def engine(k):
    assert k in CASES.split()
    if k in LOAD:verify(LOAD[k])
    prior="duty_"+LOAD[k]if k in LOAD else None
    flags=CAMP+",G1179,G1180,G1181,G1183,G1184,G1185"
    party=FULL
    if k not in ("pending","skipped"):flags+=",G1178"
    if k in ("eggs","legacy","pending","east"):flags+=",G051"
    if k=="pending":flags+=",G1695"
    if k=="legacy":
        flags=flags.replace("G1801,","")+",G1160=240"
        party="P101,P102,P103"
    if k=="old":flags+=",G1187,G1227=179"
    else:flags+=",G1227=178"
    pos=("M452",62 if k=="east"else 46,19.168)
    steps=["hold left 1181"if k=="east"else"hold right 1181"]
    if k in NEW:
        steps+=["until G1187 55000","wait 23489"]
    else:
        steps+=["hold left 1469","hold right 1471","wait 2141"]
    travel("duty_"+k,pos,TRACE,flags,party,steps,save=k in LOAD.values(),prior=prior,
           level="69",seconds=188)
    verify(k)

def verify(k):
    s=check("duty_"+k)
    readings=re.findall(r"^\[DUTY\] read (.+)$",s,re.M)
    print(k,*readings,sep="\n",flush=True)
    assert len(readings)==3 and all(" E0 M1 A0 "in row for row in readings)
    start,end=readings[0],readings[-1]
    assert start.split(" G")[0]==end.split(" G")[0]
    old=start.split(" G")[1].split()[0]
    new=end.split(" G")[1].split()[0]
    assert new==old[:3]+"1"
    assert " O179 "in end and " V0 S001 "in end
    if k in LOAD:assert "LOADSAVE done"in s
    before=int(start.split(" I")[1])
    assert int(end.split(" I")[1])==before+int(k in NEW)
    assert s.count('Got the "Duty" Plaque.')==int(k in NEW)
    if k not in NEW:
        assert "[DUTY-ACT]"not in s and "He goes back the way"not in s
        assert " V0 S001 "in start
        return
    guide=old[1]=="1"
    eggs=old[0]=="1"
    assert " V"+str(int(guide))+" S110 "in start
    assert s.count("Stich'Kik not go further.")==int(guide)
    assert s.count("Wait for us at the shrine.")==int(guide)
    assert s.count("...And then dry-cave. With eggs.")==int(guide and eggs)
    assert s.count("...And then dry cave.")==int(guide and not eggs)
    assert s.count("He goes back the way they came, fast")==int(guide)
    assert " S110 "in re.search(r"^\[DUTY\] lion849 (.+)$",s,re.M)[1]
    assert " S111 "in re.search(r"^\[DUTY\] carry738 (.+)$",s,re.M)[1]
    for beat in ("draw974","draw1836","draw2876","carry738"):
        for hand,side in (("handF",1),("handN",-1)):
            got=re.search(r"^\[DUTY-PALM\] "+beat+" "+hand+r" (.+)$",s,re.M)
            assert got,beat
            x,y,z=map(float,got[1].split())
            assert abs(x-.169*side)<.0025 and abs(y-.0133)<.002 and abs(z-.059)<.002,(beat,x,y,z)
    if not guide:
        assert "[DUTY-GUIDE]"not in s
        return
    for beat in ("guide620","cave553","run524","run1483","run2903"):
        assert "[DUTY-GUIDE] "+beat+" I186201 C1"in s
    xs=[float(re.search(r"^\[DUTY-ACT\] run"+str(at)+r" guide \S+ (\S+)",s,re.M)[1])for at in (524,1483,2903)]
    assert xs[0]>xs[1]>xs[2] and xs[0]-xs[2]>4.,xs

class Duty(unittest.TestCase):
    def test_one_plaque(self):
        import duty_plaque as w
        room=json.loads((PROJ/"data/map.json").read_bytes())["M452"]
        restored=w.original(room)
        assert {i for i,e in room["event"].items()if restored["event"][i]!=e}=={"#2#"}
        line=w.route(restored,"#2#")
        self.assertEqual([line[0]["lvar"],line[6]["itemid"],line[-1]["rvar"]],["G1187","I443",179])
        self.assertEqual(line[8]["reqs"],[w.flag("G1178")])
        self.assertEqual(line[8]["cmdblocks"][0][2]["reqs"],[w.flag("G051")])
        stages={"M452":restored}
        for _ in range(2):
            w.stage(stages)
            self.assertEqual(stages["M452"],room)

if __name__=="__main__":
    for case in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(case)
