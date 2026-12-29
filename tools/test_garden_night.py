"""Native regression for both ways into the garden. Run --engine all in order."""
from pathlib import Path
import re
import json
import unittest
import sys
import uuid
from copy import deepcopy
import playbot
import snow_window as night

HERE=Path(__file__).resolve()
ROOT=HERE.parents[1]
PROJ=ROOT/"_tools/rpgcobo-tool/project"
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(HERE.with_suffix(".sk"))
SAVE="evalf "+str(HERE.with_name("test_treaty_wicket.sk"))
RETURN=["wait 1190","untilmap M286 39500","wait 1500"]
POND=["goto 40 23.8 10900","goto 46 18.69 13100","face 46 16","wait 740",
      "hold z 117",*RETURN]
PORCH_CHECK="evalf "+str(HERE.with_name("test_garden_porch.sk"))
PORCH=["goto 40 25.7 13500","face 40 27","wait 600",PORCH_CHECK,"shot @case_veranda","hold z 122"]
WALK=RETURN+POND+PORCH
HOME=["until G622 25500","untilmap M285 28700","wait 2230",TRACE,"shot @case_done"]
LEAVE=["goto 36 19.4 11600","goto 29 19.4 8500","goto 6 20 25100","hold left 1220","untilmap M285 27300","wait 6090",TRACE,"shot @case_street"]
MAID=["goto 87 25.5 6900","face 87.5 28.5","wait 510","hold z 120",*RETURN,TRACE,"shot @case_snow"]
INN=["goto 17 12.61 7900","face 17 15","wait 525","hold z 117"]
TOWN=["goto 92 25 7900","hold up 614","untilmap M935 34000","wait 2750",TRACE]
FLAGS=("G585,G604,G615,G616,G617,G618,G619,G620,G621,G1227=72,G586,G590,G591,G1661,G597,G598,"
       "G600,G602,G603,G610,G611,G612,G613,G614,G645")
CASES="bed street back report tell quiet host empty refused evening ordinary named done edge".split()


