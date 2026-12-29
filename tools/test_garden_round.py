"""Reproduce zero Garden standing and the inn detours on a private bench."""
from pathlib import Path
from itertools import groupby
import re
import sys
import unittest
import uuid

import garden_round as d
from garden_lines import LINES, CHOICES
import playbot
from test_garden_night import OUT, PROJ, SAVE

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=12,G300,G301,G302,G303,G313,G315,G319=3,G320,G321,G329,G345,G346,G371,G1243,G1227=23"
DESK=("M902",21.1,13.)
TABLE=("M902",24.82,15.42)
TO_TABLE=["goto 24.73 13.1 4600","goto 24.74 15.58 3900"]
TO_BAR=["goto 22 13.09 4250","goto 21.01 13.04 4200"]


CASES=("night garden book leave return bill rings port good trad edge fail yumi eriko quay defer "
       "broke wake empty again absent gone trade last repeat abort pour cup").split()
to_inn=['goto 39.3 8 13000','goto 61 8 13700',TRACE,'hold down 1580','untilmap M210 23200','wait 4810',TRACE,'shot @name_gateway','goto 79.62 29.72 6240','goto 79.62 18.84 8160','goto 36 18.84 21000',TRACE,'goto 36 22.72 4300','untilmap M902 24400','wait 5370',TRACE]
to_dinner=['hold down 1990','untilmap M210 23000','wait 4560',TRACE,'goto 36 18.84 5600','goto 80 18.84 23000','goto 80 34 13560',TRACE,'hold up 1720','untilmap M211 21000','wait 5260',TRACE,'goto 39.3 8 16200','goto 38 27.50 15000',TRACE]

to_street=["goto 18.1 12.31 5750","hold down 1550","untilmap M210 26100","wait 4750",TRACE]
from_street=["goto 36 18.72 6200","goto 36 22.72 5230","untilmap M902 24100","wait 5530",TRACE]


def check(point,ms,tap=111):
    x,z=point
    return [f"face {x*2} {z*2}","wait 587",TRACE,f"hold z {tap}",f"wait {ms}",TRACE]


def desk(ms=7060,tap=111):
    return check(d.COUNTER,ms,tap)


def service(ms=15200,tap=111):
    return check(d.TABLE,ms,tap)


