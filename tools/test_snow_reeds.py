"""Floating Flowers has several entrances, but the river road leads back to a chapter."""
import json
import re
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from test_ronin_route import OUT, CHAPTER4, PROJECT, walk
OBS="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
EARLY="G1038,G1062,G1039=1,G1040,G1227=147"
PAID=EARLY.replace("G1227=147","G1041,G1043,G1045,G1047,G1048,G1054,G1055,G1227=149")
ARRIVED=PAID.replace("G1227=149","G1063,G1064,G1066,G1067,G1079,G1091,G232=15,G1227=153,G060=5")
STAT="vars G1038 G1040 G1055 G1063 G1064 G1065 G1066 G1067 G1079 G1091 G1241 G1303 G1227 G1228 G060 G232"
PASS=("cleared","inherited")
EARLY_TRIPS=("first","stale","stray","post")
WALKS=EARLY_TRIPS+("reverse",)
CASES=WALKS+PASS+("outside","legacy","aborted","writ","left","night","tracked","neighbors")
BAR=[dict(lvar="G1066",op="==",rvar=True)]
ROSTER="P107,P104,P102,P106,P100,P103,P105,P101"


class SnowRoad(unittest.TestCase):
    def test_open_corridor(self):
        import gen_maps as gm
        import snow_reeds
        mapped=json.loads((PROJECT/"data/map.json").read_bytes())
        village=mapped["M424"]["event"]
        for source in ({"event":gm.make("M422")[1].ev},mapped["M422"]):
            clean=snow_reeds.original(source,"M422")
            trial=deepcopy(clean)
            snow_reeds.stage({"M422":trial})
            self.assertEqual(list(clean["event"]),list(trial["event"]))
            self.assertEqual({k for k,v in clean["event"].items() if trial["event"][k]!=v},
                             {f"#{n}#" for n in range(3,10)})
            before=json.dumps(trial)
            snow_reeds.stage({"M422":trial})
            self.assertEqual(before,json.dumps(trial))
            self.assertEqual(json.dumps(clean),json.dumps(snow_reeds.original(trial,"M422")))
            if source is mapped["M422"]:self.assertEqual(trial,source)
            for k in ("#3#","#8#","#9#"):
                invalid=deepcopy(clean)
                invalid["event"][k]["mdlid" if k=="#3#" else "pos"]=None
                with self.assertRaises(ValueError):snow_reeds.stage({"M422":invalid})
            snow=trial["event"]
            self.assertEqual(snow["#114#"]["dest"],{"mapid":"M424","evid":1})
            self.assertEqual(snow["#114#"]["reqs0"],BAR)
            self.assertIsNone(snow["#2#"].get("reqs0"))
            def body(n):return list(walk(snow[f"#{n}#"]["page"][0]["cmdblock"]))
            self.assertEqual([c["dest"]["mapid"] for c in body(2) if c["cmd"]=="cmd_mapmove"],["M415"])
            self.assertEqual([c["gid"] for c in body(8) if c["cmd"]=="cmd_battle1"],[138])
        for e in (village,gm.make("M424")[1].ev):
            self.assertEqual(e["#101#"]["dest"],{"mapid":"M422","evid":1})
            self.assertIsNone(e["#101#"].get("reqs0"))
        self.assertEqual(mapped["M415"]["event"]["#10#"]["reqs0"],[dict(lvar="G1055",op="==",rvar=True)])
        self.assertEqual(mapped["M471"]["event"]["#158#"]["reqs0"],[dict(lvar="G1303",op="==",rvar=True)])
        lane=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertNotIn('["M424>M422"]',lane)
        self.assertEqual(lane.count('["M422>M424"] = [[["G1066", "==", true]]]'),1)
        self.assertEqual(sum('"G1055"' in line and 'M422' in line and 'M423' in line for line in lane.splitlines()),2)
        for x in ("25.0","16.0"):
            lines=[line for line in lane.splitlines() if f'["M422", {x}, 9.5, [[' in line]
            self.assertEqual(len(lines),1)
            self.assertIn('["G1055", "==", true]',lines[0])

    def test_legacy_states(self):
        from itertools import product
        room=json.loads((PROJECT/"data/map.json").read_bytes())["M422"]["event"]
        for ok,seen,won in product((False,True),repeat=3):
            flags={"G1055":ok,"G1063":seen,"G1064":won}
            def eligible(reqs):
                return all(r["op"]=="==" and flags[r["lvar"]]==r["rvar"] for r in reqs)
            for i in range(3,8):
                self.assertEqual(eligible(room[f"#{i}#"]["reqs0"]),ok and not won)
            for n,index,enabled,run in ((8,0,ok,ok and seen and not won),(9,1,ok and not seen,ok and not seen)):
                p=room[f"#{n}#"]["page"][index]
                self.assertEqual(eligible(p["reqs"]),enabled)
                self.assertEqual(eligible(p["cmdblock"][0]["reqs"]),run)

    def test_first_night_check_only(self):
        import gen_maps as gm
        import snow_reeds
        deployed=json.loads((PROJECT/"data/map.json").read_bytes())["M424"]
        for src in ({"event":gm.make("M424")[1].ev}, deployed):
            base=snow_reeds.original(src,"M424")
            test=deepcopy(base)
            expected=deepcopy(base)
            expected["event"]["#7#"]["page"][0]["cmdblock"].append(
                dict(cmd="cmd_script",code="::rpgstage.searchpush = 0;",desc="SCRIPT"))
            for _ in range(2):
                snow_reeds.stage({"M424":test})
                self.assertEqual(json.dumps(test),json.dumps(expected))
                self.assertEqual(json.dumps(snow_reeds.original(test,"M424")),json.dumps(base))
            if src is deployed:self.assertEqual(json.dumps(test),json.dumps(src))

    def test_generated_directions(self):
        # The transfer row contains the page and the nested condition.
        # Keep both, and prove no further conditions accrue when rebuilding.
        import gen_maps as gm
        import snow_reeds
        mapped=json.loads((PROJECT/"data/map.json").read_bytes())
        marker=PROJECT/"plugin/rokugan/RokuganMarkerData.sk"
        def rows(text):
            return [s.strip() for s in text.splitlines() if
                    ('"M422"' in s and '9.5, [[' in s and 'G1063' in s) or
                    ('M422' in s and 'M423' in s and 'G1064' in s)]
        live=rows(marker.read_text(encoding="utf8"))
        self.assertEqual([row.count('"G1055"') for row in live],[2,2,1,1])
        with TemporaryDirectory(prefix="river-directions-") as tmp:
            def redirected(name,*args,**kwargs):
                if args and args[0]=="w":
                    self.assertIn(Path(name).name,("RokuganMarkerData.sk","RokuganCompassData.sk"))
                    name=Path(tmp)/Path(name).name
                return open(name,*args,**kwargs)
            with patch.object(gm,"open",redirected,create=True):
                for _ in range(2):
                    snow_reeds.stage(mapped)
                    gm.marker_pass(mapped)
                    self.assertEqual(rows((Path(tmp)/marker.name).read_text(encoding="utf8")),live)

