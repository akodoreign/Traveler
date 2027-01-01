"""Ice Duel. Run --engine all in order or --verify all on receipts."""
from collections import Counter
from copy import deepcopy
import json
import math
from pathlib import Path
import re
import sys
import unittest
import uuid

import playbot
import ice_duel as d
from test_same_dojo import city_paths, gap
from test_lantern_memorial import OUT, PROJ, SAVE, PAVEMENT, forest

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G614,G645,G616,G060=12,G1227=69"
LAKE=("M285",86,20)
CASES="practice win accept repeat wrong east west swapped agreement read leave solo packed both retreat abort shore witness".split()
FULL="P103,P101,P107"
HIRE="G293=42,G294=3,G607"
SIBS="G1956=1,G1958=2,G1959=2"
STAY="G617,G618,G621,G622,G624,G627,G628,G630,G636,G646,G1730,G1731"


def face(x,z):
    return [f"face {x} {z}","wait 738",TRACE]


def check(x,z,ms):
    return [*face(x,z),"hold z 111",f"wait {ms}",TRACE]


FLAG=["goto 86 15.6 8700"]
WEST=["goto 83.7 15.7 7900",*check(83.7,14.18,4760)]
EAST=["goto 88.44 15.7 8510",*check(88.44,14.18,4760)]
PLAY=FLAG+check(86,14,14950)
PRIZE=FLAG+check(86,14,6820)
STILL=check(86,14,1660)
HOME=["goto 95 19.8 15600","goto 95 25 7300","goto 92 25 8000",
      "hold up 573","untilmap M935 35000","wait 4960",TRACE]
OUTSIDE=[TRACE if i.startswith("evalf ") else i for i in PAVEMENT]+[
            "goto 95 25 9250","goto 95 19.8 9170","goto 86 19.6 12500"]


def leader(k):
    if k in ("east","packed"):return "P101"
    if k in ("practice","wrong","retreat"):return "P103"
    return "P104"


def route(k):
    if k=="practice":return LAKE,PLAY,"000",False,10.7,"","",[]
    if k=="win":return LAKE,PLAY,"0101",True,21.14,FULL,HIRE,[]
    if k=="accept":return ("M285","win"),PRIZE+STILL,"0",True,0.,"","",[]
    if k=="repeat":return ("M285","accept"),STILL+WEST+EAST+FLAG+STILL,"0",False,0.,"","",[]
    if k=="wrong":return LAKE,PLAY+PLAY+PRIZE,"0110101",False,10.3,"","",[]
    if k=="east":return LAKE,EAST+WEST+PRIZE+STILL,"000",False,18.2,"",SIBS,[]
    if k=="west":return LAKE,WEST+HOME,"0",True,23.99,FULL,STAY,["iceswap"]
    if k=="swapped":return ("M935","west"),OUTSIDE+EAST,"0",True,0.,"","",[]
    if k=="agreement":return ("M285","swapped"),PRIZE+STILL,"0",False,0.,"","",[]
    if k=="read":return LAKE,FLAG+check(86,14,4400)+WEST+WEST+EAST,"101",False,18.99,FULL,"",[]
    if k=="leave":return LAKE,FLAG+check(86,14,4060)+EAST+WEST,"211",False,14.52,FULL,"",[]
    if k=="solo":return LAKE,FLAG+check(86,14,3900)+EAST+WEST,"0",False,12.42,"","",[]
    if k=="packed":return LAKE,EAST+WEST+PRIZE+STILL,"000",False,19.1,"","",["item W114x99,I171x99"]
    if k=="both":return LAKE,EAST+PLAY+PRIZE+WEST,"00101",False,10.2,FULL,"",[]
    if k=="retreat":return LAKE,PLAY+PLAY,"0120102",False,15.32,"","",[]
    if k=="abort":return LAKE,FLAG+check(86,14,3460)+PLAY+check(86,14,4110)+PRIZE,"0101",False,20.8,FULL,HIRE,[]
    if k=="shore":return LAKE,["goto 80.8 15.25 11110",*face(80.9,14),*WEST,*FLAG,*face(86,14)],"1",False,20.8,FULL,"G628,G1948=1",[]
    if k=="witness":return LAKE,["goto 90.8 16 11490",*face(90.8,14.5),*EAST,*FLAG,*face(86,14)],"1",False,8.1,FULL,"G1730,G1759",[]
    raise KeyError(k)


def engine(k):
    name="ice_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("ice_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("ice_"+seed)/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead=leader(k),lv="53",party=party,
                 hidden=True,laptop=k in ('hire','changed','return'),quiet=True,fast=True,extra=args,secs=323)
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


