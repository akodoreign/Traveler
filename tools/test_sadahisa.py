"""Native scholar routes. Run --engine all in order on a development bench."""
from pathlib import Path
import json
import sys
import unittest
from copy import deepcopy
import re
import uuid
import playbot
import sadahisa as h
from test_garden_night import ROOT,PROJ,OUT,SAVE,INN,FLAGS as NIGHT

HERE=Path(__file__).resolve()
TRACE="evalf "+str(HERE.with_suffix(".sk"))
BASE=NIGHT.partition(",G618")[0]+",G1227=71,"+NIGHT.partition("G1227=72,")[-1]
ROOM=("M935",17,10)
STREET=("M285",87,25.5)
LATCH=("M285",75,25)
TAP=["wait 535","hold z 112"]
MAID=["face 87.5 28.5",*TAP]
WEST=["goto 80.8 24.75 10000","goto 75 24 12000"]
DOOR=["goto 75 27.16 9700","face 75 29","shot @case_entry",*TAP,"untilmap M629 24000","wait 3100",TRACE,"shot @case_room"]
DESK=["goto 16 17.7 9200","face 16 19.9",*TAP,"until G618 24700","wait 4550",TRACE,"shot @case_wisp"]
GHOST=["goto 12 17.4 8800","face 11.75 20",*TAP,"until G1868 17800","wait 2350",TRACE]
GUIDE=["goto 16 13 9200","shot @case_follow","goto 18 9.56 7100","face 18 7",*TAP,
       "until G619 14800","wait 2550",TRACE]
SOUTH=["goto 18 9.6 10000","face 18 7.5",*TAP,"untilmap M285 29100","wait 6300",TRACE,"shot @case_door"]
PRY=["goto 25 11.15 11300","face 25 13.3",*TAP,"until G1868 11100","wait 3100",TRACE,"shot @case_secret"]
TAKE=["face 25 13.3",*TAP,"until G620 22000","wait 3000",TRACE,"shot @case_done"]
TAG=["goto 76.33 19.4 10200","goto 71 17.7 8800","goto 57 18.22 11000","goto 56 23.5 11200","face 56 26",*TAP,"until G621 10200","wait 7400",TRACE,"shot @case_hand"]
CLOSE=["wait 2700",TRACE]
CASES="bed desk detour spirit threshold plank resume tag old ghost scroll letter finished before later late cross assist stay refuse wait invest interrupted".split()


def nested(root):
    if isinstance(root,list):
        for value in root:
            yield from nested(value)
    if isinstance(root,dict):
        if "cmd" in root:
            yield root
        for value in root.values():
            yield from nested(value)


