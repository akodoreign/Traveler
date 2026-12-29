"""Lake inn ledger, Tomi at the wash and Tokuren away from the road.
Native: --engine all runs in order. --verify all rechecks captured logs.
Optional --engine older loads the pre-expansion M285 snapshot from envoy_notes.
"""
import json
from pathlib import Path
import re
import sys
from hashlib import sha256
import unittest
from copy import deepcopy
import uuid

import playbot
import lake_witnesses as lake
from test_camellia_dawn import commands
from test_envoy_house import FLAGS, ROOT, OUT, PROJECT

CASES="ask both listen open receipt wash full prior called early".split()
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
START=["wait 9400",TRACE,"shot @name_start"]
BASE=FLAGS+",G1712,G1713,G1714,G1725"
PLAN={"G1716":"E06 P11","G1717":"E07","G1718":"P12"}


class Witnesses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={k:src[k] for k in ("M285","M935","M628","M338")}
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())
        cls.town=src["M285"]["event"]
        cls.inn=src["M935"]["event"]

    def test_conversations_and_awards(self):
        self.assertNotIn("#197#",self.town)
        self.assertEqual([self.town[f"#{n}#"]["mdlid"] for n in (196,198)],["EP379","EP626"])
        self.assertEqual(self.inn["#2#"]["mdlid"],"EP339")
        self.assertEqual(self.inn["#2#"]["role"],"hotel")
        self.assertEqual(self.inn["#4#"]["memo"],"envoy_house")
        sites=[e for m in (self.town,self.inn) for e in m.values() if e.get("memo")==lake.TAG]
        self.assertEqual(len(sites),5)
        saved=sorted(json.dumps(c,sort_keys=True) for c in commands(sites) if c["cmd"]=="cmd_showmsg"
                     and c["text"] not in (lake.BOOK_TIP,lake.SHORE_TIP))
        self.assertEqual(len(saved),23)
        self.assertEqual(sha256(json.dumps(saved).encode()).hexdigest(),
                         "6e63852b0efbb76d567787c9eeb821ee1f300eb3f70909388a357b30b277a839")
        for e,f in ((self.town["#196#"],"G1716"),(self.inn["#6#"],"G1717"),(self.town["#202#"],"G1718")):
            self.assertEqual([c for c in commands(e) if c.get("lvar")==f],[lake.setv(f)])
            self.assertEqual([c["code"] for c in commands(e) if "trialFound" in c.get("code","")],
                             ['::Rokugan.trialFound( "'+n+'");' for n in PLAN[f].split()])
        self.assertNotIn("trialFound",str([self.inn["#5#"],self.town["#198#"]]))
        for c in commands(sites):
            if c.get("cmd")=="cmd_compute":
                self.assertIn(c["lvar"],[*PLAN,"G1758","G1759"])
        self.assertIn('"E08"',str(self.town["#24#"]))
        self.assertNotIn("G1719",str(sites))

    def test_pending(self):
        for spot,flag,done in ((self.inn["#6#"],"G1758","G1717"),(self.town["#202#"],"G1759","G1718")):
            expected=lake.OPEN+[lake.flag(done,False),lake.flag(flag)]
            pg=spot["page"][0]
            self.assertEqual(spot["reqs0"],expected)
            self.assertEqual(pg["reqs"],expected)
            self.assertEqual(pg["cmdblock"][0]["reqs"],expected)
            self.assertEqual(self.gv[flag]["defval"],False)
        read=self.inn["#6#"]["page"][0]["cmdblock"][0]["cmdblocks"][0][0]
        self.assertEqual(read["cmd"],"cmd_choices")
        self.assertEqual(read["cmdblocks"][1],[])
        self.assertEqual(read["cmdblocks"][0][-1],lake.setv(lake.BOOK,False))

    def test_regeneration(self):
        import gen_maps,stage_quests,envoy_house as guest
        original={m:[e for e in self.maps[m]["event"].values() if e.get("memo")==lake.TAG]
                  for m in ("M285","M935")}
        maps,gv=deepcopy(self.maps),deepcopy(self.gv)
        lake.apply(maps,gv)
        self.assertEqual((maps,gv),(self.maps,self.gv))
        for m in ("M285","M935"):
            fresh=deepcopy(gen_maps.make(m)[1].ev)
            stage_quests.retain_coast(m,fresh,maps[m])
            maps[m]["event"]=fresh
            guest.apply(maps,gv)
            lake.apply(maps,gv)
            lake.apply(maps,gv)
            for mid,base in original.items():
                def contents(es):
                    return sorted(json.dumps({k:v for k,v in e.items() if k!="name"},sort_keys=True)
                                  for e in es if e.get("memo")==lake.TAG)
                self.assertEqual(contents(maps[mid]["event"].values()),contents(base))
            self.assertEqual(maps["M628"],self.maps["M628"])
        for mid,slot in (("M285","#202#"),("M935","#6#")):
            db=deepcopy(self.maps)
            db[mid]["event"][slot]["memo"]="occupied"
            self.assertRaises(ValueError,lake.apply,db,gv)

    def test_walkways(self):
        import gen_maps,exittour
        for mid,pts in (("M285",[(27,42),(27,44),(28,33),(90,14),(91,17),(98,26),(92,25)]),
                        ("M935",[(17,13),(14,13),(12,14),(10,16),(21,18),(17,19)])):
            seen,blocked,h=exittour.reach_map(*gen_maps.make(mid)[:2])
            for x,z in pts:
                self.assertTrue(seen[z,x] and not blocked[z,x],(mid,x,z))
        root=PROJECT/"resource/native_environment"
        for item in ("cover","tab","tub","linen","desk"):
            for ext in ("mdl","pm"):
                self.assertGreater((root/f"witness_{item}.{ext}").stat().st_size,40)


