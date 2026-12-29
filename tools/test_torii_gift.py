"""Sleep at the last shrine, the boy on the bridge, and the two Miekos.

Run --engine all in sequence, then --verify all.
rest resume arrival dream board memory foothold fight west proof gate staff closed absent escort stale lost
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import torii_gift as story
from test_camellia_dawn import commands

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()



def verify(case,rows,log):
    if case.startswith("fixture_"): return
    start={"rest":85,"resume":85,"arrival":85,"dream":85,"absent":400,"board":400,"memory":400,
           "fight":398,"foothold":398,"west":399,"staff":399,"escort":399,
           "gate":399,"lost":398,"stale":399,"closed":397,"proof":397}
    end={"resume":400,"arrival":400,"dream":400,"memory":398,"board":398,
         "fight":399,"staff":397,"west":397,"gate":397,"escort":397}
    assert int(rows[0][11])==start[case] and int(rows[-1][11])==end.get(case,start[case]),rows
    checks=re.findall(r"\[TORII-CHECK\] \*custom-(\d+)",log)
    journal=re.findall(r"\[TORII-JOURNAL\] (.*)",log)
    team=re.findall(r"\[TORII-TEAM\] (.*)",log)
    assert len(team)==len(rows) and len(set(team))==1,team
    if case in ("board","memory","fight","foothold","west","gate","proof","closed","resume"):
        assert "LOADSAVE done on " in log
    for i,row in enumerate(rows):
        mid,keys,awake,latch,won,done,given,answer,echo,seen,inv,goal,to,x,z,px,pz,clock,hire,cast=row
        assert hire=="7" and echo==inv=="0",row
        assert latch==won and done==given,row
        if mid=="M301":
            assert (awake,goal,cast)==("0","400","-1"),row
        if mid=="M300":
            assert cast==("-1" if awake=="0" else "-0"),row
        if mid=="M302":
            assert cast==("-10" if given=="0" else "-00"),row
        if mid=="M297": assert cast=="-1" and goal=="397",row
        if given=="1":
            assert awake==won=="1" and answer in ("1","2") and goal=="397",row
        if goal in ("398","399","400"):
            assert journal[i]==story.OBJECTIVES[int(goal)-398],row
        if case not in ("absent","escort"):
            location={"M300":(7.5,7.) if awake=="0" else (12.,6.75),
                      "M301":(28.,8.5),"M302":(28.,12.5)}
            target="M297" if given=="1" else mid
            place=(41.,7.) if given=="1" else location[mid]
            assert (to,float(x),float(z))==(target,*place),row
    assert ("VICTORY!!!!!!!!" in log)==(case=="fight"),case
    assert log.count("BOT battle shot")==int(case=="fight"),case
    if case=="rest":
        assert "CHOICE 0: Rest and save." in log and "skip menu_save" in log
        assert log.count("(Rested. HP and MP restored.)")==1 and rows[-1][0]=="M300"
        assert rows[-1][2:7]==["0"]*5 and "MSG Isawa Haruki: Dreamwalker." not in log
    if case=="resume":
        assert "skip menu_save" not in log and log.count("MSG Isawa Haruki: Dreamwalker.")==1
        assert rows[-1][0]=="M301" and rows[-1][1]=="0"
    if case in ("dream","arrival"):
        assert "5" in checks and rows[-1][0]=="M301"
        assert log.count("MSG Isawa Haruki: Dreamwalker.")==int(case=="arrival")
        if case=="arrival":
            assert "4" in checks and "A dry corner out of the storm." in log
            assert rows[-1][1]=="0" and "The forest estate, twelve years ago" in log
        else:
            assert "7" in checks and "2" not in checks and rows[-1][1]=="2"
    if case in ("memory","board"):
        assert rows[0][1:3]==["2","0"] and rows[-1][1:3]==["3","1"]
        assert log.count("The dream shudders. Haruki wakes.")==1
        assert "7" in checks and rows[-1][15:17]==["14.00","11.00"]
        assert ("dream board." in log)==(case=="board")
    else: assert "The dream shudders. Haruki wakes." not in log
    if case=="absent":
        assert rows[-1][2]=="0" and team[0].split()[0]=="-P103" and "7" in checks
    if case in ("foothold","west","gate","fight"):
        assert "2" in checks and any(r[0]=="M302" and r[15:17]==["14.00","11.00"] for r in rows)
        assert any(r[0]=="M300" and r[9]=="1" for r in rows)
    if case in ("foothold","west"):
        assert [r[0] for r in rows[:4]]==["M302","M300","M300","M302"]
        assert rows[0][1:12]==rows[3][1:12],rows
    if case=="fight":
        assert rows[-1][3:7]==["1","1","0","0"] and "3" in checks
        assert log.count("You walked in my dream.")==1
    if case in ("lost","stale"):
        assert checks[-1]==("3" if case=="lost" else "4")
    answers={"west":2,"gate":2,"staff":1,"escort":1}
    assert log.count("Haruki gives part of his Void.")==int(case in answers)
    if case in answers:
        assert "4" in checks and rows[-1][7]==str(answers[case])
        assert 30.<=float(rows[-1][17])<30.5
        assert log.count("I took your stone.")==int(answers[case]==2)
        assert log.count("Someone who doesn't forgive you. Yet.")==int(answers[case]==1)
        assert ("Haruki raises his staff." in log)==(case in ("staff","west"))
        assert ("BOT MAP M849" not in log and "You walked in my dream." not in log)
        frames=[r.split() for r in re.findall(r"\[TORII-BEAT\] (.*)",log)]
        assert any(a[0].startswith("join") and a[3]=="1" for a in frames),frames
        assert any(a[0].startswith("hands") and a[3]=="0" for a in frames),frames
        if case=="escort": assert all(a[2]=="0" for a in frames),frames
    if case=="proof": assert [r[0] for r in rows]==["M297","M941","M297"]
    if case=="closed":
        assert not checks and "Dreamwalker." not in log
        assert rows[0][0]=="M297" and rows[-1][0]=="M300" and any(r[0]=="M302" for r in rows)
    if case in ("closed","proof"): assert all(r[7]=="2" for r in rows)


def read_result(case):
    log=(OUT/("torii_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[TORII\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE="G630,G651,G660,G662,G664,G671,G672,G673,G683,G689,G690,G692,G693,G691=2,G702,G1227=84,G293=7,G294=2"
def run(case, steps, x=80, z=16, start="M297", flags=BASE, save=None,
        extra=(), choice="0,1", party="", hour=5.55, lead="P104", lv="43"):
    import playbot
    name = "torii_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("torii_" + uuid.uuid4().hex + ".bin")
    args = ["toriitrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"toriisave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=355)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[TORII-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def fixture(seed):
    if seed.startswith("old"):
        seed="fixture_"+{"oldshrine":"fight","olddream":"memory","oldwon":"gate","oldshore":"closed"}[seed]
    return (OUT / ("torii_" + seed) / "state.bin").read_bytes()


def reload_game(seed, case, steps, save=None, mid="M297", choice="1", extras=()):

    import playbot
    payload = fixture(seed)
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


OPEN=BASE+",G694,G691=3,G1867,G1227=398"
WON=OPEN+",G704,G695,G1227=399"
APPROACH=["goto 53.67 25 15700","face 56 25","wait 430",CHECK,"shot @name_approach","hold z 118"]
SHORE=["until G696 46000","untilmap M297 36000","until G1859 21000","wait 2050",CHECK,"shot @name_shore"]
CLIFF=["untilmap M302 21000","wait 2010",CHECK,"shot @name_landing"]
GATE=["goto 23.5 13.5 13100","face 24 13.5","wait 440",CHECK,"shot @name_door","hold z 116",*CLIFF]
BRIDGE=["goto 53.8 17.5 10100","face 56 17","wait 450",CHECK,"shot @name_child","hold z 118"]
BACK=["goto 22 22 15100","goto 4 22 12700","hold left 1160","untilmap M300 21000","wait 2010",CHECK,"shot @name_back"]
WIN=["until G695 175000","wait 2930","untilmap M302 23000","wait 980",CHECK,"shot @name_won"]
def engine(case, saved=False):
    if case=="rest":
        flags=BASE.replace(",G690","").replace(",G702","").replace(",G692,G693,G691=2",",G691=0")+",G1227=85"
        return run(case,["wait 1910","goto 99 24 9100","hold right 910","untilmap M300 17600",
            "wait 1880",CHECK,"goto 19 13 10500","face 19 15","wait 510",CHECK,"shot @name_rest",
            "hold z 114","wait 3450","untilmap M300 20800","wait 1180",CHECK,"shot @name_saved"],
            96,24,"M299",flags,party="P133",choice="0",save=case,extra=["encinc 0"])
    if case=="resume":
        return reload_game("rest",case,["goto 15 12 7900","face 15 14","wait 460",CHECK,
            "shot @name_visit","hold z 118","untilmap M301 39000","wait 2060",CHECK],mid="M300")
    if case=="arrival":
        start=BASE.replace(",G690","").replace(",G702","").replace(",G692,G693,G691=2",",G691=0")+",G1227=85"
        return run(case,["wait 2550",CHECK,"shot @name_sleep","goto 19 13 7700","face 19 15",
            "wait 490",CHECK,"hold z 118","wait 1770","untilmap M300 15000","wait 1110",CHECK,
            "goto 15 12 7900","face 15 14","wait 460",CHECK,"hold z 118",
            "untilmap M301 37500","wait 1740","until G702 18500","wait 12420","untilmap M301 21000",CHECK,
            "shot @name_done"],12,13,"M300",start,choice="1",party="P133",save=case)
    if case=="absent":
        return run(case,["wait 2330",CHECK,*BRIDGE,"wait 3820","untilmap M301 14000","wait 1200",CHECK],
                   50,17,"M301",BASE,lead="P103",choice="1")
    if case=="escort":
        return run(case,["wait 2370",CHECK,*APPROACH,*SHORE],28,22,"M302",WON,lead="P100",party="P104,P133",choice="1,0",hour=23.6)
    if case in ("stale","lost"):
        return run(case,["wait 3310",CHECK,*APPROACH[:5],"wait 1150",CHECK],28,22,"M302",
                   OPEN+",G704" if case=="lost" else WON+",G705",party="P131",hour=23.6)
    if case=="fight":
        if not saved:
            run("fixture_fight",["wait 3530",CHECK],12,13,"M300",BASE+",G694,G691=3",
                party="P133,P131",hour=23.6,save=case)
        return reload_game("oldshrine",case,[*GATE,*APPROACH,*WIN],save=case,mid="M300")
    if case=="west":
        return reload_game("fight",case,[*BACK,*GATE,*APPROACH,*SHORE],choice="0,1",save=case,mid="M302")
    if case=="foothold":
        return reload_game("memory",case,[*BACK,*GATE],save=case,mid="M302")
    if case=="dream":
        return run(case,["wait 2460",CHECK,"shot @name_asleep",*GATE[:6],"wait 790",CHECK,"goto 15 12 8500",
           "face 15 14","wait 470",CHECK,"hold z 118","untilmap M301 25400","wait 2090",CHECK,
           *BRIDGE,"wait 3300","untilmap M301","wait 1370",CHECK,"shot @name_stay"],
            12,13,"M300",BASE+",G679,G1227=85",party="P133",choice="1",save=case,hour=23.6)
    if case=="board":
        return reload_game("dream",case,[*BRIDGE,*CLIFF],choice="0",mid="M301")
    if case=="closed":
        if not saved:
            run("fixture_closed",["wait 3530",CHECK],80,16,"M297",WON+",G696,G705,G697=2,G1859,G1227=397",
                party="P133,P131",hour=30.01,save=case)
        return reload_game("oldshore",case,["warp M300 12 13","wait 2160",CHECK,*GATE[:6],"wait 890",CHECK,
            "warp M302 28 22","wait 2110",CHECK,*APPROACH,"wait 1340",CHECK,*BACK],mid="M297")
    if case=="proof":
        return reload_game("west",case,["goto 79 18 9700","goto 77 22.5 10300","hold up 953",
            "untilmap M941 21000","wait 1720",CHECK,"goto 16 9.5 8900","hold down 1050",
            "untilmap M297 24500","wait 1850",CHECK],mid="M297")
    if case=="staff":
        return run(case,["wait 2210",CHECK,*APPROACH,*SHORE],28,22,"M302",WON,party="P133,P131",choice="0,0",hour=23.6)
    if case=="memory":
        if not saved:
            run("fixture_memory",["wait 3530",CHECK],50,16,"M301",BASE,
                party="P133,P131",hour=23.6,save=case)
        return reload_game("olddream",case,[*BRIDGE,*CLIFF],choice="0",save=case,mid="M301")
    if case=="gate":
        if not saved:
            run("fixture_gate",["wait 3530",CHECK],12,13,"M300",WON.replace(",G1867",""),
                party="P133,P131",hour=23.6,save=case)
        return reload_game("oldwon",case,[*GATE,*APPROACH,*SHORE],choice="1,1",mid="M300")
    raise KeyError(case)

class Torii(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={k:raw[k] for k in story.SITES}
        cls.vars=json.loads((PROJECT/"data/gvar.json").read_bytes())
        cls.home=cls.maps["M300"]["event"]
        cls.dream=cls.maps["M301"]["event"]
        cls.cliff=cls.maps["M302"]["event"]

    def test_rebuild(self):
        import stage_quests,gen_maps
        data=deepcopy(self.maps)
        flags=deepcopy(self.vars)
        story.apply(data,flags)
        self.assertEqual(data,self.maps)
        self.assertEqual(flags,self.vars)
        self.assertRaises(ValueError,story.apply,data,{story.ECHO:{"type":0}})
        for mid,sites in story.SITES.items():
            fresh=gen_maps.make(mid)[1].ev
            stage_quests.retain_coast(mid,fresh,self.maps[mid])
            data[mid]["event"]=fresh
            story.apply(data,flags)
            for n in sites:
                k=f"#{n}#"
                self.assertEqual(fresh[k],self.maps[mid]["event"][k])
            if mid=="M302": self.assertEqual(fresh["#78#"],self.cliff["#78#"])
            fresh[f"#{sites[0]}#"]["mdlid"]="EP000"
            self.assertRaises(ValueError,story.retain,mid,fresh,self.maps[mid])

    def test_shrine(self):
        f=story.flag
        self.assertEqual(self.home["#2#"]["reqs0"],story.OPEN)
        self.assertEqual(self.home["#2#"]["pos"],[24,2,13.5,1])
        room=self.home["#5#"]["page"]
        for i,p in enumerate(room[1:]):
            self.assertEqual(p["trigger"],2)
            self.assertEqual(p["reqs"],[f("G690",bool(i)),f("G689"),f("G695",False),f("G694",False),f("G696",False)])
            self.assertEqual([c["dest"]["mapid"] for c in commands(p) if "dest" in c],["M301"])
            self.assertEqual(sum(c.get("lvar")=="G690" for c in commands(p)),int(i==0))
        self.assertEqual(self.home["#3#"]["mdlid"],"EP582")
        self.assertEqual(self.dream["#6#"]["mdlid"],"EP333")
        self.assertEqual(self.dream["#6#"]["reqs0"],[f("G694",False)])
        self.assertEqual(self.dream["#7#"]["reqs0"],[f("G694",False)])
        self.assertEqual(self.cliff["#77#"]["dest"],dict(evid=1,mapid="M300"))
        for k,e in ((2,self.home),(7,self.dream)):
            dest=next(c["dest"] for c in commands(e[f"#{k}#"]) if "dest" in c)
            self.assertEqual(dest["mapid"],"M302")
            self.assertEqual(dest["pos"],story.LAND)
        join,decline=next(c["cmdblocks"] for c in commands(self.dream["#7#"]) if c["cmd"]=="cmd_choices")
        self.assertEqual(decline,[])
        self.assertEqual([c["lvar"] for c in commands(join) if "lvar" in c],["G694","G691",story.SEEN,"G1227"])
        self.assertIn(story.obj(398),join)
        self.assertIn(f("G679"),next(c["reqs"] for c in join if c["cmd"]=="cmd_if"))

    def test_fight(self):
        f=story.flag
        data={}
        for n,reqs in ((3,[f("G704",False),f("G694"),f("G695",False),f("G696",False)]),
                       (4,[f("G705",False),f("G695"),f("G696",False)])):
            e=self.cliff[f"#{n}#"]
            self.assertEqual(e["reqs0"],reqs)
            self.assertEqual(e["pos"][:3],self.cliff["#2#"]["pos"][:3])
            self.assertEqual(e["page"][1]["trigger"],2)
            for p in e["page"]: self.assertEqual(p["reqs"],reqs)
            self.assertEqual(e["page"][1]["cmdblock"][0]["reqs"],reqs)
            data[n]=e["page"][1]["cmdblock"][0]["cmdblocks"][0]
        fight=list(commands(data[3]))
        self.assertEqual([c["gid"] for c in fight if "gid" in c],[92,91,90,89])
        self.assertEqual([c["reqs"] for c in fight if c["cmd"]=="cmd_if"],
                         [[f("G691",3,">=")],[f("G691",2)],[f("G691",1)]])
        self.assertEqual([c["lvar"] for c in fight if "lvar" in c],["G704","G695","G1227"])
        self.assertLess(max(i for i,c in enumerate(fight) if "gid" in c),fight.index(story.setv("G704")))
        self.assertIn(story.obj(399),fight)
        start,answers=[c for c in data[4] if c["cmd"]=="cmd_choices"]
        for i,branch in enumerate(start["cmdblocks"]):
            self.assertEqual(branch.count(story.setv(story.ECHO)),1)
            self.assertEqual(branch.count(story.setv(story.ECHO,False)),1)
            self.assertTrue(any('"join"' in c.get("code","") for c in branch))
            self.assertEqual(any('"staff"' in c.get("code","") for c in branch),not i)
        self.assertEqual([b[0]["rvar"] for b in answers["cmdblocks"]],[1,2])
        self.assertEqual(data[4].count(story.setv("G696")),1)
        self.assertEqual(data[4][-2],story.setv("G705"))
        self.assertEqual(data[4][-1]["dest"]["mapid"],"M297")
        self.assertEqual(self.cliff["#79#"]["reqs0"],[f(story.ECHO)])
        self.assertEqual(self.cliff["#78#"]["page"][0]["trigger"],6)
        self.assertFalse(any(c.get("itemid")=="I177" for c in commands(data[4])))

    def test_original_cast_and_directions(self):
        from pack_voices import key
        seen=[key(c["name"],c["text"]) for row in (self.home["#5#"],self.dream["#7#"],
              self.cliff["#3#"],self.cliff["#4#"]) for c in commands(row) if c.get("name")]
        self.assertEqual(seen,("1383030095 -1950814349 1398257531 1812330937 992041625 "
              "-743696875 -1540045825 19152149 -249167030 -1545425572 "
              "-312218358 -1561972511 -1908688233 -312218358 -1561972511 -1908688233 "
              "28797201 885345977 1927937111 1237144708 1439365525 176985548 1405129262").split())
        self.assertEqual(tuple(json.loads((ROOT/"tools/_objectives.json").read_bytes())[397:400]),story.OBJECTIVES)
        marker=(PROJECT/"plugin/rokugan/RokuganMarker.sk").read_text(encoding="utf8")
        self.assertIn(story.MARKER,marker)
        self.assertLess(marker.index("JOURNAL_QUESTS"),marker.index(story.MARKER))
        roads=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertIn('["M300>M302"]',roads)
        self.assertIn('["M302", 12.0, 6.75',roads)
        self.assertIn('["M302", 28.0, 12.5,',roads)

if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(case)
    elif sys.argv[1:2]==["--verify"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(case)
    else: unittest.main()