class IceDuel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        cls.events=json.loads((PROJ/"data/map.json").read_bytes())["M285"]["event"]
        cls.raw=gen_maps.make("M285")[1].ev
        cls.duel=cls.events["#25#"]
        cls.parents=[cls.events[f"#{n}#"]for n in (219,220)]
        cls.commands=list(forest([cls.duel,*cls.parents]))

    def test_rebuild(self):
        rows=deepcopy(self.raw)
        maps={"M285":{"event":rows}}
        flags={}
        d.apply(maps,flags)
        before=deepcopy(maps)
        d.apply(maps,flags)
        self.assertEqual(maps,before)
        self.assertEqual(flags,{"G1839":{"name":"Ice Duel at the treaty city lake","type":2,"defval":0}})
        self.assertEqual({k for k,v in rows.items() if self.raw.get(k)!=v},{"#25#","#219#","#220#"})
        for k in ("#25#","#219#","#220#"):self.assertEqual(rows[k],self.events[k])

    def test_collisions(self):
        for k in ("#219#","#220#"):
            rows=deepcopy(self.raw)
            rows[k]={}
            self.assertRaises(ValueError,d.apply,{"M285":{"event":rows}},{})
            rows=deepcopy(self.events)
            del rows[k]
            self.assertRaises(ValueError,d.apply,{"M285":{"event":rows}},{})
        self.assertRaises(ValueError,d.apply,{"M285":{"event":self.events}},{"G1839":{"type":1}})

    def test_anchor(self):
        self.assertEqual(self.duel["page"][0]["trigger"],1)
        self.assertEqual([p["page"][0]["trigger"]for p in self.parents],[1,1])
        self.assertEqual(self.duel["pos"],self.raw["#25#"]["pos"])
        self.assertEqual(self.duel["mdl"]["r"],[0,1.,0,.49,1.,.43])
        self.assertEqual([(q["pos"],q["mdlid"]) for q in self.parents],
            [([83.7,4,14.18,2],"EP698"),([88.44,4,14.18,2],"EP338")])
        self.assertEqual([c["text"] for c in self.commands if c["cmd"]=="cmd_showmsg"],
                         [self.raw["#25#"]["msg"]])
        positions=[self.events[f"#{n}#"]["pos"]for n in (202,207)]
        self.assertEqual(positions,[[90.8,4,14.5,2],[80.9,4,14,2]])

    def test_interventions(self):
        options=[c for c in self.commands if c["cmd"]=="cmd_choices"]
        self.assertTrue(all(len(c["cmdblocks"]) in (2,3) and not c["backenable"]for c in options))
        for c in options:
            self.assertTrue(all(c["text"+str(i)] for i in range(len(c["cmdblocks"]))))
        script="\n".join(c.get("code","")for c in self.commands)
        self.assertIn('p.dataid=="P103"',script)
        self.assertEqual(script.count('p.dataid=="P101"'),4)
        rounds=[c for c in options if c["text0"]=="Guard high."]
        self.assertEqual(len(rounds),3)
        for c in rounds:self.assertEqual(c["cmdblocks"],[[d.setv("W")],[d.setv("W",False)],[d.setv("X",0)]])
        for i,p in enumerate(self.parents):
            values=[c["rvar"]for c in forest(p)if c["cmd"]=="cmd_compute" and c["lvar"]==d.STEP]
            self.assertEqual(values,[i+1,d.AGREED])

    def test_prize(self):
        no_combat={"cmd_memberop","cmd_battle","cmd_skillop","cmd_equipment","cmd_hp","cmd_money"}
        self.assertFalse([c for c in self.commands if c["cmd"] in no_combat])
        items=[c for c in self.commands if c["cmd"]=="cmd_itemop"]
        self.assertEqual(items,[dict(cmd="cmd_itemop",op=0,itemid="W114",LV=1,num=1)])
        bow=json.loads((PROJ/"data/weapon.json").read_bytes())["W114"]
        self.assertEqual(bow["name"],"Rattan Yumi")
        self.assertNotIn("stacknum",bow)
        counts=Counter((c["lvar"],c["rvar"]) for c in self.commands if c["cmd"]=="cmd_compute" and c["lvar"][0]=="G")
        self.assertEqual(counts,{("G060",2):1,("G1839",1):1,("G1839",2):1,("G1839",3):2,("G1839",4):1,("G1839",5):1})
        payment=self.duel["page"][0]["cmdblock"][0]["cmdblocks"][1][0]["cmdblocks"][0]
        self.assertEqual(payment[-4:-1],[items[0],dict(d.setv("G060",2),op="+="),d.setv(d.STEP,d.PAID)])

    def test_passers(self):
        town=json.loads((PROJ/"plugin/rokugan/townlife/M285.json").read_bytes())
        paths=list(city_paths(town))
        self.assertGreater(len(paths),500)
        watchers=[(41.23,7.88),(44.876,7.89),(40.502,7.93),(43.562,7.93),(45.511,7.91)]
        for p in [*watchers,(41.85,7.09),(44.22,7.09),(43.,7.712)]:
            self.assertGreater(min(gap(p,a,b) for f,i,a,b in paths),.75)
        for p in watchers:
            self.assertGreater(min(math.dist(p,h)for h in watchers if h!=p),.59)


    def test_props(self):
        from human_fit import exists, motion
        tracks=motion("native_environment/ice_duel_grip")
        self.assertEqual({len(b["keys"]) for b in tracks},{128})
        self.assertTrue({"handF","handN","upperN","spine","pelvis"}<={b["name"] for b in tracks})
        for name in ("shelf","west","east","mark","bow"):
            for ext in ("pm","mdl"):
                self.assertTrue(exists(f"resource/native_environment/ice_duel_{name}.{ext}"))


