"""Native sealed library visits. Run --engine all then --verify all.
prayer full solo west east air walk attend names shelve parting revisit discovered foot spent
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import sealed_library as story
from test_camellia_dawn import commands

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def verify(case,rows,log):
    teams=[line.split() for line in re.findall(r"\[STUDY-TEAM\] (.*)",log)]
    journals=re.findall(r"\[STUDY-JOURNAL\] (.*)",log)
    checks=re.findall(r"\[STUDY-CHECK\] \*custom-(\d+)",log)
    choices=re.findall(r"\[RT\] CHOICE \d+(?: \(auto\))?: (.*)",log)
    frames={a[0]:a[1:] for a in map(str.split,re.findall(r"\[STUDY-BEAT\] (.*)",log))}
    assert len(teams)==len(journals)==len(rows)
    progress={"prayer":"5","solo":"1234670","full":"12345670","west":"12","east":"23","air":"34",
              "walk":"45","attend":"5","names":"56","shelve":"67","parting":"70","revisit":"0",
              "discovered":"4","prestudy":"1234","foot":"56","spent":"4"}[case]
    actual=""
    expected={
        "prayer":["Pray. (Draw out fresh Taint)"],
        "full":["Go to the Shrine of the Five Rings.","Return to the sealed library."],
        "walk":["I'll walk there."],"attend":["Go to the Shrine of the Five Rings."],
        "names":["Stay at the shrine."],"shelve":["Return to the sealed library."],
        "foot":["Stay at the shrine."]}
    assert choices==expected.get(case,[]),(case,choices)
    if case=="prayer":
        assert set(r[0] for r in rows)=={"M288"} and "10" in checks
        assert log.count("The shrine of the five rings. Since the eclipse")==1
        assert "names1560" not in frames
    else:
        assert "The shrine of the five rings. Since the eclipse" not in log
    if case in ("west","east","walk","shelve","revisit","discovered","full","prestudy","spent"):
        assert [r[0] for r in rows[-2:]]==["M573","M296"]
    if case=="foot":
        assert re.findall(r"\[STUDY-FIRST\] (M\d+) (M\d+)",log)==[
            ("M573","M570"),("M570","M568"),("M568","M515"),("M515","M288"),("M288","M296")]
        assert checks[-1]=="205"
        assert [r[0] for r in rows[:6]]==["M296","M573","M570","M568","M515","M288"]
    if case=="air": assert rows[-1][0]=="M573"
    if case in ("names","attend","foot"): assert rows[-1][0]=="M288"
    if case=="full": assert len(teams[0])==4
    if case=="solo": assert len(teams[0])==1
    awarded=case in ("solo","full","air","prestudy")
    end=case in ("solo","full","parting")
    assert log.count("Got a Scroll: Dreamwalker.")==int(awarded)
    assert log.count("My grandfather says you did well.")==int(end)
    assert log.count("Next: Howl. Take the south road")==int(end)
    assert log.count("Most of the sick on the fever road lived.")==int(case=="solo")
    assert log.count("Some of the sick on the fever road lived.")==int(case in ("full","names","foot"))
    if case=="spent": assert "[STUDY-SPENT] 0 1 0" in log
    if case in ("prestudy","discovered","revisit","spent"):
        assert "The fever ends in a week." not in log
    if case!="revisit": assert "VICTORY!!!" not in log
    assert all(0<=float(r[-1])-float(rows[0][-1])<1.0 for r in rows)
    if case=="prestudy": assert rows[0][6:8]==["0","0"]
    for row,team,text in zip(rows,teams,journals):
        mid,n,survivors,win,entered,done,item,count,hire,days,obj,rank,pending,to,x,z,px,pz,time=row
        if not actual.endswith(n): actual+=n
        assert [win,entered,done,pending]==["1","1",str(int(n=="0")),"0"]
        assert (int(survivors)>=7)==(case=="solo")
        assert [hire,days]==(["0","0"] if case=="solo" else ["7","2"])
        assert team==[b for b in teams[0] if done=="0" or not b.startswith("P131+")],team
        if case=="spent":
            assert [item,count]==(["1","1"] if mid=="M573" else ["0","1"])
        else:
            assert int(item)==int(n not in ("1","2","3")),row
            assert count==("0" if case in ("prayer","discovered") else item)
        assert int(obj)==[83,405,405,406,407,408,409,409][int(n)],row
        if n=="0":
            assert rank=="41" and to=="M297"
            continue
        if n=="2": assert "red scroll" in text and "blue" not in text
        elif n=="7": assert "Ashimita" in text and "Uona" not in text
        else: assert text==story.OBJECTIVES[int(obj)-405],text
        if n=="5":
            goal={"M296":["M296",3.,6.],"M573":["M570",37.,1.],"M570":["M515",37.,1.],
                  "M568":["M515",37.,1.]}.get(mid,["M288",43.5,12.])
        elif mid!="M296": goal=["M573",23.5,22.5]
        else:
            goal=["M296",*{"1":[4.,9.5],"2":[11.5,9.5],"3":[8.,9.],"4":[5.,6.5],
                           "6":[8.,9.],"7":[5.,6.5]}[n]]
        assert [to,float(x),float(z)]==goal,(row,goal)
    assert actual==progress,(case,actual,progress)
    for transition,actor,shot in [
            ("12",85,"souls1410"),("23",86,"snake1250"),("34",87,"accept326"),
            ("45",88,"pass1430"),("46",88,"pass1430"),("56",204,"names1560"),
            ("67",89,"shelve1990"),("70",90,"depart1490")]:
        if transition not in progress: continue
        assert str(actor) in checks and shot in frames,(actor,checks,list(frames))
        if actor not in (85,86): assert frames[shot][1]=="1"
        if actor in (88,90): assert frames[shot][4]==str(int(case=="solo"))
        if actor==86:
            assert 3.5<float(frames["arrive1470"][2])<7.9
        if actor==89:
            assert "close740" in frames and float(frames["leave1850"][2])<6.
    if case in ("names","shelve"):
        assert "205" in checks and "[STUDY-RETURN] 1 1" in log
    if case=="attend": assert "91" in checks


def read_result(case):
    log=(OUT/("seal_lib_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[STUDY\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE="G630,G651,G660,G662,G664,G665,G669,G671,G1227=404,G293=7,G294=2"
def run(case, steps, x=6, z=14, start="M296", flags=BASE, save=None,
        extra=(), choice="0,1", party="P133,P131", hour=22.48, lead="P104", lv="51"):
    import playbot
    name = "seal_lib_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("seal_lib_" + uuid.uuid4().hex + ".bin")
    args = ["sealtrace lib_" + case, f"clock {hour}", *extra]
    if save:
        args.append(f"sealsave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=355)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[SEAL-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def fixture(seed):
    return (OUT / ("seal_lib_" + seed) / "state.bin").read_bytes()


def reload_game(seed, case, steps, save=None, mid="M296", choice="1", extras=()):

    import playbot
    payload = fixture(seed)
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, [f"untilmap {mid} 28000", "wait 8410", CHECK, *steps],
                        17, 11, "M903", "G000", save=save, extra=["loadsave " + dest.stem[4:],"tank",*extras], party="", choice=choice)
        assert "LOADSAVE done on " in log and rows[0][0]==mid,(case,mid)
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()



def talk(x,z,a,b,key):
    return [f"goto {x} {z} 13100",f"face {a} {b}","wait 415",CHECK,
            "shot @name_"+key,"hold z 112","wait 1100"]


def settle(mid="M296"):
    # -rthear lets every line finish. Several exchanges share a Check.
    return ["untilmap "+mid+" 81000","wait 1640",CHECK]


BLUE=talk(8,16,8,19,"west")+settle()
RED=talk(23,16,23,19,"east")+settle()
GIFT=talk(16,15,16,18,"master")+settle()
LETTER=talk(10,16,10,13,"report")
NAMES=talk(87,21,87,24,"reading")
LEDGER=talk(16,15,16,18,"ledger")+settle()
END=talk(10,16,10,13,"ashimita")+settle()+["shot @name_done"]


COURT=["goto 12 16 14000","goto 6.45 15.32 9000","wait 260","hold down 1130",*settle("M573"),"shot @name_plaza"]
ENTER=["goto 47 42.6 11000","hold up 936",*settle(),"shot @name_back"]
BOTH=COURT+ENTER
REVISIT=talk(87,21,87,24,"back")+settle()
BEFORE=BASE+",G650=6"


def through_library():
    """Shared, uninstrumented physical actions for the older archive and voice tests."""
    path=[*settle(),*BLUE,*RED,*GIFT,*LETTER,*settle("M288"),*NAMES,*settle(),*LEDGER,*END]
    return [step for step in path if step!=CHECK and not step.startswith("shot ")]


def engine(case):
    if case=="prayer":
        return run(case,["wait 7700",*settle("M288"),*talk(91,21,91,24,"altar"),*settle("M288")],
                   x=91,z=21,start="M288",flags=BEFORE+",G672,G1752=5,G1227=408",
                   party="P133,P131,P100",hour=14,extra=["item I174x1"],choice="0")
    if case=="solo":
        return run(case,[*settle(),"shot @name_room",*BLUE,*RED,*GIFT,*LETTER,
                         *settle(),*LEDGER,*END],flags=BASE.split(",G293")[0]+",G650=7",party="",hour=15)
    if case=="full":
        return run(case,[*settle(),*BLUE,*RED,*GIFT,*LETTER,*settle("M288"),
                         *NAMES,*settle(),*LEDGER,*END,*BOTH],
                   flags=BEFORE,party="P133,P131,P100",hour=14,choice="0,0")
    if case=="west":
        return run(case,[*settle(),*BLUE,*BOTH],flags=BEFORE,save=case)
    if case=="east":
        return reload_game("west",case,[*RED,*BOTH],save=case)
    if case=="air":
        return reload_game("east",case,[*GIFT,*COURT],save=case)
    if case=="walk":
        return reload_game("air",case,[*ENTER,*LETTER,*settle(),*BOTH],mid="M573",choice="1",save=case)
    if case=="attend":
        return reload_game("walk",case,[*LETTER,*settle("M288"),"shot @name_plinth"],choice="0",save=case)
    if case=="names":
        return reload_game("attend",case,[*NAMES,*settle("M288"),"shot @name_stay"],mid="M288",choice="1",save=case)
    if case=="shelve":
        return reload_game("names",case,[*REVISIT,*LEDGER,*BOTH],mid="M288",choice="0",save=case)
    if case=="parting":
        return reload_game("shelve",case,END,save=case)
    if case=="revisit":
        return reload_game("parting",case,BOTH)
    if case=="discovered":
        return run(case,[*settle(),*BOTH],flags=BEFORE+",G672",extra=["item I174x1"])
    if case=="spent":
        return reload_game("air",case,ENTER,mid="M573",extras=["sealspent"])
    if case=="foot":
        path=[*COURT,"goto 47 38 10500","goto 74 38 16400","goto 74 3 16300",
              "hold down 500",*settle("M570"),"goto 74 40 21300","goto 74 3 23100",
              "hold down 540",*settle("M568"),"goto 74 40 20700","goto 145 40 28400",
              "hold right 550",*settle("M515"),"goto 8 40 6600","goto 74 40 28400",
              "goto 74 3 20000","hold down 540",*settle("M288"),"goto 103 21 16900",
              *NAMES,*settle("M288"),"shot @name_memorial"]
        return reload_game("walk",case,path,choice="1")
    raise KeyError(case)


class Library(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps={k:v for k,v in json.loads((PROJECT/"data/map.json").read_bytes()).items() if k in story.SITES}
        cls.e=cls.maps["M296"]["event"]
        cls.s=cls.maps["M288"]["event"]
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_generator(self):
        import stage_quests,gen_maps
        maps,gv=deepcopy(self.maps),deepcopy(self.gv)
        story.apply(maps,gv)
        self.assertEqual((maps,gv),(self.maps,self.gv))
        self.assertEqual(list(stage_quests.STEPS[155:160]),list(story.OBJECTIVES))
        self.assertIn(story.MARKER,(PROJECT/"plugin/rokugan/RokuganMarker.sk").read_text(encoding="utf-8"))
        for mid,keys in story.SITES.items():
            raw=gen_maps.make(mid)[1].ev
            fresh=deepcopy(raw)
            stage_quests.retain_coast(mid,fresh,self.maps[mid])
            for n in keys:
                k=f"#{n}#"
                self.assertEqual(fresh[k],self.maps[mid]["event"][k])
            for key in ("#1#","#10#"):
                expected=deepcopy(raw[key])
                if mid=="M288" and key=="#10#":
                    expected["mdl"]["r"][3]=0.4
                    self.assertEqual(self.s[key]["mdl"],expected["mdl"])
                self.assertEqual(fresh[key],expected)
            raw[f"#{keys[-1]}#"]=raw["#1#"]
            self.assertRaises(ValueError,story.retain,mid,raw,self.maps[mid])
            self.assertRaises(ValueError,story.retain,mid,fresh,self.maps[mid])
        del maps["M296"]["event"]["#90#"]
        self.assertRaises(ValueError,story.apply,maps,gv)

    def test_entry(self):
        self.assertEqual(self.e["#1#"]["dest"],{"mapid":"M573","evid":8})
        self.assertIn("The shrine of the five rings",str(self.s["#10#"]))
        self.assertEqual(self.e["#3#"]["mdlid"],"EP587")
        for n in (204,205):
            reader=self.s[f"#{n}#"]
            self.assertEqual((reader["mdlid"],reader["pos"]),("EP646",[87,4,24,2]))
        self.assertEqual(self.e["#4#"]["reqs0"],[*story.OPEN,story.flag(story.STEP,0)])
        self.assertIn("hasDreamwalker",str(self.e["#4#"]))
        self.assertEqual(self.e["#4#"]["page"][1]["trigger"],6)
        for n,step in [(85,1),(86,2),(87,3),(88,4),(91,5),(204,5),(205,6),(89,6),(90,7)]:
            e=(self.s if n>100 else self.e)[f"#{n}#"]
            self.assertEqual(e["reqs0"][:5],story.step(step))
            p=e["page"][0]
            self.assertEqual(p["reqs"],e["reqs0"])
            self.assertEqual(p["cmdblock"][0]["reqs"],e["reqs0"])
            self.assertEqual(p["trigger"],2)

    def test_rewards_and_farewell(self):
        commands_in_scope=[c for mid,keys in story.SITES.items() for n in keys
                           for c in commands(self.maps[mid]["event"][f"#{n}#"])]
        self.assertEqual([c["itemid"] for c in commands_in_scope if c["cmd"]=="cmd_itemop"],["I174"])
        self.assertEqual([c["playerid"] for c in commands_in_scope if c["cmd"]=="cmd_memberop"],["P131"])
        self.assertFalse(any("clock" in c.get("code","") for c in commands_in_scope))
        gift=[c for c in commands(self.e["#87#"]) if c["cmd"]=="cmd_if"][-1]
        self.assertEqual(gift["reqs"],[story.flag("W",False)])
        self.assertEqual(gift["cmdblocks"][0][0]["itemid"],"I174")
        self.assertIn("hasDreamwalker",str(self.e["#87#"]))
        final=list(commands(self.e["#90#"]))
        leave=next(c for c in final if c["cmd"]=="cmd_memberop")
        self.assertIsNone(leave["slot"])
        self.assertLess(next(i for i,c in enumerate(final) if c.get("name")=="Shiba Ashimita"),final.index(leave))
        self.assertEqual([(c["lvar"],c["rvar"]) for c in final if c["cmd"]=="cmd_compute"],
                         [("G673",True),(story.STEP,0),("G1227",83),("G1228",41)])
        self.assertEqual(commands_in_scope.count(story.setv("G673")),1)
        self.assertEqual(commands_in_scope.count(story.setv("G672")),1)

    def test_routes(self):
        branch=[c for c in commands(self.e["#88#"]) if c.get("reqs")==story.HIGH]
        self.assertEqual(len(branch),1)
        high,low=branch[0]["cmdblocks"]
        self.assertIn("Most of the sick",str(high))
        self.assertIn(story.setv(story.STEP,6),high)
        self.assertIn(story.setv(story.STEP,5),low)
        self.assertIn("Some of the sick",str(self.s["#204#"]))
        for e,to in [(low,"M288"),(self.e["#91#"],"M288"),(self.s["#204#"],"M296"),
                     (self.s["#205#"],"M296")]:
            prompt=next(c for c in commands(e) if c["cmd"]=="cmd_choices")
            self.assertEqual(prompt["cmdblocks"][0][0]["dest"]["mapid"],to)
            self.assertEqual(prompt["cmdblocks"][1],[])


if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(case)
    elif sys.argv[1:2]==["--verify"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(case)
    else: unittest.main()
