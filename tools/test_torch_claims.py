"""The three responses at Mitsuhide's torii. Run --engine all in order."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import playbot
import torch_claims as tc
from test_garden_night import ROOT, PROJ, OUT, FLAGS, SAVE

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE=FLAGS+",G622,G1227=76,G060=12"
FULL="P102,P105,P131"
START=["goto 50.3 16.5 7900","shot @name_near","goto 53.36 17.5 5900",
       "until G1937 23000","wait 1720",TRACE]


def check(x,z,X,Z,step,delay):
    return [f"goto {x} {z} 8700",f"face {X} {Z}","wait 608","shot @name_check"+str(step),
            "hold z 109","wait "+str(delay),TRACE]


ONE=check(52,14.75,52,13,1,7010)
TWO=check(62.9,16.97,63,15,2,7080)
THREE=check(56,15.82,56,14,3,7060)
GATE=check(56,18.88,56,21,4,14300)+["shot @name_end"]
LEAVE=["goto 43.5 17.62 9000","goto 6 17.7 20900","hold left 1440","untilmap M795 36000","wait 2720",TRACE]
RETURN=["goto 123 56 9700","hold right 1380","untilmap M287 36100","wait 2750",TRACE,
        "goto 44 17.6 25500"]
ANSWERS="010 111 000 001 011 100 101 110".split()
CASES=ANSWERS+"raise leave return final verdict revisit interrupted earned prior ashes".split()


def route(k):
    # execution steps, answers, party, optional save and restore, setup flags
    if k in ANSWERS:
        team=FULL if k in ("010","000") else "P131" if k in ("111","101") else ""
        return START+ONE+TWO+THREE+GATE,k,team,False,None,""
    if k=="raise":
        return START+ONE,"0",FULL,True,None,""
    if k=="leave":
        return LEAVE,"",FULL,True,("raise","M287"),""
    if k=="return":
        return RETURN+TWO,"1",FULL,True,("leave","M795"),""
    if k=="final":
        return THREE,"1",FULL,True,("return","M287"),""
    if k=="verdict":
        return GATE,"",FULL,True,("final","M287"),""
    if k=="revisit":
        return LEAVE+RETURN+GATE[:6]+["wait 3760",TRACE],"",FULL,False,("verdict","M287"),""
    if k=="interrupted":
        return START+ONE,"0","",False,None,",G640,G626=1"
    if k=="earned":
        return START+GATE,"","P131",False,None,",G640,G625,G626=2,G060=13"
    if k in ("prior","ashes"):
        suffix=",G625,G626=3,G060=13" if k=="prior" else ",G626=1"
        return ["goto 50.3 16.5 7900",*GATE[:6],"wait 4100",TRACE],"","",False,None,",G624,G640,G1227=77"+suffix
    raise KeyError(k)


def engine(k):
    name="mob_"+k
    commands,answers,team,save,seed,suffix=route(k)
    steps=["wait 7030",TRACE,*commands]
    path=Path("tmp")/("mob_"+uuid.uuid4().hex+".bin")
    args=["clock 8.3","claimtrace "+name]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    mid,x,z,v="M287",44,16.3,BASE+suffix
    slot=None
    if seed:
        source=OUT/("mob_"+seed[0])/"state.bin"
        data=source.read_bytes()
        assert len(data)>1024
        mid,x,z,v,team="M903",17,11,"G000",""
        steps.insert(0,f"untilmap {seed[1]} 34000")
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        with slot.open("xb") as f:f.write(data)
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name) for s in steps]+["wait 782"],
                vars_=v,choice=",".join(answers) or "0",lead="P104",lv="51",party=team,
                hidden=True,quiet=True,fast=True,extra=args,secs=295)
        assert not late
        if save:
            p=Path(playbot.TOOL)/path
            b=p.read_bytes()
            assert len(b)>1024
            p.unlink()
    finally:
        if slot and slot.exists():
            assert slot.read_bytes()==data
            slot.unlink()
    verify(k)
    if save:(OUT/name/"state.bin").write_bytes(b)


def verify(k):
    log=(OUT/("mob_"+k)/"log.txt").read_text(errors="replace")
    rows=[s.split()[1:] for s in log.splitlines() if s.startswith("[CLAIM] ")]
    goals=[s.split()[1:] for s in log.splitlines() if s.startswith("[CLAIM-GOAL] ")]
    parties=[s for s in log.splitlines() if s.startswith("[CLAIM-PARTY] ")]
    commands,answers,team,save,seed,suffix=route(k)
    print(k," ".join("%s/%s:%s-%s"%(s[0],s[3],s[4],s[7]) for s in rows),flush=True)
    assert "BOT finished" in log and not any(e in log for e in ("NOT set","NOT reached","BOT STUCK",
        "BOT jump","BOT detour","Exception in thread"," threw ","AN ERROR","runtime error","undefined")),k
    assert len(rows)==len(goals)==len(parties)>0 and len(set(parties))==1
    assert re.findall(r"\bP\d{3}",parties[0])==["P104"]+([*team.split(",")] if team else [])
    if save:assert "[WICKET-SAVE] "+rows[-1][0] in log
    if seed:assert "LOADSAVE done on "+seed[1] in log
    picks="".join(re.findall(r"^\[RT\] CHOICE (\d):",log,re.M))
    assert picks==answers,(k,picks,answers)
    for row,goal in zip(rows,goals):
        assert row[1]=="0" and row[0] in ("M287","M795"),row
        if row[5]=="1":target=["M935","11.75","9.20"]
        else:target=["M287",*[["28.00","8.50"],["26.00","6.50"],["31.50","7.50"],
            ["28.00","7.00"],["28.00","10.50"]][int(row[3])]]
        assert goal==target,(goal,target)
        if row[0]=="M287":
            assert float(row[-1])==15.
            assert int(row[9])==int(row[5]=="1" and row[6]=="0")
    if k in ANSWERS:
        good=[int(i==j) for i,j in zip(k,"010")]
        score=sum(good)
        assert [int(s[3]) for s in rows]==[0,1,2,3,4,0]
        assert [int(s[4]) for s in rows]==[0,0,good[0],sum(good[:2]),score,score]
        assert [int(s[7]) for s in rows]==[76,423,424,425,426,77]
        assert log.count("A strong answer.")==score and log.count("(A weak answer.)")==3-score
        assert log.count("A shrine to a traitor!")==1
        for n in range(1,4):assert log.count(f"Claim {n}:")==1
        for msg in ("My grandfather screams","The loyal dead died"):
            assert log.count(msg)==good[1]
        if k in ("010","111"):
            cast=re.findall(r"^\[TORII-CLEAR\] ([.\d]+) ([.\d]+)",log,re.M)
            assert len(cast)==len(team.split(","))*(1 if score>=2 else 2),cast
            assert all(float(x)<25.4 or float(x)>30.7 for x,z in cast),cast
        if k in ("010","011","111") or "[TORII-GRIP]" in log:
            grips=re.findall(r"^\[TORII-GRIP\] (\d+) ([.\d]+)",log,re.M)
            assert [int(n) for n,x in grips]==[2,3,4,84]*(1+good[1]),grips
            assert max(float(x) for n,x in grips)<.028,grips
            if good[1]:
                feet=next(s.split()[1:] for s in log.splitlines() if s.startswith("[TORII-FEET]"))
                assert abs(float(feet[1])-float(feet[3]))<.08,feet
        if good[1]:
            seen=re.search(r"^\[TORCH\] ashimita \d+ 1 ([01])",log,re.M)
            assert seen and int(seen[1])==int("P131" not in team)
    else:
        score={"raise":1,"leave":1,"return":2,"final":2,"verdict":2,"revisit":2,
               "interrupted":1,"earned":2,"prior":3,"ashes":1}[k]
        assert "A shrine to a traitor!" not in log or k=="raise"
    stage={"raise":2,"leave":2,"return":3,"final":4,"interrupted":2}.get(k,0)
    complete=stage==0
    saved=complete and score>=2
    outcome=k in ANSWERS or k=="verdict"
    assert log.count("Silence. A torch lowers.")==int(outcome)
    assert log.count("The torii burns.")==int(outcome and not saved)
    for msg in ("...Leave it. Leave it standing.","(Honor +1)"):
        assert log.count(msg)==int(outcome and saved)
    end=rows[-1]
    assert end[0]==("M795" if k=="leave" else "M287")
    assert list(map(int,end[2:9]))==[1,stage,score,int(complete),int(saved),77 if complete else 422+stage,
                                    12+int(saved)],end
    print(k,"PASS",flush=True)


def forest(a):
    if isinstance(a,list):
        for v in a:
            yield from forest(v)
    if isinstance(a,dict):
        if "cmd" in a:yield a
        for v in a.values():yield from forest(v)


class TorchClaims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        cls.installed=json.loads((PROJ/"data/map.json").read_bytes())["M287"]["event"]
        cls.prior=gen_maps.make("M287")[1].ev
        cls.original=cls.prior["#5#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
        cls.original.append(dict(tc.setv("G1227",77),desc="RT objective"))
        cls.v=cls.installed
        cls.path=[cls.v["#5#"],*[cls.v[f"#{n}#"]["page"][1] for n in tc.CLAIMANTS],
                  cls.v["#10#"]["page"][3]]

    def test_conversation(self):
        def read(t):
            return [(a["name"],a["text"]) for a in forest(t) if a["cmd"]=="cmd_showmsg"]
        def options(t):
            return [(a["text0"],a["text1"]) for a in forest(t) if a["cmd"]=="cmd_choices"]
        self.assertEqual(read(self.path),read(self.original))
        self.assertEqual(options(self.path),options(self.original))
        self.assertEqual(len(read(self.path)),26)
        self.assertEqual(self.v["#2#"]["mdlid"],"EP584")
        self.assertEqual(self.v["#3#"]["mdlid"],"EP463")
        self.assertEqual(self.v["#84#"]["mdlid"],"EP494")
        self.assertFalse(any(c["cmd"] in ("cmd_memberop","cmd_itemop","cmd_battle1") for c in forest(self.path)))

    def test_results(self):
        def writes(items,flag):
            return [a for a in forest(items) if a.get("lvar")==flag and "cmd" in a]
        for i in range(1,5):
            pg=self.path[i]
            self.assertEqual(pg["reqs"],tc.ACTIVE+[tc.flag(tc.STEP,i)])
            self.assertEqual(pg["cmdblock"][0]["reqs"],pg["reqs"])
        for ix,p in enumerate(self.path[1:4]):
            choices=[a for a in forest(p) if a["cmd"]=="cmd_choices"]
            self.assertEqual(len(choices),1)
            for j,block in enumerate(choices[0]["cmdblocks"]):
                self.assertEqual(len(writes(block,"G626")),int(j==int("010"[ix])))
        self.assertEqual(writes(self.path,"G060"),[dict(cmd="cmd_compute",lvar="G060",op="+=",rvar=1)])
        self.assertEqual(writes(self.path,"G624"),[tc.setv("G624")])
        self.assertEqual(writes(self.path,"G625"),[tc.setv("G625")])
        verdict=next(c for c in forest(self.path[-1]) if c.get("reqs")==[tc.flag("G626",2,">=")])
        self.assertEqual([len(writes(arm,"G060")) for arm in verdict["cmdblocks"]],[1,0])
        self.assertEqual(self.path[-1]["cmdblock"][0]["cmdblocks"][0][-1]["rvar"],77)

    def test_regeneration(self):
        for old in (self.prior,self.v):
            maps={"M287":{"event":deepcopy(old)}}
            reg={}
            tc.apply(maps,reg)
            a=deepcopy(maps)
            tc.apply(maps,reg)
            self.assertEqual(a,maps)
            self.assertEqual([maps["M287"]["event"][f"#{n}#"]["pos"] for n in (3,84,2,10)],
                             [[52,4,13,2],[63,4,15,0],[56,4,14,2],[56,4,21,2]])
            for n in (1,4,6,7,8,9):
                self.assertEqual(a["M287"]["event"][f"#{n}#"],old[f"#{n}#"])
        bad=deepcopy(self.prior)
        bad["#84#"]={}
        self.assertRaises(ValueError,tc.apply,{"M287":{"event":bad}},{})
        self.assertRaises(ValueError,tc.apply,{},{"G1937":{"type":1}})
        markers=(PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertEqual(markers.count(json.dumps(tc.marker())),1)
        objectives=json.loads((ROOT/"tools/_objectives.json").read_bytes())
        self.assertEqual(objectives[422:426],list(tc.OBJECTIVES))


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for name in (CASES if sys.argv[2]=="all" else sys.argv[2:]):
            (engine if sys.argv[1]=="--engine" else verify)(name)
    else:unittest.main()
