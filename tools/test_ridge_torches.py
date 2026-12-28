"""Haruki follows a second torch procession. Run --engine all in order."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import playbot
import ridge_torches as rt
from test_torch_claims import forest, FULL
from test_garden_night import ROOT, PROJ, OUT, FLAGS, SAVE, INN

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE=FLAGS+",G622,G640,G624,G625,G626=2,G060=13,G1227=77"
HOME=("M935",17,10)
MAID=("M285",87,25.5)
GATE=("M285",92,26)
PASS=("M795",8,20)
AHEAD=",G627,G1227=75"
DONE=AHEAD+",G1938=4"
OUTSIDE=",G1938=2,G1227=428"
BED=["goto 23.5 11.8 8700","goto 23.5 16.65 7100","face 23.5 18.4","wait 520",
     "shot @name_bed","hold z 104","wait 8200",TRACE,"shot @name_awake"]
EXIT=["goto 20.8 13.4 7900","goto 17 9.92 7700","hold down 810","untilmap M285 29200",
      "wait 3450",TRACE]
REENTER=["wait 3320","hold up 710","untilmap M935 31400","wait 3950",TRACE]
HAND=["face 91 23","wait 670","shot @name_approach","hold z 108","wait 11800",TRACE,
      "shot @name_out"]
HILL=["goto 16 20 8500","wait 8000",TRACE,"shot @name_hill"]
HIGH=["goto 29 28 10600",TRACE,"shot @name_ahead"]
EAST=["goto 96 25.9 4800","goto 96 20 7300","goto 107 19.8 9600","shot @name_street",
      "goto 120 19.8 8600","goto 135 19.8 13000","goto 147 17.7 13000",
      "goto 156 14.7 8700","hold right 1360","untilmap M795 29500","wait 3280",TRACE]
KNOCK=["face 87.5 28.5","wait 510","hold z 120","wait 3880",TRACE,"shot @name_maid"]
CASES="nap trace stay maid later dusk early visit road late again postpone retry old done closed legacy ashes unrelated cancel detour".split()


def route(k):
    # Script, choices, team, checkpoint creation, restore, map, hour and starting flags.
    if k=="nap":return BED+EXIT+HAND,"01",FULL,False,None,HOME,11.05,""
    if k=="trace":return HILL+HIGH,"",FULL,False,None,PASS,22.13,DONE
    if k=="stay":return INN+["wait 17600",TRACE,"shot @name_dawn"]+BED,"00","",False,None,HOME,11.3,""
    if k=="maid":return KNOCK+KNOCK,"10","",True,None,MAID,19.1,""
    if k=="later":
        return ["goto 92 25.7 8300",*REENTER,*BED,*EXIT],"1","",True,("maid","M285"),None,0.,""
    if k=="dusk":return BED,"0",FULL,True,None,HOME,21.51,""
    if k=="early":return BED+EXIT+HAND,"00","",False,None,HOME,.65,""
    if k=="visit":
        return EXIT+REENTER+EXIT+HAND,"1",FULL,True,("dusk","M935"),None,0.,""
    if k=="road":return EAST+HILL+HIGH,"",FULL,True,("visit","M285"),None,0.,""
    if k=="late":return HAND,"1","P131",True,None,GATE,8.37,OUTSIDE
    if k=="again":return HAND,"01","P131",False,("late","M285"),None,0.,""
    if k=="postpone":return HILL,"1",FULL,True,None,PASS,10.22,DONE
    if k=="retry":
        return ["face 16 20","wait 740","hold z 108","wait 11200",TRACE,*HIGH],"0",FULL,False,("postpone","M795"),None,0.,""
    if k=="detour":
        back=["goto 6 20 8300","hold left 1440","untilmap M285 33200","wait 12500",TRACE,
              *EAST[5:]]
        return back+HILL+["face 16 20","wait 712","hold z 104","wait 11200",TRACE],"0",FULL,False,("postpone","M795"),None,0.,""
    if k=="cancel":return BED+BED,"0",FULL,False,None,HOME,12.26,""
    if k=="old":return HILL+HIGH,"","",False,None,PASS,20.57,AHEAD
    if k=="done":return HILL+HIGH,"","",False,None,PASS,22.04,AHEAD+",G1938=6"
    if k=="closed":return BED,"",FULL,False,None,HOME,11.05,",G1730"
    if k=="legacy":return ["shot @name_resumed"],"",FULL,False,None,MAID,12.28,",G627,G1398=1075"
    if k=="unrelated":return BED,"",FULL,False,None,HOME,9.31,",G617=0"
    if k=="ashes":return BED+EXIT+HAND,"01","P131",False,None,HOME,17.4,",G625=0,G060=12,G626=1"
    if k=="historical":return ["shot @name_resumed"],"",FULL,False,("prior","M285"),None,0.,""
    raise KeyError(k)


def engine(k):
    name="ridge_"+k
    commands,answers,team,save,seed,loc,hour,suffix=route(k)
    steps=["wait 7030",TRACE,*commands]
    path=Path("tmp")/("ridge_"+uuid.uuid4().hex+".bin")
    args=["ridgetrace "+name]
    if not seed:args.append("clock "+str(hour))
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    mid,x,z=loc or HOME
    v=BASE+suffix
    slot=None
    if seed:
        source=OUT/("ridge_"+seed[0])/"state.bin"
        data=source.read_bytes()
        assert len(data)>1024
        mid,x,z,v,team="M903",17,11,"G000",""
        steps[:0]=[f"untilmap {seed[1]} 34000","wait 14000"]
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
    log=(OUT/("ridge_"+k)/"log.txt").read_text(errors="replace")
    def find(tag):
        return [s.split()[1:] for s in log.splitlines() if s.startswith("["+tag+"] ")]
    rows=find("RIDGE")
    parties=find("RIDGE-PARTY")
    goals=find("RIDGE-GOAL")
    _,answers,team,save,seed,_,_,_=route(k)
    print(k," ".join(f"{s[0]}:{s[4]}/{s[7]} {s[1]}-{s[2]}" for s in rows),flush=True)
    assert "BOT finished" in log and not any(e in log for e in ("NOT set","NOT reached","BOT STUCK",
        "BOT jump","BOT detour","Exception in thread"," threw ","AN ERROR","runtime error","undefined")),k
    assert len(rows)==len(parties)>0 and all(a==parties[0] for a in parties)
    if k not in ("closed","unrelated"):assert len(rows)==len(goals)
    assert re.findall(r"\bP\d{3}"," ".join(parties[0]))==["P104"]+(team.split(",") if team else [])
    if save:assert "[WICKET-SAVE] "+rows[-1][0] in log
    if seed:
        assert "LOADSAVE done on "+seed[1] in log
        if k!="historical":
            prev=(OUT/("ridge_"+seed[0])/"log.txt").read_text(errors="replace")
            prevstate=[s.split()[1:] for s in prev.splitlines() if s.startswith("[RIDGE] ")][-1]
            assert prevstate[0:2]+prevstate[4:14]==rows[0][0:2]+rows[0][4:14]
            assert float(rows[0][2])>=float(prevstate[2])-.01
            assert " ".join(["[RIDGE-PARTY]",*parties[0]]) in prev
    picks="".join(re.findall(r"^\[RT\] CHOICE (\d):",log,re.M))
    assert picks==answers,(k,picks,answers)
    clock=[24*int(row[1])+float(row[2]) for row in rows]
    assert clock==sorted(clock),clock
    for i,row in enumerate(rows):
        mid,step=row[0],int(row[4])
        assert int(row[1])==int(k=="stay" and i>0)
        assert list(map(int,row[3:12]))==[0,step,int(step>=4 or k in ("old","historical","legacy")),
                 0,[77,427,428,None,75,75,75][step] if k not in ("old","historical","legacy") else 75,
                 0,0,int(k=="closed"),12 if k=="ashes" else 13],row
        assert int(row[12])==int(k!="ashes")
        assert float(row[13])==(8. if mid=="M935" else 15.)
        if k in ("closed","unrelated"):continue
        if row[5]=="1":
            want=(["M795","8.00","10.00"] if step<6 and (mid=="M795" or step>=4)
                  else ["M287","28.00","8.00"])
        elif step==2:want=["M285","45.50","11.50"]
        elif mid=="M285" and not step:want=["M285","43.50","14.00"]
        else:want=["M935","11.75","9.20"]
        assert goals[i][:3]==want,(want,goals[i])
    result=dict(nap=4,trace=6,stay=2,maid=1,later=1,dusk=2,early=4,visit=4,road=6,late=2,again=4,
        postpone=5,retry=6,old=6,done=6,closed=0,legacy=0,historical=0,unrelated=0,ashes=4,cancel=2,detour=6)
    assert int(rows[-1][4])==result[k]
    ends={"cancel":"M935","stay":"M935","dusk":"M935","closed":"M935","unrelated":"M935"}
    assert rows[-1][0]==ends.get(k,"M795" if result[k] in (5,6) else "M285")
    watch=k in ("nap","early","visit","again","ashes")
    assert log.count("fewer, brighter.")==int(watch)
    assert log.count("Objective: the traitor's torii")==int(watch or k in ("historical","legacy"))
    assert log.count("skip menu_save")==int(k=="early")
    assert log.count("Resume scene 1075")==int(k in ("historical","legacy"))
    if k=="visit":assert [s[0] for s in rows]==["M935","M285","M935","M285","M285"]
    if k=="later":assert [s[0] for s in rows]==["M285","M935","M935","M285"]
    if k=="cancel":
        assert [row[4] for row in rows]==["0","0","2"]
        assert clock[1]-clock[0]<.2
        assert len(find("RIDGE-CLEAR"))==2
        for record in find("RIDGE-CLEAR"):
            assert record[:4]==["0"]*4 and record[4] not in ("sleep","rt_magonojo"),record
    if k=="detour":
        assert [row[0] for row in rows]==["M795","M285","M795","M795","M795"]
        assert [row[4] for row in rows]==["5","5","5","5","6"]
    if k=="stay":
        assert 30<=clock[1]<30.5 and 44<=clock[-1]<44.4
        assert log.count("Good morning!")==1 and "no charge for those on the road." in log
    elif k in ("again","nap","retry","ashes","cancel","detour"):assert 20<=clock[-1]<20.5
    else:assert clock[-1]-clock[0]<.5
    if k in ("nap","early","dusk","stay","ashes","cancel"):
        assert log.count("[LOOK] rest1250")==1
        faces={entry[0]:entry[1:] for entry in find("RIDGE-FACE")}
        clip,ident=faces["rest1250"]
        assert clip=="sleep" and int(ident) in (2,-1),faces
        assert faces["rise813"][0]!="sleep"
    if watch:
        assert log.count("[LOOK] street1500")==1 and log.count("[LOOK] turn880")==1
        street=[p for p in find("CARRIER") if p[0]=="street1500"]
        assert len(street)==3 and all(float(p[3])==2. for p in street)
    climb=k in ("trace","road","old","retry","detour")
    assert log.count("[LOOK] ridge1170")==log.count("[LOOK] ridge3780")==int(climb)
    if climb:
        start=[r for r in find("CARRIER") if r[0]=="ridge1170"]
        end=[r for r in find("CARRIER") if r[0]=="ridge3780"]
        assert len(start)==len(end)==3
        assert all(float(a[2])<float(b[2]) and float(a[4])<float(b[4]) and
                   float(a[3])<=float(b[3]) for a,b in zip(start,end))
        assert float(start[-1][3])<float(end[0][3])
    print(k,"PASS",flush=True)


class RidgeTorches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps, treaty_wicket
        raw=json.loads((PROJ/"data/map.json").read_bytes())
        cls.live={mid:raw[mid] for mid in ("M285","M935","M795")}
        cls.from_maid=gen_maps.make("M285")[1].ev
        treaty_wicket.guest_house(cls.from_maid)
        cls.original=cls.from_maid["#12#"]["page"][3]
        cls.original["cmdblock"].insert(-1,dict(rt.setv("G1227",75),desc="RT objective"))
        cls.street=cls.live["M285"]["event"]["#206#"]["page"][1]
        cls.bed=cls.live["M935"]["event"]["#7#"]["page"][1]
        cls.trail=cls.live["M795"]["event"]["#9#"]

    def test_retained_choices(self):
        def msgs(item):return [(c["name"],c["text"]) for c in forest(item) if c["cmd"]=="cmd_showmsg"]
        self.assertEqual(msgs(self.street),msgs(self.original))
        options=[c for c in forest(self.street) if c.get("text0")=="Rest and save."]
        self.assertEqual(options,[self.original["cmdblock"][6]])
        branch=self.street["cmdblock"][0]["cmdblocks"][0][-1]["cmdblocks"][0]
        self.assertEqual(branch[-7:-5],[rt.setv("G627"),rt.setv(rt.STEP,4)])
        self.assertEqual(branch[-5],rt.code('::rpgvar["G1398"] = 1075;'))
        self.assertEqual(branch[-3],rt.code('::rpgvar["G1398"] = 0;'))
        self.assertEqual(branch[-1]["rvar"],75)
        self.assertNotIn("cmd_memberop",{c["cmd"] for c in forest([self.street,self.bed,self.trail])})

    def test_window(self):
        self.assertEqual(self.street["reqs"],[*rt.ENTRY,rt.flag(rt.STEP,2)])
        self.assertEqual(self.bed["reqs"],[*rt.ENTRY,rt.flag(rt.STEP,2,"<")])
        self.assertEqual(self.live["M285"]["event"]["#12#"]["page"][3]["reqs"],rt.STAY)
        for p in (self.street,self.bed,*self.trail["page"][1:]):
            self.assertEqual(p["reqs"],p["cmdblock"][0]["reqs"])
            self.assertIn(rt.flag("G1730",False),p["reqs"])
        self.assertEqual([p["trigger"] for p in self.trail["page"]],[0,5,1])
        self.assertEqual(self.trail["page"][1]["reqs"],[*rt.CLIMB,rt.flag(rt.STEP,4,"<=")])
        self.assertEqual(self.trail["page"][2]["reqs"],[*rt.CLIMB,rt.flag(rt.STEP,5)])

    def test_regeneration(self):
        for mask in range(8):
            d=deepcopy(self.live)
            if mask&1:
                d["M285"]["event"]["#12#"]["page"][3]=deepcopy(self.original)
                del d["M285"]["event"]["#206#"]
            if mask&2:del d["M935"]["event"]["#7#"]
            if mask&4:del d["M795"]["event"]["#9#"]
            g={}
            rt.apply(d,g)
            rt.apply(d,g)
            for mid,n in (("M285",12),("M285",206),("M935",7),("M795",9)):
                self.assertEqual(d[mid]["event"][f"#{n}#"],self.live[mid]["event"][f"#{n}#"])
            self.assertEqual(list(g),[rt.STEP])
        self.assertRaises(ValueError,rt.apply,{},{"G1938":{"type":1}})
        m=deepcopy(self.live)
        m["M935"]["event"]["#7#"]["memo"]="different"
        self.assertRaises(ValueError,rt.apply,m,{})

    def test_save_continuation_rebuild(self):
        import gen_maps,checkpoint_objectives
        from unittest.mock import patch
        d=deepcopy(self.live)
        with patch.object(gen_maps,"RESUME",[]),patch.object(gen_maps,"write_text_locked"):
            gen_maps.resume_pass(d)
        self.assertEqual(checkpoint_objectives.apply(d)[1075],"M285")
        rebuilt=d["M285"]["event"]["#206#"]["page"][1]
        self.assertEqual(rebuilt,self.street)

    def test_markers(self):
        m=(PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertEqual(m.count(json.dumps(rt.marker())),1)
        self.assertEqual(json.loads((ROOT/"tools/_objectives.json").read_bytes())[426:428],list(rt.OBJECTIVES))


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for name in (CASES if sys.argv[2]=="all" else sys.argv[2:]):
            (engine if sys.argv[1]=="--engine" else verify)(name)
    else:unittest.main()
