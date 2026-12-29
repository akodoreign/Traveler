"""Kamatori native checkpoints. Launch --engine all in order.

tea wolves pray paytea ume sick jar pinch drink payume noon cold home paylamp former legacy decline unsure later supper missed afternoon midnight stay visit walkaway late bridge tracked out back walkpast sideout medleave overdue required
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import kamatori as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def read_result(case):
    log=(OUT/("kama_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[KAMA\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",len(rows),*rows[-1])
    return rows,log


def run(case, steps, x, z, start, flags, save=None,
        extra=(), choice="0,0", party="", hour=15, lead="P104", lv="15"):
    import playbot
    name = "kama_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("bank_" + uuid.uuid4().hex + ".bin")
    args = ["kamatrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"kamasave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=164)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[KAMA-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M251", choice="0,0", extras=()):

    import playbot
    payload = (OUT / ("kama_" + seed) / "state.bin").read_bytes()
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, [f"untilmap {mid} 28000", "wait 5610", CHECK, *steps],
                        17, 11, "M903", "G000", save=save, extra=["loadsave " + dest.stem[4:],"tank",*extras], party="", choice=choice)
        assert "LOADSAVE done on " in log and rows[0][0]==mid,(case,mid)
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()


OPEN="G585,G1661,G597,G598,G600,G601,G602,G603,G604,G2514,G472,G471"
WOLVES=OPEN+",G2547"
UME=WOLVES+",G2548,G2549"
SICK=UME+",G2550"
LAMP=SICK+",G2551,G2552"
COLD=LAMP+",G2553"
PAID=COLD+",G2554"
def engine(case):
    def start(x,z,flags,steps,mid="M252",save=None,choice="0,0",hour=15,lv="17",extra=()):
        return run(case,[CHECK,*steps],x=x,z=z,flags=flags,start=mid,party="P131",lead="P104",extra=["tank",*extra],
                   choice=choice,save=save,hour=hour,lv=lv)
    def talk(x,z):
        if z==8:
            # Counters are solid. Turn toward the shopkeeper and ask across
            # the counter, without trying to walk into the shopkeeper.
            return ["wait 1240","shot @name_enter",f"face {x} {z}","wait 260","hold z 138"]
        return ["wait 800","shot @name_enter",f"talkto {x} {z}"]
    def got(flag,ms=16700):
        return ["until "+flag+" "+str(ms),"wait 1520",CHECK,"shot @name_after"]
    def stall(x,flag):
        return [*talk(x,8),*got(flag)]
    def fight(x,flag,flags):
        return start(x-7,20,flags,[f"goto {x} 20 9800",f"goto {x} 25 7400",*got(flag,68400)],"M251",flag)
    def claim(x,z,flag):
        return [f"goto {x} {z-2.4} 12700",*talk(x,z),*got(flag)]
    def again(x):
        return [*talk(x,8),"wait 3600",CHECK]
    if case=="required": return start(52,5.5,OPEN.replace(",G2514","")+",G1227=46",stall(52,"G2547"),lv="15")
    if case=="tea": return start(52,5.5,OPEN,stall(52,"G2547"))
    if case=="wolves": return fight(118,"G1781",WOLVES+",G1244=309")
    if case=="pray": return reload_game("wolves",case,claim(118,27,"G2548"),mid="M251")
    if case=="paytea": return start(52,5.5,WOLVES+",G2548,G1244=309",[*stall(52,"G2549"),*again(52)])
    if case=="ume": return start(66,5.5,UME,stall(66,"G2550"))
    if case=="sick": return fight(84,"G1782",SICK+",G1244=310")
    if case=="jar": return reload_game("sick",case,claim(86,27,"G1783"),mid="M251",save="G1783")
    if case=="pinch": return reload_game("jar",case,claim(82,25,"G2551"),mid="M251",save="G2551")
    if case=="drink": return reload_game("pinch",case,[*talk(82,26),*got("G1785")],mid="M251")
    if case=="payume": return start(66,5.5,SICK+",G2551,G1244=310",[*stall(66,"G1787"),*again(66)])
    if case=="noon": return start(46,5.5,LAMP,stall(46,"G2553"),hour=12)
    if case=="cold": return fight(50,"G1786",COLD+",G1244=311")
    if case=="home": return reload_game("cold",case,claim(50,27,"G2554"),mid="M251")
    if case=="paylamp": return start(46,5.5,PAID+",G1244=311",[*stall(46,"G2555"),*talk(46,8),"wait 6200",CHECK])
    if case=="former": return start(49,11,OPEN,["wait 2650",CHECK,"shot @name_street"],save="G604",hour=18)
    if case=="legacy": return reload_game("former",case,["shot @name_visible","goto 49 11 7700","goto 49 5.5 8700",
        "goto 52 5.5 7100",*stall(52,"G2547")],mid="M252")
    if case=="decline": return start(52,5.5,OPEN,[*talk(52,8),"wait 6220",CHECK],choice="1")
    if case=="unsure": return start(66,5.5,UME,[*talk(66,8),"wait 6900",CHECK],choice="1")
    if case=="later": return start(66,5.5,SICK+",G2551,G1244=310",[*stall(66,"G2552"),"wait 2200",CHECK],
                                  choice="1",save="G2552")
    if case=="supper": return reload_game("later",case,stall(66,"G1787"),mid="M252")
    if case=="missed": return start(46,5.5,LAMP,[*talk(46,8),"wait 2700",CHECK],hour=15,choice="1",save="G2552")
    if case=="afternoon": return reload_game("missed",case,stall(46,"G2553"),mid="M252")
    if case=="midnight": return start(46,5.5,LAMP,stall(46,"G2553"),hour=1)
    if case=="stay": return start(46,5.5,LAMP,[*talk(46,8),"wait 5500",CHECK],hour=12,choice="1")
    if case=="visit": return start(46,5.5,PAID+",G2555",[*talk(46,8),"wait 5900",CHECK],hour=18)
    if case=="walkaway": return start(46,5.5,PAID+",G2555",[*talk(46,8),"wait 2400","goto 37 5 7500",CHECK],
                                     hour=23,choice="1")
    if case=="late": return start(46,5.5,PAID+",G2555",[*talk(46,8),"wait 5800",CHECK],hour=23)
    if case=="bridge": return start(46,5.5,PAID.replace(",G2514","")+",G1227=46",stall(46,"G2555"),lv="4")
    if case=="tracked": return start(52,5.5,OPEN+",G613,G1268,G1244=106",stall(52,"G2547"))
    if case=="out": return reload_game("jar",case,[
        "goto 86 19 9700","goto 154 20 21100","hold right 2250","untilmap M252 28000",
        "wait 2660",CHECK,"shot @name_town"],save="G1783",mid="M251")
    if case=="back": return reload_game("out",case,[
        "goto 5 20 12900","hold left 2210","untilmap M251 28000","wait 2070",CHECK,
        "goto 82 20 22400",*claim(82,25,"G2551")],mid="M252")
    if case=="walkpast": return start(52,11,OPEN,["wait 1150","goto 52 9.7 7300","hold down 743",
        "wait 450",CHECK,"shot @name_stopped",*stall(52,"G2547")],hour=18)
    if case=="sideout": return start(52,5.5,WOLVES+",G2548,G613,G1268,G1244=106",stall(52,"G2549"))
    if case=="medleave": return reload_game("pinch",case,[*talk(82,26),"wait 2300",CHECK],mid="M251",choice="1")
    if case=="overdue": return start(81,24.4,SICK+",G1782,G1783,G1784=101,G2551",[*talk(82,26),*got("G1785")],
                                    mid="M251",hour=21)
    raise ValueError(case)

def check_crew(beat, log, count):
    crew = re.findall(r"\[KAMA-CREW\] " + beat + r" (\d+) ([\d.]+) ([\d.]+)", log)
    assert len(crew) == count, (beat, crew)
    seen = []
    for index, sx, sz in crew:
        x, z = float(sx), float(sz)
        if beat == "lift":
            # The sick man sits at (41, 13), just west of the boulder.
            assert (x-41)**2 + (z-13)**2 > .9**2, (index, x, z)
            assert z < 12.3, (index, x, z)
        else:
            assert x > 59.75 and 12.65 < z < 13.5, (index, x, z)
        assert all((x-u)**2 + (z-v)**2 > .7**2 for u, v in seen), crew
        seen.append((x,z))


def verify(case,rows,log):
    """Check actual game state, actors and shots rather than only bot exit."""
    assert len(rows)>=2 and all(row[2]=="-P104-P131" for row in rows),case
    before,end=rows[0],rows[-1]
    marks={
        "tea":1,"wolves":1,"pray":2,"paytea":3,"ume":4,"sick":4,"jar":4,"pinch":5,"drink":5,
        "payume":6,"noon":7,"cold":7,"home":8,"paylamp":9,"former":0,"legacy":1,"decline":0,
        "unsure":3,"later":6,"supper":6,"missed":6,"afternoon":7,"midnight":7,"stay":6,"visit":9,
        "walkaway":9,"late":9,"bridge":9,"tracked":1,"out":4,"back":5,"walkpast":1,"sideout":3,
        "medleave":5,"overdue":5,"required":1,
    }
    assert set(marks)==set(CASES)
    if case in ("jar","pray"):
        check_crew("lift" if case=="jar" else "pray", log, 1)
    prompts = re.findall(r"\[KAMA-TASK\] (.*)", log)
    expected = {"wolves":"Kneel between", "sick":"Recover the jar", "jar":"Leave a pinch",
                "out":"Leave a pinch", "back":"Back to Granny Ume", "cold":"Gather the little lights"}
    if case in expected:
        assert prompts and prompts[-1].startswith(expected[case]), (case, prompts)
    progress=end[1]
    assert progress[:9]==("1"*marks[case]).ljust(9,"0"),(case,end)
    assert progress[-1]==("0" if case=="required" else "1"),case
    if case in ("wolves","pray"): assert progress[9]=="1"
    if case in ("sick","jar","pinch","drink","medleave","overdue","out","back"):
        stage={"sick":1,"jar":2,"out":2,"pinch":3,"back":3,"medleave":3,"drink":4,"overdue":4}[case]
        assert progress[10:14]==("1"*stage).ljust(4,"0"),(case,end)
    if case in ("cold","home"): assert progress[14]=="1"
    if case in ("later","supper","payume"): assert progress[15]==("0" if case=="later" else "1")
    if case in ("drink","medleave","overdue"):
        assert before[13]==end[13]
        if case=="drink": assert 0<=float(end[8])-int(end[13])/60.<.09
        if case=="overdue": assert 21.<=float(end[8])<21.13 and "Wait for the dose" not in log
        if case=="medleave": assert "Leave him to rest." in log and float(end[8])-float(before[8])<.08
    if case=="out":
        assert before[0]=="M251" and end[0]=="M252"
        assert before[1:5]==end[1:5] and before[9:13]==end[9:13]
    if case=="back":
        assert [row[0] for row in rows]==["M252","M251","M251"] and before[1:5]==rows[1][1:5]
        assert before[9:13]==rows[1][9:13]
        assert "BOT battle shot" not in log
    if case in ("pinch","back"): assert 57<int(end[13])-float(end[8])*60<=61
    if case=="former":
        for n,x,z in [(141,31.,15.),(142,36.,16.5),(143,24.,16.5)]:
            assert f"[KAMA-OLD] {n} {x:.1f} {z:.1f}" in log
    if case=="legacy":
        assert before[5:8]==["24.50","2.40","5.50"]
        assert all(f"[KAMA-NEAR] {i} " in log for i in [1700001,1700006,1700008])
    if case=="walkpast":
        assert 4.51<float(rows[1][7])<=4.95 and abs(float(rows[1][5])-26.)<.22,rows
    if case in ("legacy","walkpast","tea","paytea"):
        for n,(_,x) in story.MARKET.items():
            assert f"[KAMA-BLOCK] {x}" in log and f"[KAMA-STALL] {n} {x:.2f} 4.00" in log
    effects={
        "tea":"leaf","wolves":"sleep rise","pray":"pray","paytea":"taste",
        "ume":"eleven","sick":"sick flank","jar":"lift","pinch":"pinch","drink":"recover",
        "payume":"jar meal","noon":"lamps","cold":"cold rush","home":"home","paylamp":"dark visit",
        "legacy":"leaf","decline":"leaf","unsure":"eleven","later":"jar","supper":"meal",
        "afternoon":"lamps","midnight":"lamps","stay":"lamps","visit":"visit","late":"visit",
        "bridge":"dark","tracked":"leaf","back":"pinch","walkpast":"leaf","sideout":"taste","overdue":"recover","required":"leaf",
    }
    seen=re.findall(r"\[KAMA-ACTION\] (\w+) [0-9.]+ *([-0-9]*)",log)
    assert [k for k,_ in seen]==effects.get(case,"").split(),(case,seen)
    for key,actors in seen:
        figure={"leaf":[141],"eleven":[142],"lamps":[143],"dark":[143],
                "sleep":[92,93],"sick":[95,96],"cold":range(100,108),"home":range(102,108),
                "lift":[95],"pinch":[95],"recover":[95],"visit":[161]}.get(key,())
        assert all(str(n) in actors.split("-") for n in figure),(case,key,actors)
        assert (OUT/("kama_"+case)/f"kama_{case}_{key}.png").is_file(),(case,key)
    paid={"paytea":300,"payume":500,"paylamp":800,"later":500,"bridge":800,"sideout":300}
    if case in paid:
        assert int(end[4])-int(before[4])==paid[case]
        assert int(end[3])-int(before[3])==2 and log.count("MSG : Got Healing Herb x2.")==1
    elif case not in ("wolves","sick","cold"):
        assert before[3:5]==end[3:5],(case,before,end)
    if case in ("paytea","payume","paylamp","later"): assert rows[1][3:5]==end[3:5]
    if case=="bridge": assert before[1][-1]=="0" and int(end[-1])==8 and "road is open" in log
    goal={1:(309,"M251",59.,13.),2:(309,"M252",26.,4.),4:(310,"M251",42.,13.),
          5:(310,"M252",33.,4.),7:(311,"M251",25.,13.),8:(311,"M252",23.,4.)}.get(marks[case])
    if case=="wolves": goal=(309,"M251",59.,13.5)
    if case=="sick": goal=(310,"M251",43.,13.5)
    if case in ("jar","out"): goal=(310,"M251",41.,12.5)
    if case=="cold": goal=(311,"M251",25.,13.5)
    if case in ("tracked","sideout"): goal=(106,"M283",18.,10.)
    if case=="overdue": goal=None
    if goal:
        assert (int(end[9]),end[10],float(end[11]),float(end[12]))==goal,(case,end)
    else: assert end[9]=="0",case
    for keys,h in [(["late"],42.),(["afternoon"],36.),(["noon","stay","midnight"],12.),
                   (["visit","paylamp"],18.),(["walkaway"],23.),(["missed"],15.)]:
        if case in keys: assert h<=float(end[8])<h+.145,(case,end)
    if case in ("decline","unsure","stay"): assert 'CHOICE 1: "Not yet."' in log
    if case in ("missed","walkaway"): assert "CHOICE 1: Come back later." in log
    if case in ("afternoon","midnight"): assert "CHOICE 0: Wait until noon." in log
    if case=="visit": assert "Wait for the evening visitor." not in log
    if case in ("paylamp","late"): assert "Wait for the evening visitor." in log


class Kamatori(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_partial_builds_and_repeated_population(self):
        import gen_maps,stage_quests,people_quests
        from people_quests_data import ROADS
        for mid,ids in story.EDITED.items():
            _,built=gen_maps.make(mid)
            stage_quests.retain_coast(mid,built.ev,self.maps[mid])
            for n in ids:
                key=f"#{n}#"
                self.assertEqual(built.ev[key],self.maps[mid]["event"][key])
            # A second regeneration of the population used to discard the
            # custom phases and allocate a new hunt at the end of the map.
        maps=deepcopy(self.maps)
        gv=deepcopy(self.gv)
        for _ in range(2):
            people_quests.apply(maps)
            story.apply(maps,gv)
            self.assertEqual(gv,self.gv)
            for mid in ("M241","M250","M251","M252"): self.assertEqual(maps[mid],self.maps[mid])
        q=next(r for r in ROADS if r["pid"]=="P104")["quests"]
        for i,(n,(ep,x)) in enumerate(story.MARKET.items()):
            a=maps["M252"]["event"][f"#{n}#"]
            self.assertEqual((a["mdlid"],a["pos"]),(ep,[x*2,4,8,2]))
            self.assertEqual(q[i]["giver"],("M252",tuple(a["pos"])))
            self.assertEqual(q[i]["mdl"],ep)
            self.assertEqual(tuple(maps["M251"]["event"][f"#{81+i}#"]["pos"]),q[i]["hunt"][1])

    def test_foreign_occupants(self):
        for mid,ids in story.NEW.items():
            for n in ids:
                fresh={f"#{n}#":{"name":"another resident"}}
                with self.assertRaisesRegex(ValueError,"Occupied"):
                    story.retain(mid,fresh,self.maps[mid])
                self.assertEqual(fresh[f"#{n}#"]["name"],"another resident")
            maps={mid:deepcopy(self.maps[mid]) for mid in story.EDITED}
            del maps[mid]["event"][f"#{ids[-1]}#"]
            with self.assertRaisesRegex(ValueError,"staged Kamatori"):
                story.apply(maps,deepcopy(self.gv))
        for n in story.MARKET:
            old=deepcopy(self.maps["M252"])
            old["event"][f"#{n}#"]["mdlid"]="EP001"
            with self.assertRaisesRegex(ValueError,"staged Kamatori"): story.retain("M252",{},old)

    def test_only_after_victory(self):
        road=self.maps["M251"]["event"]
        for i,(n,gid,won,dest) in enumerate(((81,8,1781,94),(82,13,1782,98),(83,2,1786,99))):
            a=road[f"#{n}#"]
            taken,hunted=f"G{2547+i*3}",f"G{2548+i*3}"
            self.assertEqual(a["reqs0"],[story.flag(taken),story.flag(hunted,False)])
            attack,off=a["page"]
            self.assertEqual(attack["trigger"],5)
            self.assertEqual((off["reqs"],off["trigger"]),([story.flag(f"G{won}")],0))
            battle,result=attack["cmdblock"][-2:]
            self.assertEqual((battle["mapid"],battle["gid"],battle["losefunc"]),("M279" if i==2 else "M251",gid,0))
            self.assertEqual(result["reqs"],[story.flag("RESULT",1)])
            self.assertEqual(len(result["cmdblocks"]),1)
            self.assertEqual(result["cmdblocks"][0][0],story.setv(f"G{won}"))
            action=road[f"#{dest}#"]["page"][0]
            self.assertEqual(action["trigger"],2)
            self.assertIn(story.flag(f"G{won}"),action["reqs"])
            self.assertIn(story.flag(hunted,False),action["reqs"])
            self.assertEqual(action["cmdblock"].count(story.setv(hunted)),1)
        self.assertIn(story.flag("G1783"),road["#98#"]["page"][0]["reqs"])
        self.assertIn(story.flag("G1783",False),road["#97#"]["page"][0]["reqs"])

    def test_payments_and_old_handoffs(self):
        for i,(n,pay,level) in enumerate(((141,300,12),(142,500,15),(143,800,18))):
            done=f"G{2549+i*3}"
            pg=self.maps["M252"]["event"][f"#{n}#"]["page"]
            self.assertEqual(pg[3]["reqs"],[story.flag(f"G{2548+i*3}"),story.flag(done,False)])
            self.assertEqual(pg[4]["reqs"],[story.flag(done)])
            hand=pg[3]["cmdblock"]
            self.assertEqual(hand.count(story.setv(done)),1)
            self.assertEqual([(c["itemid"],c["num"]) for c in hand if c["cmd"]=="cmd_itemop"],
                             [("N000",pay),("I001",2)])
            self.assertIn(f"peopleExp( {level});",str(hand))
            for p in pg[:3]+pg[4:]:
                self.assertNotIn("cmd_itemop",str(p))
                self.assertNotIn("peopleExp",str(p))
            self.assertNotIn("G1227",str(pg))


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1] in ("--engine","--check"):
        targets=sys.argv[2:]
        if not targets and sys.argv[1]=="--engine":
            raise SystemExit("Pass one or more case names or all")
        for key in (CASES if not targets or targets==["all"] else targets):
            if key not in CASES: raise ValueError(key)
            (engine if sys.argv[1]=="--engine" else read_result)(key)
    else:
        unittest.main()
