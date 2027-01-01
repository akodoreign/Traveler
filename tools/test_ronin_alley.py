"""Walk past the market, take Mibu's commission and return to the river gate."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

from test_ronin_route import OUT, PROJECT, walk

OBS="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
PROLOGUE="G1038,G1062,G1039=1,G1040,G1227=147"
VARS="vars G1040 G1041 G1042 G1043 G1044 G1045 G1054 G1055 G1056 G1227 G1228"
CASES=("early","visitor","back","named","legacy","proof","again","services","oldback","later")


class Alley(unittest.TestCase):
    def test_commission_preserves_progress(self):
        import cakon_alley as alley
        import gen_maps as gm
        shipped=json.loads((PROJECT/"data/map.json").read_bytes())["M416"]
        for source in ({"event":gm.make("M416")[1].ev},shipped):
            bare=alley.original(source,"M416")
            live=deepcopy(bare)
            alley.stage({"M416":live})
            once=json.dumps(live)
            alley.stage({"M416":live})
            self.assertEqual(once,json.dumps(live))
            self.assertEqual(json.dumps(bare),json.dumps(alley.original(live,"M416")))
            self.assertEqual({k for k,v in bare["event"].items() if v!=live["event"][k]},{"#3#"})
            if source is shipped:self.assertEqual(live,source)
            def block(room):
                return room["event"]["#3#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
            old,new=block(bare),block(live)
            last=new[-1]
            self.assertEqual(last["reqs"],[alley.WAIT])
            self.assertEqual(new[:-1]+last["cmdblocks"][0],old)
            self.assertEqual([x["amount"] for x in new[:-1] if x["cmd"]=="cmd_moneyop"],[300])
            self.assertTrue(last["cmdblocks"][0][0]["text"].startswith("Objective: the eta village"))
            if source is shipped:
                self.assertEqual([(row["lvar"],row["rvar"]) for row in last["cmdblocks"][0][1:]],[("G1227",148)])

    def test_fresh_and_shipped(self):
        import cakon_alley as alley
        import gen_maps as gm
        shipped=json.loads((PROJECT/"data/map.json").read_bytes())["M417"]
        for source in ({"event":gm.make("M417")[1].ev},shipped):
            clean=alley.original(source,"M417")
            self.assertEqual(clean["event"]["#3#"]["pos"],[120,4,19,2])
            if source is not shipped:self.assertEqual(json.dumps(clean),json.dumps(source))
            trial=deepcopy(clean)
            alley.stage({"M417":trial})
            self.assertEqual({k for k in trial["event"] if trial["event"][k]!=clean["event"][k]},
                             {"#3#","#4#","#5#","#6#"})
            once=json.dumps(trial)
            alley.stage({"M417":trial})
            self.assertEqual(json.dumps(trial),once)
            self.assertEqual(json.dumps(alley.original(trial,"M417")),json.dumps(clean))
            if source is shipped:self.assertEqual(trial,source)

    def test_gate(self):
        from itertools import product
        events=json.loads((PROJECT/"data/map.json").read_bytes())["M417"]["event"]
        cause=events["#6#"]["page"][0]
        self.assertEqual(events["#3#"]["pos"],[110,4,19,2])
        self.assertEqual(events["#3#"]["page"][0]["cmdblock"][1]["pos"],[-2,0])
        check,=cause["cmdblock"]
        self.assertEqual([c["gid"] for c in walk(cause["cmdblock"]) if c["cmd"]=="cmd_battle1"],[133])
        for paid,won in product((False,True),repeat=2):
            flags={"G1041":paid,"G1043":won}
            def eligible(reqs):
                return all(c["op"]=="==" and flags[c["lvar"]]==c["rvar"] for c in reqs)
            want=paid and not won
            for k in ("#4#","#5#"):
                self.assertEqual(eligible(events[k]["reqs0"]),want)
            self.assertEqual(eligible(cause["reqs"]),paid)
            self.assertEqual(eligible(check["reqs"]),want)
            self.assertEqual(eligible(events["#113#"]["reqs0"]),won)
            self.assertEqual(eligible(events["#3#"]["page"][1]["reqs"]),won)
        marker=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text("utf-8")
        self.assertEqual(marker.count('["M417", 28.0, 8.5, [["G1043", "==", false], ["G1041", "==", true]]]'),1)


def commission(case):
    assert case in CASES
    first=PROLOGUE
    if case=="visitor":first="G444,G1227=146"
    if case=="legacy":first=first.replace("G1227=147","G1043,G1227=150")
    if case=="oldback":first=first.replace("G1227=147","G1043,G1227=150")
    if case=="later":first=first.replace("G1227=147","G1043,G1045,G1227=151")
    if case=="again":first=first.replace("G1227=147","G1041,G1043,G1227=150")
    if case=="proof":first+=",G1042"
    if case in ("early","back"):
        # Cross the public square on its north side, outside the commission radius.
        route=["warp M416 65 19","wait 6458","goto 65 12.6 3452","goto 102 12.6 7611",
               "goto 142 19 8381",OBS,VARS]
    elif case in ("named","proof"):
        route=["warp M416 73 19","wait 5833","hold right 993","until G1041 18000",
               "untilmap M416 31136","wait 942",OBS,VARS,"goto 140 19 11405"]
    else:
        route=["warp M416 151 19","wait 6761",OBS,VARS]
    route+=["hold right 3984","untilmap M417 17381","wait 3064",OBS,
            "goto 44 17 10280","wait 714",OBS,"hold right 1803","wait 4113","untilmap M417 75637",
            "wait 1875",OBS,VARS]
    if case=="services":
        route+=["goto 104.23 12 14713","wait 711","face 104 16","wait 610","pos",OBS]
        for _ in range(2):
            route+=["hold z 142","wait 1173","untilmap M417 23000","wait 847",OBS,"vars G2462 G1061"]
        route+=["hold up 565","wait 661","face 104 16","wait 610","pos",OBS]
        for _ in range(2):
            route+=["hold z 142","wait 1173","untilmap M417 23000","wait 847",OBS]
        route+=[VARS,"vars G2462 G1061"]
    elif case in ("back","oldback","later"):
        route+=["goto 44 17 4751","goto 18 17 7212","hold left 2471","untilmap M416 19166","wait 3618",OBS,
                "goto 85 19 15477","wait 734","hold left 961","until G1041 21111",
                "untilmap M416 31278","wait 1317",OBS,VARS]
    elif case!="named":
        # There is only a two-metre opening in the wall, at raw z17..21.
        route+=["goto 107 19 13461","pos","hold right 562","wait 2186","untilmap M417 13921",
                "wait 676",OBS,VARS]
        if case in ("legacy","again","proof"):
            route+=["hold right 5139","untilmap M418 36901","wait 2061",OBS,VARS]
        else:
            route+=["goto 91 19 5021","wait 627",OBS]
    return first,route


def run(label,case):
    import playbot
    tag="sword_"+label+"_"+case
    flags,steps=commission(case)
    extra=[tag,"clock 8.53","clockspeed 0","encinc 0"]
    if case=="proof":extra+=["item I425x1"]
    _,late=playbot._launch(tag,"M903",27,22,["wait 3481"]+steps+["pos","shot "+tag+"_end","wait 465"],
                          lead="P103" if case=="visitor" else "P107",lv="85",vars_=flags,
                          choice="0" if case=="services" else "1",
                          extra=extra,hidden=True,laptop=True,quiet=True,fast=True,secs=186)
    assert not late


def verify(label,case):
    tag="sword_"+label+"_"+case
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[ALLEY\] (.+)$",log,re.M)
    print(tag,rows,flush=True)
    dest={"back":"M416","oldback":"M416","later":"M416","legacy":"M418","again":"M418","proof":"M418"}.get(case,"M417")
    assert "BOT finished" in log and "BOT done "+dest in log
    assert not re.search(r"NOT reached|NOT set|AN ERROR|ERROR EventRunner|BOT evalf .* threw|leg aborted",log)
    def var(key,default=False):
        values=re.findall("BOT var "+key+r" = (\w+)",log)
        return values[-1] if values else default
    paid=case in ("named","proof")
    marks=re.findall(r"^\[ALLEY-NPCS\] (.+)$",log,re.M)
    assert marks and all("V00" in mark for mark in marks if "G10 " not in mark),marks
    if paid:assert "G10 V11 P1" in marks and "G11 V00" in marks[-1],marks
    else:assert "G00 V00 P1" not in marks,marks
    assert len(re.findall(r"BOT battle shot [^\n]*Tetsuo",log))==int(paid)
    assert log.count("You're the girl Mibu's paying.")==int(paid)
    assert log.count("Payment, Daigoro's band.")==int(case=="proof")
    assert var("G1041")==str(paid or case in ("back","oldback","later","again")).lower()
    assert var("G1043")==str(paid or case in ("legacy","oldback","later","again")).lower()
    assert all(row.endswith(" C1") for row in rows)
    if paid:
        assert "P400 O148 MM417 X28.00 Z8.50" in rows[0]
        assert "P400 O150 MM418 X17.00 Z9.50" in rows[3]
        if case=="proof":
            assert rows[-1].startswith("M418 ") and "P400 O151 " in rows[-1]
            assert var("G1045")=="true" and "The river gate is shut." not in log
            assert "Somebody in the alley" not in log
    elif case=="services":
        assert log.count("Got a Panacea.")==log.count("Nothing else in an old jar.")==1
        assert log.count("a stray dog snaps")==log.count("Strong cedar. What else is strong?")==1
        assert var("G1044")==var("G1061")==var("G2462")=="true"
        assert "P100 O147 MM416 X40.00 Z9.50" in rows[-1]
    elif case in ("oldback","later"):
        assert log.count("Got 300 zeni (a string of silver")==1
        assert "Objective: the eta village" not in log
        if case=="oldback":assert "P400 O150 MM418 X17.00 Z9.50" in rows[-1]
        else:assert "P400 O151 " in rows[-1]
    elif case in ("legacy","again"):
        assert "The river gate is shut." not in log and var("G1045")=="true"
        assert var("G1227")=="151"
    else:
        assert log.count("The river gate is shut.")==int(case!="back") and "Somebody in the alley" not in log
        if case!="back":
            x=lambda row:float(row.split()[1][1:])
            assert 49.<x(rows[-2])<54.5 and x(rows[-1])<47.,rows
        assert var("G1227")=={"early":"147","back":"148","visitor":"146"}[case]
        if case=="back":assert "P400 O148 MM417 X28.00 Z8.50" in rows[-1]
        if case=="early":assert "P100 O147 MM416 X40.00 Z9.50" in rows[-1]
        if case=="visitor":assert "P100 O146 " in rows[-1]


if __name__=="__main__":
    if len(sys.argv)==1:unittest.main()
    if len(sys.argv)<4 or sys.argv[1] not in ("--verify","--engine"):raise SystemExit("--engine LABEL CASE ...")
    for case in sys.argv[3:]:
        if sys.argv[1]=="--engine":run(sys.argv[2],case)
        verify(sys.argv[2],case)
