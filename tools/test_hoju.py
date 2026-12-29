"""Isolated Phoenix I field and save probes. Run --engine all in order.

defer cry heal vigil dawn late order meet old full chest leave bless silent salt detour
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import hoju_study as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()
FLAGS = "G585,G586,G1227=187"
INTERACT = ["wait 335", "hold z 105"]
# Follow the paved strip between the pond and the study. A straight diagonal
# makes the bot jump against the study wall and sometimes miss the shrine.
GARDEN_WALK = ["goto 22 14.2 7800", "goto 44 14.2 10500", "goto 51 14.3 5600"]


def read_result(case):
    log=(OUT/("hoju_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[HOJU\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",len(rows),*rows[-1])
    return rows,log


def run(case, steps, x=19, z=13, start="M253", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="", hour=20, lead="P104"):
    import playbot
    name = "hoju_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("study_" + uuid.uuid4().hex + ".bin")
    args = ["hojutrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"hojusave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv="3", choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=164)
    assert not late,case
    rows,log = read_result(case)
    if save:
        src = Path(playbot.TOOL)/target
        assert "[HOJU-SAVE]" in log
        (OUT/name/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    return rows, log


def reload_game(seed, case, steps, save=None, mid="M253", choice="0,0", extras=()):

    import playbot
    payload = (OUT / ("hoju_" + seed) / "state.bin").read_bytes()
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


def engine(case):
    start=["wait 2160",CHECK,"shot @name_desk"]
    bed=["face 21 12",*INTERACT,"until G1886 6400","wait 1750",CHECK,"shot @name_laid"]
    if case=="defer":
        return run(case,[*start,*bed],save="G1886",choice="1")
    if case=="cry":
        return reload_game("defer",case,["face 21 12",*INTERACT,"wait 1910",CHECK,"shot @name_sleep","until G1887 9600",
               "wait 295",CHECK,"shot @name_collapse","wait 2730",CHECK,"shot @name_help"],save="G1887")
    if case=="heal":
        return reload_game("cry",case,["face 16 15",*INTERACT,"wait 1570","shot @name_path","until G1888 7700","wait 930",CHECK],save="G1888")
    if case=="vigil":
        return reload_game("heal",case,["goto 25.5 14.2 8600","hold up 1090","untilmap M281 22100","wait 2200",CHECK,
                  *GARDEN_WALK,"face 51 17",*INTERACT,"wait 2220","shot @name_plea","wait 3510","shot @name_hands",
                  "until G1889 12600","wait 1620",CHECK],save="G1889",choice="1")
    if case=="dawn":
        return reload_game("vigil",case,["face 51 17",*INTERACT,"untilmap M252 20600","wait 2260",CHECK,
                   "shot @name_riders"],mid="M281",save="G590")
    if case=="order":
        return reload_game("dawn",case,["goto 109 26.4 9300","face 109 29",*INTERACT,"wait 1240","shot @name_riders",
                    "until G1891 14200","wait 1150",CHECK],mid="M252",save="G1891")
    if case=="meet":
        return reload_game("order",case,["goto 106 22.4 8800","face 106 25",*INTERACT,
                    "wait 1790","shot @name_prayer","until G591 20500","wait 1660",CHECK,"shot @name_party"],mid="M252",save="G591")
    study=["goto 101 30.4 9800","hold up 1240","untilmap M253 18900","wait 2150",CHECK]
    city=["goto 11.8 14.6 6100","goto 6.5 13.7 8200","hold down 1080","untilmap M252 19900","wait 2210",CHECK]
    if case=="late":
        return reload_game("vigil",case,["face 51 17",*INTERACT,"untilmap M252 21400","wait 2010",CHECK],mid="M281")
    if case=="old":
        return run(case,["wait 2420",CHECK,"goto 112 26 9300",CHECK,*study,*city,"goto 109 26 9640","face 109 29",*INTERACT,
                     "until G1891 15300","wait 915",CHECK],102,30,"M252","G585,G586,G588,G590,G1227=187",hour=8)
    if case=="full":
        return run(case,["wait 4640",CHECK,"goto 106 22.5 8300","shot @name_road","face 106 25",*INTERACT,"until G591 19700","wait 1360",CHECK],
                 109,26.45,"M252","G585,G586,G588,G590,G1891,G1227=365",party="P132,P124,P123",hour=7)
    if case in ("chest","leave"):
        return reload_game("meet",case,[*study,"goto 16 12.8 10200","face 16 15",*INTERACT,"until G1661 17900",
                      "wait 4210",CHECK],mid="M252",choice="0,1" if case=="chest" else "1,1")
    if case in ("bless","silent"):
        before=case=="bless"
        outcome=["wait 1430","shot @name_nun","until G605 12500","wait 1310"] if before else ["wait 2910"]
        return run(case,["wait 4130",CHECK,"goto 84.55 21.85 4100","wait 570","shot @name_shrine","face 85 24",*INTERACT,
                   "wait 1660","goto 86 17.5 6100","face 86 20",*INTERACT,*outcome,CHECK],84.35,18,"M252",
                   flags=FLAGS if before else "G585,G588,G590,G1227=364",choice="0" if before else "1")
    if case=="salt":
        return run(case,["wait 2310",CHECK,"face 51 17",*INTERACT,"until G593 13100","wait 1210",CHECK,
                   "face 51 17",*INTERACT,"wait 1980",CHECK],51,14.8,"M281")
    if case=="detour":
        return reload_game("cry",case,["goto 25.5 14.2 8600","hold up 1090","untilmap M281 22100","wait 2230",CHECK,
                *GARDEN_WALK,"face 51 17",*INTERACT,"wait 2160",CHECK,
                "goto 44 14.2 5900","goto 22 14.2 10500","goto 4.5 18 10000","hold left 1840","untilmap M253 21100","wait 2140",CHECK,
                "goto 16 13 9400","face 16 15",*INTERACT,"until G1888 10000","wait 1220",CHECK])
    raise ValueError(case)


def verify(case,rows,log):
    final=rows[-1]
    expect={
        "defer": ("M253","100000000000",360),
        "cry": ("M253","110000000000",361),
        "heal": ("M253","111000000000",362),
        "detour": ("M253","111000000000",362),
        "vigil": ("M281","111100010000",363),
        "dawn": ("M252","111110010000",364),
        "late": ("M252","111110010000",364),
        "order": ("M252","111111010000",365),
        "old": ("M252","000011010000",365),
        "full": ("M252","000011110000",44),
        "meet": ("M252","111111110000",44),
        "chest": ("M253","111111110011",45),
        "leave": ("M253","111111110010",45),
        "bless": ("M252","000000000100",187),
        "silent": ("M252","000010010000",364),
        "salt": ("M281","000000001000",187),
    }
    assert (final[0],final[1],int(final[2]))==expect[case],(case,final)
    if case not in ("defer","old","bless","silent","full","salt"):
        assert "LOADSAVE done on " in log
    goals={187:("M253","10.5","6.0"),360:("M253","10.5","6.0"),361:("M253","8.0","7.5"),
           362:("M281","25.5","8.5"),363:("M281","25.5","8.5"),364:("M252","54.5","14.5"),
           365:("M252","53.0","12.5"),44:("M253","8.0","7.5")}
    elapsed=0.
    for row in rows:
        mid,flags,step,g,x,z,h,night,party,_,_=row
        assert elapsed<=float(h),row
        elapsed=float(h)
        if flags[1]=="1": assert int(night)==30,row
        if case!="old" and not (case=="cry" and step=="360") and int(step) in goals:
            assert (g,x,z)==goals[int(step)],row
        want="-P104-P132-P124-P123" if case=="full" else "-P104-P131" if flags[6]=="1" else "-P104"
        assert party==want,row
    expected_horses={"bless":[0,0],"silent":[2,2],"dawn":[2],"order":[2,2],"meet":[2,0],"full":[2,0]}
    if case in expected_horses:
        horses=[int(n) for n in re.findall(r"\[HORSES\] (\d+)",log)]
        assert horses==expected_horses[case],(case,horses)
    if case=="cry": assert 23.<=elapsed<23.5 and "Sensei! Sensei!" in log
    if case=="vigil":
        assert "Please. Please answer." in log and "Not yet." in log
        assert 23.<=elapsed<23.75
    if case=="dawn": assert 30.<=elapsed<30.45
    if case=="late": assert 82.<=elapsed<82.45
    if case in ("dawn","late"): assert "Morning." in log and "Phoenix riders muster" not in log
    if case=="meet": assert log.count("Shiba Ashimita joins the party.")==1
    if case=="full": assert "Shiba Ashimita joins the party." not in log
    if case=="old":
        assert [r[0] for r in rows]==["M252","M252","M253","M252","M252"]
        assert all(r[1]=="000010010000" and tuple(r[3:6])==goals[364] for r in rows[:-1])
        assert log.count("Phoenix riders muster")==1
    if case=="detour":
        assert "Sensei needs me." in log and "The cook" not in log
        assert [r[0] for r in rows]==["M253","M281","M281","M253","M253"]
    if case=="salt":
        assert "The cook" in log and "Go to bed, little Isawa" in log
    if case in ("chest","leave","bless"):
        items=re.findall(r"\[ITEMS\] (\d+) (\d+)",log)
        assert items[-1]==(str(int(case=="chest")),str(2*int(case=="bless"))),items
    if case=="silent":
        assert "Since Hoju died" in log and "Leave her be." in log and "Got Rejuvenating Tea" not in log
    if case=="bless":
        assert "Kamatori's shrine." in log and "Since Hoju died" not in log


def commands(data):
    if isinstance(data,list):
        for child in data: yield from commands(child)
    elif isinstance(data,dict):
        if "cmd" in data: yield data
        for child in data.values(): yield from commands(child)


class HojuStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_regeneration(self):
        import gen_maps,stage_quests
        maps={mid:deepcopy(self.maps[mid]) for mid in story.EDITED}
        gv=deepcopy(self.gv)
        for mid,numbers in story.EDITED.items():
            _,built=gen_maps.make(mid)
            stage_quests.retain_coast(mid,built.ev,self.maps[mid])
            for n in numbers:
                self.assertEqual(maps[mid]["event"][f"#{n}#"],built.ev[f"#{n}#"])
        for _ in range(2): story.apply(maps,gv)
        self.assertEqual(gv,self.gv)
        self.assertEqual(maps,{mid:self.maps[mid] for mid in story.EDITED})
        self.assertEqual(stage_quests.STEPS[110:116],story.OBJECTIVES)
        with self.assertRaises(ValueError): story.apply(maps,{"G1889":{"name":"occupied"}})
        with self.assertRaises(ValueError): story.retain("M252",{"#160#":{}},maps["M252"])

    def test_desk_and_vigil(self):
        room=self.maps["M253"]["event"]
        garden=self.maps["M281"]["event"]["#2#"]["page"]
        self.assertEqual(room["#2#"]["dest"]["mapid"],"M281")
        for pg in room["#7#"]["page"][1:3]:
            offer=pg["cmdblock"][-1]
            self.assertEqual([offer["text0"],offer["text1"]],["Go to bed.","Not yet."])
            self.assertIn(story.setv("G1887"),offer["cmdblocks"][0])
            self.assertNotIn(story.setv("G590"),list(commands(offer)))
        for pg in garden[6:]:
            keep=pg["cmdblock"][-1]
            wake=keep["cmdblocks"][0]
            self.assertEqual(wake[4]["text"],"Morning.")
            self.assertTrue(wake[4]["rtKeepClock"])
            self.assertEqual(wake[-3:-1],[story.setv("G590"),story.obj(364)])
            self.assertEqual(wake[-1]["dest"],{"mapid":"M252","pos":[51.,None,15.5,0.]})
        self.assertEqual(list(commands(garden)).count(story.setv("G588")),1)
        for k in ("G593","G594","G595","G587","G1661"):
            self.assertIn(k,str(room)+str(self.maps["M281"]["event"]["#3#"])+str(garden))

    def test_poses_and_cues(self):
        import audit_scene_staging as audit
        import hoju_motion
        from motfile import load
        bank=load(PROJECT/"resource/native_environment/hoju_night.mot")["parts"]
        self.assertEqual(len(bank),66)
        for bone in bank:
            self.assertEqual(len(bone["keys"]),hoju_motion.FRAMES)
        self.assertIn("walk",audit.cues("Ashimita falls in beside him."))
        self.assertIn("meet",audit.cues("Phoenix riders muster."))
        self.assertIn("object",audit.cues("Haruki raises his hands."))
        self.assertIn("object",audit.cues("Haruki casts Path to Inner Peace."))

    def test_dawn(self):
        court=self.maps["M252"]["event"]
        for n in range(13,18):
            reqs=court[f"#{n}#"]["reqs0"]
            self.assertIn(story.flag("G590"),reqs)
            self.assertIn(story.flag("G591",False),reqs)
        self.assertIn(story.flag("G1351",False),court["#15#"]["reqs0"])
        shiba = court["#15#"]
        effective = shiba["page"][0].get("reqs") or shiba["reqs0"]
        self.assertCountEqual(effective, shiba["reqs0"])
        self.assertEqual(court["#18#"]["pos"],[109,4,29,2])
        self.assertEqual(court["#160#"]["pos"],[106,4,25,2])
        self.assertNotIn(story.setv("G591"),list(commands(court["#18#"])))
        join=list(commands(court["#160#"]))
        self.assertIn("::Rokugan.partyCount() < ::Rokugan.partyCap()",str(join))
        self.assertEqual([c["playerid"] for c in join if c["cmd"]=="cmd_memberop"],["P131"])
        self.assertEqual(join.count(story.setv("G591")),1)
        self.assertEqual(join[-1],dict(story.obj(44),desc="RT objective"))
        self.assertEqual(court["#23#"]["pos"],court["#24#"]["pos"])
        self.assertIn(story.flag("G1888",False),court["#23#"]["page"][1]["reqs"])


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