def verify(k):
    case=route(k)
    path=OUT/("ice_"+k)
    log=(path/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log
    assert not re.search(r"BOT (jump|STUCK|evalf .* threw|threw)|AN ERROR|Exception in thread|NOT (set|reached)|missing scene actor",log)

    def rows(tag):
        return [s.split()[1:] for s in log.splitlines() if s.startswith("[ICE"+tag+"] ")]

    traces=rows("")
    party=rows("-PARTY")
    assert len(traces)==len(party)>1
    assert all(t[6:8]==["69","0"]for t in traces),traces
    if case[3]:
        assert (path/"state.bin").stat().st_size>1024 and "[WICKET-SAVE]" in log
    if len(case[0])==2:assert "LOADSHOT done" in log
    if k=="west":
        assert rows("-SWAP")==[["2","P101"]]
        assert "P131" in party[-1][2] and "P101" in party[0][2]
        assert party[0][:2]+party[0][3:]==party[-1][:2]+party[-1][3:]
    else:assert all(p==party[0]for p in party),party
    if k in ("swapped","agreement"):assert "P131" in party[0][2] and "P101" not in " ".join(party[0])
    if k in ("win","accept","repeat","abort"):
        assert all(s[4:6]==["42","3"]for s in traces)
    else:assert all(s[4:6]==["0","0"]for s in traces)
    expected=dict(practice="0",win="04",accept="45",repeat="5",wrong="045",east="0235",
                  west="01",swapped="13",agreement="35",read="01",leave="0",solo="0",packed="0235",
                  both="0245",retreat="0",abort="045",shore="0",witness="0")
    progress=""
    for s in traces:
        if not progress.endswith(s[1]):progress+=s[1]
        paid=int(s[1]=="5")
        assert int(s[2])==paid+(99 if k=="packed" else 0),s
        assert int(s[3])==12+paid*2,s
        if s[0]=="M285":assert float(s[-1])>=6.5,s
    assert progress==expected[k],(k,progress,traces)
    stages=rows("-STAGE")
    assert len(stages)==sum(t[0]=="M285" for t in traces)
    for z in stages:
        assert z[:3]==["0"]*3,z
        assert abs(float(z[3])-15.)<.05,z
        assert z[4:]==(["1","2","2"] if k=="east" else ["0","0","0"]),z
    selected={r[8] for r in traces}
    if k=="shore":assert {"207","219","25"}<=selected and "Lanterns drift" not in log and "CHOICE 1: Leave." in log
    if k=="witness":assert {"202","220","25"}<=selected and "Added to the court record" not in log and "CHOICE 1: Leave." in log
    if k=="repeat":assert "polishing a yari" not in log
    if k=="packed":assert rows("-BAG") and all(v==["99"] for v in rows("-BAG"))
    if k=="abort":assert rows("-RETRY")==[["3"],["7"]]
    looks=rows("-LOOK")
    tags={t[0]for t in looks}
    for tag in tags:assert (path/(path.name+"_"+tag+".png")).stat().st_size>512
    if k in ("win","both","wrong","abort"):
        assert {"signal845H","signal845L","catch546H","catch546L"}<=tags,tags
    if k in ("wrong",):assert "miss553" in tags
    if k=="practice":assert "practice896" in tags and "catch546H" in tags
    if k=="retreat":assert log.count("Step back.")==2
    if k=="solo":assert "CHOICE" not in log
    if k=="west":assert "west1510" in tags
    if k=="swapped":assert "east1530" in tags
    if k in ("east","packed"):assert {"east1530","west1510"}<=tags
    if k!="repeat":assert ("yumi1290" in tags)==(progress[-1]=="5")
    else:assert not tags
    for tag,i,pid,x,z,y in looks:
        assert 1.96<float(y)<2.24,(k,tag,pid,y)
        if tag.startswith(("catch","signal","practice","miss")):
            assert pid=="P103" and float(z)<5.3
        if tag=="west1510" and k=="west":assert pid=="P101"
    print(k,progress,traces[-1][:8],flush=True)


if __name__=="__main__":
    if len(sys.argv)<3 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Specify --engine or --verify and all, or one or more cases")
    for name in CASES if sys.argv[2]=="all" else sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(name)
