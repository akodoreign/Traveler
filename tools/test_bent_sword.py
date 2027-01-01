"""Run --engine yard, resume, aftermath, defeat, later, opening, full and blocked separately.

Resume loads the private save made by yard after Kenzo's sword breaks.
Aftermath loads the private save made by resume before accepting the upgrade.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import bent_sword as sword

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS = "G010,G054,G216,G240,G249,G254,G255,G2511,G1227=215,G1244=7"
STAIR = ["goto 90 33 6500","goto 90 44 12000","untilmap M100 15000","wait 1140",CHECK]
UP = ["goto 56 30 9500","goto 68 30 13000","goto 85 30 14000","wait 660",CHECK,*STAIR]
TOP = ["goto 42 13 11000","wait 740",CHECK]
DOWN = ["goto 36 11 7400","goto 30 9 12000","untilmap M101 13500","wait 1200",CHECK]
AGAIN = ["goto 90 43 6600","untilmap M100 12000","wait 1300",CHECK]


def run(case, steps, choices="0,0", flags=FLAGS, x=51, z=28, start="M101", extra=None, party="", level="56"):
    import playbot
    name="tower_"+case
    _, late=playbot._launch(name,start,x,z,steps+["wait 720"],choice=choices,vars_=flags,party=party,
                            lead="P100",lv=level,extra=["clock 11"]+(extra or []),
                            quiet=True,hidden=True,secs=465 if case=="opening" else 285)
    log=(ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
    rows=[s.split() for s in re.findall(r"\[BENT\] (.*)", log)]
    print(case,*rows,sep="\n")
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread","NOT set","NOT reached"," threw ",
                                      "BOT STUCK","missing scene actor"))
    if case!="opening":
        assert all(row[3]=="215" for row in rows)
    return log, rows


def yard():
    import playbot
    path=Path("tmp")/("steel_"+uuid.uuid4().hex+".bin")
    steps=["wait 3200",CHECK,"shot tower_yard_step","talkto 51 31","wait 1700","shot tower_yard_brothers",
           "until G1616 21000","wait 1320",CHECK,*UP,"shot tower_yard_entry",*TOP,"shot tower_yard_troll",
           "talkto 44 14","wait 1030","shot tower_yard_hit","wait 4500",CHECK,"shot tower_yard_shard",
           *DOWN,*AGAIN,*TOP]
    log,rows=run("yard",steps,extra=["towerstate "+path.as_posix()])
    assert "[TOWER] saved tower" in log
    src=Path(playbot.TOOL)/path
    (ROOT/"_art/preview/bot/tower_yard/state.bin").write_bytes(src.read_bytes())
    src.unlink()
    assert [row[1] for row in rows] == ["00000","11000","11000","11000","11000","10000","10000","10000","10000"]
    assert [r[4:7] for r in rows]==[["M101","25.5","15.5"]]+[["M101","45.0","22.0"]]*2+[
        ["M100","22.0","7.0"]]*2+[["M100","19.0","7.0"],["M101","45.0","22.0"]]+[["M100","19.0","7.0"]]*2
    assert all(r[2]=="-P100" for r in rows)
    assert "#212=EP121" in log and log.count("Father's sword...!")==1
    assert all(t in log for t in ("[SIGN] 45.0 22.0 2","[SIGN] 22.0 7.0 2","[SIGN] 19.0 7.0 2"))
    times=re.findall(r"\[TIME\] live (\d+\.\d+)",log)
    assert len(times)==len(rows) and all(11.<=float(t)<11.9 for t in times)
    assert "/t_squat" in log and "#17=side_goro" not in log


def reload_game(seed,case,steps,extra=None):
    import playbot
    payload=(ROOT/"_art/preview/bot"/("tower_"+seed)/"state.bin").read_bytes()
    assert len(payload)>1024
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot=next(n for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
    dest=saves/f"save{slot:03d}.bin"
    with dest.open("xb") as out:
        out.write(payload)
    try:
        log,rows=run(case,["untilmap M100 28000","wait 2500",CHECK]+steps,
                     "0,0,0,0","G000",17,11,"M903",extra=[f"loadsave {slot}","tank"]+(extra or []))
        assert "LOADSAVE done on M100" in log
        return log,rows
    finally:
        if dest.exists() and dest.read_bytes()==payload:
            dest.unlink()


FIGHT=["goto 38 12 6400","talkto 38 14","until G1909 113000","untilmap M100 12500","wait 1260",CHECK]
FINISH=["goto 38 12 6400","talkto 38 14","until G292 24000","wait 1480",CHECK]


def resume():
    import playbot
    path=Path("tmp")/("after_"+uuid.uuid4().hex+".bin")
    log,rows=reload_game("yard","resume",["shot tower_resume_loaded",*FIGHT,
        "shot tower_resume_win",*DOWN,*AGAIN,*TOP,*FINISH,"shot tower_resume_done",*DOWN],
        extra=["towertrace","towerwon","towerstate "+path.as_posix()])
    assert "[TOWER] saved tower" in log
    src=Path(playbot.TOOL)/path
    (ROOT/"_art/preview/bot/tower_resume/state.bin").write_bytes(src.read_bytes())
    src.unlink()
    fall=re.search(r"\[PARAPET\] 1 ([\d.]+) ([\d.]+)",log)
    assert fall and float(fall[1])>9.6 and float(fall[2])>11.
    assert rows[0][1:7]==["10000","-P100","215","M100","19.0","7.0"]
    assert all(x in rows[0][7] for x in ("bent","shard","hilt"))
    assert all(11.<=float(t)<11.9 for t in re.findall(r"\[TIME\] live (\d+\.\d+)",log))
    x,z=map(float,re.search(r"\[BENT-ROOM\] ([\d.]+) ([\d.]+)",log).groups())
    assert (x-19)**2+(z-7)**2 >= .75**2, (x,z)
    assert all(row[1]=="10100" and row[2]=="-P100" for row in rows[1:5])
    assert rows[-1][1:4]==["10110","-P100","215"]
    assert "Father's sword...!" not in log and log.count("Hiruma Goro joins the party.")==1
    assert log.count("3 uses, and it ignores armour.")==1 and sword.OBJECTIVES[2] in log


def defeat():
    log,rows=run("defeat",["wait 1170",CHECK,"talkto 38 14","untilmap M101 115000","wait 3500",
                   CHECK,"shot tower_defeat_stair", *STAIR,*TOP],flags=FLAGS+",G1616",x=38,z=12,start="M100",
                   extra=["towerweak"],level="1")
    assert log.count("Give me another shot at it")==1 and "#203=side_goro" in log
    assert len(rows)==4 and rows[1][0]=="M101"
    assert all(row[1:4]==["10000","-P100","215"] for row in rows)


def aftermath():
    log,rows=reload_game("resume","aftermath",[*FINISH,*DOWN,*AGAIN,*TOP])
    assert rows[0][1:4]==["10100","-P100","215"]
    assert all(row[1:4]==["10110","-P100","215"] for row in rows[1:])
    assert "Goro joins the party." not in log and "#212=EP121" not in log
    assert log.count("3 uses, and it ignores armour.")==1


def opening():
    log,rows=run("opening",["until G010 24000","untilmap M810 120000",CHECK,
                            "until G011 150000","untilmap M110 135000","wait 1200",CHECK,
                            "vars G010 G011 G1227 G1340 G1341","shot tower_opening_office"],
                 flags="G1227=215",x=40,z=12,start="M100",extra=["tank"],level="13")
    assert "[ALARM] fixed 23." in log and "#212=EP121" not in log
    assert "[TIME] fixed " in log and "[TIME] in 6." in log
    assert rows[0][0]=="M100" and rows[1][0]=="M110"
    assert "BOT reached M810" in log and "BOT reached M110" in log
    assert rows[-1][2] == "-P100", rows[-1]
    beats = ("Rain. A war drum, slow.", "One of them has a hat.", "Grappling hooks clatter",
             "VICTORY!!", "The last goblin topples", "The map shows one road:",
             "A cramped garrison office.", "One and a half, Tomoe-sama.", "I'll take the cart.",
             "Objective: escort the supply cart")
    positions = [log.index(x) for x in beats]
    assert sorted(positions) == positions and all(log.count(x) == 1 for x in beats)
    combat = re.findall(r"\[RT\] stat (.+?) LV\d+ HP", log)
    assert len(combat) == 7 and combat.count("Goblin") == 3 and combat.count("Goblin in a Hat") == 1, combat
    for actor in ("Hiruma Natsuko", "Hida Sachiko", "Hiruma Ryoichi"):
        assert combat.count(actor) == 1, combat
    for k, v in {"G010":"true", "G011":"true", "G1227":"8", "G1340":"false", "G1341":"false"}.items():
        assert f"BOT var {k} = {v}\n" in log


def blocked():
    log,rows=run("blocked",["wait 1280",CHECK,*DOWN], flags=FLAGS+",G1616,G270",
                 x=38,z=12,start="M100")
    assert not any(s in log for s in ("#212=EP121","#210=side_goro","#203=side_goro",
                                      "#202=side_townguard","[SIGN] 45.0 22.0 2"))
    assert [r[0] for r in rows]==["M100","M101"]


def later():
    # Turn down the invitation after court, then accept and join Michio's
    # separate briefing. He can still call Goro away from the stair.
    flags=FLAGS+",G270,G286,G233,G234,G235,G236"
    steps=["wait 1300",CHECK,"shot tower_later_sit","talkto 51 31","wait 7500",CHECK,
           "talkto 51 31","until G1616 19000","wait 1320",CHECK,
           "goto 50 20 8600","goto 36 20 11500","talkto 36 24","until G1989 9000",
           "wait 2050",CHECK,"shot tower_later_table","until G1985 12800","wait 900",CHECK]
    log,rows=run("later",steps,"1,0",flags)
    assert [r[1] for r in rows]==["00000","00000","11000","11000","11000"]
    assert "CHOICE 1: Not now." in log and "I'll stay down here" in log
    assert "#16=side_goro" not in log and "#17=side_goro" in log
    assert "/t_squat" in log and "#203=side_goro" in log


def full():
    flags=FLAGS+",G270,G286,G1616,G608,G1340,G1341,G1342"
    steps=["wait 1130",CHECK,"talkto 38 14","until G1909 128000","wait 1210",CHECK,*FINISH]
    log,rows=run("full",steps,"0,0",flags,38,12,"M100",extra=["tank"],
                 party="P100,P120,P121,P124,P132")
    assert "I'll wait at the next inn" not in log and "party full (" not in log
    assert "Hiruma Goro joins the party." not in log and "[RT] join Hiruma Goro" not in log
    assert all(row[2]=="-P100-P120-P121-P124-P132" for row in rows)
    # G608, Yosai's travel flag, stays set through victory and the upgrade.
    assert [row[1] for row in rows] == ["10001", "10101", "10111"]


def commands(obj):
    if isinstance(obj,list):
        for child in obj:
            yield from commands(child)
    elif isinstance(obj,dict):
        if "cmd" in obj:
            yield obj
        for child in obj.values():
            yield from commands(child)


class BentSword(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        cls.maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.raw={m:gen_maps.make(m)[1].ev for m in ("M100","M101")}
        cls.road=cls.maps["M101"]["event"]
        cls.wall=cls.maps["M100"]["event"]

    def test_both_chapters_and_partial_regeneration(self):
        import gen_maps
        for fresh in ((),("M100",),("M101",),("M100","M101")):
            maps={m:{"event":deepcopy(self.raw[m] if m in fresh else self.maps[m]["event"])}
                  for m in self.raw}
            flags={}
            before=deepcopy(maps)
            sword.apply(maps,flags)
            once=deepcopy(maps)
            sword.apply(maps,flags)
            self.assertEqual(maps,once)
            gen_maps.migrate_journal_quest_acceptance(dict(self.maps,**maps))
            for key,entry in maps["M101"]["event"].items():
                if entry.get("mdlid")=="EP1169":
                    self.assertEqual(entry,once["M101"]["event"][key])
            self.assertEqual(set(flags),set(sword.FLAGS))
            for m,area in maps.items():
                for key,entry in before[m]["event"].items():
                    if entry.get("moveaction")=="rt_follow" or key=="#1#":
                        self.assertEqual(entry,area["event"][key])
            for n in (210,211,212,213):
                key=f"#{n}#"
                self.assertEqual(maps["M100"]["event"][key],self.wall[key])
            if not fresh:
                self.assertEqual(maps,before)

    def test_preexisting_follower_slot_is_rejected(self):
        maps={m:{"event":deepcopy(self.raw[m])} for m in self.raw}
        maps["M100"]["event"]["#212#"]=deepcopy(self.wall["#6#"])
        with self.assertRaises(ValueError):
            sword.apply(maps,{})
        self.assertEqual(maps["M100"]["event"]["#212#"]["moveaction"],"rt_follow")

    def test_chapter_checks_and_dialogue(self):
        import gen_maps
        def lines(obj):
            return [(c.get("name"),c["text"]) for c in commands(obj)
                    if c["cmd"]=="cmd_showmsg" and c["text"] not in sword.OBJECTIVES]
        original=deepcopy(gen_maps.GORO_SS2)
        _,yes,no=sword.source(original)
        for second,gate in enumerate((sword.EARLY,sword.LATE)):
            post=self.road[f"#{16+second}#"]["page"][0]
            self.assertEqual(post["reqs"],gate+sword.OPEN+[sword.flag("G1616",False)])
            self.assertEqual(lines(post),lines(original[:6])+lines(no))
            join,decline=post["cmdblock"][-1]["cmdblocks"]
            self.assertIn(sword.setv("G1616"),join)
            self.assertNotIn(sword.setv("G1616"),decline)
            attack=self.wall["#211#"]["page"][2*second]
            fight,finish=self.wall["#210#"]["page"][3*second+1:3*second+3]
            for pg in (attack,fight,finish):
                self.assertEqual(pg["reqs"][:len(gate)+2],sword.UP+gate+sword.OPEN)
            self.assertEqual(lines(attack),lines(yes[2:4]))
            self.assertEqual(lines(fight),lines(yes[:2]+yes[4:5]+yes[-1]["cmdblocks"][0][:1]))
            self.assertEqual(lines(finish),lines(yes[-1]["cmdblocks"][0][1:]))
            self.assertEqual(lines(self.road["#204#"]),lines(yes[-1]["cmdblocks"][1]))

    def test_battle_party_and_exact_upgrade(self):
        for offset in (0,3):
            battle,finish=self.wall["#210#"]["page"][1+offset:3+offset]
            cmds=list(commands(battle))
            self.assertEqual([(c["gid"],c["losefunc"]) for c in cmds if c["cmd"]=="cmd_battle1"],[(25,1)])
            self.assertEqual([(c["playerid"],c["slot"]) for c in cmds if c["cmd"]=="cmd_memberop"],
                             [("P123",-1),("P123",None)])
            self.assertNotIn(sword.setv("G292"),cmds)
            won,lost=next(c["cmdblocks"] for c in cmds if c.get("reqs")==[sword.flag("RESULT",1)])
            self.assertIn(sword.setv("G1909"),won)
            self.assertNotIn(sword.setv("G1909"),lost)
            self.assertEqual(lost[-1]["dest"]["mapid"],"M101")
            self.assertEqual(list(commands(finish)).count(sword.setv("G292")),1)
            self.assertIn(sword.flag("G1909"),finish["reqs"])
            self.assertIn(sword.flag("G292",False),finish["reqs"])
        objs=json.loads((ROOT/"tools/_objectives.json").read_bytes())
        self.assertEqual(tuple(objs[293:296]),sword.OBJECTIVES)
        from human_fit import read
        for name in ("bent","whole","shard","hilt"):
            for suffix in (".pm",".mdl"):
                self.assertTrue(read("resource/native_environment/hiruma_"+name+suffix))


if __name__=="__main__":
    if "--engine" in sys.argv:
        {f.__name__:f for f in (yard,resume,aftermath,defeat,later,opening,full,blocked)}[sys.argv[-1]]()
    else:
        unittest.main()