def lines(row):
    return [(c.get("name"),c["text"]) for c in nested(row) if c["cmd"]=="cmd_showmsg"]


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        data=json.loads((PROJ/"data/map.json").read_bytes())
        cls.room=data["M629"]["event"]
        cls.town=data["M285"]["event"]
        cls.maps={k:data[k] for k in ("M285","M338","M629")}
        cls.source=gen_maps.make("M285")[1].ev

    def test_discoveries(self):
        desk=self.room["#3#"]
        source=lines(self.source["#12#"]["page"][1])
        self.assertEqual(source[0],("","Night falls over the treaty city."))
        self.assertEqual(lines(desk),source[1:])
        self.assertTrue(next(c for c in nested(desk) if c.get("text","").startswith("Night."))["rtKeepClock"])
        def active(n):return self.source[f"#{n}#"]["page"][1]
        self.assertEqual(lines([self.room["#10#"],self.room["#1#"]]),lines(active(10)))
        self.assertEqual(lines(self.room["#11#"]["page"][1::2]),lines(active(11)))
        self.assertEqual(lines(self.town["#8#"]["page"][1]),lines(active(8)))
        self.assertEqual(self.town["#8#"]["page"][1]["cmdblock"][-5]["code"],'::rpgvar["G1398"] = 1072;')
        for key,n in (("G618",3),("G619",1),("G620",11)):
            writes=[c for c in nested([self.town,self.room]) if c.get("lvar")==key]
            self.assertEqual(writes,[h.setv(key)])
            self.assertIn(writes[0],list(nested(self.room[f"#{n}#"])))
        self.assertNotIn("I169",str(self.room))
        self.assertEqual(self.room["#9#"]["mdlid"],"EP438")
        self.assertEqual(self.room["#4#"]["mdlid"],self.town["#14#"]["mdlid"])
        self.assertEqual(self.room["#4#"]["reqs0"],[h.flag("G618",False)])

    def test_access(self):
        self.assertEqual(self.town["#10#"]["pos"],[75,4,29,2])
        self.assertEqual(self.town["#12#"]["page"][1]["reqs"],h.FIRST)
        self.assertEqual(self.town["#205#"]["page"][1]["reqs"],h.GREET)
        self.assertIn(h.MORNING,list(nested(self.town["#205#"])))
        self.assertIn(h.setv(h.DAWN,0),list(nested(self.town["#205#"])))
        index=json.loads((PROJ/"resource/native_environment/index.json").read_bytes())
        latch=next(d for d in index["M285"]["doors"] if d["event"]==204)
        self.assertEqual([latch["x"],latch["z"]],[37.5,14.882])
        self.assertEqual(latch["alternateOpen"],h.QUIET+[h.flag("G618")])
        self.assertEqual(self.town["#204#"]["reqs0"],h.QUIET+[h.flag(h.STEP,1,">=")])
        self.assertFalse(self.room["#1#"]["page"][0]["reqs"])
        self.assertEqual(self.room["#1#"]["page"][0]["cmdblock"][0]["dest"]["mapid"],"M285")
        self.assertEqual(self.room["#1#"]["page"][1]["reqs"],h.BLESS+[h.flag(h.STEP,2)])
        self.assertEqual(self.room["#11#"]["page"][3]["reqs"],h.BOARD+[h.flag(h.STEP,3)])

    def test_guides(self):
        text=(PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        gates={};beats=[]
        h.marker_rows(gates,beats)
        self.assertIn('["M285>M629"] = '+json.dumps(gates["M285>M629"]),text)
        for b in beats:self.assertEqual(text.count(json.dumps(b)),1)
        self.assertIn('M629 = [["M285", 9.0, 3.75, 1.17, 0.69]]',text)
        self.assertIn('M629 = ["M285"]',text)
        self.assertEqual(json.loads((ROOT/"tools/_objectives.json").read_bytes())[418:422],list(h.OBJECTIVES))

    def test_partial_rebuild(self):
        import treaty_wicket, snow_window
        original=deepcopy(self.maps)
        v={}
        h.apply(original,v)
        self.assertEqual(original,self.maps)
        v[h.STEP]=dict(type=1)
        self.assertRaises(ValueError,h.apply,deepcopy(original),v)
        for populated in (False,True):
            copy=deepcopy(original)
            if not populated:del copy[h.MID]
            e=copy["M285"]["event"]
            for n in (8,9,10,11,12):
                e[f"#{n}#"]=deepcopy(self.source[f"#{n}#"])
            for n in (204,205):del e[f"#{n}#"]
            # The stage pass runs after the three objective markers.
            for n,goal in ((8,72),(11,73),(12,74)):
                cb=e[f"#{n}#"]["page"][1]["cmdblock"]
                ix=next(i for i,c in enumerate(cb) if "Objective:" in c.get("text",""))
                cb.insert(ix+1,dict(h.setv("G1227",goal),desc="RT objective"))
            treaty_wicket.guest_house(e)
            snow_window.approach(e["#12#"])
            bad=deepcopy(copy)
            bad["M285"]["event"]["#204#"]={}
            self.assertRaises(ValueError,h.apply,bad,{})
            h.apply(copy,{})
            for n in (204,205):self.assertEqual(e[f"#{n}#"],self.town[f"#{n}#"])
            for n in (1,3,10,11):
                key=f"#{n}#"
                self.assertEqual(lines(copy["M629"]["event"][key]),lines(self.room[key]))
            check=deepcopy(copy)
            h.apply(copy,{})
            self.assertEqual(check,copy)


def route(k):
    # location, flags, answers, time, team, commands, save snapshot?, prior snapshot
    v=BASE
    two="P102,P105,P131"
    if k=="bed":
        return ROOM,v,"0",20.25,two,INN+["untilmap M285 31500","until G1868 18800",*CLOSE],True,None
    if k=="desk":
        return STREET,v,"0",17.,two,WEST+DOOR+DESK,True,("bed","M285")
    if k=="detour":
        return STREET,v,"0",9.,two,SOUTH,True,("desk","M629")
    if k=="spirit":
        return LATCH,v,"0",19.,two,DOOR+GHOST+["goto 16 13 9900","shot @case_guide",TRACE],True,("detour","M285")
    if k=="threshold":
        return LATCH,v,"0",20.,two,GUIDE+SOUTH,True,("spirit","M629")
    if k=="plank":
        return LATCH,v,"0",22.,two,DOOR+PRY+SOUTH,True,("threshold","M285")
    if k=="resume":
        return LATCH,v,"0",7.,two,DOOR+["goto 25 11.13 9300"]+TAKE+SOUTH+["wait 4700",TRACE],True,("plank","M285")
    if k=="tag":
        return LATCH,v,"1",15.,two,TAG,True,("resume","M285")
    if k=="old":
        return STREET,v,"0",23.25,"",MAID+["until G1868 11200",*CLOSE]+WEST+DOOR+DESK+GHOST+GUIDE+PRY+TAKE+SOUTH,True,None
    if k=="v391load":
        return LATCH,v,"0",4.,"P131",DOOR[1:]+GHOST+GUIDE+PRY+TAKE+SOUTH,False,("v391","M285")
    if k=="ghost":
        return LATCH,v+",G618,G1227=74","0",16.,"P131",DOOR+GHOST+GUIDE,False,None
    if k=="scroll":
        return LATCH,v+",G618,G619,G1227=74","0",12.5,"P131",DOOR+PRY+TAKE,False,None
    if k=="letter":
        return LATCH,v+",G618,G619,G620,G1227=73","1",18.,"P131",TAG,False,None
    if k=="finished":
        return LATCH,v,"1",3.,two,["goto 58 22.5 8200","goto 58 17.8 10900","goto 72 17.6 12800","goto 76 19 7300",*DOOR[:5],*CLOSE],False,("tag","M285")
    if k=="before":
        return STREET,v,"1",14.25,"",MAID+CLOSE+WEST+DOOR[:5]+CLOSE,False,None
    if k=="later":
        return ROOM,v,"0",.2,"",INN+["untilmap M285 31000","until G1868 17900",*CLOSE],True,None
    if k=="late":
        return LATCH,v,"0",19.,two,DOOR+["goto 25 11.13 9300"]+TAKE+SOUTH+["wait 3200",TRACE],False,("plank","M285")
    if k=="cross":
        return LATCH,v,"0",7.,two,WEST+DOOR+DESK+SOUTH,False,("bed","M285")
    if k=="assist":
        return LATCH,v+",G618,G1227=74","0",23.,two,DOOR+[
            "goto 16.6 17.67 9800","face 16 19.9",*TAP,"wait 5900",TRACE,
            "goto 21 17.2 9600","goto 24 21.73 9500","face 24 22.25",*TAP,
            "wait 5900",TRACE,"goto 21 17.2 9800","goto 15 17.23 9400",*GHOST],False,None
    if k=="stay":
        return ROOM,v+",G618,G1869=30,G1227=74","0",23.9,"P131",INN+["wait 13600",TRACE],False,None
    if k=="refuse":
        return ROOM,v,"1",21.5,"",INN+["wait 6260",TRACE],False,None
    if k=="wait":
        return STREET,v,"0",8.,"",MAID+["until G1868 16000",*CLOSE],False,None
    if k=="interrupted":
        # The guest-house booking completed, but the old map transfer was
        # interrupted before the maid could turn to the scholars' house.
        return STREET,v+",G1869=30","1",8.,"P131",MAID+["until G1868 16000",*CLOSE],False,None
    if k=="invest":
        from test_envoy_house import FLAGS
        return LATCH,FLAGS+",G617,G618","0",17.,"P102",DOOR[:5]+CLOSE,False,None

    raise KeyError(k)


def engine(k):
    name="study_"+k
    (mid,x,z),v,answer,hour,party,commands,save,seed=route(k)
    steps=["wait 6920",TRACE,"wait 1870",*commands]
    if save:steps.append(SAVE)
    slot=None
    path=Path("tmp")/("study_"+uuid.uuid4().hex+".bin")
    args=["clock "+str(hour),"studytrace "+name]
    if k in ("late","cross"):args.append("studyadvance 9.5")
    if save:args.append("wicketsave "+path.as_posix()+" 1")
    if seed:
        original=OUT/("study_"+seed[0])/"state.bin"
        data=original.read_bytes()
        assert len(data)>1024
        mid,x,z,party,v="M903",17,11,"","G000"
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
        if slot and slot.exists():
            assert slot.read_bytes()==data
            slot.unlink()
    verify(k)
    if save:
        (OUT/name/"state.bin").write_bytes(snapshot)


def verify(k):
    log=(OUT/("study_"+k)/"log.txt").read_text(errors="replace")
    rows=[s.split()[1:] for s in log.splitlines() if s.startswith("[STUDY] ")]
    if k=="scroll":
        poses={r[1]:list(map(float,r[2:])) for r in map(str.split,log.splitlines()) if r and r[0]=="[LIFT]"}
        for beat in ("board","pry","take","read"):
            y,left,right,x,hand,z=poses[beat]
            assert 1.025<min(left,right)<1.14,(beat,left,right)
            if beat=="board":
                assert 11.85<x<12.16 and 1.03<hand<1.19 and 6.30<z<6.54,poses[beat]
    print(k," ".join("%s/%s/%s:%s:%s-%s"%(s[0],s[1],s[3],s[4],"".join(s[6:10]),s[10]) for s in rows),flush=True)
    assert "BOT finished" in log and not any(e in log for e in ["NOT set","NOT reached","BOT STUCK",
        "BOT jump","BOT detour","Exception in thread"," threw ","AN ERROR","runtime error"]),k
    assert rows and all(s[2]=="0" and s[5]=="0" for s in rows)
    teams=[s for s in log.splitlines() if s.startswith("[PARTY] ")]
    assert len(teams)==len(rows) and len(set(teams))==1,(k,teams)
    if route(k)[-1]:assert "LOADSAVE done on "+rows[0][0] in log
    if route(k)[-2]:assert "[WICKET-SAVE] "+rows[-1][0] in log
    expected={
        "bed":("M285",1,30,"0000",419), "desk":("M629",0,30,"1000",74),
        "detour":("M285",0,30,"1000",74), "spirit":("M629",2,30,"1000",420),
        "threshold":("M285",0,30,"1100",421), "plank":("M285",3,30,"1100",422),
        "resume":("M285",0,0,"1110",73), "tag":("M285",0,0,"1111",72),
        "old":("M285",0,0,"1110",73), "ghost":("M629",0,0,"1100",421),
        "scroll":("M629",0,0,"1110",73), "letter":("M285",0,0,"1111",72),
        "finished":("M285",0,0,"1111",72), "before":("M285",0,0,"0000",71),
        "later":("M285",1,6,"0000",419), "late":("M285",0,0,"1110",73),
        "cross":("M285",0,30,"1000",74), "assist":("M629",2,0,"1000",420),
        "stay":("M935",0,0,"1000",74), "refuse":("M935",0,0,"0000",71),
        "v391load":("M285",0,0,"1110",73), "wait":("M285",1,0,"0000",419), "invest":("M285",0,0,"1100",246),
        "interrupted":("M285",1,30,"0000",419)
    }
    row=rows[-1]
    assert (row[0],int(row[3]),int(row[4]),"".join(row[6:10]),int(row[10]))==expected[k],(k,row)
    hours=[float(s[1]) for s in rows]
    assert hours==sorted(hours),hours
    if k in ("bed","wait"):assert 22.<=hours[-1]<22.19,hours
    if k in ("late","cross"):assert 31.5<=hours[0]<hours[-1]<32.25,hours
    if k in ("resume","stay"):assert 30.<=hours[-1]<30.24,hours
    if k=="later":assert .2<=hours[-1]<.5
    if k not in ("bed","wait","resume","stay"):assert hours[-1]-hours[0]<.36,hours
    purse=[int(v) for v in re.findall(r"^\[PURSE\] (\d+)",log,re.M)]
    if purse or k in ("bed","later","refuse","stay"):
        assert len(purse)==len(rows) and len(set(purse))==1,(k,purse)
    for msg,keys in [
            ("Welcome, traveler.",["bed","later","refuse","stay"]),
            ("Good morning!",["resume","late","stay"]),
            ("A cry from the scholars' house.",["desk","old","cross"]),
            ("He'd found something",["desk","old","cross"]),
            ("A darkness that lives",["old","spirit","ghost","assist","v391load"]),
            ("lets Haruki lead him",["old","threshold","ghost","v391load"]),
            ("Beneath it: an old scroll",["old","plank","scroll","v391load"]),
            ("Written in fear.",["old","scroll","late","resume","v391load"]),
            ("It's Mieko's handwriting.",["tag","letter"])]:
        assert log.count(msg)==int(k in keys),(k,msg,log.count(msg))
    assert "Haruki can't sleep." not in log
    if k in ("bed","later","interrupted","wait","old"):
        assert log.count("[SCHOLAR] cry ")==1,k
    if k in ("bed","later"):
        assert float(row[12])<=13.4,(k,row)
    if k=="interrupted":
        assert "Wait here until 10 pm." not in log and hours[-1]<8.18
    if k=="finished":assert "The scholars' house. Quiet now." in log
    if k=="assist":
        for action in ("discern","listen","bless"):assert "[SCHOLAR] "+action+" " in log,action
    if k in ("desk","detour","spirit","threshold","plank","resume","late","cross","tag","assist"):
        assert re.findall(r"\bP\d{3}",teams[0])==["P104","P102","P105","P131"]
    if k in ("old","before","later","wait","refuse"):assert re.findall(r"\bP\d{3}",teams[0])==["P104"]
    if k in ("desk","old","cross"):
        assert "[BODY] side_tadaka" in log
        heights=[float(v) for v in re.findall(r"^\[BODY\] \S+ hand. \S+ (\S+)",log,re.M)]
        assert len(heights)==2 and all(1.355<y<1.432 for y in heights),heights
    doors=[float(x) for x in re.findall(r"^\[SHUTTER\] (\S+)",log,re.M)]
    town=[s for s in rows if s[0]=="M285"]
    assert len(doors)==len(town)
    for s,angle in zip(town,doors):
        open_=s[9]=="0" and k!="invest" and (int(s[3]) or s[6]=="1")
        assert abs(angle-(.908 if open_ else 0.))<.016,(s,angle)
    goals=[s.split()[1:] for s in log.splitlines() if s.startswith("[STUDY-GOAL] ")]
    assert len(goals)==len(rows)
    if k=="invest":
        assert all(g==["M628","11.00","8.50"] for g in goals),goals
    else:
        for s,g in zip(rows,goals):
            if s[9]=="1":target=["M935","8.50","7.50"]
            elif s[8]=="1":target=["M285","28.00","13.00"]
            elif s[0]=="M629":
                target=["M629"]+(["12.50","6.62"] if s[7]=="1" else ["9.00","3.75"] if s[3]=="2"
                          else ["5.88","9.96"] if s[6]=="1" else ["8.00","9.94"])
            elif s[3]=="1" or s[6]=="1":target=["M285","37.50","14.50"]
            elif int(s[4]):target=["M285","43.50","14.00"]
            else:target=["M935","8.50","7.50"]
            assert g==target,(k,g,target,s)
    print(k,"PASS",flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in (CASES if sys.argv[2]=="all" else sys.argv[2:]):
            (engine if sys.argv[1]=="--engine" else verify)(k)
    else:unittest.main()
