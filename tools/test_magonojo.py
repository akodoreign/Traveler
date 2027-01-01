"""Exercise Haruki's warehouse and shrine. Run --engine all in the order below.

scout inspect order keep release cold bless win reload skip alone light old lion checkpoint detour escort reeds ledge full
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import magonojo as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()
FLAGS = "G585,G586,G590,G591,G1661,G470,G1227=45"
INTERACT = ["wait 335", "hold z 105"]


def read_result(case):
    log=(OUT/("river_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[RIVER\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",len(rows),*rows[-1])
    return rows,log


def run(case, steps, x=102, z=19, start="M250", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="", hour=15, lead="P104", lv="10"):
    import playbot
    name = "river_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("bank_" + uuid.uuid4().hex + ".bin")
    args = ["rivertrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"riversave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=164)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[RIVER-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M250", choice="0,0", extras=()):

    import playbot
    payload = (OUT / ("river_" + seed) / "state.bin").read_bytes()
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
    inspect=["goto 109 17.3 7410","face 109 14",*INTERACT,"until G1896 10250","wait 960",CHECK]
    order=["goto 102 17.3 8410","face 102 15",*INTERACT,"until G1897 11100","wait 1350",CHECK]
    lid=["goto 96 16 7600","goto 96 14.4 5600","face 96 12",*INTERACT,"until G597 12900","wait 790",CHECK]
    road=["goto 90 19 8500","goto 67 20 17000","until G1898 10100","wait 1320",CHECK,"shot @name_shrine"]
    bless=["goto 75 21.07 10600","face 75 23",*INTERACT,"until G1899 14100","wait 1370",CHECK,"shot @name_light"]
    rise=["goto 69 21.5 9600","face 69 24",*INTERACT,"until G598 43760","wait 2330",CHECK,"shot @name_done"]
    detour=["goto 104 20 16520","goto 155.5 20 27700","wait 890",CHECK,"shot @name_edge",
            "hold right 1920","untilmap M251 21700","wait 1920",CHECK,
            "goto 5 20 5600","hold left 2580","untilmap M250 21700","wait 1690",CHECK,
            "goto 108 20 24500","wait 720",CHECK]
    if case=="detour":
        return reload_game("inspect",case,[*detour,*order,*lid],choice="1")
    if case=="escort":
        return reload_game("bless",case,[*detour,"goto 75 20 20500","wait 790",CHECK,*rise],choice="1")
    if case in ("reeds","ledge"):
        collect=(["until G1810 6500","wait 710",CHECK,"goto 120 12.4 6700","face 120 10",*INTERACT,
                  "until G477 8100"] if case=="reeds" else [])
        return run(case,[CHECK,"face 116 12",*INTERACT,*collect,"wait 1290",CHECK],
            lead="P103",x=116,z=14.8,flags="G470,G472",extra=["tank"],choice="0" if case=="reeds" else "1")
    if case=="scout":
        return run(case,[CHECK,"until G1895 8800","wait 1090",CHECK,"shot @name_stand"],
                   flags=FLAGS,party="P131",extra=["tank"],save="G1895")
    if case=="inspect": return reload_game("scout",case,inspect,save="G1896")
    if case=="order": return reload_game("inspect",case,order,save="G1897")
    if case in ("keep","release"):
        return reload_game("order",case,lid,save="G597",choice="0" if case=="keep" else "1")
    if case=="cold": return reload_game("keep",case,road,save="G1898")
    if case=="bless": return reload_game("cold",case,bless,save="G1899")
    if case=="win": return reload_game("bless",case,rise,save="G598",choice="1")
    if case=="reload":
        return reload_game("win",case,["goto 69 21 6000","face 69 24",*INTERACT,"wait 2130",CHECK])
    if case=="skip": return reload_game("release",case,[*road,*bless,*rise],choice="0,0")
    if case=="full":
        return run(case,[CHECK,*order,*lid],x=107,z=17,flags=FLAGS+",G1895,G1896",
                   extra=["tank"],choice="0",party="P102,P103,P101")
    if case=="alone": return run(case,[CHECK,*order,*lid,"wait 360","shot @name_west"],x=107,z=17,flags=FLAGS+",G1895,G1896",save="G597",extra=["tank"],choice="1")
    if case=="light": return reload_game("alone",case,[*road,*bless,*rise],choice="0,1")
    if case=="old": return run(case,[CHECK,*road,*bless,*rise],x=100,z=18,flags=FLAGS+",G597",extra=["tank"],party="P131",choice="0,1")
    if case=="lion":
        return run(case,[CHECK,"goto 102 16.5 9500","face 102 14",*INTERACT,"wait 1130",CHECK,
                    "goto 68 21 15900","goto 69 22.48 7510","face 69 25",*INTERACT,"wait 1020",CHECK],
                    lead="P103",party="P104",extra=["tank"],flags="G470,G472")
    if case=="checkpoint":
        return run(case,["wait 4200",CHECK,"shot @name_resume"],x=69,z=20,
                   flags=FLAGS+",G597,G598,G589,G1398=1043",party="P131",extra=["tank"])
    raise ValueError(case)


def verify(case,rows,log):
    # Each native checkpoint is a fresh process loading its predecessor's
    # binary. Assert both ends, so restoring the wrong page cannot pass.
    endings={
        "scout":"10000000000","inspect":"11000000000","order":"11100000000",
        "keep":"11111000000","release":"11110000000","cold":"11111100000",
        "bless":"11111111000","win":"11111111100","reload":"11111111100",
        "skip":"11110111100","alone":"11110000000","light":"11110111100",
        "old":"00010111100","lion":"00000000010","checkpoint":"00010010100",
        "detour":"11110000000","escort":"11111111100","reeds":"00000000001",
        "ledge":"00000000000","full":"11111000000",
    }
    loaded=dict(inspect="scout",order="inspect",keep="order",release="order",cold="keep",
                bless="cold",win="bless",reload="win",skip="release",light="alone",
                detour="inspect",escort="bless")
    if case in loaded:
        assert "LOADSAVE done on " in log and rows[0][1]==endings[loaded[case]],(case,rows[0])
    assert rows[-1][0]=="M250" and rows[-1][1]==endings[case],(case,rows[-1])
    goals={45:"M250 51.0 8.0",369:"M250 54.5 7.0",370:"M250 51.0 7.5",
           371:"M250 48.0 6.0",42:"M250 33.5 10.5",372:"M250 37.5 11.5",
           373:"M250 34.5 12.0",43:"M242 28.0 6.0"}
    lion=case in ("lion","ledge","reeds")
    team={"lion":"-P103-P104","ledge":"-P103","reeds":"-P103","alone":"-P104",
          "light":"-P104","full":"-P104-P102-P103-P101"}.get(case,"-P104-P131")
    for i,row in enumerate(rows):
        mid,bits,obj,goal,x,z,party,item,resume,px,pz=row
        assert party==team and item==bits[4] and resume=="0",(case,row)
        if lion: continue
        expected=43 if bits[8]=="1" else 373 if bits[7]=="1" else 372 if bits[5]=="1" else (
            42 if bits[3]=="1" else 371 if bits[2]=="1" else 370 if bits[1]=="1" else
            369 if bits[0]=="1" else 45)
        if i==0 and case in ("alone","old","full"): continue  # direct legacy flag fixture
        assert int(obj)==expected and [goal,x,z]==goals[expected].split(),(case,row)
    seen={k:group for k,group in re.findall(r"^\[RIVER-ACTION\] (\w+) \S+ (.*)$",log,re.M)}
    if case in ("detour","escort"):
        assert [r[0] for r in rows[:4]]==["M250","M250","M251","M250"]
        assert all(r[1:9]==rows[0][1:9] for r in rows[:5])
    if case=="escort":
        groups=re.findall(r"^\[RIVER-GROUP\] (\S*) ([\d.-]+)$",log,re.M)
        assert len(groups)>=5 and all(g.endswith("-12-97-98-99") and .1<float(d)<1.7
                                    for g,d in groups[:5]),(case,groups)
    if case=="scout": assert seen["ash"]=="-8-9-10"
    if case=="inspect": assert seen["reflect"]=="-8-9-10"
    if case in ("order","detour","alone","full"):
        assert seen["toss"].startswith("-8-9-10") and seen["point"]==seen["toss"]
        assert log.count("MSG Isawa Kamasari: Throw those crates in the river.")==1
    if case in ("keep","release","detour","alone","full"):
        assert seen["lift"]==("-8-9-10-94" if case in ("alone","full") else "-8-9-10")
        assert ("drop" in seen)==(case not in ("keep","full"))
        assert log.count("MSG : Got a Stamped Crate Lid.")==int(case in ("keep","full"))
    if case in ("cold","skip","light","old"): assert "-95" in seen["cold"]
    if case in ("bless","skip","light","old"):
        for key in ("listen","bless","bow"):
            assert "-95" in seen[key]
    fought=case in ("win","skip","light","old","escort")
    assert log.count("Guardian-stone, Guardian-stone, Guardian-stone")==int(fought)
    if fought:
        assert "-12" in seen["rise"] and seen["rise"].endswith("-97-98-99")
        assert ("-94" in seen["rest"])==(case=="light")
        assert ("(Rested. HP and MP restored.)" in log)==(case=="skip")
    if case=="lion":
        assert "burned warehouses" in log and "Out come the Jade Chains" in log
    if case in ("ledge","reeds"):
        marks=re.findall(r"^\[RIVER-REEDS\] (\d) (\d+) ([\d.]+)",log,re.M)
        assert len(marks)==len(rows) and marks[0][0]=="0"
        took=case=="reeds"
        assert marks[-1][0]==str(int(took)) and int(marks[-1][1])-int(marks[0][1])==2*int(took)
        assert log.count("Got Rice Ball x2.")==int(took)
        if took:
            assert marks[1][:2]==("1",marks[0][1]) and rows[1][1]=="00000000000"
            assert float(marks[1][2])<2.1 and float(marks[-1][2])>2.27
    if case in ("reload","checkpoint","lion","ledge","reeds"):
        assert not seen,(case,seen)


def commands(data):
    if isinstance(data,list):
        for child in data: yield from commands(child)
    elif isinstance(data,dict):
        if "cmd" in data: yield data
        for child in data.values(): yield from commands(child)



class Magonojo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.road=json.loads((PROJECT/"data/map.json").read_bytes())["M250"]
        cls.events=cls.road["event"]
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_rebuild(self):
        import gen_maps,stage_quests
        maps={"M250":deepcopy(self.road)}
        gv=deepcopy(self.gv)
        _,built=gen_maps.make("M250")
        stage_quests.retain_coast("M250",built.ev,self.road)
        for n in story.EDITED:
            key=f"#{n}#"
            self.assertEqual(built.ev[key],self.events[key])
        for _ in range(2): story.apply(maps,gv)
        self.assertEqual(gv,self.gv)
        self.assertEqual(maps["M250"],self.road)
        self.assertEqual(stage_quests.STEPS[119:124],story.OBJECTIVES)
        self.assertEqual(json.loads((ROOT/"tools/_objectives.json").read_bytes())[368:373],list(story.OBJECTIVES))
        with self.assertRaises(ValueError): story.apply(maps,{"G1895":{"name":"occupied"}})
        with self.assertRaises(ValueError): story.retain({"#99#":{}},self.road)
        del maps["M250"]["event"]["#97#"]
        with self.assertRaises(ValueError): story.apply(maps,gv)

    def test_shared_road(self):
        e=self.events
        self.assertEqual(e["#4#"]["page"][0]["trigger"],1)
        self.assertIn("Smoke still rises",e["#4#"]["page"][0]["cmdblock"][0]["text"])
        self.assertEqual(e["#4#"]["page"][1]["reqs"],
                         [*story.BANK,story.flag("G1896"),story.flag("G1897",False)])
        self.assertEqual(e["#3#"]["page"][-1]["trigger"],0)
        self.assertEqual(e["#3#"]["page"][-1]["reqs"],e["#96#"]["page"][0]["reqs"])
        self.assertIn(story.setv("G473"),list(commands(e["#3#"]["page"][1])))
        top=e["#6#"]["page"]
        self.assertEqual(top[1]["reqs"],[story.flag("G477")])
        self.assertIn(story.setv("G1810"),list(commands(top[0])))
        self.assertNotIn("I100",str(top))
        parcel=e["#100#"]["page"][0]
        self.assertEqual(parcel["reqs"],[story.flag("G1810"),story.flag("G477",False)])
        self.assertEqual([c["num"] for c in commands(parcel) if c.get("itemid")=="I100"],[2])
        self.assertIn(story.setv("G477"),list(commands(parcel)))
        self.assertEqual(e["#94#"]["reqs0"][-1],story.flag("G1351",False))
        self.assertEqual(e["#95#"]["reqs0"],[*story.SHRINE,story.flag("G1899",False)])
        for n in (12,97,98,99):
            self.assertEqual(e[f"#{n}#"]["reqs0"],[*story.SHRINE,story.flag("G1899")])
        ids={n:e[f"#{n}#"]["mdlid"] for n in (8,9,10,12,94,95,97,98,99)}
        self.assertEqual(list(ids.values()),["EP504","EP504","EP557","EP438","EP318","EP616",*(["EP448"]*3)])

    def test_interactions(self):
        steps=[(11,"G1895",369),(92,"G1896",370),(4,"G1897",371),(93,"G597",42),
               (13,"G1898",372),(95,"G1899",373),(96,"G598",43)]
        for n,flag,num in steps:
            actions=list(commands(self.events[f"#{n}#"]["page"][-1]))
            self.assertEqual(actions.count(story.setv(flag)),1)
            self.assertEqual((actions[-1]['lvar'],actions[-1]['rvar']),('G1227',num))
        rows=list(commands(self.events["#93#"]))
        self.assertEqual(sum(c.get("itemid")=="I165" for c in rows),1)
        choice=next(c for c in rows if c["cmd"]=="cmd_choices")
        keep,drop=choice["cmdblocks"]
        self.assertEqual(keep[2]["itemid"],"I165")
        self.assertEqual(keep[2]["num"],1)
        self.assertIn(story.setv("G571"),keep)
        self.assertNotIn("G571",str(drop))
        self.assertNotIn("I165",str(drop))
        self.assertIn(story.beat("drop"),drop)
        blessing=list(commands(self.events["#95#"]))
        self.assertLess(blessing.index(story.setv("G589")),blessing.index(story.setv("G1899")))
        end=self.events["#96#"]["page"][0]["cmdblock"]
        self.assertEqual(end[5]["cmd"],"cmd_battle1")
        self.assertEqual((end[5]["gid"],end[5]["losefunc"]),(77,0))
        self.assertEqual(end[11],story.setv("G598"))
        self.assertIn("1043",end[12]["code"])
        self.assertEqual(end[13]["text1"],"Not yet.")
        self.assertEqual(end[13]["cmdblocks"][0][-1]["key"],"menu_save")
        self.assertIn("G1398",end[14]["code"])

    def test_art(self):
        from human_fit import Mesh,motion,read
        folder=PROJECT/"plugin/rokugan"
        self.assertIn(story.MARKER,(folder/"RokuganMarker.sk").read_text(encoding="utf8"))
        tracks=motion("native_environment/magonojo")
        self.assertEqual((len(tracks),tracks[0]["name"]),(66,"pelvis"))
        self.assertTrue(all(len(t["keys"])>=270 for t in tracks))
        for prop in "ash crate splinters lid marker frost foam shore shrine".split():
            stem="resource/native_environment/magonojo_"+prop
            self.assertIn(f'modeldata = "magonojo_{prop}.mdl"',read(stem+".pm").decode())
            model=Mesh(read(stem+".mdl"))
            self.assertGreater(len(model.points),0)
            self.assertTrue(any(len(face) for face in model.faces))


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
