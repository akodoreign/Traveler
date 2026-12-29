"""The Same Dojo. Run --engine all in order or --verify all on receipts."""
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
import same_dojo as d
from test_lantern_memorial import OUT, PROJ, SAVE, PAVEMENT, forest

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G614,G645,G616,G060=12,G1227=69"
FULL="P107,P101,P131"
ROAD=("M285",115,20)
EAST=("M285",121,20)
CASES="bless detour return repeat charm swap receive changed finish visitor absent abort old leader companion withdraw".split()


def check(x,z,ms=3780):
    return [f"face {x} {z}","wait 715",TRACE,"hold z 111",f"wait {ms}",TRACE]


CRAB=["goto 116.13 24.98 9000"]
SHIBA=["goto 121.42 25.65 8900"]
H=check(116.3,26.88)
S=check(123.16,24.9)
GIVE=check(123.16,24.9,8540)
GET=check(116.3,26.88,11130)
HOME=["goto 119.89 24.85 9450","goto 119.85 19.82 6900","goto 95 19.65 21100",
      "goto 95 25 8300","goto 92 25 8000","hold up 573","untilmap M935 35000","wait 4540",TRACE]
OUTSIDE=[TRACE if i.startswith("evalf ") else i for i in PAVEMENT]+[
         "goto 95 25 7300","goto 95 19.9 9070","goto 116.25 19.9 17200"]
BOTH="G643,G644"


def route(k):
    if k=="bless":return ROAD,CRAB+H+SHIBA+S+CRAB+H+H,"10",True,12.46,"","",[]
    if k=="detour":return ("M285","bless"),HOME+OUTSIDE+["goto 121.4 19.9 8200"]+SHIBA+GIVE,"0",True,0.,"","",[]
    if k=="return":return ("M285","detour"),S+CRAB+GET,"0",True,0.,"","",[]
    if k=="repeat":return ("M285","return"),H+SHIBA+S+CRAB+H,"0",False,0.,"","",[]
    if k=="charm":return EAST,SHIBA+S+CRAB+H+H+HOME,"2",True,17.39,FULL,"G293=6,G294=3",["dojoswap"]
    if k=="swap":return ("M935","charm"),OUTSIDE+["goto 121.4 19.9 8200"]+SHIBA+GIVE,"0",True,0.,"","",[]
    if k=="receive":return ("M285","swap"),CRAB+GET,"0",False,0.,"","",[]
    if k=="changed":return EAST,SHIBA+GIVE+HOME,"0",True,23.98,FULL,BOTH+",G1958=3",["dojoswap"]
    if k=="finish":return ("M935","changed"),OUTSIDE+CRAB+GET,"0",False,0.,"","",[]
    if k=="visitor":return EAST,SHIBA+S+CRAB+H+SHIBA+GIVE+CRAB+GET,"0",False,14.6,"P107","G643,G633,G1957",[]
    if k=="absent":return ROAD,CRAB+H+H+SHIBA+GIVE+CRAB+GET,"2",False,17.73,FULL,"G644,G1730,G1731,G1719",[]
    if k=="abort":return ROAD,CRAB+H+GET,"0",False,7.4,FULL,BOTH+",G1958=2",[]
    if k=="old":return ROAD,CRAB+H+SHIBA+S,"0",False,18.3,"",BOTH+",G631,G1956=1",["item A110x1"]
    if k=="leader":return ROAD,CRAB+H+SHIBA+GIVE+CRAB+GET,"2",False,9.63,"P104,P107",BOTH,[]
    if k=="companion":return ROAD,CRAB+H+SHIBA+GIVE+CRAB+GET,"0",False,15.3,"P104,P101",BOTH,[]
    if k=="withdraw":return EAST,SHIBA+GIVE+CRAB+GET,"0",False,17.22,"P107",BOTH+",G1958=1",["item A110x1"]
    raise KeyError(k)

def leader(k):
    if k=="leader":return "P101"
    if k in ("visitor","companion","withdraw"):return "P103"
    return "P104"


def engine(k):
    name="dojo_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("dojo_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("dojo_"+seed)/"state.bin").read_bytes()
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



def city_paths(city):
    for f in city['folk']:
        for i,loop in enumerate(f['loops']):
            pts=[]
            for s in loop:
                pts.extend([s["p"],*s.get("w",[])])
            for a,b in zip(pts,pts[1:]+pts[:1]):
                yield f["name"],str(i),a,b
        for link,extra in f['links'].items():
            i,j=map(int,link.split('>'))
            pts=[f["loops"][i][0]["p"],*extra,f["loops"][j][0]["p"]]
            for a,b in zip(pts,pts[1:]):
                yield f["name"],link,a,b

