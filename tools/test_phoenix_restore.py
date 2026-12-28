"""Exercise Haruki's midnight visit, the trial and the Mieko estate in the native game."""
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
NIGHT = "G585,G604,G615,G616,G617,G618,G619,G620,G621,G1227=72"
FOREST = NIGHT + ",G622,G630,G651,G662,G664,G665,G1227=80"
ASK = ["face 87.5 28.5","wait 360","shot @case_check","hold z 115"]
CLUES = {
    "record":("M285",38,29,"G1720"),
    "lantern":("M286",38,17,"G1715"),
    "board":("M294",56,21,"G1723"),
    "stone":("M294",66,21,"G679"),
}
SAVE = "evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
OUT = ROOT/"_art/preview/bot"
CASES = ["before","resume","reenter","tell","quiet","interrupted","ascent","estate","scroll","decline","return","murder","torches","inn",*CLUES]


ESTATE_RELOAD={
    "estate_old":("",80,82,True),
    "estate_new":(",G1398=1082,G629,G670",80,82,True),
    "estate_report":("",81,82,True),
    "estate_done":("",82,82,False),
    "estate_deeper":("",401,401,False),
    "estate_won":(",G671",80,80,False),
}
CASES.extend(ESTATE_RELOAD)


def route(case):
    from test_garden_night import WALK
    if case in ESTATE_RELOAD:
        suffix,old,_,_=ESTATE_RELOAD[case]
        flags=FOREST.replace("G1227=80",f"G1227={old}")+",G660,G669"+suffix
        return ("M294",55,17,flags,"1",["wait 4500","vars G1398 G1227 G669 G670 G671"])
    if case=="before":
        return ("M285",87,25.5,NIGHT+",G639","1",["wait 3500","vars G622 G639 G1227",SAVE])
    if case=="resume":
        return ("M903",17,11,"G000","1",["untilmap M285 28000","wait 3600",*ASK,*WALK,"until G622 35000",
                "untilmap M285 30000","wait 3300","vars G622 G623 G639 G1227",SAVE])
    if case=="reenter":
        return ("M903",17,11,"G000","1",["untilmap M285 28000","wait 3600","vars G622 G623 G639 G1227",
                "goto 87 25.5 6600",*ASK,"wait 3200","vars G622 G623 G639 G1227"])
    if case=="inn":
        return ("M285",90.5,30.8,NIGHT,"1",["wait 2300","face 90.5 28.5","wait 360","hold z 111","untilmap M935 15000","wait 2300","vars G622","shot @case_inn"])
    if case=="murder":
        from test_sadahisa import DESK, DOOR, WEST, TRACE
        walk=[s for s in WEST+DOOR+DESK if s!=TRACE]
        return ("M285",87,25.5,"G585,G604,G615,G616,G617","0",
                ["wait 7920",*ASK,"until G1868 17500","wait 2310",*walk,"vars G618 G1227","shot @case_end"])
    if case=="torches":
        from test_ridge_torches import KNOCK,REENTER,BED,EXIT,HAND,TRACE
        sequence=[*KNOCK,"goto 92 25.7 8300",*REENTER,*BED,*EXIT,*HAND]
        walk=[s.replace("@name","@case") for s in sequence if s!=TRACE]
        return ("M285",87,25.5,NIGHT+",G622,G624,G1227=77","0,0,1",
                ["wait 7010",*walk,"vars G627 G1227","shot @case_end"])
    if case=="return":
        return ("M288",41,6,FOREST,"0",["wait 2100","goto 41 0 5500","untilmap M285 9500","wait 2100","pos","shot @case_land"])
    if case=="lantern":
        # The lantern is solid. Check it from the stream instead of asking
        # talkto to cross through its plinth to the opposite side.
        check=["face 38 17","wait 520","hold z 115"]
        return ("M286",38,15,FOREST+",G669,G1730","0",["wait 6600",*check,"until G1715 30000",
                "wait 2350","vars G1715","goto 38 15 6900",*check,"wait 2240","vars G1715","shot @case_again"])
    if case in CLUES:
        mid,x,z,key=CLUES[case]
        sx,sz=(x+2,z) if case=="record" else (x,z-2)
        return (mid,sx,sz,FOREST+",G669,G1730","0",["wait 2000",f"talkto {x} {z}",f"until {key} 12000","wait 2100",
            f"vars {key}",f"talkto {x} {z}","wait 2300",f"vars {key}","shot @case_again"])
    if case in ("tell","quiet","interrupted"):
        start = ("M285",87,25.5) if case=="tell" else ("M286",46,18)
        steps = ["wait 2300",*ASK] if case=="tell" else []
        return (*start,NIGHT+(",G639" if case=="interrupted" else ""),"0" if case=="tell" else "1",
                steps+WALK+["until G622 35000","untilmap M285 30000","wait 2400",
                       "vars G622 G623 G639 G1227","shot @case_back"])
    if case=="ascent":
        return ("M286",46,18,NIGHT+",G622","1",["wait 4600","vars G622 G639 G1227","shot @case_old"])
    return ("M294",55,12,FOREST+(",G629" if case!="estate" else ""),"0,1" if case=="scroll" else "1,1",
            ["wait 2100","goto 55 17 7300","until G669 115000","wait 5900","vars G669 G670 G1227",
             "shot @case_cellar","goto 55 23 8800","untilmap M295 19000","wait 1860","vars G669 G670"])


