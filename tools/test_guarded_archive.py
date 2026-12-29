"""The Archive at Night. Run --engine all in order or --verify all on receipts."""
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
import guarded_archive as d
from test_same_dojo import city_paths, gap
from test_lantern_memorial import OUT, PROJ, SAVE, PAVEMENT, forest

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G614,G645,G616,G060=12,G1227=69"
FULL="P107,P102,P101"
STREET=("M285",106,20)
CASES="sense read dawn swap changed return leave decline after old packed abort guard hire legacy neighbor tap".split()
ESCORT="G293=42,G294=3,G607"

def check(x,z,ms):
    return [f"face {x} {z}","wait 715",TRACE,"hold z 111",f"wait {ms}",TRACE]

GATE=["goto 106 25 8350"]
SHUTTER=["goto 104 25.9 9500"]
START=check(106,27,5910)
READ=check(104,26.84,11450)
GIVE=check(106,27,6110)
HOME=["goto 105 19.93 8990","goto 95 19.65 15100",
      "goto 95 25 8300","goto 92 25 8000","hold up 573","untilmap M935 35000","wait 4540",TRACE]
OUTSIDE=[TRACE if i.startswith("evalf ") else i for i in PAVEMENT]+[
         "goto 95 25 7300","goto 95 19.9 9070","goto 106 19.9 14200"]

REST=["goto 17 12.6 7700",*check(17,15,12920)]
INN="G617,G618,G621,G622,G624,G627,G628,G630,G636,G646,G1730,G1731"
DENY=check(106,27,3080)
PASS=check(104,26.84,3380)


def route(k):
    if k=="sense":return STREET,GATE+START+SHUTTER+PASS,"01",True,10.8,FULL,ESCORT,[]
    if k=="read":return ("M285","sense"),SHUTTER+READ,"0",True,0.,"","",[]
    if k=="dawn":return ("M285","read"),GATE+GIVE+DENY,"0",False,0.,"","",[]
    if k=="swap":return STREET,GATE+START+HOME,"2",True,23.97,FULL,INN,["archiveswap"]
    if k=="changed":return ("M935","swap"),OUTSIDE+SHUTTER+READ+HOME,"",True,0.,"","",[]
    if k=="return":return ("M935","changed"),REST+OUTSIDE+GATE+GIVE+DENY,"00",False,0.,"","",[]
    if k=="leave":return STREET,GATE+DENY+START+SHUTTER+READ+GATE+DENY,"1001",True,5.07,"","",[]
    if k=="decline":
        # The 19:00 street route crosses the far apron. Stop on the shutter
        # side of the guard instead of walking out into the passing traffic.
        back=["goto 105.38 25.36 7220"]
        return ("M285","leave"),GATE+START+SHUTTER+READ+back+GIVE,"00",False,0.,"","",[]
    if k=="after":return STREET,GATE+START+SHUTTER+READ+GATE+GIVE,"20",False,1.36,"P104",ESCORT,[]
    if k=="old":return STREET,GATE+DENY+SHUTTER+GATE+DENY,"",False,12.2,FULL,"G632,G1958=1,G1956=1",["item I171x1"]
    if k=="packed":return STREET,GATE+DENY+GIVE+DENY,"00",False,22.89,"P107","G1959=3",["item I171x99"]
    if k=="abort":return STREET,SHUTTER+PASS+READ+GATE+DENY+GIVE,"0",False,21.3,FULL,"G1959=1,"+ESCORT,[]
    if k=="guard":return STREET,SHUTTER+["shot @name_barred"]+GATE+START+SHUTTER+READ+GATE+GIVE,"00",False,19.7,"P104",ESCORT,[]
    if k=="hire":return STREET,GATE+START+SHUTTER+READ+GATE+GIVE,"20",False,22.24,FULL,ESCORT,[]
    if k=="legacy":return STREET,GATE+START+SHUTTER+READ+GATE+GIVE,"000",False,17.5,"","G1958=2,G1956=1",["item I171x1"]
    if k in ("neighbor","tap"):
        yosai=["goto 102 25 8100"]+check(102,27,4170)
        actions=GATE+START+yosai+SHUTTER+READ+GATE+GIVE+yosai
        if k=="tap":actions=["hold z 54" if s=="hold z 111" else s for s in actions]
        return STREET,actions,"0101",False,22.72,"P107",ESCORT,[]
    raise KeyError(k)


