"""Run --engine mat before reload and full before inn."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import muika_dump as dump

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS="G054,G706,G707,G708,G709,G710,G711,G1227=86"
HILL=FLAGS+",G1805,G1806,G1807,G1808,G1227=310"
OUT=["goto 56 22 7900","goto 78 22 11500","goto 102 21 13500","untilmap M304 14000",
     "wait 3110",CHECK]
BACK=["goto 10 20 10100","goto -1 20 8400","untilmap M307 16000","wait 1740",CHECK]
MONK=["goto 55 20 5700","goto 55 18 6200","talkto 53 17","wait 1050",
      "shot dump_bite","until G712 20500","wait 1350",CHECK]


def run(case,steps,choices="0,0,0",flags=FLAGS,x=93,z=22,start="M307",extra=None,party="",save=None):
    import playbot
    name="dump_"+case
    out=ROOT/"_art/preview/bot"/name
    path=Path("tmp")/("dump_"+uuid.uuid4().hex+".bin")
    args=["clock 14"]+(extra or [])
    if save:
        args+=["dumpstate "+save+" "+path.as_posix()]
    steps=[s.replace("shot dump_bite","shot "+name+"_bite") for s in steps]
    _,late=playbot._launch(name,start,x,z,steps+["wait 620"],choice=choices,vars_=flags,party=party,
                            lead="P102",lv="12",extra=args,quiet=True,hidden=True,secs=235)
    log=(out/"log.txt").read_text(errors="replace")
    rows=[s.split() for s in re.findall(r"\[DUMP\] (.*)",log)]
    print(case,*rows,sep="\n")
    if save:
        src=Path(playbot.TOOL)/path
        assert "[DUMP-SAVE]" in log
        (out/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread","NOT set","NOT reached"," threw ","STUCK","AN ERROR"))
    return log,rows


def mat():
    steps=["wait 1550",CHECK,"goto 68 22 11500","goto 54 22 7700","shot dump_mat_heap",
        "goto 46 22 7300","talkto 46 24","until G1806 12000","wait 890",
        CHECK,"shot dump_mat_muika","goto 40 23 6300","talkto 40 25","until G1807 12000",
        "wait 790",CHECK,"shot dump_mat_tarp",*OUT,*BACK,"shot dump_mat_return"]
    log,rows=run("mat",steps,save="G1807")
    assert [r[:2] for r in rows]==[["M307","100000000"],["M307","110000000"],
        ["M307","111000000"],["M304","111000000"],["M307","111000000"]]
    assert [r[3:] for r in rows[:3]]==[["307","M307","23.0","12.0"],
        ["308","M307","20.0","12.5"],["309","M307","25.0","10.5"]]
    assert rows[-1]==rows[2] and log.count("[MAT] 13.35")==2


def short():
    log,rows=run("short",["wait 1960",CHECK,"shot dump_short_before",*MONK,
                       "shot dump_short_join"],flags=HILL,x=49,z=22)
    assert rows[0][3:]==["310","M307","26.5","8.5"]
    assert rows[1]==["M307","111111110","-P102-P132","88","M308","7.5","7.0"]
    assert log.count("Togashi Yosai joins")==1 and "[VISIBLE] M307 #2 side_yosai" in log


def reload_game(seed,case,mid,steps,choices="0,0,0"):
    import playbot
    payload=(ROOT/"_art/preview/bot"/("dump_"+seed)/"state.bin").read_bytes()
    assert len(payload)>1024
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot=next(n for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
    dest=saves/f"save{slot:03d}.bin"
    with dest.open("xb") as out:
        out.write(payload)
    try:
        log,rows=run(case,["untilmap "+mid+" 28000","wait 2660",CHECK]+steps,
                     choices,"G000",17,11,"M903",extra=[f"loadsave {slot}"])
        assert "LOADSAVE done on "+mid in log
        return log,rows
    finally:
        if dest.exists() and dest.read_bytes()==payload:
            dest.unlink()


def reload():
    log,rows=reload_game("mat","reload","M307",[
        "shot dump_reload_arm","goto 46 22 6500","talkto 46 24","until G730 13000",
        "wait 730",CHECK,"goto 50 23 5800","talkto 50 21","wait 540","shot dump_reload_earth",
        "until G1808 12500","wait 710",CHECK,*MONK,"shot dump_reload_done",*OUT])
    assert [r[1] for r in rows]==["111000000","111000001","111100001","111111111","111111111"]
    assert [r[3] for r in rows]==["309","309","310","88","88"]
    assert rows[-1]==["M304","111111111","-P102-P132","88","M308","7.5","7.0"]
    assert log.count("Togashi Yosai joins")==1 and log.count("[MAT] 13.35 fruit 1")==3


def full():
    log,rows=run("full",["wait 1700",CHECK,*MONK,"shot dump_full_join",*OUT],
                 flags=HILL,x=49,z=22,party="P102,P120,P121,P124",save="G712",extra=["dumpstreet"])
    assert [r[1] for r in rows]==["111100000","111111000","111111000"]
    assert all(r[2]=="-P102-P120-P121-P124" for r in rows)
    assert rows[-1][3:]==["88","M308","7.5","7.0"] and "[DUMP-SAVE] M304" in log
    assert "Party full. Find Yosai" in log and "Togashi Yosai joins" not in log


def with_yosai():
    log,rows=run("with_yosai",["wait 1700",CHECK,"shot dump_with_yosai_start",*MONK,
                   "shot dump_with_yosai_join"],flags=HILL+",G607,G608",
                 x=49,z=22,party="P102,P132")
    assert [r[1] for r in rows]==["111101110","111111110"]
    assert all(r[2]=="-P102-P132" for r in rows) and rows[-1][3]=="88"
    assert "[VISIBLE] M307 #2 " not in log and "[MAT] 13.35 fruit 1" in log
    assert "Togashi Yosai joins" not in log


SEEK=["goto 14 14 5900","goto 14 17 6200","talkto 12 17","wait 1750",CHECK]


def inn():
    log,rows=reload_game("full","inn","M304",[
        "goto 43 20 9400","goto 56 20 9200","goto 57 25 5900",
        "untilmap M306 14500","wait 1710",CHECK,*SEEK,"shot dump_inn_waiting"],
        choices="1,1")
    assert [r[0] for r in rows]==["M304","M306","M306"]
    assert all(r[1:]==["111111000","-P102-P120-P121-P124","88","M308","7.5","7.0"] for r in rows)
    assert "bench warm" in log and log.count("[VISIBLE] M306 #82 side_yosai")==2


def room():
    log,rows=run("room",["wait 1700",CHECK,*SEEK,"shot dump_room_rehired"],
        start="M306",x=7,z=14,flags=FLAGS+",G712,G607,G1227=88",party="P102,P120,P121")
    assert rows[-1]==["M306","000011110","-P102-P120-P121-P132","88","M308","7.5","7.0"]
    assert log.count("[VISIBLE] M306 #82 side_yosai")==1


class Mortician(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        cls.raw=gen_maps.make("M307")[1].ev
        cls.shipped=json.loads((PROJECT/"data/map.json").read_bytes())["M307"]["event"]

    def test_rebuild(self):
        fresh=deepcopy(self.raw)
        entry=fresh["#4#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        if entry[-1]["cmd"]=="cmd_showmsg":
            entry.append(dump.obj(88))
        maps={"M307":{"event":fresh}}
        gvars={}
        dump.apply(maps,gvars)
        self.assertEqual(set(gvars),set(dump.FLAGS))
        once=deepcopy(maps)
        dump.apply(maps,gvars)
        self.assertEqual(once,maps)
        self.assertEqual(fresh["#5#"]["page"][:-1],self.raw["#5#"]["page"])
        self.assertEqual(fresh["#6#"],self.raw["#6#"])

        def lines(x):
            if isinstance(x,dict):
                if x.get("cmd")=="cmd_showmsg":
                    yield (x.get("name"),x.get("text"),x.get("emo"))
                for value in x.values():
                    yield from lines(value)
            elif isinstance(x,list):
                for value in x:
                    yield from lines(value)
        before,after=Counter(lines(self.raw)),Counter(lines(fresh))
        self.assertFalse(before-after)
        self.assertEqual(sum((after-before).values()),1)
        self.assertIn("Party full",next(iter(after-before))[1])

    def test_arrival_and_repeat(self):
        page=self.shipped["#4#"]["page"][1]
        self.assertEqual(page["reqs"],dump.HERE+[dump.flag("G1805",False)])
        self.assertEqual(page["cmdblock"],[dump.setv("G1805"),dump.obj(307)])
        self.assertIn("G730",str(self.shipped["#5#"]["page"][:-1]))
        for n,(number,flag) in enumerate([(5,"G1806"),(183,"G1807"),(184,"G1808")]):
            pg=self.shipped[f"#{number}#"]["page"][-1]
            self.assertIn(dump.flag(flag,False),pg["reqs"])
            self.assertIn(dump.setv(flag),pg["cmdblock"])
            self.assertEqual(pg["cmdblock"][-1],dump.obj(308+n))

    def test_member(self):
        self.assertIn(dump.flag("G1352",False),self.shipped["#2#"]["reqs0"])
        pg=self.shipped["#185#"]["page"][0]
        self.assertEqual(pg["reqs"],dump.HERE+[dump.flag("G1808")])
        block=pg["cmdblock"]
        self.assertEqual(block.count(dump.setv("G712")),1)
        self.assertIn("partyCap",str(block))
        self.assertIn(str(dump.setv("G608",False)),str(block))
        self.assertEqual((block[-1]["lvar"],block[-1]["rvar"]),("G1227",88))

    def test_registry(self):
        registry=json.loads(Path(__file__).with_name("_objectives.json").read_bytes())
        self.assertEqual(tuple(registry[306:310]),dump.OBJECTIVES)
        for k in ("#183#","#184#","#185#"):
            self.assertNotIn(k,self.raw)
        with self.assertRaisesRegex(ValueError,"G1805"):
            dump.apply({},{"G1805":{"type":2}})


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--engine":
        globals()[sys.argv[2]]()
    else:
        unittest.main()