def route(k):
    def fresh(where,script,reply="",standing=0,n=0,coins=60,team="",more="",save=True):
        return (where,script,reply,save,19.36,team,
                f"G370={standing},G1680={n}"+more,["money "+str(coins)])
    def revisit(seed,steps,ans="",mid="M902"):
        return (mid,seed),steps,ans,True,0.,"","",[]
    if k=="night":return fresh(("M211",38.,27.5),check((19.,15.),5780),"1")
    if k=="good":return fresh(("M902",18.,11.),["face 18 15","wait 590",TRACE],standing=2,team="P100")
    if k=="garden":return revisit("night",to_inn,mid="M211")
    if k=="book":return revisit("garden",["goto 21.09 13.01 4500"]+desk(),"0")
    if k=="leave":return revisit("book",to_street)
    if k=="return":return revisit("leave",from_street,mid="M210")
    if k=="bill":return revisit("return",["goto 24.8 14 5400","goto 24.8 15.77 3900"]+service())
    if k=="rings":return revisit("bill",service(3160)+service(3190))
    if k=="port":return revisit("rings",to_street+to_dinner[4:]+check((19.,15.),5830),"1")
    if k=="edge":return fresh(("M211",61,8),["hold down 1850","untilmap M210 22760","wait 5020",TRACE])
    if k=="fail":return fresh(("M211",38,27.56),check((19.,15.),5630)+check((19.,15.),4330),"11",1)
    if k=="yumi":return fresh(("M211",38,27.5),check((19.,15.),5610)+check((19.,15.),2950),"1",3)
    if k=="eriko":return fresh(("M211",82,26.5),check((41.,14.5),5610)+check((41.,14.5),2950),"1",3)
    if k=="quay":return fresh(("M210",54,20.6),check((27.,11.5),5610)+check((27.,11.5),2950),"1",3,more=",G347")
    if k=="defer":return fresh(TABLE,service(2480)+TO_BAR+desk(5580)+desk(),"20",coins=0)
    if k=="broke":return fresh(TABLE,service(2870)+TO_BAR+desk(),"1",n=1,coins=10)
    if k=="wake":return revisit("broke",["goto 18.1 13.0 5000"]+check((9.,7.5),10920),"0")
    if k=="empty":return revisit("wake",TO_TABLE+service(16500))
    if k=="again":return revisit("empty",service(2630)+TO_BAR+desk(5760))
    if k=="absent":return fresh(DESK,desk(2730)+TO_TABLE+service(2710),n=1,more=",G1321,G1160=2")
    if k=="gone":return fresh(TABLE,service(2730)+TO_BAR+desk(2790),n=3,more=",G1160=2")
    if k=="trade":return revisit("gone",["wait 1520"]+desk(5800))
    if k=="last":
        return fresh(("M902",17.,11.5),["goto 21.15 13.08 5000"]+desk()+TO_TABLE+service(),
                     "0",n=4,coins=121,team="P102,P103,P101",more=",G1207,G1801,G293=8,G294=3")
    if k=="repeat":
        return fresh(DESK,desk()+desk()+TO_TABLE+service(17020)+TO_BAR+desk(6100),"01",n=4)
    if k=="abort":return fresh(TABLE,service(3970)+service(),n=1)
    if k=="trad":return revisit("good",check((9,7.5),5890),"1")
    if k=="pour":return fresh(DESK,desk()+TO_TABLE+service(),"0")
    if k=="cup":return fresh(TABLE,service(17040)+TO_BAR+desk(5280),n=2,coins=0)
    raise ValueError(k)


def engine(k):
    name="round_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("round_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("round_"+seed)/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead="P100" if k in ("rear","absent","gone","last","bond") else "P101",lv="65",party=party,
                 hidden=True,laptop=k in ('ask','empty','away','broke','cup','last'),quiet=True,fast=True,extra=args,secs=323)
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


def states(text):
    return re.findall(r"^\[ROUND\] (M\d+) ([\d.]+) ([\d.]+) (-?\d+) R(-?\d+) B(\d+) P(\d) C(\d+/\d+) (\w+) (\d+) G(\d+) O(\d+) X(\d+)$",text,re.M)


