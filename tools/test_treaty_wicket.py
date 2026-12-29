"""Visit the same snow garden for two different reasons. Native cases run in order."""
import json
from pathlib import Path
import re
import sys
from copy import deepcopy
import unittest
import uuid

import playbot
from test_envoy_house import OUT, PROJECT
import treaty_wicket as door

NIGHT="G585,G604,G615,G616,G617,G618,G619,G620,G621,G1227=72"
OLD=NIGHT.replace("=72","=246")+",G701,G1730,G1731,G1712,G1713,G1714,G1725,G1716,G1717,G1718,G1719,G1720,G639"
FULL=OLD+",G622,G630"
CASES="closed tell quiet active first leave back frost repeat old called pending".split()
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
START=["wait 6200",CHECK,"shot @case_start"]
DOOR=["goto 84 27 5900","face 84 29.5","wait 410",CHECK,"shot @case_gate","hold z 121"]
IN=DOOR+["wait 1400","untilmap M286 23000","wait 2510",CHECK,"shot @case_garden"]
OUTSIDE=["goto 6 20 24000","hold left 1150","untilmap M285 25000","wait 2550",CHECK,"shot @case_return"]
PROOF=["goto 38 19.37 23700","face 38 17","wait 630",CHECK,"shot @case_light","hold z 116","wait 2120",
       "untilmap M286 18800","wait 1100",CHECK,"shot @case_proof"]
from test_garden_night import WALK
MAID=["goto 87 25.5 6400","face 87.5 28.5","wait 470","shot @case_maid","hold z 115",*WALK,"until G622 47000",
      "untilmap M285 27000","wait 2510",CHECK,"shot @case_after"]
LOCK=["wait 3200",CHECK,"shot @case_shut"]


class Wicket(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.db={k:raw[k] for k in ("M285","M286")}
        cls.city=cls.db["M285"]["event"]
        cls.garden=cls.db["M286"]["event"]

    def test_two_visits(self):
        maid=self.city["#12#"]
        self.assertEqual(maid["pos"],[87,4,28,2])
        self.assertIn(door.flag("G1730",False),maid["reqs0"])
        for p in maid["page"][1:]:
            self.assertIn(door.flag("G1730",False),p["reqs"])
        self.assertEqual(self.city["#203#"],door.gate())
        import snow_window
        self.assertTrue(snow_window.installed(self.garden))
        self.assertEqual(self.garden["#2#"]["reqs0"],snow_window.step(2,"<"))
        self.assertEqual(self.garden["#3#"]["page"][-1]["reqs"],
                         snow_window.step(1))
        self.assertIn("G1715",str(self.garden["#77#"]))
        self.assertEqual(self.garden["#76#"]["dest"],dict(mapid="M285",pos=[42.,None,13.5,0.]))

    def test_rebuild(self):
        import gen_maps
        d=deepcopy(self.db)
        door.apply(d)
        self.assertEqual(d,self.db)
        for mid in ("M285","M286"):
            d[mid]["event"]=gen_maps.make(mid)[1].ev
            door.apply(d)
            self.assertEqual(d["M285"]["event"]["#203#"],door.gate())
        d["M285"]["event"]["#203#"]["memo"]="occupied"
        self.assertRaises(ValueError,door.apply,d)
        d=deepcopy(self.db)
        d["M286"]["event"]["#3#"]["page"][-1]["reqs"]=[]
        self.assertRaises(ValueError,door.apply,d)

    def test_markers(self):
        mk=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        exits=json.loads(re.search(r"\n\s*M285 = (\[\[.*\]\]),",mk).group(1))
        gates=json.loads(re.search(r'\["M285>M286"\] = (.*),',mk).group(1))
        ways=[row for row in exits if row[0]=="M286"]
        self.assertEqual(len(ways),2)
        self.assertEqual([row[-1] for row in ways],gates)
        self.assertEqual([row[1:3] for row in ways],[[43.5,14.],[42.,14.75]])
        maid=self.city["#12#"]
        expected=maid["reqs0"]+maid["page"][2]["reqs"]
        self.assertEqual(gates[0],[[q["lvar"],q["op"],q["rvar"]] for q in expected])
        self.assertEqual(ways[0][3:5],[1.,.5])
        for done,mid,x,z in (("G618","M285",43.5,14.),("G627","M285",45.5,11.5),("G622","M286",23.,8.5)):
            beat=next(json.loads(s.strip().rstrip(",")) for s in mk.splitlines()
                      if s.strip().startswith('["'+mid+'"') and '[["'+done+'",' in s)
            self.assertEqual(beat[:3],[mid,x,z])
            self.assertIn(["G1730","==",False],beat[3])
        self.assertEqual(gates[1],[["G1730","==",True],["G1732","==",False]])


def run(case,steps,flags=FULL,answer="1",save=False,seed=None):
    name="wicket_"+case
    steps=[s.replace("@case",name) for s in steps]
    target=Path("tmp")/("wicket_"+uuid.uuid4().hex+".bin")
    start,x,z,party="M285",84,24,"P102"
    args=["clock "+{"pending":"0.82","old":"12.35"}.get(case,"23.82")]
    slot=None
    if seed:
        prev,mid=seed
        source=prev if prev=="lake_both" else "wicket_"+prev
        data=(OUT/source/"state.bin").read_bytes()
        start,x,z,party,flags="M903",17,11,"","G000"
        steps=[f"untilmap {mid} 28000",*steps]
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:])
        with slot.open("xb") as f:f.write(data)
    try:
        if save:args.append(f"wicketsave {target.as_posix()} {steps.count(CHECK)}")
        _,late=playbot._launch(name,start,x,z,steps+["wait 660"],vars_=flags,choice=answer,lv="51",
                                party=party,lead="P104",hidden=True,quiet=True,fast=True,secs=220,extra=args)
        src=Path(playbot.TOOL)/target
        if save and src.exists():
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
            src.unlink()
        assert not late,case
    finally:
        if slot and slot.exists() and slot.read_bytes()==data:slot.unlink()
    verify(case)


