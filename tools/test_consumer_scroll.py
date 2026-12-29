"""The Consumer at Mitsuhide's torii. Run --engine all on an isolated playbot bench, in order."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import consumer_scroll as rt
import playbot
from test_ridge_torches import BASE as CLIMB, FULL, OUT, PROJ, ROOT, SAVE
from test_torch_claims import LEAVE, RETURN, forest, TRACE as CROWD

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE=CLIMB+",G627,G1938=6,G1227=75"
CROSS=[TRACE if c==CROWD else c for c in LEAVE+RETURN]
APPROACH=["goto 50 16.5 9600","shot @name_approach"]
CHECK=["goto 54.9 16 8100","face 56 16","wait 701",TRACE,"shot @name_challenge","hold z 107"]
WIN=["until G641 110000","wait 11900",TRACE,"shot @name_fallen"]
GATHER=["goto 54.69 15.62 8300","face 56 15.6","wait 694","shot @name_snow","hold z 120","wait 8740",TRACE]
KEIKI=["goto 49.7 14.9 13300","face 48 14.5","wait 686","shot @name_keiki","hold z 114","wait 10100",TRACE]
BACK=["goto 45.68 17.0 13200","face 44 17","wait 726","shot @name_lamp","hold z 110",
      "untilmap M285 32000","wait 24000",TRACE]
END="G641,G628,G1939=4,G1227=431"
CASES="decline wait hold choose counsel unlock savekeep leave legacy owner chosen flag interrupted early completed loss".split()


def route(k):
    # actions, selection, local save, existing fixture, clock, flags, companions
    if k=="decline":return APPROACH+CHECK+["wait 4950",TRACE],"1",True,None,12.24,"",FULL
    if k=="wait":return CHECK+WIN,"0",True,"decline",0.,"",FULL
    if k=="hold":return CROSS+APPROACH+GATHER,"0",True,"wait",0.,"",FULL
    if k=="choose":return CROSS+KEIKI,"0",True,"hold",0.,"",FULL
    if k=="counsel":return BACK,"1",False,"choose",0.,"",FULL
    if k=="unlock":return APPROACH+CHECK+WIN,"0",True,None,.42,"",FULL
    if k=="savekeep":return GATHER,"1",True,"unlock",0.,"",FULL
    if k=="leave":return CROSS+APPROACH+GATHER+BACK,"1",False,"savekeep",0.,"",FULL
    if k=="legacy":return APPROACH+GATHER,"1",False,None,23.55,"G641,G625=0,G626=1,G060=12",""
    if k=="flag":return APPROACH+GATHER,"",False,None,.37,"G641,G629",""
    if k=="owner":return CROSS,"",False,None,1.2,"G641",""
    if k=="chosen":return CROSS,"",False,None,21.42,END+",G629",FULL
    if k=="interrupted":return APPROACH+CHECK+["wait 5000",TRACE],"1",False,None,8.16,"G1939=1",""
    if k=="early":return APPROACH+CHECK+["wait 5200",TRACE],"0",False,None,20.4,"G627=0,G1938=0",""
    if k=="completed":return APPROACH+CHECK+["wait 5600",TRACE],"0",False,None,22.1,"G628,G641,G642,G630",""
    if k=="loss":return APPROACH+CHECK+["wait 35000",TRACE],"0",False,None,23.25,"",""
    # Historical binaries from the original M287, before the G1939 declaration.
    if k=="prior":return GATHER,"1",False,"stranded",0.,"",FULL
    if k=="before":return CHECK+WIN,"0",False,"start",0.,"",FULL
    raise KeyError(k)


def engine(k):
    name="scroll_"+k
    commands,answers,save,seed,hour,extra,party=route(k)
    steps=["wait 6500",TRACE,"shot @name_entry",*commands,"wait 610","shot @name_end"]
    path=Path("tmp")/("scroll_"+uuid.uuid4().hex+".bin")
    args=["scrolltrace "+name,"encinc 0"]
    if k in ("wait","unlock","before"):args.append("tank")
    if k=="loss":args.append("scrollweak")
    if k in ("chosen","owner"):args.append("item I169x1")
    if not seed:args.append("clock "+str(hour))
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    mid,x,z="M287",44,16.3
    v=BASE+(","+extra if extra else "")
    slot=None
    if seed:
        data=(OUT/("scroll_"+seed)/"state.bin").read_bytes()
        assert len(data)>1024
        mid,x,z,v,party="M903",17,11,"G000",""
        steps[:0]=["untilmap M287 34000","wait 14000"]
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        with slot.open("xb") as f:f.write(data)
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name) for s in steps]+["wait 830"],
                vars_=v,choice=",".join(answers) or "0",lead="P104",lv="1" if k=="loss" else "53",party=party,
                hidden=True,quiet=True,fast=True,extra=args,secs=303)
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
    def read(x):
        return (OUT/("scroll_"+x)/"log.txt").read_text(errors="replace")
    log=read(k)
    def rows(key,data=log):
        return [l.split()[1:] for l in data.splitlines() if l.startswith("["+key+"] ")]
    _,_,save,seed,hr,_,team=route(k)
    trace=rows("CONSUMER")
    goals=rows("SCROLL-GOAL")
    parties=rows("SCROLL-PARTY")
    print(k,[(r[0],r[1],r[2],r[4],r[9]) for r in trace],flush=True)
    assert "BOT finished" in log and not any(t in log for t in (
        "NOT set","NOT reached","BOT STUCK","BOT jump","BOT detour"," threw ","AN ERROR",
        "runtime error","Exception in thread","is undefined")),k
    assert len(parties)==len(trace)>0
    assert re.findall(r"\bP\d{3}"," ".join(parties[0]))==["P104"]+(team.split(",") if team else [])
    if save:assert "[WICKET-SAVE] M287" in log
    if seed:
        assert "LOADSAVE done on M287" in log
        if k not in ("prior","before"):
            prev=read(seed)
            last=rows("CONSUMER",prev)[-1]
            assert last[:2]+last[4:14]==trace[0][:2]+trace[0][4:14]
            assert rows("SCROLL-PARTY",prev)[-1]==parties[0]
            assert float(trace[0][2])>=float(last[2])-.01
    fighting=k in ("wait","unlock","before","loss")
    assert log.count("BOT battle shot 1 M845: Hioninmaru, Painted Cultist, Painted Cultist, Painted Cultist")==int(fighting)
    assert log.count("Night. Torches again - fewer, brighter.")==int(fighting)
    assert log.count("The Consumer\" lies in the snow")==int(fighting and k!="loss")
    assert log.count("Keiki locks it away.")==int(k=="choose")
    assert log.count('Got "The Consumer".')==int(k in ("savekeep","legacy","prior"))
    picks="".join(re.findall(r"^\[RT\] CHOICE (\d):",log,re.M))
    assert picks=={"decline":"1","wait":"0","hold":"0","savekeep":"1","legacy":"1","prior":"1",
                   "interrupted":"1"}.get(k,""),(k,picks)
    if k=="loss":
        assert "DEFEATED..." in log and trace[-1][0]=="M000" and "victory bonus:" not in log
        assert all(r[4:9]==["0"]*5 for r in trace)
        print("loss PASS",flush=True)
        return
    if k not in ("completed","early"):assert len(goals)==len(trace),(goals,trace)
    if k in ("hold","choose","leave","owner","chosen"):
        assert [x[0] for x in trace][:3]==["M287","M795","M287"]
        assert trace[0][4:14]==trace[1][4:14]==trace[2][4:14]
    clock=[int(r[1])*24+float(r[2]) for r in trace]
    assert clock==sorted(clock),clock
    for i,r in enumerate(trace):
        mid,s=r[0],int(r[4])
        assert int(r[3])==0 and float(r[14])==15.
        assert r[10:12]==(["0","12"] if k=="legacy" else ["1","13"])
        if mid=="M285":
            assert k in ("counsel","leave") and r[12:14]==["1","0"]
            assert parties[i]==parties[0] and r[9]=="432"
            assert "By morning two envoys" not in log
            assert goals[i]==["M285","40.45","7.00"]
            continue
        assert r[1]=="0" and parties[i]==parties[0]
        if k in ("completed","early"):continue
        assert r[5:7]==[str(int(s>=2)),str(int(s==4))]
        assert int(r[9])==[75,75,429,430,431][s]
        expected=[["M287","28.00","8.00"]]*2+[["M287","28.00","7.80"],
                   ["M287","24.00","7.25"],["M287","22.00","8.50"]]
        assert goals[i]==(["M285","40.00","8.50"] if mid=="M795" and s==4 else expected[s]),(i,r,goals)
    assert int(trace[-1][4])=={"wait":2,"unlock":2,"before":2,"decline":0,"early":0,
                              "interrupted":1,"completed":0,"hold":3}.get(k,4)
    kept=k in ("leave","legacy","chosen","prior","savekeep","owner")
    assert trace[-1][7:9]==(["1","0"] if k=="flag" else [str(int(kept))]*2)
    if k in ("counsel","leave"):assert trace[-1][0]=="M285"
    if k=="wait":assert 20.<=clock[-1]<20.18
    if k in ("before","unlock"):assert .38<=clock[-1]<1.
    if k=="decline":assert clock[-1]<13.
    shots=rows("SCROLL-BODY")
    for row in shots:
        assert 2.0<float(row[2])<2.18,row
        if row[1]=="6":assert row[-2:]==["28.000","8.500"]
    if fighting:
        assert {r[1] for r in shots if r[0]=="circle868"}=={"0","6","7","8","91"}
        assert "victory bonus:" in log
    if k in ("hold","prior","legacy","savekeep"):
        grip=rows("SCROLL-GRAB")
        assert len(grip)==4
        for t in grip:
            x,y,z,u,v,w,a,b,c=map(float,t[1:])
            assert max(abs(x-a),abs(y-b),abs(u-a),abs(v-b))<.045,t
            assert min(z,w)+.08<c<max(z,w)-.08
    if k=="choose":
        hand=[tuple(map(float,r[3:6])) for r in shots if r[0]=="give1450"]
        assert len(hand)==2 and max(abs(a-b) for a,b in zip(*hand))<.16
        assert rows("SCROLL-VISIBLE")[-1][-3:]==["1","1","1"]
    print(k,"PASS",flush=True)


class ConsumerScroll(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        cls.ev=json.loads((PROJ/"data/map.json").read_bytes())["M287"]["event"]
        cls.original=gen_maps.make("M287")[1].ev
        cls.trip=[cls.ev[f"#{n}#"] for n in (9,87,88,89)]
        cls.cmds=list(forest(cls.trip))

    def test_dialogue(self):
        def lines(nodes):
            return sorted((a["name"],a["text"],a["key"]) for a in forest(nodes) if a["cmd"]=="cmd_showmsg")
        old=self.original["#9#"]
        self.assertEqual(lines(old),lines(self.trip))
        take=next(a for a in forest(old) if a["cmd"]=="cmd_choices")
        pick=next(a for a in forest(self.ev["#87#"]) if a["cmd"]=="cmd_choices")
        self.assertEqual([take[k] for k in ("text0","text1")],[pick[k] for k in ("text0","text1")])
        self.assertFalse(pick["backenable"])
        self.assertEqual([a for a in self.cmds if a["cmd"]=="cmd_itemop"],
                         [a for a in forest(old) if a["cmd"]=="cmd_itemop"])
        self.assertEqual(self.ev["#89#"]["page"][1]["cmdblock"][0]["cmdblocks"][0],
                         old["page"][0]["cmdblock"][0]["cmdblocks"][0][13:])
        self.assertNotIn("cmd_memberop",{a["cmd"] for a in self.cmds})

    def test_stage_replay(self):
        f=deepcopy(self.original)
        d={"M287":{"event":f}}
        g={}
        rt.apply(d,g)
        a=deepcopy(d)
        rt.apply(d,g)
        self.assertEqual(d,a)
        self.assertEqual(set(g),{"G1939"})
        # Generated maps acquire performance annotations in another pass.
        def canonical(page):
            c=deepcopy(page)
            for msg in forest(c):
                if msg["cmd"]=="cmd_showmsg":
                    for key in ("zoom","emo","act"):msg.pop(key,None)
            return c
        for n in (6,7,8,9,87,88,89,90,91):
            self.assertEqual(canonical(f[f"#{n}#"]),canonical(self.ev[f"#{n}#"]))
        self.assertRaises(ValueError,rt.apply,d,{"G1939":{"type":1}})
        del f["#91#"]
        self.assertRaises(ValueError,rt.apply,d,{})
        old=deepcopy(self.original)
        old["#90#"]={}
        self.assertRaises(ValueError,rt.apply,{"M287":{"event":old}},{})

    def test_uninterrupted_battle(self):
        battle=[a for a in self.cmds if a["cmd"]=="cmd_battle1"]
        self.assertEqual([(a["gid"],a["losefunc"]) for a in battle],[(81,0)])
        a=self.cmds.index(battle[0])
        self.assertLess(self.cmds.index(rt.setv("G1939",1)),a)
        self.assertEqual(self.cmds[a+1:a+3],[rt.setv("G1939",2),rt.setv("G641")])
        self.assertEqual([a for a in self.cmds[:a] if a.get("lvar")=="G641"],[])
        self.assertTrue(next(c for c in self.cmds if c["cmd"]=="cmd_showmsg")["rtKeepClock"])
        for n in (7,8,91):
            self.assertEqual(self.ev[f"#{n}#"]["mdlid"],"EP420")
            self.assertIn(rt.flag("G641",False),self.ev[f"#{n}#"]["reqs0"])
        self.assertEqual(self.ev["#6#"]["mdlid"],"EP424")
        self.assertEqual(self.ev["#88#"]["mdlid"],"EP580")

    def test_recovery(self):
        for n,gate in ((9,rt.FIGHT),(87,rt.LOOT),(88,rt.COUNCIL),(89,rt.HOME),(90,rt.INTERRUPTED)):
            p=self.ev[f"#{n}#"]["page"][-1]
            self.assertEqual(p["reqs"],gate)
            self.assertEqual(p["cmdblock"][0]["reqs"],gate)
        self.assertEqual(rt.INTERRUPTED,[rt.flag("G627"),rt.flag("G628",False),rt.flag("G641"),rt.flag("G1939",0),
                                         rt.flag("G642",False),rt.flag("G630",False),rt.flag("G1730",False)])
        seen=[a["cmd"] for a in forest(self.ev["#90#"])]
        self.assertFalse({"cmd_battle1","cmd_itemop","cmd_choices"} & set(seen))
        z=self.ev["#87#"]["page"][-1]["cmdblock"][0]["cmdblocks"][0][-1]["cmdblocks"]
        self.assertNotIn(rt.setv("G628"),z[0])
        self.assertEqual(z[0][-2:],[rt.setv("G1939",3),rt.obj(430)])
        valid=z[1][-1]["cmdblocks"][0]
        self.assertIn(rt.setv("G629"),valid)
        self.assertEqual(valid[-3:],[rt.setv("G628"),rt.setv("G1939",4),rt.obj(431)])

    def test_markers(self):
        marks=(PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertEqual(marks.count(json.dumps(rt.marker())),1)
        self.assertNotIn('["W",', "\n".join(s for s in marks.splitlines() if '["M287", 28.0,' in s))
        self.assertEqual(json.loads((ROOT/"tools/_objectives.json").read_bytes())[428:431],list(rt.OBJECTIVES))


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for name in (CASES if sys.argv[2]=="all" else sys.argv[2:]):
            (engine if sys.argv[1]=="--engine" else verify)(name)
    else:unittest.main()
