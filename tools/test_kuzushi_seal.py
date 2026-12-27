"""Kuzushi, the broken seal, seventh day and old saves.

Run --engine all in order, then --verify all. All temporary saves are
from this bench. Never overwrite an occupied game slot.
mist -> week -> wait -> library. bound resumes from week.
road -> detour. early, late, archive and trial are independent.
mist week wait library road detour bound late early archive trial
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import kuzushi_seal as story
from test_camellia_dawn import commands
from test_sealed_library import through_library

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def verify(case,rows,log):
    team=re.findall(r"\[SEAL-TEAM\] (.*)",log)
    journals=re.findall(r"\[SEAL-JOURNAL\] (.*)",log)
    checks=re.findall(r"\[SEAL-CHECK\] \*custom-(\d+)",log)
    choices=re.findall(r"\[RT\] CHOICE \d+(?: \(auto\))?: (.*)",log)
    frames={a[0]:a[1:] for a in map(str.split,re.findall(r"\[SEAL-BEAT\] (.*)",log))}
    fight=case in ("road","mist","oldseal")
    mend=case in ("detour","week")
    paid=case in ("week","wait","library","detour","bound")
    door=case in ("wait","early","late")
    library=case in ("library","oldweek","archive")
    boost=case in ("mist","oldseal","oldweek","week","wait","bound","library")
    assert case in CASES+["oldseal","oldweek"]
    assert len(team)==len(rows)==len(journals)
    assert team[0].startswith("-P104") and "-P133" in team[0]
    assert ("-P131" in team[0])==(case!="archive")
    assert len(set(team[:-1] if library else team))==1,team
    assert log.count("VICTORY!!!")==int(fight)
    assert log.count("You stayed to save them. I grew while you were kind.")==int(fight and boost)
    if fight:
        assert "3" in checks and "80" in checks
        limits=re.findall(r"Oni no Kuzushi by .*? -> shields \d+/(\d+)",log)
        assert all(n==("11" if boost else "10") for n in limits),limits
        assert log.index("VICTORY!!!")<log.index("[SEAL-BEAT] collapse1170")
        for key in ("breath1090","roar661","wound738","collapse1170","collapse2130"):
            assert frames[key][1:4]==["1","0.000","1"],(key,frames)
        assert rows[-1][0]=="M295" and rows[-1][7]=="1"
    if mend:
        assert "80" in checks and "3" not in checks
        assert frames["kneel1100"][1:4]==["0","0.000","1"]
        assert float(frames["close1660"][2])>=8 and float(frames["close2720"][2])<.1
        assert log.count("MSG : The fever ends in a week.")==1
        assert rows[-1][0]=="M573" and rows[-1][7]=="2"
        landing=next(row for row in rows if row[0]=="M573")
        assert landing[16:18]==["23.50","21.00"]
        assert 167.95<int(landing[6])/3600-float(landing[-1])<=168.001
    if case=="detour": assert [row[0] for row in rows][:3]==["M295","M294","M295"]
    if case=="road": assert rows[0][0]=="M294" and rows[1][16:18]==["3.50","7.00"]
    if case=="bound": assert [row[0] for row in rows][:3]==["M573","M570","M573"]
    expected=[]
    if library: expected=["Go to the Shrine of the Five Rings.","Return to the sealed library."]
    if case in ("trial","week","bound"):
        expected=["Come back later."]
        assert rows[-1][7]=="2" and "release1060" not in frames
    if case in ("wait","early"):
        expected=["Wait here until the fever ends."]
        assert frames["wait780"][-1]=="1"
        assert 0<=float(rows[-1][-1])-int(rows[0][6])/3600<.09
    else: assert 0<=float(rows[-1][-1])-float(rows[0][-1])<.7
    if door:
        assert "94" in checks and frames["release1060"][-1]=="1"
        assert rows[-1][6:8]==["0","0"] and rows[-1][12]=="404"
    if case=="late":
        assert "fever has passed" in journals[0] and "wait780" not in frames
    if case=="early": assert "4d" in journals[0] or "3d 23h" in journals[0]
    if case=="archive":
        assert "9" in checks and "The bindings hang loose." in log
    if case=="trial":
        assert "9" in checks and "94" in checks
        assert log.count("Added to the court record.")==1
        assert log.index("Added to the court record.")<log.index("[SEAL-CHECK] *custom-94")<log.index("[RT] CHOICE")
    assert choices==expected,(case,choices)
    if library:
        assert rows[-1][0]=="M296" and rows[-1][4:6]==["1","1"]
        assert rows[-1][12:14]==["83","M297"]
        assert team[-1].startswith("-P104-P133 ") and "P131" not in team[-1]
        assert log.count("MSG : Got a Scroll: Dreamwalker.")==1
    assert len(set(row[6] for row in rows if row[7]=="2"))<=1
    for i,row in enumerate(rows):
        mid,grew,access,won,entered,complete,due,step,prize,scroll,hire,days,obj,to,x,z,px,pz,clock=row
        assert [grew,access,hire,days]==[str(int(boost)),"1","7","2"],row
        last=i==len(rows)-1
        assert int(won)==int(last or not fight)
        assert int(prize)==int(paid or (fight and last)),row
        assert int(scroll)==int(entered)==int(complete)==int(library and last),row
        assert (int(due)>0)==(step=="2")
        if mid=="M296": continue
        if mid in ("M294","M295"):
            assert [to,x,z]==["M295","42.00","10.00"]
            assert obj==("402" if won=="1" else "401" if mid=="M295" else "82"),row
        else:
            assert [to,x,z]==["M573","23.50","22.00" if step=="2" else "22.50"],row
            assert obj==("403" if step=="2" else "404")
        if obj=="403": assert "bound library door" in journals[i]
        elif obj!="82": assert journals[i]==story.OBJECTIVES[int(obj)-401],(row,journals[i])


def read_result(case):
    log=(OUT/("seal_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[SEAL\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE="G630,G651,G660,G662,G664,G665,G669,G1227=82,G293=7,G294=2"
def run(case, steps, x=78, z=20, start="M295", flags=BASE, save=None,
        extra=(), choice="0,1", party="P133,P131", hour=22.48, lead="P104", lv="51"):
    import playbot
    name = "seal_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("seal_" + uuid.uuid4().hex + ".bin")
    args = ["sealtrace " + case, f"clock {hour}", *extra]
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
    return (OUT / ("seal_" + seed) / "state.bin").read_bytes()


def reload_game(seed, case, steps, save=None, mid="M295", choice="1", extras=()):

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


WAIT=["wait 1730",CHECK]
def talk(x,z,aim,name):
    return [f"goto {x} {z} 15300","face "+aim,"wait 456",CHECK,f"shot @name_{name}","hold z 116"]
EAST=["goto 22 15 10500","goto 34 17 10600","goto 52 26 14300","goto 64 26 11200",
      "goto 76 20 13300"]
FIGHT=talk(81.5,20,"84 20","face")
WIN=["until G671 172000","untilmap M295 20400",*WAIT,"shot @name_fallen"]
MEND=[*talk(81.5,20,"84 20","mend"),"untilmap M573 32600",*WAIT,"shot @name_door"]
GATE=talk(47,41,"47 44","cord")

ENTER=["goto 55 21 11600","hold up 690","untilmap M295 21100",*WAIT,"shot @name_entry"]
WEST=["goto 76 20 10100","goto 64 26 12600","goto 52 26 14500","goto 34 17 19600",
      "goto 22 15 14200","goto 9 15 11300","goto 7 12 6900","untilmap M294 26000",*WAIT,"shot @name_exit"]
RELEASE=["wait 2270","untilmap M573 22100",*WAIT,"shot @name_open"]
LIBRARY=["goto 47 44.5 8900","hold up 636",*through_library(),CHECK,"shot @name_shelves"]
HALL=["goto 47 38 10500","goto 74 38 16400","goto 74 3 16300","hold down 500",
      "untilmap M570 21100",*WAIT,"shot @name_hall","goto 74 77 9200","hold up 536",
      "untilmap M573 24500",*WAIT,"goto 74 38 18300","goto 47 38 16000"]
SIGN=talk(50,41,"50 44","sign")
PENDING=BASE+",G671,G1751=2,G1750=685800,G1227=403"


def engine(case):
    if case=="road":
        return run(case,[*WAIT,*ENTER,*EAST,*FIGHT,*WIN],52,20,"M294",extra=["tank","encinc 0"],save=case)
    if case=="detour":
        return reload_game("road",case,[*WEST,*ENTER,*EAST,*MEND],save=case,extras=["encinc 0"])
    if case=="mist":
        return run(case,[*WAIT,*FIGHT,*WIN],flags=BASE+",G661",extra=["tank","encinc 0"],save=case)
    if case=="week":
        return reload_game("mist",case,[*MEND,*GATE,"wait 2150","untilmap M573 18050",*WAIT],
                           save=case,choice="1")
    if case=="wait":
        return reload_game("week",case,[*GATE,*RELEASE],mid="M573",choice="0",save=case)
    if case=="library":
        return reload_game("wait",case,LIBRARY,mid="M573",choice="0")
    if case=="bound":
        return reload_game("week",case,[*HALL,*GATE,*RELEASE],mid="M573",choice="1")
    if case in ("late","early"):
        return run(case,[*WAIT,*GATE,*RELEASE],47,41,"M573",PENDING,
                   choice="0",hour=215.5 if case=="late" else 94.5)
    if case=="archive":
        return run(case,[*WAIT,*SIGN,"wait 1430","untilmap M573 20400",*WAIT,*LIBRARY],
                    47,41,"M573",BASE+",G671",party="P133",choice="0")
    if case=="trial":
        return run(case,[*WAIT,*SIGN,"wait 2210","untilmap M573 27000",*WAIT,*GATE,*RELEASE],
                    50,41,"M573",PENDING+",G1730",choice="1")
    raise KeyError(case)


class Seal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps={mid:row for mid,row in json.loads((PROJECT/"data/map.json").read_bytes()).items()
                  if mid in story.SITES}
        cls.gvars=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_regenerate(self):
        import stage_quests, gen_maps
        maps,gv=deepcopy(self.maps),deepcopy(self.gvars)
        story.apply(maps,gv)
        self.assertEqual((maps,gv),(self.maps,self.gvars))
        self.assertEqual(list(stage_quests.STEPS[401-250:405-250]),list(story.OBJECTIVES))
        self.assertIn(story.MARKER,(PROJECT/"plugin/rokugan/RokuganMarker.sk").read_text(encoding="utf-8"))
        for mid,ids in story.SITES.items():
            before=gen_maps.make(mid)[1].ev
            fresh=deepcopy(before)
            stage_quests.retain_coast(mid,fresh,maps[mid])
            for n in ids:
                k=f"#{n}#"
                self.assertEqual(fresh[k],maps[mid]["event"][k])
            for k,e in before.items():
                if k not in {f"#{n}#" for n in ids}: self.assertEqual(fresh[k],e)
            for alias in ids[1:]:
                if f"#{alias}#" not in before:
                    collision=deepcopy(before)
                    collision[f"#{alias}#"]=before["#1#"]
                    self.assertRaises(ValueError,story.retain,mid,collision,maps[mid])
            del fresh[f"#{ids[-1]}#"]
            self.assertRaises(ValueError,story.retain,mid,before,{"event":fresh})
        gv[story.STEP]["name"]="occupied"
        self.assertRaises(ValueError,story.apply,maps,gv)

    def test_trigger(self):
        a=self.maps["M295"]["event"]
        for n,need in [(3,story.FIGHT),(80,story.MEND)]:
            e=a[f"#{n}#"]
            self.assertEqual(e["reqs0"],need)
            self.assertEqual(e["pos"],[84,2,20,2])
            self.assertEqual(e["page"][0]["reqs"],need)
            self.assertEqual(e["page"][0]["trigger"],2)
        c=a["#3#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
        branch=next(b for b in c if b["cmd"]=="cmd_if")
        self.assertEqual(branch["reqs"],[story.flag("G661")])
        self.assertEqual([b[-1]["gid"] for b in branch["cmdblocks"]],[86,85])
        self.assertEqual([b[-1]["losefunc"] for b in branch["cmdblocks"]],[0,0])
        self.assertEqual([i for i,b in enumerate(c) if b.get("lvar")=="G671"],[len(c)-4])
        self.assertLess(c.index(branch),len(c)-4)
        self.assertIn(story.setv(story.STEP,1),c[-4:])
        self.assertEqual(a["#81#"]["reqs0"],[*story.FIGHT,story.flag("G1227",82)])
        d=a["#80#"]["page"][0]["cmdblock"]
        self.assertEqual(d[-1]["dest"],{"mapid":"M573","pos":[23.5,None,21.,0.]})
        self.assertIn(story.setv(story.STEP,2),d)
        self.assertEqual(str(d).count("startFeverWeek"),1)
        self.assertFalse(any(q["cmd"]=="cmd_battle1" for q in commands(d)))

    def test_bound(self):
        e=self.maps["M573"]["event"]
        self.assertEqual(e["#8#"]["reqs0"],story.OPEN)
        self.assertEqual(e["#8#"]["dest"],{"mapid":"M296","evid":1})
        sign=e["#9#"]["page"]
        self.assertEqual(sign[1]["reqs"],story.OPEN)
        for n in (2,3):
            self.assertEqual(sign[n]["reqs"],[story.flag("G1730"),story.flag("G1732",False),
                                              story.flag("G1722",n==3)])
        self.assertIn("E11",str(sign[2]))
        self.assertEqual(e["#93#"]["reqs0"],[*story.OPEN,story.flag("G672",False),
                                             story.flag("G673",False),story.flag("G1227",82)])
        self.assertEqual(e["#93#"]["page"][0]["cmdblock"],[story.obj(404)])
        self.assertEqual(e["#94#"]["page"][0]["trigger"],1)
        self.assertEqual(e["#94#"]["reqs0"],story.BOUND)
        self.assertEqual(e["#94#"]["page"][0]["reqs"],story.BOUND)
        self.assertEqual(e["#94#"]["pos"],[47,4,44,0])
        self.assertEqual(str(e["#94#"]).count("finishFeverWeek"),1)


if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(case)
    elif sys.argv[1:2]==["--verify"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(case)
    else: unittest.main()
