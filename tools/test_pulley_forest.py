"""Kakita's lanterns, the covered pit and the first three forest bandits."""
from copy import deepcopy
from pathlib import Path
from hashlib import sha256
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE


BASE=("G060=12,G300,G301,G302,G303,G305,G332,G333,G334,G335,G1227=17")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
GUIDES={"entrance","arrival","follower","synthetic","older","retreat","reentry","late"}
ROPES={"line","skip","find","down","visit","guest","trap","floor","climb","dropped","resolved"}
FIRST={"hesitate","strike","scatter","lost","brood","witness","again","clear","save","retry"}
SAVE_AT={"entrance","retreat","line","skip","down","trap","floor","hesitate","strike","save","lostseed","guest"}
LOAD={"retreat":"entrance","reentry":"retreat","find":"skip","dropped":"line",
      "climb":"trap","resolved":"down","strike":"hesitate","again":"strike","lost":"lostseed","retry":"save"}


def start(x,z,a,b):
    return [f"warp M203 {x} {z}","wait 1390",f"face {a} {b}","wait 799",TRACE]


def talk(wait):
    return ["hold z 71",f"wait {wait}",TRACE]


def engine(k):
    assert k in GUIDES|ROPES|FIRST|{"lostseed"}
    tag="grove_"+k
    file=Path("tmp")/("pulley_"+uuid.uuid4().hex+".bin")
    args=[tag,"encinc 0","wicketsave "+file.as_posix()+" 1"]
    spawn=("M203",81,7)
    captain,crew="P101",""
    flags=BASE
    slot=None
    choice=""
    if k in LOAD:
        parent=OUT/("grove_"+LOAD[k])
        raw=(parent/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Loading",k,LOAD[k],sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not(folder/f"save{n:03d}.bin").exists())
        with slot.open("xb")as f:f.write(raw)
        args.append("loadsave "+slot.stem[4:7])
        spawn=("M903",17,11)
        flags="G000"
        plan=["untilmap "+("M202"if k=="reentry"else"M203")+" 39000","wait 3650",TRACE]
    else:
        args+=["money 225","clock 21.2"]
        if k in {"synthetic","guest","visit","follower","brood","witness","late","floor"}:
            captain="P104"
            if k in ("follower","brood","floor"):crew="P101"
            if k in ("visit","synthetic"):flags+=",G1160=2"
        if k not in {"entrance","arrival","follower","synthetic"}:
            flags=flags.replace("G1227=17","G1227=18")+",G338"
        if k in ("late","visit","clear"):
            flags=flags.replace("G1227=18","G1227=19")+",G309,G310,G311"
        if k=="scatter":flags+=",G336"
        if k in ("entrance","synthetic","follower","late"):spawn=("M202",78.5,54)
        plan=["wait 7110",TRACE]
        if k=="arrival":
            spawn=("M903",17,11)
            plan+=["warp M203 81 7","untilmap M203 43000","wait 7618",TRACE]
    if k in ("entrance","synthetic","follower","late","reentry"):
        if k=="reentry":plan+=["warp M202 78.5 54","wait 1690",TRACE]
        plan+=["hold up 1210","untilmap M203 37000","wait 3940",TRACE]
    elif k=="retreat":
        plan+=["face 81 1","hold down 1120","untilmap M202 23500","wait 2710",TRACE]
    elif k in ROPES:
        if k in ("line","skip","find","dropped","visit","guest"):
            plan+=start(49.5,19.5,50,22)+talk(5740)
            if k!="dropped":choice="1"if k=="skip"else"0"
            if k in ("line","visit","guest"):plan+=talk(3180)
        if k in ("down","visit","guest","trap","floor","resolved"):
            plan+=start(85.5,18.5,86,21)+talk(6930)
            if k!="resolved":
                choice+=(","if choice else"")+("1"if k in ("trap","floor","visit")else"0")
            if k in ("down","guest"):plan+=talk(3170)
            plan+=["face 90 20","hold right 555","wait 8270",TRACE]
        if k in ("climb","floor","visit"):
            plan+=["goto 119.85 9.0 6770","wait 630","face 118 9","wait 782",TRACE]+talk(6310)
            plan+=["face 90 20","hold left 878","wait 2420",TRACE]
    elif k in FIRST|{"lostseed"}:
        plan+=start(109.5,18.5,110,21)
        if k not in ("save","lostseed"):
            if k=="hesitate":choice="1";plan+=talk(4550)
            elif k in ("again","clear"):plan+=talk(3770)
            else:
                choice="0"
                plan+=["hold z 71"]
                if k=="lost":plan+=["wait 47000",TRACE]
                else:plan+=["until G310 118000","untilmap M203 31400","wait 3300",TRACE]
    plan+=["wait 1760",TRACE,"shot "+tag+"_end"]
    if k in SAVE_AT:plan+=[SAVE,"wait 838"]
    try:
        _,late=playbot._launch(tag,*spawn,plan,vars_=flags,lead=captain,party=crew,lv="1"if k=="lostseed"else"54",
                   hidden=True,laptop=True,quiet=True,fast=True,choice=choice,extra=args,secs=221)
        assert not late
        if k in SAVE_AT:
            p=Path(playbot.TOOL)/file
            data=p.read_bytes()
            assert len(data)>1024
            (OUT/tag/"state.bin").write_bytes(data)
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("grove_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[GROVE\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=2 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done"in s
    assert (" E0 M0 U0 " if k=="lost" else " E0 M1 U0 ")in rows[-1]
    shots=re.findall(r"^\[GROVE-ACT\] (\w+) (\w+) ",s,re.M)
    def scene(tag,key="trav_rensei"):assert (tag,key)in shots,(tag,key,shots)
    def ends(tok):assert tok in rows[-1],(rows[-1],tok)
    def team(x):return {p:(int(h),int(m))for p,h,m in re.findall(r"(P\d+)/(\d+)/(\d+)",x)}
    who="trav_haruki" if k in ("visit","guest")else"trav_rensei"
    intro=k in ("entrance","arrival","follower","synthetic")
    assert s.count("Ghosts don't cough. Listen.")==int(intro)
    if intro:
        scene("lamps679");scene("listen475");scene("cough385");ends(" O18 ")
    if k in GUIDES:
        ends("M202 " if k=="retreat"else"M203 ")
        ends(" O19 " if k=="late"else" O18 ")
        if k in ("synthetic","late"):assert "P101" not in rows[-1]
        if k=="follower":assert list(team(rows[-1]))==["P104","P101"]
    if k in ROPES:
        pit=k in ("trap","floor","visit")
        hp=team(rows[0])
        assert hp
        assert team(rows[-1])==({n:(max(1,h-m//10),m)for n,(h,m) in hp.items()} if pit else hp)
        assert s.count("(HP -10%)")==int(pit)
        if k in ("line","visit","guest","find"):
            scene("drop789",who)
            visitor=k in ("visit","guest")
            assert s.count("One lantern drops")==int(not visitor)
            assert s.count("You cut the line. A lantern drops through the branches.")==int(visitor)
            if visitor:
                assert s.count("A cut rope, hanging.")==1
                assert s.count("Another line, and the ground ahead is too soft: fresh-dug earth under leaves.")==1
        if k in ("guest","down"):
            scene("avoid1727",who)
            assert s.count("The slack line, and the pit beside it.")==1
        if pit:scene("fall456",who)
        if k in ("climb","floor","visit"):assert s.count("A knotted rope up the pit wall.")==1
        if k in ("dropped","resolved"):assert not shots
        if k=="skip":assert "One lantern drops"not in s
        if k in ("visit","guest"):assert "P101" not in rows[-1]
    if k in FIRST:
        done=k in ("again","clear")
        play=not done and k not in ("hesitate","save")
        assert s.count("The ghost lantern, cut down.")==int(done)
        assert s.count("BOT MAP M822")==int(play)
        if play:
            scene("blade382");scene("bush812");scene("twins856")
            assert shots.count(("twins856","side_kitechild"))==2 and shots.count(("twins856","EP501"))==3,shots
            assert s.count("The girl drops into a bush")==1
            if k=="lost":
                assert "DEFEATED" in s and "M000"in rows[-1] and "victory bonus:"not in s
                assert not re.search(r"^\[TREES\] M203 11",s,re.M)
            else:
                ends(" O19 ")
                assert s.count("victory bonus:")==1
                assert ("The bandits limp off"in s)!=("The rest of them scatter"in s)
                escaped="The rest of them scatter"in s
                assert ("1101 O19"in rows[-1])==escaped
                if k=="scatter":assert escaped
                scene("run926"if escaped else"glance1269")
        elif done:ends(" O19 ")
        else:ends(" O18 ")

class CloakForest(unittest.TestCase):
    def test_original(self):
        import pulley_forest as q
        events=json.loads((PROJ/"data/map.json").read_bytes())["M203"]["event"]
        for n in (4,5,6,7,10):
            e=q.original(events,n)
            self.assertEqual(e["page"][1:],events[f"#{n}#"]["page"][1:])
            self.assertIn(q.CALL,json.dumps(events[f"#{n}#"]))
            self.assertNotIn(q.CALL,json.dumps(e))
        prior=deepcopy(events)
        for n in (4,5,6,7,10):prior[f"#{n}#"]=q.original(events,n)
        for _ in range(2):
            q.stage({"M203":{"event":prior}})
            self.assertEqual(prior,events)
        fight=q.original(events,10)["page"][0]["cmdblock"][1]["cmdblocks"][0]
        self.assertEqual(fight[1],q.setv("G309"))
        self.assertEqual(fight[2]["gid"],29)
        self.assertEqual(fight[2]["losefunc"],0)
        self.assertEqual(fight[3],q.setv("G310"))
        self.assertEqual(fight[4]["reqs"][0]["lvar"],"G336")
        self.assertEqual(fight[4]["cmdblocks"][0][-1],q.setv("G311"))

    def test_no_retirement(self):
        import pulley_forest as q
        f=json.loads((PROJ/"data/map.json").read_bytes())["M203"]["event"]
        fall=q.original(f,7)["page"][0]["cmdblock"]
        self.assertIn("p.MAXHP / 10",fall[1]["code"])
        self.assertEqual(fall[-2],q.setv("G328"))
        self.assertEqual(fall[-1]["dest"]["mapid"],"M203")
        for n,g in [(5,"G307"),(6,"G308"),(10,"G310")]:
            first=q.original(f,n)["page"]
            self.assertEqual(first[1]["reqs"],[{"lvar":g,"op":"==","rvar":True}])
            self.assertEqual(first[0]["cmdblock"][1]["cmdblocks"][1],[])

    def test_raw(self):
        import gen_maps as g
        import pulley_forest as q
        original=g.mountains_cloak_1()[1].ev
        rooms={"M203":{"event":deepcopy(original)}}
        for _ in range(2):
            q.stage(rooms)
            for n in (4,5,6,7,10):
                e=q.original(rooms["M203"]["event"],n)
                self.assertEqual(e,original[f"#{n}#"])


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