def engine(case, check=False):
    name="phoenix_restore_"+case
    mid,x,z,flags,answers,steps=route(case)
    if not check:
        import playbot
        saves=Path(playbot.TOOL)/"savedata"
        assert not any(saves.glob("save*.bin")), "Run in a clean private build"
        seed={"resume":"before","reenter":"resume"}.get(case)
        args=["tank"]
        slot=None
        target=Path("tmp")/f"phx_{uuid.uuid4().hex}.bin"
        snapshot=Path(playbot.TOOL)/target
        if SAVE in steps:
            args.append("phoenixsave "+target.as_posix())
        if seed:
            payload=(OUT/("phoenix_restore_"+seed)/"state.bin").read_bytes()
            assert len(payload)>1024
            saves.mkdir(exist_ok=True)
            slot=saves/"save094.bin"
            with slot.open("xb") as stream:
                stream.write(payload)
            args.append("loadsave 094")
        try:
            _,late=playbot._launch(name,mid,x,z,[s.replace("@case",name) for s in steps],lead="P104",lv="65",
                                   vars_=flags,choice=answers,extra=args,fast=True,quiet=True,hidden=True,secs=190)
            assert not late,case
            if SAVE in steps:
                (OUT/name/"state.bin").write_bytes(snapshot.read_bytes())
        finally:
            if slot and slot.exists() and slot.read_bytes()==payload:
                slot.unlink()
            if snapshot.exists():
                snapshot.unlink()
    log=(ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
    values=re.findall(r"BOT var (\w+) = (\S+)",log)
    print(case,values,flush=True)
    assert "BOT finished" in log and not any(t in log for t in ("NOT set","NOT reached","BOT STUCK",
        " threw ","AN ERROR","Exception in thread","runtime error")),case
    if case in ESTATE_RELOAD:
        suffix,_,goal,due=ESTATE_RELOAD[case]
        assert log.count("Resume scene 1082 on M294 after save")==int(due)
        assert ("G1398","0") in values and ("G1227",str(goal)) in values
        assert ("G669","true") in values and ("G670","true" if "G670" in suffix else "false") in values
        assert "BOT battle shot" not in log and "Show her the scroll." not in log
        assert "HP and MP restored" not in log and "skip menu_save" not in log
        return
    if case in ("resume","reenter"):
        assert "LOADSAVE done on " in log
    if case=="before":
        assert ("G622","false") in values and ("G639","true") in values
        return
    if case=="reenter":
        assert "BOT MAP M286" not in log and "The guest houses." in log
        assert values.count(("G622","true"))==2 and values.count(("G1227","76"))==2
        return
    if case=="inn":
        assert "BOT MAP M935" in log and "BOT var G622 = false" in log
        return
    if case in ("murder","torches"):
        assert ("BOT MAP M935" in log)==(case=="torches")
        if case=="torches":
            assert ("G627","true") in values and log.count("fewer, brighter.")==1
            assert "BOT jump" not in log and "BOT detour" not in log
        assert ("G1227","74" if case=="murder" else "75") in values
        return
    if case=="return":
        assert re.search(r"BOT MAP M285 8[56]\.\d+ 4[678]\.\d+",log)
        return
    if case in CLUES:
        assert values.count((CLUES[case][3],"true"))==2
        if case=="stone":
            assert log.count("Got a Child's Go Stone.")==1 and "An empty child's room." in log
        else:
            assert "already in the record" in log
        return
    if case=="ascent":
        assert "Hello, little Void." not in log
        return
    if mid=="M294":
        assert log.count("BOT battle shot 1 M846: Mieko (dark half)")==1
        assert ("CHOICE 0: Show her the scroll." in log)==(case=="scroll")
        assert "BOT MAP M295" in log and "BOT var G1227 = 82" in log
        assert "BOT var G670 = "+str(case=="scroll").lower() in log
    else:
        assert "BOT MAP M286" in log
        # The live clock advances between the story cue and the map's first frame.
        midnight = log.index("hour: the story says 0.0 (Rat)")
        dawn = log.index("hour: the story says 8.3 (Dragon)", midnight)
        arrival = re.search(r"hour: M285 live ([0-9.]+) ", log[dawn:])
        assert arrival and 8.30 <= float(arrival[1]) <= 8.32, case
        assert "BOT MAP M285" in log and "BOT var G1227 = 76" in log
        assert "BOT var G623 = "+str(case=="tell").lower() in log
        assert "BOT var G639 = true" in log and "Hello, little Void." in log


def writes(obj):
    if isinstance(obj,dict):
        if obj.get("cmd")=="cmd_compute":
            yield obj["lvar"]
        for v in obj.values():
            yield from writes(v)
    elif isinstance(obj,list):
        for v in obj:
            yield from writes(v)


class PhoenixRestoration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        cls.live=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.generated={mid:gen_maps.make(mid)[1].ev for mid in ("M285","M286","M294")}

    def test_no_trial_or_story_overwrites(self):
        import gen_trial
        from collections import Counter
        counts=Counter(writes(self.live))
        for flag in "G622 G623 G639 G669 G670 G679".split():
            self.assertEqual(counts[flag],1,flag)
        for loc in gen_trial.data()["investigation"]["locations"]:
            for point in loc["points"]:
                flag=point["flag"]
                house={"G1712":["#192#"],"G1713":["#193#","#3#"],"G1714":["#194#"],"G1725":["#195#"]}
                if flag in house:
                    # The second room grants E03, whichever room was searched first.
                    self.assertEqual(loc["map"],"M285")
                    self.assertEqual(counts[flag],len(house[flag]),flag)
                    for slot in house[flag]:
                        page=self.live["M628"]["event"][slot]["page"][1]
                        self.assertIn({"lvar":flag,"op":"==","rvar":False},page["reqs"])
                        self.assertEqual(list(writes(page)).count(flag),1)
                    continue
                self.assertEqual(counts[flag],1,flag)
                here={"G1716":("M285","#196#"), "G1717":("M935","#6#"),
                      "G1718":("M285","#202#")}.get(flag)
                if here:
                    self.assertEqual(loc["map"],"M285")
                    mid,slot=here
                    self.assertIn(flag,writes(self.live[mid]["event"][slot]))
                else:
                    self.assertIn(flag,writes(self.live[loc["map"]]["event"]))

    def test_rooms_are_complementary(self):
        for slot,side in (("#193#",1),("#3#",2)):
            guard=self.live["M628"]["event"][slot]["page"][1]["cmdblock"][0]
            self.assertIn({"lvar":"G1713","op":"==","rvar":False},guard["reqs"])
            again=guard["cmdblocks"][0][0]
            self.assertEqual(again["reqs"],[{"lvar":"G1757","op":"==","rvar":side}])
            self.assertEqual(list(writes(again["cmdblocks"][0])),[])
            first=again["cmdblocks"][1][0]
            self.assertEqual(first["reqs"],[{"lvar":"G1757","op":"==","rvar":0}])
            start,finish=first["cmdblocks"]
            self.assertEqual(list(writes(start)),["G1757"])
            self.assertIn({"cmd":"cmd_compute","lvar":"G1757","op":"=","rvar":side},start)
            self.assertEqual(list(writes(finish)),["G1713","G1757"])
            self.assertEqual(finish[-1]["rvar"],0)

    def test_guest_houses_clear_the_inn(self):
        town=self.live["M285"]["event"]
        maid=town["#12#"]
        self.assertEqual(maid["mdlid"],self.live["M628"]["event"]["#195#"]["mdlid"])
        self.assertEqual(maid["pos"],self.generated["M285"]["#12#"]["pos"])
        self.assertIn({"lvar":"G1730","op":"==","rvar":False},maid["reqs0"])
        self.assertTrue(all(p["trigger"]==2 for p in maid["page"]))
        self.assertGreaterEqual(town["#102#"]["pos"][0]-maid["pos"][0],5)

    def test_return_lands_on_road(self):
        dest=self.live["M288"]["event"]["#188#"]["dest"]
        self.assertEqual(dest,{"mapid":"M285","evid":27})
        land=self.live["M285"]["event"]["#27#"]
        self.assertEqual(land,self.generated["M285"]["#27#"])
        self.assertEqual(land["page"][0]["memo"],"landing")

    def test_scene_guards_and_journal(self):
        from copy import deepcopy
        for mid,key,before,done,goal in (("M286","#3#","G621","G622",76),("M294","#7#","G665","G669",82)):
            e=deepcopy(self.live[mid]["event"][key])
            scene=e["page"][-1]["cmdblock"][0]
            self.assertEqual({r["lvar"]:r["rvar"] for r in scene["reqs"]},{done:False,before:True})
            block=scene["cmdblocks"][0]
            if mid=="M286":
                import snow_window
                self.assertTrue(snow_window.installed(self.live[mid]["event"]))
                block=deepcopy(self.live[mid]["event"]["#79#"]["page"][0]["cmdblock"][0]["cmdblocks"][0])
                self.assertIn(dict(cmd="cmd_compute",lvar="G622",op="=",rvar=True),block)
                idx=next(i for i,v in enumerate(block) if "Objective: " in v.get("text",""))
                self.assertIn(dict(cmd="cmd_compute",lvar="G1227",op="=",rvar=goal,desc="RT objective"),block[idx+1:])
                continue
            ix=next(i for i,v in enumerate(block) if "Objective: " in v.get("text",""))
            self.assertEqual(block.pop(ix+1),dict(cmd="cmd_compute",lvar="G1227",op="=",rvar=goal,desc="RT objective"))
            if mid=="M294":
                from checkpoint_objectives import marker
                self.assertEqual(block[ix-3], marker(1082))
                self.assertEqual(block[ix-2]["cmdblocks"][0][-1]["key"], "menu_save")
                self.assertEqual(block[ix-1], marker(0))
                del block[ix-1], block[ix-3]
            self.assertEqual(e,self.generated[mid][key])
            if mid=="M294":
                fight=next(i for i,v in enumerate(block) if v.get("gid")==84)
                self.assertLess(fight,next(i for i,v in enumerate(block) if v.get("lvar")==done))

    def test_clock_and_go_stone(self):
        import daynight_maps
        times=daynight_maps.tables()[-1]
        table=(PROJECT/"plugin/rokugan/RokuganDayNightData.sk").read_text(encoding="utf-8")
        for prefix,hour in [("Midnight. Isawa Haruki",0.0),("Morning. Objective: the traitor",8.3)]:
            cue=next(k for k in times if k.startswith(prefix))
            self.assertEqual(times[cue],hour)
            self.assertIn("[%s] = %.1f"%(daynight_maps.q(cue),hour),table)
        event=self.live["M294"]["event"]["#8#"]
        self.assertEqual(event["pos"],self.generated["M294"]["#8#"]["pos"])
        self.assertEqual([v["itemid"] for v in event["page"][0]["cmdblock"] if v["cmd"]=="cmd_itemop"],["I176"])
        self.assertEqual(event["page"][1]["reqs"][0]["lvar"],"G679")


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--check"]):
        for case in CASES if sys.argv[2:]==["all"] else sys.argv[2:]:
            assert case in CASES
            engine(case,sys.argv[1]=="--check")
    else:
        unittest.main()
