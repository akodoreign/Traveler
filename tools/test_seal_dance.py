"""Shizue dances, attends court and lays out the clues. --engine all in order.

invite dance morning night atsuko benjiro decline yard return late miss old dawn stacks cell
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import seal_dance as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def read_result(case):
    log=(OUT/("seal_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[SEAL\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE="G489,G491,G493,G495,G497,G498,G499,G500,G502,G501,G511,G513"
def run(case, steps, x=52, z=31, start="M511", flags=BASE, save=None,
        extra=(), choice="0,1", party="", hour=15, lead="P103", lv="30"):
    import playbot
    name = "seal_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("seal_" + uuid.uuid4().hex + ".bin")
    args = ["sealtrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"sealsave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=355)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[SEAL-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M511", choice="1", extras=()):

    import playbot
    payload = (OUT / ("seal_" + seed) / "state.bin").read_bytes()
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




def action(x,z,ms):
    return [f"face {x} {z}","wait 350","hold z 116",f"wait {ms}",CHECK]


START=["wait 2250",CHECK]
HOST=["talkto 52 34","wait 5200",CHECK]
DAY=["goto 54 34 8200",*action(52,34,4420)]
HEARING=["goto 53 23 11200",*action(52,21,8420)]
STAIRS=["goto 56 33 12000","goto 91 33 13900","goto 91 58 12300",
        "untilmap M512 23900","wait 1850",CHECK,"goto 13 33 11500","goto 73 33 24500","goto 73 43 10000","wait 320","shot @name_desk"]
CASE=action(73,45,5210)
FINISH=action(73,45,7350)


def pair(who):
    z=39+3*who
    return ["goto 49 38 9500",f"goto 46 {z} 8350","wait 370","shot @name_queue",*action(44,z,11100)]


COUPLE=["goto 52 43 7800",*action(54,43,9730)]


def engine(case):
    if case=="atsuko":
        return run(case,[*START,*HOST,*pair(2),*COUPLE],hour=23.1,choice="0,1",lead="P132",party="P103")
    if case=="benjiro":
        return run(case,[*START,*HOST,*pair(3),*COUPLE],hour=17.2,choice="0,0,2",
                   flags=BASE+",G293=7,G294=2",party="P132")
    if case=="yard":
        # The party can leave for the keep approach before the appointment.
        return reload_game("dance",case,[*DAY,"goto 55 24 9000","goto 52 7 14500",
                      "untilmap M563 22000","wait 1960",CHECK,"goto 74 39 8900",
                      "untilmap M511 26100","wait 1700",CHECK,"goto 54 30 13100",*DAY],choice="1,0",save="yard")
    if case=="return":
        # Back down the stairs and up with the case open, then repeat one
        # set, leave the case, place the rest and choose Rest and save.
        return reload_game("morning",case,["goto 70 43 8100","goto 72 33 11000","goto 13 33 24500",
                    "goto 13 10 12500","untilmap M511 26300","wait 1650",CHECK,"goto 91 40 9750",
                    *STAIRS[2:],*CASE,*CASE,*CASE,*CASE,*FINISH],
                    mid="M512",choice="0,3,1,2,0",save="return")
    if case=="decline":
        return run(case,[*START,*action(52,34,2520),*action(52,34,3310)],52,32,
                   choice="1,0,1",hour=10)
    if case=="late":
        # Come back on a much later morning. Advancing from 11 to 8 would
        # incorrectly make an extra day pass during the old narration.
        return run(case,[*START,*DAY,*HEARING],54,35,
                   flags=BASE+",G1789=3,G1790=3,G1791=32,G1227=378,G293=7,G294=2",
                   hour=82.5,lead="P132",party="P103")
    if case=="miss":
        return run(case,[*START,*action(52,21,2400),*action(52,21,9470)],53,23,
                   flags=BASE+",G1789=4,G1790=2,G1791=32,G1227=379",hour=39.5,choice="1,0")
    if case=="old":
        return run(case,[*START,*action(52,34,3230)],52,32,flags=BASE+",G503,G504,G1227=50")
    if case=="dawn":
        return run(case,[*START,*CASE,*CASE,*CASE,*CASE,*FINISH],
                   start="M512",x=73,z=43,flags=BASE+",G1789=5,G1790=1,G1791=32,G1227=380",
                   hour=51,choice="3,1,0,2,0")
    if case=="stacks":
        return run(case,[*START,"warp M557 56 15","wait 2530",CHECK],
                   start="M513",x=28,z=44,flags=BASE+",G1789=4,G1791=32,G1227=379",hour=32)
    if case=="cell":
        return reload_game("night",case,["warp M513 28 44","wait 2360",CHECK,
                 "warp M557 56 15","wait 2510",CHECK,*action(56,17,5530),"vars G505 G506"],
                 mid="M512",choice="1,1")
    if case=="morning":
        return reload_game("dance",case,[*DAY,*HEARING,*STAIRS,*CASE],save="morning",choice="0,0,0")
    if case=="night":
        return reload_game("morning",case,[*CASE,*CASE,"wait 453","shot @name_table",*FINISH],
                         mid="M512",choice="2,1,1",save="night")
    if case=="invite":
        return run(case,[*START,*HOST],save="invite",choice="0,0,0",hour=15)
    if case=="dance":
        return reload_game("invite",case,[*pair(1),*COUPLE],save="dance")
    raise ValueError(case)


def verify(case,rows,log):
    def tags(pattern):
        return [line.split() for line in re.findall(r"\[SEAL-"+pattern+r"\] (.*)",log)]
    phases={
        "invite":"01","dance":"123","atsuko":"0123","benjiro":"0123",
        "morning":"34556","night":"6660","return":"66666660","yard":"33334",
        "decline":"000","late":"345","miss":"445","old":"00",
        "dawn":"566660","stacks":"44","cell":"0000"
    }
    assert "".join(r[1] for r in rows)==phases[case],(case,rows)
    teams=tags("TEAM")
    assert len(teams)==len(rows) and len(set(map(tuple,teams)))==1,(case,teams)
    if case=="atsuko": assert teams[0][0]=="-P132-P103",teams
    if case=="benjiro": assert teams[0][0]=="-P103-P132" and rows[-1][15]=="7",teams
    if case in ("dance","morning","night","yard","return","cell"):
        assert "LOADSAVE done on " in log and "LOADSHOT at " in log
    if case in ("invite","dance","morning","night","yard","return"):
        assert "[SEAL-SAVE]" in log
    direction={0:["M511","26.0","17.0"],2:["M511","27.0","21.5"],4:["M511","26.0","10.5"],
               5:["M512","36.5","22.5"]}
    for r in rows:
        n=int(r[1])
        if r[3]=="1":
            assert r[4]=="1" and n==0
            assert r[5:9] in (["50","M557","28.0","8.5"],["52","M558","28.0","9.0"]),r
        else:
            assert r[4]=="0",r
            if n: assert int(r[5])==375+n+int(n==6 and r[14]=="7"),r
            goal=direction.get(n,direction[5 if n==6 else 0])
            if n==1: goal=["M511","22.0",str(19.5+1.5*int(r[2]))]
            assert r[6:9]==goal,r
    hall=[r for r in rows if r[0]=="M511"]
    assert len(hall)==len(tags("CAST"))
    for r,cast in zip(hall,tags("CAST")):
        assert cast[:2]==(["0","0"] if r[1] in ("3","4") else ["0","1"]),r
        assert cast[2:7]==[str(int(r[1] in ("1","2")))]*5,(r,cast)
        assert cast[7:]==[str(int(r[1]=="4"))]*3,(r,cast)
    upstairs=[r for r in rows if r[0]=="M512"]
    assert len(upstairs)==len(tags("SET"))
    for r,visible in zip(upstairs,tags("SET")):
        mask=int(r[14]) if r[1]=="6" else 0
        assert visible==[str(int(r[1] in ("5","6")))]+[str((mask>>i)&1) for i in range(3)],(r,visible)
    real=case in ("invite","dance","atsuko","benjiro","morning","night","return","yard","cell")
    for r in rows:
        assert r[13]==str(int(real and (int(r[1])>=2 or r[3]=="1"))),(case,r)
    beats=[a[0] for a in tags("BEAT")]
    danced=case in ("dance","atsuko","benjiro")
    assert log.count("Got the Jade-inlaid War Fans.")==int(danced)
    if danced:
        assert beats==["sweep","turn","bow","couple","pass"],beats
        separation=tags("SPACE")
        expected={"dance":7,"atsuko":8,"benjiro":9}[case]
        assert [s[0] for s in separation]==["turn","pass"]
        for _,count,gap in separation: assert int(count)==expected and float(gap)>.69,separation
        assert int(rows[-1][2])=={"dance":1,"atsuko":2,"benjiro":3}[case]
        assert rows[-1][12]=="32" and "Ikoma Hidemasa" in log
        for k,text in {"dance":"I dance like a wall.","atsuko":"Let them.","benjiro":"He dances surprisingly well."}.items():
            assert (text in log)==(k==case)
    def hour(i,h):
        assert h<=float(rows[i][11])<h+.55,(case,i,h,rows)
    if case=="invite": hour(0,15); hour(1,18)
    if case=="atsuko": hour(1,23.1); hour(-1,23.1)
    if case=="benjiro": hour(0,17.2); hour(1,18)
    if case=="decline":
        hour(-1,10)
        assert "Not yet." in log and "Come back later." in log
    if case=="old": assert "The wedding is in a week." in log
    if case=="yard":
        hour(1,18); hour(-1,32)
        assert [r[0] for r in rows[1:4]]==["M511","M563","M511"]
    if case in ("morning","late","miss"):
        assert beats[:3]==["stride","hearing","escort"],beats
        assert "A mon is a family crest." in log and "Akodo Shizue. You have a week." in log
    if case=="late":
        hour(0,82.5)
        hour(-1,82.5)
        assert teams[0][0]=="-P132-P103" and rows[-1][15]=="7" and "[SEAL-LION] 1 23.17 14.27" in log
    if case=="miss": hour(1,39.5); hour(-1,56)
    if case=="morning":
        hour(1,32); hour(3,32); hour(-1,43)
        assert beats[-1]=="gifts" and rows[-1][14]=="1"
    if case in ("night","dawn","return"):
        assert beats[-1]=="complete"
        assert "Someone is taking his life apart" in log
        assert ("skip menu_save" in log)==(case!="night")
        assert "".join(r[14] for r in rows)=={"return":"11111377","night":"1577","dawn":"002377"}[case],rows
        if case=="return": assert rows[1][0]=="M511" and rows[2][0]=="M512"
        if case=="dawn": hour(-2,51)
        else: hour(-2,43)
    if case in ("stacks","cell"):
        assert tags("STACKS")==[["0"]]
        assert tags("CELL")==([["0","0","0"]] if case=="stacks" else [["1","0","0"],["1","1","1"]])
        if case=="cell": assert rows[-1][5]=="52"


class WinterSeal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import test_gallery
        all_maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={mid:all_maps[mid] for mid in ("M511","M512","M513")}
        cls.cells=all_maps["M557"]["event"]["#8#"]
        cls.hall=cls.maps["M511"]["event"]
        cls.host=cls.hall["#11#"]["page"]
        cls.table=cls.maps["M512"]["event"]["#102#"]["page"]
        cls.gvars=json.loads((PROJECT/"data/gvar.json").read_bytes())
        cls.commands=staticmethod(test_gallery.commands)

    def test_generation(self):
        import stage_quests,gen_maps
        self.assertEqual(stage_quests.STEPS[126:133],story.OBJECTIVES)
        maps,gvars=deepcopy(self.maps),deepcopy(self.gvars)
        story.apply(maps,gvars)
        story.apply(maps,gvars)
        self.assertEqual(self.maps,maps)
        self.assertEqual(self.gvars,gvars)
        for mid,ids in (("M511",[11,12,13,*story.HALL]),("M512",[102]),("M513",[11])):
            _,ev=gen_maps.make(mid)
            stage_quests.retain_coast(mid,ev.ev,maps[mid])
            for i in ids:
                k=f"#{i}#"
                self.assertEqual(maps[mid]["event"][k],ev.ev[k])
            for i in story.SLOTS.get(mid,{}):
                k=f"#{i}#"
                damaged=deepcopy(maps)
                del damaged[mid]["event"][k]
                with self.assertRaises(ValueError): story.apply(damaged,gvars)
                fresh=deepcopy(ev.ev)
                with self.assertRaises(ValueError): story.retain(mid,fresh,maps[mid])
        with self.assertRaises(ValueError): story.apply(maps,{"G1790":{"name":"reserved"}})

    def test_cast_and_markers(self):
        f=story.flag
        self.assertIn(f("G1789",0),self.host[5]["reqs"])
        self.assertIn(f("G503"),self.host[6]["reqs"])
        for n in (12,13):
            reqs=self.hall[f"#{n}#"]["reqs0"]
            for step in (3,4): self.assertIn(f("G1789",step,"!="),reqs)
        self.assertEqual(self.maps["M513"]["event"]["#11#"]["reqs0"],
                         [f("G504",False),f("G1789",4,"<"),f("G1798",0)])
        self.assertEqual(self.cells["reqs0"],[f("G504")])
        data=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf-8")
        for row in story.markers(): self.assertEqual(data.count(json.dumps(row)),1)
        for i,(mdl,x,z) in story.HALL.items():
            actor=self.hall[f"#{i}#"]
            self.assertEqual((actor["mdlid"],actor["pos"]),(mdl,[x,10,z,2]))
            self.assertIn(f("G503",False),actor["page"][0]["reqs"])
            if i>=110: self.assertEqual(actor["page"][0]["reqs"],story.AUDIENCE)

    def test_choices(self):
        import gen_maps
        self.assertNotIn("A131",str(self.host))
        greeting,invite,_=self.host[5]["cmdblock"]
        self.assertEqual([greeting["name"],invite["text0"],invite["text1"]],
                         ["Hostess","Begin.","Not yet."])
        self.assertEqual(invite["cmdblocks"][1],[])
        menu=invite["cmdblocks"][0][-1]["cmdblocks"][0][-1]
        lines=lambda x:[c for c in self.commands(x) if c["cmd"]=="cmd_showmsg"]
        for i,answer in enumerate(menu["cmdblocks"]):
            self.assertEqual(answer,[story.setv("G1790",i+1),story.setv("G1789",1),story.obj(376)])
            passive,chosen=self.hall[f"#{i+104}#"]["page"]
            self.assertEqual(passive["reqs"],story.DANCERS)
            self.assertEqual(passive["trigger"],0)
            self.assertEqual(chosen["reqs"],story.ACTIVE+[story.flag("G1789",1),story.flag("G1790",i+1)])
            cmds=chosen["cmdblock"][-1]["cmdblocks"][0]
            self.assertEqual([c["text"] for c in lines(cmds)][:2],
                             [c["text"] for c in lines(gen_maps.DANCE[1]["cmdblocks"][i])])
            self.assertEqual(cmds[-4:-1],[story.setv("G1789",2),gen_maps.DANCE[2],story.obj(377)])
            self.assertEqual(str(chosen).count("A131"),1)
        hear=self.hall["#112#"]["page"][0]["cmdblock"]
        self.assertTrue(lines(hear)[0]["rtKeepClock"])
        self.assertEqual(hear[-1]["cmdblocks"][0][-2:],[story.setv("G1789",5),story.obj(380)])
        self.assertNotIn("G504",str(hear))

    def test_clues(self):
        self.assertEqual([p["reqs"] for p in self.table],
            [story.ACTIVE+[story.flag("G1789",5)],story.ACTIVE+[story.flag("G1789",6)],
             story.ACTIVE+[story.flag("G1789",6),*story.ALL]])
        opened,repeat,reading=[p["cmdblock"][-1]["cmdblocks"][0] for p in self.table]
        self.assertTrue(opened[2]["rtKeepClock"])
        self.assertEqual(opened[-1],repeat[0])
        for i,key in enumerate(story.SETS):
            branch=repeat[0]["cmdblocks"][i]
            self.assertEqual(branch[2],story.setv(key))
            self.assertEqual(branch[-1],story.either(story.ALL,[story.obj(382)]))
        self.assertEqual(repeat[0]["cmdblocks"][3],[])
        self.assertEqual(reading[-6],story.setv("G504"))
        self.assertEqual(reading[-4],{**story.obj(50),"desc":"RT objective"})
        self.assertEqual(reading[-3:-1],[story.setv("G1789",0),story.setv("G503")])
        self.assertEqual(reading[-1]["text0"],"Rest and save.")
        self.assertEqual(reading[-1]["cmdblocks"][0][-1]["key"],"menu_save")
        self.assertEqual(reading[-1]["cmdblocks"][1],[])


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--check"]):
        for c in (CASES if sys.argv[2]=="all" else sys.argv[2:]):
            (engine if sys.argv[1]=="--engine" else read_result)(c)
    else: unittest.main()