class FirstNight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        db=json.loads((PROJ/"data/map.json").read_bytes())
        cls.live={mid:db[mid] for mid in ("M285","M286")}
        cls.source={mid:gen_maps.make(mid)[1].ev for mid in cls.live}
        block=cls.source["M286"]["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        assert "Morning. Objective:" in block[10]["text"]
        block.insert(11,dict(night.setv("G1227",76),desc="RT objective"))
        cls.garden=cls.live["M286"]["event"]

    def test_preserved_visit(self):
        g=self.garden
        self.assertTrue(night.installed(g))
        self.assertEqual(g["#2#"]["pos"],[46,4,14,2])
        self.assertEqual(g["#80#"]["pos"],[40,4,27.3,2])
        self.assertEqual(g["#3#"]["page"][1]["reqs"],night.step(1))
        self.assertEqual(g["#79#"]["reqs0"],night.step(2,">="))
        self.assertEqual(g["#79#"]["page"][0]["trigger"],2)
        self.assertEqual(g["#81#"]["page"][1]["trigger"],6)
        original=self.source["M286"]["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        def body(i,page=1):
            return g[f"#{i}#"]["page"][page]["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual([c for c in body(81)+body(3) if c["cmd"]=="cmd_showmsg"],original[:7])
        self.assertEqual(body(81)[-2:],night.mark(1))
        self.assertEqual(body(3)[-1],dict(original[9],cmdblocks=[night.mark(2),night.mark(3)]))
        end=body(79,0)
        decision,greeting=[c for c in end if c["cmd"]=="cmd_if"]
        self.assertEqual(decision["reqs"],[night.flag("G1768",2)])
        self.assertEqual([branch[2:] for branch in decision["cmdblocks"]],original[9]["cmdblocks"])
        self.assertEqual(greeting["reqs"],[night.flag("G1769")])
        self.assertEqual(greeting["cmdblocks"][0][-1],night.MORNING)
        ix=end.index(greeting)
        self.assertEqual(end[ix-2:ix],original[10:12])
        self.assertEqual(end[ix+1:],original[7:9]+[night.setv("G1768",0),night.setv("G1769",False)]+original[12:])

    def test_partial_generation(self):
        import treaty_wicket
        for fresh in ([],["M285"],["M286"],["M285","M286"]):
            d=deepcopy(self.live)
            for mid in fresh:
                d[mid]["event"]=deepcopy(self.source[mid])
            flags={}
            treaty_wicket.apply(d)
            night.apply(d,flags)
            for mid,ids in (("M285",(12,203)),("M286",(2,3,79,80,81))):
                for n in ids:
                    key=f"#{n}#"
                    live=self.live[mid]["event"][key]
                    rebuilt=d[mid]["event"][key]
                    if mid=="M285" and n==12:
                        # The two other visits gain separate objective setters later.
                        self.assertEqual(rebuilt["page"][2],live["page"][2])
                        self.assertEqual(rebuilt["reqs0"],live["reqs0"])
                    else:
                        self.assertEqual(rebuilt,live,(mid,n,fresh))
            snap=deepcopy(d)
            treaty_wicket.apply(d)
            night.apply(d,flags)
            self.assertEqual(snap,d)

    def test_unrelated_access(self):
        g=self.garden
        self.assertIn("G1715",str(g["#77#"]))
        self.assertIn("G2435",str(g["#78#"]))
        self.assertIn("SE350",str(g["#78#"]))
        self.assertEqual(g["#78#"]["pos"],[52,4,10,2])
        self.assertEqual(g["#76#"]["dest"]["mapid"],"M285")
        for n in (79,80,81):
            d=deepcopy(self.live)
            d["M286"]["event"]=deepcopy(self.source["M286"])
            d["M286"]["event"][f"#{n}#"]=g["#78#"]
            self.assertRaises(ValueError,night.apply,d,{})
        self.assertRaises(ValueError,night.apply,deepcopy(self.live),{night.STEP:{"type":1}})

    def test_standard_inn(self):
        macro=json.loads((PROJ/"data/macro.json").read_bytes())
        stay=macro["X014"]["cmdblock"][5]["cmdblocks"][0]
        original=deepcopy(stay)
        night.hotel(stay)
        self.assertEqual(stay,original)
        self.assertEqual(stay[-3],night.either([night.flag("W")],[night.setv("G1769")],[night.MORNING]))
        self.assertEqual(stay[-2]["desc"],"RT reserve rest")
        self.assertEqual(stay[-1]["code"],"::Rokugan.innRestQuest();")
        self.assertEqual(stay[-4]["code"],"W = ::Rokugan.snowBooking();")
        night.restore_hotel(stay)
        self.assertEqual(stay[15],night.MORNING)
        night.hotel(stay)
        self.assertEqual(stay,original)


def route(k):
    # case, native start, flags, answer(s), clock, party, commands, snapshot, source
    street=("M285",87,25.5)
    room=("M935",17,10)
    main="P102"
    if k=="bed":
        return ("M285",92,24),FLAGS,"0",23.92,main,TOWN+INN+RETURN+[TRACE,"shot @case_bed"],True,None
    if k=="street":
        return street,FLAGS,"1",9.,main,LEAVE,True,("bed","M286")
    if k=="back":
        return street,FLAGS,"0",9.,main,["goto 84 24.5 6800"]+MAID+POND+[TRACE,"shot @case_choice"],True,("street","M285")
    if k=="report":
        return street,FLAGS,"0",9.,main,["goto 46 19.5 10000","goto 40 19.5 8700"]+LEAVE+MAID+PORCH+HOME,True,("back","M286")
    if k=="tell":
        return street,FLAGS,"0",21.5,main,MAID+POND+[TRACE,"shot @case_choice"]+PORCH+HOME,False,None
    if k=="quiet":
        return street,FLAGS,"1",21.5,"",MAID+POND+[TRACE],True,None
    if k=="host":
        return street,FLAGS,"0",10.,main,PORCH+HOME,False,("quiet","M286")
    if k=="empty":
        return room,FLAGS+",G293=7,G294=2","0,1",.01,"P133,P132,P131",INN+RETURN+[TRACE]+POND+[TRACE]+PORCH+HOME,False,None
    if k=="refused":
        return room,FLAGS,"2",18.5,main,INN+["wait 5300",TRACE],False,None
    if k=="evening":
        return room,FLAGS,"1",14.,main,INN+["wait 9300",TRACE],False,None
    if k=="ordinary":
        return room,FLAGS+",G622,G624,G1227=76","0",.02,main,INN+["wait 15900",TRACE],False,None
    if k=="named":
        return street,FLAGS,"0",10.,main,MAID+POND+[TRACE]+PORCH+HOME,False,("wicket_closed","M285")
    if k=="edge":
        # Diagonal approach with a companion. Enter the prompt from the pond.
        return ("M286",40.4,24.5),FLAGS+",G1768=2,G1227=417","0",22.,main,PORCH[1:]+HOME,False,None
    if k=="done":
        return street,FLAGS,"0",10.,main,["goto 87 25.5 6900","face 87.5 28.5","wait 550","hold z 117","wait 4730",TRACE],False,("report","M285")
    raise KeyError(k)


def engine(k):
    name="garden_"+k
    (mid,x,z),v,answer,hour,party,commands,save,seed=route(k)
    steps=["wait 6410",TRACE,*commands]
    if save:steps.append(SAVE)
    slot=None
    path=Path("tmp")/("garden_"+uuid.uuid4().hex+".bin")
    args=["clock "+str(hour),"moontrace "+name]
    if save:args.append("wicketsave "+path.as_posix()+" 1")
    if seed:
        old=seed[0] if seed[0].startswith("wicket_") else "garden_"+seed[0]
        if old=="wicket_closed" and not (OUT/old/"state.bin").is_file():
            import test_treaty_wicket
            test_treaty_wicket.engine("closed")
        data=(OUT/old/"state.bin").read_bytes()
        assert len(data)>1024
        mid,x,z,party,v="M903",17,11,"","G000"
        # M285 can be visible before the restored party accepts movement.
        if seed[1]=="M285":
            steps.insert(1,"wait 4500")
        steps=[f"untilmap {seed[1]} 34100",*steps]
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        with slot.open("xb") as f:f.write(data)
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@case",name) for s in steps]+["wait 730"],vars_=v,choice=answer,
                                lv="51",lead="P104",party=party,hidden=True,quiet=True,fast=True,secs=258,extra=args)
        p=Path(playbot.TOOL)/path
        if save:
            snapshot=p.read_bytes()
            p.unlink()
            assert len(snapshot)>1024
        assert not late
    finally:
        if slot and slot.exists() and slot.read_bytes()==data:slot.unlink()
    verify(k)
    if save:
        (OUT/name/"state.bin").write_bytes(snapshot)


def verify(k):
    log=(OUT/("garden_"+k)/"log.txt").read_text(errors="replace")
    rows=[s.split()[1:] for s in log.splitlines() if s.startswith("[MOON] ")]
    print(k," ".join("%s/%s/%s:%s-%s"%(s[0],s[1],s[3],s[4],s[9]) for s in rows),flush=True)
    assert "BOT finished" in log and not any(e in log for e in ["NOT set","NOT reached","BOT STUCK",
        "BOT jump","BOT detour","Exception in thread"," threw ","AN ERROR","runtime error"]),k
    assert rows and all(s[2]=="0" and s[12]=="0" for s in rows)
    goals=[s.split()[1:] for s in log.splitlines() if s.startswith("[MOON-GOAL] ")]
    assert len(goals)==len(rows),(k,goals)
    teams=[s for s in log.splitlines() if s.startswith("[VISIT-PARTY] ")]
    assert len(teams)==len(rows) and len(set(teams))==1,(k,teams)
    if k=="empty":
        assert teams[0].startswith("[VISIT-PARTY] 7 2 ")
        assert re.findall(r"\bP\d{3}",teams[0])==["P104","P133","P132","P131"]
    if k in ("quiet","host"):assert re.findall(r"\bP\d{3}",teams[0])==["P104"]
    if k=="named":assert rows[0][6:9]==["0","0","1"]
    for row,goal in zip(rows,goals):
        if row[0]=="M286":
            assert row[4] in ("1","2","3") and row[6:8]==["0","0"]
            assert row[9]==str(415+int(row[4])) and float(row[13])==15.
            assert goal==(["M286","23.00","8.50"] if row[4]=="1" else ["M286","20.00","13.00"])
            if k=="edge":assert row[1]=="0" and 22.<=float(row[3])<22.15
            else:assert row[1]=="1" and 0.<=float(row[3])<.48
        elif row[0]=="M285" and row[4]!="0":
            assert goal==["M285","43.50","14.00"] and row[6:8]==["0","0"]
        elif row[0]=="M285" and row[6]=="1":
            assert goal[0]=="M287",goal
    traces=[s.split()[1:] for s in log.splitlines() if s.startswith("[NIGHT-PG] ")]
    for i,row in enumerate(r for r in rows if r[0]=="M286"):
        state={int(v[0]):v[2:] for v in traces[5*i:5*(i+1)]}
        assert (state[2][1]=="1")== (row[4]=="1"),state
        assert (state[80][1]=="1")== (row[4]=="2"),state
        assert (state[79][-1]=="2")== (row[4] in ("2","3")),state
    if route(k)[-1]:assert "LOADSAVE done on "+rows[0][0] in log
    if route(k)[-2]:assert "[WICKET-SAVE] "+rows[-1][0] in log
    final=rows[-1]
    if k in ("report","tell","host","empty","named","edge"):
        matches=re.findall(r"^\[VERANDA\] (\S+) (\S+) (\d+) (\d+) (\d+)",log,re.M)
        assert len(matches)==1 and matches[0][2:]==("1","1","1"),matches
        if k=="edge":
            assert abs(float(matches[0][0])-40.4)<.06 and 24.35<=float(matches[0][1])<=24.56
    if k=="bed":assert final[0]=="M286" and final[4:10]==["1","1","0","0","0","416"]
    if k=="street":assert final[0]=="M285" and final[4:10]==["1","1","0","0","0","416"]
    if k=="back":assert final[0]=="M286" and final[4:10]==["2","1","0","0","0","417"]
    if k=="quiet":assert final[0]=="M286" and final[4:10]==["3","0","0","0","0","418"]
    if k in ("report","tell","host","named","empty","done","edge"):
        assert final[0]=="M285" and final[4:10]==["0","0","1",str(int(k not in ("host","empty"))),"1","76"]
        assert int(final[1])==1 and 8.29<=float(final[3])<8.48,final
    if k in ("refused","evening","ordinary"):
        assert final[0]=="M935" and final[4:6]==["0","0"] and final[9]==rows[0][9]
        assert int(final[1])==int(k=="ordinary")
        assert abs(float(final[3])-{"refused":18.5,"evening":18.,"ordinary":6.}[k])<.17
    for cue,passes in [("Through the window:",["bed","empty","tell","quiet","named"]),
                       ("Hello, little Void.",["back","empty","tell","quiet","named"]),
                       ("Then I'll watch her.",["report","tell","named","edge"]),
                       ("Haruki carries it alone.",["host","empty"]),
                       ("Morning. Objective:",["report","tell","host","empty","named","edge"]),
                       ("Good morning!",["report","empty","ordinary"])]:
        assert log.count(cue)==int(k in passes),(k,cue)
    if k in ("report","empty"):assert log.index("Good morning!")>log.index("Morning. Objective:")
    print(k,"PASS",flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in (CASES if sys.argv[2]=="all" else sys.argv[2:]):
            (engine if sys.argv[1]=="--engine" else verify)(k)
    else:unittest.main()