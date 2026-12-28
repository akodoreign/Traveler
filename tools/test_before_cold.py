"""Before They Go Cold. Run the listed routes in order in a private game bench."""
from copy import deepcopy
from itertools import groupby
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import before_cold as d
from postgame_lion_lines import LINES
import playbot
from test_garden_night import OUT, PROJ, SAVE

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=12"
POST="G1206,G1207,G1209,G1801,G1094,G1097,G1098,G1110,G1113,G1115,G1116"
FULL="P104,P107,P141"
HIRED="G293=67,G294=3"
TRAY=("M430",52.3,17.6)
PAN=("M430",69.4,18.29)
CASES=("no_end no_descent decline knot leave return pause fire bank share unwrap "
       "reward thanks carry home breeze quiet knew away open both together solo climber alone "
       "abort storage sunrise").split()


def check(point,ms):
    x,z=point
    return [f"face {x*2} {z*2}","wait 674",TRACE,"hold z 111",f"wait {ms}",TRACE]


def tray(ms=11380):
    return check(d.TABLE,ms)


def pan(ms=11520):
    return check(d.GRILL,ms)


def eat(i):
    return check(d.SITES[i],13850)


def gift(i):
    return check(d.ELDER[i],7650)


TO_PAN=["goto 58 18.8 7200","goto 65.36 18.94 7640","goto 69.4 18.54 6250"]
TO_DOOR=["goto 67.15 19.41 6800","goto 67.2 23.4 5500","hold up 1530","untilmap M975 26700","wait 4750",TRACE]
BACK=["hold down 1910","untilmap M430 29950","wait 6040",TRACE,"goto 67.35 19.5 7500","goto 69.4 18.49 6300"]
TO_FIRE=["goto 65.42 18.83 5900","goto 62.55 17.88 5700"]
TO_MOUNDS=TO_FIRE+["goto 52 18.8 8820","goto 39.1 19.15 11240"]


def route(k):
    def load(seed,commands,answers="",save=True):
        return ("M975" if seed=="leave" else "M430",seed),commands,answers,save,0.,"","",[]
    if k=="no_end":return TRAY,tray(2070),"",False,7.5,"","G1801,G1116",[]
    if k=="no_descent":return TRAY,tray(2070),"",False,9.3,"","G1801,G1207",[]
    if k=="decline":
        return ("M430",46.6,19.24),["goto 52.31 17.91 6000"]+tray(7450),"1",True,13.64,FULL,POST+",G1112,G1114,"+HIRED,[]
    if k=="knot":return load("decline",tray(),"0")
    if k=="leave":return load("knot",TO_PAN+TO_DOOR)
    if k=="return":return load("leave",BACK)
    if k=="pause":return load("return",pan(),"2")
    if k=="fire":return load("pause",pan(7980),"0")
    if k=="bank":return load("pause",pan(7980),"1")
    if k=="share":return load("fire",TO_FIRE+eat(0))
    if k=="unwrap":return load("bank",TO_MOUNDS+eat(1))
    if k=="reward":return load("share",["goto 61.1 18.68 6100"]+gift(0))
    if k=="thanks":return load("unwrap",["goto 37.7 19.03 6100"]+gift(1))
    if k=="carry":return load("reward",["goto 62.7 17.93 6200"]+check(d.SITES[0],3700)*2,save=False)
    if k=="home":return load("thanks",["goto 36.16 18.11 6200"]+check(d.SNOW_TRAY,3700)*2,save=False)
    if k=="breeze":
        return TRAY,tray()+TO_PAN+pan(),"01",True,23.92,"",POST+",G1691=1,G1244=17",[]
    if k=="quiet":return load("breeze",TO_MOUNDS+eat(1)+["goto 37.73 19.03 5300"]+gift(1))
    actors={"knew":("P107",",G1112"),"away":("",",G1112"),
            "together":("P107,P141",",G1114"),"solo":("",",G1114"),
            "climber":("P104",""),"alone":("",""),
            "open":("P107",""),"both":("",",G1112,G1114")}
    if k in actors:
        party,knowledge=actors[k]
        start,path=(("M430",46.6,19.24),["goto 52.31 17.91 6000"]) if party else (TRAY,[])
        return start,path+tray(),"0",False,8.56,party,POST+knowledge,[]
    if k=="abort":
        return ("M430",57.8,18.7),["goto 62.55 18.19 6200"]+check(d.SITES[0],3650)+eat(0),"",False,11.55,FULL,POST+",G1681=2,G1244=19,"+HIRED,[]
    if k=="storage":
        return ("M430",61,18.6),gift(0),"",True,16.54,"P141",POST+",G1681=3,G1244=19",["item I439x99"]
    if k=="sunrise":return load("storage",["goto 62.7 17.84 6600"]+check(d.SITES[0],3400),save=False)
    raise KeyError(k)