def gap(q,a,b):
    x,z=q
    dx,dz=b[0]-a[0],b[1]-a[1]
    k=min(1.,max(0.,((x-a[0])*dx+(z-a[1])*dz)/max(.000001,dx*dx+dz*dz)))
    return math.hypot(x-a[0]-k*dx,z-a[1]-k*dz)


class SameDojo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        cls.events=json.loads((PROJ/"data/map.json").read_bytes())["M285"]["event"]
        cls.raw=gen_maps.make("M285")[1].ev
        cls.commands=list(forest([cls.events[k] for k in ("#21#","#22#")]))

    def test_rebuild(self):
        fresh=deepcopy(self.raw)
        maps={"M285":{"event":fresh}}
        flags={}
        d.apply(maps,flags)
        before=deepcopy(maps)
        d.apply(maps,flags)
        self.assertEqual(maps,before)
        self.assertEqual(flags,{"G1958":{"name":"Same Dojo, carrying a message","type":2,"defval":0}})
        self.assertEqual({k for k,v in fresh.items() if self.raw.get(k)!=v},{"#21#","#22#"})
        for k in ("#21#","#22#"):
            self.assertEqual(fresh[k],self.events[k])

    def test_collision(self):
        for n in (21,22):
            fresh=deepcopy(self.raw)
            fresh[f"#{n}#"]["mdlid"]="EP001"
            self.assertRaises(ValueError,d.apply,{"M285":{"event":fresh}},{})
        self.assertRaises(ValueError,d.apply,{"M285":{"event":self.events}},{"G1958":{"type":1}})

    def test_identity(self):
        self.assertEqual(self.events["#21#"]["pos"],[116.3,4,26.88,2])
        self.assertEqual(self.events["#22#"]["pos"],[123.16,4,24.9,2])
        for n,model in ((21,"EP1142"),(22,"EP504")):
            self.assertEqual([k for k,c in self.events.items() if c.get("mdlid")==model],[f"#{n}#"])
        self.assertEqual(self.events["#24#"]["mdlid"],"EP378")
        self.assertEqual([p["reqs"] for p in self.events["#21#"]["page"]],
                         [p["reqs"] for p in self.raw["#21#"]["page"]])

    def test_messages(self):
        raw=list(forest([self.raw[k] for k in ("#21#","#22#")]))
        def lines(cs):
            return Counter(c["text"] for c in cs if c["cmd"]=="cmd_showmsg")
        self.assertEqual(lines(self.commands),lines(raw))
        self.assertEqual(sum(lines(raw).values()),7)
        self.assertEqual({c["name"] for c in self.commands if c["cmd"]=="cmd_showmsg" and c.get("name")},
                         {"Hida bushi","Shiba bushi","Isawa Haruki"})

    def test_choices(self):
        msg=self.events["#21#"]["page"][1]["cmdblock"][1]
        req=msg["cmdblocks"][1][0]["cmdblocks"][1]
        self.assertEqual(req[1:3],[d.setv("X",0),d.inquire("P101")])
        self.assertEqual(req[3]["reqs"],[d.flag("W")])
        (three,),(two,)=req[3]["cmdblocks"]
        original=self.raw["#21#"]["page"][1]["cmdblock"][1]
        self.assertEqual(three["cmdblocks"][:2],two["cmdblocks"])
        self.assertEqual(two["cmdblocks"],[[d.setv("X",1)],[]])
        for key in ("text0","text1"):
            self.assertEqual(two[key],original[key])
            self.assertEqual(three[key],original[key])
        self.assertFalse(two.get("text2"))
        self.assertIn("Charm",three["text2"])
        self.assertEqual(three["cmdblocks"][2],[d.setv("X",3)])

    def test_receipt(self):
        all_items=[c for c in self.commands if c["cmd"] in ("cmd_itemop","cmd_memberop")]
        done=self.events["#21#"]["page"][1]["cmdblock"][1]["cmdblocks"][0]
        self.assertEqual(all_items,[done[-4]])
        self.assertEqual((done[-4]["itemid"],done[-4]["num"]),("A110",1))
        self.assertEqual(done[-3:-1],[d.setv("G631"),d.setv(d.STEP,0)])
        self.assertEqual(done[-1]["text"],"Got a Kabuto.")
        for flag in ("G631","G643","G644"):
            self.assertEqual([c for c in self.commands if c.get("lvar")==flag],[d.setv(flag)])
        self.assertFalse(any(c.get("lvar") in {"G293","G294","G1227","G633","G1956","G1957","G1719"}
                             for c in self.commands))

    def test_walking_lanes(self):
        root=PROJ/"plugin/rokugan"
        paths=list(city_paths(json.loads((root/"townlife/M285.json").read_bytes())))
        plan=(root/"RokuganSameDojo.sk").read_text(encoding="utf8")
        seats=json.loads(re.search(r"local seats=(.+);",plan).group(1))
        self.assertEqual(len(seats),5)
        points=seats+[[57.38,13.94]]
        for n in (21,22):
            pos=self.events[f"#{n}#"]["pos"]
            points.append([pos[0]*.5,pos[2]*.5])
        for point in points:
            # Both the daily circuits and the connecting paths into the houses.
            self.assertGreater(min(gap(point,a,b) for _,_,a,b in paths),.69)
            for lamp in ((59.25,11.75),(62.25,12.75),(63.13,11.75)):
                self.assertGreater(math.dist(point,lamp),.55)
            # The commander and his three dusk marchers pass on the street.
            for i in range(4):
                self.assertGreater(gap(point,(56.-i*1.18,10.6-.38*i),(64.8-1.04*i,10.46-.38*i)),.85)
        # During the brief exchange, the only links through its center
        # are the three shift changes. They must yield until the scene ends.
        stage=((58.48,12.375),(59.89,12.43),(60.43,13.05),(59.,13.44))
        crossing={(name,leg) for name,leg,a,b in paths if min(gap(p,a,b) for p in stage)<.6}
        self.assertEqual({n for n,leg in crossing},{"Kanta","Yasuke","Naoji"})
        self.assertTrue(all(">" in leg for _,leg in crossing))

    def test_handoffs(self):
        from motfile import load
        bank=PROJ/"resource"/"native_environment"
        tracks=load(bank/"dojo_offer.mot")["parts"]
        self.assertEqual({len(b["keys"]) for b in tracks},{200})
        self.assertTrue({"handF","handN","upperN","spine","pelvis"}<={b["name"] for b in tracks})
        for name in ("rack","kabuto","crab","shiba"):
            for ext in ("pm","mdl"):
                self.assertTrue((bank/f"dojo_{name}.{ext}").is_file())


