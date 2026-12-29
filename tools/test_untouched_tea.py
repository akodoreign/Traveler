"""Coast inn. --engine all in order. Use earlier legacy only with the b6364bab controls.
reject order away pour carry return done full known missed early pending inspect verdict notice
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import untouched_tea as story
from test_coast_tide import RIDER
from test_camellia_dawn import commands

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def read_result(case):
    log=(OUT/("brief_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[BRIEF\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    if case in ("pending","inspect","verdict","notice"): verify_trial(case,rows,log)
    else: verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE=RIDER+",G1921,G1227=257"


def run(case, steps, x=61, z=21, start="M297", flags=BASE, save=None,
        extra=(), choice="1", party="", hour=12.48, lead="P104", lv="51"):
    import playbot
    name = "brief_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("brief_" + uuid.uuid4().hex + ".bin")
    args = ["brieftrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"briefsave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=580 if case=="verdict" else 315)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[BRIEF-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def fixture(seed):
    return (OUT / ("brief_" + seed) / "state.bin").read_bytes()


def reload_game(seed, case, steps, save=None, mid="M297", choice="1", extras=()):

    import playbot
    payload = fixture(seed)
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, [f"untilmap {mid} 28000", "wait 8410", CHECK, *steps],
                        17, 11, "M903", "G000", save=save, extra=["loadsave " + dest.stem[4:],"tank",*extras], party="", choice=choice)
        assert "LOADSAVE done on " in log and rows[0][0]==mid,(case,mid)
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()



START=["wait 6400",CHECK]
ENTER=["goto 61 22.6 6600","hold up 315","untilmap M940 19500","wait 2490",CHECK,"shot @name_inn"]
def visit(x,z,name):
    return [f"face {x} {z}","wait 475",CHECK,"shot @name_"+name,"hold z 110","wait 1480",
            "untilmap M940 31500","wait 1250",CHECK,"shot @name_"+name+"_after"]
WEST=["goto 14 11 8100",*visit(12,11,"west")]
EAST=["goto 19 12.5 8700",*visit(19,15,"east")]
SERVE=["goto 16.6 11.5 7100","wait 440","shot @name_walk","goto 14 11 7400",*visit(12,11,"return")]

DOOR=["goto 16 10.4 8050","hold down 370","untilmap M297 22800","wait 2150",CHECK,"shot @name_out"]
KEEPER=["goto 16.3 12.4 7700",*visit(16,15,"keeper")]
def engine(name):
    if name=="earlier":
        return reload_game("old_before",name,[*WEST,*EAST,*SERVE],mid="M940",choice="0")
    if name=="legacy":
        return reload_game("old_after",name,[*WEST,*DOOR,*ENTER,*WEST],mid="M940",choice="1")
    if name=="reject":
        return run(name,[*START,*ENTER,*WEST,*DOOR],save=name,hour=17.7,choice="1")
    if name=="order":
        return reload_game("reject",name,[*ENTER,*WEST],save=name,choice="0")
    if name=="away":
        return reload_game("order",name,[*DOOR],mid="M940",save=name,extras=["briefadvance 24.12"])
    if name=="pour":
        return reload_game("away",name,[*ENTER,*EAST],save=name)
    if name=="carry":
        return reload_game("pour",name,[*DOOR],mid="M940",save=name)
    if name=="return":
        return reload_game("carry",name,[*ENTER,*SERVE],save=name,extras=["briefadvance 45.28"])
    if name=="done":
        return reload_game("return",name,[*WEST,*DOOR,*ENTER,*WEST],mid="M940")
    if name=="full":
        return run(name,[*START,*ENTER,*WEST,*EAST,*SERVE,*KEEPER],party="P133,P132,P131",
                   flags=BASE+",G293=7,G294=2",hour=19.21,choice="1")
    if name=="known":
        return run(name,[*START,*ENTER,*WEST,*EAST,*SERVE],party="P102,P131",hour=23.965,
                   flags=BASE+",G698",choice="1")
    if name=="missed":
        return run(name,[*START,*ENTER,*WEST,*EAST,*SERVE],hour=.91,choice="0")
    if name=="early":
        return run(name,[*START,*ENTER,*WEST,*EAST],flags=RIDER,hour=21.24,choice="1")

    if name=="pending":
        return run(name,[*START,*ENTER,*WEST],flags=BASE+",G698,G1230,G1227=211",hour=17.14,choice="1")
    if name=="inspect":
        return run(name,[*START,"warp M628 22 14","wait 1880","face 22 17","wait 415",CHECK,
            "shot @name_first","hold z 119","wait 1540","untilmap M628 44000","wait 932",CHECK,
            "shot @name_next","warp M574 45 48","wait 1820",CHECK,"shot @name_gate"],
            flags=BASE+",G698,G1730,G1731,G1230,G1227=211,G1926")
    if name=="verdict":
        return reload_game("return",name,[
           "warp M653 56 9","wait 1740","until G1709 325000","untilmap M653 77000","wait 1600",CHECK,
           "shot @name_court","warp M297 83 15","wait 3180","untilmap M297 42000",CHECK,"shot @name_end"],
           mid="M940",save=name,extras=["mini keys","trialrec all","minishot brief_verdict"])
    if name=="notice":
        return reload_game("verdict",name,["wait 5600","untilmap M297 32000",CHECK,
            "shot @name_once","warp M940 14 11","wait 2200",CHECK,*DOOR],
            mid="M297",extras=["briefnotice"])
    raise KeyError(name)

class UntouchedTea(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={k:raw[k] for k in ("M940","M297")}
        cls.clue_maps={k:raw[k] for k in ("M285","M286","M288","M573","M294","M628","M935")}
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())
        cls.inn=cls.maps["M940"]["event"]

    def test_regenerate(self):
        import gen_maps, stage_quests, phoenix_rendezvous
        for keep in (False,True):
            local=deepcopy(self.maps)
            gv=deepcopy(self.gv)
            inn=deepcopy(gen_maps.make("M940")[1].ev)
            if keep:
                stage_quests.retain_coast("M940",inn,self.maps["M940"])
                with self.assertRaises(ValueError):
                    stage_quests.retain_coast("M940",inn,self.maps["M940"])
            local["M940"]["event"]=inn
            phoenix_rendezvous.apply(local,gv)
            phoenix_rendezvous.apply(local,gv)
            for n in range(4,8):
                self.assertEqual(inn[f"#{n}#"],self.inn[f"#{n}#"])
            self.assertEqual(gv,self.gv)
        almost=deepcopy(self.inn)
        del almost["#7#"]
        with self.assertRaises(ValueError): story.apply(almost,{})
        with self.assertRaises(ValueError): story.apply(self.inn,{story.STEP:{"name":"occupied"}})

    def test_locations(self):
        import gen_maps, exittour
        m,ev=gen_maps.make("M940")
        seen,blocked,heights=exittour.reach_map(m,ev)
        for x,z in [(14,11),(16,10),(18,12),(19,12),(19,13),(19,15),(12,11)]:
            self.assertTrue(seen[z,x] and not blocked[z,x] and heights[z,x]==2)
        self.assertEqual(self.inn["#2#"]["role"],"hotel")
        self.assertEqual(self.inn["#3#"]["mdlid"],"EP212")
        self.assertEqual(self.inn["#4#"]["mdlid"],"EP202")
        self.assertEqual(self.inn["#4#"]["reqs0"],story.ENTRY+[story.flag("G1923")])
        for step in (0,1,2):
            event=self.inn[f"#{5+step}#"]
            self.assertEqual(event["pos"],[19,2,15,2] if step==1 else [12,2,11,2])
            gates=story.ENTRY+[story.flag(story.STEP,step)]
            page=event["page"][0]
            self.assertEqual([event["reqs0"],page["reqs"],page["cmdblock"][0]["reqs"]],[gates]*3)
            self.assertEqual(page["trigger"],1)
        self.assertEqual(json.loads((ROOT/"tools/_objectives.json").read_bytes())[413:415],list(story.OBJECTIVES))

    def test_investigation_and_road_notice(self):
        from phoenix_rendezvous import MARKER
        self.assertIn(MARKER.strip(),(PROJECT/"plugin/rokugan/RokuganMarker.sk").read_text(encoding="utf8"))
        clues=re.findall(r'\["(G17\d\d)","(M\d\d\d)",([\d.]+),([\d.]+)\]',MARKER)
        self.assertCountEqual([c[0] for c in clues],[f"G17{n}" for n in (*range(12,24),25)])
        for clue,mid,x,z in clues:
            self.assertTrue(any([e["pos"][0],e["pos"][2]]==[float(x)*2,float(z)*2] and clue in str(e["page"])
                                for e in self.clue_maps[mid]["event"].values()), (clue,mid,x,z))
        current=self.maps["M297"]["event"]
        evt=deepcopy(current)
        pages=evt["#96#"]["page"]
        self.assertEqual(len(pages),3)
        self.assertEqual(pages[-1]["reqs"],[story.flag("G701"),story.flag("G1709",False)])
        self.assertFalse(pages[-1]["cmdblock"])
        pages.pop()
        story.defer_notice(evt)
        story.defer_notice(evt)
        self.assertEqual(evt,current)

    def test_words_and_credit(self):
        from hashlib import sha256
        sites=[self.inn[f"#{n}#"] for n in (5,6,7)]
        lines=sorted(json.dumps(c,sort_keys=True) for c in commands(sites) if c["cmd"]=="cmd_showmsg"
            and c["text"] not in {"Objective: "+s for s in story.OBJECTIVES})
        self.assertEqual(len(lines),11)
        self.assertEqual(sha256(json.dumps(lines).encode()).hexdigest(),
                         "a6faafcba34e493d743e183cab706d34aee72479c99a7a0eaada1c8e88c5c65e")
        self.assertEqual(sum("trialGuestJoin" in c.get("code","") for c in commands(sites)),1)
        self.assertNotIn("trialGuestJoin",str(sites[:2]))
        self.assertNotIn("waitForSceneHour",str(sites[1:]))
        self.assertIn("h >= 19.0 && h < 24.0",str(sites[0]))
        self.assertIn("Come back later.",str(sites[0]))
        self.assertEqual([c["rvar"] for c in commands(sites) if c.get("lvar")=="G1227"],[414,415,246])
        for g in ("G1926","G1731","G1730"):
            self.assertEqual([c for c in commands(sites[2]) if c.get("lvar")==g],[story.setv(g)])
        self.assertFalse([c for c in commands(sites) if c.get("lvar")=="G698"])

def verify(case,rows,log):
    def records(tag):
        return [s.split() for s in re.findall(r"\["+tag+r"\] (.*)",log)]
    assert all(len(row)==18 for row in rows),(case,rows)
    assert not any(s in log for s in ("BOT jump","BOT detour","compile error","EventRunner ERROR")),case
    ids={"reject":[257], "order":[257,414], "away":[414], "pour":[414,415],
         "carry":[415], "return":[415,246], "done":[246], "legacy":[246], "early":[256]}
    objectives=[int(r[8]) for i,r in enumerate(rows) if not i or rows[i-1][8]!=r[8]]
    assert objectives==ids.get(case,[257,414,415,246]),(case,objectives)
    depart=["M940","M297"]
    maps=[r[0] for i,r in enumerate(rows) if not i or rows[i-1][0]!=r[0]]
    expected={"reject":["M297","M940","M297"], "away":depart, "carry":depart,
              "done":depart+["M940"],"legacy":depart+["M940"],"earlier":["M940"]}
    assert maps==expected.get(case,["M297","M940"]),(case,maps)
    if case in ("order","away","pour","carry","return","done","legacy","earlier"):
        assert "LOADSAVE done on "+rows[0][0] in log
    if case in ("reject","order","away","pour","carry","return"):
        assert "[BRIEF-SAVE] "+rows[-1][0] in log
    starts=case in ("order","known","full","missed","earlier")
    tray=case in ("pour","known","full","missed","earlier")
    meeting=case in ("return","known","full","missed","earlier")
    result={"full":0,"known":1}.get(case,2)
    team,controls=records("BRIEF-TEAM"),records("BRIEF-CTRL")
    old=team[0]
    names=[s.split("+")[0] for s in old]
    expected={"full":["P104","P133","P132","P131"], "known":["P104","P102","P131"],
              "legacy":["P104","P102"], "done":["P104","P102"]}
    assert names==expected.get(case,["P104"]),(case,names)
    assert len(team)==len(rows)
    for i,r in enumerate(rows):
        j=int(r[8])
        served=j==246
        stage={414:1,415:2}.get(j,0)
        assert list(map(int,r[1:8]))==[stage,int(stage>0),int(served),int(served),int(served),
                                       result if served else 0,int(case=="known")],(case,r)
        assert r[9:11]==(["7","2"] if case=="full" else ["0","0"])
        assert int(r[11])==int(served and result==2),(case,r)
        joined=served and result==2 and case not in ("legacy","done")
        assert team[i][:len(old)]==old and len(team[i])==len(old)+int(joined),(case,team[i])
        if joined: assert team[i][-1].startswith("P102+")
        if j==256: assert r[12:15]==["M297","45.00","10.50"],r
        elif j==246: assert r[12:15]==["M628","11.00","8.50"],r
        else: assert r[12:15]==(["M940","9.50","7.50"] if stage==1 else ["M940","6.00","5.50"]),r
        if i: assert float(r[15])>=float(rows[i-1][15]),(case,r)
        if r[0]!="M940": continue
        row=controls.pop(0)
        assert list(map(int,row[:7]))==[1,int(bool(stage)),int(bool(stage or served)),0,
              int(bool(stage and case=="known")),0,1],(case,row,r)
        x,y,z,hx,hy,hz=map(float,row[7:])
        if stage==1: assert abs(x-9.65)+abs(z-7.47)<.03
        if stage==2:
            # Check the tray against the actual carrier, including shorter rigs.
            assert abs(x-float(r[16]))+abs(z-float(r[17]))<.65
            assert abs(y-hy-.027)<.005 and abs(((x-hx)**2+(z-hz)**2)**.5-.114)<.005,(case,row)
            assert 1.55<hy<2.35,(case,row)
        if served: assert abs(x-5.24)+abs(z-4.84)+abs(y-1.401)<.01
    assert not controls
    for row in records("KEEPER"):
        if row[0]=="free":
            assert row[4]=="1" and float(row[6])>1.6,(case,row)
    times=[float(row[15]) for row in rows]
    if case in ("order","missed","earlier"):
        assert times[0]<19.<=times[-1]<19.2
    else: assert times[-1]-times[0]<.3,(case,times)
    if case=="away": assert times[0]>=24.
    if case=="return": assert times[0]>=45.
    if case=="known": assert times[0]<24.<=times[-1],times
    for text,yes in [("CHOICE 0: Wait at the table until evening.",case in ("order","missed","earlier")),
                     ("CHOICE 1: Come back later.",case=="reject"),
                     ("A thin man in gaijin spectacles orders tea.",starts),
                     ("He leaves the tea untouched.",meeting),
                     ("MSG Isawa Haruki: You came all this way for a stranger?",meeting),
                     ("Kitsuki Gendo joins your party as a guest",meeting and result==2),
                     ("Kitsuki Gendo is already in your party.",meeting and result==1),
                     ("Kitsuki Gendo could not join your party.",meeting and result==0)]:
        assert log.count(text)==int(yes),(case,text,log.count(text))
    assert "Objective: the road-marker near here" not in log,case
    beats=records("BRIEF-BEAT")
    names=(["arrive1080","order789","seat1425"] if starts else [])
    if tray: names+=["pour1250","lift1090"]
    if meeting: names+=["serve1100","serve2060","untouched925","summons1000","study1190","ask540",
                         "answer800","finish910"]
    assert [r[0] for r in beats]==names,(case,beats)
    for r in beats:
        assert r[1]=="1" and int(r[5])==int(case=="known"),(case,r)
        assert int(r[2])==int(r[0]=="pour1250") and int(r[3])==int(r[0] not in ("arrive1080","order789"))
        assert int(r[4])==int(r[0] in ("summons1000","study1190","ask540","answer800")),(case,r)

def verify_trial(case,rows,log):
    trial=[line.split() for line in re.findall(r"\[BRIEF-TRIAL\] (.*)",log)]
    assert len(trial)==len(rows),(case,trial)
    for r in rows: assert r[7]=="1" or case=="verdict",(case,r)
    if case=="pending":
        assert all(r[8]=="257" and r[12:15]==["M940","6.00","5.50"] for r in rows)
        assert all(t[0:2]==["1","0"] for t in trial)
        assert "Come back later." in log
    if case=="inspect":
        assert all(t[0:2]==["1","0"] for t in trial)
        assert log.count("(Added to the court record.)")==1
        assert [r[0] for r in rows]==["M297","M628","M628","M574"]
        assert all(r[8]=="246" for r in rows)
        assert [r[12:15] for r in rows]==[["M628","11.00","8.50"]]*2+[
                    ["M628","6.00","12.00"],["M574","20.00","25.00"]]
        assert [r[3] for r in trial]==["0","0","1","1"]
    if case=="verdict":
        assert [r[0] for r in rows]==["M940","M653","M297"]
        assert [r[8] for r in rows]==["246","247","247"]
        assert trial[0][1]=="0" and trial[-1][1:3]==["1","2"]
        assert trial[-1][0]=="1"
        assert rows[-1][7]=="1" and rows[-1][12:15]==["M297","42.00","8.50"]
        assert "[BRIEF-SAVE] M297" in log
        names=re.findall(r"\[BRIEF-TEAM\] (.*)",log)
        assert "P102" in names[0] and "P102" not in names[-1]
    if case=="notice":
        assert [r[0] for r in rows]==["M297","M297","M940","M297"]
        assert [r[8] for r in rows]==["247","211","211","211"]
        assert trial[0][0]=="0" and all(t[0:2]==["1","1"] for t in trial[1:])
        assert rows[-1][8]=="211" and rows[-1][12:15]==["M297","42.00","8.50"]
    assert log.count("Objective: the road-marker near here")==int(case=="notice")

if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for name in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(name)
    elif sys.argv[1:2]==["--verify"]:
        for name in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(name)
    else: unittest.main()
