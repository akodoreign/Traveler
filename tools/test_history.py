"""Finish Haruki's first chapter. Run --engine all in this order.

copy take leave postpone read empty messenger absent farewell solo pond bare early wait repeat detour booked late legacy tracked served back doorstep landing old checkleft checktaken
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import hoju_history as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()
FLAGS = "G585,G586,G590,G591,G1227=44"
INTERACT = ["wait 335", "hold z 105"]


def read_result(case):
    log=(OUT/("history_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[HIST\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",len(rows),*rows[-1])
    return rows,log


def run(case, steps, x=16, z=13, start="M253", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="", hour=20, lead="P104", lv="12"):
    import playbot
    name = "history_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("study_" + uuid.uuid4().hex + ".bin")
    args = ["historytrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"historysave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=164)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[HIST-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M253", choice="0,0", extras=()):

    import playbot
    payload = (OUT / ("history_" + seed) / "state.bin").read_bytes()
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
    approach=["goto 16 12.7 7800","face 16 15",*INTERACT]
    west=["goto 11.25 12.84 8600","face 9 13",*INTERACT,"wait 1910","shot @name_receive","until G1894 12000","wait 1030",CHECK]
    east=["goto 22 12.85 10400","face 22 15",*INTERACT,"wait 1480","shot @name_depart","until G604 16000","wait 2640",CHECK]
    if case=="copy":
        return run(case,[CHECK,"wait 4230","until G586 11900","wait 4420",CHECK],flags="G585",hour=18)
    if case in ("take","leave"):
        return run(case,["wait 3490",CHECK,"face 16 15",*INTERACT,"wait 1810","shot @name_chain","wait 1140",
                   "shot @name_letter","until G1661 13400","wait 4390",CHECK],party="P131" if case=="take" else "",
                   hour=8,choice="0,1" if case=="take" else "1,1",save="G1661")
    if case in ("checkleft","checktaken"):
        return run(case,["wait 2590","face 16 15",*INTERACT,"wait 2110",CHECK],
                   flags=FLAGS+",G1661,G470"+(",G587" if case=="checktaken" else ""))
    if case=="postpone":
        return reload_game("take",case,[*approach,"wait 2790",CHECK,"shot @name_wait"],choice="1",save="G1892")
    if case in ("read","empty"):
        return reload_game("postpone" if case=="read" else "leave",case,[*approach,"wait 3100","shot @name_desk",
                        "until G1893 15200","wait 2780",CHECK,"shot @name_messenger"],save="G1893")
    if case in ("messenger","absent"):
        return reload_game("read" if case=="messenger" else "empty",case,west,save="G1894")
    if case in ("farewell","solo"):
        return reload_game("messenger" if case=="farewell" else "absent",case,east,save="G604")
    if case in ("pond","bare","early"):
        return reload_game("solo" if case=="bare" else "farewell",case,[
            "goto 25.6 14.1 8900","hold up 1160","untilmap M281 21000","wait 2210",CHECK,
            "goto 31 14 15300","goto 39.5 13.7 10600","face 39 11",*INTERACT,
            "wait 1720","shot @name_pond",*(["wait 1030"] if case=="early" else ["until G1675 20500"]),
            "wait 1060",CHECK],choice="1" if case=="early" else "0",save="G604" if case=="early" else "G1675")
    if case=="wait":
        return reload_game("early",case,["face 39 11",*INTERACT,"until G1675 20500","wait 1050",CHECK],mid="M281")
    if case in ("detour","booked"):
        return reload_game("read" if case=="detour" else "messenger",case,[
            "goto 16 12.6 8000","goto 25.6 14.1 8900","hold up 1160","untilmap M281 21000","wait 2210",CHECK,
            "goto 4.5 18 8200","hold left 2180","untilmap M253 21000","wait 2460",CHECK,
            "goto 24 12.8 8500",*(west if case=="detour" else east)])
    if case in ("late","old"):
        first=["until G1892 11000","wait 1720",CHECK,"shot @name_spot"]
        read=[*approach,"until G1893 14200","wait 2330",CHECK]
        if case=="old":
            # A save made north of the door can still use the open lane to its left.
            first+=["goto 19 18.8 7800","goto 19 14.5 7800","wait 550",CHECK]
        return run(case,[*first,*read],x=27 if case=="old" else 19,z=19 if case=="old" else 14.5,
                   flags=FLAGS+",G1661,G470,G597,G598,G600,G601,G602,G484",hour=2)
    if case=="doorstep":
        return run(case,["until G1892 11000","wait 1980",CHECK,"shot @name_first"],
                   x=19,z=14.5,flags=FLAGS+",G1661,G470,G597,G598,G600,G601,G602,G484",hour=20,save="G1892")
    if case=="landing":
        return reload_game("doorstep",case,["wait 560",CHECK,"shot @name_ready",*approach,
                    "until G1893 14200","wait 2330",CHECK])
    if case in ("legacy","served"):
        return run(case,["wait 3490",CHECK,"face 16 15",*INTERACT,"wait 2710",CHECK],
                   flags="G585,G586,G590,G591,G1661,G470,G597,G598,G600,G601,G602,G603,G604,G462,G484,G1227=46" +
                   (",G2549,G2552,G2555" if case=="served" else ""),
                   hour=22,lv="16" if case=="legacy" else "12",save="G604")
    if case=="back":
        return reload_game("legacy",case,["goto 9.7 11.5 8900","hold left 1270","untilmap M252 22000","wait 2140",CHECK])
    if case=="tracked":
        return reload_game("farewell",case,["wait 1420",CHECK])
    if case=="repeat":
        return reload_game("pond",case,["face 39 11",*INTERACT,"wait 1970",CHECK],mid="M281")
    raise ValueError(case)


def commands(data):
    if isinstance(data,list):
        for child in data: yield from commands(child)
    elif isinstance(data,dict):
        if "cmd" in data: yield data
        for child in data.values(): yield from commands(child)


class HojuHistory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())
        cls.study=cls.maps["M253"]["event"]

    def test_regeneration(self):
        import gen_maps,stage_quests
        maps={mid:deepcopy(self.maps[mid]) for mid in story.EDITED}
        gv=deepcopy(self.gv)
        for mid,numbers in story.EDITED.items():
            _,built=gen_maps.make(mid)
            stage_quests.retain_coast(mid,built.ev,self.maps[mid])
            for n in numbers:
                self.assertEqual(maps[mid]["event"][f"#{n}#"],built.ev[f"#{n}#"])
        for _ in range(2): story.apply(maps,gv)
        self.assertEqual(gv,self.gv)
        self.assertEqual(maps,{mid:self.maps[mid] for mid in story.EDITED})
        self.assertEqual(stage_quests.STEPS[116:119],story.OBJECTIVES)
        hall=deepcopy(self.maps["M248"])
        move=hall["event"]["#5#"]["page"][1]["cmdblock"][0]["cmdblocks"][0][-1]
        self.assertEqual(move["dest"],dict(mapid="M253",pos=[9.5,None,7.25,0.]))
        move["dest"]["pos"]=[13.5,None,9.5,0.]
        story.apply(dict(maps,M248=hall),gv)
        self.assertEqual(hall,self.maps["M248"])
        with self.assertRaises(ValueError): story.apply(maps,{"G1894":{"name":"occupied"}})
        with self.assertRaises(ValueError): story.retain("M253",{"#101#":{}},maps["M253"])

    def test_recovery(self):
        bed=self.study["#7#"]["page"]
        self.assertEqual(bed[-1],story.page([],story.HOME+[story.flag("G1894")],0))
        self.assertEqual(bed[0]["trigger"],1)
        desk=self.study["#8#"]["page"]
        self.assertEqual(bed[-1]["reqs"],self.study["#102#"]["page"][0]["reqs"])
        start=self.study["#9#"]["page"][1]
        self.assertEqual(start["reqs"],story.HOME+[story.flag("G1892",False)])
        self.assertEqual(desk[5]["reqs"],story.HOME+[story.flag("G1892"),story.flag("G1893",False)])
        self.assertEqual(desk[8]["reqs"],[story.PHX,story.flag("G603")])
        courier=self.study["#100#"]
        self.assertEqual(courier["mdlid"],"EP548")
        self.assertEqual(courier["reqs0"],desk[6]["reqs"])
        self.assertEqual(self.study["#101#"]["reqs0"],desk[7]["reqs"]+[story.flag("G1351",False)])
        self.assertEqual(self.study["#102#"]["page"][0]["reqs"],desk[7]["reqs"])
        for src,key,n in [(start,"G1892",366),(desk[5],"G1893",367),(courier,"G1894",368)]:
            rows=list(commands(src))
            self.assertEqual(rows.count(story.setv(key)),1)
            self.assertIn(story.obj(n),rows)
        bye=list(commands(self.study["#102#"]))
        self.assertEqual([c["playerid"] for c in bye if c["cmd"]=="cmd_memberop"],["P131"])
        for key in ("G603","G604","G462"):
            self.assertEqual(bye.count(story.setv(key)),1)
        self.assertEqual([c["rvar"] for c in bye if c.get("lvar") in ("G1227","G1228")],[46,20])
        self.assertEqual([c.get("itemid") for c in commands(courier) if c["cmd"]=="cmd_itemop"],["I166"])
        self.assertIn('waitForSceneHour(19.',str(desk[5]))
        self.assertIn('waitForSceneHour(18.',str(self.maps["M281"]["event"]["#4#"]))

    def test_note(self):
        garden=self.maps["M281"]["event"]["#4#"]
        self.assertEqual(garden["pos"],[39,4,11,2])
        self.assertEqual(garden["mdlid"],"EP318")
        self.assertEqual(list(commands(garden)).count(story.setv("G1675")),1)
        self.assertIn(story.flag("G587"),self.maps["M301"]["event"]["#5#"]["page"][1]["reqs"])
        chest=self.study["#8#"]["page"][1]
        pick=next(c for c in commands(chest) if c.get("text1")=="Leave it.")
        yes,no=pick["cmdblocks"]
        self.assertIn(story.setv("G587"),yes)
        self.assertIn("I167",str(yes))
        self.assertNotIn("G587",str(no))
        self.assertNotIn("I167",str(no))
        for source,needle in ((garden,"Whatever you keep"),(self.study["#8#"]["page"][5],"Mieko"),
                              (self.study["#100#"],"closes over"),(self.study["#102#"],"from the note")):
            yes,no=next(c["cmdblocks"] for c in commands(source)
                        if c.get("reqs")==[story.flag("G587")])
            self.assertIn(needle,str(yes))
            self.assertNotIn(needle,str(no))

    def test_actions(self):
        import audit_scene_staging as audit
        for line in ("He counts on his fingers.","Haruki's hand closes over the note."):
            self.assertIn("object",audit.cues(line))
        from human_fit import Mesh, read
        for kind in ("book","chest","jade","lid","open_note","slip"):
            with self.subTest(kind=kind):
                stem=f"resource/native_environment/hoju_{kind}"
                self.assertIn(f'modeldata = "hoju_{kind}.mdl"',read(stem+".pm").decode())
                model=Mesh(read(stem+".mdl"))
                self.assertGreater(len(model.points),0)
                self.assertTrue(any(len(face) for face in model.faces))


def verify(case,rows,log):
    bits={
        "copy":"10000000000","take":"11100000000","leave":"11000000000",
        "postpone":"11111000000","read":"11111100000","empty":"11011100000",
        "messenger":"11111110000","absent":"11011110000","farewell":"11111111110",
        "solo":"11011111110","pond":"11111111111","bare":"11011111111",
        "early":"11111111110","wait":"11111111111","repeat":"11111111111",
        "detour":"11111110000","booked":"11111111110","late":"11011100000",
        "legacy":"11010001110","tracked":"11111111110","served":"11010001110","back":"11010001110",
        "doorstep":"11011000000","landing":"11011100000","old":"11011100000",
        "checkleft":"11000000000","checktaken":"11100000000",
    }
    goals={44:"M250 51.0 8.0",187:"M253 10.5 6.0",45:"M250 51.0 8.0",366:"M253 8.0 7.5",
           367:"M253 4.5 6.5",368:"M253 11.0 7.5",46:"M252 31.0 15.0"}
    legacy=case in ("legacy","served","back")
    if legacy:
        goals[46]="M282 38.0 10.0"
        assert "[HIST-GATE] open 0" in log
    mapping={"copy":187,"take":45,"leave":45,"postpone":366,"read":367,"empty":367,
             "late":367,"landing":367,"old":367,"doorstep":366,"checkleft":44,"checktaken":44,
             "messenger":368,"absent":368,"detour":368}
    final=rows[-1]
    objective=mapping.get(case,46)
    assert final[1]==bits[case] and int(final[2])==objective,(case,final)
    assert final[3:6]==goals[objective].split(),(case,final)
    assert final[7]==("-P104-P131" if case in ("take","postpone","read","messenger","detour") else "-P104"),(case,final)
    report=case in ("messenger","absent","detour")
    farewell=case in ("farewell","solo","booked")
    note=bits[case][2]=="1"
    held=not legacy and case not in ("late","copy","doorstep","landing","old","checkleft","checktaken")
    assert list(map(int,final[8:11]))==[int(held),int(note and held),int(held and bits[case][6]=="1")],(case,final)
    assert log.count("Got Hoju's History.")==int(report),(case,final)
    assert log.count('MSG : "The Silent Kami" - complete.')==int(farewell)
    if farewell:
        assert "MSG : A futon, rolled against the wall." not in log, case
        assert log.count("Kamasari wants his yojimbo back.")==1, case
    assert ("girl from the note" in log)==(farewell and note)
    assert ("hand closes over the note" in log)==(report and note)
    assert ("MSG Note:" in log)==(case=="read")
    if case in ("read","empty","late","landing","old"):
        assert log.count("A knock: a messenger.")==1
        assert "He counts on his fingers." in log
        assert ("CHOICE 0: Wait at the desk" in log)==(case in ("read","empty"))
        if case=="read":
            assert "[HIST-POSE] five rt_hoju" in log and "[HIST-POSE] knock rt_hoju" in log
    if case=="copy":
        assert "[HIST-POSE] tap rt_hoju" in log and "[HIST-POSE] other rt_hoju" in log
        hands=[float(y) for y in re.findall(r"\[HISTORY-GESTURE\] tap .*? hand [^ ]+ ([^ ]+) ",log)]
        assert hands and all(1.30<y<1.55 for y in hands),hands
    if case=="checkleft": assert "paper still lies" in log and "empty chest" not in log
    if case=="checktaken": assert "empty chest" in log and "paper still lies" not in log
    if case in ("late","doorstep","landing"):
        # The first physics tick can adjust the recorded foot position by 0.05.
        assert rows[0][0]=="M253" and abs(float(rows[0][11])-9.5)<.1 and abs(float(rows[0][12])-7.25)<.1,(case,rows[0])
    if case=="old": assert rows[0][11]=="13.50" and float(rows[0][12])>=9.4
    if case in ("detour","booked"):
        assert [r[0] for r in rows]==["M253","M281","M253","M253"]
        assert rows[0][1:6]==rows[1][1:6]==rows[2][1:6]
        assert rows[0][8:11]==rows[1][8:11]==rows[2][8:11]
        assert "A knock: a messenger." not in log
    if case in ("pond","bare","early","wait","repeat"):
        assert final[0]=="M281"
        assert ("Whatever you keep in that sleeve" in log)==(case in ("pond","wait"))
        assert ("Tell the boy his teacher was proud." in log)==(case in ("pond","bare","wait"))
        assert ("He hums when he approves" in log)==(case=="repeat")
    if case=="tracked": assert "[HIST-SIDE] M251 59.0 13.0" in log
    if case=="back": assert final[0]=="M252"
    if case in ("postpone","early","wait","late","old","doorstep","landing","read","empty","pond","bare","repeat"):
        want={"postpone":8,"early":34,"wait":42,"late":2,"old":2,"doorstep":20,"landing":20}.get(case,19)
        assert want<=float(final[6])<want+1.,(case,final)
    prior={"landing":"doorstep","read":"postpone","messenger":"read","absent":"empty","farewell":"messenger",
           "solo":"absent","pond":"farewell","bare":"solo","early":"farewell","wait":"early",
           "repeat":"pond","detour":"read","booked":"messenger","tracked":"farewell","back":"legacy"}
    if case in prior:
        assert "LOADSAVE done on " in log
        assert rows[0][1]==bits[prior[case]],(case,rows[0])
        if rows[0][2]=="46": assert rows[0][3:6]==goals[46].split(),(case,rows[0])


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