def verify(k):
    path=OUT/("round_"+k)
    b=(path/"log.txt").read_text(errors="replace")
    readings=states(b)
    first,end=readings[0],readings[-1]
    print(k," ".join(end),flush=True)
    assert len(readings)==b.count("[ROUND] ")>=2 and "BOT finished" in b
    errors=re.findall(r"^.*(?:BOT jump|BOT STUCK|BOT detour|Exception in thread|BOT evalf .* threw|AN ERROR|NOT (?:set|reached)|missing scene actor).*$",b,re.M)
    assert not errors,errors[:4]
    assert "(auto):" not in b
    where,steps,answers,*_=route(k)
    choices=re.findall(r"^\[RT\] CHOICE (\d+): (.*)$",b,re.M)
    assert ''.join(n for n,_ in choices)==answers,choices
    assert (path/"state.bin").stat().st_size>1024 and "[WICKET-SAVE] "+end[0] in b
    if len(where)==2:
        source=(OUT/("round_"+where[1])/"log.txt").read_text(errors="replace")
        old=states(source)[-1]
        assert "LOADSAVE done" in b and old[0]==first[0]==where[0] and old[4:]==first[4:],(old,first)
    if k=="trade":
        assert first[8]=="0P100" and end[8]=="0P1007P101"
    else:
        assert all(x[6:9]==first[6:9] for x in readings)
    assert all(x[11:]==first[11:] for x in readings)
    before = "11100" if k=="quay" else "10100"
    after = {"quay":"11101","eriko":"10110","port":"10101","yumi":"10101"}.get(k,before)
    assert first[10]==before and end[10]==after and all(a[10] in (before,after) for a in readings)
    if k=="last":
        assert first[6:9]==("1","8/3","0P1001P1022P1037P101") and first[12]=="11"
    if k in ("absent","gone"):
        assert "P101" not in end[8]
    if k=="abort":assert "[TEA-RETRY] 0 1 60" in b
    if k in ("garden","edge"):
        arrival=next(x for x in readings if x[0]=="M210")
        assert abs(float(arrival[1])-40.5)<.25 and abs(float(arrival[2])-18.5)<.8,arrival
    transitions=[x for x,_ in groupby(a[0] for a in readings)]
    expected={"garden":["M211","M210","M902"],"leave":["M902","M210"],
                "return":["M210","M902"],"port":["M902","M210","M211"],
                "edge":["M211","M210"],"fail":["M211"],"night":["M211"],
                "quay":["M210"],"yumi":["M211"],"eriko":["M211"]}
    assert transitions==expected.get(k,["M902"]),transitions
    if k=="port":
        assert end[3]=="8" and end[10]=="10101",end
        assert "She arrived three months ago." in b and "A tiny silence." not in b
    if k in ("port","eriko","yumi","quay"):
        pressed=b.split(": hold,z,")[1:]
        assert [s.count("[RT] MSG ") for s in pressed]==([3] if k=="port" else [3,1]),k
    if k in ("night","fail"):assert "Make amends at the inn." in b
    visits=re.findall(r"^\[BAR\] (.*)$",b,re.M)
    room=[s for s in readings if s[0]=="M902"]
    assert len(visits)==len(room)
    for row,line in zip(room,visits):
        active={int(n) for n in re.findall(r"(\d+):",line)}
        assert {1,2,3}<=active
        if int(row[4])<=0:assert {4,5,6,7}<=active,(line,row)
        else:
            assert not {4,5,6}.intersection(active),(line,row)
            assert (7 in active)==(row[5]=="4")
    stages={"night":"0","garden":"0","book":"01","leave":"1","return":"1","bill":"14",
            "rings":"4","port":"4","edge":"0","fail":"0","eriko":"0","quay":"0","yumi":"0","good":"0","trad":"0","defer":"0",
            "broke":"12","wake":"2","empty":"23","again":"34","absent":"1","gone":"3",
            "trade":"34","last":"414","repeat":"41234","abort":"14","pour":"014","cup":"234"}
    assert ''.join(x for x,_ in groupby(a[5] for a in readings))==stages[k],readings
    pay=k in ("last","bill","abort","pour")
    for row in readings:
        expected=int(first[9])-(60 if pay and row[5]=="4" and row[4]=="3" else 0)
        assert int(row[9])==expected,row
        if k!="fail":
            assert row[4]==("3" if row[5]=="4" and (k not in ("last","repeat") or row==end or
                                    row[4]=="3") else first[4])
    if k in ("last","repeat","again","trade","cup","pour","bill","abort"):
        assert end[4]=="3"
    if k=="fail":assert (first[4],end[4])==("1","0")
    phases={"book":"offer pay","bill":"serve paid","rings":"served served",
            "defer":"table_first offer offer poor","broke":"short offer work",
            "empty":"serve empties","again":"return_hint returned","trade":"returned","gone":"away away",
            "absent":"away away","last":"offer pay serve paid","pour":"offer pay serve paid",
            "repeat":"offer pay offer work serve empties returned","cup":"serve empties returned",
            "abort":"serve paid"}
    received=re.findall(r"^\[RT\] MSG (.*?): (.*)$",b,re.M)
    if k in ("wake","trad"):
        assert received[0]==("", "Welcome, traveler. A room for the night - no charge for those on the road. Will you stay?"),received
        assert received[1:]==([] if k=="trad" else [
            ("","Then rest well. The bath is hot and the futon is clean."),
            ("","Good morning! Safe travels - and do come back.")]),received
        if k=="wake":
            ticks=re.findall(r"^\[ROUND-TIME\] (\d+) ([\d.]+)$",b,re.M)
            assert len(ticks)==len(readings)
            assert int(ticks[-1][0])==int(ticks[0][0])+1 and 5<=float(ticks[-1][1])<10,ticks
    planned=phases.get(k,"").split()
    if k not in ("trad","wake","port","night","fail","eriko","quay","yumi"):
        assert received==[turn for p in planned for turn in LINES[p]],received
        for n,label in choices:assert CHOICES["offer"][int(n)]==label
    cams=re.findall(r"^\[TEA-CAM\] (\w+) (\d) (\d) (\d) (\d)$",b,re.M)
    shots={row[0] for row in cams}
    for tag,*cast in cams:
        assert cast==["1"]*4,(tag,cast)
        assert (path/(path.name+"_"+tag+".png")).stat().st_size>512
    order={"offer":"counter609","pay":"carry1015","work":"carry1015","serve":"place1071 light1069 strong1219 sip1230 sip2619",
           "empties":"clear1089","returned":"return993"}
    assert shots=={name for p in planned for name in order.get(p,"").split()},shots


