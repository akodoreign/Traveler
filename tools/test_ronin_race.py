"""Sayo's toll, Oracle routes and save at the last lantern. --engine LABEL CASE ..."""
import re
import json
import unittest
from copy import deepcopy
import sys
import uuid
from pathlib import Path

import lion_toll as checkpoint
from test_ronin_route import OUT, TRACE, CHAPTER4, STORY, PROJECT, walk

WATCH="vars G1144 G1145 G1146 G1147 G1148 G1149 G1150 G1151 G1152 G1154 G1158 G1398 G1227"
ROSTER="P107,P104,P102,P106,P100,P103,P105,P101"


LION="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
ROUTES={
    # Each chosen side and the actual number of remaining fights.
    "pilgrim":(0,3,""),"cliff":(1,5,",G1136"),
    "friends":(0,2,",G1112"),"priest":(1,4,",G1137"),
    "allies":(0,2,",G1112,G1137,G1136"),
}
TOLL=("papers","decline","short","old","pay","guards")
GATE=("bypass","closed","north","barrier","other","outside","through","late","return","visitor","west","start")
NORTH=STORY+",G1039=1,G1068,G1960,G1962,G1965,G1071,G1093,G1072,G1074,G1075,G1078,G1094"


class OracleRace(unittest.TestCase):
    def test_projection(self):
        import gen_maps as gm
        import oracle_race as route
        shipped=json.loads((PROJECT/"data/map.json").read_bytes())
        for mid,event in (("M439","#5#"),("M442","#9#")):
            for fresh in (False,True):
                room=deepcopy({"event":gm.make(mid)[1].ev} if fresh else shipped[mid])
                clean=room if fresh else route.original(room,mid)
                before=json.dumps(clean)
                route.stage({mid:room})
                once=json.dumps(room)
                route.stage({mid:room})
                self.assertEqual(once,json.dumps(room))
                self.assertEqual(before,json.dumps(route.original(room,mid)))
                self.assertNotEqual(once,before)
                if not fresh:
                    self.assertEqual(room,shipped[mid])
                    self.assertEqual([k for k,c in room["event"].items() if c!=clean["event"][k]],[event])

    def test_road_counts_and_turnback(self):
        from itertools import product
        rooms=json.loads((PROJECT/"data/map.json").read_bytes())
        def event(mid,id,idx=0):
            return rooms[f"M{mid}"]["event"][f"#{id}#"]["page"][idx]["cmdblock"]
        def play(rows,flags,seen,side):
            for c in rows:
                if c["cmd"]=="cmd_if":
                    take=all(flags.get(i["lvar"],False)==i["rvar"] for i in c["reqs"])
                    if take or len(c["cmdblocks"])>1:play(c["cmdblocks"][int(not take)],flags,seen,side)
                elif c["cmd"]=="cmd_compute":flags[c["lvar"]]=c["rvar"]
                elif c["cmd"]=="cmd_choices":
                    if c["cmdblocks"][0] and c["cmdblocks"][0][0].get("lvar")=="G1144":
                        seen.append(c[f"text{side}"])
                        play(c["cmdblocks"][side],flags,seen,side)
                elif c["cmd"]=="cmd_battle1":seen.append(c["gid"])
                elif c["cmd"]=="cmd_move":seen.append("back")

        def selected(flags):
            # Mirror RPGEvent.selectPage(), which starts at the last page.
            return next(p["cmdblock"] for p in reversed(rooms["M442"]["event"]["#9#"]["page"])
                        if all(flags.get(r["lvar"],False)==r["rvar"] for r in (p.get("reqs") or [])))
        for side,key,allies,healed in product((0,1),repeat=4):
            flags=dict(G1137=key,G1112=allies,G1136=healed)
            seen=[]
            play(event(439,5,1),flags,seen,side)
            self.assertEqual(flags["G1144"],1+side)
            self.assertTrue(flags["G1145"])
            for id in (9,10):play(event(441,id),flags,seen,side)
            for id in (5,6,7):play(event(442,id),flags,seen,side)
            label,*fights=seen
            self.assertEqual(fights[:2],[147,148])
            self.assertIn(f"({len(fights)} fights before the lantern)",label)
            play(selected(flags),flags,seen,side)
            self.assertTrue(flags["G1151"])
            self.assertNotIn("back",seen)
        for visited,done in product((False,True),repeat=2):
            flags=dict(G1144=2,G1148=True,G1149=visited,G1151=done,G1227=172)
            before=flags.copy()
            seen=[]
            play(selected(flags),flags,seen,1)
            self.assertEqual(flags,before)
            self.assertEqual(seen,[] if done else ["back"])


