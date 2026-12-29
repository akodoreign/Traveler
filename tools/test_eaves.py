"""Pleasant Eaves. One --engine case per process, in this order.

arrival coin steel charm short dusk old wait door kiku seigen leave stock resume forest
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import pleasant_eaves as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS = "G100,G101,G300,G301,G302,G332,G333,G334,G232=5,G1227=16,G060=4,G293=12,G294=3,G608"
INTRO = ["wait 6160", CHECK]
REACH = ["goto 65.8 17.3 16400","until G1853 12400","wait 1370",CHECK]
TALK = ["face 66 19","wait 270",CHECK,"hold z 190"]
STOP = [*TALK,"until G1854 20100","wait 1400",CHECK]
LOOK = [*TALK,"until G1855 33100","wait 1430",CHECK]
WATCH = ["goto 56.7 23.5 7200","face 57 25","wait 477",CHECK,"hold z 175","until G1856 11200","wait 1410",CHECK]
CHOOSE = ["goto 57.7 18.3 6700","face 59 17","wait 330","hold z 178","until G303 23000","wait 1610",CHECK]

def run(case, steps, x=67, z=34, start="M202", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="P132", hour=13, lead="P101"):
    import playbot
    name = "eaves_" + case
    target = Path("tmp") / ("eav_" + uuid.uuid4().hex + ".bin")
    args = ["eavestrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"eavessave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv="13", choice=choice, extra=args, quiet=True, hidden=True, secs=205)
    log = (OUT/name/"log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[EAVES\] (.*)", log)]
    print(case, *rows, *re.findall(r"\[BEAT\] (.*)", log), sep="\n")
    assert not late and "BOT finished" in log

    assert not any(s in log for s in ("NOT set", "NOT reached", "BOT threw ", "AN ERROR",
                                      "Exception in thread", "missing scene actor", "BOT STUCK", "runtime error"))
    if save:
        src = Path(playbot.TOOL)/target
        assert "[EAVES-SAVE]" in log
        (OUT/name/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    assert rows
    verify(case,rows,log)
    return rows, log


def reload_game(seed, case, steps, save=None, mid="M202", choice="0,0"):

    import playbot
    payload = (OUT / ("eaves_" + seed) / "state.bin").read_bytes()
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, [f"untilmap {mid} 28000", "wait 5610", CHECK, *steps],
                        17, 11, "M903", "G000", save=save, extra=["loadsave " + dest.stem[4:],"tank"], party="", choice=choice)
        assert "LOADSAVE done on " in log and rows[0][0]==mid,(case,mid)
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()




def engine(case):
    if case=="arrival":
        return run(case,[*INTRO,"goto 32 20 12100","until G335 10300","wait 1000",CHECK,*REACH],12,20,save="G1853")
    if case in ("charm","steel","coin"):
        return reload_game("arrival",case,STOP,save="G1854",choice=str(("charm","steel","coin").index(case)))
    if case=="short":
        return run(case,[*INTRO,*TALK,"wait 3860",CHECK,*STOP],66,17,flags=FLAGS.replace("=16","=344")+",G335,G1853",extra=["eavespoor"],choice="2,0")
    if case=="wait":
        return reload_game("coin",case,LOOK,save="G1855")
    if case=="dusk":
        return run(case,[*INTRO,*LOOK],66,17,flags=FLAGS.replace("=16","=345")+",G335,G1853,G1854,G304=2",hour=18,choice="1")
    if case=="leave":
        return reload_game("coin",case,[*TALK,"wait 1620",CHECK,"goto 52 20 7500","goto 13 20 13800",
            "goto 5 20 7400","hold left 1420","untilmap M201 14700","wait 2130",CHECK,"hold right 1460",
            "untilmap M202 16100","wait 2490",CHECK,"goto 65.9 17.3 19100","wait 1980",*LOOK],choice="1,0")
    if case=="stock":
        return reload_game("wait",case,[],save="G335")
    if case=="resume":
        return reload_game("stock",case,WATCH)
    if case=="forest":
        return reload_game("kiku",case,["goto 101 20 16500",CHECK,"goto 101 49 13200","goto 101 54 8200","hold up 1310",
            "untilmap M203 19000","wait 3240",CHECK])
    if case=="door":
        return reload_game("wait",case,WATCH,save="G1856")
    if case in ("kiku","seigen"):
        return reload_game("door",case,CHOOSE,choice="0" if case=="kiku" else "1",save="G303")
    if case=="old":
        return run(case,[*INTRO,*LOOK],66,17,flags=FLAGS+",G335,G304=3",hour=22)
    raise ValueError(case)


def verify(case,rows,log):
    first,last=rows[0],rows[-1]
    if case=="arrival":
        assert [r[2] for r in rows]==["16","343","344"]
        assert first[3:6]==["M202","16.0","10.0"]
        assert "[BEAT] kick" in log and "[BEAT] second" in log
    if case in ("coin","steel","charm","short"):
        assert first[1]=="1100000" and last[1]=="1110000"
        assert int(last[9])=={"coin":3,"steel":2}.get(case,1)
        assert int(last[6])==int(first[6])-(50 if case=="coin" else 0)
        assert int(last[8])==int(first[8])-(1 if case=="steel" else 0)
        assert last[7]=="0" and last[-1]=="/100101100"
        key={"coin":"other","steel":"scatter"}.get(case,"bow")
        assert "[BEAT] "+key in log
        if case=="short":
            assert "You need 50 zeni" in log
            assert all(r[6]=="10" and r[9]=="0" for r in rows[:-1])
    if case in ("wait","leave","dusk","old"):
        assert last[1]=="1111000" and last[7]=="1"
        assert first[6:7]+first[8:11]==last[6:7]+last[8:11]
        assert 17.<=float(last[15])<19.
        assert int(last[14])==int(first[14])+(case=="old")
        assert ("Wait with Ebisu" not in log)==(case=="dusk")
        assert "The steel catches the dusk." in log and log.count("Got Heaven's Glory.")==1
        if case in ("dusk","wait"):
            assert "[BEAT] draw" in log and "[BEAT] glint" in log
        if case=="dusk": assert 18.<=float(last[15])<18.3
        if case=="leave":
            assert "M201" in [r[0] for r in rows] and "Come back later." in log
            assert all(r[1]=="1110000" and r[7]=="0" for r in rows[:-1])
    if case in ("stock","resume","door","kiku","seigen","forest"):
        assert all(r[6:10]==["50","1","4","3"] for r in rows)
        assert "Got Heaven's Glory" not in log
    if case in ("door","resume"):
        assert first[1]=="1111000" and last[1]=="1111100"
        assert "[BEAT] staff" in log and "lacquer box" not in log
    if case in ("kiku","seigen"):
        assert first[1]=="1111100" and last[1]=="1111111"
        assert last[10]==("6" if case=="kiku" else "5")
        assert last[-1]=="/000110000" and "[BEAT] "+case in log
    if case=="forest":
        assert first[1]=="1111111" and last[0]=="M203" and last[10]=="6"
        assert last[2:4]==["18","M203"] and 22.<=float(last[15])<22.25
        assert "[NORTH] 50.5 10.0" in log and "[NORTH] 50.5 28.8" in log
    stages={"1000000":("343","M202","33.0","9.5"),
            "1100000":("344","M202","33.0","9.5"),
            "1110000":("345","M202","33.0","9.5"),
            "1111000":("346","M202","28.5","12.5"),
            "1111100":("347","M202","29.5","8.5"),
            "1111111":("17","M203","42.0","2.5")}
    for r in rows:
        if r[0]=="M202" and r[1] in stages:
            assert tuple(r[2:6])==stages[r[1]],r
        assert r[11:14]==["-P101-P132","12","3"],r


def commands(obj):
    if isinstance(obj, list):
        for v in obj: yield from commands(v)
    if isinstance(obj, dict):
        if "cmd" in obj: yield obj
        for v in obj.values(): yield from commands(v)


class StreetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world=json.loads((PROJECT/"data/map.json").read_bytes())["M202"]
        cls.e=cls.world["event"]
        cls.var=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_rebuild(self):
        import gen_maps
        import stage_quests
        _,ev=gen_maps.make("M202")
        stage_quests.retain_coast("M202",ev.ev,self.world)
        m={"M202":{"event":ev.ev}}
        v=deepcopy(self.var)
        story.apply(m,v)
        story.apply(m,v)
        self.assertEqual(v,self.var)
        for n in (3,4,5,6,7,20,155,156,157,158,159,160,161,162,163):
            key=f"#{n}#"
            self.assertEqual(ev.ev[key],self.e[key])
        self.assertEqual(stage_quests.STEPS[93:98],story.OBJECTIVES)
        with self.assertRaises(ValueError):
            story.apply(m,{"G1855":{"name":"other"}})

    def test_interventions(self):
        encounter=self.e["#4#"]["page"]
        self.assertEqual([q["trigger"] for q in encounter],[0,2,2,0])
        self.assertIn(story.flag("G304",0),self.e["#163#"]["page"][0]["reqs"])
        ways=encounter[1]["cmdblock"][-1]["cmdblocks"]
        self.assertEqual(len(ways),3)
        for i,branch in enumerate(ways,1):
            costs=[c for c in commands(branch) if c.get("lvar")=="G060"]
            self.assertEqual([c["rvar"] for c in costs if c["op"]=="-="],[1] if i==2 else [])
            price=[c["amount"] for c in commands(branch) if c["cmd"]=="cmd_moneyop" and c["op"]==1]
            self.assertEqual(price,[50] if i==3 else [])
            self.assertEqual([c for c in commands(branch) if c.get("lvar")=="G304"],[story.setv("G304",i)])
            self.assertEqual(list(commands(branch)).count(story.setv("G1854")),1)
        self.assertIn("money>=50",str(ways[2]))
        self.assertNotIn("G1854",str(ways[2][-1]["cmdblocks"][1]))

    def test_sword_and_guards(self):
        grants=[c for c in commands(self.e) if c.get("itemid")=="I140"]
        self.assertEqual([(c["num"],c["op"]) for c in grants],[(1,0)])
        search=self.e["#4#"]["page"][2]
        self.assertIn(story.flag("G1855",False),search["reqs"])
        self.assertEqual(str(search).count("waitForSceneHour(17.5)"),1)
        option=self.e["#162#"]["page"][1]["cmdblock"]
        pick,=[q for q in option if q["cmd"]=="cmd_choices"]
        for i,branch in enumerate(pick["cmdblocks"]):
            self.assertIn(story.setv("G305"),branch)
            self.assertIn(story.setv("G232",5 if i else 6),branch)
            self.assertNotIn("G1362",str(branch))
        self.assertEqual(option[-3],story.setv("G303"))
        self.assertEqual(option[-1]["rvar"],17)
        self.assertIn(story.flag("G303"),self.e["#150#"]["reqs0"])


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--engine":
        engine(sys.argv[2])
    else:
        unittest.main()