def engine(k):
    name="rice_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("rice_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("rice_"+seed)/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead="P141" if k in ("climber","alone") else "P100",lv="65",party=party,
                 hidden=True,laptop=k in ('early','pause','bank','thanks','solo','home'),quiet=True,fast=True,extra=args,secs=323)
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
    path=OUT/("rice_"+k)
    b=(path/"log.txt").read_text(errors="replace")
    lines=[x for x in b.splitlines() if x.startswith("[RICE] ")]
    assert lines and "BOT finished" in b
    print(k,lines[-1],flush=True)
    errors=re.findall(r"^.*(?:BOT jump|BOT STUCK|BOT detour|Exception in thread|BOT evalf .* threw|AN ERROR|NOT (?:set|reached)|missing scene actor).*$",b,re.M)
    assert not errors,errors[:4]
    assert "(auto):" not in b
    scenario=route(k)
    assert ''.join(re.findall(r"^\[RT\] CHOICE (\d+):",b,re.M))==scenario[2]
    states=re.findall(r"^\[RICE\] (\w+) [\d.]+ [\d.]+ (-?\d+) STEP(\d+) H(\d) B(\d) M(\d) D(\d) T(\d+) Q(\d) C(\d) O(\d) R(\d) E(\d) hire(\d+)/(\d+) (\w+) I(\d+)/(\d+)$",b,re.M)
    assert len(states)==len(lines)>=2
    start,end=states[0],states[-1]
    if scenario[3]:
        assert (path/"state.bin").stat().st_size>1024
        assert "[WICKET-SAVE] "+end[0] in b
    if len(scenario[0])==2:
        seed=OUT/("rice_"+scenario[0][1])
        prior=(seed/"log.txt").read_text(errors="replace")
        state=[x.split(" STEP")[-1] for x in prior.splitlines() if x.startswith("[RICE] ")][-1]
        assert lines[0].endswith(" STEP"+state)
    if k in ("no_end","no_descent"):
        assert all(x[2:9]==tuple("0000000") for x in states)
        assert all(x[1]!="148" for x in states)
        assert end[9:11]==(("0","1") if k=="no_end" else ("1","0"))
        assert "[RICE-CAM]" not in b and "[RT] MSG " not in b
        return
    assert all(x[9:11]==("1","1") and x[11:16]==start[11:16] for x in states)
    assert all(x[8]==str(1-int(x[6])) for x in states)
    assert end[0]==("M975" if k=="leave" else "M430")
    if k=="return":assert start[0]=="M975"
    if k=="abort":assert "[RICE-RETRY] 0 0 0 0 2" in b
    if k in ("decline","knot","leave","return","pause","fire","bank","share","unwrap","reward","thanks","carry","home"):
        assert end[11:16]==("1","1","67","3","P100P104P107P141")
    if k in ("alone","climber"):assert end[15]==("P141" if k=="alone" else "P141P104")
    if k in ("storage","sunrise"):
        assert end[16:]==("99","2") and end[15]=="P100P141"
    if k=="storage":assert start[16:]==("99","0")
    actual="".join(n for n,_ in groupby(x[2] for x in states))
    steps={"decline":"0","leave":"1","return":"1","pause":"1","fire":"12","bank":"12",
           "share":"23","unwrap":"23","reward":"30","thanks":"30","carry":"0","home":"0",
           "breeze":"012","quiet":"230","abort":"23","storage":"30","sunrise":"0"}
    assert actual==steps.get(k,"01"),(k,actual)
    done=k in ("reward","thanks","carry","home","quiet","storage","sunrise")
    assert end[6]==str(int(done))
    if k not in ("storage","sunrise"):
        assert all(x[16:]==(("2","0") if int(x[6]) else ("0","0")) for x in states)
    mount=k in ("bank","unwrap","thanks","home","breeze","quiet")
    assert end[5]==str(int(mount))
    assert end[4]==str(int(k in ("pause","fire","bank","share","unwrap","reward","thanks","carry","home")))
    assert end[7]==("17" if k in ("breeze","quiet") else "0" if done or k=="decline" else "19")
    if end[7]=="19" and k!="leave":
        goal={"1":d.GRILL,"2":d.SITES[mount],"3":d.ELDER[mount]}[end[2]]
        assert "[RICE-GOAL] M430 %.3f %.3f"%goal in b
    if k in ("breeze","quiet"):assert "[RICE-GOAL] M458 " in b
    phases={
        "decline":"offer decline","knot":"offer_repeat knot_told accept",
        "leave":"","return":"","pause":"warm pause","fire":"warm_repeat fire","bank":"warm_repeat mounds",
        "share":"arrive_fire share_fire","unwrap":"arrive_mounds share_mounds",
        "reward":"living reward","thanks":"living reward","carry":"fire_done fire_done",
        "home":"mounds_done mounds_done","breeze":"offer knot_away accept warm mounds",
        "quiet":"arrive_mounds share_mounds offering reward","abort":"arrive_fire share_fire",
        "storage":"offering reward","sunrise":"fire_done"}
    branch="away" if "P107" not in start[15] else "told" if int(start[11]) else "quiet"
    expected=[(who,text) for key in phases.get(k,"offer knot_"+branch+" accept").split() for who,text in LINES[key]]
    messages=re.findall(r"^\[RT\] MSG (.*?): (.*)$",b,re.M)
    assert messages==expected,(k,messages,expected)
    sites=re.findall(r"^\[RICE-SITE\] 1 0 (.*)$",b,re.M)
    assert len(sites)==sum(x[0]=="M430" for x in states)
    for x,cast in zip((x for x in states if x[0]=="M430"),sites):
        active={int(n) for n in re.findall(r"(\d+):",cast)}
        assert len(active.intersection([18,152,153]))<=1
        assert len(active.intersection([20,154,155]))<=1
        if "P141" in x[15]:assert 156 not in active
        if int(x[2])>=2:
            assert {152+int(x[5]),154+int(x[5])}<=active
        if int(x[6]):assert not active.intersection(range(152,157))
    shots={"decline":"tray641","knot":"knot712 twice690 take695",
           "pause":"bring861 toast1451 choose606 cool755","fire":"reheat1000 fetch1258","bank":"pack1160",
           "share":"place1510 split1580 pass801 eat879","unwrap":"place1510 split1580 pass801 eat879",
           "reward":"after670 gift785","thanks":"after670 gift785"}
    for tag in shots.get(k,"").split():
        assert (path/(path.name+"_"+tag+".png")).stat().st_size>512,(k,tag)
    for tag,q,c,e in re.findall(r"^\[RICE-CAM\] (\w+) (\d) (\d) (\d)$",b,re.M):
        if tag.startswith(("tray","knot","twice","take","bring","toast","choose","cool","reheat","pack","fetch")):
            assert q=="1"
        else:
            assert (c,e)==("1","1")