def leader(k):
    if k=="after":return "P102"
    if k=="guard":return "P103"
    return "P104"


def engine(k):
    name="archive_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("archive_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("archive_"+seed)/"state.bin").read_bytes()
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


class ArchiveAtNight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        cls.events=json.loads((PROJ/"data/map.json").read_bytes())["M285"]["event"]
        cls.raw=gen_maps.make("M285")[1].ev
        cls.keeper=cls.events["#23#"]
        cls.shutter=cls.events["#218#"]
        cls.commands=list(forest([cls.keeper,cls.shutter]))

    def test_rebuild(self):
        rows=deepcopy(self.raw)
        maps={"M285":{"event":rows}}
        flags={}
        d.apply(maps,flags)
        before=deepcopy(maps)
        d.apply(maps,flags)
        self.assertEqual(maps,before)
        self.assertEqual(flags,{"G1959":{"name":"The Archive at Night","type":2,"defval":0}})
        self.assertEqual({k for k,v in rows.items() if self.raw.get(k)!=v},{"#23#","#218#"})
        for k in ("#23#","#218#"):self.assertEqual(rows[k],self.events[k])

    def test_collision(self):
        rows=deepcopy(self.raw)
        rows["#218#"]={}
        self.assertRaises(ValueError,d.apply,{"M285":{"event":rows}},{})
        del rows["#218#"]
        rows["#23#"]["mdlid"]="EP001"
        self.assertRaises(ValueError,d.apply,{"M285":{"event":rows}},{})
        self.assertRaises(ValueError,d.apply,{"M285":{"event":self.events}},{"G1959":{"type":1}})

    def test_actors(self):
        self.assertEqual(self.keeper["pos"],[106,4,27,2])
        self.assertEqual(self.keeper["mdlid"],"EP478")
        self.assertEqual(self.shutter["page"][0]["reqs"],
                         [d.flag("G1959",1,">="),d.flag("G1959",2,"<="),d.flag("G632",False)])
        self.assertEqual(self.shutter["pos"],[104,4,26.84,2])
        self.assertEqual(self.shutter["mdl"]["r"],[0,1.,0,.37,1.,.294])
        self.assertEqual(self.events["#101#"]["mdlid"],"EP309")
        self.assertEqual(self.events["#70#"]["mdlid"],"EP551")
        self.assertEqual(self.events["#70#"]["reqs0"],[d.flag("G293",42)])
        self.assertEqual(self.keeper["page"][1],self.raw["#23#"]["page"][1])

    def test_messages(self):
        def records(nodes):
            return Counter(json.dumps(c,sort_keys=True) for c in nodes if c["cmd"]=="cmd_showmsg")
        old=records(forest(self.raw["#23#"]))
        self.assertEqual(sum(old.values()),6)
        self.assertEqual(records(self.commands),old)
        self.assertEqual([m["name"] for m in forest(self.shutter) if m["cmd"]=="cmd_showmsg"],[""])

    def test_choices(self):
        a,b=[m for m in forest(self.raw["#23#"]) if m["cmd"]=="cmd_choices"]
        reply,three,two,wait=[m for m in self.commands if m["cmd"]=="cmd_choices"]
        self.assertEqual([three["text0"],three["text1"]],[a["text0"],a["text1"]])
        self.assertEqual([reply["text0"],reply["text1"]],[b["text0"],b["text1"]])
        self.assertEqual(two["cmdblocks"],[[d.setv("X",1)],[]])
        self.assertEqual(three["cmdblocks"][:2],two["cmdblocks"])
        self.assertEqual(three["cmdblocks"][2],[d.setv("X",2)])
        self.assertIn("Discern",three["text2"])
        self.assertNotIn("text2",two)
        self.assertEqual(reply["cmdblocks"][1],[d.setv(d.STEP,0)])
        self.assertEqual(wait["cmdblocks"][1],[])
        self.assertIn("waitForSceneHour(19.)",wait["cmdblocks"][0][0]["code"])
        self.assertTrue(any('p.dataid=="P102"' in m.get("code","") for m in self.commands))
        self.assertTrue(any("isNight()" in m.get("code","") for m in self.commands))

    def test_reward(self):
        reply=self.keeper["page"][0]["cmdblock"][0]["cmdblocks"][0][0]
        check,give=reply["cmdblocks"][0]
        self.assertIn('countItems("I171",false)<99',check["code"])
        award,full=give["cmdblocks"]
        self.assertEqual([c for c in self.commands if c["cmd"] in ("cmd_itemop","cmd_memberop")],
                         [{"itemid":"I171","cmd":"cmd_itemop","num":1,"op":0,"LV":1}])
        self.assertEqual(award[-3:-1],[d.setv("G632"),d.setv(d.STEP,0)])
        self.assertFalse(any(c["cmd"]=="cmd_compute" for c in forest(full)))
        self.assertEqual(Counter(c["lvar"] for c in self.commands if c["cmd"]=="cmd_compute" and c["lvar"].startswith("G")),
                         Counter({"G1959":5,"G632":1}))

    def test_spacing(self):
        town=json.loads((PROJ/"plugin/rokugan/townlife/M285.json").read_bytes())
        paths=list(city_paths(town))
        self.assertGreater(len(paths),500)
        watch=[(51.82,12.54),(51.112,12.58),(50.39,12.56),(49.67,12.54),(51.66,13.28)]
        for p in [*watch,(52.213,13.5),(52.51,13.17),(53.,13.5)]:
            self.assertGreater(min(gap(p,a,b) for f,i,a,b in paths),.76)
        for p in watch:
            self.assertGreater(min(math.dist(p,z) for z in watch if p!=z),.67)
            self.assertGreater(math.dist(p,(51.,13.5)),.63)

    def test_banks(self):
        from motfile import load
        bank=PROJ/"resource/native_environment"
        tracks=load(bank/"archive_study.mot")["parts"]
        self.assertEqual({len(b["keys"]) for b in tracks},{123})
        self.assertTrue({"handF","handN","upperN","spine","pelvis"}<={b["name"] for b in tracks})
        for name in ("shutter","bar","paper","wick","scroll","room","page"):
            for ext in ("pm","mdl"):self.assertTrue((bank/f"archive_{name}.{ext}").is_file())

