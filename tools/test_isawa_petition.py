"""Walk from the petition mat to the keep steps. --engine all in order.

invite record descent atgate done lunch early wait old party court gate staff late lodging locked atmat garden return shift upper
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import isawa_petition as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def read_result(case):
    log=(OUT/("petition_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[COUNCIL\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE="G630,G651,G650=6,G652,G653,G654,G655,G658,G660,G1227=240"
def run(case, steps, x=52, z=40, start="M519", flags=BASE, save=None,
        extra=(), choice="0,1", party="", hour=15, lead="P104", lv="43"):
    import playbot
    name = "petition_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("petition_" + uuid.uuid4().hex + ".bin")
    args = ["petitiontrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"petitionsave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=355)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[COUNCIL-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M519", choice="1", extras=()):

    import playbot
    payload = (OUT / ("petition_" + seed) / "state.bin").read_bytes()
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



START=["wait 1630",CHECK,"shot @name_arrive"]
ASK=["goto 52 48 10700","wait 6920",CHECK,"shot @name_asked"]
REG=["goto 46 46 9900",*action(44,46,7200),"shot @name_out"]
YORIKI=["goto 74 31.5 9300",*action(76,33.5,9300),"shot @name_done"]


TO_DOWN=["goto 50 41 9400","goto 52 33 10100","goto 13 33 17000"]
WALK_DOWN=["goto 91 33 12500","goto 13 33 27000"]
RETURN=["goto 91 40 12000","goto 91 58 13000","untilmap M519 28400","wait 1700",CHECK,
        "goto 13 33 12000","goto 51 33 15000","goto 51 40 9000"]
EXIT=["goto 91 33 12400","goto 52 33 16300","goto 52 7 15500","untilmap M574 26500","wait 1910",CHECK,
      "shot @name_landing","goto 74 30 10500","wait 780",CHECK]
LATE=BASE+",G1799=2,G1227=393"
MET=BASE+",G662,G1227=79"


def floor(n):
    return ["goto 13 10 12900",f"untilmap M{n} 25400","wait 1830",CHECK,"shot @name_"+str(n)]


DESCENT=[*TO_DOWN,*floor(518),*WALK_DOWN,*floor(517),*WALK_DOWN,*floor(516),*EXIT]


def engine(case):
    # Aim beyond the half-cell exits. The bot can stop short of a trigger center.
    if case=="garden": return reload_game("descent",case,["goto 74 1 17400","untilmap M571 25800","wait 1680",CHECK,
        "shot @name_garden"],mid="M574",save=case)
    if case=="return": return reload_game("garden",case,["goto 74 79 9500","untilmap M574 26400","wait 2230",CHECK,
        "goto 74 27 15800","shot @name_stair",*YORIKI],mid="M571")
    if case=="descent": return reload_game("record",case,DESCENT,save=case)
    if case=="court": return reload_game("invite",case,[*TO_DOWN,*floor(518),*RETURN,*ASK,*REG])
    if case=="gate": return reload_game("descent",case,["goto 74 39 12500","untilmap M516 27500","wait 1920",CHECK,
        "goto 52 7 12500","untilmap M574 27100","wait 1830",CHECK,"goto 74 29 13800",*YORIKI],mid="M574")
    if case=="upper": return reload_game("descent",case,["goto 74.5 34.7 11300","wait 770",
        "shot @name_tread",*action(76,33.5,9300)],mid="M574")
    if case=="atgate": return reload_game("descent",case,YORIKI,mid="M574",save=case)
    if case=="done": return reload_game("atgate",case,[*YORIKI,"shot @name_empty"],mid="M574")
    if case=="early": return run(case,[*START,*ASK],flags="G630,G651,G1227=81")
    if case=="wait": return run(case,[*START,*YORIKI],74,27,"M574",BASE)
    if case=="old": return run(case,[*START,*ASK,*REG],flags=MET)
    if case=="staff": return run(case,[*START,*YORIKI],74,27,"M574",LATE+",G293=7,G294=2",lead="P132",party="P104,P130",hour=44)
    if case=="shift": return run(case,[*START,*ASK,*REG],hour=35,party="P131",flags=BASE+",G661")
    if case=="late": return run(case,[*START,*ASK,*REG],flags=LATE)
    if case=="lodging": return run(case,[*START,"goto 76 21 10300",*action(76,23,11500)],76,17,"M288",MET,choice="1")
    if case=="locked": return run(case,[*START,"goto 76 21 10300",*action(76,23,3500)],76,17,"M288",LATE)
    if case=="atmat": return run(case,["wait 8310",CHECK],52,48,flags=BASE)
    if case=="invite": return run(case,[*START,*ASK],save=case)
    if case=="record": return reload_game("invite",case,REG,save=case)
    if case=="lunch": return run(case,[*START,*YORIKI],74,27,"M574",BASE+",G1799=2,G1227=393",save=case)
    if case=="party": return run(case,[*START,*ASK,*REG],lead="P132",party="P104,P130",flags=BASE+",G293=7,G294=2")
    raise KeyError(case)



def verify(case,rows,log):
    stages = dict(invite="01",record="12",descent="222222",lunch="20",upper="20",atgate="20",done="00",court="11112",
                  early="00",wait="00",old="000",late="222",shift="012",party="012",staff="20",gate="2220",
                  garden="22",**{"return":"220"},lodging="00",locked="22",atmat="1")
    assert "".join(row[1] for row in rows)==stages[case],(case,rows)
    maps={"descent":"M519 M518 M517 M516 M574 M574", "court":"M519 M518 M519 M519 M519",
          "gate":"M574 M516 M574 M574","garden":"M574 M571","return":"M571 M574 M574"}
    if case in maps: assert [row[0] for row in rows]==maps[case].split(),rows
    team=re.findall(r"\[COUNCIL-TEAM\] (.*)",log)
    assert len(team)==len(rows) and len(set(team))==1,team
    party=case in ("party","staff")
    assert team[0].split()[0]==("-P132-P104-P130" if party else "-P104-P131" if case=="shift" else "-P104")
    journal=re.findall(r"\[COUNCIL-JOURNAL\] (.*)",log)
    assert len(journal)==len(rows),journal
    hear=case in ("invite","party","atmat","shift")
    sign=case in ("record","party","court","shift")
    lunch=case in ("atgate","upper","lunch","staff","gate","return")
    for i,r in enumerate(rows):
        mid,step,offered,extra,met,house,obj,goal,x,z,px,pz,h,hire,cast=r
        n=int(step)
        complete=case in ("done","old","lodging") or (lunch and i==len(rows)-1)
        assert met==str(int(complete)),r
        assert house==str(int(case=="lodging" and i==1))
        assert extra==str(int(case=="shift")) and offered==str(int(case!="early")) and hire==("7" if party else "0")
        assert 0.<=float(h)-float(rows[0][12])<.36,r
        if mid=="M519": assert cast==("-000001" if complete or n==2 else "-111111"),r
        if mid=="M574": assert cast==("-1" if n==2 else "-0"),r
        if mid=="M288": assert cast==("-1" if complete else "-0"),r
        if case=="early":
            assert obj=="81"
        elif house=="1":
            assert obj=="80"
        elif complete:
            assert (obj,goal,float(x),float(z))==("79","M288",38.,11.5),r
        else:
            assert (goal,float(x),float(z))==tuple(list(story.markers())[n][:3]),r
            assert int(obj)==(240,392,393)[n],r
            if n: assert journal[i]==story.OBJECTIVES[n-1],journal[i]
    if case=="descent":
        assert float(rows[-2][11])>=18. and float(rows[-1][11])<16.
    if case=="lodging": assert "Reflective Pool" in log
    if case=="locked": assert "Doji Hayato's lodging." in log and "Reflective Pool" not in log
    if case=="late": assert log.count(story.OBJECTIVES[1])>=1
    if case in ("record","court","descent","gate","garden","return","atgate","upper","done"):
        assert "LOADSAVE done on " in log
    assert log.count("MSG Isawa Rujo: Who is this?")==int(hear)
    assert log.count("MSG Council Clerk: An acolyte, Master.")==int(sign)
    assert log.count("MSG Doji Hayato: The Masters say it's dirt.")==int(lunch)
    assert log.count("MSG Doji Hayato: ...Show me the circle.")==int(lunch)
    shots={}
    for shot in re.findall(r"\[COUNCIL-BEAT\] (.*)",log):
        key,ms,lead,masks,book,rice,sash,y=shot.split()
        assert lead==str(int(not party))
        assert masks==("0" if lunch else "5"),shot
        assert rice==sash==str(int(lunch))
        if key=="register": assert book=="1"
        shots[key]=float(y)
    # The actor is already on the mark in atmat. No evalf is installed until
    # after the first automatic page, so the text is the proof in that case.
    if hear and case!="atmat": assert {"mat","sleeve","reply","question"}<=shots.keys()
    if sign: assert {"register","dismiss","close"}<=shots.keys()
    if lunch:
        assert "COUNCIL-POS] 87 38.00 2.50 16.75" in log
        assert shots["rice"]>shots["steps"]+.20
        assert abs(shots["listen"]-shots["circle"])<.03
        assert shots["listen"]>shots["agreement"]+.19


def commands(data):
    if isinstance(data,dict):
        if "cmd" in data: yield data
        for c in data.values(): yield from commands(c)
    elif isinstance(data,list):
        for c in data: yield from commands(c)


class Petition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        world=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={m:world[m] for m in ("M519","M574")}
        cls.hall=world["M519"]["event"]
        cls.yard=world["M574"]["event"]
        cls.city=world["M288"]["event"]
        cls.gvars=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_independent_rebuilds(self):
        import gen_maps,stage_quests
        for mid,slots in (("M519",range(11,18)),("M574",(87,))):
            _,builder=gen_maps.make(mid)
            fresh=builder.ev
            stage_quests.retain_coast(mid,fresh,self.maps[mid])
            rows=deepcopy(self.maps)
            rows[mid]["event"]=fresh
            story.apply(rows,self.gvars)
            for n in slots:
                self.assertEqual(fresh[f"#{n}#"],self.maps[mid]["event"][f"#{n}#"])
            if mid=="M574":
                with self.assertRaises(ValueError): story.retain(mid,fresh,self.maps[mid])
        orig=deepcopy(self.maps)
        flags=deepcopy(self.gvars)
        story.apply(orig,flags)
        story.apply(orig,flags)
        self.assertEqual(orig,self.maps)
        self.assertEqual(flags,self.gvars)
        with self.assertRaises(ValueError): story.apply(orig,{story.STEP:{}})
        del orig["M574"]["event"]["#87#"]
        with self.assertRaises(ValueError): story.apply(orig,flags)

    def test_clerk_and_stair(self):
        f=story.flag
        intro=self.hall["#17#"]["page"][1]
        self.assertEqual(intro["trigger"],5)
        self.assertEqual(intro["reqs"],story.OPEN+[f(story.STEP,0)])
        self.assertEqual(self.hall["#16#"]["mdlid"],"EP490")
        clerk,repeat=self.hall["#16#"]["page"][1:]
        self.assertEqual(clerk["reqs"],story.OPEN+[f(story.STEP,1)])
        self.assertEqual(repeat["cmdblock"],[story.msg(story.OBJECTIVES[1])])
        self.assertEqual(repeat["reqs"],story.OPEN+[f(story.STEP,2)])
        for n in range(11,16):
            a=self.hall[f"#{n}#"]
            self.assertEqual(a["reqs0"],[f("G662",False),f(story.STEP,2,"!=")])
            self.assertTrue(all(p["reqs"]==a["reqs0"] for p in a["page"]))
        stair=self.yard["#87#"]
        self.assertEqual(stair["pos"],story.STAIR)
        self.assertEqual(stair["mdlid"],self.city["#6#"]["mdlid"])
        self.assertEqual(stair["page"][0]["reqs"],repeat["reqs"])
        self.assertEqual(self.yard["#5#"]["dest"]["mapid"],"M516")
        self.assertIn(f("G662"),self.city["#7#"]["page"][1]["reqs"])
        for block,stage in ((intro,1),(clerk,2)):
            items=list(commands(block))
            self.assertIn(story.setv(story.STEP,stage),items)
            self.assertIn(story.obj(391+stage),items)
            self.assertNotIn(story.setv("G662"),items)
        self.assertEqual(list(commands(self.maps)).count(story.setv("G662")),1)
        self.assertEqual(stair["page"][0]["cmdblock"][-3:-1],[story.setv("G662"),story.setv(story.STEP,0)])
        self.assertEqual(stair["page"][0]["cmdblock"][-1]["rvar"],79)

    def test_performances(self):
        from pack_voices import key
        voices=[(key(c["name"],c["text"]),c.get("emo")) for n in
                (self.hall["#17#"],self.hall["#16#"],self.yard["#87#"])
                for c in commands(n) if c["cmd"]=="cmd_showmsg" and c.get("name")]
        self.assertEqual([k for k,_ in voices],["1645973645","760676967","776917930","-563606097",
                                              "-1266843954","-94973676","-1690914142","1288312284"])
        self.assertEqual((voices[1][1],voices[6][1]),("worried","neutral"))

    def test_directions(self):
        p=PROJECT/"plugin/rokugan"
        live=(p/"RokuganMarker.sk").read_text(encoding="utf8")
        self.assertIn(story.MARKER,live)
        self.assertLess(live.index("JOURNAL_QUESTS"),live.index(story.MARKER))
        marker=(p/"RokuganMarkerData.sk").read_text(encoding="utf8")
        for step in story.markers(): self.assertIn(json.dumps(step),marker)
        registry=json.loads((ROOT/"tools/_objectives.json").read_bytes())
        self.assertEqual(tuple(registry[391:393]),story.OBJECTIVES)
        for text in story.OBJECTIVES:
            self.assertIn(text,(p/"RokuganObjectives.sk").read_text(encoding="utf8"))


if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(case)
    elif sys.argv[1:2]==["--verify"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(case)
    else: unittest.main()
