"""The west wing. --engine all in order.

before entry examine ruling settled direct aisle guards corridor party known debate pending restored hearing before_dinner
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import sorrow_banner as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def read_result(case):
    log=(OUT/("trophies_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[BANNER\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE="G489,G490,G491,G493,G060=3,G1227=51"
def run(case, steps, x=52, z=31, start="M511", flags=BASE, save=None,
        extra=(), choice="0,1", party="", hour=15, lead="P103", lv="30"):
    import playbot
    name = "trophies_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("trophies_" + uuid.uuid4().hex + ".bin")
    args = ["bannertrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"bannersave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=355)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[BANNER-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M511", choice="1", extras=()):

    import playbot
    payload = (OUT / ("trophies_" + seed) / "state.bin").read_bytes()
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



READY=BASE+",G495,G496,G1227=385"
START=["wait 2360",CHECK,"shot @name_arrive"]
WALL=["goto 28 46 8100",*action(28,48,6410),"shot @name_wall"]
ANSWER=["goto 30 43 9400",*action(32,43,8310),"shot @name_ruling"]
OUTBOUND=["goto 30 39 9400","goto 30 34 7700","goto 39 34 9900","goto 50 27 8900",
          "goto 52 7 12900","untilmap M563 23500","wait 1790",CHECK]
INBOUND=["goto 74 39 8900","untilmap M511 26100","wait 1950",CHECK,
         "goto 49 28 12200","goto 41 34 9700","goto 30 34 9200","goto 30 40 7100"]
HOST=["goto 30 39 7700","goto 30 34 7200","goto 40 34 9400",
      "goto 49 31 9400","talkto 52 34","wait 5700",CHECK]
DAIS=["goto 41 36 8200","goto 41 49 11000","goto 52 49 8800","wait 720",CHECK,
      "shot @name_dais","goto 55 49 7500","goto 55 28 11300"]


def engine(case):
    if case=="before":
        return run(case,[*START,*WALL],28,40)
    if case=="entry":
        return run(case,[*START,"goto 28 35 12000","goto 28 42 9400","wait 4230",CHECK,
                        "shot @name_looked"],40,35,flags=READY,save=case)
    if case=="examine":
        return reload_game("entry",case,WALL,save=case)
    if case=="ruling":
        return reload_game("examine",case,ANSWER,save=case)
    if case=="direct":
        return run(case,[*START,*WALL,*ANSWER],30,46,flags=READY,hour=23)
    if case=="settled":
        return reload_game("ruling",case,[*WALL,*HOST],choice="0")
    if case=="aisle":
        return reload_game("entry",case,[*OUTBOUND,*INBOUND,*WALL])
    if case=="guards":
        return reload_game("examine",case,[*OUTBOUND[:3],*DAIS,*OUTBOUND[3:]],save=case)
    if case=="corridor":
        return reload_game("guards",case,[*INBOUND,*WALL,*ANSWER],mid="M563")
    if case=="party":
        return run(case,[*START,*WALL,*ANSWER],30,46,flags=READY+",G293=7,G294=2",
                   lead="P132",party="P103,P130",hour=43)
    if case=="known":
        return run(case,[*START,*WALL,"goto 30 40 9900",*OUTBOUND[1:3],*DAIS],
                   28,42,flags=BASE+",G495,G496,G497,G499,G498,G1227=49")
    if case=="debate":
        return run(case,[*START,*WALL,*HOST],28,42,flags=BASE+",G495,G496,G497",
                   hour=23,choice="0,1")
    if case in ("pending","restored"):
        seed="examine" if case=="pending" else "ruling"
        steps=["warp M513 28 44","wait 2670",CHECK,"shot @name_reader",*action(28,46,3200)]
        return reload_game(seed,case,steps)
    if case=="hearing":
        return run(case,[*START,*action(28,46,3150)],28,44,"M513",
                   BASE+",G495,G496,G497,G498,G499,G500,G502,G501,G1789=4,G1791=32,G1227=379",hour=32)
    if case=="before_dinner":
        return run(case,[*START,*action(28,46,3150)],28,44,"M513",BASE,hour=19)
    raise KeyError(case)


def verify(case,rows,log):
    phases={"before":"00","entry":"01","examine":"12","ruling":"20","settled":"000",
            "direct":"020","aisle":"1112","guards":"222","corridor":"2220",
            "party":"020","known":"000","debate":"000","pending":"222",
            "restored":"000","hearing":"00","before_dinner":"00"}
    assert all(len(r)==16 for r in rows)
    assert "".join(r[1] for r in rows)==phases[case],(case,rows)
    expected={"aisle":"M511 M563 M511 M511","guards":"M511 M511 M563",
              "corridor":"M563 M511 M511 M511","pending":"M511 M513 M513",
              "restored":"M511 M513 M513","hearing":"M513 M513","before_dinner":"M513 M513"}
    if case in expected: assert [r[0] for r in rows]==expected[case].split()
    team=re.findall(r"\[BANNER-TEAM\] (.*)",log)
    assert len(team)==len(rows) and len(set(team))==1,team
    multi=case=="party"
    assert team[0].split()[0]==("-P132-P103-P130" if multi else "-P103")
    snapshots=iter(re.findall(r"\[BANNER-HALL\] (.*)\n((?:\[BANNER-POS\] .*\n)*)",log))
    entries=iter(re.findall(r"\[BANNER-JOURNAL\] (.*)",log))
    ruled=case in ("direct","party","ruling","corridor")
    theft=case in ("direct","party","examine","aisle")
    for index,r in enumerate(rows):
        mid,step,honor,item,dinner,done,name,obj,goal,x,z,px,pz,h,hire,chosen=r
        before=case in ("before","before_dinner")
        complete=case in ("settled","known","debate","restored","hearing") or (ruled and index==len(rows)-1)
        known=case in ("known","hearing")
        n=int(step)
        assert dinner==chosen==str(int(not before))
        assert (honor,item,hire)==("3","0","7" if multi else "0")
        assert done==str(int(complete)) and name==str(int(known)),r
        assert 0.<=float(h)-float(rows[0][13])<.35,r
        text=next(entries)
        if n in (1,2):
            assert int(obj)==389+n and text==story.OBJECTIVES[n-1],(r,text)
        if not before and not complete:
            assert (goal,float(x),float(z))==tuple(list(story.markers())[n][:3]),r
        elif case=="known":
            assert r[7:11]==["49","M255","40.5","11.0"],r
        elif case=="settled" and index==len(rows)-1:
            assert r[7:11]==["386","M511","24.0","22.0"],r
        elif case=="hearing":
            assert r[7:11]==["379","M511","26.0","10.5"],r
        else:
            assert r[7:11]==["51","M511","26.0","17.0"],r
        if mid!="M511": continue
        state,raw=next(snapshots)
        # The original greeting variants are still exclusive. In the passage
        # Toturi is #122 and neither of the two dais actors may be present.
        present=[n>0,not complete and not before,n==2,n!=2 and not known,known,True,before]
        assert state==" ".join(str(int(v)) for v in present),(state,r)
        actual={int(a):[float(x),float(y),float(z)] for a,x,y,z in
                re.findall(r"\[BANNER-POS\] (\d+) (\S+) (\S+) (\S+)",raw)}
        for actor,exists in zip((120,121,122,12,13),present):
            if not exists: assert actor not in actual
            elif actor in actual or float(pz)>9.:
                if actor in (12,13):
                    assert actual[actor]==[26.,5.5,27.],actual
                else:
                    _,tx,tz=story.CAST[actor]
                    assert actual[actor]==[tx*.5,5.,tz*.5],actual
    assert next(snapshots,None) is None
    assert log.count("MSG : The Hall of Akodo, the keep's west wing.")==int(theft)
    assert log.count("MSG : Every eye goes to the one Crane")==int(theft)
    assert log.count("MSG Lion general: The Crane spy! Arrest her!")==int(ruled)
    assert log.count("MSG Akodo Toturi: Not without proof.")==int(ruled)
    if case in ("settled","debate","known"):
        assert log.count("Trophies: Crane, mostly. A bare wall")==1
    if case=="before": assert "Trophies: Crane, mostly. Then Scorpion." in log
    if case=="debate": assert "Come back later." in log
    if case in ("pending","restored","hearing","before_dinner"):
        visible=case in ("restored","before_dinner")
        state=re.findall(r"\[BANNER-LIBRARY\] (.*)",log)
        assert state==(["1 1 0"] if visible else ["0 0 4" if case=="hearing" else "0 0 0"])*2,state
        assert ("MSG : I'm only reading. Is that a crime here?" in log)==visible
    shots=re.findall(r"\[BANNER-BEAT\] (\S+) \d+ (\d)",log)
    assert all(lead==str(int(not multi)) for beat,lead in shots)
    if multi: assert '[BANNER-SHIZUE] 13.88 21.60 0' in log
    seen=[beat for beat,lead in shots]
    if case=="entry": assert "approach" in seen
    if theft: assert "display" in seen and "atsuko" in seen
    if ruled:
        assert seen[-5:]==["general","arrive2","toturi","bow","withdraw"],shots
        bodies={(s,int(n)):list(map(float,(x,y,z))) for s,n,x,y,z in
                re.findall(r"\[BANNER-BODY\] (\S+) (\d+) (\S+) (\S+) (\S+)",log)}
        assert bodies["general",120]==[17.5,5.,22.5]
        assert bodies["general",121]==[16.64,5.,21.91]
        assert bodies["general",122]==[17.5,5.,18.]
        assert 19.<bodies["arrive2",122][2]<22.65
        assert bodies["toturi",122]==[15.45,5.,22.65]
        assert bodies["withdraw",121][2]<20. and bodies["withdraw",122][2]<20.


def commands(data):
    if isinstance(data,dict):
        if "cmd" in data: yield data
        for c in data.values(): yield from commands(c)
    elif isinstance(data,list):
        for c in data: yield from commands(c)


class Banner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={m:data[m] for m in ("M511","M513")}
        cls.gvars=json.loads((PROJECT/"data/gvar.json").read_bytes())
        cls.hall=cls.maps["M511"]["event"]
        cls.entry=cls.hall["#17#"]["page"][0]
        cls.wall=cls.hall["#18#"]["page"]
        cls.general=cls.hall["#121#"]["page"][1]

    def test_regeneration(self):
        import gen_maps,history_dinner,stage_quests
        maps,g=deepcopy(self.maps),deepcopy(self.gvars)
        for _ in range(2):
            history_dinner.apply(maps,g)
            story.apply(maps,g)
        self.assertEqual(maps,self.maps)
        self.assertEqual(g,self.gvars)
        with self.assertRaises(ValueError): story.apply(maps,{story.STEP:{}})
        for mid,ids in [("M511",(12,13,*story.WING)),("M513",(11,))]:
            _,fresh=gen_maps.make(mid)
            stage_quests.retain_coast(mid,fresh.ev,maps[mid])
            data={**maps,mid:{"event":fresh.ev}}
            history_dinner.apply(data,g)
            story.apply(data,g)
            for n in ids:
                k=f"#{n}#"
                self.assertEqual(fresh.ev[k],maps[mid]["event"][k])
            if mid=="M511":
                for n in story.WING:
                    k=f"#{n}#"
                    broken=deepcopy(maps)
                    del broken[mid]["event"][k]
                    with self.assertRaises(ValueError): story.apply(broken,g)
                    wrong=deepcopy(fresh.ev)
                    for j in story.CAST: del wrong[f"#{j}#"]
                    wrong[k]={}
                    with self.assertRaises(ValueError): story.retain(wrong,maps[mid])

    def test_trigger_and_chest(self):
        f=story.flag
        branch=self.entry["cmdblock"][0]
        self.assertEqual(branch["reqs"],story.ACTIVE)
        self.assertEqual(self.entry["trigger"],5)
        self.assertEqual(branch["cmdblocks"][0][0]["reqs"],[f(story.STEP,0)])
        self.assertIn(story.obj(390),list(commands(self.entry)))
        self.assertTrue(all(pg["trigger"]==1 for pg in self.wall))
        self.assertEqual(self.wall[0]["cmdblock"][-1]["text"],"Trophies: Crane, mostly. Then Scorpion.")
        self.assertEqual(self.wall[1]["reqs"],[f("G497")])
        self.assertIn("A bare wall",self.wall[1]["cmdblock"][-1]["text"])
        self.assertEqual(self.wall[2]["reqs"],story.ACTIVE+[f(story.STEP,2,"<")])
        self.assertEqual(self.wall[3]["reqs"],story.ACTIVE+[f(story.STEP,2)])
        self.assertIn(story.obj(391),self.wall[2]["cmdblock"])
        self.assertEqual(self.general["reqs"],story.ACTIVE+[f(story.STEP,2)])
        all_cmd=list(commands([self.entry,self.wall,self.general]))
        self.assertFalse(any(c.get("cmd") in ("cmd_itemop","cmd_memberop") or c.get("lvar") in
                             ("G495","G496","G499","G060") for c in all_cmd))
        self.assertEqual(all_cmd.count(story.setv("G497")),1)
        lines=[(c["name"],c["text"]) for c in all_cmd if c.get("name")]
        self.assertEqual(lines,[("Lion general","The Crane spy! Arrest her!"),
                                ("Akodo Toturi","Not without proof.")])
        self.assertEqual(self.general["cmdblock"][-4:-1],
                         [story.setv("G497"),story.setv(story.STEP,0),story.obj(51)])

    def test_cast_and_compass(self):
        f=story.flag
        self.assertEqual(self.hall["#120#"]["mdlid"],"EP315")
        self.assertEqual(self.hall["#121#"]["mdlid"],"EP1148")
        self.assertEqual(self.hall["#122#"]["mdlid"],"EP313")
        self.assertIn(f(story.STEP,1,">="),self.hall["#120#"]["page"][0]["reqs"])
        self.assertEqual(self.hall["#122#"]["page"][0]["reqs"],story.ACTIVE+[f(story.STEP,2)])
        for n in (12,13):
            self.assertEqual(self.hall[f"#{n}#"]["reqs0"],
                         [f("G499",n==13),f("G1789",3,"!="),f("G1789",4,"!="),f(story.STEP,2,"!=")])
        self.assertEqual(self.maps["M513"]["event"]["#11#"]["reqs0"],
                         [f("G504",False),f("G1789",4,"<"),f(story.STEP,0)])
        body=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        for row in story.markers(): self.assertEqual(body.count(json.dumps(row)),1)
        self.assertEqual(body.count('"G1798"'),3)


if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(case)
    elif sys.argv[1:2]==["--verify"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(case)
    else: unittest.main()
