"""Native checkpoints on the shrine road. Run --engine all in order.

down fetch leave return full partial phoenix past fire paper wolves tree wait salute drill block seller deliver child keeper second finished meeting visit noon dusk road list guard broom legacy later midnight coins wage letter decline circuit crossing
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import lion_road as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()
FLAGS="G470,G472,G486"
INTERACT = ["wait 335", "hold z 105"]


def read_result(case):
    log=(OUT/("lion_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[LION\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",len(rows),*rows[-1])
    return rows,log


def run(case, steps, x=116, z=14.8, start="M250", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="", hour=15, lead="P103", lv="15"):
    import playbot
    name = "lion_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("bank_" + uuid.uuid4().hex + ".bin")
    args = ["liontrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"lionsave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=164)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[LION-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M250", choice="0,0", extras=()):

    import playbot
    payload = (OUT / ("lion_" + seed) / "state.bin").read_bytes()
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


JOBS="G467,G470,G472,G484,G486,G2513"
BURN=JOBS+",G2538"
WOOD=BURN+",G2539,G2540,G2541"
DUSK=WOOD+",G2542,G2543,G2544"
HOME=DUSK+",G2545"

def way(case):
    def start(x,z,flags,steps,mid="M250",save=None,choice="0",hour=15,lv="18"):
        return run(case,[CHECK,*steps],x=x,z=z,flags=flags,start=mid,party="P104",extra=["tank"],choice=choice,save=save,hour=hour,lv=lv)
    def win(flag):
        return ["until "+flag+" 63500","wait 1640",CHECK,"shot @name_after"]
    def talk(x,z):
        if z==26:
            # Do not press Z while the native stage is still placing the party.
            return ["wait 1000",f"face {x} {z}",*INTERACT]
        return ["wait 900","shot @name_enter",f"talkto {x} {z}"]
    def get(x,z,flag):
        return [f"goto {x} {z-2.5} 15100",*talk(x,z),"until "+flag+" 14300","wait 1270",CHECK,"shot @name_after"]
    if case=="fire": return start(45,20,BURN+",G1244=306",["goto 54 20 10300",*win("G1811")],save="G1811")
    if case=="paper": return reload_game("fire",case,get(54,24,"G2539"))
    if case=="wolves": return start(111,20,WOOD+",G1244=307",["goto 120 20 11400",*win("G1812")],save="G1812")
    if case=="tree": return reload_game("wolves",case,get(120,25,"G2542"))
    if case=="wait": return start(68,23.75,DUSK+",G1244=308",[*talk(68,26),*win("G1813")],"M251",save="G1813")
    if case=="salute": return reload_game("wait",case,get(68,26,"G2545"),mid="M251")
    if case=="drill": return start(25,20,JOBS+",G1264,G1265,G1244=105",["goto 34 20 10900",*win("G1865")],save="G1865")
    if case=="block": return start(23,20,JOBS+",G1262,G1244=104",["goto 32 20 10600",*win("G1263")])
    if case=="seller": return start(58,30,JOBS,[*talk(58,32),"until G2538 10500","wait 1100",CHECK],"M241")
    if case=="deliver":return start(58,30,BURN+",G2539,G1244=306",[*talk(58,32),"until G2540 12300","wait 870",CHECK],"M241")
    if case=="child":return start(76,26,WOOD+",G2542,G1244=307",[*talk(76,28),"until G2543 12700","wait 975",CHECK],"M241")
    if case=="keeper":return start(94,26,HOME+",G1244=308",[*talk(94,28),"until G2546 10300","wait 3270",CHECK],"M241",save="G2546",choice="0,0")
    if case=="second": return reload_game("drill",case,[
        "goto 5 20 17000","hold left 2380","untilmap M241 25300","wait 2610",CHECK,
        "goto 145 20 12200","hold right 2380","untilmap M250 25000","wait 2350",CHECK,
        "goto 43 20 19700",*win("G1266")],save="G1266")
    if case=="finished": return reload_game("second",case,[
        "goto 30 20 12300","goto 46 20 11200","wait 1260",CHECK])
    if case=="noon": return start(68,23.75,DUSK+",G1244=308",[*talk(68,26),"wait 1540",CHECK],"M251",choice="1")
    if case=="dusk": return start(68,23.75,DUSK+",G1244=308",[*talk(68,26),*win("G1813"),*talk(68,26),*win("G2545")],"M251",hour=19)
    if case=="road": return start(44,17,JOBS,[*talk(44,19),"until G1262 12300","wait 810",CHECK],"M241")
    if case=="list": return start(44,17,JOBS+",G1262,G1263,G1264",[*talk(44,19),"until G1265 12300","wait 810",CHECK],"M241")
    if case=="guard":return start(76,26,WOOD.split(",G2541")[0]+",G1265,G1244=105",[*talk(76,28),"until G2541 13300","wait 1270",CHECK],"M241")
    if case=="broom":return start(94,26,DUSK.split(",G2544")[0],[*talk(94,28),"until G2544 13300","wait 1270",CHECK],"M241")
    if case=="legacy":return start(94,26,HOME+",G2546",[*talk(94,28),"wait 2350",CHECK],"M241",choice="1")
    if case=="later":return start(94,26,HOME+",G1244=308",[*talk(94,28),"until G2546 10300","wait 2900",CHECK],"M241",choice="1")
    if case=="midnight":return start(94,26,HOME+",G2546",[*talk(94,28),"wait 2900",CHECK],"M241",choice="0,0",hour=23)
    def house(x):
        return [f"goto {x} 18 13300",f"goto {x} 20 7100",*talk(x,22),"wait 3180",CHECK,f"goto {x} 18 6100"]
    if case=="circuit":
        # Approach from the west with the usual residents in town, step out
        # across the shared road and visit the other two houses on the way back.
        return start(55,18,HOME+",G2546,G1814=1,G444,G456,G462",[
            "wait 1750","shot @name_west",*house(47)],"M241",hour=19,save="G1814")
    if case=="crossing": return reload_game("circuit",case,[
        "goto 47 18 7600","goto 95 18 20600","goto 145 19 20100","hold right 2380",
        "untilmap M250 25000","wait 2350",CHECK,
        "goto 5 20 15200","hold left 2380","untilmap M241 25300","wait 2610",CHECK,
        *house(79),*house(62)],mid="M241")
    if case=="meeting": return reload_game("keeper",case,[
        "goto 95 22 7000","goto 95 18 6500",*house(79),*house(62)],mid="M241",save="G1814")
    if case=="visit": return reload_game("meeting",case,[
        *house(62),*house(47),"goto 95 18 20600","goto 95 26 11000",*talk(94,28),
        "wait 2400",CHECK,*talk(94,28),"wait 1800",CHECK],mid="M241")
    if case=="coins": return start(44,17,JOBS+",G1262,G1263,G1244=104",[*talk(44,19),"until G1264 12000","wait 940",CHECK],"M241")
    if case=="wage": return start(44,17,JOBS+",G1262,G1263,G1264,G1265,G1865,G1266,G1244=105",[*talk(44,19),"until G1267 12000","wait 940",CHECK],"M241")
    if case=="letter":return start(44,17,JOBS+",G1262,G1263,G1264,G1265,G1865,G1266,G1267,G519",[*talk(44,19),"until G1274 12300","wait 950",CHECK],"M241")
    if case=="decline":return start(58,30,JOBS,[*talk(58,32),"wait 3100",CHECK],"M241",choice="1")
    raise ValueError(case)


def engine(case):
    down=[CHECK,"face 116 12",*INTERACT,"until G1810 9500","wait 820",CHECK,"shot @name_low"]
    fetch=["goto 120 12.4 6900","face 120 10",*INTERACT,"until G477 8300",
           "wait 910",CHECK,"shot @name_bank","goto 120 12 5300","face 120 10",
           *INTERACT,"wait 1210",CHECK]
    if case=="down": return run(case,down,party="P104",save="G1810",extra=["tank"])
    if case=="fetch": return reload_game("down",case,fetch)
    if case=="leave": return run(case,[CHECK,"face 116 12",*INTERACT,"wait 1130",CHECK],choice="1")
    if case=="return": return reload_game("down",case,[
        "goto 120 19 8100","goto 155 20 18500","hold right 2330","untilmap M251 24600","wait 2200",CHECK,
        "goto 5 20 9100","hold left 2270","untilmap M250 25000","wait 1740",CHECK,
        "goto 120 18 19400",*fetch])
    if case in ("full","partial"): return run(case,[*down,*fetch],extra=["tank","pack "+("99" if case=="full" else "98")])
    if case=="phoenix": return run(case,[*down,*fetch],lead="P104",flags=FLAGS+",G585,G1661",party="P131",extra=["tank"])
    if case=="past": return run(case,[CHECK,"face 116 12",*INTERACT,"wait 1020",CHECK],flags=FLAGS+",G477")
    return way(case)

def verify_jobs(case,rows,log):
    # Assert saved world state independently of story text or a particular
    # battle's random drops. A successful screenshot alone proves neither.
    q=[line.split() for line in re.findall(r"\[LION-Q\] (.*)",log)]
    assert len(q)==len(rows) and all(r[2]=="-P103-P104" for r in rows),(case,q,rows)
    act=re.findall(r"\[LION-ACTION\] (\w+)",log)
    flags=[1262,1263,1264,1265,1865,1266,1267,*range(2538,2547)]
    on=lambda r,key:r[0][flags.index(key)]=="1"
    start,end=q[0],q[-1]
    assert all(not on(start,t) or on(end,t) for t in flags),(case,q)
    changes={
        "second":[1266],"drill":[1865],"block":[1263],"road":[1262],"list":[1265],
        "paper":[2539],"tree":[2542],"salute":[2545],"dusk":[2545],
        "seller":[2538],"guard":[2541],"broom":[2544],"deliver":[2540],
        "child":[2543],"keeper":[2546],"later":[2546],"wage":[1267],"coins":[1264],
    }
    assert [t for t in flags if on(start,t)!=on(end,t)]==changes.get(case,[]),(case,q)
    marks=dict(circuit="light0",crossing="light2 light1",fire="read ambush",paper="once twice copy",wolves="wolves chase",tree="sword",
               wait="file",salute="dismiss",dusk="file dismiss",drill="bands",second="second",
               block="block",seller="press",deliver="duck",child="returnSword",keeper="broom",
               meeting="light2 light1",visit="light0",road="east",list="list",guard="helmet",
               broom="pack",later="broom",letter="letter",decline="press")
    assert act==marks.get(case,"").split(),(case,act)
    fights={"drill","second","block","fire","wolves","wait","dusk"}
    assert log.count("BOT battle shot 1 ")==int(case in fights),case
    if case in fights:
        assert int(end[2])>int(start[2])
    else:
        expected=dict(deliver=300,child=500,keeper=800,later=800,wage=700,coins=400).get(case,0)
        assert int(end[2])-int(start[2])==expected,(case,q)
        assert log.count("Got Healing Herb x2.")==int(bool(expected)),case
    if case in ("paper","tree","salute","visit","meeting","second","finished"):
        assert "LOADSAVE done on " in log and rows[0][1]==rows[-1][1]
    if case=="second":
        assert [r[0] for r in rows]==["M250","M241","M250","M250"],rows
        assert all(r[4:]==["105","M250","21.5","10.0"] and on(r,1865) for r in q[:3])
        assert "Two bands of deserters" not in log
    if case=="finished": assert min(float(r[5]) for r in rows)>19 and on(start,1266)
    progress=dict(fire=2,paper=2,wolves=3,tree=3,wait=4,dusk=4,salute=4)
    if case in progress:
        i=progress[case]
        assert rows[0][1][i]==str(int(case in ("paper","tree","salute"))) and rows[-1][1][i]=="1"
    targets=dict(fire="306 M250 27.0 12.0",paper="306 M241 29.0 16.0",
                 wolves="307 M250 60.0 12.5",tree="307 M241 38.0 14.0",
                 wait="308 M251 34.0 13.0",salute="308 M241 47.0 14.0",dusk="308 M241 47.0 14.0",
                 drill="105 M250 21.5 10.0",second="105 M241 22.0 9.5",block="104 M241 22.0 9.5",
                 seller="306 M250 27.0 10.0",guard="105 M250 17.0 10.0",broom="308 M251 34.0 13.0",
                 road="104 M250 16.0 10.0",list="105 M250 17.0 10.0")
    if case in targets: assert " ".join(end[4:])==targets[case],(case,q)
    if case in ("keeper","child","deliver","later"): assert end[4]=="0"
    if case in ("wait","keeper","midnight"):
        hour=42. if case=="midnight" else 18.
        assert hour<=float(end[3])<hour+.25 and log.count("Wait until dusk.")==1,(case,q)
    else: assert 0.<=float(end[3])-float(start[3])<.31,(case,q)
    if case=="dusk": assert "Wait until dusk." not in log
    if case=="noon": assert "Come back later." in log
    if case=="later": assert "Another time." in log
    incense=dict(keeper=[0,1],legacy=[0,0],later=[0,0],midnight=[0,1],
                 meeting=[1,5,7],visit=[7,7,8,9,9])
    if case in incense:
        assert [int(r[1]) for r in q]==incense[case],(case,q)
        assert log.count("Three households in Hiruto")==int(case=="visit")
        assert "The town shrine" not in log and all(row[0]=="M241" for row in rows)
    if case=="visit":
        assert "already paid its respects" in log and "Quiet as a swept floor" in log
    if case=="circuit":
        assert [int(r[1]) for r in q]==[1,2] and rows[-1][0]=="M241",q
    if case=="crossing":
        assert [int(r[1]) for r in q]==[2,2,2,6,8],q
        assert [r[0] for r in rows]==["M241","M250","M241","M241","M241"],rows
        assert "All three households have lit" in log and "The town shrine" not in log
        assert all(on(r,2546) and int(r[2])==100 for r in q)
    if case=="letter": assert "Champion" in log and end[4]=="108"
    if case=="wage": assert "First in, last out." in log and log.count("Got 700 zeni.")==1
    if case=="coins": assert log.count("Got 400 zeni.")==1

def verify(case,rows,log):
    if case in CASES[8:]: return verify_jobs(case,rows,log)
    expected="-P104-P131" if case=="phoenix" else "-P103-P104" if case in ("fetch","return","down") else "-P103"
    assert all(row[2]==expected for row in rows),(case,rows)
    start=rows[0]
    end=rows[-1]
    took=case in ("fetch","full","partial","return","phoenix")
    flags="110000" if took else dict(down="100000",past="010000",leave="000000")[case]
    assert end[0]=="M250" and end[1]==flags,(case,rows)
    assert sum(map(int,end[3:5]))==sum(map(int,start[3:5]))+2*int(took),(case,rows)
    if case=="past": assert "Only reeds now" in log and "Climb down." not in log
    if case=="leave": assert "CHOICE 1: Leave it." in log and "[LION-ACTION]" not in log
    if case in ("down","fetch","return","full","partial","phoenix"):
        low=next(r for r in rows if r[1].startswith("10") and r[0]=="M250")
        assert 1.75<float(low[6])<2.1 and 5.2<float(low[7])<6.4,(case,low)
    if case in ("fetch","return"):
        assert "LOADSAVE done on " in log and start[1]=="100000"
    if case=="return":
        assert [r[0] for r in rows[:3]]==["M250","M251","M250"] and all(r[1]=="100000" for r in rows[:3])
    if took:
        assert "[LION-ACTION] reach" in log and "[LION-ACTION] climb" in log
        assert log.count("Got Rice Ball x2.")==1
        assert ("Akodo tacticians do not fall" in log)==(case!="phoenix")
        assert float(rows[-2][6])>2.28 and float(rows[-2][7])>6.8,(case,rows)
        excess=dict(full=2,partial=1).get(case,0)
        assert int(end[4])==excess and ("extra rice went into storage" in log)==bool(excess)
        if excess: assert int(end[3])==99

class LionRoad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_generated(self):
        import gen_maps,stage_quests
        maps={mid:deepcopy(self.maps[mid]) for mid in story.EDITED}
        gv=deepcopy(self.gv)
        for mid,ids in story.EDITED.items():
            _,built=gen_maps.make(mid)
            stage_quests.retain_coast(mid,built.ev,maps[mid])
            for n in ids+story.NEIGHBORS.get(mid,()):
                self.assertEqual(built.ev[f"#{n}#"],maps[mid]["event"][f"#{n}#"])
        for _ in range(2): story.apply(maps,gv)
        self.assertEqual(gv,self.gv)
        self.assertEqual(maps,{mid:self.maps[mid]for mid in story.EDITED})
        with self.assertRaises(ValueError): story.apply(maps,{"G1810":{"name":"occupied"}})
        with self.assertRaises(ValueError): story.retain("M250",{"#100#":{}},maps["M250"])

    def test_existing_road_neighbors_are_not_overwritten(self):
        for mid,ids in story.NEIGHBORS.items():
            installed=self.maps[mid]
            for n in ids:
                key=f"#{n}#"
                with self.subTest(mid=mid,event=key):
                    fresh={key:{"name":"unrelated"}}
                    with self.assertRaisesRegex(ValueError,"Occupied"):
                        story.retain(mid,fresh,installed)
                    self.assertEqual(fresh,{key:{"name":"unrelated"}})
                    altered=deepcopy(installed)
                    event=altered["event"][key]
                    if n==143: event["dest"]["mapid"]="M241"
                    elif mid=="M241": event["pos"][0]+=2
                    else: event["reqs0"][0]["lvar"]="G2546"
                    with self.assertRaisesRegex(ValueError,"road neighbor"):
                        story.retain(mid,{},altered)

    def test_people_rebuild_keeps_phoenix_hunts(self):
        import people_quests
        maps=deepcopy(self.maps)
        for _ in range(2):
            people_quests.apply(maps)
            for mid in story.EDITED: self.assertEqual(maps[mid],self.maps[mid])

    def test_fights_and_recovery(self):
        def walk(cmds):
            for i,c in enumerate(cmds):
                if c["cmd"]=="cmd_battle1":
                    yield c,cmds[i+1]
                for branch in c.get("cmdblocks",[]): yield from walk(branch)
        for mid,n,gid,earned,check in [
            ("M250",86,1,"G1263",None),("M250",87,1,"G1865",107),
            ("M250",107,1,"G1266",None),("M250",90,8,"G1811",110),
            ("M250",91,9,"G1812",113),("M251",80,11,"G1813",84)]:
            es=self.maps[mid]["event"]
            first=es[f"#{n}#"]
            p=first["page"][-1]
            self.assertEqual(p["trigger"],2 if n==80 else 5)
            (battle,checkwin),=list(walk(p["cmdblock"]))
            self.assertEqual((battle["mapid"],battle["gid"],battle["losefunc"]),("M250",gid,0))
            self.assertEqual(checkwin["reqs"],[story.flag("RESULT",1)])
            self.assertIn(story.setv(earned),checkwin["cmdblocks"][0])
            self.assertFalse(any(checkwin["cmdblocks"][1:]))
            if check:
                self.assertIn(story.flag(earned,False),(first.get("reqs0") or [])+(p["reqs"] or []))
                nxt=es[f"#{check}#"]["page"][0]
                self.assertIn(story.flag(earned),nxt["reqs"])
                if check!=107:
                    self.assertEqual(nxt["trigger"],2)
                    done={110:"G2539",113:"G2542",84:"G2545"}[check]
                    self.assertIn(story.flag(done,False),nxt["reqs"])
                    self.assertEqual(nxt["cmdblock"][-1],story.setv(done))

    def test_payments_and_incense(self):
        es=self.maps["M241"]["event"]
        for n,i,cost,gate in [(97,3,400,"G1264"),(97,7,700,"G1267"),
                             (140,3,300,"G2540"),(141,3,500,"G2543"),(142,3,800,"G2546")]:
            p=es[f"#{n}#"]["page"][i]
            self.assertIn(story.flag(gate,False),p["reqs"])
            cs=p["cmdblock"]
            self.assertEqual(cs.count(story.setv(gate)),1)
            self.assertEqual([(c["itemid"],c["num"]) for c in cs if c["cmd"]=="cmd_itemop"],
                             [("N000",cost),("I001",2)])
            if n>=140:
                self.assertIn(f"peopleExp( {12+3*(n-140)});",str(cs))
                self.assertEqual(cs[10]["reqs"],[story.flag("G1244",n+166)])
            if n==142: self.assertEqual(cs[-1]["cmd"],"cmd_choices")
        later=es["#142#"]["page"][4:]
        self.assertNotIn("peopleExp",str(later))
        self.assertNotIn("cmd_itemop",str(later))
        self.assertEqual(later[-1]["reqs"],[story.flag("G2546"),story.flag("G1814",8)])
        self.assertEqual(later[-1]["cmdblock"][-1],story.setv("G1814",9))
        self.assertEqual(self.gv["G1814"]["type"],2)
        for j,x in enumerate((47,62,79)):
            seat=es[f"#{144+j}#"]
            self.assertIn(story.flag("G2546"),seat["reqs0"])
            self.assertEqual(seat["pos"],[x,4,22,2])
            self.assertIn(f'&{1<<j})==0',str(seat))
            self.assertNotIn("cmd_itemop",str(seat))

    def test_ledge(self):
        e=self.maps["M250"]["event"]
        top=e["#6#"]["page"]
        self.assertEqual(top[0]["cmdblock"][1]["cmdblocks"][1],[])
        self.assertEqual(top[1]["reqs"],[story.flag("G477")])
        self.assertNotIn("I100",str(top))
        parcel=e["#100#"]["page"][0]
        self.assertEqual(parcel["reqs"],[story.flag("G1810"),story.flag("G477",False)])
        self.assertEqual(parcel["reqs"],top[2]["reqs"])
        rows=parcel["cmdblock"]
        self.assertEqual([(r.get("itemid"),r.get("num")) for r in rows if r["cmd"]=="cmd_itemop"],[("I100",2)])
        self.assertEqual(rows.count(story.setv("G477")),1)
        self.assertIn('dataid=="P103"',rows[4]["code"])
        self.assertEqual(rows[5]["cmdblocks"][1],[])
        self.assertIn("Akodo tacticians",rows[5]["cmdblocks"][0][0]["text"])
        self.assertIn("roomForRice",rows[6]["code"])
        self.assertNotIn("G1227",str(rows))
        self.assertNotIn("G1244",str(rows))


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
