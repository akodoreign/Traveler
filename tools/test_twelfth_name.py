"""Native playback of both inscriptions. Run from the repo root in an isolated bench."""
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import twelfth_name as d
from postgame_payroll_lines import LINES, MOODS
import playbot
from test_garden_night import OUT, PROJ, SAVE

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=12"
POST="G1206,G1207,G1209,G1801,G1221"
FULL="P101,P102,P104"
HIRE="G293=8,G294=3"
DESK=("M220",59,19)
CASES="decline accept detour east lift hint pause waiting family copy paste write done solo early pending shrine wind abort".split()


def check(x,z,ms):
    return [f"face {x} {z}","wait 674",TRACE,"hold z 111",f"wait {ms}",TRACE]


def clerk(ms=13160):
    return check(52.84,14.96,ms)


def sister(ms=13210):
    return check(113.52,29.58,ms)


def boat(ms=8400):
    return check(98.48,34.12,ms)


AT=["goto 53 17.56 7300"]
OUTSIDE=["hold down 2020","untilmap M220 28220","wait 4890",TRACE,"goto 53 19.2 5900"]
DOOR=["goto 53 23.72 9300","hold up 1480","untilmap M907 28220","wait 4590",TRACE]
EAST=["goto 72 19 13800","goto 87 19 11000","hold right 1280","wait 395",TRACE,"goto 108.5 19 8100",
      "goto 108.5 23.6 6000","goto 109.05 27.35 6200","goto 109.6 31.8 7200"]
BOAT=["goto 109 32.25 6400","goto 98.65 32.2 9300"]
VISIT=["goto 109 32 9380","goto 111 31 6300","goto 111 29.42 5100"]
WEST=["goto 109.25 31.7 9900","goto 109 26.3 7510","goto 108.3 23.52 6700","goto 108.3 19 8100","goto 100 19 10410",
      "hold left 1365","wait 425",TRACE,"goto 73 19 12600","goto 53 17.45 15200"]


def route(k):
    def load(seed,cmds,answers="",save=True):
        return ("M907" if seed=="detour" else "M220",seed),cmds,answers,save,0.,"","",[]
    if k=="decline":return DESK,AT+clerk(),"1",True,11.9,FULL,POST+","+HIRE,[]
    if k=="accept":return load("decline",clerk(10240)+clerk(3870),"0")
    if k=="detour":return load("accept",DOOR)
    if k=="east":return load("detour",OUTSIDE+EAST+VISIT+sister(4150)+BOAT+boat(),"1")
    if k=="lift":return load("east",boat()+boat(5290),"0")
    if k=="hint":return load("lift",WEST+clerk(4180),save=False)
    if k=="pause":return load("lift",VISIT+sister(),"2")
    if k=="waiting":return load("pause",WEST+clerk(4180),save=False)
    if k=="family":return load("pause",sister()+sister(4160),"0")
    if k=="copy":return load("pause",sister()+sister(4160),"1")
    if k=="paste":return load("family",WEST+clerk())
    if k=="write":return load("copy",WEST+clerk())
    if k=="done":return load("paste",clerk(4920)+EAST+VISIT+sister(5150)+BOAT+boat(6140),save=False)
    if k=="solo":return DESK,AT+clerk()+clerk(4720),"",False,22.42,"",POST+",G1691=1,G1244=17,G1686=4,G1687",[]
    if k=="early":return DESK,AT+clerk(3200),"",False,19.6,"P103","G1801,G1221",[]
    if k=="pending":return DESK,AT+clerk(3200),"",False,9.8,"","G1207,G1801",[]
    if k=="abort":
        return DESK,AT+clerk(4240)+clerk()+clerk(4210),"",False,13.46,"P107",POST+",G1244=18,G1686=4,G1687",[]
    if k=="shrine":
        return ("M220",102,31),check(101.22,34.12,6840),"1",False,11.7,FULL,POST+","+HIRE+",G1686=1,G1687,G1244=18",[]
    if k=="wind":
        return ("M220",109,27),check(107,30,6640),"2",False,5.73,"P101",POST+",G385,G1686=2,G1687,G1244=18",[]
    raise KeyError(k)