def run(case,steps,start="M935",x=17,z=10,party="P102",flags=BASE,save=False,choice="1",extra=()):
    name="lake_"+case
    steps=[s.replace("@name",name) for s in steps]
    target=Path("tmp")/("lake_"+uuid.uuid4().hex+".bin")
    args=["laketrace "+case,"clock 14.45",*extra]
    if save:args.append(f"lakesave {target.as_posix()} {steps.count(TRACE)}")
    _,late=playbot._launch(name,start,x,z,steps+["wait 650"],vars_=flags,party=party,lead="P104",lv="51",choice=choice,extra=args,hidden=True,quiet=True,fast=True,secs=348)
    src=Path(playbot.TOOL)/target
    if save and src.exists():
        (OUT/name/"state.bin").write_bytes(src.read_bytes());src.unlink()
    assert not late,case
    return read_result(case)


def resume(seed,case,steps,mid="M285",save=False,choice="1"):
    payload=(OUT/seed/"state.bin").read_bytes()
    assert len(payload)>1024
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot=next(saves/f"save{n:03d}.bin" for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
    with slot.open("xb") as f:f.write(payload)
    try:
        return run(case,[f"untilmap {mid} 29000","wait 8650",TRACE,*steps],"M903",17,11,party="",flags="G000",
             save=save,choice=choice,extra=["loadsave "+slot.stem[4:],"tank"])
    finally:
        if slot.exists() and slot.read_bytes()==payload:slot.unlink()


def check(x,z,X,Z,name,mid):
    return [f"goto {x} {z} 10600",f"face {X} {Z}","wait 590",TRACE,"shot @name_"+name,
            "hold z 127","wait 1440",f"untilmap {mid} 30100","wait 1390",TRACE,"shot @name_"+name+"_after"]


COUNTER=["goto 12.1 10.3 8200"]+check(12.16,15.58,14.5,15.5,"counter","M935")
DESK=check(10,15.95,10,18,"desk","M935")
OUTSIDE=["goto 12 15 8400","goto 12.1 10.4 8400","goto 16 10.5 8400","hold down 458","untilmap M285 30000","wait 1930",TRACE,"shot @name_street"]
PILGRIM=check(98,25.5,98,28,"pilgrim","M285")
SHORE=check(90.8,16.94,90.8,14.5,"shore","M285")
INSIDE=["goto 95 20 7800","goto 95 25 6800","goto 92 25 8000","hold up 573","untilmap M935 28000","wait 2180",TRACE]
YARD=["goto 26 32 11900"]+check(27,41.44,27,44,"yard","M285")


def engine(case):
    if case=="ask":return run(case,START+COUNTER+DESK+OUTSIDE,save=True)
    if case=="both":return resume("lake_ask",case,PILGRIM,save=True)
    if case=="listen":return resume("lake_both",case,PILGRIM+SHORE+INSIDE,save=True)
    if case=="open":return resume("lake_listen",case,COUNTER+DESK,mid="M935",choice="0",save=True)
    if case=="receipt":return resume("lake_open",case,["goto 12.2 15 8600"]+COUNTER+OUTSIDE+PILGRIM,mid="M935")
    if case=="wash":return run(case,START+YARD+check(27,41.7,27,44,"again","M285"),"M285",27,25,party="")
    if case=="full":
        return run(case,START+PILGRIM+SHORE+INSIDE+COUNTER+DESK,"M285",95,25,
                   party="P133,P132,P131",flags=BASE.replace("G1734=1","G1734=0")+",G293=7,G294=2",choice="0")
    if case=="prior":return run(case,START+COUNTER+OUTSIDE+PILGRIM,flags=BASE+",G1716,G1717,G1718,G1719")
    if case=="called":return run(case,START+COUNTER+OUTSIDE+PILGRIM,flags=BASE+",G1732,G1758,G1759")
    if case=="early":return run(case,START+COUNTER+OUTSIDE+PILGRIM,flags=FLAGS.replace(",G1730,G1731","").replace("=246","=257"))
    if case=="older":
        return resume("envoy_notes",case,["goto 95 25 6400","goto 95 20 9200","goto 30 20 49000","goto 30 25.6 6800","goto 28.5 25.6 6800"]+YARD)
    raise KeyError(case)


def read_result(case):
    log=(OUT/("lake_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[LAKE\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error",
                   "EventRunner ERROR","BOT jump","BOT detour","compile error")),case
    def hops(i):
        from itertools import groupby
        return " ".join(k for k,_ in groupby(r[i] for r in rows))
    paths={"ask":"M935 M285","both":"M285","listen":"M285 M935","open":"M935","receipt":"M935 M285",
           "full":"M285 M935","wash":"M285","older":"M285","prior":"M935 M285","called":"M935 M285","early":"M935 M285"}
    story={"ask":"00000 00010","both":"00010 00011","listen":"00011 00110","open":"00110 01100",
           "receipt":"01100","wash":"00000 10000","full":"00000 00001 00100 00110 01100",
           "prior":"11100","called":"00011","early":"00000","older":"00000 10000"}
    assert hops(0)==paths[case],(case,hops(0))
    assert hops(1)==story[case],(case,hops(1))
    party=re.findall(r"\[LAKE-TEAM\] (.*)",log)
    assert len(party)==len(rows) and len(set(party))==1,(case,party)
    people=[entry.split("+")[0] for entry in party[0].split()]
    assert people==(["P104","P133","P132","P131"] if case=="full" else ["P104"] if case=="wash" else ["P104","P102"])
    if case in ("ask","both","listen","open"):
        assert "[LAKE-SAVE] "+rows[-1][0] in log and (OUT/("lake_"+case)/"state.bin").stat().st_size>1024
    if case in ("both","listen","open","receipt","older"):
        assert "LOADSAVE done on "+rows[0][0] in log,case
    for r in rows:
        mid,progress=r[:2]
        assert r[2]==str(int(case=="prior")) and r[3:5]==(["7","2"] if case=="full" else ["0","0"]),r
        assert r[5]==("257" if case=="early" else "246")
        wait=mid=="M285" and progress[4]=="1" and case!="called"
        assert r[6:8]==[str(int(wait)),"0"],r
        if case in ("prior","called","early"):continue
        if wait:goal=["M285","45.40","7.25"]
        elif progress[3]=="1":goal=["M935","5.00","9.00"]
        elif mid=="M935" and progress[1]=="0":goal=["M935","7.25","7.75"]
        elif progress[0]=="0":goal=["M285","13.50","22.00"]
        else:goal=["M285","49.00","14.00"]
        assert r[8:11]==goal,(case,r,goal)
    cast=[line.split() for line in re.findall(r"\[LAKE-BEAT\] (.*)",log)]
    shots={"W":"rinse1407 hands1039 cloth1540 basin1194 bow872",
           "I":"keeper985 ask992 carry1040 set1100 back1053",
           "T":"open1370 entries1110 rat1230 hours1031 shut774",
           "P":"prayer1248 eyes677 smile815 leave2141","A":"aside1198"}
    plan={"ask":"I","both":"P","listen":"A","open":"T","wash":"W","full":"PAIT","older":"W"}.get(case,"")
    assert [row[0] for row in cast]==" ".join(shots[c] for c in plan).split(),(case,cast)
    for row in cast:
        assert row[1:5]==["1","1",str(int(row[0]!="aside1198")),"0"],(case,row)
    assert log.count("The lantern night? Busy.")==int("I" in plan)
    assert log.count("The Lion lady drank from the Dog")==int("T" in plan)
    assert log.count("Tokuren, a pilgrim, sir.")==int("P" in plan)
    assert log.count("Haruki. Don't look back.")==int("A" in plan)
    assert log.count("Cuts across the palms.")==int("W" in plan)
    assert log.count("(Added to the court record.)")==sum(k in plan for k in "WAT"),case
    if case=="ask":assert "CHOICE 1: Leave the book here." in log
    if case in ("prior","receipt"):assert log.count("already in the record.")>=2
    print(case,"PASS",hops(0),hops(1))

if __name__=="__main__":
    if sys.argv[1:2] in (["--verify"],["--engine"]):
        for case in CASES if sys.argv[2]=="all" else sys.argv[2:]:
            (read_result if sys.argv[1]=="--verify" else engine)(case)
    else:
        unittest.main()