"""Use --engine report, fare and board in that order for the two reloads."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import silk_pier

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS="G054,G706,G707,G708,G709,G710,G711,G712,G713,G716,G720,G722,G723,G737,G726,G1227=86"
OUT=["goto 10 14 7800","goto 7 12 6000","untilmap M304 13500","wait 3580",CHECK]
BACK=["goto 57 20 9200","goto 57 25 6200","untilmap M306 14800","wait 1520",CHECK]
BED=["goto 13 14 6200","goto 19 14 6600","talkto 19 16","until G1933 18500","wait 1070",CHECK]
MAN=["goto 57 20 5800","goto 46 20 8600","goto 45 17 6200","talkto 45 15"]
GANGWAY=["goto 47 16 6200","goto 47 11 5900","talkto 47 9","until G727 18800","wait 1430",CHECK]


def run(case,steps,choices="0,0,0",flags=FLAGS,x=15,z=14,start="M306",extra=None,clock=15,save=None):
    import playbot
    name="pier_"+case
    output=ROOT/"_art/preview/bot"/name
    path=Path("tmp")/("pier_"+uuid.uuid4().hex+".bin")
    args=["clock "+str(clock),"piertrace "+case]+(extra or [])
    if save:
        args+=["pierstate "+save+" "+path.as_posix()]
    _,late=playbot._launch(name,start,x,z,steps+["wait 620"],choice=choices,vars_=flags,
                            lead="P102",lv="20",extra=args,quiet=True,hidden=True,secs=230)
    log=(output/"log.txt").read_text(errors="replace")
    rows=[s.split() for s in re.findall(r"\[PIER\] (.*)", log)]
    print(case,*rows,sep="\n")
    if save:
        src=Path(playbot.TOOL)/path
        assert "[PIER-SAVE]" in log
        (output/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread","NOT set","NOT reached"," threw ","STUCK","AN ERROR"))
    return log,rows


def report():
    log,rows=run("report",["wait 1560",CHECK,"shot pier_report_entry",*BED,
        "shot pier_report_watch",*OUT,*MAN,"wait 1530",CHECK,"shot pier_report_refuse",*BACK],
        choices="1,1",extra=["pierstart"],save="G1933")
    assert [r[2] for r in rows]==["304","305","305","305","305"]
    assert rows[0][6:9]==["M306","9.5","8.0"]
    assert rows[-1][6:9]==["M306","3.5","6.0"]
    assert all(15.<=float(r[5])<15.5 for r in rows)
    assert rows[-1][-2:]==["0","1"] and "[PURSE]" not in log


def dawn():
    log,rows=run("dawn",["wait 1560",CHECK,*BED,*OUT,*MAN,"until G1935 16500",
        "wait 1020",CHECK,"shot pier_dawn_paid",*GANGWAY,"shot pier_dawn_done"],
        choices="0,1",extra=["pierstart"],clock=7)
    assert [r[2] for r in rows]==["304","305","305","306","87"]
    assert rows[0][-2]=="0" and all(r[-2:]==["1","1"] for r in rows[1:])
    assert all(8.3<=float(r[5])<8.8 for r in rows[1:])
    assert "Wait at the pier" not in log
    assert "[PURSE]" in log and "[SKIFF]" in log and rows[-1][6]=="M315"


def boy():
    log,rows=run("boy",["wait 3410",CHECK,"talkto 45 15","wait 890",
        "vars G2562","talkto 45 15","until G2562 13500","wait 870",
        "talkto 45 15","wait 730",CHECK,"shot pier_boy_reminder"],
        flags=FLAGS+",G727,G2561",x=45,z=18,start="M304",choices="1,0",extra=["pierstart"])
    assert "var G2562 = false" in log and "He has my hat on." in log
    assert log.count("A Fare to Tortoise Island")==2 and "[PURSE]" not in log


def rescued():
    log,rows=run("rescued",["wait 3410",CHECK,"goto 45 17 6400","face 45 15",
        "wait 200","hold z 25","until G2564 16000","wait 1370",CHECK],
        flags=FLAGS+",G727,G2561,G2562,G2563",x=45,z=18,start="M304",
        choices="1",extra=["pierstart"])
    assert rows[-1][0]=="M304" and log.count("Got 800 zeni.")==1
    assert log.count("Got Healing Herb x2.")==1 and "Off to fish" not in log


def reload_game(seed,case,mid,steps,save=None,choices="0,0,0"):
    import playbot
    payload=(ROOT/"_art/preview/bot"/("pier_"+seed)/"state.bin").read_bytes()
    assert len(payload)>1024
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot=next(n for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
    dest=saves/f"save{slot:03d}.bin"
    with dest.open("xb") as out:
        out.write(payload)
    try:
        log,rows=run(case,["untilmap "+mid+" 28000","wait 3550",CHECK]+steps,
                     choices,"G000",17,11,"M903",extra=[f"loadsave {slot}"],save=save)
        assert "LOADSAVE done on "+mid in log
        return log,rows
    finally:
        if dest.exists() and dest.read_bytes()==payload:
            dest.unlink()


def fare():
    log,rows=reload_game("report","fare","M306",[*OUT,*MAN,"until G1935 17500",
        "wait 1090",CHECK,"shot pier_fare_paid","goto 47 20 7000",*BACK,*OUT],save="G1935")
    assert [r[2] for r in rows]==["305","305","306","306","306"]
    assert rows[0][-2:]==["0","1"] and rows[-1][-2:]==["1","1"]
    assert rows[-1][6:9]==["M304","23.5","4.5"]
    assert "Wait at the pier until morning." in log and "[PURSE]" in log
    assert log.count("pays a fisherman")==1 and "Off to fish" not in log


def board():
    log,rows=reload_game("fare","board","M304",["shot pier_board_token",*GANGWAY,
        "shot pier_board_done","goto 47 15 7900","goto 44 16 5600","face 45 15",
        "wait 200","hold z 25",
        "wait 1100",CHECK,"talkto 45 15","untilmap M492 24000","wait 1580",
        CHECK,"shot pier_board_sailing"],choices="1,0")
    assert [r[2] for r in rows]==["306","87","87","87"] and rows[-1][0]=="M492"
    assert all(r[3:5]==["1","1"] for r in rows)
    assert rows[1][6:9]==["M315","24.0","8.0"]
    assert "CHOICE 1: Not yet." in log and re.search(r"CHOICE 0(?: \(auto\))?: Take the ferry",log)
    assert "[SKIFF] 22.38 2.08 3.42" in log and "[PURSE]" not in log
    assert log.count("Off to fish, clerk?")==1 and log.count("The ferryman pushes off.")==1


class IsleDeparture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        full=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={k:{"event":full[k]["event"]} for k in ("M304","M306")}
        cls.raw={m:gen_maps.make(m)[1].ev for m in cls.maps}
        cls.street=cls.maps["M304"]["event"]
        cls.inn=cls.maps["M306"]["event"]

    def test_restoring_each_parent(self):
        import stage_quests
        for fresh in ((),("M304",),("M306",),("M304","M306")):
            maps=deepcopy(self.maps)
            for mid in fresh:
                rebuilt=deepcopy(self.raw[mid])
                stage_quests.retain_coast(mid,rebuilt,maps[mid])
                maps[mid]["event"]=rebuilt
            gvars={}
            silk_pier.apply(maps,gvars)
            self.assertEqual(set(gvars),set(silk_pier.FLAGS))
            self.assertEqual(gvars["G1934"]["type"],2)
            once=deepcopy(maps)
            silk_pier.apply(maps,gvars)
            self.assertEqual(once,maps)
            for k in ("#183#","#184#"):
                self.assertEqual(maps["M304"]["event"][k],self.street[k])
            self.assertEqual(maps["M304"]["event"]["#17#"]["page"][-2:],self.street["#17#"]["page"][-2:])
            self.assertIn("G1933",str(maps["M306"]["event"]["#188#"]))

    def test_fresh_both_and_directions(self):
        maps={k:{"event":deepcopy(v)} for k,v in self.raw.items()}
        # The normal generator adds this pair after the chapter card.
        block=maps["M306"]["event"]["#5#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        block.extend([silk_pier.obj(87),silk_pier.setv("G1228",20)])
        silk_pier.apply(maps,{})
        street=maps["M304"]["event"]
        ending=street["#184#"]["page"][0]["cmdblock"]
        self.assertEqual(ending[-2]["rvar"],87)
        self.assertEqual(ending[-1]["rvar"],20)
        self.assertEqual(ending.count(silk_pier.setv("G727")),1)
        self.assertNotIn("G727",str([c["lvar"] for c in
            maps["M306"]["event"]["#188#"]["page"][0]["cmdblock"] if "lvar" in c]))

    def test_optional_ferry_and_rescue(self):
        pages=self.street["#17#"]["page"]
        self.assertIn("NUM_I179",str(pages[1]))
        self.assertIn("M492",str(pages[1]))
        self.assertIn("G2562",str(pages[2]))
        self.assertIn("G2563",str(pages[3]))
        self.assertIn("G2564",str(pages[4]))
        self.assertEqual(pages[5]["reqs"],silk_pier.FARE)
        self.assertEqual(pages[6]["reqs"],silk_pier.BOARD)
        self.assertNotIn("cmd_itemop",str(pages[5:]))
        self.assertNotIn("cmd_itemop",str(self.street["#184#"]))
        self.assertEqual(self.street["#184#"]["page"][0]["reqs"],silk_pier.BOARD)
        self.assertEqual(self.inn["#188#"]["page"][0]["reqs"],silk_pier.REPORT)

    def test_objectives_and_pier_ids(self):
        registry=json.loads(Path(__file__).with_name("_objectives.json").read_bytes())
        self.assertEqual(tuple(registry[303:306]),silk_pier.OBJECTIVES)
        for k in ("#183#","#184#"):
            self.assertNotIn(k,self.raw["M304"])
        self.assertNotIn("#188#",self.raw["M306"])


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--engine":
        globals()[sys.argv[2]]()
    else:
        unittest.main()
