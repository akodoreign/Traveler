"""Tk'ria. Run one --engine case per process in the following order.

accept path spot back win leave again collect carry return reward repeat
old restore refuse optional selected tracked other formation escape
dusk late midnight early goodnight

The long path walks through M131. For a faster check, spot starts at
the previous cave crossing. Win captures a real save before pickup.
Leave and again test a refusal followed by walking out and re-entering.
Collect reloads win independently. Carry and return walk all the way home.
Old writes a legacy event snapshot. Escape tests a forced non-win result.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import pup_den

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS = "G100,G101,G011,G012,G013,G014,G015,G021,G022,G024,G040,G041,G042,G043,G044,G045,G047,G048,G049"
FLAGS += ",G051,G053,G054,G057,G058,G2520,G2521,G2522,G2523,G2524,G2525,G1227=11,G293=7,G294=3,G608"
INTRO = ["wait 1940", CHECK]
ASK = ["talkto 67 37", "until G2526 21100", "wait 1400", CHECK]
SPOT = ["goto 60 36 8000","until G1851 11700","wait 1250",CHECK]
WIN = ["talkto 59 37", "until G1852 96000", "wait 2470", CHECK]
COLLECT = ["talkto 59 37", "until G2527 18800", "wait 1450", CHECK]
REWARD = ["talkto 67 37", "until G2528 25800", "wait 4700", CHECK]

def walk(points):
    return [f"goto {x+.5} {z+.5} 13400" for x,z in points]


ARMOUR = [(52,37),(49,35),(36,36),(34,33),(34,27),(33,26),(34,21),
          (34,16),(39,11),(43,9),(55,9),(61,5)]
PAINTED = [(60,46),(68,46),(98,46),(106,43),(115,42),(120,40),(124,36),(124,30),(113,28),(104,29),
           (80,36),(72,37),(65,38),(45,20),(39,17),(40,13),(43,12),(50,12),(55,13),
           (57,13),(60,10),(61,5)]
SOUTH = [*walk(ARMOUR),"hold down 1010",
         "untilmap M131 14500","wait 1970",CHECK]
NORTH = ["goto 62 49 7900","hold up 1180","untilmap M132 13900","wait 1520",CHECK,
         *walk(reversed(ARMOUR)),"goto 58 37 10900","wait 910",CHECK]
NEST = [*walk(PAINTED),"hold down 1110",
        "untilmap M130 12600","wait 1320",CHECK,"goto 67 39 6900"]

def run(case, steps, x=67, z=34, start="M130", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="P123,P124", hour=13, lead="P100"):
    import playbot
    name = "pup_" + case
    target = Path("tmp") / ("pups_" + uuid.uuid4().hex + ".bin")
    args = ["puptrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"pupsave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv="13", choice=choice, extra=args, quiet=True, hidden=True, secs=205)
    log = (OUT/name/"log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[PUP\] (.*)", log)]
    print(case, *rows, *re.findall(r"\[BEAT\] (.*)", log), sep="\n")
    assert not late and "BOT finished" in log

    assert not any(s in log for s in ("NOT set", "NOT reached", "BOT threw ", "AN ERROR",
                                      "Exception in thread", "missing scene actor", "BOT STUCK", "runtime error"))
    if save:
        src = Path(playbot.TOOL)/target
        assert "[PUP-SAVE]" in log
        (OUT/name/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    assert rows
    verify(case,rows,log)
    return rows, log


def reload_game(seed, case, steps, save=None, mid="M132", choice="0,0"):

    import playbot
    payload = (OUT / ("pup_" + seed) / "state.bin").read_bytes()
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, [f"untilmap {mid} 28000", "wait 2670", CHECK, *steps],
                        17, 11, "M903", "G000", save=save, extra=["loadsave " + dest.stem[4:],"tank"], party="", choice=choice)
        assert "LOADSAVE done on " in log and rows[0][0]==mid,(case,mid)
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()



def engine(case):
    if case=="accept":
        return run(case,[*INTRO,*ASK], save="G2526")
    if case in ("optional","selected"):
        return run(case,[*INTRO,*ASK],flags=FLAGS+",G2511"+(",G1244=271" if case=="selected" else ""))
    if case in ("tracked","other"):
        return run(case,[*INTRO,*REWARD],flags=FLAGS+",G2511,G2526,G1851,G1852,G2527,G1244="+
                   ("302" if case=="tracked" else "271"))
    if case=="escape":
        return run(case,[*INTRO,"talkto 59 37","untilmap M813 16300","untilmap M132 41600",
                         "wait 1660",CHECK,"talkto 59 37","wait 1960",CHECK],
                   60,36,"M132",FLAGS+",G2526,G1851",extra=["pupflee"],choice="0,1")
    if case=="back":
        return reload_game("spot",case,["talkto 59 37","wait 1850",CHECK],choice="1")
    if case=="formation":
        return run(case,[*INTRO,*COLLECT],60,35,"M132",FLAGS+",G2526,G1851,G1852",
                   party="P100,P124",lead="P123")
    if case=="path":
        return reload_game("accept",case,["goto 68 46 9900","hold up 1040","untilmap M131 11500",
                           "wait 1790",CHECK,*walk(reversed(PAINTED)),"goto 62 47 14000",*NORTH,
                           "until G1851 10300","wait 1310",CHECK],"G1851","M130")
    if case=="old":
        return run(case,INTRO,66,30,"M130",FLAGS+",G2526,G2527",save="G2527",extra=["pupold"])
    if case=="restore":
        return reload_game("old",case,["goto 67 35 8900",*REWARD],"G2528","M130")
    if case=="refuse":
        return run(case,[*INTRO,"talkto 67 37","wait 11600",CHECK,*ASK],choice="1,0",save="G2526")
    if case=="leave":
        return reload_game("win",case,["talkto 59 37","wait 1720",CHECK,*SOUTH],"G1852",choice="1")
    if case=="again":
        return reload_game("leave",case,[*NORTH,*COLLECT],"G2527","M131")
    if case=="carry":
        return reload_game("collect",case,SOUTH,"G2527")
    if case=="return":
        return reload_game("carry",case,[*NEST,*REWARD],"G2528","M131")
    if case=="spot":
        return run(case,[*INTRO,*SPOT],61,31,"M132",FLAGS+",G2526",save="G1851")
    if case=="win":
        return reload_game("spot",case,WIN,"G1852")
    if case=="collect":
        return reload_game("win",case,[*COLLECT,"shot pup_collect_hood"],"G2527")
    if case=="reward":
        return run(case,[*INTRO,*REWARD],flags=FLAGS+",G2526,G1851,G1852,G2527",save="G2528")
    if case in ("dusk","late","midnight","early","goodnight"):
        hour = dict(dusk=13,late=21,midnight=1,early=16,goodnight=19)[case]
        choice = dict(early="1",goodnight="0,1").get(case,"0,0")
        return run(case,[*INTRO,"talkto 67 37","wait 10900",CHECK],
                   flags=FLAGS+",G2526,G1851,G1852,G2527,G2528,G2511",hour=hour,choice=choice)
    if case=="repeat":
        return reload_game("reward",case,["talkto 67 37","wait 3600",CHECK],mid="M130",choice="1")
    raise ValueError(case)


def verify(case,rows,log):
    begin,end=rows[0],rows[-1]
    checks=set(re.findall(r"\[BEAT\] (\w+)",log))
    for row in rows:
        mid,flags,track,at,x,z,money,herbs,pups,foes=row[:10]
        active,seen,won,carrying,done,road=map(int,flags)
        assert row[12]==begin[12] and row[14:]==begin[14:] == ["7","3","11","1"],row
        assert row[12]==("-P123-P100-P124" if case=="formation" else "-P100-P123-P124"),row
        seeing=bool(mid=="M132" and active and not carrying)
        expected=(6+carrying if mid=="M130" else int(seeing or carrying and not done))
        assert int(pups)==expected and int(foes)==(2 if seeing and not won else 0),row
        if not road:
            assert [at,x,z]==(["M132","29.5","18.5"] if active and not carrying else ["M130","33.5","18.5"]),row
    if case=="formation":
        assert end[1]=="111100" and {"arm","climb","hood"}<=checks
    if case=="escape":
        assert "[PUP-FLEE]" in log and "FORCE END" in log and "jump" in checks and "land" not in checks
        assert begin[1]==end[1]=="110000" and "VICTORY" not in log
    if case=="back":
        assert begin[1]==end[1]=="110000" and "jump" not in checks
    if case in ("optional","selected"):
        assert end[1]=="100001" and end[2]==("302" if case=="optional" else "271")
        if case=="optional":
            assert end[3:6]==["M132","29.5","18.5"]
    if case in ("tracked","other"):
        assert end[2]==("0" if case=="tracked" else "271")
    if case in ("refuse","accept"):
        assert end[1]=="100000" and {"six","again"}<=checks
        assert rows[-2][1]=="000000"
    if case in ("spot","path"):
        assert end[1]=="110000" and "ride" in checks and "M813" not in [r[0] for r in rows]
    if case=="win":
        assert begin[1]=="110000" and end[1]=="111000" and {"jump","land"}<=checks
        assert "Armoured Beetle" in log and "Mamushi Matriarch" in log and "VICTORY" in log
    elif case in ("again","leave","carry","collect","return"):
        assert "ARRIVE M813" not in log and "VICTORY" not in log and "jump" not in checks
        if case in ("leave","carry"):
            assert end[0]=="M131" and begin[1]==end[1]==("111000" if case=="leave" else "111100")
        if case in ("again","collect"):
            assert begin[1]=="111000" and end[1]=="111100" and {"arm","climb"}<=checks
        if case=="again":
            assert rows[1][0]=="M132" and rows[1][1]=="111000"
    if case in ("reward","return","restore","tracked","other"):
        assert {"home","ears","family"}<=checks
        assert end[1][3:]=="111" and end[0]=="M130"
        assert int(end[6])==int(begin[6])+800 and int(end[7])==int(begin[7])+2
        assert begin[13]=="-13-13-13" and end[13]=="-17-17-17" and log.count("Got 800 zeni.")==1
    elif case!="win":
        assert begin[6:8]==end[6:8] and begin[13]==end[13]
    if case in ("repeat","dusk","late","midnight","early","goodnight"):
        assert begin[1]==end[1]=="111111" and "Got 800 zeni." not in log
        assert "Small one asks every day" in log
        dates=[(int(d),float(h)) for d,h in re.findall(r"\[CLOCK\] (\d+) ([\d.]+)",log)]
        assert dates[0][0]==dates[-1][0],dates
        if case in ("dusk","midnight"):
            assert 18<=dates[-1][1]<18.33, dates
        else:
            assert abs(dates[0][1]-dates[-1][1])<.33,dates
        assert checks==(set() if case in ("early","repeat") else {"story","wave"} if case=="goodnight"
                        else {"story","play","bow"}),checks


def commands(obj):
    if isinstance(obj,list):
        for a in obj:
            yield from commands(a)
    if isinstance(obj,dict):
        if "cmd" in obj:
            yield obj
        for a in obj.values():
            yield from commands(a)


class DenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.variables=json.loads((PROJECT/"data/gvar.json").read_bytes())
        cls.home=cls.maps["M130"]["event"]["#91#"]
        cls.cave=cls.maps["M132"]["event"]["#92#"]

    def test_generation(self):
        import people_quests
        import gen_maps
        import stage_quests
        fresh=deepcopy(self.maps)
        people_quests.apply(fresh,gen_maps)
        for mid,eid in (("M130","#91#"),("M132","#92#")):
            self.assertEqual(fresh[mid]["event"][eid],self.maps[mid]["event"][eid])
            _,ev=gen_maps.make(mid)
            self.assertNotIn(eid,ev.ev)
            stage_quests.retain_coast(mid,ev.ev,self.maps[mid])
            self.assertEqual(ev.ev[eid],self.maps[mid]["event"][eid])
        mp={m:deepcopy(self.maps[m]) for m in ("M130","M132")}
        gv=deepcopy(self.variables)
        pup_den.apply(mp,gv)
        self.assertEqual(gv,self.variables)
        for key in mp:
            self.assertEqual(mp[key],self.maps[key])
        with self.assertRaises(ValueError):
            pup_den.flags({"G1851":{"name":"other"}})

    def test_original_payout(self):
        pages=self.home["page"]
        self.assertEqual(self.home["pos"],pup_den.FAMILY)
        self.assertEqual([v["lvar"] for v in pages[1]["reqs"]],["G054","G2525","G2526"])
        self.assertEqual([v["lvar"] for v in pages[3]["reqs"]],["G2527","G2528"])
        grants=[c for c in commands(pages) if c["cmd"]=="cmd_itemop"]
        self.assertEqual([(c["itemid"],c["num"]) for c in grants],[("N000",800),("I001",2)])
        self.assertNotIn("cmd_itemop",str(pages[4]))
        self.assertEqual(str(pages).count("peopleExp( 18)"),1)
        self.assertEqual(str(pages[4]).count("waitForSceneHour(18.)"),1)

    def test_rider(self):
        pg=self.cave["page"]
        self.assertEqual(self.cave["pos"],pup_den.RIDER)
        self.assertEqual([q["trigger"] for q in pg],[5,2,2])
        battle,=[c for c in commands(pg) if c["cmd"]=="cmd_battle1"]
        self.assertEqual((battle["mapid"],battle["gid"],battle["losefunc"]),("M132",5,0))
        fight=next(g for g in self.maps["M132"]["encount"] if g["gid"]==5)
        self.assertEqual([x["id"] for x in fight["enemies"]],["E615","E616"])
        self.assertTrue(fight["escape"])
        check=pg[1]["cmdblock"][0]["cmdblocks"][0][-1]
        self.assertEqual(check["reqs"],[pup_den.flag("RESULT",1)])
        self.assertEqual(check["cmdblocks"][0][0],pup_den.setv("G1852"))
        self.assertNotIn("G2527",str(check))
        self.assertNotIn("cmd_battle1",str(pg[2]))
        for n,key in enumerate(("G1851","G1852","G2527")):
            self.assertEqual([c for c in commands(pg[n]) if c.get("lvar")==key],[pup_den.setv(key)])
        for page in pg[1:]:
            self.assertEqual(page["cmdblock"][0]["cmdblocks"][1],[])


if __name__=="__main__":
    if "--engine" in sys.argv:
        engine(sys.argv[2])
    else:
        unittest.main()
