"""Run --engine cases in order for saves (win/verdict, leave/noon, late/tomorrow/passed,
oldcrew/oldcrewreturn, beltjoin/beltback, intro/descend)."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import quarry_camp as quarry

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS="G010,G011,G012,G013,G019=3,G100,G101,G1227=2"
RIDGE=["wait 1970",CHECK]
ARRIVE=["until G1823 17500","wait 570",CHECK]
# The approach triggers the full outdoor match, including the paired warm-up.
DOWN=["goto 63 13 6700","goto 64 19 6900","goto 66 24 24000"]
UP=["goto 63 19 6900","goto 63 13 7400","goto 63 11 4100"]
OUT=["goto 63 7 4500","goto 66 1 6900","untilmap M103 17000","wait 2510",CHECK]
BACK=["goto 55 86 7900","untilmap M104 17000","wait 2370",CHECK]


def complete(log):
    assert "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread","NOT set","NOT reached"," threw ","AN ERROR"))
    for line in log.splitlines():
        if "BOT STUCK" in line:
            # The north gate transfers before the bot reaches its target
            # beyond the map boundary. Accept only a confirmed transfer.
            assert "goto 55 86," in line and ") M104 63.0 7.0 " in line, line
            assert "BOT reached M104 63.0 7.0 " in log.split(line,1)[1]


def verify(case,log,rows):
    complete(log)
    opened="10001000000"
    returned="10000100000"
    ready="10000010000"
    saved="11010000000"
    raided="10110000000"
    goals={
        "317":["M104","33.0","13.5"],"318":["M104","31.0","5.0"],
        "319":["M104","31.0","5.0"],"320":["M104","29.5","10.5"],
        "321":["M104","39.0","11.0"],"322":["M104","43.0","9.0"],
        "323":["M104","33.0","13.5"],
    }
    for row in rows:
        if row[2] in goals:
            assert row[3:6]==goals[row[2]], row
        if row[0]!="M104":
            continue
        if row[1]==returned:
            assert "-96" in row[11] and "-8-" not in row[11]
        if row[1]==ready:
            assert "-97" in row[11] and "-8-" not in row[11]
    hits={r[0]:list(map(float,r[1:])) for r in
          (v.split() for v in re.findall(r"\[THROW\] (.*)",log))}
    route=[r[1] for r in rows]
    if case in ("intro","scout","leave","win","late","descend"):
        assert rows[0][1:3]==[opened,"317"]
    if case in ("intro","leave","passed","noon","verdict"):
        assert any(r[0]=="M103" for r in rows) and rows[-1][0]=="M104"
    if case in ("scout","descend"):
        assert rows[1][1:3]==["10000000001","320"]
    if case=="scout":
        assert [r[2] for r in rows]==["317","320","321","322","323"]
        assert route[-1]=="10000001111" and "rise" in hits and "yari" in hits
    if case in ("leave","late","alternate"):
        assert route[-1]==ready and rows[-1][2]=="319"
        if case in ("leave","late"):
            assert "Come back later." in log and all(r[6]=="0" for r in rows)
    if case in ("noon","tomorrow","midday"):
        assert route[0]==ready
        assert route[1:]==[raided]*(len(route)-1)
        assert rows[1][2:4]==["6","M120"]
        assert rows[1][6]==("1" if case=="tomorrow" else "0")
        assert 12.0<=float(rows[1][7])<13.0
        assert ("Wait here until noon." in log)==(case!="midday")
        assert hits["advance"][1]==2.0 and hits["advance"][2]>9.5 and hits["advance"][3]<3.6
    if case=="passed":
        assert all(r[1]==raided and r[6]=="1" for r in rows)
        assert not hits and "Stand aside, scout" not in log
    if case in ("retry","verdict","win"):
        assert rows[-1][1:4]==[saved,"5","M120"]
        assert route[-2]==returned and rows[-2][2]=="318"
        assert "withdraw" in hits and "call" in hits
    if case in ("verdict","win"):
        assert all(r[10]=="-P100-P123-P124" for r in rows)
        if case=="win":
            assert "mini-game field_sumai result 1" in log
            assert "throw" not in hits and "solo fight over" not in log
        else:
            assert "Sumai with him." not in log
    if case=="retry":
        assert hits["yield"][3]<2.36 and rows[-1][8:10]==["2","4"]
        assert log.count("Gonta lands flat on his back.")==1
        assert log.index("Gonta lands flat")<log.index("You let me do that")
        if case=="retry":
            assert log.count("mini-game field_sumai result 2") == 2
            assert "tumble" not in hits
            assert rows[1][8:10]==["1","5"] and rows[1][2]=="323"
    if case=="gift":
        assert re.findall(r"\[WOOD\] (.*)",log)==["1 0","0 1","0 1","0 0"]
        assert "offer" in hits and "fish" in hits and rows[-1][-1]=="7"


def run(case,steps,choices="0,0,0",flags=FLAGS,x=63,z=7,start="M104",extra=None,party="",save=None,hour=10,level="65"):
    import playbot
    name="pit_"+case
    out=ROOT/"_art/preview/bot"/name
    path=Path("tmp")/("pit_"+uuid.uuid4().hex+".bin")
    args=[f"clock {hour}","pittrace "+case]+(extra or [])
    if save:
        args+=["pitstate "+save+" "+path.as_posix()]
    _,late=playbot._launch(name,start,x,z,steps+["wait 620"],choice=choices,vars_=flags,party=party,
                            lead="P100",lv=level,extra=args,quiet=True,hidden=True,secs=235)
    log=(out/"log.txt").read_text(errors="replace")
    rows=[s.split() for s in re.findall(r"\[QUARRY\] (.*)",log)]
    print(case,*rows,sep="\n")
    if save:
        src=Path(playbot.TOOL)/path
        assert "[QUARRY-SAVE]" in log
        (out/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    assert not late
    verify(case,log,rows)
    return log,rows


def reload_game(seed,case,mid,steps,choices="0,0,0",save=None):
    import playbot
    payload=(ROOT/"_art/preview/bot"/("pit_"+seed)/"state.bin").read_bytes()
    assert len(payload)>1024
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot=next(n for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
    dest=saves/f"save{slot:03d}.bin"
    with dest.open("xb") as out:
        out.write(payload)
    try:
        log,rows=run(case,["untilmap "+mid+" 28000","wait 2660",CHECK]+steps,
                     choices,"G000",17,11,"M903",extra=[f"loadsave {slot}"],save=save)
        assert "LOADSAVE done on "+mid in log
        return log,rows
    finally:
        if dest.exists() and dest.read_bytes()==payload:
            dest.unlink()




def scout():
    log,rows=run("scout",[*ARRIVE,"shot pit_scout_gate",*DOWN,"until G1829 17000","wait 970",CHECK,
        "shot pit_scout_fire","goto 59 20 6300","talkto 59 21","wait 1550",CHECK,"goto 77 21 8900","talkto 78 22",
        "wait 1360",CHECK,"goto 86 17 8100","talkto 86 18","wait 1390",CHECK,"shot pit_scout_prints"],
        choices="1,1,1",save="G1829")


def leave():
    log,rows=run("leave",[*ARRIVE,*DOWN,"until G1825 16600","wait 1110",CHECK,*UP,"talkto 62 10",
        "wait 1710",CHECK,*OUT,*BACK],choices="2,1,1,1",save="G1825")


def win():
    log,rows=run("win",[*ARRIVE,*DOWN,"until G1824 92000","wait 1590",CHECK,*UP,"talkto 62 10",
        "until G015 15800","wait 1370",CHECK,"shot pit_win_cleared"],extra=["tank","mini win"],party="P123,P124",save="G1824")


RAID=["talkto 62 10","until G016 14600","wait 1250",CHECK]


def noon():
    log,rows=reload_game("leave","noon","M104",[*UP,*RAID,"shot pit_noon_after",*OUT,*BACK])


def late():
    log,rows=run("late",[*ARRIVE,*DOWN,"until G1825 16600","wait 1110",CHECK,*UP,"talkto 62 10",
        "wait 1710",CHECK],choices="2,1,1,1",save="G1825",hour=17)


def tomorrow():
    log,rows=reload_game("late","tomorrow","M104",[*UP,*RAID],save="G016")


def passed():
    log,rows=reload_game("tomorrow","passed","M104",[*OUT,*BACK])


def midday():
    log,rows=run("midday",[*RIDGE,*RAID],hour=12,x=63,z=11,flags=FLAGS+",G014,G1825,G1227=319")


def verdict():
    log,rows=reload_game("win","verdict","M104",[*UP,*OUT,*BACK,"goto 63 11 6600","talkto 62 10",
        "until G015 15800","wait 1370",CHECK])


def retry():
    log,rows=run("retry",[*RIDGE,"talkto 66 27","until G020 74000","wait 7450",CHECK,
        "goto 62 25 5900","goto 64 26 4400",
        "talkto 66 27","until G1824 74000","wait 1730",CHECK,*UP,"talkto 62 10","until G015 14800",
        "wait 1150",CHECK],x=64,z=26,flags=FLAGS+",G014,G060=5",extra=["pitweak","mini lose"],level="1")


def intro():
    log,rows=run("intro",[*ARRIVE,*OUT,*BACK],save="G1823")


def descend():
    log,rows=reload_game("intro","descend","M104",[*DOWN,"until G1829 15500","wait 1260",CHECK],
                         choices="1,1,1")


def gift():
    log,rows=run("gift",[*RIDGE,"talkto 78 22","until G064 14000","wait 1020",CHECK,
        "talkto 78 22","wait 1140",CHECK,"goto 71 22 5500","goto 67 26 6200","talkto 66 27",
        "until G293 13500","wait 1250",CHECK],x=76,z=21,
        flags=FLAGS+",G014,G015,G021,G054,G1227=5",extra=["pitfish"])


def alternate():
    log,rows=run("alternate",[*RIDGE,"talkto 66 27","until G1825 13500","wait 1190",CHECK],
        choices="2",x=64,z=26,flags=FLAGS+",G014,G1345",party="P125")


def signs():
    log,rows=run("signs",["wait 1860",CHECK,"shot pit_signs_trail","goto 86 17 5400",
        "talkto 86 18","wait 1530",CHECK],x=79,z=20,
        flags=FLAGS+",G014,G1829,G1826,G1827,G1227=322")
    assert [r[2] for r in rows]==["322","323"]


def oldcrew():
    # Legacy saves can already have P125 in the party on the first approach.
    log,rows=run("oldcrew",[*RIDGE,"talkto 66 27","until G1824 92000","wait 1680",CHECK,
        "shot pit_oldcrew_camp"],x=64,z=26,flags=FLAGS+",G014,G1345",party="P125",extra=["tank","minifail"],save="G1824")
    assert all(r[10]=="-P100-P125" for r in rows)
    assert rows[-1][1:3]==["10000100000","318"]
    assert "solo fight over: 2 members back" in log and "restored W101" in log


def oldcrewreturn():
    log,rows=reload_game("oldcrew","oldcrewreturn","M104",[*UP,*OUT,*BACK,"goto 63 11 6600",
        "talkto 62 10","until G015 15800","wait 1370",CHECK,"shot pit_oldcrewreturn_final"])
    assert all(r[10]=="-P100-P125" for r in rows)
    assert any(r[0]=="M103" for r in rows) and rows[-1][0]=="M104"
    assert rows[-1][1:4]==["11010000000","5","M120"] and "Sumai with him." not in log


def beltjoin():
    # The camp recruitment bout should never disband the party.
    log,rows=run("beltjoin",[*RIDGE,"talkto 66 27","until G293 108000","wait 2100",CHECK,
        "shot pit_beltjoin_camp"],choices="2,0,0",x=64,z=26,flags=FLAGS+",G014,G015,G021,G054,G1227=5,G060=5",
        party="P123,P124",extra=["tank","mini win"],save="G293")
    assert all(r[10]=="-P100-P123-P124" for r in rows)
    assert rows[-1][-1]=="7" and rows[-1][9]=="5" and rows[-1][1:3]==["11010000000","5"]
    assert "mini-game field_sumai result 1" in log
    assert "sumai party restored" not in log and "[THROW] throw" not in log


def beltback():
    log,rows=reload_game("beltjoin","beltback","M104",[*UP,*OUT,*BACK,*DOWN,"wait 1650",CHECK,
        "shot pit_beltback_return"])
    assert all(r[10]=="-P100-P123-P124" and r[-1]=="7" for r in rows)
    assert any(r[0]=="M103" for r in rows) and rows[-1][0]=="M104"
    assert rows[-1][1:4]==["11010000000","5","M120"] and "-15" not in rows[-1][11] and "Wrestle me." not in log


def all_commands(root):
    if isinstance(root,list):
        for part in root:
            yield from all_commands(part)
    elif isinstance(root,dict):
        if "cmd" in root:
            yield root
        for value in root.values():
            yield from all_commands(value)


class QuarryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.camp=json.loads((PROJECT/"data/map.json").read_bytes())["M104"]["event"]

    def test_reinstall(self):
        event=deepcopy(self.camp)
        flags=json.loads((PROJECT/"data/gvar.json").read_bytes())
        quarry.apply({"M104":{"event":event}},flags)
        self.assertEqual(event,self.camp)
        self.assertTrue(set(quarry.FLAGS)<=set(flags))
        self.assertEqual(tuple(json.loads((ROOT/"tools/_objectives.json").read_bytes())[316:323]),quarry.OBJECTIVES)

    def test_partial_rebuild(self):
        import tempfile
        import shutil
        from unittest.mock import patch
        import gen_maps
        import stage_quests
        events=gen_maps.make("M104")[1].ev
        maps={"M104":{"event":events}}
        stage_quests.retain_coast("M104",events,{"event":self.camp})
        with tempfile.TemporaryDirectory() as root, patch.object(gen_maps,"HERE",root), patch.object(gen_maps,"PROJ",root):
            (Path(root)/"plugin/rokugan").mkdir(parents=True)
            shutil.copyfile(ROOT/"tools/_objectives.json",Path(root)/"_objectives.json")
            gen_maps.objective_pass(maps)
        stage_quests.hire_departure.apply(maps)
        speech=lambda data:{json.dumps(c,sort_keys=True) for c in all_commands(data) if c.get("cmd")=="cmd_showmsg"}
        before=speech(events)
        quarry.apply(maps,{})
        self.assertEqual(speech(events),before)
        self.assertEqual(events["#94#"],self.camp["#94#"])
        self.assertIn(quarry.flag("G1345"),events["#93#"]["reqs0"])
        self.assertEqual(events["#8#"]["msg"],self.camp["#8#"]["msg"])

    def test_all_entrances(self):
        for key in ("#4#","#93#","#95#"):
            commands=list(all_commands(self.camp[key]))
            self.assertEqual(sum(c.get("cmd")=="cmd_battle1" for c in commands),1)
            self.assertEqual(sum(c.get("lvar")=="G060" for c in commands),1)
            self.assertEqual(sum(c==quarry.setv("G1824") for c in commands),2)
            self.assertIn(quarry.setv("G1825"),commands)
            self.assertFalse(any(c.get("lvar") in ("G015","G016","G021") for c in commands))
        for key,end,goal in (("#96#","G015",5),("#97#","G016",6)):
            commands=list(all_commands(self.camp[key]))
            self.assertEqual(sum(c==quarry.setv(end) for c in commands),1)
            self.assertEqual(sum(c==quarry.setv("G021") for c in commands),1)
            self.assertTrue(any(c.get("lvar")=="G1227" and c.get("rvar")==goal for c in commands))

    def test_sergeant_voice_at_the_ridge(self):
        from pack_voices import key
        folder=PROJECT/"resource/voice_en"
        routes=json.loads((folder/"events.json").read_bytes())["M104"]
        lines=json.loads((folder/"index.json").read_bytes())["lines"]
        emotions=json.loads((ROOT/"tools/bust_emotions.json").read_bytes())
        title,actor="Guard Sergeant","quarry_sergeant"
        seen=set()
        for event,pg,count in ((14,1,2),(8,0,1),(96,0,1)):
            node=self.camp[f"#{event}#"]
            self.assertEqual(routes[str(event)][str(pg)][title],actor)
            if event==8:
                self.assertEqual(node["mdlid"],"EP346")
                self.assertEqual(node["pos"],self.camp["#96#"]["pos"])
                words=[node["msg"]]
            else:
                messages=[c for c in all_commands(node["page"][pg])
                          if c["cmd"]=="cmd_showmsg" and c.get("name")==title]
                words=[c["text"] for c in messages]
                for c in messages:
                    self.assertEqual(c["emo"],emotions[title+"\t"+c["text"]])
            self.assertEqual(len(words),count)
            for text in words:
                n,offset,size=lines[key(title,text,npc_id=actor)]
                self.assertNotIn((n,offset),seen)
                seen.add((n,offset))
                with (folder/f"voice{n:02}.pak").open("rb") as f:
                    f.seek(offset)
                    clip=f.read(size)
                self.assertTrue(clip.startswith(b"OggS") and len(clip)==size)
        # The same model also leads the raid. That branch has no spoken report.
        self.assertNotIn(title,routes.get("97",{}).get("0",{}))

    def test_rig_and_floor(self):
        import numpy as np
        from motfile import load
        from drop_soup_motion import local_matrix
        rig=load(PROJECT/"resource/native_chara/town.mot")["parts"]
        actors=load(PROJECT/"resource/native_environment/quarry_sumai.mot")["parts"]
        self.assertEqual(len(actors),len(rig))
        for old,new in zip(rig,actors):
            for k in ("name","id","parent","bind"):
                np.testing.assert_equal(old[k],new[k])
            self.assertEqual(len(new["keys"]),508)
        for f in range(254):
            pose={}
            for bone in actors:
                a=local_matrix(bone["keys"][f])@pose.get(bone["parent"],np.eye(4))
                pose[bone["id"]]=a
                if bone["name"] in ("footN","footF"):
                    self.assertGreater(a[3,1],5.)
                if bone["name"]=="head":
                    if 68<=f<=100:
                        self.assertLess(a[3,0],-55.)
                        self.assertLess(a[3,1],25.)
                    self.assertGreater(a[3,1],10.)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--engine":
        globals()[sys.argv[2]]()
    else:
        unittest.main()