def verify(k):
    case=route(k)
    path=OUT/("dojo_"+k)
    log=(path/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log
    assert not re.search(r"BOT (jump|STUCK|evalf .* threw|threw)|AN ERROR|Exception in thread|NOT (set|reached)|missing scene actor",log)

    def rows(tag,source=log):
        return [s.split()[1:] for s in source.splitlines() if s.startswith("[DOJO"+tag+"] ")]

    traces=rows("")
    party=rows("-PARTY")
    assert len(traces)==len(party)>1
    assert all(t[12]=="0" for t in traces),traces
    if case[3]:
        assert (path/"state.bin").stat().st_size>1024 and "[WICKET-SAVE]" in log
    if len(case[0])==2:
        _,seed=case[0]
        old=(OUT/("dojo_"+seed)/"log.txt").read_text(errors="replace")
        assert "LOADSHOT done" in log
        assert traces[0][:12]==rows("",old)[-1][:12] and party[0]==rows("-PARTY",old)[-1]
    else:
        people=[leader(k)]+(case[5].split(",") if case[5] else [])
        assert [p[:4] for p in party[0]]==people,party[0]

    if k in ("charm","changed"):
        assert rows("-SWAP")==[["2","P101"]] and traces[-1][0]=="M935"
        assert party[-1][2].startswith("P102") and party[-1][:2]+party[-1][3:]==party[0][:2]+party[0][3:]
        assert all(p==party[0] for p in party[:-1])
    else:
        assert not rows("-SWAP") and all(p==party[0] for p in party)
        assert traces[-1][0]=="M285"
    assert all(t[6:10]==traces[0][6:10] for t in traces)
    assert traces[-1][6:8]==(["6","3"] if k in ("charm","swap","receive") else ["0","0"])
    assert traces[-1][8:10]==["69","12"]
    assert all(t[11]==str(int(k=="absent")) for t in traces)
    if k=="old":
        # The active commander hits #214 as the player passes the street
        # lamp between both repeat visits. Neither check completes his job.
        assert [t[10] for t in traces]==["1","1","1","2","2","2"],traces
        assert traces[2][13]=="21" and traces[3][13]=="22"
        assert float(traces[2][14])<60.25<=float(traces[3][14])
    else:
        assert all(t[10]=="0" for t in traces)

    # Compress repeated checks. Agreeing, delivering, returning and the
    # prior reward survive the exact save boundary without skipping a leg.
    order={
        "bless":"01","detour":"12","return":"20","repeat":"0",
        "charm":"03","swap":"34","receive":"40","changed":"34","finish":"40",
        "visitor":"0560","absent":"0340","abort":"20","old":"0",
        "leader":"0340","companion":"0120","withdraw":"160",
    }
    actual="".join(t[1] for i,t in enumerate(traces) if not i or traces[i-1][1]!=t[1])
    assert actual==order[k],(k,traces)
    paid=k in ("repeat","old")
    fresh=actual.endswith("0") and not paid
    assert traces[-1][2:5]==[str(int(fresh or paid)),"1","1"]
    before=int(paid or k=="withdraw")
    for t in traces:
        assert int(t[5])==before+int(not paid and t[2]=="1")
        if t[1]!="0":assert t[2:5]==["0","1","1"]
    assert log.count("MSG : Got a Kabuto.")==int(fresh)
    assert log.count("MSG : Bless: Haruki walks")==int(k in ("return","companion","abort"))
    assert log.count("MSG Isawa Haruki: Shall I carry")==int(k in ("bless","companion"))
    if k in ("old","repeat"):assert "Kabuto fits you?" in log
    waiting=rows("-WAIT")
    if k=="charm":
        assert len({s[1] for s in waiting if s[0]=="notice980"})==4
    if k=="leader":assert "[RT] CHOICE 2: Charm." in log
    if k in ("bless","charm"):
        assert [t[3:5] for t in traces[0:5:2]]==[["0","0"],["1","0"] if k=="bless" else ["0","1"],["1","1"]]
        if k=="bless":assert traces[6][1:6]==["0","0","1","1","0"]
    if k=="abort":
        assert traces[2][1:6]==["2","0","1","1","0"]
        # Start with two opposite doorway crossings. Check the pause at
        # the first receipt, release on abort and release on completion.
        frozen={s[1]:s for s in rows("-STEP") if s[0]=="return1480"}
        assert set(frozen)=={"4","10"}
        for n,held in frozen.items():
            assert held[2]=="1" and held[3:5]==held[5:7]
            free=[s for s in rows("-FREE") if s[0]==n]
            assert len(free)>=4 and all(s[1]=="0" for s in free),free
            assert free[0][-1]=="walk" and free[0][2:4]!=held[3:5],free
            assert free[-1][2:4]!=free[0][2:4],free
    if k=="detour":assert any(t[0]=="M935" and t[1]=="1" for t in traces)
    chosen="".join(re.findall(r"\[RT\] CHOICE (\d+):",log))
    assert chosen==(case[2] if actual.startswith("0") and len(actual)>1 else ""),(k,chosen)
    stage=rows("-STAGE")
    assert len(stage)==sum(t[0]=="M285" for t in traces)
    assert all(s=="0 0 0 0 1 1 1".split() for s in stage),stage
    assert rows("-SCALE")==[["1.110","1.110"]]*len(stage)
    looks=rows("-LOOK")
    tags={r[0] for r in looks}
    exchanges=set()
    if actual.startswith("0") and len(actual)>1:exchanges.add("offer1500")
    if any(a in actual for a in ("12","34","56","16")):
        exchanges.update(("deliver1540","reply1010"))
        assert "read985" in tags
    if fresh:
        exchanges.update(("return1480","helmet1040"))
        assert {"pair1540","helmet1610"}<=tags
        assert min(float(row[0]) for row in rows("-CLEARANCE"))>.72
        horns=rows("-HELM")
        assert len(horns)==4 and all(float(h[-1])>.22 for h in horns),horns
    assert exchanges==tags.intersection(("offer1500","deliver1540","reply1010","return1480","helmet1040"))
    for tag,index,actor in looks:
        assert (path/(path.name+"_"+tag+".png")).stat().st_size>512
        if tag.startswith(("notice","glance")):continue
        i=2 if k in ("charm","changed","absent") else 1 if k=="companion" else 0
        assert int(index)==i and party[0][i].startswith(actor),(k,index,actor,party[0])
    for tag in exchanges:
        bodies={int(a[1]):[float(x) for x in a[2:]] for a in rows("-BODY") if a[0]==tag}
        assert set(bodies)=={0,1,2} and all(1.96<b[-1]<2.20 for b in bodies.values()),bodies
        receiver=int(tag.startswith(("deliver","reply")))
        assert math.dist(bodies[receiver][2:5],bodies[2][2:5])<.18,(tag,bodies)
    print(k,actual,traces[-1][:8],sorted(tags),flush=True)


if __name__=="__main__":
    if len(sys.argv)<3 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Specify --engine or --verify and all, or one or more cases")
    for name in CASES if sys.argv[2]=="all" else sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(name)
