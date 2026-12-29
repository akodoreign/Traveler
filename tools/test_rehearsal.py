"""The north garden after the play is reclaimed."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE="G060=3,G300,G301,G302,G332,G333,G335,G346,G403,G417,G418,G419,G420,G425,G1227=235"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
EARLY=("rear","first","honor","miss","eight","lead","trade","tries")
PAST=("late","old","weak","after","again","legacy")


def route(k):
    def fresh(cmd,flags="",mid="M555",x=74,z=44,party="",choice="",options=()):
        return (mid,x,z),cmd,choice,True,22.01,party,flags,["mini win","item I147x1",*options]
    def load(seed,cmd,mid="M555",choice="",options=()):
        return (mid,seed),cmd,choice,True,None,"","",["mini win",*options]
    start=["hold up 800","untilmap M555 350000","wait 3380",TRACE]
    stop=["showstop"]
    if k=="fall":return fresh(start,"G424",choice="000",options=stop)
    if k=="repeat":return load("show_fall",["hold up 1310",*start[1:]],choice="110",options=stop)
    if k=="rear":return fresh(start,"G424",party="P101",choice="000",options=stop)
    if k=="lead":return fresh(start,choice="000")
    if k=="first":return fresh(start,"G424",choice="000",options=stop)
    if k=="miss":return fresh(start,choice="110",options=stop)
    if k=="eight":return fresh(start,"G424",party="P100,P102,P103,P105,P106,P107,P101",choice="001",options=stop)
    if k=="honor":return fresh(start,"G424",party="P101,P105",choice="001")
    if k in ("guest","reserve","empty","late","no"):return fresh(start,{
        "guest":"","reserve":"G424,G1160=2","empty":"G425=0",
        "late":"G428,G434,G1207,G1160=2,G1227=220","no":"G1646,G1227=236"}[k])
    if k=="approach":
        return fresh(["hold up 1830","untilmap M555 55000","wait 1225",TRACE,
                      "goto 74 44 22000","wait 1570",TRACE,*start],"G1160=2","M552",74,73)
    if k=="trade":return load("show_reserve",["goto 74 43 4660","wait 1485",
                   "evalf "+str(Path(__file__).resolve().with_name("mirror_call.sk")),
                   "wait 1710",TRACE,*start],choice="100",options=stop)
    if k in PAST:
        seed={"old":"mirror_older","weak":"mirror_failed","after":"show_lead",
              "again":"show_rear","legacy":"mirror_reserve","late":"mirror_late"}[k]
        return load(seed,["hold down 735","wait 1180","hold up 1340","wait 2470",TRACE])
    if k=="tries":return fresh(start,"G424",choice="010",options=stop)
    raise ValueError(k)


def engine(k):
    name="show_"+k
    start,cmd,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("show_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 10930" if k=="eight" else "wait 7380",TRACE,"shot @name_entry",*cmd,"wait 1350",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/seed/"state.bin").read_bytes()
        assert len(data)>1024
        mid,x,z,v,party="M903",17,11,"G000",""
        steps[:0]=["untilmap "+dest+" 40000","wait 8500"]
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        with slot.open("xb") as f:f.write(data)
    else:
        mid,x,z=start
        args.append("clock "+str(hour))
    try:
        guest=k in ("rear","eight","honor","guest","reserve","late","approach")
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name) for s in steps]+["wait 850"],
                 vars_=v,choice=",".join(answers),lead="P104" if guest else "P101",lv="1" if k=="fall" else "62",party=party,
                 hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=511)
        assert not late
        if save:
            p=Path(playbot.TOOL)/path
            b=p.read_bytes()
            assert len(b)>1024
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==data
            slot.unlink()
    if save:(OUT/name/"state.bin").write_bytes(b)
    verify(k)


def verify(k):
    s=(OUT/("show_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[MIRROR\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert rows and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" D0 " in row for row in rows)
    assert " live0 Player1" in rows[-1]
    def tag(name):return [row for row in rows if " "+name+" role " in row]
    assert s.count("The north garden, at night.")==int(k in EARLY or k in ("fall","repeat"))
    if k in ("fall","repeat"):
        assert "[MIRROR-COSTUME] entry 1 " not in s
        assert tag("first") and tag("wings1017") and not tag("cut721")
        assert s.count("kabuki deck anchor")==1 and "Rensei swears the three actors" not in s
        assert " G100 " in rows[-1] and " O235 " in rows[-1] and " V111111 " in rows[-1]
        assert not re.search(r"^\[RT\] MSG .*Objective: get some sleep",s,re.M)
        if k=="repeat":assert "LOADSAVE done" in s
        return
    if k in EARLY:
        for n in ("first","stop","fan533","cut721","exit1845","oath1675"):
            assert len(tag(n))==1,n
            assert " G100 " in tag(n)[0] and " cast trav_rensei " in tag(n)[0]
        assert s.count("kabuki deck anchor")==1
        assert len(tag("fold873"))==int(k in ("lead","honor"))
        assert len(tag("reprise1340"))==int(k not in ("lead","honor"))
        assert " V000000 " in rows[-1] and " O239 " in rows[-1]
        assert (" G111 " if k in ("lead","honor") else " G110 ") in rows[-1]
        assert "Rensei swears the three actors to silence." in s
        assert s.count("kabuki: awarded A210")==int(k=="honor")
        if k=="honor":assert "[MIRROR-COSTUME] entry 1 1" in s
        assert s.count("Oh, please let me direct.")==int(k in ("honor","eight"))
        lines=re.findall(r"^\[MIRROR-LINE\] (\w+) (\d+)$",s,re.M)
        assert lines and all(n=="0" for _,n in lines),lines
        if k!="trade":
            assert re.search(r" T(\w+) ",rows[0]).group(1)==re.search(r" T(\w+) ",rows[-1]).group(1)
    else:
        assert not tag("first") and "The garden empties." not in s
        assert not s.count("kabuki deck anchor")
        if k in ("reserve","guest","approach"):
            assert s.count("Bring Rensei to the garden stage to rehearse the play.")==1
            assert " G100 " in rows[-1] and " O235 " in rows[-1]
        else:assert " V000000 " in rows[-1]

class Rehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events=json.loads((PROJ/"data/map.json").read_bytes())["M555"]["event"]
        cls.pg=cls.events["#14#"]["page"][0]
        cls.body=cls.pg["cmdblock"][0]["cmdblocks"][0]

    def test_cast(self):
        import garden_rehearsal as g
        for id,expected in enumerate(g.CAST,8):
            actor=self.events[f"#{id}#"]
            self.assertEqual(actor["mdlid"],expected)
            self.assertEqual(actor["reqs0"],g.LIVE)
            self.assertEqual(actor["page"][0]["reqs"],g.LIVE)
        self.assertEqual(self.pg["trigger"],5)
        self.assertEqual(self.pg["reqs"],g.FUTURE)
        self.assertNotIn("G424",str(self.pg))

    def test_gates(self):
        import garden_rehearsal as g
        from itertools import product
        import crane_camp
        first=self.pg["cmdblock"][0]
        for bits in product((True,False),repeat=7):
            flags=dict(zip(("G425","G426","G1646","G428","G434","G1207","G424"),bits))
            active=bits[0] and not any(bits[1:6])
            for guards in (first["reqs"]+self.pg["reqs"],g.LIVE):
                self.assertEqual(active, all(flags[r["lvar"]]==r["rvar"] for r in guards))
        self.assertEqual(self.body[:2],crane_camp.access(g.FRONT))
        self.assertIn("P101",self.body[0]["code"])

    def test_reprise(self):
        import garden_rehearsal as g
        a,b=[c for c in self.body if c["cmd"]=="cmd_if" and c["reqs"][0]["lvar"]=="G1231"]
        self.assertEqual(a,g.either([g.flag("G1231",1)],g.beat("fold",915)))
        self.assertEqual(b,g.either([g.flag("G1231",2)],g.beat("reprise",1690)))

    def test_nonwin(self):
        import garden_rehearsal as g
        c=self.body
        i,=[i for i,v in enumerate(c) if v.get("gid")==174]
        check=c[i+1]
        self.assertEqual(check["reqs"],[g.flag("RESULT",1)])
        self.assertEqual(check["cmdblocks"][0],[])
        lose=check["cmdblocks"][1]
        self.assertEqual(lose[-1],g.RET)
        self.assertIn("37.00, 20.00",lose[0]["code"])
        for k in ("G426","G427","G1227"):
            self.assertNotIn(k,str(c[:i+2]))
        self.assertEqual(c[-3],g.setv("G426"))
        self.assertEqual(c[-1]["rvar"],239)

    def test_quality(self):
        import garden_rehearsal as g
        c=self.body
        earned=c[-4]
        self.assertEqual(earned,g.either([g.flag("G438",4,">=")],[g.setv("G427")]))
        self.assertEqual(str(c).count("G427"),1)
        for n in (0,1,2):
            for grade,worth in enumerate((0,2,3,3)):
                self.assertEqual(n+worth>=earned["reqs"][0]["rvar"],
                                 n==2 and grade==1 or grade>1 and n>0)
        self.assertEqual(c[-6]["code"],"::Rokugan.kabukiStageEnd( 37.00, 25.00, 3.14159);")

    def test_repeat(self):
        import garden_rehearsal as g
        from copy import deepcopy
        test={"M555":{"event":deepcopy(self.events)}}
        g.stage(test)
        g.stage(test)
        self.assertEqual(test["M555"]["event"],self.events)
        test["M555"]["event"]["#9#"]["mdlid"]="EP546"
        with self.assertRaises(ValueError):g.stage(test)

if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