def engine(k):
    if k=="closed":return run(k,START+DOOR+LOCK,NIGHT+",G639",save=True)
    if k=="tell":return run(k,START+MAID,answer="0",seed=("closed","M285"))
    if k=="quiet":return run(k,START+MAID,NIGHT)
    if k=="active":
        return run(k,START+MAID[:5]+["wait 3800",CHECK]+IN,OLD)
    if k=="first":return run(k,START+IN,OLD,save=True)
    if k=="leave":return run(k,START+OUTSIDE,save=True,seed=("first","M286"))
    if k=="back":return run(k,START+IN+PROOF,save=True,seed=("leave","M285"))
    if k=="frost":return run(k,START+PROOF+OUTSIDE,save=True,seed=("back","M286"))
    if k=="repeat":return run(k,START+IN+PROOF+OUTSIDE,seed=("frost","M285"))
    if k=="old":return run(k,START+IN+PROOF+OUTSIDE)
    if k=="called":return run(k,START+DOOR+LOCK,FULL+",G1732")
    if k=="pending":return run(k,START+IN+PROOF+OUTSIDE,FULL.replace("G1717,G1718","G1758,G1759"))
    if k=="saved":
        return run(k,START+["goto 95 25.5 6200","goto 84 25.5 10100"]+IN+PROOF+OUTSIDE,seed=("lake_both","M285"))
    raise KeyError(k)