def engine(k):
    name="ship_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("ship_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("ship_"+seed)/"state.bin").read_bytes()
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
                 hidden=True,laptop=k in ('early','east','family','write','solo'),quiet=True,fast=True,extra=args,secs=323)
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
    path=OUT/("ship_"+k)
    b=(path/"log.txt").read_text(errors="replace")
    lines=[x for x in b.splitlines() if x.startswith("[PAY] ")]
    assert lines and "BOT finished" in b
    print(k,lines[-1],flush=True)
    errors=re.findall(r"^.*(?:BOT jump|BOT STUCK|BOT detour|Exception in thread|BOT evalf .* threw|AN ERROR|NOT (?:set|reached)|missing scene actor).*$",b,re.M)
    assert not errors,errors[:4]
    assert "(auto):" not in b
    scenario=route(k)
    assert ''.join(re.findall(r"^\[RT\] CHOICE (\d+):",b,re.M))==scenario[2]
    states=re.findall(r"^\[PAY\] (\w+) [\d.]+ [\d.]+ (-?\d+) STEP(\d+) H(\d) F(\d) K(\d) D(\d) T(\d+) Q(\d) C(\d) O(\d) hire(\d+)/(\d+) (\w+) Z(\d+)$",b,re.M)
    assert len(states)==len(lines)>=2
    end=states[-1]
    if scenario[3]:
        assert (path/"state.bin").stat().st_size>1024
        assert "[WICKET-SAVE] "+end[0] in b
    if k in ("early","pending"):
        assert all(x[2:9]==tuple("0000000")for x in states)
        assert all(x[1] not in ("112","113","114") for x in states)
        assert end[9:11]==(("0","1") if k=="early" else ("1","0"))
        return
    assert all(x[9:11]==("1","1") for x in states)
    if k=="abort":
        assert "[PAY-RETRY] 0 0 0 0 100" in b
        assert all(x[2]=="4" and x[13]=="P100P107" for x in states)
        assert end[6:9]==("1","0","0") and end[-1]=="1600"
        assert b.count(LINES["home"][0][1])==1
        assert b.count(LINES["done"][0][1])==1
        return
    if k in ("shrine","wind"):
        prayer=k=="shrine"
        assert all(x[2:9]==(("1" if prayer else "2"),"1","0","0","0","18","1") for x in states)
        assert all(x[11:15]==states[0][11:15] for x in states)
        assert any(x[1]==("26" if prayer else "31") for x in states)
        assert ("Meditate." if prayer else "Corsairs and sea eels") in b
        assert "Lift the flap." not in b and "O-Tsuyu:" not in b
        assert len(re.findall(r"^\[RT\] MSG ",b,re.M))==(2 if prayer else 1)
        return
    steps={"decline":"0","accept":"01","detour":"1","east":"1","lift":"12","pause":"2","hint":"2","waiting":"2","family":"23","copy":"24","paste":"3","write":"4","done":"3","solo":"4"}
    from itertools import groupby
    assert ''.join(n for n,_ in groupby(x[2]for x in states))==steps[k]
    assert end[0]==("M907" if k=="detour" else "M220")
    paid=k in ("paste","write","done","solo")
    assert all(x[14]==("1600" if x[6]=="1" else "100") for x in states)
    assert all(x[8]==str(1-int(x[6]))for x in states)
    assert end[6]==str(int(paid))
    assert end[7]==("17" if k=="solo" else "0" if paid or k=="decline" else "18")
    assert end[3]=="1"
    assert end[4]==str(int(k not in ("decline","accept","detour","solo")))
    assert end[5]==str(int(k in ("pause","waiting","family","copy","paste","write","done")))
    assert all(x[11:14]==(("0","0","P100") if k=="solo" else ("8","3","P100P101P102P104")) for x in states)
    if k=="solo":assert "[PAY-GOAL] M458 26.140 8.690" in b
    if k in ("accept","detour","east","lift","pause","hint","waiting","family","copy"):
        goal={1:d.BOAT,2:d.FAMILY}.get(int(end[2]),d.DESK)
        assert "[PAY-GOAL] M220 %.3f %.3f"%goal in b
    if k=="east":assert states[0][0]=="M907"
    if k=="detour":assert states[0][0]=="M220"
    if k=="done":assert all(x[6]=="1" for x in states)
    phases={
       "decline":"ask offer decline","accept":"offer_repeat accept search","detour":"",
       "east":"before inspect pause_boat","lift":"inspect_repeat lift match","hint":"name_hint",
       "pause":"name pause_name","waiting":"name_waiting","family":"name_repeat sister sister_repeat",
       "copy":"name_repeat scribe scribe_repeat","paste":"home_sister home","write":"home_scribe home",
       "done":"done thanks match","solo":"home_scribe home done"}
    expected=[(who or "",text) for section in phases[k].split() for who,text in LINES[section]]
    messages=re.findall(r"^\[RT\] MSG (.*?): (.*)$",b,re.M)
    assert messages==expected,(k,messages,expected)
    shots={"decline":"fetch1060 ledger910","accept":"tracing1210 take865","east":"turn1220 lower740",
           "lift":"lift1010","pause":"show958 compare868","family":"sign901 sign1504 give805",
           "copy":"unmarked834","paste":"return948 paste1151 read1030","write":"write897 read1030"}
    for tag in shots.get(k,"").split():
        assert (path/(path.name+"_"+tag+".png")).stat().st_size>512,(k,tag)
    if k in ("family","write","solo"):
        pen=re.findall(r"^\[PAY-PEN\] (?:sign901|write897) (.*)$",b,re.M)
        assert len(pen)==1,pen
        x,y,z,X,Y,Z=map(float,pen[0].replace("|"," ").split())
        assert .05 < y-Y < .195 and (x-X)**2+(y-Y)**2+(z-Z)**2 < .235**2