def route(case):
    assert case in CASES
    flags=EARLY
    steps=[]
    if case in PASS+WALKS:
        if case=="inherited":flags=CHAPTER4+",G1154,G1241,G444,G1227=146"
        if case=="stray":flags="G444,G1241,G1227=146"
        if case=="stale":flags+=",G1063"
        if case=="post":flags+=",G1063,G1064,G1065,G1066,G1067,G1079,G1091,G232=15"
        if case=="reverse":flags=PAID
        if case=="cleared":flags=ARRIVED
        steps+=["warp M471 143 14","wait 3845",OBS,"hold down 1621","untilmap M424 18000",
                "wait 4790",OBS,STAT,"goto 87 40 4657","goto 17 40 11672","goto 10 20 4967",
                "wait 590","hold left 1721","wait 5641",OBS,STAT]
        if case in PASS:
            steps+=["hold right 1234","untilmap M424 18761","wait 3483",OBS,STAT]
        if case in EARLY_TRIPS:
            # Walk both ways through the chapter's trigger, including an
            # inherited G1063, then take #2 back into Cakon on a fresh Check.
            steps+=["goto 81 13 12608","wait 582",OBS,STAT,"goto 38 13 9834","wait 1922",
                    OBS,STAT,"goto 32 19 3431","wait 1544",OBS,STAT,
                    "goto 38 14 3144","goto 50 16 4668","wait 1448",OBS,STAT,
                    "goto 38 14 5564","goto 28 16 3429","wait 719","face 28 19","wait 517",OBS,
                    "hold z 177","untilmap M415 21760","wait 2937",OBS,STAT]
    elif case in ("legacy","aborted"):
        flags=PAID+",G1063" if case=="aborted" else EARLY
        steps+=["warp M422 28 15.2","wait 4620","hold up 253","wait 583","face 28 19",
                "wait 570",OBS,"hold z 177","untilmap M415 18364","wait 2856",OBS,STAT]
    elif case=="outside":
        flags="G444,G1227=146"
        steps+=["warp M471 143 14","wait 4320",OBS,"hold down 1615","wait 3235",OBS,STAT]
    elif case=="tracked":
        flags=ARRIVED+",G1244=318,G2574,G2575"
        steps+=["warp M424 83 20","wait 5420",OBS,STAT,"vars G1244 G2574 G2575"]
    elif case=="neighbors":
        flags=ARRIVED
        steps+=["warp M424 85 17","wait 5431","goto 85 19.8 1965","face 86 25","wait 676",OBS,
                "hold z 175","wait 1836","untilmap M424 18317","wait 1131",OBS,
                "goto 80.5 21.3 3613","face 79 25","wait 679",OBS,
                "hold z 175","wait 1843","untilmap M424 18317","wait 1317",OBS,STAT]
    elif case=="night":
        flags=ARRIVED
        # Turn down the first night, then ask the same keeper again.
        steps+=["warp M424 83 20","wait 5431","goto 83 22.3 1965","face 83 25","wait 673",OBS,STAT,
                "hold z 175","wait 1486","untilmap M424 14317","wait 2361",OBS,STAT,
                "hold z 175","until G1068 69188","untilmap M424 17835","wait 2171",OBS,STAT,
                "vars G1068 G1069 G1070"]
    else:
        flags=PAID+",G060=5"
        # The road arrives here from the river. A straight approach from
        # the south stops behind the dock stalls, out of reach of #10.
        steps+=["warp M415 34 19","wait 5173","goto 32 19 2439","wait 575","face 29 19","wait 581",
                OBS,"hold z 166","untilmap M422 17410","wait 3687",OBS,"goto 38 14 3144",
                "goto 50 16 4668","until G1064 9380","until G1067 64516",
                "untilmap M424 17583","wait 3141",OBS,STAT]
    return flags,steps

