"""Sea shrine and jetty. --engine all in order, then --verify all.
pray wait late noon decline bless take done crew old locked
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import coast_tide as story
from test_camellia_dawn import BASE as COAST, commands

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def read_result(case):
    log=(OUT/("tide_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[TIDE\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE=COAST+",G701,G1924,G1227=255"
RIDER=BASE+",G1920,G1925,G1227=256"


def run(case, steps, x=42, z=17, start="M297", flags=BASE, save=None,
        extra=(), choice="1", party="", hour=22.48, lead="P104", lv="51"):
    import playbot
    name = "tide_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("tide_" + uuid.uuid4().hex + ".bin")
    args = ["tidetrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"tidesave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=315)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[TIDE-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def fixture(seed):
    if seed=="east": return (OUT / "camellia_east" / "state.bin").read_bytes()
    return (OUT / ("tide_" + seed) / "state.bin").read_bytes()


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


def aim(x,z,key):
    return [f"face {x} {z}","wait 475",CHECK,"shot @name_"+key,
            "hold z 109","wait 1510","untilmap M297 22500","wait 950",CHECK]


START=["wait 6900",CHECK]
JETTY=aim(109,12.5,"jetty")
BOX=["goto 108 8 8100",*aim(110,8,"box")]
ALTAR=aim(93,25,"shrine")
COUNCIL=aim(90,21,"road")
OUTWARD=["goto 108 6 9300","face 108 1","wait 220","hold down 1180","untilmap M638 17000","wait 1880",CHECK,"shot @name_ward"]
INWARD=["goto 74 74 13400","hold up 1100","untilmap M297 19500","wait 2150",CHECK,"shot @name_back"]
SPIRIT=["goto 106.5 12.5 10600",*JETTY]


def engine(case):
    if case=="pray":
        return run(case,[*START,*ALTAR,"shot @name_end_prayer",*ALTAR,*ALTAR,*ALTAR,
            "goto 90 18 11300",*COUNCIL,"shot @name_clear"],92,22.7,flags=RIDER+",G293=7,G294=2",
            party="P133,P100",choice="0,0,1,2",hour=12.26)
    if case=="decline":
        return reload_game("east",case,[*SPIRIT,*OUTWARD],choice="1",save=case)
    if case=="bless":
        return reload_game("decline",case,[*INWARD,"goto 108 12.4 13000",
                   *JETTY,"shot @name_hint",*OUTWARD],mid="M638",choice="0",save=case)
    if case=="take":
        return reload_game("bless",case,[*INWARD,*BOX,*aim(110,8,"after"),*OUTWARD],mid="M638",save=case)
    if case=="done":
        return reload_game("take",case,[*INWARD,"goto 108 12.4 12600",*JETTY,
            "goto 105.65 9.34 8200","face 106 8","wait 370","hold z 115","until G1920 23000","untilmap M297","wait 870",CHECK],mid="M638")
    if case=="crew":
        return run(case,[*START,*JETTY,*BOX,"shot @name_done"],106.5,12.5,
               flags=BASE+",G293=7,G294=2",lead="P132",party="P104,P131",choice="0",hour=7.2,extra=["item A139x1"])
    if case=="wait":
        return run(case,[*START,*COUNCIL,"shot @name_wait"],90,18,flags=RIDER,
                choice="0",hour=8.81)
    if case=="late":
        return run(case,[*START,*COUNCIL,"goto 87 18 6900","goto 87 14.3 6100","goto 77 14.3 13500","goto 77 22.5 9800",
              "hold up 988","untilmap M941 21000","wait 1750",CHECK],90,18,flags=RIDER,
              choice="1",hour=17.2,save=case)
    if case=="noon":
        return reload_game("late",case,["goto 16 9.5 8900","hold down 1050","untilmap M297 24500",
            "wait 1980",CHECK,"hold down 920","goto 77 14.3 11100","goto 87 14.3 13200","goto 87 18 6400","goto 90 18 7200",*COUNCIL],
            mid="M941",choice="0")
    if case=="old":
        return run(case,[*START,*JETTY,*BOX,"shot @name_empty"],106.5,12.5,
               flags=BASE+",G699,G700",extra=["item A139x1"],hour=7.21)
    if case=="locked":
        return run(case,[*START,*BOX,"shot @name_lashed"],108,9.21,hour=10)
    raise KeyError(case)


class CoastTide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene=json.loads((PROJECT/"data/map.json").read_bytes())["M297"]
        cls.t=cls.scene["event"]
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_rebuild(self):
        import gen_maps, stage_quests
        base=deepcopy(self.scene)
        gv=deepcopy(self.gv)
        story.apply({"M297":base},gv)
        self.assertEqual((base,gv),(self.scene,self.gv))
        raw=gen_maps.make("M297")[1].ev
        fresh=deepcopy(raw)
        stage_quests.retain_coast("M297",fresh,self.scene)
        for n in (7,14,15,137,138,139,140,146,147,148):
            self.assertEqual(fresh[f"#{n}#"],self.t[f"#{n}#"])
        self.assertEqual(raw["#131#"],fresh["#131#"])
        raw["#148#"]=raw["#1#"]
        self.assertRaises(ValueError,story.retain,"M297",raw,self.scene)
        gv["G1754"]["name"]="occupied"
        self.assertRaises(ValueError,story.apply,{"M297":base},gv)

    def test_source(self):
        from hashlib import sha256
        sites=[self.t[f"#{i}#"] for i in (7,15,138,148)]
        lines=sorted(json.dumps(c,sort_keys=True) for c in commands(sites)
                     if c["cmd"]=="cmd_showmsg" and c["text"]!=story.HINT
                     and not c["text"].startswith("Make room in your pack"))
        # All twelve original performances including mood, UI key and speaker.
        self.assertEqual(len(lines),12)
        self.assertEqual(sha256(json.dumps(lines).encode()).hexdigest(),
                         "f42be5d279b9cb1e0f4c242178289dc47e2beefb0e16fa9e77bd8976cf8fd131")
        prayer,sailor,rider=[c for c in commands(sites) if c["cmd"]=="cmd_choices"]
        self.assertEqual([prayer[f"text{i}"] for i in range(3)],[
            "Pray. (Draw out fresh Taint)","Meditate. (Restore MP)","Leave."])
        self.assertEqual((sailor["text0"],sailor["text1"]),("Bless him.","Leave him."))
        self.assertEqual((rider["text0"],rider["text1"]),("Wait for the Council rider until noon.","Come back later."))
        self.assertEqual([c["cmdblocks"][-1] for c in [prayer,sailor,rider]],[[],[],[]])
        self.assertEqual(self.t["#15#"]["mdl"]["r"],[0,1.,0,.16,1.,.60])
        self.assertEqual(self.t["#7#"]["mdl"]["r"],[0,1.,0,.70,1.,.40])

    def test_reward(self):
        e=self.t["#148#"]
        self.assertEqual(e["pos"],[109,4,8,2])
        for req in [e["reqs0"],e["page"][0]["reqs"],e["page"][0]["cmdblock"][0]["reqs"]]:
            self.assertEqual(req,[story.flag("G1754"),story.flag("G699"),story.flag("G700",False)])
        items=[(k,c["num"]) for k,v in self.t.items() for c in commands(v) if c.get("itemid")=="A139"]
        self.assertEqual(items,[("#148#",1)])
        claim=e["page"][0]["cmdblock"][0]["cmdblocks"][0]
        self.assertIn("countItems",claim[-4]["code"])
        self.assertIn("> ::Rokugan.tideCount",claim[-2]["code"])
        self.assertEqual(claim[-1]["cmdblocks"][0][:2],[story.setv("G700"),story.setv("G1754",False)])
        self.assertFalse(any(c.get("lvar") for c in commands(claim[-1]["cmdblocks"][1])))
        for n in (7,15,148):
            self.assertFalse(any(c.get("lvar")=="G1227" for c in commands(self.t[f"#{n}#"])))

    def test_messenger(self):
        event=self.t["#138#"]
        self.assertEqual(event["mdl"]["r"],[0,1.,0,.45,1.,.61])
        self.assertEqual(self.t["#139#"]["mdlid"],"EP504")
        self.assertEqual(self.t["#139#"]["reqs0"],[*event["reqs0"],story.flag("G1922")])
        pages=event["page"][0]["cmdblock"]
        self.assertIn("h >= 12.0 && h < 17.0",pages[0]["code"])
        delivery=pages[-1]["cmdblocks"][0]
        self.assertIn("sceneWalk( 139",delivery[2]["code"])
        self.assertIn("seal",delivery[6]["code"])
        self.assertIn("accept",delivery[9]["code"])
        self.assertEqual(delivery[12:14],[story.setv("G1921"),story.setv("G1922",False)])
        self.assertEqual((delivery[-1]["lvar"],delivery[-1]["rvar"]),("G1227",257))


def verify(case,rows,log):
    assert all(len(r)==20 for r in rows)
    for txt in ("compile error","BOT jump","missing scene actor","EventRunner ERROR","BOT NOT"):
        assert txt not in log,(case,txt)
    teams=re.findall(r"\[TIDE-TEAM\] (.*)",log)
    assert len(teams)==len(rows) and len(set(teams))==1,(case,teams)
    ids=[m.split("+")[0] for m in teams[0].split()]
    assert ids=={"crew":["P132","P104","P131"],"pray":["P104","P133","P100"]}.get(case,["P104"])
    if case in ("noon","decline","bless","take","done"):
        assert "LOADSAVE done on "+rows[0][0] in log
    if case in ("late","decline","bless","take"):
        assert "[TIDE-SAVE] "+rows[-1][0] in log
    trips={"decline":["M297","M638"],"bless":["M638","M297","M638"],
           "take":["M638","M297","M638"],"done":["M638","M297"],
           "late":["M297","M941"],"noon":["M941","M297"]}
    maps=[r[0] for i,r in enumerate(rows) if not i or rows[i-1][0]!=r[0]]
    assert maps==trips.get(case,["M297"]),(case,maps)
    visits=re.findall(r"\[TIDE-RESET\] (.*)",log)
    for v in visits: assert v=="1 0 0 0 0",(case,v)
    summons=case in ("pray","wait","noon")
    if case=="pray":
        assert len(visits)==len(rows)==11
        assert re.findall(r"\[TIDE-CHECK\] \*custom-(\d+)",log)==["7"]*9+["138"]
        assert log.count("The sea shrine. The storm")==4
        assert log.count("The offering water clouds over")==log.count("The water stays clear.")==1
        assert log.count("Haruki kneels.")==log.count("CHOICE 2: Leave.")==1
        assert list(map(int,[r[11] for r in rows]))==[3,3]+[0]*9
        assert all(int(r[12])>0 for r in rows[:6]) and all(r[12]=="0" for r in rows[6:])
    for i,r in enumerate(rows):
        last=i==len(rows)-1
        assert r[9:11]==(["7","2"] if case in ("crew","pray") else ["0","0"])
        # The distant jetty actor has not spawned at the west shop threshold.
        if case=="noon" and i==1:
            assert r[18:20]==["38.50","11.00"]
        else:
            assert int(r[13])==int(r[0]=="M297" and r[1]=="0" and r[2]=="0"),(case,r)
        if i: assert float(r[17])>=float(rows[i-1][17]),(case,r)
        if case in ("wait","noon") and last:
            hour=float(r[17])
            expected=12. if case=="wait" else 36.
            assert expected<=hour<expected+.15,(case,r)
        elif i: assert float(r[17])-float(rows[i-1][17])<.4,(case,r)
        if summons or case=="late":
            reached=summons and last
            assert r[5:9]==(["1","1","1","257"] if reached else ["1","1","0","256"]),r
            assert r[14:17]==(["M940","6.00","5.50"] if reached else ["M297","45.00","10.50"]),r
        elif case=="done" and last:
            assert r[5:9]==["1","0","0","259"] and r[14:17]==["M297","47.00","11.00"]
        else:
            assert r[5:9]==["0","0","0","255"] and r[14:17]==["M297","53.00","4.00"]
        claimed=case in ("done","old") or (case=="take" and i>=3) or (case=="crew" and last)
        blessed=claimed or case=="take" or (case=="bless" and i>=3) or (case=="crew" and i>=2)
        assert list(map(int,r[1:5]))==[int(blessed),int(claimed),int(blessed and not claimed),
                                      int(claimed)+int(case=="crew")],r
    for cue,active in [
        ("The rider holds out a sealed summons.",summons),
        ("CHOICE 0: Wait for the Council rider until noon.",case in ("wait","noon")),
        ("CHOICE 1: Come back later.",case=="late"),
        ("CHOICE 1: Leave him.",case=="decline"),
        ("Show me where you're going, sailor.",case in ("crew","bless")),
        ("The drowned sailor walks out",case in ("crew","bless")),
        ("Got an Orochi Scale.",case in ("crew","take")),
        ("The jetty. Just rain now.",case in ("done","old")),
        ("MSG Isawa Mieko: I remember their faces now.",case=="done")]:
        assert log.count(cue)==int(active),(case,cue)
    beats=[]
    if case=="pray":beats+=["wind956","cloud1610","cloud2550","clear1740","listen2070"]
    if case=="locked":
        assert "[TIDE-CHECK] *custom-148" not in log and "MSG : The jetty" not in log
    if case in ("crew","take"): assert "[TIDE-CHECK] *custom-148" in log
    assert log.count("MSG : "+story.HINT)==int(case in ("crew","bless"))
    if summons:beats+=["approach925","seal1180","accept802"]
    if case in ("crew","bless","decline"):beats.append("ghost733")
    if case in ("crew","bless"):beats+=["bless904","walk1270","point1600","fade946"]
    if case in ("crew","take"):beats+=["reach1040","reach1940","open1190"]
    seen=[b.split() for b in re.findall(r"\[TIDE-BEAT\] (.*)",log)]
    assert [b[0] for b in seen]==beats,(case,seen)
    for key,mist,letter,man,scale,rope,rider in seen:
        assert bool(int(mist))==(key=="cloud1610")
        assert bool(int(letter))==bool(int(rider))==(key in ("seal1180","accept802"))
        assert bool(int(man))==(key in ("ghost733","bless904","walk1270","point1600"))
        assert bool(int(scale))==(key=="open1190")
        assert bool(int(rope))==(key not in ("reach1940","open1190"))


if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(case)
    elif sys.argv[1:2]==["--verify"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(case)
    else: unittest.main()
