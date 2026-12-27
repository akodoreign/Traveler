"""Live coast scriptorium checks. Use --engine all then --verify all.
saw watch road desk copy advice escort return before legacy rest resume parting
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import coast_scriptorium as story
from test_camellia_dawn import commands

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def read_result(case):
    log=(OUT/("scribe_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[SCRIBE\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE="G630,G651,G660,G662,G664,G665,G669,G671,G672,G673,G1227=83,G1228=41"
def run(case, steps, x=42, z=17, start="M297", flags=BASE, save=None,
        extra=(), choice="1", party="", hour=22.48, lead="P104", lv="51"):
    import playbot
    name = "scribe_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("scribe_" + uuid.uuid4().hex + ".bin")
    args = ["scribetrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"scribesave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=315)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[SCRIBE-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def fixture(seed):
    if seed=="parting":
        return (OUT / "seal_lib_parting" / "state.bin").read_bytes()
    return (OUT / ("scribe_" + seed) / "state.bin").read_bytes()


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


def settle(mid="M297"):
    return ["untilmap "+mid+" 29000","wait 1750",CHECK]


DOOR=talk(42,21,42,24,"door")+settle("M338")+["shot @name_inside"]
WEST=talk(11,15,11,18,"desk")+settle("M338")
EAST=talk(29,16,29,19,"keiki")+settle("M338")
EXIT=talk(20,11,20,7,"exit")+settle()
AIDE=talk(51,18,51,21,"aide")+settle()+["shot @name_east"]
LAND=["goto 81 18 22800","goto 42 18 21500"]
HOME=["goto 48 18 11200","goto 81 18 21000","goto 81 49 20800","hold up 1200",*settle("M288")]
ROAD=["hold down 1250",*settle(),*LAND]
ALL=[*DOOR,*WEST,*EAST,*EXIT,*AIDE]
FULL=BASE+",G293=7,G294=2"


def coast_steps():
    """Walk the temple and back for the earlier recovery probe."""
    return [s for s in [*LAND,*ALL] if s!=CHECK and not s.startswith("shot ")]


def engine(case):
    if case=="saw":
        return run(case,[*settle(),*ALL],flags=BASE+",G622",hour=10)
    if case=="watch":
        return run(case,[*settle(),*ALL],flags=FULL+",G622,G623",party="P133,P100,P101",hour=23.98)
    if case=="road":
        return run(case,["wait 5800",*settle("M288"),*ROAD],122,8,"M288",FULL,save=case,party="P100,P101,P102")
    if case=="desk":
        return reload_game("road",case,[*LAND,*DOOR,*EXIT,*DOOR],save=case)
    if case=="copy":
        return reload_game("desk",case,[*WEST,*EXIT,*DOOR],save=case,mid="M338")
    if case=="advice":
        return reload_game("copy",case,[*EAST,*EXIT,*DOOR],save=case,mid="M338")
    if case=="escort":
        return reload_game("advice",case,[*EXIT,*AIDE],save=case,mid="M338")
    if case=="return":
        return reload_game("escort",case,[*DOOR,*EXIT,*HOME])
    if case=="before":
        return run(case,["wait 6300",*settle(),*talk(42,21,42,24,"sealed"),*settle()],flags="G630,G651",hour=10)
    if case=="legacy":
        return run(case,["wait 6300",*settle(),*DOOR,*EXIT],flags=BASE+",G683,G1398=1084,G1227=192",party="P133")
    if case=="rest":
        return run(case,["wait 6300",*settle(),*AIDE],51,18,flags=FULL+",G1753=4,G1227=413",choice="0",hour=1,save="menu")
    if case=="resume":
        return reload_game("rest",case,[*DOOR,*EXIT])
    if case=="parting":
        # Use the genuine library save from test_sealed_library --engine
        # ... parting. Walk from the imperial library onto the south road.
        path=["goto 12 16 14000","goto 6.45 15.32 9000","wait 260","hold down 1130",
              *settle("M573"),"goto 47 38 10500","goto 74 38 16400","goto 74 3 16300",
              "hold down 500",*settle("M570"),"goto 74 40 21300","goto 74 3 23100",
              "hold down 540",*settle("M568"),"goto 74 40 20700","goto 145 40 28400",
              "hold right 550",*settle("M515"),"goto 8 40 6600","goto 74 40 28400",
              "goto 74 3 20000","hold down 540",*settle("M288"),"goto 103 21 16900",
              "goto 122 21 14600","goto 122 8 15600",*ROAD,*DOOR,*EXIT]
        return reload_game("parting",case,path,mid="M296")
    raise KeyError(case)


class Scriptorium(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps={k:v for k,v in json.loads((PROJECT/"data/map.json").read_bytes()).items()
                  if k in ("M296","M297","M338")}
        cls.e=cls.maps["M297"]["event"]
        cls.s=cls.maps["M338"]["event"]
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_generator(self):
        import gen_maps,stage_quests
        maps,gv=deepcopy(self.maps),deepcopy(self.gv)
        story.apply(maps,gv)
        self.assertEqual((maps,gv),(self.maps,self.gv))
        self.assertEqual(list(stage_quests.STEPS[160:164]),list(story.OBJECTIVES))
        self.assertIn(story.MARKER,(PROJECT/"plugin/rokugan/RokuganMarker.sk").read_text(encoding="utf-8"))
        raw=gen_maps.make("M297")[1].ev
        fresh=deepcopy(raw)
        stage_quests.retain_coast("M297",fresh,maps["M297"])
        for n in story.SITES:
            self.assertEqual(fresh[f"#{n}#"],self.e[f"#{n}#"])
        self.assertEqual(fresh["#1#"],raw["#1#"])
        raw["#146#"]=raw["#1#"]
        self.assertRaises(ValueError,story.retain,"M297",raw,maps["M297"])
        del maps["M338"]["event"]["#3#"]
        self.assertRaises(ValueError,story.apply,maps,gv)

    def test_admission_and_revisits(self):
        self.assertEqual(self.e["#3#"]["page"][1]["trigger"],6)
        for site,n in [(self.e["#3#"],0),(self.s["#2#"],2),
                       (self.s["#3#"],3),(self.e["#147#"],4)]:
            req=story.step(n)
            self.assertEqual(site["reqs0"],req)
            page=site["page"][-1]
            self.assertEqual(page["reqs"],req)
            self.assertEqual(page["cmdblock"][0]["reqs"],req)
        self.assertEqual(self.e["#146#"]["reqs0"],[story.flag("G673")])
        self.assertEqual(self.s["#1#"]["page"][0]["cmdblock"],[story.go("M297",21.,10.5)])
        self.assertEqual(self.e["#4#"]["reqs0"],[story.flag("G698",False),story.flag("G673",False)])
        self.assertEqual(self.s["#6#"]["reqs0"],[story.flag("G698",False)])
        self.assertEqual([self.s[f"#{n}#"]["mdlid"] for n in [4,5,6]],["EP564","EP646","EP580"])
        slots={k:v for k,v in self.maps["M296"]["event"].items() if v.get("moveaction")=="rt_follow"}
        self.assertEqual({k:v for k,v in self.s.items() if v.get("moveaction")=="rt_follow"},slots)
        for path in ("data/mapdata/M338.bw","resource/native_environment/rows/M338.json"):
            self.assertTrue((PROJECT/path).stat().st_size>500)

    def test_history(self):
        cases=self.s["#3#"]["page"][0]["cmdblock"][0]["cmdblocks"][0][14:16]
        for saw,watch in [(0,0),(1,0),(0,1),(1,1)]:
            flags={"G622":saw,"G623":watch}
            lines=[next(c["text"] for c in commands(case) if c["cmd"]=="cmd_showmsg")
                   for case in cases if all(flags[r["lvar"]]==r["rvar"] for r in case["reqs"])]
            self.assertEqual(len(lines),int(bool(saw or watch)))
            if lines:self.assertIn("Every midnight" if watch else "Treaty City",lines[0])
        # The entrance, desks and steps retain the exact original dialogue
        # including all voice keys and acting tags from the single event.
        import hashlib
        messages=[c for c in commands([self.e["#3#"],self.e["#146#"],self.s,self.e["#147#"]])
                  if c["cmd"]=="cmd_showmsg" and c["text"] not in story.OBJECTIVES]
        self.assertEqual(len(messages),16)
        self.assertEqual(hashlib.sha256(json.dumps(messages,sort_keys=True).encode()).hexdigest(),
                         "d1c182942b92b94687b2403a4d01bedeab80a5ef657eb534206c7f12b76ae62f")

    def test_cliff_and_checkpoint(self):
        self.assertFalse(any(c.get("lvar")=="G683" for c in commands([self.e["#3#"],self.s])))
        c=self.e["#147#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
        self.assertIn("partyCount() < ::Rokugan.partyCap()",c[6]["code"])
        self.assertIn('playermap["P133"]) < 0',c[6]["code"])
        self.assertEqual([j["playerid"] for j in commands(c[7]) if j["cmd"]=="cmd_memberop"],["P133"])
        self.assertEqual(c[8:10],[story.setv("G683"),story.setv("G1753",0)])
        self.assertEqual([c[i]["code"] for i in [10,12]],['::rpgvar["G1398"] = 1084;','::rpgvar["G1398"] = 0;'])
        self.assertEqual([c[11][k] for k in ("text0","text1")],["Rest and save.","Not yet."])
        self.assertEqual(c[11]["cmdblocks"][0][-1]["key"],"menu_save")
        self.assertEqual((c[-1]["lvar"],c[-1]["rvar"]),("G1227",84))


def verify(case,rows,log):
    """Check every accepted Check, journal update and camera beat from the native log."""
    assert all(len(r)==18 for r in rows),rows
    stages={"saw":"11223344440","watch":"11223344440","road":"01",
            "desk":"1122222","copy":"2233333","advice":"3344444",
            "escort":"44440","before":"000","legacy":"00000","rest":"440",
            "return":"000000","resume":"00000","parting":"00000011222"}
    assert "".join(r[1] for r in rows)==stages[case],(case,rows)
    if case=="parting":
        assert [r[0] for r in rows[:7]]==["M296","M573","M570","M568","M515","M288","M297"]
        assert re.findall(r"\[SCRIBE-FIRST\] M\d+ (M\d+)",log)[:6]==[r[0] for r in rows[1:7]]
    if case=="return": assert rows[-1][0]=="M288"
    if case in ("desk","copy","advice","escort","return","resume","parting"):
        assert "LOADSAVE done on "+rows[0][0] in log
    if case in ("saw","watch","road","parting"): assert log.count("CHAPTER 4 - Howl.")==1
    else: assert "CHAPTER 4 - Howl." not in log
    journal=re.findall(r"\[SCRIBE-JOURNAL\] (.*)",log)
    party=re.findall(r"\[SCRIBE-TEAM\] (.*)",log)
    rooms=re.findall(r"\[SCRIBE-ROOM\] (.*)",log)
    assert len(journal)==len(party)==len(rows) and rooms==["1 1 1 0 1 1"]*sum(r[0]=="M338" for r in rows)
    full=case in ("road","desk","copy","advice","escort","return")
    joined=case in ("saw","rest")
    assert log.count("Doji Hayato joins the party.")==int(joined)
    if case=="watch":
        assert float(rows[0][17])<24<=float(rows[-1][17])
    hero="P104+0-W105+3-A111"
    hayato=" P133+0-W110+3-A100"
    crew=" P100+0-W101+2-A110+3-A173 P101+0-W100+3-A100"
    for i,r in enumerate(rows):
        mid,n=r[0],int(r[1])
        assert not i or 0<=float(r[17])-float(rows[i-1][17])<.4,(case,r)
        assert r[2]==str(int(case!="before")) and r[10]=="0" and r[11]==str(int(case=="parting"))
        assert r[4:6]==[str(int(case in ("watch","saw"))),str(int(case=="watch"))]
        assert r[6:8]==(["7","2"] if full or case in ("watch","rest","resume","parting") else ["0","0"])
        members=hero
        if full: members+=crew+" P102+0-W105+3-A100"
        elif case=="watch": members+=hayato+crew
        elif case in ("legacy","parting","resume") or (joined and i==len(rows)-1): members+=hayato
        assert party[i]==members,(case,i,party[i])
        if case=="before":
            assert mid=="M297" and r[3]=="0"
            continue
        if n:
            goal=(("M297",25.5,10.5) if n==4 else ("M297",21.,12.))
            if mid=="M338":
                goal=("M338",*{2:(5.5,9.),3:(14.5,9.5),4:(10.,3.75)}[n])
            assert journal[i]==story.OBJECTIVES[n-1]
            step=409+n
        elif case in ("road","parting"):
            step,goal=83,("M297",40.,10.)
            assert "Howl. Take the south road" in journal[i]
        else:
            step,goal=84,("M298",25.5,9.5)
            assert "east cliff path" in journal[i]
        assert r[3]==str(int(step==84)) and r[8:10]==[str(step),"41"],r
        assert (r[12],float(r[13]),float(r[14]))==goal,r
    if case in ("legacy","resume"):
        assert log.count("Resume scene 1084 on M297 after save")==1
        assert "Rested. HP and MP restored." not in log
    if case=="before": assert "*custom-146" not in log
    if case=="rest": assert "[SCRIBE-SAVE] M297 413 1084 0" in log and "skip menu_save" in log
    if case in ("desk","copy","advice"):
        assert [r[0] for r in rows[-3:]]==["M297","M297","M338"]
        assert "*custom-1\n" in log and "*custom-146\n" in log
    if case in ("legacy","resume","return","parting"): assert "BOT reached M338" in log and rows[-1][0]!="M338"
    play=case in ("saw","watch")
    ink=play or case=="copy"
    account=play or case=="advice"
    report=play or case in ("escort","rest")
    for text,present in [("A temple scriptorium. Monks copy",ink),("Last night it was stolen.",account),
                         ("Every midnight. I'm sorry",case=="watch"),("In Treaty City.",case=="saw"),
                         ("The Emerald Magistrates owe you",report),("I'd have to write that down.",report),
                         ("CHOICE 1: Not yet.",report and case!="rest"),
                         ("CHOICE 0: Rest and save.",case=="rest"),("HP and MP restored.",case=="rest")]:
        assert log.count(text)==int(present),(case,text)
    beats=[]
    if ink: beats+=["ink1350","binding1480"]
    if account: beats+=["loss1100","missing1140","take1690","take2460","take3740","answer798"]
    if report: beats+=["report1380","road1120"]
    seen=[b.split() for b in re.findall(r"\[SCRIBE-BEAT\] (.*)",log)]
    assert [b[0] for b in seen]==beats,(case,seen)
    for key,book,thief,visible,guest in seen:
        memory=key.startswith(("ink","binding","take"))
        assert bool(int(book))==memory and bool(int(thief))==key.startswith("take")
        assert bool(int(visible))!=memory
        assert bool(int(guest))==(key.startswith(("report","road")) and case!="watch")

if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(case)
    elif sys.argv[1:2]==["--verify"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(case)
    else: unittest.main()