def walk(block):
    for row in block:
        yield row
        for nested in row.get("cmdblocks",[]):
            yield from walk(nested)


class RoundTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        cls.market=maps["M210"]["event"]
        cls.maps={key:maps[key] for key in ("M902","M211","M210")}
        cls.g=json.loads((PROJ/"data/gvar.json").read_bytes())
        cls.e=cls.maps["M902"]["event"]

    def test_guards_and_idempotence(self):
        from copy import deepcopy
        m,g=deepcopy(self.maps),deepcopy(self.g)
        m["M211"]["event"]["#84#"]["mdl"]["r"][5]=.5
        for i in (4,5,6,7):self.assertEqual(m["M902"]["event"].pop(f"#{i}#")["memo"],d.TAG)
        for mid,i,flag in (("M211",8,"G350"),("M211",9,"G349"),("M210",10,"G350")):
            event=m[mid]["event"][f"#{i}#"]
            menu=event["page"][0]["cmdblock"][1]["cmdblocks"][0][0]
            ok=menu["cmdblocks"][1][0]["cmdblocks"][1][2]["cmdblocks"][0]
            self.assertEqual(ok[-1],d.setv(flag))
            self.assertEqual(ok.pop(-2),d.code("::rpgstage.searchpush = 0;"))
        self.assertEqual(g.pop(d.STEP)["defval"],0)
        for _ in range(2):
            d.apply(m,g)
            self.assertEqual(m,self.maps)
            self.assertEqual(g,self.g)
        self.assertRaises(ValueError,d.apply,m,{d.STEP:{}})
        m["M902"]["event"]["#6#"]={}
        self.assertRaises(ValueError,d.apply,m,g)
        m["M211"]["event"]["#84#"]["dest"]["evid"]=2
        self.assertRaises(ValueError,d.apply,m,g)

    def test_source(self):
        import gen_maps
        rooms={key:{"event":gen_maps.make(key)[1].ev} for key in self.maps}
        d.apply(rooms,{})
        for i in (4,5,6,7):
            slot=f"#{i}#"
            self.assertEqual(rooms["M902"]["event"][slot],self.e[slot])
        self.assertEqual(rooms["M211"]["event"]["#84#"]["mdl"]["r"][5],1.05)

    def test_access(self):
        gate=self.maps["M211"]["event"]["#84#"]
        self.assertEqual(gate["dest"],dict(mapid="M210",evid=5))
        self.assertEqual(self.market["#5#"]["dest"],dict(mapid="M211",evid=1))
        self.assertEqual(self.market["#94#"]["dest"],dict(mapid="M902",evid=1))
        self.assertEqual(self.e["#1#"]["dest"],dict(mapid="M210",evid=94))
        self.assertEqual(self.e["#2#"]["role"],"hotel")
        self.assertEqual(self.e["#2#"]["price"],d.PRICE)
        self.assertEqual(self.g[d.STANDING]["defval"],3)
        self.assertEqual(gate["mdl"]["r"],[0,1.,0,30.5,6.,1.05])
        z=gate["pos"][2]*.5
        self.assertLess(abs(1.186-z)+.38,gate["mdl"]["r"][5])
        self.assertGreater(self.maps["M211"]["event"]["#1#"]["pos"][2]*.5,
                           z+gate["mdl"]["r"][5]+.38)

    def test_caption_set(self):
        from garden_lines import MOODS
        actual=set()
        for i in (4,5,6,7):
            for p in self.e[f"#{i}#"]["page"]:
                self.assertTrue(any(f["lvar"]==d.STANDING for f in p["reqs"]))
                for cmd in walk(p["cmdblock"]):
                    if cmd["cmd"]=="cmd_showmsg":
                        actual.add((cmd["name"],cmd["text"],cmd.get("emo")))
                    if cmd["cmd"]=="cmd_compute":
                        self.assertIn(cmd["lvar"],(d.STEP,d.STANDING))
                    if cmd["cmd"]=="cmd_moneyop":
                        self.assertEqual((i,cmd["op"],cmd["amount"]),(7,1,60))
        self.assertEqual(actual,{(s,t,m)for key,v in LINES.items() for (s,t),m in zip(v,MOODS[key])})

    def test_cycles(self):
        from itertools import product
        from operator import eq,lt,le,ge,gt
        cmp={"==":eq,"<":lt,"<=":le,">=":ge,">":gt}
        def action(n,member,option=2):
            def ok(req):
                return all(cmp[r["op"]](v[r["lvar"]],r["rvar"]) for r in req)
            def run(block):
                for x in block:
                    kind=x["cmd"]
                    if kind=="cmd_if":run(x["cmdblocks"][int(not ok(x["reqs"]))])
                    elif kind=="cmd_choices":run(x["cmdblocks"][option])
                    elif kind=="cmd_script":
                        if x["code"].startswith("W ="):v["W"]=member
                    elif kind=="cmd_compute":v[x["lvar"]]=x["rvar"]
                    elif kind=="cmd_moneyop":v["MONEY"]-=x["amount"]
                    else:self.assertIn(kind,("cmd_showmsg","cmd_wait"))
            for p in self.e[f"#{n}#"]["page"]:
                if ok(p["reqs"]):run(p["cmdblock"])
        def state():return v[d.STANDING],v[d.STEP],v["MONEY"]
        for first,fee,debt in product((0,4),(0,59,60,132),(-1,0)):
            v={d.STANDING:debt,d.STEP:first,"MONEY":fee}
            action(7,True)
            for method in (0,1,2):action(4,False,method)
            action(4,True)
            self.assertEqual(state(),(debt,first,fee))
            action(4,True,0)
            self.assertEqual(state(),(debt,1 if fee>=60 else first,fee))
            if fee>=60:
                v["MONEY"]=2
                action(7,True)
                self.assertEqual(state(),(debt,1,2))
                v["MONEY"]=fee
                action(7,False)
                self.assertEqual(state(),(debt,1,fee))
                action(7,True)
                for _ in range(2):
                    action(7,True)
                    action(4,True,0)
                self.assertEqual(state(),(3,4,fee-60))
                v[d.STANDING]=0
            remaining=v["MONEY"]
            action(4,True,1)
            action(4,True)
            self.assertEqual(state()[1:],(2,remaining))
            action(7,True)
            action(7,True)
            action(4,False)
            self.assertEqual(state()[1:],(3,remaining))
            self.assertLessEqual(state()[0],0)
            action(4,True)
            action(4,True,0)
            self.assertEqual(state(),(3,4,remaining))


if __name__=="__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Specify --engine or --verify and all, or one or more cases")
    for k in CASES if sys.argv[2]=="all" else sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
