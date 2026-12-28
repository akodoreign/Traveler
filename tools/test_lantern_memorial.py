"""Closing the memorial. --engine all in order. Optional Council/keeper reloads use test_consumer_scroll saves."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import lantern_memorial as lm
import playbot
from test_consumer_scroll import BASE as FIRE, BACK, END, TRACE as SCROLL
from test_ridge_torches import FULL, OUT, PROJ, ROOT, SAVE
from test_torch_claims import forest

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE=FIRE+","+END
PIER=("M285",80,16)
INN=("M935",17,10)
DOOR=("M935",17,19.5)
KEIKI=("M285",66,18.5)
GATE=("M285",39.5,44)
CASES="defer launch pass west lodging other walk receive farewell solo rest east second ask quit after late interrupted old given full closed quiet prior absent trial open_case abort abort_step".split()


def check(x,z,ms):
    return [f"face {x} {z}","wait 695","hold z 111",f"wait {ms}",TRACE]


def cross(mid,wait=4290):
    return [f"untilmap {mid} 35000",f"wait {wait}",TRACE]


def door():
    return ["face 17 22","wait 710","shot @name_wing","hold z 119",*cross("M628")]


CLOSE=["goto 80.8 15.25 7300",*check(80.9,14,17640)]
STREET=["goto 80.8 16.76 8800","goto 95 19.8 15600","goto 95 25 7300","goto 92 25 8000","hold up 573",*cross("M935")]
LOBBY=["goto 21 12 7480","goto 21 18.8 8840","goto 17 19.5 7020",TRACE]
LEFT=["goto 12 14 9790","goto 12 21.2 8980",*check(12,23.6,4170)]
RIGHT=["goto 32 14 9790","goto 32 21.2 8980",*check(32,23.6,4170)]
OUTSIDE=["goto 22 10 11700","face 22 7","wait 705","hold z 112",*cross("M935")]
PAVEMENT=["goto 17 18.8 6100","goto 21 18.8 5400","goto 21 10 7100","goto 17 10 6200","hold down 860",*cross("M285",6200)]
MEET=["goto 22 11.75 8200",*check(22,13.6,8610)]
GIFT=check(66,21,19820)
GOODBYE=check(39.5,46,15140)


def route(k):
    # start / save fixture, commands, picks, save, hour, party, flags, extras
    if k=="defer":return PIER,CLOSE[:4]+["wait 3120",TRACE],"1",True,13.2,FULL,"",[]
    if k in ("abort","abort_step"):
        back=["goto 80.8 18.25 7200",CLOSE[0]] if k=="abort_step" else []
        retry=[*back,*CLOSE[1:3],TRACE,"shot @name_ready",*CLOSE[3:]]
        return PIER,[*CLOSE[:4],"wait 4910",TRACE,*retry],"0",False,21.3,FULL,"",["ritesabort"]
    if k=="launch":return ("M285","defer"),CLOSE,"0",True,0.,FULL,"",[]
    if k=="pass":return ("M285","launch"),STREET+LOBBY+check(17,22,3020),"1",True,0.,FULL,"",[]
    if k=="west":return ("M935","pass"),door()+LEFT+check(12,23.6,3970),"0",True,0.,FULL,"",[]
    if k=="lodging":return ("M628","west"),["goto 12 14 9670",*OUTSIDE,*PAVEMENT],"0",True,0.,FULL,"",[]
    if k=="other":return ("M285","lodging"),["hold up 740",*cross("M935"),*LOBBY,*door(),*RIGHT],"0",True,0.,FULL,"",[]
    if k=="walk":return ("M628","other"),["goto 32 14 9690",*MEET,*OUTSIDE,*PAVEMENT],"0",True,0.,FULL,"",[]
    if k=="receive":return ("M285","walk"),["goto 95 25 7400","goto 95 18 12300","goto 66 18.55 21600",*GIFT],"0",True,0.,FULL,"",[]
    if k=="farewell":return ("M285","receive"),["goto 66.4 18.1 7550","goto 50 18.1 21800","goto 50 43.7 21900","goto 39.5 44 10700",*GOODBYE],"0",True,0.,FULL,"",[]
    if k=="solo":return PIER,CLOSE+STREET,"0",True,23.72,"","G625=0,G626=1,G060=12,G629",["item I169x1"]
    if k=="rest":return ("M935","solo"),["goto 17 12.6 7460",*check(17,15,15140)],"0",True,0.,"","",[]
    if k=="east":return ("M935","rest"),LOBBY+door()+RIGHT,"0",True,0.,"","",[]
    if k=="second":return ("M628","east"),["goto 32 14 8970",*OUTSIDE,*door(),*LEFT],"0",True,0.,"","",[]
    if k=="ask":return ("M628","second"),["goto 12 14 8950",*MEET],"0",True,0.,"","",[]
    if k=="quit":return ("M628","ask"),OUTSIDE+check(17,22,3780),"0",False,0.,"","",[]
    if k=="after":return ("M285","farewell"),check(39.5,46,4510),"0",False,0.,FULL,"",[]
    if k=="late":return DOOR,door()+LEFT,"1",False,17.18,"","G642,G1948=2,G1949=8,G1227=433",[]
    if k=="interrupted":return PIER,CLOSE,"0",False,.703,"","G642",[]
    if k=="old":return GATE,GOODBYE,"0",False,19.73,FULL,"G642,G638",[]
    if k=="given":return GATE,GOODBYE,"0",False,8.4,"","G642",["item I172x1"]
    if k=="full":return KEIKI,GIFT,"0",False,12.3,FULL,"G642,G1948=7,G1227=435,G623",["item I172x99"]
    if k=="closed":return GATE,GOODBYE,"0",False,13.1,"","G642,G630,G638,G1227=70",["item I172x1"]
    if k=="quiet":return ("M285",60,26.5),check(60,29,6430),"0",False,11.6,"","G623",[]
    if k in ("prior","absent"):
        state=",G1948=7,G1227=435" if k=="prior" else ",G1948=9,G630,G638,G1227=70"
        return ("M285",42,17.8),check(42,20,5010),"0",False,8.43,FULL,"G642"+state,[]
    if k=="open_case":return GATE,check(39.5,46,4100),"0",False,8.4,FULL,"G642,G638,G1730,G1731,G1227=246",[]
    if k=="trial":return DOOR,door()+["goto 12 14 10100","goto 12 21.2 8900",*check(12,24,8700)],"0",False,13.7,"P102","G1730,G1731,G630,G642,G1227=246",[]
    if k in ("council","keeper"):
        seed="scroll_choose" if k=="council" else "scroll_savekeep"
        return ("M287",seed),[TRACE if c==SCROLL else c for c in BACK]+CLOSE,"1",False,0.,FULL,"",[]
    raise KeyError(k)


def engine(k):
    name="rites_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("rites_"+uuid.uuid4().hex+".bin")
    args=["rites "+name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    if k=="trial":
        from test_envoy_house import FLAGS
        v=FLAGS+",G628,G642"
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/(seed if seed.startswith("scroll_") else "rites_"+seed)/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead="P104",lv="53",party=party,
                 hidden=True,quiet=True,fast=True,extra=args,secs=323)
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


class Lanterns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        raw=json.loads((PROJ/"data/map.json").read_bytes())
        cls.maps={k:raw[k] for k in ("M285","M935","M628")}
        cls.old=gen_maps.make("M285")[1].ev
        cls.city=cls.maps["M285"]["event"]
        cls.inn=cls.maps["M935"]["event"]
        cls.wing=cls.maps["M628"]["event"]
        cls.visit=[cls.city["#207#"],cls.wing["#198#"],cls.city["#15#"]["page"][3],cls.city["#212#"]]

    def test_rebuild(self):
        import gen_maps
        for mid in ("none","M285","M935"):
            d,g=deepcopy(self.maps),{}
            if mid=="M285":
                d[mid]["event"]=deepcopy(self.old)
            if mid=="M935":
                import envoy_house
                d[mid]["event"]=deepcopy(gen_maps.make(mid)[1].ev)
                d[mid]["event"]["#4#"]=envoy_house.passage()
            lm.apply(d,g)
            copy=deepcopy(d)
            lm.apply(d,g)
            self.assertEqual(copy,d)
            if mid=="none":self.assertEqual(self.maps,d)
            self.assertEqual(d["M935"]["event"]["#4#"],self.inn["#4#"])
            self.assertEqual(set(g),{"G1948","G1949"})
            for n in (16,207,208,209,210,211):
                k=f"#{n}#"
                for label in ("mdlid","reqs0"):
                    self.assertEqual(self.city[k][label],d["M285"]["event"][k][label])
        for mid,n in (("M285",208),("M628",200)):
            d=deepcopy(self.maps)
            d["M285"]["event"]=deepcopy(self.old)
            d[mid]["event"][f"#{n}#"]={"memo":"other"}
            self.assertRaises(ValueError,lm.apply,d,{})
        self.assertRaises(ValueError,lm.apply,deepcopy(self.maps),{"G1949":{"type":1}})

    def test_award(self):
        commands=list(forest(self.visit))
        c=list(forest(self.old["#5#"]))
        original=[a for a in c if a["cmd"] in ("cmd_itemop","cmd_memberop")]
        self.assertEqual([a for a in commands if a["cmd"] in ("cmd_itemop","cmd_memberop")],original)
        self.assertEqual([original[0]["itemid"],original[1]["playerid"],original[1]["slot"]],["I172","P131",None])
        for key in ("G638","G630"):
            self.assertEqual([a for a in commands if a.get("lvar")==key],[lm.setv(key)])
        self.assertEqual([(a["lvar"],a["rvar"]) for a in commands if a.get("lvar") in ("G1227","G1228")][-2:],
                         [("G1227",70),("G1228",30)])
        self.assertFalse(any(a.get("lvar") in {"G629","G625","G623","G060","G1712","G1713","G1714","G1725","G1757"}
                             for a in commands))
        gate=self.city["#5#"]["page"]
        self.assertEqual(self.city["#5#"]["spawndist"],5)
        self.assertEqual(gate[2]["reqs"],lm.ROUTE+[lm.flag("G642"),lm.flag(lm.STEP,0)])
        self.assertFalse(any(a["cmd"]=="cmd_itemop" for a in forest(gate)))
        self.assertNotIn("G628",[c.get("lvar") for c in commands])

    def test_voices(self):
        def keys(data):
            return [(a.get("key"),a.get("name"),a.get("text")) for a in forest(data) if a["cmd"]=="cmd_showmsg"]
        # The dialogue pass updates the summary after generating S07.
        prior=[(key,who,text.replace("defended a traitor's shrine with words","argued for a traitor's shrine"))
               for key,who,text in keys(self.old["#5#"])]
        now=keys(self.visit)
        self.assertEqual([a for a in now if a in prior],prior)
        self.assertIn(("message_talk","Asako Keiki","Hoju meant you to have this when you were ready. I think you were, at the torii."),now)
        lines=[a for a in forest(self.visit) if a.get("rtKeepClock")]
        self.assertEqual([a["text"] for a in lines],[a[-1] for a in prior[:2]])
        self.assertEqual(self.city["#16#"]["msg"],self.old["#16#"]["msg"])

    def test_people(self):
        self.assertEqual(self.city["#16#"]["reqs0"],[lm.flag("G630",False),lm.flag("G1948",8,"<")])
        for a,b in ((16,211),(6,210)):
            self.assertEqual(self.city[f"#{a}#"]["mdlid"],self.city[f"#{b}#"]["mdlid"])
        for a,b in ((208,196),(209,197),(210,198)):
            self.assertEqual(self.city[f"#{a}#"]["mdlid"],self.wing[f"#{b}#"]["mdlid"])
        self.assertEqual(self.city["#212#"]["reqs0"],lm.DEPART)
        for p in self.city["#7#"]["page"][1:]:
            self.assertIn(lm.flag("G628",False),p["reqs"])
            self.assertEqual(p["cmdblock"][0]["reqs"],p["reqs"])
        self.assertEqual(self.city["#15#"]["page"][-1]["reqs"],lm.AUDIENCE)
        self.assertEqual(self.wing["#198#"]["page"][-1]["reqs"],lm.ROUTE+[lm.flag("G1948",6)])
        for n in range(196,201):
            self.assertEqual(self.wing[f"#{n}#"]["reqs0"],lm.HALL)
        for n in (2,3,192,193,194,195):
            self.assertIn(lm.flag("G1730"),self.wing[f"#{n}#"]["reqs0"])

    def test_route(self):
        import envoy_house
        door=envoy_house.passage()
        door["page"].append(lm.desk())
        self.assertEqual(self.inn["#4#"],door)
        self.assertFalse(self.wing["#1#"].get("reqs0"))
        self.assertEqual(self.wing["#1#"]["page"][0]["cmdblock"],[lm.go("M935",8.5,9.65)])
        raw=(PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        old=envoy_house.OPEN
        paths=[[[a["lvar"],a["op"],a["rvar"]] for a in t] for t in (old+old,lm.OPEN)]
        self.assertIn('["M935>M628"] = '+json.dumps(paths),raw)
        for route in paths:self.assertIn(json.dumps(["M628",8.5,11.,1.2,.74,route]),raw)
        self.assertEqual(json.loads((ROOT/"tools/_objectives.json").read_bytes())[431:436],list(lm.OBJECTIVES))



def verify(k):
    def read(seed):
        prefix=seed if seed.startswith("scroll_") else "rites_"+seed
        return (OUT/prefix/"log.txt").read_text(errors="replace")
    log=read(k)
    def rows(tag,source=log):
        return [line.split()[1:] for line in source.splitlines() if line.startswith("[RITES"+tag+"]")]
    trace=rows("")
    visible=rows("-VISIBLE")
    teams=rows("-PARTY")
    clues=rows("-CASE")
    known=rows("-KNOWN")
    goals=rows("-GOAL")
    print(k,[(a[0],a[2],a[4],a[12]) for a in trace],flush=True)
    assert all(len(r)==len(trace)>0 for r in (visible,teams,clues,known))
    assert "BOT finished" in log and not any(t in log for t in (
        "NOT set","NOT reached","BOT STUCK","BOT jump","BOT detour"," threw ","AN ERROR",
        "runtime error","Exception in thread","is undefined")),k
    start,_,_,save,hour,team,_,_=route(k)
    a,z=trace[0],trace[-1]
    if save:assert "[WICKET-SAVE] "+z[0] in log
    if len(start)==2:
        assert "LOADSAVE done on "+start[0] in log
        if start[0]!="M287":
            prev=read(start[1])
            end=rows("",prev)[-1]
            assert end[:2]+end[4:15]==a[:2]+a[4:15],(a,end)
            assert rows("-PARTY",prev)[-1]==teams[0]
            assert rows("-KNOWN",prev)[-1]==known[0]
            assert float(a[2])>=float(end[2])-.01
        else:
            assert a[4:7]==["0","0","1"]
            assert "BOT battle" not in log
    else:
        expected=["P104"]+(team.split(",") if team else [])
        if k=="old":expected.remove("P131")
        assert re.findall(r"\bP\d{3}"," ".join(teams[0]))==expected
    time=[int(t[1])*24+float(t[2]) for t in trace]
    assert time==sorted(time),time
    if k=="open_case":
        assert all(r[4]=="0" and r[8:13]==["1","0","1","0","246"] for r in trace)
        assert all(t==teams[0] for t in teams) and all(t[0]=="1" for t in clues)
        assert not rows("-LOOK") and "Kamasari is leaving." not in log
        return
    if k=="trial":
        assert all(r[4]=="0" and r[12]=="246" for r in trace)
        assert clues[-1][:6]==["1","0","0","0","0","1"]
        assert z[0]=="M628" and all(not set(v).intersection(("196","197","198","199","200")) for v in visible)
        assert goals[-1]==["M628","16.00","12.00"]
        return
    solo=k in ("solo","rest","east","second","ask","quit")
    kept=solo or k=="keeper"
    assert all(s[0]==str(int(kept)) for s in known)
    assert len(goals)==len(trace)
    for i,r in enumerate(trace):
        mid,n=r[0],int(r[4])
        assert r[3]=="0" and float(r[15])=={"M285":15.,"M935":8.,"M628":10.4,"M287":15.}[mid]
        assert r[6:8]==["1",str(int(kept))]
        assert r[14]==("12" if solo else "13")
        assert clues[i][:6]==["0"]*6 and clues[i][7]==str(int(not solo))
        assert teams[i]==[p for p in teams[0] if n<8 or int(a[4])>=8 or not p.startswith("P131")]
        if mid=="M287":
            assert n==0 and goals[i]==["M287","22.00","8.50"]
            continue
        assert r[10]=="1" and r[11]==str(int(n==9 or k=="closed"))
        assert r[8]==str(int(n>=8 or k=="closed"))
        if k=="full":assert r[9]=="99"
        else:assert r[9]==str(int(n>=8 and k not in ("old","absent") or k=="closed"))
        if mid=="M285":
            assert "6" not in visible[i]
            assert not ({"16","211"}<=set(visible[i]))
            if n>=8:assert "16" not in visible[i]
            if n!=8:assert not {"211","212"}.intersection(visible[i])
            if n!=1:assert not {"208","209","210"}.intersection(visible[i])
        if mid=="M628":
            assert set(visible[i])=={"196","197","198","199","200"}
        if n==0:assert k=="closed" and goals[i][0]=="M288"
        else:
            assert int(r[12])==[0,432,433,434,434,434,434,435,436,70][n]
            if n==9:assert goals[i][0]=="M288"
            else:
                target={1:["M285","40.45","7.00"],2:["M935","8.50","11.00"],
                        3:["M628","6.00","11.80"],4:["M628","16.00","11.80"],
                        5:["M628","6.00","11.80"],6:["M628","11.00","6.80"],
                        7:["M285","33.00","10.50"],8:["M285","19.75","23.00"]}[n]
                assert goals[i]==target,(r,goals[i])
                assert int(clues[i][8])==int(2<=n<=6 or mid=="M628")
    flow={
        "defer":"1","launch":"12","pass":"2","west":"234","lodging":"4","other":"46",
        "walk":"67","receive":"78","farewell":"89","solo":"12","rest":"2","east":"235",
        "second":"56","ask":"67","quit":"7","after":"9","late":"234","interrupted":"12",
        "old":"89","given":"89","full":"78","closed":"0","quiet":"1","prior":"7",
        "absent":"9","council":"012","keeper":"012","abort":"12","abort_step":"12"}
    from itertools import groupby
    assert "".join(s for s,_ in groupby(r[4] for r in trace))==flow[k]
    looks={b[0] for b in rows("-LOOK")}
    text=[("The memorial closes.",("launch","solo","interrupted","council","keeper","abort","abort_step")),
          ("By morning two envoys",("ask","walk")),
          ("Isawa Haruki: I'm the reason she's two people.",("receive","full")),
          ("Haruki learns Courage",("receive","full")),
          ("Shiba Ashimita: Kamasari is leaving.",("farewell","old","given")),
          ("Next: the Darkfever.",("farewell","old","given"))]
    for cue,when in text:assert log.count(cue)==int(k in when),cue
    if k in ("launch","solo","interrupted","council","keeper","abort","abort_step"):
        assert {"shore1260","offer1330","drift1850","garden1310","garden3110"}<=looks
        assert z[5]==("8" if time[0]<5 else "32")
        assert float(trace[1 if k in ("launch","solo","interrupted") else 2][17])>=7.1
        if k=="launch":assert 20.<=time[-1]<20.21 and "Wait until 8 pm." in log
        else:assert time[-1]-time[0]<.55
        grab=next(t for t in rows("-GRAB") if t[0]=="offer1330")
        x,y,f,u,v,w,l,h,b=map(float,grab[1:])
        assert abs(x-u)>.21 and abs((x+u)/2-l)<.025
        assert .087<min(y,v)-h<.167 and max(abs(f-b),abs(w-b))<.055
    if k in ("abort","abort_step"):
        assert rows("-BREAK")==[["5","0"],["1","0"],["1","0"]] and float(trace[1][17])>=7.1
        assert all(f[:3]==["1","1","1"] for f in rows("-FOCUS")[1:]),rows("-FOCUS")
        for n in ("1","2"):
            bank=[r for r in rows("-BANK") if r[0]==n]
            rig=[r for r in rows("-RIG") if r[0]==n]
            assert len(bank)==len(rig)==6 and all(float(t[4])>7.55 and 1.98<float(t[5])<2.19 for t in bank),bank
            assert all(t[2] in ("stand","stand_f","stand_b") and float(t[3])>.98 and 3.<float(t[4])<4.2 and t[5]=="1" for t in rig),rig
    if k in ("pass","defer"):assert "Come back later." in log
    if k=="pass":assert rows("-BAR") and all(b==["1"] for b in rows("-BAR"))
    if k in ("west","east"):assert "Wait until 8 am." in log and 32.<=time[-1]<32.25
    if k=="rest":assert "Good morning!" in log and 30.<=time[-1]<30.3
    if k in ("lodging","other","second","late"):assert "Wait until 8 am." not in log and time[-1]-time[0]<.4
    if k in ("west","second","late"):assert looks=={"west1350"}
    if k in ("other","east"):assert looks=={"east1350"}
    if k in ("ask","walk"):assert looks=={"council1460","appeal1250"}
    if k=="quit":assert "The Council has sealed" in log and rows("-BAR")==[["1"],["1"],["1"]]
    if k in ("receive","full"):
        assert {"calendar1120","question1160","gift713","gift1570"}==looks
        assert {"211","212"}<=set(visible[-1]) and "16" not in visible[-1]
    if k in ("farewell","old","given"):
        assert {"211","212"}<=set(visible[0]) and not {"16","211","212"}.intersection(visible[-1])
        assert z[12:14]==["70","30"] and looks=={"part1100","road1690"}
    if k=="prior":assert all("16" in t for t in visible)
    if k=="quiet":assert "Camellias, arranged with great care." in log and "MSG Isawa Mieko:" not in log
    print(k,"PASS",flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for name in (CASES if sys.argv[2]=="all" else sys.argv[2:]):
            (engine if sys.argv[1]=="--engine" else verify)(name)
    else:unittest.main()
