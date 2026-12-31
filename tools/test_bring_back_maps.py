"""Bring Back Maps. Run --engine all in order, then --verify all for receipts."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import bring_back_maps as d
from postgame_maps_lines import LINES, MOODS
from pack_voices import key
import playbot
from test_garden_night import OUT, PROJ, SAVE


TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=12"
POST="G1206,G1207,G1209,G1801"
FULL="P101,P102,P104"
HIRE="G293=8,G294=3"
WEST=("M457",56,16)
LOST=("M458",58,17)
SHIFT="G1691=4,G1692,G1693,G1244=17"
CASES="early decline accept cord pause leave resume bend home reward repeat direct shelter cut back other again".split()


def check(x,z,ms):
    return [f"face {x} {z}","wait 674",TRACE,"hold z 111",f"wait {ms}",TRACE]


GATE=["goto 58 12 5200","goto 77 12 12000","goto 81 14 6200","goto 81 34 11900",
      "hold up 1011","untilmap M458 35000","wait 5270",TRACE,"shot @name_east"]
FLAG=["goto 46 20.4 9400","goto 50 17 7200"]+check(52.28,17.38,4120)
SEEP=["goto 58 17 9300"]
FIND=check(61.2,17.85,10520)
BEND=["goto 69 17 9500",TRACE,"shot @name_trail","goto 75 19 9400"]+check(77.4,20.25,11180)
EXIT=["goto 49 18.4 14800","goto 45 20.9 7200","goto 32 20 9200","goto 5 20 14000","hold left 1580",
      "untilmap M457 34000","wait 5370",TRACE,"shot @name_west"]
BANK=["goto 81 14 13000","goto 75 12 8100","goto 59 12 11900","goto 59 15.24 6750"]
SCOUT=check(59.15,18.15,4690)
GUARD=["goto 56 16 6500"]+check(56,19,15180)


def route(k):
    if k=="early":return WEST,check(56,19,3200),"",False,12.5,"P101","G1801,G1244=12",[]
    if k=="decline":return WEST,check(56,19,9380),"1",True,14.32,FULL,POST+","+HIRE,[]
    if k=="accept":return ("M457","decline"),check(56,19,7100)+check(56,19,3600)+GATE,"00",True,0.,"","",[]
    if k=="cord":return ("M458","accept"),FLAG,"",True,0.,"","",[]
    if k=="pause":return ("M458","cord"),SEEP+FIND,"2",True,0.,"","",[]
    if k=="leave":return ("M458","pause"),EXIT+BANK+["goto 56 16 6600"]+check(56,19,3610),"",True,0.,"","",[]
    if k=="resume":return ("M457","leave"),GATE+["goto 46 20.4 9400","goto 50 17 7200"]+SEEP+FIND,"01",True,0.,"","",[]
    if k=="bend":return ("M458","resume"),BEND,"",True,0.,"","",[]
    if k=="home":return ("M458","bend"),["goto 66 17 9300","goto 58 17 9600"]+EXIT+BANK+SCOUT,"",True,0.,"","",[]
    if k=="reward":return ("M457","home"),GUARD,"",True,0.,"","",[]
    if k=="repeat":return ("M457","reward"),check(56,19,3870)+["goto 59 15.24 6750"]+SCOUT,"",False,0.,"","",[]
    if k=="direct":return LOST,FIND+EXIT+BANK+SCOUT+GUARD,"0",True,15.38,"",POST+",G1691=1,G1693,G1244=12",[]
    if k=="shelter":return LOST,EXIT+BANK,"",True,1.2,"P101",POST+","+SHIFT,[]
    if k=="cut":return ("M457","shelter"),SCOUT+GUARD,"0",True,0.,"","",[]
    if k=="back":return ("M457","shelter"),SCOUT+GATE,"10",True,0.,"","",[]
    if k=="other":return WEST,check(56,19,16180),"0",True,21.74,"",POST+","+SHIFT,[]
    if k=="again":return WEST,check(56,19,5380),"1",False,14.2,"",POST+","+SHIFT,[]
    raise KeyError(k)


def engine(k):
    name="maps_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("maps_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("maps_"+seed)/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead="P100",lv="65",party=party,
                 hidden=True,laptop=k in ('cord','direct','cut','shelter'),quiet=True,fast=True,extra=args,secs=323)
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


def verify(k):
    path=OUT/("maps_"+k)
    b=(path/"log.txt").read_text(errors="replace")
    rows=[x for x in b.splitlines() if x.startswith("[MAPS] ")]
    assert rows and "BOT finished" in b
    print(k,rows[-1],flush=True)
    bad=re.findall(r"^.*(?:BOT jump|BOT STUCK|Exception in thread|BOT evalf .* threw|AN ERROR|NOT (?:set|reached)|missing scene actor).*$",b,re.M)
    assert not bad,bad[:3]
    expect={
        "early":[0],"decline":[0],"accept":[0,1],"cord":[1],"pause":[1,2],"leave":[2],
        "resume":[2,4],"bend":[4,5],"home":[5],"reward":[5],"repeat":[5],"direct":[1,3],
        "shelter":[4],"cut":[4,3],"back":[4],"other":[4,3],"again":[4]}
    if k not in expect:return
    assert "(auto):" not in b,k
    assert ''.join(re.findall(r"^\[RT\] CHOICE (\d+):",b,re.M))==route(k)[2],k
    if k=="repeat":
        assert len(re.findall(r"^\[RT\] MSG ",b,re.M))==2
    if k in ("back","again"):
        assert b.count(LINES["survey_reminder"][0][1])==1
    from itertools import groupby
    pattern=r"^\[MAPS\] (\w+) [\d.]+ [\d.]+ (-?\d+) STEP(\d+) C(\d) A(\d) D(\d) T(\d+) H(\d) hire(\d+)/(\d+) (\w+) Z(\d+)$"
    seen=re.findall(pattern,b,re.M)
    assert len(seen)==len(rows) and len(seen)>=2
    end=seen[-1]
    assert [int(n) for n,_ in groupby(r[2] for r in seen)]==expect[k],(k,seen)
    assert all(r[7]==("0" if k=="early" else "1")for r in seen)
    report=k in ("reward","repeat","direct","cut","other")
    assert int(end[5])==int(report)
    cash=5100 if k in ("reward","repeat") else 3100 if report else 100
    assert int(end[-1])==cash,(k,cash,end)
    assert {r[-1] for r in seen}==({"100",str(cash)} if k!="repeat" else {str(cash)})
    assert end[6]==("12" if k in ("early","direct") else "0" if report or k=="decline" else "17")
    assert end[4]==str(int(k!="early"))
    if k in CASES[1:11]:
        assert all(r[8:11]==("8","3","P100P101P102P104") for r in seen)
    if k in ("direct","other","again"):assert end[10]=="P100"
    if k in ("cut","shelter","back"):assert end[10]=="P100P101"
    assert end[3]==str(int(k not in ("early","decline","accept","direct")))
    assert end[0]==("M458" if k in ("accept","cord","pause","resume","bend","back")else "M457")
    if route(k)[3]:
        assert (path/"state.bin").stat().st_size>1024
        assert "[WICKET-SAVE] "+end[0] in b
    def mark(goal):
        assert ("[MAPS-GOAL] "+goal) in b,(k,goal)
    if k=="accept":mark("M458 26.140 8.690")
    if k in ("cord","pause","leave"):mark("M458 30.600 8.925")
    if k in ("resume","back","bend","shelter","again"):mark("M458 38.700 10.125")
    if k in ("bend","home"):mark("M458 0.500 10.000")
    if k in ("home","reward","cut"):mark("M457 28.000 9.500")
    if k=="early":
        assert end[1]=="3" and d.GREETING in b and "Shinomen gate guard:" not in b
        return
    if k=="leave":assert LINES["reminder_found"][0][1] in b
    def images(*tags):
        for tag in tags:assert (path/(path.name+"_"+tag+".png")).stat().st_size>512,(k,tag)
    if k=="cord":images("cord721")
    if k=="pause":images("seep1206")
    if k=="resume":images("join1210")
    if k=="bend":
        images("view1445","draw846","draw1340","trail")
        pens=re.findall(r"^\[MAPS-PEN\] (draw\d+) (.*)$",b,re.M)
        assert [tag for tag,_ in pens]==["draw846","draw1340"]
        for _,values in pens:
            x,y,z,X,Y,Z=map(float,values.split())
            # The right wrist stays clear of the page and inside the brush shaft.
            assert y>Y+.042 and .064**2 < (x-X)**2+(y-Y)**2+(z-Z)**2 < .2**2

    if k in ("direct","shelter","home"):
        assert len(re.findall(r"^\[MAPS-GATE\]",b,re.M))==3
        images("gate725","gate3154","gate5842")
    if k in ("direct","cut","other"):images("borrow1560","strike995")
    if k=="reward":images("hand1210","route980")
    if k=="repeat":assert LINES["post_reward"][0][1] in b and LINES["done"][0][1] in b
    if end[0]=="M458" and int(end[2])>=3:
        assert re.findall(r"^\[MAPS-Q\] (.+)$",b,re.M)[-1].endswith("0 0 1 1")
    if k in ("home","direct","cut","back","repeat"):
        assert any(r[1]=="80" for r in seen)
    assert not any("exception" in line.lower() for line in b.splitlines() if line.startswith("[MAPS"))


def rows(branch):
    for command in branch:
        yield command
        for block in command.get("cmdblocks", []):
            yield from rows(block)


class MapsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=PROJ/"data"
        world=json.loads((data/"map.json").read_bytes())
        cls.maps={m:world[m] for m in ("M445","M457","M458")}
        cls.vars=json.loads((data/"gvar.json").read_bytes())
        cls.wall,cls.road=(cls.maps[m]["event"] for m in ("M457","M458"))

    def test_rebuild_and_reservations(self):
        self.assertEqual(self.vars[d.STEP]["defval"],0)
        for name in [d.ASKED,d.CORD,d.PAID]:
            self.assertIs(self.vars[name]["defval"],False)
        partial=deepcopy(self.maps)
        for mid,ids in (("M457",[80,81]),("M458",[78,79,80])):
            table=partial[mid]["event"]
            for i in ids:
                self.assertEqual(table.pop(f"#{i}#")["memo"],d.TAG)
            if mid=="M457":table["#3#"]["reqs0"]=None
            registry=deepcopy(self.vars)
            for n in (d.STEP,d.ASKED,d.PAID,d.CORD): registry.pop(n)
            d.apply(partial,registry)
            self.assertEqual(partial,self.maps)
            self.assertEqual(registry,self.vars)
        d.apply(partial,registry)
        self.assertEqual(partial,self.maps)
        partial["M458"]["event"]["#80#"]={"memo":"different assignment"}
        self.assertRaises(ValueError,d.apply,partial,registry)

    def test_prior_roads(self):
        gate=self.maps["M445"]["event"]
        self.assertEqual(gate["#20#"]["reqs0"],[d.flag("G1207")])
        self.assertEqual(gate["#500#"]["reqs0"],[d.flag("G1801"),d.flag("G1207",False)])
        self.assertEqual(self.wall["#3#"]["msg"],d.GREETING)
        self.assertEqual(self.wall["#3#"]["reqs0"],[d.flag("G1207",False)])
        self.assertEqual(self.wall["#3#"]["pos"],self.wall["#81#"]["pos"])
        self.assertEqual(self.wall["#3#"]["mdlid"],self.wall["#81#"]["mdlid"])
        chant=json.dumps(self.road["#5#"])
        self.assertNotIn("cmd_compute",chant)
        self.assertIn("Never twice south",chant)
        for table in (self.wall,self.road):
            self.assertTrue(any(r.get("mdlid")=="EP393" and r.get("moveaction")=="rt_follow" for r in table.values()))
            for e in table.values():
                if e.get("memo")!=d.TAG:
                    self.assertIsNone(re.search("G169[1-4]",json.dumps(e)))
                    continue
                page,=e["page"]
                self.assertEqual(page["trigger"],2)
                self.assertIn(d.flag("G1207"),page["reqs"])
                self.assertEqual(page["reqs"],e["reqs0"])
                self.assertEqual(page["reqs"],page["cmdblock"][0]["reqs"])

    def test_fresh_padded_road(self):
        import gen_maps as gm
        for mid in ("M457","M458"):
            spec,ev=gm.make(mid)
            target=self.maps[mid]
            self.assertEqual([spec.w,spec.d],target["size"][::2])
            before=deepcopy(ev.ev)
            fresh=deepcopy(self.maps)
            fresh[mid]={"event":ev.ev}
            d.apply(fresh,{})
            self.assertEqual(set(target["event"]),set(ev.ev))
            for slot,row in ev.ev.items():
                if row.get("memo")==d.TAG:
                    self.assertEqual(row,target["event"][slot])
                elif mid=="M457" and slot=="#3#":
                    self.assertEqual(row["msg"],d.GREETING)
                    self.assertEqual(row["reqs0"],[d.flag("G1207",False)])
                else:
                    self.assertEqual(row,before[slot])

    def test_returning_expedition(self):
        def announcement(wall):
            intro, = [turn for turn in rows(wall["#81#"]["page"][0]["cmdblock"])
                      if turn.get("text") in (d.ORIGINAL, d.GREETING)]
            self.assertEqual(intro["name"], "")
            return intro

        original = deepcopy(self.maps)
        wall = original["M457"]["event"]
        wall["#3#"]["msg"] = announcement(wall)["text"] = d.ORIGINAL
        expected = deepcopy(original)
        wall = expected["M457"]["event"]
        wall["#3#"]["msg"] = announcement(wall)["text"] = d.GREETING
        for _ in range(2):
            d.apply(original, deepcopy(self.vars))
            self.assertEqual(original, expected)
        voice = PROJ / "resource/voice_en"
        index = json.loads((voice / "index.json").read_bytes())["lines"]
        events = json.loads((voice / "events.json").read_bytes()).get("M457", {})
        self.assertTrue({"3", "81"}.isdisjoint(events))
        for line in (d.ORIGINAL, d.GREETING):
            self.assertNotIn(key("", line), index)

    def test_dialogue(self):
        expected={(who,text,mood)for k,section in LINES.items()
                  for (who,text),mood in zip(section,MOODS[k])}
        actual=set()
        for table in (self.wall,self.road):
            for e in table.values():
                if e.get("memo")==d.TAG:
                    for turn in rows(e["page"][0]["cmdblock"]):
                        if turn["cmd"]=="cmd_showmsg" and turn["text"]!=d.GREETING:
                            actual.add((turn["name"],turn["text"],turn.get("emo")))
        self.assertEqual(actual,expected)
        self.assertEqual(len(actual),31)

    def test_journal_and_guide(self):
        forms=PROJ/"plugin/rokugan"
        journal=(forms/"RokuganJournal.sk").read_text(encoding="utf8")
        self.assertEqual(len(re.findall(r"\bid\s*=\s*17,",journal)),1)
        self.assertIn('open = ["G1207"], done = "G1694"',journal)
        self.assertIn('tid==17',(forms/"RokuganMarker.sk").read_text(encoding="utf8"))
        for m,n,next_map in ((self.wall,6,"M458"),(self.road,1,"M457")):
            self.assertIn(next_map,json.dumps(m[f"#{n}#"]))
        self.assertEqual(self.road["#78#"]["mdlid"],self.wall["#80#"]["mdlid"])
        self.assertNotEqual(self.road["#78#"]["mdlid"],"EP393")

    def test_saves_and_rewards(self):
        # Exercise the installed command stream. Simulate closing the game
        # between every visit. Arrival does not turn in the report by itself.
        import operator
        op={"==":operator.eq,"<":operator.lt,"<=":operator.le,">=":operator.ge,">":operator.gt}
        for pending,track in ((True,0),(False,12)):
            for path in ("direct","survey","change","reconsider"):
                v={"G1207":False,d.STEP:0,d.CORD:False,d.ASKED:False,d.PAID:False,
                   "G1244":track,"zeni":0}
                def run(block):
                    for c in block:
                        tag=c["cmd"]
                        if tag=="cmd_if":
                            match=all(op[f["op"]](v[f["lvar"]],f["rvar"])for f in c["reqs"])
                            run(c["cmdblocks"][int(not match)])
                        elif tag=="cmd_choices":run(c["cmdblocks"][opts.pop(0)])
                        elif tag=="cmd_compute":
                            self.assertIn(c["lvar"],v)
                            self.assertEqual(c["op"],"=")
                            v[c["lvar"]]=c["rvar"]
                        elif tag=="cmd_moneyop":
                            self.assertEqual(c["op"],0)
                            v["zeni"]+=c["amount"]
                        else:self.assertIn(tag,("cmd_showmsg","cmd_script","cmd_wait"))
                def visit(table,i,*answers):
                    nonlocal v
                    opts[:]=answers
                    run(table[f"#{i}#"]["page"][0]["cmdblock"])
                    self.assertEqual(opts,[])
                    v=json.loads(json.dumps(v))
                opts=[]
                visit(self.wall,81)
                self.assertFalse(v[d.ASKED])
                v["G1207"]=True
                if pending:visit(self.wall,81,1)
                visit(self.wall,81,0)
                self.assertEqual(v["G1244"],track or 17)
                if pending:
                    visit(self.road,80)
                    visit(self.road,78,2)
                    visit(self.wall,81)
                    self.assertEqual(v[d.STEP],d.PAUSE)
                visit(self.road,78,int(path!="direct"))
                if path=="change":visit(self.wall,80,0)
                if path=="reconsider":visit(self.wall,81,1)
                visit(self.road,79)
                self.assertFalse(v[d.PAID])
                for _ in range(3):
                    visit(self.wall,80)
                    visit(self.wall,81)
                    visit(self.road,78)
                    visit(self.road,79)
                self.assertEqual(v["zeni"],3000 if path in ("direct","change") else 5000)
                self.assertEqual(v["G1244"],track)
                self.assertTrue(v[d.PAID])



if __name__=="__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Specify --engine or --verify and all, or one or more cases")
    for k in CASES if sys.argv[2]=="all" else sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