class LionToll(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.installed=json.loads((PROJECT/"data/map.json").read_bytes())["M429"]["event"]

    def test_fresh_installed_and_twice(self):
        import gen_maps as gm
        for fresh in (True,False):
            room=deepcopy(gm.make("M429")[1].ev if fresh else self.installed)
            other=deepcopy(self.installed)
            data={"M429":{"event":room},"M430":{"event":other}}
            before=deepcopy(room)
            checkpoint.stage(data)
            once=json.dumps(data)
            checkpoint.stage(data)
            self.assertEqual(once,json.dumps(data))
            self.assertEqual(other,self.installed)
            changed={k for k in room if room[k]!=before[k]}
            if fresh:
                self.assertEqual(changed,{"#2#","#4#","#5#","#6#","#7#","#8#","#9#","#85#"})
            else:
                self.assertFalse(changed)
            # The stock portal variables still provide the transfer.
            door=room["#85#"]
            page=room["#4#"]["page"][1]
            self.assertEqual(page["reqs"],page["cmdblock"][0]["reqs"])
            self.assertIn(dict(lvar="G1078",op="==",rvar=True),page["reqs"])
            for key in ("#5#","#6#","#7#","#8#","#9#"):
                self.assertIn(dict(lvar="G1094",op="==",rvar=True),room[key]["reqs0"])
            self.assertIn(dict(lvar="G1094",op="==",rvar=True),room["#2#"]["page"][0]["reqs"])
            self.assertEqual(3,len(room["#2#"]["page"]))
            self.assertEqual(door["dest"],dict(mapid="M430",evid=1))
            self.assertEqual(door["page"][0]["wvarmap"],dict(W="dest",X="wipe",Y="remap",Z="back"))
            for key in ("#8#","#9#"):
                original=[c for c in walk(before[key]["page"][0]["cmdblock"]) if c["cmd"]=="cmd_showmsg"]
                self.assertEqual([c for c in walk(room[key]["page"][0]["cmdblock"]) if c["cmd"]=="cmd_showmsg"],original)

    def test_entry_and_retry(self):
        def execute(rows,flags,pick,out):
            for c in rows:
                op=c["cmd"]
                if op=="cmd_if":
                    ok=all((flags.get(r["lvar"],False)==r["rvar"] if r["op"]=="==" else
                            flags[r["lvar"]]>=r["rvar"]) for r in c["reqs"])
                    i=int(not ok)
                    if i<len(c["cmdblocks"]):execute(c["cmdblocks"][i],flags,pick,out)
                elif op=="cmd_compute":flags[c["lvar"]]=c["rvar"]
                elif op=="cmd_choices":execute(c["cmdblocks"][pick],flags,pick,out)
                elif op=="cmd_moneyop":flags["MONEY"]-=c["amount"]
                elif op=="cmd_move":out.append("back")
                elif op=="cmd_battle1":out.append(c["gid"])
                elif c.get("text")==checkpoint.GOAL:out.append("north")

        for gate in ("#8#","#9#"):
            rows=self.installed[gate]["page"][0]["cmdblock"]
            for old in (207,158,146):
                for writ,pick,cash,remains,expected in (
                    (True,2,10,10,["north"]), (False,0,300,0,["north"]),
                    (False,1,17,17,[142,"north"]), (False,2,300,300,["back"]),
                    (False,0,299,299,["back"])):
                    flags=dict(MONEY=cash,G1094=True,G1065=writ,G1227=old,G1131=gate=="#9#")
                    out=[]
                    execute(rows,flags,pick,out)
                    self.assertEqual((out,flags["MONEY"]),(expected,remains))
                    self.assertEqual(flags["G1227"],158 if "north" in out else 207 if old==158 else old)
                    self.assertTrue(flags["G1131"])
                    self.assertEqual(bool(flags.get("G1095")),writ)
                    self.assertEqual(bool(flags.get("G1096")),not writ and "north" in out)

    def test_raw_and_shipped_objective_pass(self):
        import gen_maps as gm
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        registry=(Path(gm.HERE)/"_objectives.json").read_bytes()
        raw=gm.make("M429")[1].ev
        with TemporaryDirectory() as tmp, patch.object(gm,"PROJ",tmp),patch.object(gm,"HERE",tmp):
            (Path(tmp)/"plugin"/"rokugan").mkdir(parents=True)
            table=Path(tmp)/"_objectives.json"
            table.write_bytes(registry)
            for data in (raw,deepcopy(self.installed)):
                maps={"M429":{"event":data}}
                checkpoint.stage(maps)
                gm.objective_pass(maps)
                staged=deepcopy(data)
                checkpoint.stage(maps)
                gm.objective_pass(maps)
                self.assertEqual(data,staged)
                self.assertEqual(json.loads(registry),json.loads(table.read_bytes()))
                for key in ("#4#","#8#","#9#"):
                    index=1 if key=="#4#" else 0
                    def objectives(event):
                        return [c["rvar"] for c in walk(event[key]["page"][index]["cmdblock"])
                                if c.get("lvar")=="G1227" and c.get("desc")=="RT objective"]
                    self.assertEqual(objectives(data),objectives(self.installed))
                    self.assertEqual(objectives(data),[207 if key=="#4#" else 158])

    def test_portal_and_marker_agree(self):
        row=self.installed["#85#"]["page"][0]["cmdblock"][0]
        self.assertEqual(row["cmdblocks"][0],self.installed["#2#"]["page"][0]["cmdblock"])
        self.assertEqual(row["cmdblocks"][0][-1],checkpoint.repair_objective())
        self.assertEqual([c["cmd"] for c in row["cmdblocks"][0]],["cmd_showmsg","cmd_move","cmd_if"])
        self.assertEqual(len(row["cmdblocks"][1]),1)
        self.assertEqual(row["cmdblocks"][1][0]["cmd"],"cmd_mapmove")
        marker=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        intro,=[s for s in marker.splitlines() if s.startswith('\t["M429", 16.0, 9.5, ')]
        self.assertEqual(json.loads(intro.strip().rstrip(","))[3],[
            [r["lvar"],r["op"],r["rvar"]] for r in self.installed["#4#"]["page"][1]["reqs"]])
        line,=[s for s in marker.splitlines() if s.startswith('\t["M429", 33.0, 9.5, ')]
        beat=json.loads(line.strip().rstrip(","))
        final=[json.loads(intro.strip().rstrip(",")),beat]
        probe=[["M429",16.,9.5,[["G1094","==",False]]],
               ["M429",33.,9.5,[["G1094","==",True]]]]
        untouched=["M430",16.,9.5,[["G1094","==",True]]]
        probe.append(deepcopy(untouched))
        for _ in range(2):
            checkpoint.markers(probe)
            self.assertEqual(probe,final+[untouched])
        self.assertNotEqual(beat[3][0][0],"G1094")
        self.assertCountEqual(beat[3],[[r["lvar"],r["op"],r["rvar"]] for r in row["reqs"]])
        for flag in (None,*checkpoint.WON,*checkpoint.LATER):
            for started in (True,False):
                flags={flag:True,"G1094":started}
                denial=started and not flag
                self.assertEqual(all(flags.get(k,False)==v for k,op,v in beat[3]),denial)
                for repeat in (False,True):
                    flags["G1131"]=repeat
                    def active(rules):
                        return all(flags.get(r["lvar"],False)==r["rvar"] for r in rules)
                    barrier=next((i for i,p in reversed(list(enumerate(self.installed["#2#"]["page"])))
                                  if active(p["reqs"])),None)
                    self.assertEqual(barrier==0,denial)
                    for child in ("#5#","#6#","#7#","#8#","#9#"):
                        self.assertEqual(active(self.installed[child]["reqs0"]),denial and (child!="#9#" or repeat))


def gate(case):
    flags=NORTH+",G1131,G1227=158"
    if case in ("other","outside"):flags=flags.replace("G1227=158","G1227=146")
    if case=="through":flags+=",G1096"
    if case=="late":flags+=",G1097,G1113"
    if case=="return":flags=flags.replace("G1227=158","G1097,G1227=159")
    if case=="start":
        flags=NORTH.replace(",G1094","")+",G1227=157"
        path=["warp M424 29 18","wait 6392","hold up 191","wait 547","face 29 22",
              "wait 521","pos","hold z 159","untilmap M429 23250","wait 4712",LION,
              "goto 59 19 7267","wait 1260",LION,"hold right 1123","wait 3607"]
    elif case in ("return","visitor","west"):
        if case!="return":flags="G444,G1227=146"
        path=["warp M430 9 29","wait 4367","goto 1 30 7293","wait 4768","pos",TRACE,LION]
        if case=="visitor":
            path+=["goto 146 21 4721","pos","goto 162 25 5571","wait 5241"]
        elif case in ("return","west"):
            path+=["hold left 449","wait 1327","pos","goto 130 24 3735","goto 98 23.5 6725",
                   "goto 77 24 6038","goto 66 19 4771","wait 1203",LION,"goto 58 21 4524",
                   "goto 32 19 6810","wait 4325"]
    elif case=="bypass":
        path=["warp M429 60 19","wait 4464",LION,"goto 60 24 1735","goto 83 24 7614",
              "goto 121 21.5 7916","goto 136 22 4662","pos","goto 146 21 4318","goto 154 23 3824",
              "pos","hold right 908","wait 4346"]
    elif case=="north":
        # A continuous 'goto' after the pushback deliberately reapproaches
        # the portal. Use one directional hold to measure a single entry.
        path=["warp M429 162 30","wait 4153",LION,"hold down 478","wait 5123"]
    elif case in ("closed","outside"):
        path=["warp M429 154 23","wait 4251",LION,"hold right 764","wait 4361"]
    elif case in ("barrier","other"):
        path=["warp M429 125 19","wait 4153",LION,"hold right 771","wait 3611"]
    else:
        path=["warp M429 154 23","wait 4251",LION,"goto 162 25 4267","wait 5638"]
    return flags,path+["vars G1094 G1095 G1096 G1097 G1131 G1227",LION]


def toll(case):
    flags=NORTH+",G1227=207"
    if case=="old":
        flags=flags.replace("G1227=207","G1227=158,G1131")
    if case=="papers":
        flags+=",G1065"
    choice=dict(papers="0",decline="2,0",short="0,2",old="0",pay="0",guards="1")[case]
    opening=["warp M429 60 19","wait 4321",LION,"hold right 768","wait 3502","untilmap M429 72700","wait 1349",LION]
    if case in ("decline","short"):
        opening+=["hold left 574","wait 914","hold right 1460","wait 3876",LION]
    if case in ("pay","papers","guards"):
        # Keep the actual awarded pass. Approach the relocated eastern exit
        # without reseeding any quest state, and wait for the village arrival.
        opening+=["warp M429 154 23","wait 3691","goto 162 25 4881","wait 5829",
                  "vars G1094 G1095 G1096 G1097 G1131 G1227"]
        choice="1" if case=="papers" else choice+",1"
    return flags,choice,opening,"money "+{"short":"299","old":"300"}.get(case,"517")


def verify_toll(log,case):
    rows=re.findall(r"^\[LION-TOLL\] (.+)$",log,re.M)
    print(case,rows,flush=True)
    assert len(rows)==(3 if case in ("decline","short") else 2)
    assert all(" C1 " in row for row in rows)
    assert "E0 V111" in rows[0]
    assert "M429 33.00 9.50" in rows[0]
    if case in ("decline","short"):
        assert log.count("Papers. Wave-folk")==2
        assert " G100 " in rows[1] and " E0 V111 " in rows[1]
        assert "M429 33.00 9.50" in rows[1] and " O207 " in rows[1]
    if case=="short":
        assert " G100 Z299 E0 V111 " in rows[-1] and "Then go round. Or go home." in log
        assert "Village of the Wounded Lion, north" not in log
    else:
        if case in ("pay","papers","guards"):
            assert "BOT done M430" in log and "BOT var G1097 = true" in log
            assert "BOT var G1227 = 159" in log and "The Lion checkpoint first." not in log
        assert " O158 " in rows[-1]
        assert log.count("Village of the Wounded Lion, north")==1
        if case=="papers":
            assert " G110 Z517 E1 V000 " in rows[-1]
        elif case=="guards":
            assert " G101 " in rows[-1] and " E2 V000 " in rows[-1] and "Spears!" in log
        else:
            balance=0 if case=="old" else 217
            assert f" G101 Z{balance} E2 V000 " in rows[-1] and log.count("Wave-folk money.")==1
    assert log.count("BOT MAP M89")==int(case=="guards")


def run(label,case):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    tag=f"crater_{label}_{case}"
    flags=CHAPTER4+",G1039=1,G1092=4,G1133=7"
    lead,party="P107",""
    choice="1"
    args=[tag,"encinc 0","clock 4.3","clockspeed 0"]
    steps=["wait 3276",TRACE]
    slot=None
    snap=Path("tmp")/("crater_"+uuid.uuid4().hex+".bin")
    if case in GATE:
        if case in ("visitor","west"):lead="P103"
        if case=="start":choice="0,2"
        flags,path=gate(case)
        steps+=path
    elif case in TOLL:
        flags,choice,opening,money=toll(case)
        steps+=opening
        args+=[money]
    elif case in ROUTES:
        side,_,more=ROUTES[case]
        flags+=more
        choice=str(side)
        steps+=["warp M439 70.2 19","wait 6513","hold up 212","wait 629","face 70 23","wait 543","pos",
                "hold z 151","until G1145 28700","untilmap M441 32826","wait 1481",WATCH]
        if case in ("pilgrim","cliff"):
            for x,var in [(47,"G1146"),(85,"G1147")]:
                steps+=[f"warp M441 {x} 19","wait 3356","hold right 1037",f"until {var} 15721",
                        "wait 1942","untilmap M441 75621","wait 1320",WATCH,TRACE]
    elif case in ("skirt","back","turn","legacy","second"):
        flags+=",G1144=2,G1145,G1146,G1147,G1148,G1227="+("173" if case=="legacy" else "172")
        if case=="turn":flags+=",G1137"
        if case=="legacy":flags+=",G1151"
        if case=="second":flags+=",G1149"
        steps+=["warp M442 66 19","wait 3421","goto 66 26 3267","goto 87 26 4458",
                "goto 110 26 5291","goto 112 19 3682","wait 582","hold right 1036","wait 4143",LION,WATCH]
        if case in ("turn","back"):
            steps+=["goto 113 26 4234","goto 87 26 5749","goto 87 19 4357","wait 553","hold left 1489",
                    "until G1149 12124","wait 2731","untilmap M442 71622","wait 1777",LION,WATCH,
                    "hold right 2865","until G1150 12773","wait 4271","untilmap M442 71570","wait 2062",LION,WATCH,
                    "goto 112 19 4587","wait 587","hold right 1063","until G1151 16615","wait 4367",LION,WATCH]
    elif case=="resume":
        raw=(OUT/f"crater_{label}_lantern"/"state.bin").read_bytes()
        assert len(raw)>1024
        saves=Path(playbot.TOOL)/"savedata"
        slot=next(saves/f"save{n:03d}.bin" for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
        args+=["loadsave "+slot.stem[4:]]
        flags,lead="G000",""
        steps=["untilmap M442 45212","wait 11752","pos",TRACE,LION,WATCH,"hold right 2645","pos","until G1152 15163",
               "untilmap M443 122000","wait 5532","hold right 2214","pos","until G1154 21233",
               "untilmap M438 42914","wait 5398",TRACE,WATCH]
    else:
        route=2 if case in ("key","ledge") else 1
        flags+=f",G1144={route},G1145,G1146,G1147"
        if case=="rescue":
            flags+=",G1136,G1112"
        elif case=="key":
            flags+=",G1137"
        elif case=="lantern":
            args+=["roninsave "+snap.as_posix()]
            flags+=",G1137,G1363"
            lead,*others=ROSTER.split(",")
            party=",".join(others)
            choice="0"
        elif case!="ledge":raise ValueError(case)
        pairs=[(49,"G1148")]
        if route==2:
            pairs+=[(71,"G1149"),(93,"G1150")]
        pairs+=[(113,"G1151")]
        for x,var in pairs:
            steps+=[f"warp M442 {x} 19","wait 3410","hold right 719",f"until {var} 14620",
                    "wait 2351","untilmap M442 73000","wait 1047",TRACE,WATCH]
    steps+=["pos","shot "+tag+"_end","wait 365"]
    if slot:
        with slot.open("xb") as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,"M903",27,22,steps,lead=lead,party=party,lv="85",vars_=flags,
                               choice=choice,extra=args,hidden=True,laptop=True,quiet=True,fast=True,secs=288)
        assert not late
        if case=="lantern":
            path=Path(playbot.TOOL)/snap
            payload=path.read_bytes()
            assert len(payload)>1024
            (OUT/tag/"state.bin").write_bytes(payload)
            path.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()


def verify(label,case):
    tag=f"crater_{label}_{case}"
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"NOT reached|NOT set|AN ERROR|ERROR EventRunner|EventRunner ERROR|BOT evalf .* threw|compile error|Exception in thread",log)
    if case in GATE:
        expected="M429" if case in ("bypass","closed","north","barrier","other","outside","return","west","start") else "M430"
        assert "BOT done "+expected in log
        if case in ("return","west"):
            assert "BOT at M429 32." in log or "BOT at M429 31." in log
            assert "Papers. Wave-folk" not in log and "The Lion checkpoint first." not in log
            assert "CHAPTER 3 - The Village of the Wounded Lion." not in log
            assert " E-1 V000 C1 " in log
            if case=="return":assert "BOT var G1227 = 159" in log
        if case=="start":
            assert "Take it. (Chapter 3:" in log and log.count("CHAPTER 3 - The Village of the Wounded Lion.")==1
            assert "BOT var G1094 = true" in log and "BOT var G1227 = 207" in log
            assert "O207 G000 Z100 E0 V111 C1 M429 33.00 9.50" in log
            assert log.count("Papers. Wave-folk")==1 and "G100 Z100 E0 V111 C1 M429 33.00 9.50" in log
        elif case in ("visitor","west"):
            assert "BOT MAP M429" in log and "BOT var G1094 = false" in log
            assert "BOT var G1227 = 146" in log and "The Lion checkpoint first." not in log
            assert "BOT var G1131 = false" in log
        elif case in ("bypass","closed","north","barrier","other","outside"):
            assert "BOT var G1097 = false" in log and log.count("The Lion checkpoint first.")==1
            assert "M429 33.00 9.50" in log
            assert "CHOICE " not in log
            if case in ("other","outside"):
                assert log.count("O146 G100")>=2 and "BOT var G1227 = 146" in log
            else:
                assert "BOT var G1227 = 207" in log and "O158 G100" in log and "O207 G100" in log
        else:
            assert "BOT var G1097 = true" in log
    elif case in TOLL:
        verify_toll(log,case)
    elif case in ROUTES:
        side,total,_=ROUTES[case]
        assert f"BOT var G1144 = {side+1}" in log and "BOT var G1145 = true" in log
        way="Cliff path" if side else "Pilgrim road"
        assert log.count(f"CHOICE {side}: {way} ({total} fights before the lantern)")==1
        if case in ("pilgrim","cliff"):
            assert "BOT var G1147 = true" in log and log.count("BOT MAP M895")==2
        else:
            assert "BOT var G1146 = false" in log and "BOT done M441" in log
    elif case in ("skirt","turn","back","legacy","second"):
        rows=re.findall(r"^\[LANTERN\] (.+)$",log,re.M)
        print(case,rows,flush=True)
        assert rows and all("C1" in s for s in rows)
        assert log.count("They are still behind you.")==int(case!="legacy")
        if case=="legacy":
            assert "G001 O173 C1 M442 65.00 9.50" in rows[0]
            assert float(rows[0].split()[0])>=57.88
        else:
            marker="G100 O172 C1 M442 50.00 9.50" if case=="second" else "G000 O172 C1 M442 39.00 9.50"
            assert marker in rows[0]
            assert float(rows[0].split()[0])<57.88 and "BOT var G1151 = false" in log
        if case in ("turn","back"):
            assert len(rows)==4 and "G100 O172 C1 M442 50.00 9.50" in rows[1]
            assert "G110 O172 C1 M442 60.00 9.50" in rows[2]
            assert "G111 O173 C1 M442 65.00 9.50" in rows[3]
            assert log.count("BOT MAP M896")== (1 if case=="turn" else 2)
            assert log.count("WAIT FOR US!")==1
            assert ("the old priest's key" in log)==(case=="turn")
        else:
            assert "WAIT FOR US!" not in log and "BOT MAP M896" not in log
    elif case=="resume":
        assert "Resume scene 1173 on M442 after save" in log and ROSTER in log
        assert "G011 O173 C1 M442 65.00 9.50" in log and "BOT done M438" in log
        assert "BOT var G1152 = true" in log and "BOT var G1154 = true" in log and "BOT var G1227 = 227" in log
        assert log.count("BOT MAP M896")==1 and log.count("Got the Naga Pearl.")==1
        assert "WAIT FOR US!" not in log and "BOT var G1398 = 0" in log
    else:
        assert "BOT var G1151 = true" in log and "BOT var G1398 = 0" in log
        assert "WAIT FOR US!" in log and "the crater, at the top." in log
        assert log.count("BOT MAP M896")==dict(rescue=0,lantern=0,key=2,ledge=3)[case]
        assert ("the old priest's key" in log)==(case in ["key","lantern"])
        if case=="rescue":
            assert "crowd on the pilgrim road parts" in log and "Thank you for the ropes!" in log
        if case=="lantern":
            assert "[RONIN-SAVED] M442 1173" in log and ROSTER in log
    print(tag,"passed",flush=True)


if __name__=="__main__":
    if len(sys.argv)==1:unittest.main()
    if len(sys.argv)<4 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Usage: --engine/--verify LABEL CASE ...")
    failures=[]
    for case in sys.argv[3:]:
        if sys.argv[1]=="--engine":run(sys.argv[2],case)
        try:
            verify(sys.argv[2],case)
        except AssertionError as e:
            import traceback
            traceback.print_exc()
            failures.append(case)
    if failures:raise SystemExit("Failed: "+", ".join(failures))
