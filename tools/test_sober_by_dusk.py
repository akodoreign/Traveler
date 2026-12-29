"""The treaty road. Run --engine all in order, or --verify all on receipts."""
from copy import deepcopy
import json
import math
from pathlib import Path
import re
import sys
import unittest
import uuid

import playbot
import sober_by_dusk as sd
from test_lantern_memorial import OUT, PROJ, SAVE, PAVEMENT, forest

TRACE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
BASE = "G614,G645,G616,G060=12,G1227=69"
FULL = "P107,P102,P131"
ROAD = ("M285",106,20)
STONE = ("M285",128,20.9)
CASES = "walk back half inn dawn wait repeat remedy cured leave late missed legacy trial after ritual payment abort".split()


def check(x,z,wait):
    return [f"face {x} {z}","wait 730",TRACE,"hold z 112",f"wait {wait}",TRACE]


ASK = ["goto 110.34 20.9 8470", *check(112,21,6820)]
EAST = ["goto 121.7 19.98 15030","wait 2690",TRACE,"shot @name_mid"]
RINSE = ["goto 128.7 20.9 13400","shot @name_at",*check(129,23,16420)]
REST = ["goto 95 19.65 21100","goto 95 25 8300","goto 92 25 8000","hold up 573",
        "untilmap M935 35000","wait 4540",TRACE]
EXIT = [TRACE if i.startswith("evalf ") else i for i in PAVEMENT]
RESUME = ["goto 95 25 7300","goto 95 19.9 9070","goto 110 19.9 15300"]


def route(k):
    # launch or saved state, path, picks, save, hour, party, flags, optional setup
    if k=="walk": return ROAD,ASK+EAST+RINSE,"0",True,12.48,"","",[]
    if k=="back": return ("M285","walk"),["goto 113.7 20.9 15400",*check(112,21,4380)],"1",False,0.,"","",[]
    if k=="half": return ROAD,ASK+EAST,"0",True,23.68,FULL,"",[]
    if k=="inn": return ("M285","half"),REST+["goto 17 12.6 7460",*check(17,15,15600)],"0",True,0.,"","",[]
    if k=="dawn": return ("M935","inn"),EXIT+RESUME+EAST+RINSE,"0",True,0.,"","",[]
    if k=="wait": return ("M285","dawn"),["goto 113.7 20.9 16400",*check(112,21,16130)],"0",True,0.,"","",[]
    if k=="repeat": return ("M285","wait"),["goto 110.27 20.9 6610",*check(112,21,5110)],"0",False,0.,"","",[]
    if k=="remedy": return ROAD,ASK,"2",True,17.61,FULL,"",["item I172x99","duskpack"]
    if k=="cured": return ("M285","remedy"),["goto 110.34 20.9 8470",*check(112,21,16320)],"0",False,0.,"","",[]
    if k=="leave": return ROAD,ASK,"1",False,11.36,"P102","",[]
    if k=="late": return ROAD,ASK+REST,"0",True,19.86,"P102","",[]
    if k=="missed": return ("M935","late"),EXIT+RESUME+EAST+RINSE,"0",False,0.,"","",[]
    if k=="legacy": return ROAD,ASK[:5]+["wait 15350",TRACE],"0",False,19.97,"","G633",["item A111x1"]
    if k=="trial":
        return ROAD,ASK+check(112,21,4610)+EAST+["goto 128.7 20.9 13400",*check(129,23,4750)],"2",False,14.17,"P102","G1956=1,G1730,G1731,G1227=246",[]
    if k=="after": return STONE,check(129,23,18360),"0",False,12.24,"P102","G1956=1,G1730,G1731,G1732,G1719",[]
    if k=="ritual": return STONE,check(129,23,7940)+check(129,23,6980)+check(129,23,7190)+check(129,23,3400),"1002",False,12.4,"","",["dusktaint"]
    if k=="abort":
        return ROAD,[*ASK,*ASK[:5],"wait 15600",TRACE],"0",False,17.1,FULL,"G633",["item A111x1","duskabort"]
    if k=="payment": return STONE,["wait 2070",TRACE],"0",False,22.92,"","G1956=3",[]
    raise KeyError(k)


def engine(k):
    name="dusk_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("dusk_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    if k in ("half","late"):
        from test_lantern_memorial import BASE as RITES
        v=RITES+",G630,G642,G638,G1948=9,G1227=70,G060=12"
    if k=="trial":
        from test_envoy_house import FLAGS
        v=FLAGS+",G628,G642,G1956=1,G060=12"
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("dusk_"+seed)/"state.bin").read_bytes()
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