def rows(branch):
    for c in branch:
        yield c
        for block in c.get("cmdblocks", []):
            yield from rows(block)


class NameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=PROJ/"data"
        world=json.loads((data/"map.json").read_bytes())
        cls.maps={m:world[m] for m in ("M220","M491","M464")}
        cls.vars=json.loads((data/"gvar.json").read_bytes())
        cls.port=cls.maps["M220"]["event"]

    def test_rebuild_and_reservations(self):
        from copy import deepcopy
        partial=deepcopy(self.maps)
        v=deepcopy(self.vars)
        self.assertEqual(v.pop(d.STEP)["defval"],0)
        for name in (d.HEARD,d.FOLDED,d.ASKED,d.PAID):
            self.assertIs(v.pop(name)["defval"],False)
        for i in [112,113,114]:
            self.assertEqual(partial["M220"]["event"].pop(f"#{i}#")["memo"],d.TAG)
        for _ in range(2):
            d.apply(partial,v)
            self.assertEqual(partial,self.maps)
            self.assertEqual(v,self.vars)
        partial["M220"]["event"]["#114#"]={"memo":"occupied"}
        self.assertRaises(ValueError,d.apply,partial,v)
        self.assertRaises(ValueError,d.apply,partial,{d.HEARD:{"name":"occupied"}})

    def test_fresh_port(self):
        from copy import deepcopy
        import gen_maps as gm
        _,port=gm.make("M220")
        before=deepcopy(port.ev)
        d.apply({"M220":{"event":port.ev}}, {})
        self.assertEqual({k:r for k,r in port.ev.items() if r.get("memo")!=d.TAG},before)
        for i in (112,113,114):
            self.assertEqual(port.ev[f"#{i}#"],self.port[f"#{i}#"])

    def test_sea_and_old_events(self):
        self.assertIn("M220",json.dumps(self.maps["M491"]["event"]["#1#"]))
        for n in (2,3):
            self.assertIn("G1221",json.dumps(self.maps["M464"]["event"][f"#{n}#"]))
        self.assertIn("Suitengu's shrine.",json.dumps(self.port["#26#"]))
        self.assertEqual(self.port["#31#"]["mdlid"],"EP543")
        self.assertIn("M907",json.dumps(self.port["#105#"]))
        self.assertNotEqual(self.port["#6#"]["mdlid"],d.SISTER_EP)
        for e in self.port.values():
            if e.get("memo")!=d.TAG:
                self.assertNotRegex(json.dumps(e),"G168[6-9]|G1690")
                continue
            p,=e["page"]
            self.assertEqual(p["trigger"],1 if e["mdlid"]=="CE000" else 2)
            self.assertEqual(e["reqs0"],p["reqs"])
            self.assertEqual(p["cmdblock"][0]["reqs"],p["reqs"])
            self.assertIn(d.flag("G1207"),p["reqs"])
            self.assertIn(d.flag("G1221"),p["reqs"])
        self.assertIn(d.flag(d.STEP,1,">="),self.port["#113#"]["reqs0"])

    def test_dialogue_and_art(self):
        expected={(who or "",text,mood) for k,section in LINES.items()
                   for (who,text),mood in zip(section,MOODS[k])}
        actual=set()
        for e in self.port.values():
            if e.get("memo")==d.TAG:
                for c in rows(e["page"][0]["cmdblock"]):
                    if c["cmd"]=="cmd_showmsg":
                        actual.add((c.get("name")or "",c["text"],c.get("emo")))
        self.assertEqual(actual,expected)
        self.assertEqual(len(actual),37)
        # Read the active pack first, with the same loose-file fallback as the game.
        from human_fit import read
        kit="resource/native_environment/"
        for k in "counter step tools deskbook hull slip flap pasted part0 part1 part2".split():
            for ext in [".mdl",".pm"]:
                self.assertTrue(read(kit+"pay_"+k+ext), k+ext)
        for k in ("pay_sign.mot","fallen_brush.mdl","dojo_offer.mot"):
            self.assertTrue(read(kit+k), k)

    def test_journal(self):
        forms=PROJ/"plugin/rokugan"
        journal=(forms/"RokuganJournal.sk").read_text(encoding="utf8")
        self.assertEqual(len(re.findall(r"\bid\s*=\s*18,",journal)),1)
        self.assertIn('open = ["G1207","G1221"], done = "G1690"',journal)
        self.assertIn("tid==18",(forms/"RokuganMarker.sk").read_text(encoding="utf8"))
        script=(forms/"RokuganTwelfthName.sk").read_text(encoding="utf8")
        for x,z in [d.DESK,d.FAMILY,d.BOAT]:
            self.assertIn(f'["M220",{x},{z}]',script)

    def test_choices_and_return(self):
        import operator
        from itertools import product
        compare={"==":operator.eq,"<":operator.lt,">=":operator.ge}
        for first,track,wait,hand in product(("G1207","G1221"),(0,12,17),(0,1),(0,1)):
            v={"G1207":False,"G1221":False,d.STEP:0,d.HEARD:False,d.FOLDED:False,
               d.ASKED:False,d.PAID:False,"G1244":track,"zeni":0}
            def run(block):
                for c in block:
                    tag=c["cmd"]
                    if tag=="cmd_if":
                        ok=all(compare[f["op"]](v[f["lvar"]],f["rvar"])for f in c["reqs"])
                        run(c["cmdblocks"][int(not ok)])
                    elif tag=="cmd_choices":run(c["cmdblocks"][opts.pop(0)])
                    elif tag=="cmd_compute":
                        self.assertIn(c["lvar"],v)
                        v[c["lvar"]]=c["rvar"]
                    elif tag=="cmd_moneyop":
                        self.assertEqual(c["op"],0)
                        v["zeni"]+=c["amount"]
                    else:self.assertIn(tag,("cmd_showmsg","cmd_script","cmd_wait"))
            def visit(i,*answers):
                nonlocal v
                opts[:]=answers
                run(self.port[f"#{i}#"]["page"][0]["cmdblock"])
                self.assertEqual(opts,[])
                v=json.loads(json.dumps(v))
            opts=[]
            v[first]=True
            for i in (112,113,114):visit(i)
            self.assertFalse(v[d.HEARD])
            v["G1207"]=v["G1221"]=True
            visit(114)
            visit(113)
            if wait:visit(112,1)
            self.assertEqual(v[d.STEP],0)
            visit(112,0)
            self.assertEqual(v["G1244"],track or 18)
            if wait:visit(113,1)
            self.assertEqual(v[d.STEP],1)
            visit(113,0)
            if wait:
                visit(114,2)
                visit(112)
            self.assertEqual(v[d.STEP],2)
            visit(114,hand)
            self.assertEqual(v[d.STEP],3+hand)
            self.assertEqual(v["zeni"],0)
            for _ in range(3):
                for i in (114,113,112):visit(i)
                self.assertTrue(v[d.PAID])
                self.assertEqual(v["G1244"],track)
                self.assertEqual(v["zeni"],1500)


if __name__=="__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Specify --engine or --verify and all, or one or more cases")
    for k in CASES if sys.argv[2]=="all" else sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