def run(label,case):
    import playbot
    flags,steps=route(case)
    tag="reeds_"+label+"_"+case
    _,late=playbot._launch(tag,"M903",27,22,["wait 3476"]+steps+["pos","shot "+tag+"_end","wait 457"],
                          lead="P103" if case in ("outside","inherited","stray") else "P107",lv="85",vars_=flags,
                          choice={"left":"0,1,1","night":"1,0,0,1,1","neighbors":"1,1,1,1"}.get(case,"0,0,1"),
                          party=ROSTER[5:] if case=="left" else "",
                          extra=[tag,"clock 8.53","clockspeed 0"]+
                                (["item I432x1,I429x2,I423x1"] if case=="post" else []),
                          hidden=True,laptop=True,quiet=True,fast=True,secs=223)
    assert not late

def verify(label,case):
    tag="reeds_"+label+"_"+case
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[REEDS\] (.+)$",log,re.M)
    checks=re.findall(r"^\[REEDS-CHECK\] (.+)$",log,re.M)
    nav=re.findall(r"^\[REEDS-NAV\] (.+)$",log,re.M)
    print(tag,rows,nav,flush=True)
    assert "BOT finished" in log and not re.search(r"NOT reached|NOT set|AN ERROR|ERROR EventRunner|BOT evalf .* threw|leg aborted",log)
    assert rows and len(rows)==len(checks) and all(row.endswith(" C1") for row in rows),checks
    if case=="left":
        assert re.findall(r"^\[REEDS-TEAM\] (.+)$",log,re.M)==[ROSTER]*len(rows)
    def var(k):return re.findall("BOT var "+k+r" = (\w+)",log)[-1]
    for a,b in zip(rows,checks):
        done=int(re.search(r" G[01]{3}([01]) ",a)[1])
        ferry=int(" G110" in a)
        assert f" west1 east{done} ferry{ferry} " in b,(a,b)
    here=[a for a in rows if a[:4] in ("M424","M422")]
    assert len(here)==len(nav)
    for a,p in zip(here,nav):
        src,_,dest,_,hop,x,z=p.split()[:7]
        done=int(re.search(r" G[01]{3}([01]) ",a)[1])
        assert src==a[:4] and (dest==hop)==(src=="M424" or bool(done)),(a,p)
        if src=="M424":
            assert 0.<=float(x[1:])<=1.01 and 0.<=float(z[1:])<=30.,(a,p)
            if "MM416 " in a:assert "actual X1.00 " in p,p
            if case=="night" or case=="cleared" or case in ("writ","left"):
                assert "MM424 X41.50 Z12.50" in a and "actual X41.50 Z12.50" in p,(a,p)
        elif "MM416 " in a:
            active=p.split("actual ")[1].split()
            assert 13.<=float(active[0][1:])<=15. and 8.5<=float(active[1][1:])<=10.5,p
    if case=="neighbors":
        assert len(checks)==4 and "D99 " in checks[0] and "D106 " in checks[2],checks
        assert log.count("MSG Togashi Yosai: A traveler!")==1 and "MSG Madam Hana:" in log
        assert "mini-game cook_flowers" not in log and "MSG Innkeeper:" not in log
        assert re.findall(r"^\[REEDS-TEAM\] (.+)$",log,re.M)==["P107"]*4
        assert var("G1227")=="153"
        print(tag,"passed",flush=True)
        return
    if case=="tracked":
        assert var("G1244")=="318" and var("G1227")=="153"
        assert "MM417 X52.00 Z8.00" in rows[-1] and "actual X1.00" in nav[-1]
        print(tag,"passed",flush=True)
        return
    if case=="night":
        assert len(rows)==3 and all("D7 " in q for q in checks[:2]),checks
        assert ["O153" in q for q in rows]==[True,True,False]
        assert log.count("CHOICE 1: Not yet.")==1
        assert log.count("CHOICE 0: Rest for the night. (Night one)")==1
        assert "MSG Togashi Yosai:" not in log and "MSG Madam Hana:" not in log
        assert "mini-game cook_flowers" not in log
        assert re.findall(r"^\[REEDS-TEAM\] (.+)$",log,re.M)==["P107"]*3
        assert log.count("A room, miss?")==2 and log.count("Morning. The storm has blown downriver.")==1
        assert var("G1068")==var("G1069")=="true" and var("G1070")=="false"
        assert var("G1227")=="155" and var("G060")=="6"
        print(tag,"passed",flush=True)
        return
    chapters=case in ("writ","left")
    assert len(re.findall(r"BOT battle shot [^\n]*Ikoma Retainer",log))==int(chapters)
    assert log.count("Got Snow-Lotus x2.")==log.count("Got Willow Bark.")==int(chapters)
    assert log.count("The river road out of Cakon, heading downriver.")==int(chapters)
    assert var("G1303")==str(case!="outside").lower()
    assert var("G1055")==str(case in PASS+("reverse","aborted","writ","left")).lower()
    assert var("G1064")==var("G1066")==var("G1067")==str(case in PASS+("post",) or chapters).lower()
    assert var("G1063")==str(case in PASS+("stale","post","aborted") or chapters).lower()
    assert var("G1065")==str(case in ("writ","post")).lower()
    if case in PASS+WALKS:
        assert rows[0].startswith("M471 ") and rows[1].startswith("M424 ")
        assert rows[2].startswith("M422 ")
        if case in PASS:assert rows[3].startswith("M424 ")
        if case in EARLY_TRIPS:
            assert rows[-1].startswith("M415 ") and "M422 D2 " in checks[-2]
            assert any(re.match(r"M422 X2[45]\.",row) for row in rows),rows
            assert "CHAPTER 2 - The Noble and the Ronin." not in log
            if case in ("first","stale"):
                assert all("MM416 " in row for row in rows)
            assert all(x=="0" for x in re.findall(r"\[REEDS-CAST\] P0 D[01] V(\d+)",log))
            if case=="post":
                assert "W1 L2 B1" in checks[-1]
                assert var("G1079")==var("G1091")=="true" and var("G232")=="15"
                # Separate legacy reproduction: when Chapter 2 was already
                # completed first, the closest quest can still point back to
                # Floating Flowers. Record this apart from corridor access.
                misplaced=[q for q in rows if "MM416 " not in q]
                if misplaced:print(tag,"legacy marker still pending",misplaced,flush=True)
                assert "MM416 X40.00 Z9.50" in rows[-1]
        assert var("G1227")==dict(first="147",reverse="149",cleared="153",inherited="146",stray="146",
                                  stale="147",post="147")[case]
    elif case=="outside":
        assert all(row.startswith("M471 ") for row in rows)
        assert var("G1227")=="146"
    elif case in ("legacy","aborted"):
        assert "M422 D2 " in checks[0] and rows[-1].startswith("M415 ")
        assert var("G1227")==("149" if case=="aborted" else "147")
    else:
        assert "M415 D10 " in checks[0] and rows[1].startswith("M422 ") and rows[-1].startswith("M424 ")
        assert var("G1079")==var("G1091")=="true" and var("G232")=="15"
        assert var("G1227")=="153"
        assert log.count("Got Sadanobu's Travel Writ.")==int(case=="writ")
        assert f"W{int(case=='writ')} L2 B1 H{4 if case=='writ' else 5}" in checks[-1],checks
    print(tag,"passed",flush=True)

if __name__=="__main__":
    if len(sys.argv)==1:unittest.main()
    if len(sys.argv)<4 or sys.argv[1] not in ("--verify","--engine"):raise SystemExit("--engine LABEL CASE ...")
    for case in sys.argv[3:]:
        if sys.argv[1]=="--engine":run(sys.argv[2],case)
        verify(sys.argv[2],case)
