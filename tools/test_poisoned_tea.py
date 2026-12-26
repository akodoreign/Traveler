"""Run --engine hall → resume → morning, then rest → rested.

Private saves from hall, resume and rest must exist before their respective
reloads. Run ship, night, legacy and directions independently.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import poisoned_tea as tea

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS="G054,G706,G707,G708,G709,G1227=193"
OUT=["goto 10 14 7800","goto 7 12 6000","untilmap M304 13500","wait 3500",CHECK]
BACK=["goto 55 20 6400","goto 57 25 6200","untilmap M306 14800","wait 1520",CHECK]
BED=["goto 13 14 6200","goto 19 14 6600","talkto 19 16"]


def run(case,steps,choices="0,0,0",flags=FLAGS,x=16,z=13,start="M305",extra=None,clock=14,save=None):
    import playbot
    name="tea_"+case
    output=ROOT/"_art/preview/bot"/name
    path=Path("tmp")/("tea_"+uuid.uuid4().hex+".bin")
    args=["clock "+str(clock)]+(extra or [])
    if save:
        args+=["teastate "+save+" "+path.as_posix()]
    _,late=playbot._launch(name,start,x,z,steps+["wait 720"],choice=choices,vars_=flags,
                            lead="P102",lv="12",extra=args,quiet=True,hidden=True,secs=215)
    log=(output/"log.txt").read_text(errors="replace")
    rows=[s.split() for s in re.findall(r"\[TEA\] (.*)", log)]
    print(case,*rows,sep="\n")
    if save:
        src=Path(playbot.TOOL)/path
        assert "[TEA-SAVE] saved guest" in log
        (output/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread","NOT set","NOT reached"," threw ","STUCK","AN ERROR"))
    return log,rows


def hall():
    steps=["wait 850","shot tea_hall_audience","until G710 23000","wait 1000",CHECK,
        "shot tea_hall_departure","goto 11 13 6500","goto 6 11 7200","untilmap M304 12500",
        "wait 3500",CHECK,"shot tea_hall_street","goto 39 20 6500","goto 55 20 11000",*BACK[1:],
        "shot tea_hall_arrival",*BED,"wait 2120",CHECK,"shot tea_hall_wait",
        "talkto 19 16","wait 2140","shot tea_hall_drink","until G1913 22000","wait 1100",
        CHECK,"shot tea_hall_bowl","goto 14 15 6200","talkto 14 13","until G1914 13000",
        "wait 1000",CHECK,"shot tea_hall_search",*OUT,*BACK,"shot tea_hall_home"]
    log,rows=run("hall",steps,choices="1,0,1",save="G1914")
    assert [r[2] for r in rows]==["297","297","298","298","299","300","300","300"]
    assert [r[5:] for r in rows]==[["M305","3.0","5.5"],["M304","28.5","12.5"],
        ["M306","9.5","8.0"],["M306","9.5","8.0"],["M306","7.0","6.5"],
        ["M306","8.0","7.5"],["M304","28.5","12.5"],["M306","8.0","7.5"]]
    assert 14.<=float(rows[3][4])<14.5 and 22.<=float(rows[4][4])<22.5
    assert rows[-1][1]=="111100000" and all(r[3]=="0" for r in rows)
    assert log.count("Oharu-sama!")==1 and "skip menu_save" not in log
    assert log.count("[BOWL] 1 8.00 1.11 7.50")>=2


def reload_game(seed,case,steps,save=None,choices="1,0,1,1"):
    import playbot
    payload=(ROOT/"_art/preview/bot"/("tea_"+seed)/"state.bin").read_bytes()
    assert len(payload)>1024
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot=next(n for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
    dest=saves/f"save{slot:03d}.bin"
    with dest.open("xb") as out:
        out.write(payload)
    try:
        log,rows=run(case,["untilmap M306 28000","wait 2400",CHECK]+steps,
                     choices,"G000",17,11,"M903",extra=[f"loadsave {slot}"],save=save)
        assert "LOADSAVE done on M306" in log
        return log,rows
    finally:
        if dest.exists() and dest.read_bytes()==payload:
            dest.unlink()


def resume():
    log,rows=reload_game("hall","resume",["shot tea_resume_loaded",
        "goto 16 13 6500","talkto 16 15","until G1915 16000","wait 820",CHECK,
        "shot tea_resume_checked","goto 19 14 6200","talkto 19 16","until G1916 16000",
        "wait 1800",CHECK,"shot tea_resume_seal","talkto 19 16","wait 1900",CHECK,
        "talkto 19 16","until G1917 13500","wait 1220",CHECK,"shot tea_resume_captain",
        *OUT,*BACK,"shot tea_resume_return"],save="G1917")
    assert [r[2] for r in rows]==["300","301","302","302","303","303","303"]
    assert [r[3] for r in rows]==["0","0","1","1","1","1","1"]
    assert log.count("Got Oharu's Seal.")==1 and "#186=side_tadayasu" in log
    assert rows[0][1]=="111100000" and rows[-1][1]=="111111100"
    assert 22.<=float(rows[3][4])<22.5 and 8.3<=float(rows[4][4])<8.6
    assert rows[-1][5:]==["M306","7.5","6.0"]


def morning():
    log,rows=reload_game("resume","morning",["shot tea_morning_start","goto 15 14 6200",
        "talkto 15 12","until G711 18000","wait 1570",CHECK,"shot tea_morning_done",
        *BED,"wait 1350",CHECK,*OUT,*BACK,"shot tea_morning_again"])
    assert rows[0][1:4]==["111111100","303","1"]
    assert all(r[1:4]==["111111110","86","1"] and r[5]=="M307" for r in rows[1:])
    assert log.count("A seal on a clerk")==1 and "CHOICE 1: Not yet." in log
    assert "Go and look, Gendo." in log and "Got Oharu's Seal." not in log


def rest():
    log,rows=reload_game("resume","rest",["goto 15 14 6200","talkto 15 12",
        "until G711 18000","wait 1580",CHECK],save="G711",choices="0")
    assert "CHOICE 0: Rest and save." in log and "skip menu_save" in log
    assert log.count("(Rested. HP and MP restored.)")==1
    assert rows[-1][1:4]==["111111110","86","1"]


def rested():
    log,rows=reload_game("rest","rested",[*BED,"wait 1080",CHECK])
    assert all(r[1:4]==["111111110","86","1"] and r[5]=="M307" for r in rows)
    assert "Go and look, Gendo." in log and "A seal on a clerk" not in log


def ship():
    log,rows=run("ship",["untilmap M305 16000","until G710 19000","wait 1100",
        CHECK,"vars G1398 G710 G711","shot tea_ship_hall"],start="M303",
        flags=FLAGS+",G1398=1",x=64,z=18)
    assert rows==[["M305","100000000","297","0",rows[0][4],"M305","3.0","5.5"]]
    assert "var G1398 = 0" in log and log.count("give them a minder.")==1


def legacy():
    log,rows=run("legacy",["wait 1350",CHECK,"shot tea_legacy_repaired",*BED,
        "wait 1050",CHECK,*OUT,*BACK],start="M306",flags=FLAGS+",G710,G711",x=9,z=14)
    assert all(r[1:4]==["100000010","86","0"] and r[5]=="M307" for r in rows)
    assert "Go and look, Gendo." in log and "Got Oharu's Seal." not in log


def directions():
    log,rows=run("directions",["wait 2250",CHECK,"vars G1398 G711","shot tea_directions_done"],
        start="M306",flags=FLAGS+",G710,G711,G1398=1086",x=9,z=14)
    assert rows[0][1:4]==["100000010","86","0"]
    assert "var G1398 = 0" in log and log.count("Objective: the dump above the sea")==1
    assert all(x not in log for x in ("A seal on a clerk","Got Oharu's Seal.","skip menu_save"))


def night():
    log,rows=run("night",["wait 1600",CHECK,*BED,"until G1913 14000","wait 670",CHECK,
        "goto 14 15 6200","talkto 14 13","until G1914 13000","wait 770",CHECK],
        start="M306",flags=FLAGS+",G710",x=9,z=14,clock=23)
    assert [r[2] for r in rows]==["298","299","300"]
    assert "Wait until night." not in log and all(23.<=float(r[4])<23.6 for r in rows)


def commands(b):
    for c in b:
        yield c
        for child in c.get("cmdblocks",[]):
            yield from commands(child)


def messages(ev,ids):
    return sorted((c.get("name",""),c["text"]) for i in ids
                  for page in ev[f"#{i}#"]["page"] for c in commands(page["cmdblock"])
                  if c["cmd"]=="cmd_showmsg")


class Poisoning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        import apply_dialog_fixes
        cls.maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.raw={m:gen_maps.make(m)[1].ev for m in ("M305","M306")}
        # In a build objective_pass follows make() and the ordinary dialogue
        # substitutions apply to every room after the map passes.
        raw=cls.raw["M306"]["#4#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        if raw[-1].get("cmd")=="cmd_showmsg":
            raw.append(tea.obj(86))
        for fix in apply_dialog_fixes.FIXES:
            if fix[:2]==("sub","M306"):
                raw[3]["text"]=raw[3]["text"].replace(fix[2],fix[3])

    def test_partial_builds_and_idempotence(self):
        for fresh in ((),("M305",),("M306",),("M305","M306")):
            maps={m:{"event":deepcopy(self.raw[m] if m in fresh else self.maps[m]["event"])}
                  for m in self.raw}
            flags={}
            tea.apply(maps,flags)
            once=deepcopy(maps)
            tea.apply(maps,flags)
            self.assertEqual(once,maps)
            self.assertEqual(set(flags),set(tea.FLAGS))
            for room,source,out in (("M305",6,[6]),("M306",4,[4,183,185,186,187])):
                ev=maps[room]["event"]
                self.assertEqual(messages(self.raw[room],[source]),messages(ev,out))
                for n in range(183,186 if room=="M305" else 188):
                    self.assertNotIn("rt_follow",ev[f"#{n}#"])

    def test_seal_once_and_objective_before_save(self):
        ev=self.maps["M306"]["event"]
        ending=ev["#186#"]["page"][0]["cmdblock"]
        self.assertEqual(ending[4],tea.setv("G711"))
        self.assertEqual(ending[5]["rvar"],86)
        self.assertEqual(ending[6],tea.code('::rpgvar["G1398"] = 1086;'))
        self.assertEqual(ending[7],self.raw["M306"]["#4#"]["page"][1]["cmdblock"][0]["cmdblocks"][0][16])
        self.assertEqual((ending[7]["text0"],ending[7]["text1"]),("Rest and save.","Not yet."))
        self.assertEqual(ending[8],tea.code('::rpgvar["G1398"] = 0;'))
        self.assertEqual(ending[10]["rvar"],86)
        allcmd=[c for e in ev.values() for page in e.get("page",[]) for c in commands(page["cmdblock"])]
        self.assertEqual(allcmd.count(tea.setv("G711")),1)
        self.assertEqual(sum("I178" in str(c) for c in allcmd if c["cmd"]=="cmd_itemop"),1)
        self.assertEqual(ev["#6#"]["reqs0"],[tea.flag("G711")])
        self.assertEqual(ev["#3#"]["reqs0"],[tea.flag("G710")])
        self.assertFalse(any(c["cmd"]=="cmd_mapmove" for c in commands(
            self.maps["M305"]["event"]["#6#"]["page"][1]["cmdblock"])))

    def test_wrapped_v210_and_original_source_match(self):
        ordinary=deepcopy(self.raw["M306"])
        wrapped=deepcopy(ordinary)
        source=wrapped["#4#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        source[16:17]=[tea.code('::rpgvar["G1398"] = 1086;'),source[16],
                       tea.code('::rpgvar["G1398"] = 0;')]
        tea.guest(ordinary)
        tea.guest(wrapped)
        self.assertEqual(ordinary,wrapped)

    def test_collision_does_not_silently_drop_a_resident(self):
        room=deepcopy(self.raw["M306"])
        room["#184#"]={"role":"rt_follow"}
        with self.assertRaises(ValueError):
            tea.guest(room)

    def test_objectives(self):
        steps=json.loads(Path(__file__).with_name("_objectives.json").read_bytes())
        self.assertEqual(tuple(steps[296:303]),tea.OBJECTIVES)
        self.assertIn("dump above the sea",steps[85])


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--engine":
        globals()[sys.argv[2]]()
    else:
        unittest.main()
