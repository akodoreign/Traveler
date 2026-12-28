"""The E05 clue. Supplement with the approaches in test_treaty_wicket.py."""
from pathlib import Path
from copy import deepcopy
import json
import re
import sys
import unittest

import playbot
import frost_lantern as lamp
from test_treaty_wicket import PROJECT, OUT, OLD, FULL

CASES="cancel full lamp guest taken late".split()
HERE=Path(__file__).resolve()
TRACE="evalf "+str(HERE.with_suffix(".sk"))


class Lantern(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=json.loads((PROJECT/"data/map.json").read_bytes())["M286"]
        cls.point=cls.db["event"]["#77#"]

    def test_regen(self):
        import gen_maps
        table=gen_maps.make("M286")[1].ev
        pos="#4#" if table["#77#"].get("role")=="portal" else "#77#"
        original=deepcopy(table[pos])
        if pos=="#4#":
            bad=deepcopy(table)
            bad["#56#"]["reqs0"]=[]
            self.assertRaises(ValueError,lamp.apply,{"M286":{"event":bad}})
        fresh={"M286":{"event":table}}
        lamp.apply(fresh)
        lamp.apply(fresh)
        for i in range(4,78):
            self.assertEqual(table[f"#{i}#"],self.db["event"][f"#{i}#"],i)
        again=self.point["page"][1]["cmdblock"]
        self.assertEqual([c for c in again if c in original["page"][1]["cmdblock"]],original["page"][1]["cmdblock"])
        self.assertEqual([c for c in again if c.get("lvar")=="G1715"],[lamp.setv("G1715")])
        self.assertEqual(sum("trialFound" in c.get("code","") for c in again),1)
        self.assertEqual([i["time"] for i in again if i["cmd"]=="cmd_wait"], list(lamp.TIMING.values()))
        self.assertEqual(original["page"][0],self.point["page"][0])
        self.assertEqual(original["page"][2]["cmdblock"],self.point["page"][2]["cmdblock"])
        original["page"][1]["cmdblock"][4]["lvar"]="G1719"
        self.assertRaises(ValueError,lamp.stage,original)

    def test_sightline(self):
        env=PROJECT/"resource/native_environment"
        site=json.loads((env/"index.json").read_bytes())["M286"]
        props=site["placements"]
        self.assertFalse(any(a[0]=="treaty_snow_lantern" and a[1]==19.25 for a in props))
        self.assertFalse(any(a[0]==19.25 and a[2]==8.25 for a in site["poolLights"]))
        self.assertTrue(any(a[0]=="treaty_camellia_white" and a[1]==21.95 for a in props))
        self.assertEqual(sum(a[0]=="treaty_snow_lantern" for a in props),3)
        for n in ("seat","stone","paper"):
            for ext in ("pm","mdl"):
                self.assertTrue((env/("frost_"+n+"."+ext)).is_file())

    def test_midnight(self):
        dry=deepcopy(self.db)
        before=deepcopy(dry)
        lamp.apply({"M286":dry})
        self.assertEqual(before,dry)
        self.assertEqual(self.db["event"]["#3#"]["page"][-1]["reqs"],
                         [lamp.flag("G622",False),lamp.flag("G621"),lamp.flag("G1730",False),lamp.flag("G1768",1)])
        self.assertEqual(self.db["event"]["#76#"]["dest"]["mapid"],"M285")


def engine(case):
    name="frost_"+case
    flags=FULL
    x,z=22,19
    lead,party="P104","P102"
    path=["goto 38 19.37 25000","face 38 17","wait 530","shot "+name+"_before","hold z 114"]
    if case=="cancel":
        x,z,party=38,19.4,""
        path=["face 38 17","wait 550","hold z 117","wait 5640",TRACE,"shot "+name+"_break",*path]
    elif case=="full":
        party,flags="P133,P132,P131",OLD+",G293=7,G294=2"
    elif case=="lamp":
        x,z=38,15
        path=["face 38 17","wait 470","shot "+name+"_before","hold z 114"]
    elif case=="guest":
        lead,party="P102","P104"
    elif case=="taken":
        flags+=",G1715"
        x,z=38,17
        path=["goto 36 19.45 6300",*path]
    elif case=="late":flags+=",G1732"
    else:raise KeyError(case)
    read=[] if case in ("taken","late") else ["until G1715 30000"]
    away=["goto 36 19.5 7600"]
    if case=="lamp":away=["goto 36 14.71 7000","goto 36 19.5 7300"]
    steps=["wait 7400",TRACE,*path,*read,"wait 3300",TRACE,"shot "+name+"_after",
           *away,"goto 6 20 25000","hold left 1250","untilmap M285 33000","wait 2110",TRACE]
    _,late=playbot._launch(name,"M286",x,z,steps+["wait 640"],vars_=flags,choice="1",lv="51",party=party,lead=lead,
                           hidden=True,quiet=True,fast=True,secs=224,extra=["clock 12.55","frosttrace "+name])
    assert not late
    verify(case)


def verify(case):
    name="frost_"+case
    log=(OUT/name/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not any(e in log for e in [
        "NOT set","NOT reached","BOT STUCK","BOT detour","BOT jump"," threw ","Exception in thread",
        "AN ERROR","EventRunner ERROR","runtime error","compile error","Hello, little Void."]),case
    flags=re.findall(r"^\[SLEEVE\] (\w+) (\d+) (\d+) (\d+) (\d+) (\d+)",log,re.M)
    maps=["M286"]*(3 if case=="cancel" else 2)+["M285"]
    assert [row[0] for row in flags]==maps,flags
    if case=="cancel":
        assert "[BREAK] 1 6" in log and "[BREAK] 2 19" in log and flags[0]==flags[1]
        assert log.count("A stone lantern with a paper sleeve")==2
        assert log.count("Frost. On the INSIDE")==1
        del flags[1]
    camera=re.findall(r"^\[CAM\] (\w+) (\d+) ([\d.]+) (\d+) (\d+)",log,re.M)
    assert [r[0] for r in camera]==maps and all(r[1]=="0" and r[-2:]==("0","0") for r in camera),camera
    assert max(float(r[2]) for r in camera[:-1])-min(float(r[2]) for r in camera[:-1])<.01,camera
    assert all(r[2:4]==("0","0") for r in flags),flags
    team=re.findall(r"^\[RIME-TEAM\] (.*)",log,re.M)
    assert len(team)==len(maps) and len(set(team))==1,team
    if case=="full":
        assert "P102" not in team[0] and len(team[0].split())==4,team
        assert all(r[-2:]==("7","2") for r in flags),flags
    beats=re.findall(r"^\[RIME\] (\w+) (\d+) (\d+) (\d+) (\d+)",log,re.M)
    visit=case not in ("taken","late")
    assert log.count("(Added to the court record.)")==int(visit)
    if visit:
        assert [r[0] for r in beats]==list(lamp.TIMING),beats
        assert all(r[1:]==("0","1","1",str(int(case in ("full","cancel")))) for r in beats),beats
        assert [r[1] for r in flags]==["1001","1011","1011"],flags
        point=re.search(r"\[PIVOT\] ([\d.]+) ([\d.]+) ([\d.]+)",log)
        assert point and all(abs(float(v)-target)<.115 for v,target in zip(point.groups(),(18.622,2.997,8.42))),point
        for s in beats:assert (OUT/name/(name+"_"+s[0]+".png")).is_file()
    else:
        assert not beats and len(set(flags[i][1] for i in range(3)))==1,flags
        if case=="taken":assert "already in the record." in log
    print(case,"PASS",flags[0][1],flags[-1][1],len(beats))


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in CASES if sys.argv[2]=="all" else sys.argv[2:]:
            (engine if sys.argv[1]=="--engine" else verify)(k)
    else:unittest.main()