def verify(k):
    case=route(k)
    path=OUT/("archive_"+k)
    log=(path/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log
    assert not re.search(r"BOT (jump|STUCK|evalf .* threw|threw)|AN ERROR|Exception in thread|NOT (set|reached)|missing scene actor",log)

    def rows(tag):
        return [s.split()[1:] for s in log.splitlines() if s.startswith("[ARCHIVE"+tag+"] ")]

    traces=rows("")
    party=rows("-PARTY")
    clocks=rows("-CLOCK")
    assert len(traces)==len(party)==len(clocks)>1
    assert all(t[8]=="0" and t[6:8]==["69","12"] for t in traces),traces
    if case[3]:
        assert (path/"state.bin").stat().st_size>1024 and "[WICKET-SAVE]" in log
    if len(case[0])==2:assert "LOADSHOT done" in log
    if k=="swap":
        assert rows("-SWAP")==[["2","P102"]]
        assert "P131" in party[-1][2] and "P102" in party[0][2]
        assert party[0][:2]+party[0][3:]==party[-1][:2]+party[-1][3:]
    else:assert all(p==party[0] for p in party)
    if k in ("changed","return"):assert "P131" in party[0][2] and "P102" not in " ".join(party[0])
    if k in ("dawn","return"):
        # The gesture steps toward the guard. That detour must not pull a
        # follower between them on the next Check at the same position.
        assert traces[-3][9]=="23" and traces[-2][9]=="23" and traces[-1][9]=="23"
        assert all(r[-2:]==["1","1"] for r in rows("-RAY")[-3:])
    expected=dict(sense="01",read="13",dawn="30",swap="02",changed="23",return_="30",leave="0130",
                  decline="0130",after="0230",old="0",packed="30",abort="130",guard="0130",hire="0230",legacy="0130",neighbor="0130",tap="0130")
    actual="".join(z[1] for i,z in enumerate(traces) if i==0 or z[1]!=traces[i-1][1])
    assert actual==expected["return_" if k=="return" else k],(k,actual,traces)
    fresh=k not in ("sense","read","swap","changed","leave","old")
    assert all(z[2]=="0" for z in traces if z[1]!="0")
    assert traces[-1][2]==str(int(fresh or k=="old"))
    assert log.count("MSG : Got a Scroll: Tremor.")==int(fresh)
    assert log.count("He'll be a great man")==int(fresh)
    if k=="packed":
        assert rows("-SPACE")==[["1","98"]]
        assert {t[3] for t in traces}=={"98","99"} and traces[-1][3]=="99"
    else:
        start=int(k in ("old","legacy"))
        assert all(int(t[3])==start+int(fresh and t[2]=="1") for t in traces)
    count=2 if k=="old" else 1 if k in ("packed","dawn","return") else 0
    assert log.count("He's still reading. Thank you.")==count
    assert log.count("a young Asahina, reading a history")==int("13" in actual or "23" in actual)
    chosen="".join(re.findall(r"\[RT\] CHOICE (\d+):",log))
    assert chosen==case[2],(k,chosen)
    escort=k in ("sense","read","dawn","after","abort","guard","hire","neighbor","tap")
    assert all(z[4:6]==(["42","3"] if escort else ["0","0"]) for z in traces),traces
    areas=rows("-STAGE")
    assert len(areas)==sum(t[0]=="M285" for t in traces)
    assert all(z==list("000001"+str(int(escort))) for z in areas),areas
    assert all(abs(float(c[2])-(15. if t[0]=="M285" else 8.))<.01 for c,t in zip(clocks,traces)),clocks
    assert all(z[3:]==clocks[0][3:] for z in clocks)
    hours=[24*int(c[0])+float(c[1]) for c in clocks]
    assert all(a<=b+.001 for a,b in zip(hours,hours[1:])),hours
    if k in ("read","leave","legacy"):
        assert hours[0]<19. and 19.<=hours[-1]<19.25,hours
    elif k=="return":
        assert "Good morning!" in log and 5.99<=hours[-1]%24<6.3,hours
    else:assert hours[-1]-hours[0]<.37,hours
    if k in ("changed","swap","return"):assert {v[0] for v in traces}=={"M285","M935"}
    if k in ("neighbor","tap"):
        assert [int(t[9]) for t in traces[1:-1:2]]==[23,101,218,23,101],traces
        assert log.count("A mirror, a mask and a smile")==2
        assert log.count("Unless the bench gets up first.")==2
    if k=="abort":
        assert rows("-RETRY")==[["3"],["7"]]
        assert [z[1] for z in traces][2:7]==list("11333"),traces
    tags={row[0] for row in rows("-LENS")}
    if fresh:assert {"give1240","give1650"}<=tags
    if "13" in actual or "23" in actual:assert {"shade470","shade1680","shade2860","shade3750","paper1150"}<=tags
    for height in rows("-HEIGHT"):
        if height[0]=="23":
            assert height[1:3]==["side_daidoji_general","1.076"] and 1.98<float(height[3])<2.18,height
        if height[0]=="70":assert height[1]=="side_craneguard"
    for tag in tags:assert (path/(path.name+"_"+tag+".png")).stat().st_size>512
    for tag,idx,id_ in rows("-LOOK"):
        want="P102" if tag.startswith("discern") else "P104"
        assert id_==want and party[0][int(idx)].startswith(id_),(tag,idx,id_,party[0])
    for tag in tags:
        watch=[tuple(float(i) for i in row[3:]) for row in rows("-WATCH") if row[0]==tag]
        for i,pos in enumerate(watch):
            assert all(math.dist(pos,p)>.6 for p in watch[i+1:]),watch
        bodies={int(s[1]):[float(a) for a in s[2:]] for s in rows("-BODY") if s[0]==tag}
        if tag.startswith("give"):
            assert max(math.dist(bodies[0][:3],bodies[1][3:6]),math.dist(bodies[0][3:6],bodies[1][:3]))<.22,bodies
            assert all(1.96<bodies[j][-1]<2.18 for j in (0,1))
        if tag=="shade1680":
            assert 2 in bodies and bodies[2][4]>-5.52
            assert math.dist(bodies[2][3:6],(53.508,-5.43,17.106))>.156
    print(k,actual,traces[-1][:8],(hours[0],hours[-1]),flush=True)


if __name__=="__main__":
    if len(sys.argv)<3 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Specify --engine or --verify and all, or one or more cases")
    for name in CASES if sys.argv[2]=="all" else sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(name)