def verify(case):
    log=(OUT/("wicket_"+case)/"log.txt").read_text(errors="replace")
    rows=[r.split() for r in re.findall(r"\[WICKET\] (.*)",log)]
    assert rows and "BOT finished" in log and not any(k in log for k in [
        "NOT set","NOT reached","BOT STUCK","BOT jump","BOT detour"," threw ","AN ERROR",
        "Exception in thread","EventRunner ERROR","runtime error","compile error"]),case
    from itertools import groupby
    hops=" ".join(k for k,_ in groupby(r[0] for r in rows))
    expected={"active":"M285 M286","first":"M285 M286","leave":"M286 M285","back":"M285 M286","frost":"M286 M285",
              "repeat":"M285 M286 M285","old":"M285 M286 M285",
              "saved":"M285 M286 M285","pending":"M285 M286 M285"}.get(case,"M285")
    assert hops==expected,(case,hops)
    if case in ("closed","first","leave","back","frost"):
        assert "[WICKET-SAVE] "+rows[-1][0] in log
    if case in ("tell","leave","back","frost","repeat","saved"):
        assert "LOADSAVE done on "+rows[0][0] in log
    visible=re.findall(r"\[WICKET-MAID\] (\d)",log)
    if case in ("closed","tell","quiet"):
        assert visible[0]=="1",visible
    else:
        assert visible==["0"]*sum(r[0]=="M285" for r in rows),visible
        assert "Haruki can't sleep. Midnight." not in log
    if case in ("saved","pending"):
        pending=re.findall(r"\[WICKET-LEADS\] (\w+) (\d+)",log)
        assert len(pending)==len(rows) and all(flags=="1100" for _,flags in pending),pending
        assert all(r[3:6]==["M285","45.40","7.25"] for r in rows if r[0]=="M285"),rows
    if case not in ("tell","quiet"):
        hours=[24*int(d)+float(t) for d,t in re.findall(r"\[WICKET-TIME\] (\d+) ([\d.]+)",log)]
        assert len(hours)==len(rows) and hours==sorted(hours) and hours[-1]-hours[0]<1.,hours
        if case in ("leave","back","frost","repeat"):
            before={"leave":"first","back":"leave","frost":"back","repeat":"frost"}[case]
            prev=(OUT/("wicket_"+before)/"log.txt").read_text(errors="replace")
            d,t=re.findall(r"\[WICKET-TIME\] (\d+) ([\d.]+)",prev)[-1]
            assert 0.<=hours[0]-(24*int(d)+float(t))<.50,(d,t,hours)
        if case=="pending":assert 0.<hours[0]<1.,hours
        if case=="old":assert 12.<hours[0]<13.,hours
    if case in ("tell","quiet"):
        assert rows[0][1]==("000010" if case=="tell" else "000000"),rows
        assert "BOT MAP M286" in log and 'hour: the story says 0.0' in log
        assert "hour: M285 live 8.30" in log and log.count('Hello, little Void.')==1
        assert rows[-1][1][2:5]==("111" if case=="tell" else "101") and rows[-1][2]=="76",rows
    else:
        assert "hour: the story says 0.0" not in log
        assert all(r[1][:5]==rows[0][1][:5] and r[2]==rows[0][2] and r[-2]=="0" for r in rows),rows
        team=re.findall(r"\[WICKET-TEAM\] (.*)",log)
        assert len(team)==len(rows) and len(set(team))==1 and "P104" in team[0] and "P102" in team[0],team
        for r in rows:
            if r[0]!="M285":continue
            assert r[-1]==("0.00" if case in ("called","closed") else "1.00"),r
            if case not in ("closed","called","pending","saved") and r[1][-1]=="0":
                assert r[3:6]==["M286","19.00","8.50"],r
                assert 41.52<=float(r[6])<=42.48 and 14.22<=float(r[7])<=15.28,r
    if case in ("called","closed"):
        assert "BOT MAP M286" not in log and "The snow garden is closed." in log
    assert log.count("(Added to the court record.)")==int(case in ("back","old","saved","pending"))
    assert rows[-1][1][-1]==str(int(case in ("back","old","frost","repeat","pending","saved")))
    if case in ("frost","repeat"):assert "already in the record." in log
    print(case,"PASS",hops,rows[0][1],rows[-1][1])


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in CASES if sys.argv[2]=="all" else sys.argv[2:]:
            (engine if sys.argv[1]=="--engine" else verify)(k)
    else:
        unittest.main()
