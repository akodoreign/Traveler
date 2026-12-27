"""Grand Sumai checkpoints and binary saves. --engine all in this order.

bard matsu wall win claim watch revisit old follower repeat
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import jade_tanto as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def read_result(case):
    log=(OUT/("jade_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[JADE\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",len(rows),*rows[-1])
    return rows,log


def run(case, steps, x=52, z=31, start="M511", flags="G489,G1875,G1876,G1877,G1878,G1879,G1880,G1881,G1882,G1883,G492=2,G1227=358", save=None,
        extra=(), choice="0,1", party="", hour=15, lead="P103", lv="30"):
    import playbot
    name = "jade_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("tanto_" + uuid.uuid4().hex + ".bin")
    args = ["jadetrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"jadesave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=745)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[JADE-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M511", choice="1", extras=()):

    import playbot
    payload = (OUT / ("jade_" + seed) / "state.bin").read_bytes()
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



TAKE=["goto 49.9 42.65 12900","face 48 44","wait 345","hold z 105","untilmap M511 25600","wait 1160"]
NOTE=["goto 49.6 51.8 11900","face 50 54","wait 345","hold z 105","until G491 26000","untilmap M511 25200","wait 1730"]
BRACKET=["wait 2200",CHECK,"talkto 52 34","until G1788 682000","untilmap M511 18000","wait 1510",CHECK]
RESULTS=("bard","matsu","wall","win")
STAIRS=["goto 56 33 12000","goto 91 33 13900","goto 91 58 12300",
        "untilmap M512 23900","wait 1650",CHECK,"goto 18 24 7500","goto 28 24 7900"]
DOWN=["goto 14 24 9000","goto 13 10 9200","untilmap M511 23500","wait 1640",CHECK,
      "goto 91 33 11200","goto 56 33 12400","goto 55 44 8000"]
GALLERY=["goto 56 33 11400","goto 58.5 54.3 12900","goto 70 60.8 16700","goto 70 63 4900",
         "face 70 65","wait 345","hold z 105","untilmap M499 21100","wait 1800",CHECK,
         "goto 36 16 9000","goto 32 13.5 7400","face 32 11","wait 335","hold z 105",
         "untilmap M511 21900","wait 1710",CHECK]
HOSTESS=["goto 54.5 35.5 15500","face 52 34","wait 335","hold z 105",
         "wait 2300",CHECK]


def engine(case):
    if case in RESULTS:
        # Keep a binary save at the first loss to exercise both detours.
        steps=BRACKET if case=="bard" else [*BRACKET,*TAKE,CHECK,*NOTE,CHECK]
        return run(case,steps,save="result" if case=="bard" else None,
                   choice="0,0" if case=="matsu" else "0,1",extra=["mini win"])
    if case=="claim":
        return reload_game("bard",case,[*HOSTESS,*GALLERY,"goto 58 47 11600",*TAKE,CHECK],save="receipt")
    if case=="watch":
        return reload_game("claim",case,[*HOSTESS,*STAIRS,"wait 1910",CHECK,*DOWN,*NOTE,CHECK],
                           save="finished")
    if case=="revisit":
        return reload_game("watch",case,[*HOSTESS,*STAIRS,"until G493 18700","wait 2370",CHECK])
    if case=="old":
        return run(case,["wait 1970",CHECK,*HOSTESS,*GALLERY],x=55,z=42,
                   flags="G489,G491,G492=3,G494=1,G1227=359",extra=["equip P103+0+W137"])
    if case=="repeat":
        # Try to skip the tournament, look for a second weapon, then
        # revisit both locations after the ceremony has finished.
        tap=["goto 49.6 51.8 11900","face 50 54","wait 345","hold z 105","wait 2100"]
        return run(case,["wait 2010",CHECK,*tap,CHECK,*TAKE,CHECK,*TAKE,CHECK,
                         *NOTE,CHECK,*tap,CHECK,*TAKE,CHECK],x=55,z=42,
                   flags="G489,G492=1,G1875,G1883,G1788=2,G1227=374",choice="1")
    if case=="follower":
        return run(case,["wait 2010",CHECK,*TAKE,CHECK,*NOTE,CHECK],x=54,z=35,
                   flags="G489,G492=1,G1875,G1883,G1788=2,G1227=374,G293=7,G294=2",
                   lead="P132",party="P103",choice="1",extra=["equip P103+0+W100"])
    raise ValueError(case)


def verify(case,rows,log):
    hall=[r for r in rows if r[0]=="M511"]
    cast=[t.split() for t in re.findall(r"\[JADE-CAST\] (.*)",log)]
    assert len(cast)==len(hall),(case,cast,hall)
    for row,visible in zip(hall,cast):
        n=int(row[1])
        expected=[str(int(0<n<5)),str(int(n==5))]
        assert visible[:2]==expected,(case,row,visible)
        for live,on,(x,z) in zip(visible[2:],expected,((24.,22.),(25.,27.))):
            # Distant actors despawn while the player is by the gallery or stairs.
            if on=="0" or (float(row[10])-x)**2+(float(row[11])-z)**2<6**2:
                assert live==on,(case,row,visible)
    if case not in RESULTS:
        if case not in ("old","follower","repeat"):
            # A slow load can report the outgoing staging room before
            # LOADSHOT captures the destination after its scene is ready.
            assert "LOADSAVE done on " in log and "LOADSHOT at M511" in log and rows[0][0]=="M511"
        assert "mini-game sumai_" not in log and "The Grand Sumai is about to begin." not in log
        assert log.count("Got the Jade Tanto.")==int(case in ("claim","follower","repeat")),case
        assert log.count("The karo writes something down.")==int(case in ("watch","follower","repeat")),case
        teams=re.findall(r"\[JADE-TEAM\] (.*)",log)
        assert len(teams)==len(rows) and len(set(teams))==1,teams
        before=["1","0","0","0","374","0"]
        got=["5","0","0","0","375","1","M511","25.0","27.0"]
        done=["0","0","1","0","359","1","M512","14.0","12.0"]
        if case=="claim":
            assert "For spirit, Shizue-san. You earned it." in log
            assert all(r[1:7]==before for r in rows[:-1]),rows
            assert rows[2][0]=="M499" and rows[2][7:10]==["M499","16.0","5.5"],rows
            assert rows[-1][1:10]==got,rows
        if case=="watch":
            assert [r[0] for r in rows]==["M511","M511","M512","M512","M511","M511"],rows
            assert all(r[1:10]==got for r in rows[:-1]),rows
            assert rows[-1][1:10]==done,rows
        if case=="revisit":
            assert all(r[1:10]==done for r in rows[:-1]),rows
            assert rows[-1][:7]==["M512","0","0","1","1","51","1"],rows
        if case=="repeat":
            assert len(rows)==7 and rows[0][1:7]==rows[1][1:7]==["2","0","0","0","374","0"],rows
            assert all(r[1:10]==got for r in rows[2:4]),rows
            assert all(r[1:10]==done for r in rows[4:]),rows
        if case=="old":
            assert "W137" in teams[0] and rows[2][0]=="M499",teams
            assert all(r[1:7]==rows[0][1:7] for r in rows),rows
            assert rows[0][1:6]==["0","1","1","0","359"],rows
        if case=="follower":
            assert teams[0].startswith("-P132-P103") and "W100" in teams[0],teams
            assert rows[1][1:10]==got and rows[2][1:10]==done,rows
    if case in ("matsu","wall","win","follower","claim","watch","repeat"):
        beats=re.findall(r"\[JADE-BEAT\] (\w+)",log)
        assert beats==([] if case=="watch" else ["offer","take","hold"])+(
                       [] if case=="claim" else ["quiet","brush","record"]),(case,beats)
    if case in RESULTS:
        score="1" if case=="win" else "0"
        n=RESULTS.index(case)+1
        assert rows[0][1:7]==["0","0","0","0","358","0"],rows
        assert rows[1][1:10]==[str(n),score,"0","0","374","0","M511","24.0","22.0"],rows
        for i,game in enumerate(RESULTS[:3],1):
            if i>n: assert f"sumai_{game} open" not in log
            else: assert f"mini-game sumai_{game} result {2 if i==n else 1}" in log
        if case=="bard": return
        assert rows[2][1:10]==["5",score,"0","0","375","1","M511","25.0","27.0"],rows
        assert rows[3][1:10]==["0",score,"1","0","359","1","M512","14.0","12.0"],rows
        assert log.count("Got the Jade Tanto.")==1
        assert log.count("The karo writes something down.")==1
        assert ("skip menu_save" in log)==(case=="matsu")
        assert ("You moved me. Nobody moves me." if score=="1" else "For spirit, Shizue-san. You earned it.") in log


class Prize(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import test_gallery
        maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={mid:maps[mid] for mid in ("M499","M511","M512")}
        cls.gvars=json.loads((PROJECT/"data/gvar.json").read_bytes())
        cls.hall=maps["M511"]["event"]
        cls.host=cls.hall["#11#"]["page"]
        cls.take=cls.hall["#102#"]["page"][0]["cmdblock"]
        cls.watch=cls.hall["#103#"]["page"][0]["cmdblock"]
        cls.bracket=cls.host[1]["cmdblock"][0]["cmdblocks"][0][1]["cmdblocks"][0]
        cls.commands=staticmethod(test_gallery.commands)

    def test_registry_and_rebuild(self):
        import gen_maps,stage_quests
        self.assertEqual(stage_quests.STEPS[124:126],story.OBJECTIVES)
        self.assertEqual(self.gvars["G1788"]["defval"],0)
        maps,gv=deepcopy(self.maps),deepcopy(self.gvars)
        story.apply(maps,gv)
        story.apply(maps,gv)
        self.assertEqual(maps,self.maps)
        self.assertEqual(gv,self.gvars)
        for n in story.CAST:
            maps["M511"]["event"][f"#{n}#"]["page"][0]["reqs"]=[story.flag("G1883")]
        story.apply(maps,gv)
        self.assertEqual(maps,self.maps)
        _,ev=gen_maps.make("M511")
        stage_quests.retain_coast("M511",ev.ev,maps["M511"])
        for n in (11,100,101,102,103):
            self.assertEqual(ev.ev[f"#{n}#"],self.hall[f"#{n}#"])
        for n in story.CAST:
            with self.assertRaises(ValueError):
                story.retain({f"#{n}#":{}},self.maps["M511"])
            copy=deepcopy(maps)
            del copy["M511"]["event"][f"#{n}#"]
            with self.assertRaises(ValueError): story.apply(copy,gv)
        with self.assertRaises(ValueError): story.apply(maps,{"G1788":{"name":"other"}})

    def test_marker_handoff(self):
        data=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf-8")
        for n in range(1877,1884):
            self.assertIn(f'["G{n}", "==", false]',data)
        for spot,req in (("26.0, 17.0",'["G1788", "==", 0]'),
                         ("24.0, 22.0",'["G1788", ">", 0], ["G1788", "<", 5]'),
                         ("25.0, 27.0",'["G1788", "==", 5]')):
            self.assertIn(f'["M511", {spot}, [["G491", "==", false], ["G489", "==", true], {req}]]',data)
        for n in (102,103):
            a=self.hall[f"#{n}#"]
            self.assertEqual(a["page"][0]["reqs"],[story.flag("G1883"),*a["reqs0"]])

    def test_four_endings(self):
        self.assertEqual(self.host[1]["reqs"],[story.flag("G489"),story.flag("G491",False),story.flag("G1788",0)])
        self.assertEqual(self.host[-1]["reqs"],story.OPEN)
        self.assertEqual(self.bracket[-1],story.obj(374))
        self.assertNotIn("W137",str(self.bracket))
        self.assertNotIn("G491",str(self.bracket))
        for game in ("bard","matsu","wall"):
            self.assertEqual(str(self.bracket).count("sumai_"+game),1)
        first=self.bracket[6]["cmdblocks"]
        second=first[0][4]["cmdblocks"]
        last=second[0][5]["cmdblocks"]
        for n,b in enumerate([first[1],second[1],last[1]],1):
            self.assertEqual(b,[story.setv("G1788",n)])
        self.assertEqual(last[0],[story.setv("G494",1),story.setv("G1788",4)])
        self.assertEqual(str(self.bracket).count("G494"),1)
        for n in (58,59,60):
            self.assertIn(f"'gid': {n}",str(self.bracket))
        for n in (12,13,99):
            self.assertNotIn("G1788",str(self.hall[f"#{n}#"]))

    def test_presentations(self):
        self.assertEqual(self.hall["#102#"]["reqs0"],story.PRIZE)
        self.assertEqual(self.hall["#102#"]["mdlid"],"EP570")
        self.assertEqual(self.hall["#102#"]["pos"],[48,10,44,2])
        self.assertEqual(self.take[:2],story.beat("present",840))
        for i,c in enumerate(self.take[2:6],1):
            self.assertEqual(c["reqs"],[story.flag("G1788",i)])
            words=c["cmdblocks"][0]
            self.assertEqual(words[1]["name"],"Kaiu Yutaka")
            self.assertEqual(words[1]["text"],"You moved me. Nobody moves me." if i==4 else
                             "For spirit, Shizue-san. You earned it.")
            self.assertEqual(words[1]["emo"],"surprised" if i==4 else "happy")
            self.assertEqual("for spirit" in words[0]["text"],i!=4)
        self.assertEqual(self.take[6:8],story.beat("receive",1920))
        awards=[q for q in self.commands(self.hall) if q.get("itemid")=="W137"]
        self.assertEqual(awards,[dict(cmd="cmd_itemop",LV=1,itemid="W137",num=1,op=0)])
        self.assertEqual(self.take[-4:-1],[awards[0],story.setv("G1788",5),story.obj(375)])
        self.assertEqual(self.take[-1]["text"],"Got the Jade Tanto.")
        self.assertEqual([q for q in self.commands(self.hall) if q.get("lvar")=="G494"],
                         [story.setv("G494",1)])

    def test_whisper_and_rest(self):
        self.assertEqual(self.hall["#103#"]["reqs0"],story.DAIS)
        self.assertEqual(self.hall["#103#"]["mdlid"],"EP578")
        self.assertEqual(self.hall["#103#"]["pos"],[50,11,54,2])
        self.assertIn("The karo writes something down.",self.watch[2]["text"])
        self.assertEqual(self.watch[:2],story.beat("listen",2250))
        self.assertEqual(self.watch[3:5],story.beat("write",3070))
        self.assertEqual(self.watch[-4:-1],
                         [story.setv("G1788",0),story.setv("G491"),story.obj(359)])
        save=self.watch[-1]
        self.assertEqual((save["text0"],save["text1"]),("Rest and save.","Not yet."))
        yes,no=save["cmdblocks"]
        self.assertEqual(no,[])
        self.assertEqual([c["pid"] for c in yes if c["cmd"]=="cmd_hpmp"],["HP","MP"])
        self.assertEqual(yes[-1]["key"],"menu_save")
        theft=self.maps["M512"]["event"]["#11#"]["page"][0]["cmdblock"][0]
        self.assertEqual(theft["reqs"],[story.flag("G493",False),story.flag("G491")])


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1] in ("--engine","--check"):
        for name in CASES if sys.argv[2:]==["all"] else sys.argv[2:]:
            (engine if sys.argv[1]=="--engine" else read_result)(name)
    else:
        unittest.main()
