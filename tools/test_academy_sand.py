"""Academy bout, practice and the final third step."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE="G060=3,G300"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def route(k):
    def first(cmd,flags="",choices="",x=58,z=10,party="",mid="M200"):
        return (mid,x,z),cmd,choices,True,11.01,party,flags,[]
    def resume(seed,body,answer=""):
        return ("M200","sand_"+seed),body,answer,True,None,"","",[]
    def touch(x,z):
        return [f"face {x} {z}","wait 662",TRACE,"hold z 77"]
    boot=["warp M200 58 10","untilmap M200 44000","until G1638 130000","wait 3690",TRACE]
    retry=["warp M200 58 17","untilmap M200 44000","wait 1280",*touch(58,19)]
    if k=="bout":return first(boot,mid="M903",x=17,z=11)
    if k=="birth":return first(boot[2:],x=58,z=10)
    if k in ("old","pass"):
        return first([*retry,*(boot[2:] if k=="old" else ["wait 3960",TRACE])],
                     "G332","0" if k=="old" else "1",17,11,mid="M903")
    if k in ("better","quiet","credits"):
        # These are chained autoruns. A live field is first available at
        # the next completed memory or after returning from the credits.
        return first(["warp M200 57 20","until G1199 65000",
            "untilmap M445 160000" if k=="credits" else "untilmap M242 75000","wait 1890",TRACE],
            "G332,G301,G302,G321,G1197,G1198"+("" if k=="quiet" else ",G431")
            +("" if k=="credits" else ",G1201"),
            "1" if k=="credits" else "",17,11,mid="M903")
    if k=="day":
        return resume("bout",["goto 49 12.42 6150",*touch(49,14.6),"wait 2930",TRACE],"1")
    if k=="dusk":
        return resume("day",[*touch(49,14.6),"wait 6810",TRACE],"0")
    if k=="pause":
        return resume("dusk",["goto 67 12.42 10500",*touch(67,14.6),"wait 2880",TRACE],"1")
    if k=="dawn":
        return resume("pause",[*touch(67,14.6),"until G301 38000","wait 4300",TRACE],"0")
    if k=="done":return resume("dawn",[*touch(67,14.6),"wait 2850",TRACE])
    if k=="road":return resume("dawn",["goto 83 19 13810",TRACE,"hold right 3420","untilmap M201 38000","wait 5090",TRACE])
    if k in ("hidden","premature","complete","away"):
        states={"hidden":"G301","premature":"G332,G333","complete":"G332,G301",
                "away":"G332,G1638=1"}
        x,z=(49,12.61) if k=="away" else (58,17)
        return first([*touch(x,z+1.9),"wait 4180",TRACE],states[k],"",x,z)
    if k=="overlay":
        return first([*touch(49,14.6),"wait 4280",TRACE],"G332,G1638=1,G1244=8","1",49,12.6)
    raise ValueError(k)


def engine(k):
    name="sand_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("sand_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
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
        steps[:0]=["untilmap "+dest+" 35000","wait 8500"]
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        with slot.open("xb") as f:f.write(data)
    else:
        mid,x,z=start
        args.append("clock "+str(hour))
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name) for s in steps]+["wait 850"],
                 vars_=v,choice=",".join(answers),lead="P104" if k=="away" else "P101",lv="1" if k=="birth" else "42",party=party,
                 hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=401)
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

class AcademyCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=json.loads((PROJ/'data/map.json').read_bytes())['M200']['event']
        cls.gv=json.loads((PROJ/'data/gvar.json').read_bytes())

    def test_schedule(self):
        import third_step as s,itertools
        def check(page,flags):
            return all(v["rvar"]==flags.get(v["lvar"],0) for v in (page["reqs"] or []))
        for phase,started,open_,done,late in itertools.product(range(3),range(2),range(2),range(2),range(2)):
            env=dict(G300=started,G332=open_,G301=done,G321=late,G1638=phase)
            actual=[i for i in (185,186,187) if check(self.e[f"#{i}#"]["page"][0],env)]
            expected=[(187,185,186)[phase]] if started and open_ and not done and (phase or not late) else []
            self.assertEqual(actual,expected)
            self.assertEqual(check(self.e["#6#"]["page"][1],env),started and not (open_ or done or phase))
        self.assertEqual(self.gv["G1638"],s.DESC)

    def test_graduation(self):
        import third_step as a
        b=self.e["#6#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        duel,=[c for c in b if c["cmd"]=="cmd_battle1"]
        self.assertEqual(duel["gid"],27)
        n=b.index(duel)
        self.assertIn("iaitutor <- true",b[n-1]["code"])
        self.assertIn("iaitutor <- false",b[n+1]["code"])
        self.assertEqual(b[n+2]["reqs"],[a.flag("RESULT",1)])
        self.assertEqual(b[n+2]["cmdblocks"][1][-1],a.RET)
        self.assertLess(n+2,b.index(a.setv(a.PHASE,1)))
        self.assertEqual([x.get("emo") for x in b if x.get("text")=="Yes, Father."],["neutral","neutral"])
        self.assertNotIn(a.setv("G301"),b)
        for k in (185,186,187):
            commands=self.e[f"#{k}#"]["page"][0]["cmdblock"]
            yes,no=commands[-2]["cmdblocks"]
            self.assertFalse(no)
            self.assertEqual(commands[-1],a.CLEAR)
            if k==187:self.assertEqual(yes,[a.CLEAR,a.setv("G332",False)])
            if k==185:self.assertEqual(yes[-2],a.setv("G1638",2))
            if k==186:
                self.assertEqual([x["pid"] for x in yes if x["cmd"]=="cmd_hpmp"],["HP","MP"])
                self.assertLess(yes.index(a.time(6)),yes.index(a.setv("G301")))
                self.assertEqual(yes[-1]["cmd"],"cmd_screenfxoff")
                self.assertEqual(yes[-2]["rvar"],15)

    def test_ending(self):
        import third_step as a
        body=self.e["#17#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        choice,=[x for x in body if x.get("reqs")==[a.flag("G431")]]
        nod,quiet=choice["cmdblocks"]
        self.assertEqual(nod[0],a.beat("nod")[0])
        self.assertEqual(nod[-1]["text"],"...Better.")
        self.assertEqual(quiet[0],a.beat("silent")[0])
        self.assertEqual(quiet[-1]["text"],"He says nothing. It is enough.")
        self.assertEqual(body[-1]["dest"]["mapid"],"M528")

    def test_repeat(self):
        from copy import deepcopy
        import third_step as s
        copy=deepcopy(self.e)
        ms={"M200":{"event":copy}}
        s.practice(ms,{})
        s.practice(ms,{})
        self.assertEqual(copy,self.e)
        copy["#185#"]["pos"][2]+=1
        with self.assertRaises(ValueError):s.practice(ms,{})
        with self.assertRaises(ValueError):s.practice({},{"G1638":{"type":1}})


def verify(k):
    f=OUT/("sand_"+k)
    s=(f/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[SAND\] (.+)$",s,re.M)
    shots=re.findall(r"^\[SAND-CAM\] (\w+) ",s,re.M)
    print(k,*rows,shots,sep="\n",flush=True)
    assert rows and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" E0 " in a for a in rows)
    assert " T0 " in rows[-1]
    intro=k in ("bout","birth","old")
    assert s.count("Your left foot hesitated.")==int(intro)
    assert s.count("Yes, Father.")==2*int(intro)
    assert s.count("The senior student's bokken spins")==int(intro)
    finale=k in ("better","quiet","credits")
    assert s.count("The left foot does not hesitate.")>=int(finale or k=="dusk")
    assert s.count("The smallest nod.")==s.count("...Better.")==int(k in ("better","credits"))
    assert s.count("He says nothing. It is enough.")==int(k=="quiet")
    if intro or k=="day":assert " V1 G10" in rows[-1] and "F200 24.500 7.300" in rows[-1]
    if k in ("pause","dusk"):assert " V2 G10" in rows[-1] and "F200 33.500 7.300" in rows[-1]
    if k in ("dawn","done"):assert " V0 G11" in rows[-1] and " O15 " in rows[-1]
    if finale:
        assert s.count("ARRIVE M528 ")==1 and s.count("ARRIVE M200 ")==1
        assert s.index("ARRIVE M200 ")<s.index("ARRIVE M528 ")
        assert "M445 " in rows[-1] if k=="credits" else "M242 " in rows[-1]
        if k=="credits":assert "THE END" in s and "Don't save." in s
        elder="silent489" if k=="quiet" else "nod489"
        assert set(["third1057","doorway366",elder])<=set(shots)
        assert re.search(r"\[SAND-CAM\] "+elder+r" [^\n]* F1 ",s)
    if k=="road":assert "ARRIVE M201 " in s
    if k in ("day","dusk","pause","dawn","done"):
        assert len({r.split(" Z")[-1] for r in rows})==1
    if k in ("bout","old"):
        assert {"begin341","rise1286","teacher280","fall700","porch331","leave835"}<=set(shots)
    if k=="dusk":assert " H18." in rows[-1]
    if k=="dawn":assert " H6." in rows[-1]
    if k in ("premature","hidden","complete"):assert not shots and " D187 " not in str(rows)
    if k=="overlay":assert "F200 24.500" not in str(rows)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
