"""Run --engine house before accuse, follow before watch. Other routes stand alone."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import kumpei_boathouse as crane

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS="G054,G706,G707,G708,G709,G710,G711,G712,G713,G716,G720,G722,G1227=90"
READY=FLAGS+",G1815,G1816,G1817,G1227=313"
SHORE=READY+",G1818,G1819,G725,G1227=314"
OUT=["goto 12 14 6200","goto 7 14 6300","goto 7 12 4200","untilmap M304 15000","wait 3110",CHECK]
BACK=["goto 123 20 5400","goto 123 25 5400","untilmap M313 12000","wait 1720",CHECK]
ASK=["goto 15 13 5700","talkto 15 15"]
BOX=["goto 21 14 7400","talkto 21 16","until G736 10900","wait 920",CHECK]
LOOK=["goto 123 16 5400","talkto 123 14"]
SAIL=["until G723 23000","wait 1460",CHECK]


def run(case,steps,choices="0,0,0",flags=FLAGS,x=7,z=16,start="M313",extra=None,party="",save=None,clock=14):
    import playbot
    name="crane_"+case
    out=ROOT/"_art/preview/bot"/name
    path=Path("tmp")/("crane_"+uuid.uuid4().hex+".bin")
    args=["clock "+str(clock),"cranetrace "+case]+(extra or [])
    if save:
        args+=["cranestate "+save+" "+path.as_posix()]
    _,late=playbot._launch(name,start,x,z,steps+["wait 620"],choice=choices,vars_=flags,party=party,
                            lead="P102",lv="12",extra=args,quiet=True,hidden=True,secs=235)
    log=(out/"log.txt").read_text(errors="replace")
    rows=[s.split() for s in re.findall(r"\[CRANE\] (.*)",log)]
    print(case,*rows,sep="\n")
    if save:
        src=Path(playbot.TOOL)/path
        assert "[CRANE-SAVE]" in log
        (out/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    assert not late and "BOT finished" in log
    assert "missing scene actor" not in log
    assert not any(s in log for s in ("Exception in thread","NOT set","NOT reached"," threw ","STUCK","AN ERROR"))
    return log,rows


def reload_game(seed,case,mid,steps,choices="0,0,0"):
    import playbot
    payload=(ROOT/"_art/preview/bot"/("crane_"+seed)/"state.bin").read_bytes()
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



def house():
    log,rows=run("house",["wait 1480",CHECK,"goto 12 14 5700","shot crane_house_enter",*ASK,
        "until G1816 11000","wait 890",CHECK,"goto 20 13 5500","talkto 20 15",
        "until G1817 10600","wait 830",CHECK,"shot crane_house_tide",*OUT,*BACK],save="G1817 M313")
    assert [r[:4] for r in rows]==[
        ["M313","1000000000","311","0"],["M313","1100000000","312","0"],
        ["M313","1110000000","313","0"],["M304","1110000000","313","0"],
        ["M313","1110000000","313","0"]]
    assert rows[1][5:8]==["M313","10.0","7.5"]
    assert rows[-1][5:8]==["M313","7.5","7.5"]
    assert "[KUMPEI] blue 3 side_kumpei" in log and log.count("rare blue pigment")==1


def accuse():
    log,rows=reload_game("house","accuse","M313",[*ASK,"until G1819 19400",
        "wait 1170",CHECK,"shot crane_accuse_gone",*BOX,*OUT])
    assert [r[1] for r in rows]==["1110000000","1111110000","1111110010","1111110010"]
    assert "[KUMPEI] captain 187 side_tadayasu" in log and "[KUMPEI] monk" not in log
    assert "[KUMPEI] door 3 side_kumpei" in log and "I let him run" not in log
    assert rows[-1][2:4]==["314","1"] and rows[-1][5:8]==["M304","61.5","7.0"]


def follow():
    log,rows=run("follow",["wait 1960",CHECK,*ASK,"until G1819 17800",
        "wait 1190",CHECK,*OUT],flags=READY,x=12,z=14,choices="1",save="G1819 M304")
    assert [r[1] for r in rows]==["1110000000","1111101000","1111101000"]
    assert "[KUMPEI] door 3 side_kumpei" in log and "[KUMPEI] captain" not in log
    assert "[KUMPEI] monk 188 side_yosai" in log and "I let him run" in log
    assert rows[-1][2:4]==["314","0"] and rows[-1][5:8]==["M304","61.5","7.0"]


def sailed(log,rows):
    assert "[KUMPEI] shore 186 side_kumpei" in log and "[KUMPEI] boat 186 side_kumpei" in log
    assert "[KUMPEI] away 186 side_kumpei" in log
    assert log.count("Kumpei slips away")==1 and rows[-1][2]=="91" and rows[-1][5]=="M314"


def watch():
    log,rows=reload_game("follow","watch","M304",[*LOOK,"wait 1040",CHECK,
        "shot crane_watch_wait",*BACK,*BOX,*OUT,*LOOK,*SAIL],choices="1,0")
    assert rows[0][1]==rows[1][1]=="1111101000"
    assert 14.<=float(rows[1][4])<14.5 and 18.<=float(rows[-1][4])<18.5
    assert rows[-1][1]=="1111101111" and rows[-1][3]=="1"
    assert rows[0][-1]==rows[-1][-1] and "[CRANE] M313" in log
    sailed(log,rows)


def late():
    log,rows=run("late",["wait 3030",CHECK,"shot crane_late_street",*LOOK,*SAIL,
        "shot crane_late_after"],flags=SHORE,start="M304",x=123,z=20,clock=21)
    assert rows[-1][1]=="1111101101" and all(21.<=float(r[4])<21.5 for r in rows)
    assert "CHOICE" not in log and rows[-1][-1]==rows[0][-1]
    sailed(log,rows)


def party():
    log,rows=run("party",["wait 1820",CHECK,*ASK,"until G1819 17800","wait 1070",CHECK],
        flags=READY+",G607,G608",x=12,z=14,choices="1",party="P102,P132")
    assert rows[-1][1]=="1111101000" and "I let him run" in log
    assert "[KUMPEI] monk" not in log and "[KUMPEI] captain" not in log


def old():
    log,rows=run("old",["wait 1760",CHECK,*BOX,*OUT,*BACK,*BOX],
        flags=FLAGS+",G723,G724,G1227=91")
    assert rows[0][1]=="0000010100" and rows[-1][1]=="0000010110"
    assert all(r[2]=="91" and r[5]=="M314" for r in rows)
    assert log.count("Got Rare Blue Pigment.")==1 and rows[-1][3]=="1"
    assert "An empty paint box." in log and "Kakita Kumpei:" not in log


class Boathouse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.shipped={m:maps[m] for m in ("M304","M313")}
        cls.raw={m:gen_maps.make(m)[1].ev for m in cls.shipped}
        src=cls.raw["M313"]["#4#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        if src[-1]["cmd"]=="cmd_showmsg":
            src.append(crane.obj(91))

    def test_rebuild(self):
        import stage_quests
        for refresh in (("M313",),("M304",),("M313","M304"),()):
            maps=deepcopy(self.shipped)
            for m in refresh:
                events=deepcopy(self.raw[m])
                stage_quests.retain_coast(m,events,maps[m])
                maps[m]["event"]=events
            gvars={}
            crane.apply(maps,gvars)
            once=deepcopy(maps)
            crane.apply(maps,gvars)
            self.assertEqual(maps,once)
            self.assertEqual(set(gvars),set(crane.FLAGS))
            for n in ("#183#","#184#","#185#","#186#"):
                self.assertEqual(maps["M304"]["event"][n],self.shipped["M304"]["event"][n])
            self.assertIn("G1817",str(maps["M313"]["event"]["#185#"]))

    def test_source_and_branching(self):
        def voices(x):
            if isinstance(x,dict):
                if x.get("cmd")=="cmd_showmsg":
                    yield (x.get("name"),x.get("text"),x.get("emo"))
                for value in x.values():
                    yield from voices(value)
            elif isinstance(x,list):
                for value in x:
                    yield from voices(value)
        maps={m:{"event":deepcopy(events)} for m,events in self.raw.items()}
        before=Counter(voices(maps))
        crane.apply(maps,{})
        self.assertEqual(before,Counter(voices(maps)))
        room=maps["M313"]["event"]
        self.assertEqual(room["#5#"]["page"][:-1],self.raw["M313"]["#5#"]["page"])
        self.assertNotIn(crane.setv("G723"),room["#4#"]["page"][1]["cmdblock"])
        self.assertIn(crane.flag("G1818",False),room["#3#"]["reqs0"])
        block=room["#185#"]["page"][1]["cmdblock"]
        decision,=[c for c in block if c["cmd"]=="cmd_choices"]
        blame,follow=decision["cmdblocks"]
        self.assertEqual(blame[0],crane.setv("G724"))
        self.assertEqual(follow[0],crane.setv("G725"))
        self.assertIn("Tadayasu",str(blame))
        self.assertIn("Togashi Yosai",str(follow))
        self.assertIn(crane.flag("G1352",False),room["#188#"]["page"][0]["reqs"])
        for side in (blame,follow):
            self.assertEqual(side.count(crane.setv("G1818")),1)
        self.assertEqual(block[-1],crane.obj(314))

    def test_evening(self):
        street=self.shipped["M304"]["event"]
        watch=street["#185#"]["page"][0]
        self.assertEqual(watch["reqs"],crane.WATCH)
        escape=watch["cmdblock"][-1]["cmdblocks"][0]
        self.assertEqual(escape.count(crane.setv("G723")),1)
        narration,=[c for c in escape if c.get("text","").startswith("That evening")]
        self.assertTrue(narration["rtKeepClock"])
        self.assertEqual((escape[-1]["lvar"],escape[-1]["rvar"]),("G1227",91))
        self.assertEqual(street["#165#"]["reqs0"],[crane.flag("G723")])
        self.assertEqual(street["#165#"]["dest"]["mapid"],"M314")
        self.assertNotIn("I181",str(watch))

    def test_registry(self):
        registry=json.loads(Path(__file__).with_name("_objectives.json").read_bytes())
        self.assertEqual(tuple(registry[310:314]),crane.OBJECTIVES)
        for events in self.raw.values():
            for n in range(185,189):
                self.assertNotIn(f"#{n}#",events)
        with self.assertRaisesRegex(ValueError,"G1815"):
            crane.apply({},{"G1815":{"type":2}})


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--engine":
        globals()[sys.argv[2]]()
    else:
        unittest.main()
