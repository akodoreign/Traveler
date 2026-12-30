"""Below the stakes, at the turn of the tide."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

PAST="G371,G377,G378,G351,G352,G353=2,G354,G355,G357,G358,G379,G380,G381,G383,G361,G1227=30"
BASE="G060=12,G300,G301,G321,G346,G347,"+PAST
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FULL="P102,P103,P104,P105,P106,P107,P123"


def route(k):
    def fresh(mid,x,z,steps,flags="",party="",extra=None,hour=17.7,choice=""):
        return (mid,x,z),steps,choice,True,hour,party,flags,extra or []
    def load(mid,seed,steps,answers="",save=True):
        return (mid,seed),steps,answers,save,None,"","",[]
    port=["warp M210 125.4 20.4","wait 2450"]
    low=["untilmap M212 51000","wait 1590",TRACE]
    bank=["untilmap M236 49000","wait 1840",TRACE]
    along=["goto 35 20 16200","goto 58 20 18900","goto 77 19 16600","goto 81.1 18.4 4100"]
    def check(ms=13900):
        return ["face 81.1 16.5","wait 725",TRACE,"hold z 81","wait "+str(ms),TRACE]
    receipt=["until G362 44000","wait 2300",TRACE]
    if k=="shore":
        return load("M210","shore_oldshore",[*port,*low,*along,*check()])
    if k=="cup":
        return load("M212","water_shore",[*check(),*receipt])
    if k=="loan":
        return load("M210","shore_oldloan",[*port,*low,*along,*check(),*receipt])
    if k=="past":
        return load("M210","shore_oldcup",["goto 124 20 4500","wait 1980",TRACE])
    if k in ("fold","roll","spare","absent","late","tracked","rear","eight","blocked","former","hear","hear2","waits","patrol","relief"):
        flags={"fold":"G1660,G1659=1","roll":"G1659=2","spare":"G1659=3",
               "absent":"G1659=1","late":"G1659=3,G362,G369,G434,G1207",
               "tracked":"G1659=1,G1244=8","rear":"G1659=1,G1660","eight":"G1659=2,G1363",
               "blocked":"G1659=1,G385,G434","former":"G1659=2,G368","hear":"G1659=1","hear2":"G1659=3","waits":"G1659=3","patrol":"G1659=2","relief":"G1659=3,G1660"}
        people={"fold":"P100","roll":"P123","spare":"P100","absent":"","late":"P100",
                "tracked":"P100","rear":"P102,P101,P100","eight":FULL,"blocked":"P100","former":"P123,P102","hear":"P100","hear2":"P100","waits":"P103","patrol":"P102","relief":"P103,P101,P107"}
        return fresh("M212",81.1,18.4,check(68000 if k in ("hear","hear2") else 13900),
                     "G384,"+flags[k],people[k],["item I140x1"] if k=="spare" else
                     ["hear"] if k in ("hear","hear2") else [])
    if k in ("competing","steady","without","further"):
        more={"competing":",G371=0,G1244=8","steady":"","without":",G371=0,G1160=2","further":",G371=0,G385"}
        return fresh("M212",81.1,18.4,["wait 1340",TRACE],
                     "G384,G362,G369,G1227=217"+more[k])
    if k in ("voucher","spent","inhand","locker","steel"):
        opts={"voucher":["item I140x1"],"spent":[],"inhand":["item I140x1,W130x1"],
              "locker":["item I140x1"],"steel":["item I140x1"]}
        return fresh("M210",40,32,[*port,*receipt],"G384,G369",extra=opts[k])
    if k in ("cross","token","both"):
        return fresh("M210",125,20,[*low,*along,*check(),*check(),*receipt],
                     "G1660",FULL.replace("P107","P100") if k=="both" else "P100",
                     ["item I140x1"] if k!="cross" else [])
    if k=="high":
        return fresh("M210",125,20,[*bank,"goto 27.5 19.5 13700","wait 800",TRACE,
            "hold right 920",*low,*along,*check()],"G1660,G363","P100",hour=14.2,choice="0")
    if k=="left":
        return load("M212","water_fold",["warp M212 5 26","wait 1150","hold left 820",
            "untilmap M210 26000","wait 1870",TRACE])
    if k=="return":
        return load("M210","water_left",["warp M210 156 32","wait 1070","hold right 711",*low,*along,*check(),*receipt])
    if k in ("guest","party"):
        return load("M212","shore_"+("solo" if k=="guest" else "four"),
            [*port,*low,*along,*check(),*check(),*receipt])
    if k=="repeat":
        return load("M212","water_cup",check(2560))
    raise ValueError(k)
def engine(k):
    name="water_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("water_"+uuid.uuid4().hex+".bin")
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
                 vars_=v,choice=",".join(answers),lead="P104" if k in ("rear","absent","relief","without") else "P101",lv="82",party=party,
                 hidden=True,laptop=True,quiet=True,fast=k not in ("hear","hear2"),extra=args,secs=401)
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



class TideTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import turning_tide
        cls.t=turning_tide
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        cls.rooms={k:maps[k] for k in ("M210","M212")}
        cls.v=json.loads((PROJ/"data/gvar.json").read_bytes())
        import salt_confession as sc
        cls.report=sc.original(cls.rooms["M210"])["event"]["#18#"]
        cls.nodes=[cls.rooms["M212"]["event"]["#%d#"%i] for i in [84,85,86]]
        cls.handover,cls.cup,cls.home=[n["page"][0] for n in cls.nodes]

    def test_rebuild(self):
        from copy import deepcopy
        import gen_maps
        t=self.t
        m=deepcopy(self.rooms)
        v=deepcopy(self.v)
        for _ in range(2):
            t.stage(m,v)
            self.assertEqual(m,self.rooms)
            self.assertEqual(v,self.v)
        with self.assertRaises(ValueError):
            t.stage({},{"G1659":{}})
        raw={"M210":{"event":gen_maps.garden_port()[1].ev},
             "M212":{"event":gen_maps.land_bridge()[1].ev}}
        old=deepcopy(raw["M212"]["event"])
        raw["M212"]["event"]["#85#"]={}
        with self.assertRaises(ValueError):t.stage(raw,{})
        raw["M212"]["event"]=deepcopy(old)
        t.stage(raw,{})
        t.stage(raw,{})
        events=raw["M212"]["event"]
        for key,v in old.items():self.assertEqual(events[key],v)
        for i in range(84,87):
            e=events["#%d#"%i]
            self.assertEqual(e["pos"],t.MARK)
            self.assertEqual(e["page"][0]["trigger"],self.nodes[i-84]["page"][0]["trigger"])
            self.assertEqual(self.messages(e["page"][0]["cmdblock"],True),
                             self.messages(self.nodes[i-84]["page"][0]["cmdblock"],True))

    def messages(self,cmds,named=False):
        rows=[]
        for c in cmds:
            if c["cmd"]=="cmd_showmsg" and (not named or c.get("name")):rows.append(c["text"])
            for b in c.get("cmdblocks",[]):rows.extend(self.messages(b,named))
        return rows

    def test_reward(self):
        t=self.t
        b=self.home["cmdblock"]
        self.assertEqual(self.home["trigger"],6)
        self.assertEqual(self.home["reqs"],t.HOME+[t.flag("G1659",4),t.flag("G1321")])
        self.assertEqual(b[0]["reqs"],[t.flag("G369",False)])
        self.assertEqual(b[0]["cmdblocks"][0][-1],t.setv("G369"))
        self.assertEqual(b[1]["rvar"],217)
        self.assertEqual(b[2]["reqs"],[t.flag("NUM_I140",1,">=")])
        have,check=b[2]["cmdblocks"][0]
        self.assertEqual(have,t.HAS_SWORD)
        yes,no=check["cmdblocks"]
        self.assertEqual([c.get("itemid") for c in yes],["I140","W130",None,None])
        self.assertEqual(no,[yes[0]])
        self.assertEqual(b[3:5],[t.setv("G362"),t.setv("G1659",0)])
        self.assertNotIn("G1855",str(b))
        self.assertNotIn("G319",str(b))

    def test_existing_promises(self):
        t=self.t
        a,b=self.report["page"][1:3]
        self.assertEqual(a["reqs"],[t.flag("G384",False),*t.OPEN,t.flag("G1321")])
        start=a["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(start[4],t.setv("G384"))
        self.assertIn("P100",start[5]["code"])
        self.assertEqual(start[-1],t.BRIDGE)
        self.assertEqual(b["reqs"],t.HOME+[t.flag("G1659",0),t.flag("G1321")])
        self.assertEqual(b["cmdblock"][1]["cmdblocks"][1],self.home["cmdblock"])
        self.assertNotIn("G1660",str(b))

    def test_stakes(self):
        t=self.t
        self.assertEqual([a["pos"] for a in self.nodes],[t.MARK]*3)
        self.assertEqual(self.v["G1659"],t.STATE)
        for site in (self.handover,self.cup):
            self.assertEqual(site["trigger"],1)
            self.assertEqual(site["cmdblock"][0],t.CAPTAIN)
            self.assertIn(t.flag("G362",False),site["reqs"])
        a,g=self.handover["cmdblock"][2]["cmdblocks"]
        self.assertIn(t.setv("G1659",3),a)
        self.assertNotIn("crossLeave",str(a))
        self.assertIn(t.setv("G1659",4),g)
        self.assertIn(t.HAS_GORO,g)
        self.assertIn("Next time, Crane",str(g))
        self.assertEqual(a[0]["text"][:8],"Evening.")
        self.assertEqual(self.cup["reqs"],t.HOME+[t.flag("G1659",3)])
        self.assertEqual(str(self.cup).count("crossLeave"),1)
        self.assertIn(t.KEEP,self.cup["cmdblock"])
        self.assertEqual(str(self.nodes).count("ca51083d175a"),1)
        self.assertEqual(str(self.nodes).count("4030ca76dfb6"),1)
        self.assertIn(t.CLEAR,a)
        self.assertIn(t.CLEAR,self.cup["cmdblock"])


def verify(k):
    s=(OUT/("water_"+k)/"log.txt").read_text(errors="replace")
    print(k,*[a for a in s.splitlines()if a.startswith(("[WATER]","[TIDAL","[WATER-CAM]","[RT] MSG","[RT] CHOICE"))],sep="\n",flush=True)
    assert s.count("BOT finished")==1
    heard=k in ("hear","hear2")
    # A listening run prints both generic and talk messages. Count the
    # individual audio queue entries, including deliberate silence, once.
    def messages(phrase):
        selected=r"^\[RT\] HEAR (?:SAY|SILENT) " if heard else r"^\[RT\] MSG "
        return len(re.findall(selected+"[^\\n]*"+re.escape(phrase),s,re.M))
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    stage=[a.split() for a in s.splitlines() if a.startswith("[WATER] ")]
    rows=[a.split() for a in s.splitlines() if a.startswith("[TIDAL] ")]
    assert len(stage)==len(rows)>=2
    assert all(a[4]=="err0" for a in stage)
    head,tail=rows[0],rows[-1]
    status=stage[-1]
    marks=re.findall(r"^\[WATER-CAM\] (\w+) 1 \d$",s,re.M)
    lookup={"map":["sea1105","map958"],"cup":["unfold1050","cup958","foam1590"],
            "goro":["goro899","roll770"]}
    whole=k in ("cross","token","both","guest","party")
    map_only=k in ("fold","tracked","rear","shore","hear","high")
    goro=k in ("roll","former","eight","loan","patrol")
    cup=k in ("return","cup","spare","hear2","waits","relief")
    away=(goro and k in ("roll","loan")) or ((whole or cup) and head[7]=="X1")
    frames=(lookup["map"] if whole or map_only else [])+(lookup["cup"] if whole or cup else [])
    if goro:frames+=lookup["goro"]
    if away:frames+=["away1930"]
    elif whole or cup:frames+=["inland1600"]
    assert marks==frames,(marks,frames)
    assert head[11]==tail[11] and head[8]==tail[8]
    slots=head[6]
    if away:slots=re.sub(r"\dP123" if goro else r"\dP100","",slots)
    assert tail[6]==slots,(slots,tail[6])
    if head[7]=="X0":assert tail[-1]==head[-1]
    if k in ("absent","blocked","late","tracked"):
        assert not s.count("[TIDAL-GOAL] M212 40.550 8.250")
    goals=re.findall(r"^\[TIDAL-GOAL\] (M\d+) ([\d.]+) ([\d.]+)$",s,re.M)
    dinner=re.findall(r"^\[WATER-DINNER\] (\d+)$",s,re.M)
    assert len(dinner)==len(rows) and dinner[0]==dinner[-1]
    if k in ("cup","loan","repeat","steady","past","return","spare","guest"):
        assert goals[-1]==("M220","18.000","12.000"),goals
    if k in ("cup","loan","repeat","competing","without","further"):
        assert dinner[-1]=="0"
    if k=="steady":assert dinner[-1]=="1"
    if k=="competing":assert goals[-1][0]=="M101" and status[-1]=="goal8"
    if k in ("without","further"):assert ("M220","18.000","12.000") not in goals
    if k in ("waits","patrol","relief"):
        assert "[WATER-STAKE] 1 1" in s
    if k in ("shore","loan","high","guest","party","both","cross","token"):
        assert "[RT] MSG : Confessions." in s and "[TIDAL-GOAL] M212 40.550 8.250" in s
    claim=k in ("voucher","spent","locker","steel","inhand")
    if map_only or k=="left":
        assert tail[1]==("M210" if k=="left" else "M212")
        assert status[1:3]==["step3","rank0"]
        assert tail[7]==head[7] and tail[13:15]==head[13:15]
        assert messages("Check the tide stakes again")==int(map_only)
    elif cup or whole or goro or claim:
        assert tail[1]==("M210" if claim else "M212")
        assert status[1:3]==["step0","rank1"] and tail[5][8]=="1"
        assert tail[9]=="O217" and tail[7]=="X0"
        grant=head[13]=="I1" and stage[0][3]=="held0"
        assert tail[13]=="I0" and int(tail[14][1:])==int(head[14][1:])+int(grant)
        assert s.count("Got Heaven's Glory (a blade).")==int(grant)
        assert s.count("Glory answers his hand now.")==int(grant)
        assert messages("Objective: the Crane port.")==int(not claim)
        if k in ("locker","inhand","steel"):assert status[3]==stage[0][3]=="held1"
    else:
        assert stage[-1]==stage[0] and tail[5:10]==head[5:10] and tail[13:]==head[13:]
        assert s.count("Bring Kakita Rensei to the tide stakes.")==int(k=="absent")
    if k in ("hear","hear2"):
        key="-1210458841" if k=="hear" else "331930473"
        assert s.count("HEAR SAY "+key+" ")==s.count("HEAR END "+key+" ")==1
        assert "HEAR CUT " not in s


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
