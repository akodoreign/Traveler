"""Walk the Winter Court gallery. Run --engine all, or pass individual case
names in this order. Use --check to re-verify the saved native logs.

closed decline threshold cross start plum out resume judge home win post reverse lose lion garden old before theft departed honor hire follower normal
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import court_gallery as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()
FLAGS = "G489"
INTERACT = ["wait 335", "hold z 105"]
ENTRY = ["wait 2260", CHECK, "talkto 52 34", "until G1875 18000", "wait 3250", CHECK]
GATE = ["goto 70 60.8 12300","wait 655","shot @name_open","goto 70 63 3550","face 70 65",*INTERACT,"untilmap M499 20600"]
ARRIVE = [*ENTRY,*GATE,"until G1876 17200","wait 1510",CHECK]
RETURN = ["goto 36 16 9400","goto 32 13.5 7400","face 32 11",*INTERACT,
          "untilmap M511 18600","wait 1890",CHECK]


def inspect(n):
    x=11+14*n
    return [f"goto {x} 26.15 12500",f"face {x} 28",*INTERACT,f"until G{1877+n} 11200","wait 1030",CHECK]


def talk(n):
    x=16+14*n
    return [f"goto {x} 23.92 12500",f"face {x} 26",*INTERACT,f"until G{1880+n} 19100","wait 1400",CHECK]


PAINT = ["goto 53 25.9 13700","face 53 28",*INTERACT,"until G492 15800","wait 3610",CHECK]
JUDGE = ["goto 32 21.6 10100","face 32 19",*INTERACT,"until G1883 20800","wait 1750",CHECK]
WALL = [*inspect(0),*talk(0)]
GUESTS = ["goto 14 21.3 11000","face 13 19",*INTERACT,"until G1884 15300","wait 860",CHECK,
          "goto 39 21.48 13000","face 39 19",*INTERACT,"until G1885 14100","wait 920",CHECK]


def receive_prize():
    # The game returns control twice, first by the hostess and then
    # facing Yutaka. Wait for the actor event before walking to the dais.
    from test_jade_tanto import TAKE,NOTE
    return ["until G1788 708000","untilmap M511 38000","wait 1450",*TAKE,*NOTE]


SUMAI = ["goto 54.5 35.5 9200","face 52 34",*INTERACT,*receive_prize(),"wait 2590",CHECK]


# For the full Grand Sumai harness: start as P103 at 52,31 with only
# G489, then play these steps up through the second hostess interaction.
NORMAL_CHOICES="0,0,0,0,0,0,0,0,1"


def normal_entry():
    steps=[*ARRIVE,*PAINT,*talk(2),*talk(1),*talk(0),*JUDGE,*RETURN,*SUMAI[:4]]
    # Allow even unskipped dialogue and the original Yutaka takes to finish.
    route=[]
    for s in steps:
        if s==CHECK or s.startswith("shot "): continue
        if s.startswith(("until ","untilmap ")): s=" ".join(s.split()[:2])+" 72000"
        if s=="wait 3250": s="wait 6500"
        if s=="wait 3610": s="wait 12200"
        route.append(s)
    return route


def read_result(case):
    log=(OUT/("gallery_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[GALLERY\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    if case in ("decline","plum","out","resume","judge","home","win","post","reverse","lose","lion","garden"):
        assert "LOADSAVE done on " in log,case
    verify(case,rows,log)
    print(case,"PASS",len(rows),*rows[-1])
    return rows,log


def run(case, steps, x=52, z=31, start="M511", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="", hour=13, lead="P103"):
    import playbot
    name = "gallery_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("court_" + uuid.uuid4().hex + ".bin")
    args = ["gallerytrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"gallerysave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv="30", choice=choice, extra=args, quiet=True, hidden=True, fast=case!="normal",
                              secs=790 if case in ("win","lose") else 416 if case=="normal" else 240)
    assert not late,case
    rows,log = read_result(case)
    if save:
        src = Path(playbot.TOOL)/target
        assert "[GALLERY-SAVE]" in log
        (OUT/name/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    return rows, log


def reload_game(seed, case, steps, save=None, mid="M499", choice="0,0", extras=()):

    import playbot
    payload = (OUT / ("gallery_" + seed) / "state.bin").read_bytes()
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
    if case=="normal":
        # The route test stops by declining the final Begin prompt. The
        # separate win and loss probes play through the complete bracket.
        return run(case,[*normal_entry(),"wait 6700",CHECK],extra=["hear"],choice=NORMAL_CHOICES.rsplit(",",2)[0]+",1")
    if case=="closed":
        return run(case,["wait 2230",CHECK,"shot gallery_closed_gate","hold up 1130","wait 335",CHECK,
                     "face 70 65",*INTERACT,"wait 1710",CHECK,"goto 64 61 5400","goto 64 65 4500",
                     "hold right 1300","wait 450",CHECK,"goto 64 60 5300","goto 76 60 8100","goto 76 65 5100",
                     "hold left 1300","wait 420",CHECK],70,60,save="G489")
    if case=="decline":
        return reload_game("closed",case,["goto 76 61 6300","goto 54.5 35.5 13400",
                         "face 52 34",*INTERACT,"wait 3380",CHECK],mid="M511",choice="1")
    if case=="cross":
        return run(case,["wait 2420",CHECK,"hold up 1400","wait 356",CHECK,"shot gallery_cross_wall",
                         "goto 70 63 4100","face 70 65",*INTERACT,"untilmap M499 20600",
                         "wait 3020",CHECK,*RETURN],70,60,flags="G489,G1875,G1876,G1227=354")
    if case=="threshold":
        return run(case,["wait 2410",CHECK,"hold up 990","wait 455",CHECK],70,65)
    if case=="start":
        return run(case,[*ARRIVE,"shot gallery_start_entry"],save="G1876")
    if case=="plum":
        return reload_game("start",case,[*inspect(1),*inspect(1),*talk(1)],save="G1881",choice="1")
    if case=="out":
        return reload_game("plum",case,[*RETURN],save="G1881")
    if case=="resume":
        return reload_game("out",case,[*GATE,"wait 3280",CHECK,*PAINT,*talk(2),*WALL,*GUESTS],
                           mid="M511",choice="0,1,0,0,1",save="G1885")
    if case=="judge":
        return reload_game("resume",case,[*inspect(0),*JUDGE],save="G1883",choice="0,0")
    if case=="home":
        return reload_game("judge",case,[*RETURN],save="G1883")
    if case=="win":
        return reload_game("home",case,SUMAI,mid="M511",choice="0,1",save="G491",extras=["mini win"])
    if case=="post":
        return reload_game("win",case,[*GATE,"wait 3100",CHECK,"goto 53 25.95 13600",
                     "face 53 28",*INTERACT,"wait 2870",CHECK,*RETURN],mid="M511")
    if case=="follower":
        return run(case,["wait 2350",CHECK,*GATE,"wait 3240",CHECK,*PAINT,*RETURN],
                   70,60,flags="G489,G1875,G1876,G1227=354",lead="P132",party="P103",choice="0")
    if case=="hire":
        return run(case,[*ARRIVE,*talk(1),*RETURN],flags="G489,G293=18,G294=2",party="P132",choice="0,1")
    if case=="reverse":
        return reload_game("start",case,[*PAINT,"goto 57 22.7 7400","face 57 25",*INTERACT,"wait 1930",
            *inspect(2),*talk(2),*talk(1),*talk(0),*JUDGE,*RETURN],save="G1883",choice="3,0,0,1,1,1")
    if case=="lose":
        return reload_game("reverse",case,SUMAI,mid="M511",choice="0,1,1,1",extras=["mini lose"])
    if case in ("lion","garden"):
        return reload_game("start",case,PAINT,choice="1" if case=="lion" else "2")
    if case=="old":
        return run(case,["wait 2150",CHECK,*GATE,"wait 3350",CHECK,"goto 53 25.95 13100","face 53 28",
                         *INTERACT,"wait 2090",CHECK,*RETURN],70,59,flags="G489,G491,G492=1,G493,G1227=51")
    if case=="before":
        return run(case,["wait 2300",CHECK,"face 24 28",*INTERACT,"wait 2060",CHECK],24,25.4,"M512")
    if case=="theft":
        return run(case,["wait 2080",CHECK,"goto 28 24 7800","until G493 11700","wait 2390",CHECK,
                       "shot gallery_theft_gap","goto 24 25.4 7600","face 24 28",*INTERACT,"wait 1900",CHECK],
                       21,21,"M512",flags="G489,G491,G492=3,G1227=359")
    if case=="departed":
        return run(case,["wait 2300",CHECK,"goto 28 24 7800","wait 1390",CHECK],
                   21,21,"M512",flags="G489,G491,G492=3,G493,G495,G496,G1227=385")
    if case=="honor":
        return run(case,["wait 2850",CHECK,"face 82 28",*INTERACT,"wait 2140",CHECK],82,25.3,"M512")
    raise ValueError(case)


def verify(case,rows,log):
    assert rows,case
    # Every check is sampled from the live engine, including snapshots after
    # a transfer. Assert the latch and collision bitmap independently.
    hall=[r for r in rows if r[0]=="M511"]
    latch=re.findall(r"\[LATCH\] (\d+) (\d+) (\d+) (\d+.\d+)",log)
    assert len(latch)==len(hall),(case,hall,latch)
    for r,lock in zip(hall,latch):
        opened=r[1][0]=="1" or r[1][11]=="1"
        assert lock==(("0","0","0","1.000") if opened else ("1","1","24","0.000")),(case,r,lock)
    for row in rows:
        mid,bits,stage,goal,u,v,answer,scroll,knife,win,team,x,z=row
        expected={"hire":"-P103-P132","follower":"-P132-P103"}.get(case,"-P103")
        assert team==expected,(case,row)
        # Score and inventory cannot appear from an exit, a judge or a re-read.
        assert scroll==str(int(answer=="1" and case!="old")),(case,row)
        assert knife==str(int(bits[11]=="1" and case not in ("old","theft","departed"))),(case,row)
        assert win==str(int(bits[11]=="1" and case in ("win","post"))),(case,row)
        if mid=="M511" and bits[0]=="1" and bits[8]=="0":
            assert row[3:6]==["M511","35.0","32.5"],row
        if mid=="M499" and bits[11]=="0":
            assert bits[:2]=="11",row
            if bits[8]=="1":
                assert row[2:6]==["358","M511","26.0","17.0"],row
            elif bits[2:8]=="111111" and answer!="0":
                assert row[2:6]==["357","M499","16.0","9.5"],row
        if bits[11:]=="10" and mid!="M499":
            assert row[2:6]==["359","M512","14.0","12.0"],row
    if case=="cross":
        assert rows[0][0]==rows[1][0]=="M511" and 32.8<float(rows[1][12])<33.4,rows
        assert 34.8<float(rows[1][11])<35.2,rows[1]
        assert rows[2][0]=="M499" and rows[2][1]=="1100000000000",rows
    if case=="follower":
        mark=re.search(r"\[BRUSH\] M499 ([0-9.]+) ([0-9.]+) ([0-9.]+) (\d+)",log)
        assert mark and 25.85<float(mark[1])<26.92 and 13.65<float(mark[3])<14.33 and int(mark[4])>10
        assert rows[-1][6:8]==["1","1"] and rows[-1][2]=="355"
    if case in ("out","home","post","reverse","old","hire","cross","follower"):
        assert rows[-2][0]=="M499" and rows[-1][0]=="M511",rows
        assert rows[-1][1:3]==rows[-2][1:3],rows
        assert rows[-1][6:11]==rows[-2][6:11],rows
        x,z=map(float,rows[-1][-2:])
        assert abs(x-35.)<.18 and abs(z-30.25)<.16,(x,z)
    if case=="normal":
        spoken=re.findall(r"HEAR SAY (-?\d+) ",log)
        ended=re.findall(r"HEAR END (-?\d+) ",log)
        assert len(spoken)>=8 and spoken==ended and "HEAR CUT" not in log,(spoken,ended)
        assert re.findall(r"CHOICE (\d+): ",log)==["0"]*7+["1"]
        assert rows[0][1:3]==["1111111110000","358"] and rows[0][6:8]==["1","1"],rows
        assert "MSG Hostess: The Grand Sumai is about to begin." in log
        assert "CHOICE 1: Not yet." in log
    if case in ("start","hire","resume","post","old"):
        assert len(re.findall(r"BOT reached M499 32\.0 14\.0",log))==1,case
        assert log.count("The court gathers around blank silk")==int(case in ("start","hire")),case
    if case in ("closed","decline","threshold"):
        assert all(r[0]=="M511" and r[1]=="0"*13 and r[6]=="0" for r in rows),rows
        if case=="closed":
            assert "gallery is roped off" in log
            assert 30.8<float(rows[1][12])<31.5,rows
            a,b=rows[-2:]
            assert 32.8<float(a[11])<33.5 and 36.5<float(b[11])<37.3,(a,b)
            assert all(31.5<float(r[12])<33.5 for r in (a,b)),(a,b)
        if case=="threshold":
            assert all(30.0<float(r[12])<31.5 for r in rows),rows
        if case=="decline": assert "CHOICE 1: Not yet." in log
        return
    first,last=rows[0],rows[-1]
    if case in ("start","hire"):
        assert first[1]=="0"*13 and rows[1][1:3]==["1000000000000","353"]
        assert rows[2][1:3]==["1100000000000","354"]
        assert "swing.raw" in log and "admit.raw" in log
        if case=="hire":
            people=re.findall(r"\[HIRE\] (M\d+) (\d+) (\d+) (\d+)",log)
            assert len(people)==len(rows) and all(p[1:]==("18","2","1") for p in people),people
            assert last[1]=="1101001000000"
    if case=="plum":
        assert first[1]=="1100000000000" and rows[1]==rows[2],rows
        assert rows[1][1]=="1101000000000" and last[1]=="1101001000000"
        assert log.split("MSG Doji poet:",1)[0].count("First Plum   /")==2
    if case in ("out","resume"): assert first[1]=="1101001000000",first
    if case=="resume":
        assert rows[1][1:3]==first[1:3]
        assert [r[2] for r in rows]==["354","354","355","355","356","357","357","357"],rows
        assert [r[1] for r in rows[2:6]]==["1101001000000","1101101100000","1111101100000","1111111100000"]
        assert "The Wall is the noise." in log and "The theme is tranquillity" not in log
        assert "MSG Kaiu Mami:" in log and "MSG Soshi courtier:" in log
        assert last[1]=="1111111101100" and last[6:8]==["1","1"]
        assert log.count("Got a Scroll of Acclaim.")==1
    if case in ("resume","reverse","lion","garden"):
        assert "[BRUSH] M499 " in log,case
        assert last[6]==dict(resume="1",reverse="4",lion="2",garden="3")[case]
    if case in ("judge","reverse"):
        assert log.count("MSG Court judge: In the painting")==1
        assert "MSG Court judge: One last question." in log
        if case=="judge":
            assert first[1]=="1111111101100" and last[1]=="1111111111100"
            assert "Three. I had to put my nose" in log and "Just so. Even tied up" in log
        else:
            assert last[1]=="1111111110000",last
            assert "Quite likely." in log and "The one on the quay is dark" in log
            assert "That's not tranquil at all." in log
    if case in ("home","win","lose"):
        assert first[1]==("1111111110000" if case=="lose" else "1111111111100")
        assert first[2]=="358" and first[6]==("4" if case=="lose" else "1")
    if case in ("win","lose"):
        assert last[1]==first[1][:11]+"10" and last[2]=="359"
        assert log.count("Got the Jade Tanto.")==1 and last[8]=="1"
        if case=="win":
            assert all(f"mini-game sumai_{k} result 1" in log for k in ("bard","matsu","wall"))
            assert "You moved me. Nobody moves me." in log
        else:
            assert "mini-game sumai_bard result 2" in log and "sumai_matsu open" not in log
            assert "For spirit, Shizue-san. You earned it." in log
    if case in ("post","old"):
        assert all(r[1:3]==first[1:3] and r[6:11]==first[6:11] for r in rows)
        assert first[1:3]==(["0000000000011","51"] if case=="old" else ["1111111111110","359"])
        assert "One Snowflake   /" in log and "What will you paint?" not in log
    if case in ("before","theft","departed"):
        # An absent actor must have neither a reply page nor a visible model.
        states=re.findall(r"\[WITNESS\] (\d+) (-?\d+) (\d+)",log)
        expected=[]
        for row in rows:
            page=int(row[1][-1]) if case=="theft" else -1
            expected.extend((n,str(page),str(int(page>=0))) for n in ("100","101"))
        assert states==expected,(case,states,expected)
    if case=="departed":
        assert len(rows)==2 and all(r[1][-2:]=="11" and r[2]=="385" for r in rows)
        assert "One is missing" not in log
    if case in ("before","honor"):
        assert all(r[1]=="0"*13 for r in rows)
        assert ("Duty   /" if case=="before" else "Honor   /") in log
    if case=="theft":
        assert first[1][-2:]=="10" and all(r[1][-2:]=="11" and r[2]=="51" for r in rows[1:])
        assert "One is missing" in log and "Duty   /" not in log


def commands(obj):
    if isinstance(obj,list):
        for item in obj: yield from commands(item)
    if isinstance(obj,dict):
        if "cmd" in obj: yield obj
        for item in obj.values(): yield from commands(item)


class GalleryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.world={mid:maps[mid] for mid in ("M499","M511","M512")}
        cls.gvars=json.loads((PROJECT/"data/gvar.json").read_bytes())
        cls.gallery=maps["M499"]["event"]
        cls.hall=maps["M511"]["event"]
        cls.dojo=maps["M512"]["event"]

    def test_escort_requirements_match_hall(self):
        # Reuse every active hire rule, including Gonta's temporary absence.
        # The Doji poet is already standing next to her painting.
        escorts = {f"#{100 + int(k[1:-1])}#": v for k, v in self.hall.items()
                   if v.get("moveaction") == "rt_follow" and v["mdlid"] != "EP549"}
        visitors = {k: v for k, v in self.gallery.items() if v.get("moveaction") == "rt_follow"}
        self.assertEqual(visitors, escorts)

    def test_generation(self):
        import stage_quests,gen_maps
        maps,gv=deepcopy(self.world),deepcopy(self.gvars)
        story.apply(maps,gv)
        story.apply(maps,gv)
        self.assertEqual(maps,self.world)
        self.assertEqual(gv,self.gvars)
        self.assertEqual(stage_quests.STEPS[103:110],story.OBJECTIVES)
        for mid,ids in (("M511",[11,100,101,102,103]),("M512",[11,12,14,100,101])):
            _,ev=gen_maps.make(mid)
            stage_quests.retain_coast(mid,ev.ev,self.world[mid])
            for n in ids:
                k=f"#{n}#"
                self.assertEqual(ev.ev[k],maps[mid]["event"][k])
            with self.assertRaises(ValueError): story.retain(mid,{"#101#":{}},self.world[mid])
        with self.assertRaises(ValueError): story.apply(maps,{"G1875":{"name":"other"}})

    def test_hall_door(self):
        door=self.hall["#100#"]
        self.assertEqual(door["pos"],[70,10,65,2])
        self.assertEqual(door["mdl"]["r"],[0,1.,0,1.35,1.,.88])
        for pg,n in zip(door["page"],("G1875","G491"),strict=True):
            self.assertEqual(pg["reqs"],[story.flag(n)])
            self.assertEqual(pg["cmdblock"],[story.go("M499",16.,7.)])
        notice=self.hall["#101#"]["page"][0]
        self.assertEqual(notice["reqs"],[story.flag("G1875",False),story.flag("G491",False)])
        self.assertNotIn("cmd_mapmove",str(notice))
        ret=self.gallery["#1#"]["page"][0]["cmdblock"][0]["dest"]
        self.assertEqual(ret["mapid"],"M511")
        self.assertEqual(ret["pos"][:3],[35.,None,30.25])
        self.assertEqual([self.hall[k]["dest"]["mapid"] for k in ("#1#","#2#")],["M563","M512"])
        self.assertIn('["M499", 35.0, 32.5, 1.35, 0.88',(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8"))

    def test_visits_and_adjudication(self):
        for i in range(3):
            inspected=story.setv("G"+str(1877+i))
            discussed=story.setv("G"+str(1880+i))
            frame=list(commands(self.gallery[f"#{10+i}#"]))
            guest=list(commands(self.gallery[f"#{20+i}#"]))
            self.assertIn(inspected,frame)
            self.assertNotIn(discussed,frame)
            self.assertIn(inspected,guest)
            self.assertIn(discussed,guest)
            self.assertEqual(sum(x["cmd"]=="cmd_choices" for x in guest),1)
        self.assertEqual(sum(v["mdlid"]=="EP549" for v in self.gallery.values()),1)
        judge=self.gallery["#30#"]["page"][1]
        self.assertEqual(judge["reqs"],[*story.DURING,story.flag("G1883",False),*story.READY])
        self.assertEqual(sum(x["cmd"]=="cmd_choices" for x in commands(judge)),2)
        self.assertEqual(judge["cmdblock"][-2:], [story.setv("G1883"),story.UPDATE])

    def test_awards_and_order(self):
        all_paint=self.gallery["#13#"]["page"]
        paint=all_paint[-1]
        self.assertEqual(paint["reqs"],[*story.DURING,story.flag("G492",0)])
        branches=paint["cmdblock"][1]["cmdblocks"]
        self.assertEqual(len(branches),4)
        for i,b in enumerate(branches,1):
            self.assertIn(story.setv("G492",i),b)
            awards=[(q["itemid"],q["num"]) for q in commands(b) if q["cmd"]=="cmd_itemop"]
            self.assertEqual(awards,[("I157",1)] if i==1 else [])
        self.assertNotIn("I157",str(all_paint[:-1]))
        invitation=self.hall["#11#"]["page"][1]["cmdblock"][0]
        self.assertEqual(invitation["reqs"],[story.flag("G1883")])
        opening=invitation["cmdblocks"][1]
        self.assertNotIn("sumai_",str(opening))
        self.assertNotIn("G492",str(opening))
        bracket=invitation["cmdblocks"][0][1]["cmdblocks"][0]
        self.assertNotIn("W137",str(bracket))
        take=self.hall["#102#"]["page"][0]["cmdblock"]
        watch=self.hall["#103#"]["page"][0]["cmdblock"]
        awards=[q["itemid"] for q in commands(take) if q["cmd"]=="cmd_itemop"]
        self.assertEqual(awards,["W137"])
        for k in ["bard","matsu","wall"]: self.assertIn(f"sumai_{k}",str(bracket))
        self.assertEqual(bracket[-1],story.obj(374))
        self.assertIn(story.obj(375),take)
        self.assertEqual(watch[-3:-1],[story.setv("G491"),story.obj(359)])
        self.assertEqual(watch[-1]["text0"],"Rest and save.")
        self.assertIn("G491",str(self.dojo["#11#"]))
        self.assertNotIn(story.setv("G493"),list(commands(self.gallery)))
        theft=self.dojo["#11#"]["page"][0]["cmdblock"][0]
        self.assertEqual(theft["reqs"],[story.flag("G493",False),story.flag("G491")])
        lines=theft["cmdblocks"][0]
        self.assertEqual(lines[0],story.setv("G493"))
        self.assertEqual(lines[-2:],[story.setv("G493"),story.obj(51)])

    def test_witnesses_leave_after_dinner(self):
        data={"M512": {"event": deepcopy(self.dojo)}}
        for k in ("#100#", "#101#"):
            actor=data["M512"]["event"][k]
            self.assertEqual(actor["reqs0"],[story.flag("G491"),story.flag("G495",False)])
            self.assertEqual(actor["page"][1]["reqs"],[story.flag("G493"),*actor["reqs0"]])
            actor["page"][1]["reqs"]=[story.flag("G493")]
        for _ in range(2):
            story.upstairs(data)
            self.assertEqual(data["M512"]["event"],self.dojo)

    def test_art(self):
        from PIL import Image
        from hashlib import sha256
        env=PROJECT/"resource/native_environment"
        self.assertTrue((PROJECT/"data/mapdata/M499.bw").stat().st_size>400)
        hashes=set()
        for key in story.WORKS:
            tex=env/"tex"/f"court_{key}.png"
            hashes.add(sha256(tex.read_bytes()).digest())
            with Image.open(tex) as im:
                self.assertGreaterEqual(im.width,800)
                self.assertGreaterEqual(im.height,500)
                self.assertEqual(im.width*5,im.height*8)
            for ext in ("mdl","pm"): self.assertTrue((env/f"court_{key}.{ext}").is_file())
        self.assertEqual(len(hashes),9)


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