class TreatyShrine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        cls.city = json.loads((PROJ / "data/map.json").read_bytes())["M285"]
        cls.events = cls.city["event"]
        cls.raw = gen_maps.make("M285")[1].ev
        cls.chapter = [cls.events[f"#{n}#"] for n in (20,24,214,215,216,217)]
        cls.commands = list(forest(cls.chapter))

    def test_rebuild(self):
        fresh = deepcopy(self.raw)
        sd.retain("M285",fresh,self.city)
        sd.retain("M285",fresh,self.city)
        self.assertEqual(fresh["#24#"]["page"][2:],self.events["#24#"]["page"][2:])
        flags = {}
        maps = {"M285":{"event":fresh}}
        sd.apply(maps,flags)
        before = deepcopy(maps)
        sd.apply(maps,flags)
        self.assertEqual(maps,before)
        self.assertEqual(set(flags),{"G1956","G1957"})
        for n in (20,24,214,215,216,217):
            k = f"#{n}#"
            self.assertEqual(self.events[k],fresh[k],k)

    def test_collision(self):
        for n in (214,215,216,217):
            d = deepcopy(self.raw)
            d[f"#{n}#"] = {"memo":"other"}
            self.assertRaises(ValueError,sd.apply,{"M285":{"event":d}},{})
        self.assertRaises(ValueError,sd.apply,{"M285":self.city},{"G1956":{"type":1}})
        d = deepcopy(self.raw)
        d["#24#"]["mdlid"] = "EP111"
        self.assertRaises(ValueError,sd.retain,"M285",d,self.city)
        d = deepcopy(self.city)
        d["event"]["#24#"]["page"][3]["reqs"][-1]["lvar"] = "G1718"
        self.assertRaises(ValueError,sd.retain,"M285",deepcopy(self.raw),d)

    def test_choices(self):
        original = self.raw["#24#"]["page"][0]["cmdblock"][1]
        a,b,c,d = self.events["#24#"]["page"]
        intro,hint = a["cmdblock"][0]["cmdblocks"]
        sayo,plain = intro[2]["cmdblocks"]
        self.assertIn('v["dataid"]=="P107"',intro[1]["code"])
        self.assertEqual(len(plain[0]["cmdblocks"]),2)
        self.assertEqual(plain[0]["cmdblocks"][1],[])
        self.assertEqual(sayo[0]["cmdblocks"][:2],plain[0]["cmdblocks"])
        self.assertEqual(len(sayo[0]["cmdblocks"]),3)
        self.assertTrue(all(plain[0][k]==sayo[0][k]==original[k] for k in ("text0","text1")))
        self.assertTrue(all(p["reqs"][:2]==[sd.flag("G1730"),sd.flag("G1732",False)] for p in (c,d)))
        self.assertEqual([p["reqs"][-1] for p in (c,d)],[sd.flag("G1719",v) for v in (False,True)])
        self.assertEqual(b["reqs"],[sd.flag("G633")])

    def test_award(self):
        original = self.raw["#24#"]["page"][0]["cmdblock"][1]["cmdblocks"][0]
        expected = [original[i] for i in (3,5,7)]
        found = [c for c in self.commands if c["cmd"]=="cmd_itemop" or c.get("lvar") in ("G060","G633")]
        self.assertEqual(found,expected)
        payment = self.events["#215#"]
        self.assertEqual(payment["reqs0"],[sd.flag("G1956",3),sd.flag("G633",False)])
        pay = payment["page"][0]["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(pay[:4],expected+[sd.setv("G1956",0)])
        self.assertEqual(self.events["#214#"]["reqs0"],sd.HALF)
        self.assertEqual([self.events[f"#{n}#"]["reqs0"] for n in (216,217)],[sd.SHOW,sd.SHOW])

    def test_prayer(self):
        old = deepcopy(self.raw["#20#"]["page"][0]["cmdblock"])
        old[1]["text0"]="Pray. (Draw out fresh Taint)"
        old[1]["cmdblocks"][0][1]["cmdblocks"][0][0]["text"]="The offering water clouds over, then clears. The fresh Taint is drawn out before it can root."
        new = self.events["#20#"]["page"][0]["cmdblock"][1]["cmdblocks"][1]
        def choices(rows):
            return [c for c in forest(rows) if c["cmd"] in ("cmd_hpmp","cmd_showmsg") or
                    "cleanseTaint" in c.get("code","")]
        self.assertEqual(choices(new),choices(old))
        self.assertEqual(new[1]["cmdblocks"][2],[])
        self.assertTrue(all(new[1][k]==old[1][k] for k in ("text0","text1","text2")))

    def test_clearance(self):
        import dusk_props
        bank=(PROJ/"resource/native_environment/index.json").read_bytes()
        self.assertEqual(dusk_props.index(bank),bank)
        city=json.loads(bank)["M285"]
        lamp=[a for a in city["placements"] if a[0]=="treaty_snow_lantern" and a[1:4:2]==[63.13,11.75]]
        light=[a for a in city["poolLights"] if a[:3:2]==[63.13,11.75]]
        self.assertEqual(len(lamp),1)
        self.assertEqual(len(light),1)
        self.assertAlmostEqual(light[0][1]-lamp[0][2],.83*lamp[0][4])
        self.assertGreater(64.84-.91-.355-(lamp[0][1]+.29*lamp[0][4]),.19)
        stale=deepcopy(city)
        stale["poolLights"].remove(light[0])
        self.assertRaises(ValueError,dusk_props.clear_lamp,stale)

    def test_motion(self):
        from motfile import load
        for name,n in (("wash",141),("offer",200)):
            path=PROJ / "resource" / "native_environment" / f"dusk_{name}.mot"
            tracks=load(path)["parts"]
            self.assertEqual({len(b["keys"]) for b in tracks},{n})
            self.assertTrue({"handF","handN","upperN","spine","pelvis"}<={b["name"] for b in tracks})


def verify(k):
    path = OUT/("dusk_"+k)
    log = (path/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log
    assert not re.search(r"BOT (jump|STUCK|evalf .* threw|threw)|AN ERROR|NOT (set|reached)|missing scene actor",log)
    def rows(tag):
        return [s.split()[1:] for s in log.splitlines() if s.startswith("[DUSK"+tag+"] ")]
    traces = rows("")
    crews = rows("-PARTY")
    levels = rows("-LEDGER")
    looks = {row[0] for row in rows("-LOOK")}
    assert len(crews)==len(levels)==len(traces)>1
    t = traces[-1]
    case = route(k)
    fresh = k in ("walk","dawn","remedy","missed","after","payment")
    done = fresh or k in ("back","cured","wait","repeat","legacy","abort")
    procession = k in ("cured","wait","legacy","abort")
    print(k,t,sorted(looks),flush=True)
    assert all(c==crews[0] for c in crews)
    assert len({x[10] for x in traces})==1
    assert t[3]=="0" and abs(float(t[-1])-(8. if t[0]=="M935" else 15.))<.03
    if case[3]:assert (path/"state.bin").stat().st_size>1024
    if len(case[0])==2:
        parent=(OUT/("dusk_"+case[0][1])/"log.txt").read_text(errors="replace")
        def prior(tag):
            return [s.split()[1:] for s in parent.splitlines() if s.startswith("[DUSK"+tag+"] ")][-1]
        assert traces[0][4:11]==prior("")[4:11] and prior("-PARTY")==crews[0]
        assert "LOADSHOT done" in log
    times = [24*int(s[1])+float(s[2]) for s in traces]
    assert all(b>=a for a,b in zip(times,times[1:])), times
    assert log.count("MSG : Got a Shugenja's Haori.")==log.count("MSG : (Honor +1)")==int(fresh)
    assert t[6]==str(int(done))
    honor = 13 if done and k not in ("legacy","abort") else 12
    assert int(t[8])==honor, (k,t)
    assert int(t[7])==(100 if k in ("remedy","cured") else int(done))
    state = {"half":2,"inn":2,"late":1,"trial":1}.get(k,0)
    assert int(t[4])==state
    assert (t[0]=="M935")== (k in ("inn","late"))
    assert int(t[5])==int(procession or k=="repeat")
    assert t[9]==str(int(k in ("trial","after")))
    altar = {"path1340","wash1120","wash1790","robe940","return1630"}
    if k in ("walk","dawn","missed","after"):
        assert altar<=looks
        assert any(s[11]=="20" for s in traces)
        assert log.count("Halfway there the commander stops singing")==1
        assert "(Honor +1)" in log
    else:
        assert not altar.intersection(looks)
    start = k in ("walk","half","late")
    assert ("start1200" in looks)==start
    assert ("song1160" in looks)==(k in ("walk","half","missed","after"))
    assert log.count("The procession can wait for one prayer")==int(start)
    assert ("tonic1170" in looks)==("drink1410" in looks)==(k=="remedy")
    if k in ("remedy","cured"):
        assert crews[0][1].startswith("P107+") and len(crews[0])==4
        assert all(r[3]=="99" for r in levels)
        assert levels[0][4]==("99" if fresh else "100") and levels[-1][4]=="100"
    if k in ("half","inn","dawn","wait","repeat"):
        assert len(crews[0])==4 and t[10]=="70" and t[1]==("0" if k=="half" else "1")
    if k=="inn":
        assert log.count("Good morning!")==1 and 30.<=times[-1]<30.4
    if k=="late":
        assert "Good morning!" not in log and 19.<times[-1]<21.
    if k=="trial":
        assert t[10]=="246" and log.count("Rope tally, every prisoner")==1
        assert "The Shiba commander. Gendo's notes" in log
        assert "The treaty shrine:" in log and "The procession is at dusk." not in log
    if k=="leave":assert "Leave him." in log
    if k=="ritual":
        assert looks=={"cloud1680","pray1750","clear1370"}
        assert levels[0][:2]==["1","0"] and levels[-1][0]=="0"
        assert levels[-1][1]==levels[-1][2] and int(levels[-1][1])>0
        assert log.count("CHOICE 2: Leave.")==1
    if k=="back":assert "Come back later." in log and times[-1]-times[0]<.25
    if k=="repeat":assert "Don't tell anyone" in log and "CHOICE" not in log
    if procession:
        places=[]
        for line in log.splitlines():
            if line.startswith("[DUSK-VERGE] "):
                n,x,z,X,Z=map(float,line.split()[1:])
                assert all(math.hypot(X-u,Z-v)>.58 for u,v in places), (places,line)
                if Z==11.31 and Z!=z:
                    assert 56.90<X<64.11 and min(abs(X-59.25),abs(X-63.13))>.37
                places.append((X,Z))
            if line.startswith("[DUSK-STREET] "):
                places=[]
        street=rows("-STREET")
        assert len(street)==(2 if k=="abort" else 1), street
        for closest,samples,held,stuck in street:
            assert float(closest)>.58 and int(samples)>30 and int(stuck)==0,street
        if k=="abort":
            assert any(n=="19" and abs(float(z)-float(Z))>.65 for n,x,z,X,Z in rows("-VERGE"))
            lamp=rows("-LAMP")
            assert len(lamp)>=2 and all(int(talk)==0 and float(x)>59.87 for talk,x in lamp),lamp
            assert float(lamp[-1][1])>float(lamp[0][1])+.35,lamp
        assert looks=={"form1380","march3010","bow860"}
        assert log.count("Watch the procession." if k in ("cured","abort") else "Wait for the procession at 5 pm.")==1
        assert all(17<=float(v[2])<19 for v in rows("-LOOK"))
        if k=="abort":
            assert rows("-ABORT")[0]==["0"]*5 and rows("-ABORT")[-1]==["0","1","0","0","0"]
            assert "Dusk. Procession. Sober." in log and times[-1]-times[0]<.3
        if k=="legacy":assert 41.<=times[-1]<41.3
        if k=="cured":assert times[-1]-times[0]<.25
        for frame in looks:
            assert {"24","216","217"}<={v[1] for v in rows("-BODY") if v[0]==frame}
    def joint(tag,who,first):
        body, = [v for v in rows("-BODY") if v[0]==tag and v[1]==who]
        return [float(x) for x in body[first:first+3]]
    if "robe940" in looks:
        assert math.dist(joint("robe940","0",5),joint("robe940","24",5))<.21
        assert math.dist(joint("wash1790","24",5),joint("wash1790","24",8))<.27
    if "tonic1170" in looks:
        assert math.dist(joint("tonic1170","107",5),joint("tonic1170","24",5))<.22
        assert math.dist(joint("drink1410","24",5),joint("drink1410","24",8))<.30
    if "march3010" in looks:
        for who in ("24","216","217"):
            x,z,y = joint("march3010",who,2)
            assert 57.<x<62. and 9.<z<11. and 1.95<y<2.27
        assert rows("-POS")[-1][:3]==["24","56.000","10.500"]
    assert all((path/("dusk_"+k+"_"+tag+".png")).is_file() for tag in looks)
    print(k,"PASS",flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for name in (CASES if sys.argv[2]=="all" else sys.argv[2:]):
            (engine if sys.argv[1]=="--engine" else verify)(name)
    else:unittest.main()