def rows(commands):
    for op in commands:
        yield op
        for block in op.get("cmdblocks",[]):
            yield from rows(block)


class SupperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v=json.loads((PROJ/"data/gvar.json").read_bytes())
        cls.room=json.loads((PROJ/"data/map.json").read_bytes())["M430"]
        cls.e=cls.room["event"]

    def test_rebuild_and_collisions(self):
        m={"M430":deepcopy(self.room)}
        g=deepcopy(self.v)
        for n in range(148,157):
            self.assertEqual(m["M430"]["event"].pop(f"#{n}#")["memo"],d.TAG)
        self.assertEqual(g.pop(d.STEP)["defval"],0)
        for k in (d.HEARD,d.BROWN,d.MOUNDS,d.DONE):
            self.assertIs(g.pop(k)["defval"],False)
        for _ in range(2):
            d.apply(m,g)
            self.assertEqual(g,self.v)
            self.assertEqual(m["M430"],self.room)
        m["M430"]["event"]["#152#"]={"memo":"another event"}
        self.assertRaises(ValueError,d.apply,m,g)
        self.assertRaises(ValueError,d.apply,m,{d.STEP:{"name":"occupied"}})

    def test_fresh_village(self):
        import gen_maps as gm
        _,room=gm.make("M430")
        before=deepcopy(room.ev)
        d.apply({"M430":{"event":room.ev}}, {})
        for key,event in before.items():
            if key=="#7#":
                changed=deepcopy(room.ev[key])
                self.assertEqual(changed.pop("mdl"),{"r":[0,2.5,0,.02,.02,.02]})
                self.assertEqual(changed,event)
            elif key not in ("#18#","#20#"):
                self.assertEqual(event,room.ev[key])
        for n in range(148,157):
            key=f"#{n}#"
            self.assertEqual(self.e[key],room.ev[key])

    def test_entities_and_lines(self):
        from postgame_lion_lines import MOODS
        for a,b in [(18,152),(18,153),(20,154),(20,155),(13,156)]:
            self.assertEqual(self.e[f"#{a}#"]["mdlid"],self.e[f"#{b}#"]["mdlid"])
        self.assertEqual(self.e["#100#"]["dest"]["mapid"],"M975")
        self.assertEqual(self.e["#6#"]["msg"],"A thin fire. Bark smoke.")
        actual=set()
        for n in range(148,157):
            ev=self.e[f"#{n}#"]
            for page in ev["page"]:
                self.assertIn(d.flag("G1207"),page["reqs"])
                self.assertIn(d.flag("G1116"),page["reqs"])
                self.assertTrue(all(c in page["reqs"] for c in ev["reqs0"]))
                for op in rows(page["cmdblock"]):
                    if op["cmd"]=="cmd_showmsg":
                        actual.add((op["name"],op["text"],op.get("emo")))
                    if op["cmd"]=="cmd_compute":
                        self.assertIn(op["lvar"],[d.STEP,d.HEARD,d.BROWN,d.MOUNDS,d.DONE,"G1244"])
        expected={(s,t,m) for p,b in LINES.items() for (s,t),m in zip(b,MOODS[p])}
        self.assertEqual(actual,expected)

    def test_crossroads(self):
        from itertools import product
        from operator import eq,lt,ge
        cmp={"==":eq,"<":lt,">=":ge}
        def active(i):
            ev=self.e[f"#{i}#"]
            if not met(ev.get("reqs0")):return None
            if "page" not in ev:return ev
            return next((p for p in reversed(ev["page"]) if met(p.get("reqs"))),None)
        def met(req):
            return all(cmp[c["op"]](v[c["lvar"]],c["rvar"]) for c in req or [])
        def advance(block):
            for op in block:
                c=op["cmd"]
                if c=="cmd_if":
                    branch=int(not met(op["reqs"]))
                    if branch<len(op["cmdblocks"]):advance(op["cmdblocks"][branch])
                elif c=="cmd_compute":v[op["lvar"]]=op["rvar"]
                elif c=="cmd_choices":advance(op["cmdblocks"][v["pick"]])
                elif c=="cmd_itemop":
                    self.assertEqual((op["itemid"],op["op"]),("I439",0))
                    v["cakes"]+=op["num"]
                elif c=="cmd_showmsg":spoken.append(op["text"])
        def check(i,pick=0):
            self.assertEqual(bool(active(18)),v[d.STEP]<2)
            self.assertEqual(bool(active(20)),v[d.STEP]==0)
            self.assertEqual(bool(active(156)),not v["G1361"] and not v[d.DONE] and v[d.STEP]<2)
            keys=[j for j in range(148,157) if active(j) and active(j)["trigger"]]
            self.assertEqual(keys,[i])
            v["pick"]=pick
            advance(active(i)["cmdblock"])
        for clear,story in [(0,0),(0,1),(1,0)]:
            v=dict(G1207=clear,G1116=story)
            self.assertFalse(any(active(j) for j in range(148,157)))
        for sayo,oath,known,where,member,busy in product(range(2),repeat=6):
            spoken=[]
            v=dict(G1207=True,G1116=True,G1327=sayo,G1361=member,G1112=oath,G1114=known,
                   G1097=True,G1244=18*busy,G1681=0,G1682=False,G1683=False,G1684=False,
                   G1685=False,cakes=0,W=False)
            check(148,1)
            self.assertFalse(v[d.STEP])
            check(148)
            knot="away" if not sayo else "told" if oath else "quiet"
            self.assertIn(LINES["knot_"+knot][0][1],spoken)
            self.assertEqual(v["G1244"],18 if busy else 19)
            check(149,2)
            v["G1361"]=not member
            check(149,where)
            check(150+where)
            self.assertEqual(v["cakes"],0)
            check(152+where)
            self.assertIn(LINES["living" if known else "offering"][0][1],spoken)
            for _ in range(2):check(150+where)
            self.assertTrue(v[d.DONE])
            self.assertEqual(v["cakes"],2)
            self.assertEqual(v["G1244"],18*busy)

if __name__=="__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Specify --engine or --verify and all, or one or more cases")
    for k in CASES if sys.argv[2]=="all" else sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
