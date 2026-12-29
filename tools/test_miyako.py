"""The six doors and the open window on the Crane road."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE="G060=12,G300,G301,G321,G346,G347,G348,G371,G377,G378,G351,G1649,G1660,G1227=25"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))

RIDGE="G352,G379,G353=1,G380,G354,G355,G356=1,G357,G381,G358,G1227=26"


def route(k):
    def fresh(steps,flags=RIDGE,party="P100",mid="M218",x=19,z=12):
        return (mid,x,z),steps,"",True,5.12,party,flags,[]
    def load(seed,steps,mid="M218"):
        return (mid,"doors_"+seed),steps,"",True,None,"","",[]
    def door(x):
        return [f"goto {x} 16.61 5200",f"face {x} 18.7","wait 740",TRACE,
                "hold z 90","wait 5400",TRACE]
    left=door(14.8)
    right=door(23.2)
    yes=["goto 19 16.62 5570","face 19 18.7","wait 725",TRACE,
         "hold z 86","untilmap M212 37000","wait 3904",TRACE]
    first=["wait 1308",TRACE,"shot @name_first"]
    if k=="wall":return fresh([*first,*right,*left])
    if k=="home":return fresh([*first,*left,*right],"G051,"+RIDGE)
    if k=="solo":return fresh([*first,*left],RIDGE+",G1660=0,G353=2","P123")
    if k=="win":
        return fresh(["hold right 847","until G358 140000","untilmap M218 57000","wait 9270",TRACE],
                     RIDGE.replace(",G381,G358",""),"P100,P102,P103","M215",51,20)
    if k=="follow":return load("win",[*right,*left,*yes])
    if k=="pair":return load("wall",yes)
    if k=="blade":return load("solo",yes)
    if k=="inherit":return load("old",yes)
    if k=="later":return load("home",yes)
    if k=="again":
        return load("pair",["warp M217 14 18","untilmap M217 25000","wait 2440","face 14 20",
            "wait 745",TRACE,"hold z 78","wait 2680",TRACE],"M212")
    if k=="out":
        return load("home",["goto 19 16.28 4300","goto 19 12 5300",TRACE,
            "goto 7.35 12.4 5700","goto 7 10 4200",
            "untilmap M211 7300","wait 3680",TRACE])
    if k=="back":
        return load("out",["goto 61 30 4790","wait 944",TRACE,"hold up 665","untilmap M217 16000","wait 3590",TRACE,
            "goto 7.35 12.4 4300","goto 19 12 5400","goto 19 16.84 5400","goto 14 17.90 6000","face 14 20","wait 580",TRACE,"hold z 79",
            "untilmap M218 31000","wait 5440",TRACE,*yes],"M211")
    enter=["face 14 20","wait 897",TRACE,"hold z 82","wait 8221",TRACE]
    if k in ("broken","prior","absent","closed"):
        flags={"broken":"G358","prior":"G358,G383","absent":"G358,G383","closed":RIDGE+",G383,G361"}[k]
        return fresh(enter,flags,"P100","M217",14,18)
    if k=="guest":return fresh([*first,*right,*left],RIDGE,"P100,P123,P101")
    if k=="old":return fresh([*first,*right,*left],"G358,G383","P100")
    if k=="swap":return fresh([*first,*right,*left],RIDGE+",G1639=2","P123")
    if k=="mixed":return fresh([*first,*left],RIDGE+",G1639=1","P100")
    if k=="left":return fresh(left)
    if k=="right":return load("left",right)
    if k=="competing":return fresh([*first,*right,*left],RIDGE+",G1244=8")
    if k=="notyet":return fresh(first,"G358")
    raise ValueError(k)


def engine(k):
    name="doors_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("doors_"+uuid.uuid4().hex+".bin")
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
                 vars_=v,choice=",".join(answers),lead="P104" if k in ("absent","guest") else "P101" if k=="old" else "P101",lv="82",party=party,
                 hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=401)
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


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        allmaps=json.loads((PROJ/"data/map.json").read_bytes())
        cls.ch=allmaps['M218']['event']
        cls.room=allmaps['M217']['event']
        cls.vars=json.loads((PROJ/"data/gvar.json").read_bytes())

    def test_gate(self):
        import itertools
        def ok(event,flags):
            return any(all({"==":a["rvar"]==flags.get(a["lvar"],0),
                            ">=":flags.get(a["lvar"],0)>=a["rvar"]}[a["op"]] for a in p["reqs"])
                       for p in event["page"])
        for b in itertools.product((0,1),repeat=9):
            f=dict(zip("G358 G357 G381 G383 G361 G362 G385 G434 G1207".split(),b))
            ready=b[0] and (b[3] or b[1] and b[2]) and not any(b[4:])
            self.assertEqual(ok(self.room["#84#"],f),ready)
            self.assertEqual(ok(self.ch["#3#"],f),ready)

    def test_six(self):
        for s in range(7):
            allowed=[]
            for i in range(81,84):
                a=self.ch[f"#{i}#"]["page"][0]
                if all({"==":s==v,">":s>v,">=":s>=v,"<":s<v,"<=":s<=v,"!=":s!=v}[req["op"]]
                       for req in a["reqs"] if req["lvar"]=="G1639" for v in [req["rvar"]]):
                    allowed.append(i)
            self.assertEqual(allowed,[[],[81],[81,82],[82],[81],[83],[83]][s])
        c=self.ch["#83#"]["page"][0]["cmdblock"]
        texts=[a["text"] for a in c if a.get("text")]
        self.assertIn("...Not two women. One.",texts)
        import six_lights as v
        self.assertLess(c.index(v.beat("end")[0]),c.index(v.setv("G383")))
        self.assertLess(c.index(v.setv("G361")),c.index(v.setv("G1639",0)))
        self.assertEqual(c[-1]["dest"]["mapid"],"M210")
        branches=next(b["cmdblocks"] for b in c if b.get("reqs")==[v.state(6)])
        self.assertEqual([b.get("name") for b in branches[0] if b.get("text")=="No."],
                         ["Hiruma Natsuko","Kakita Rensei"])
        self.assertEqual([b.get("name") for b in branches[1] if b.get("text")=="No."],["Kakita Rensei"])

    def test_regeneration(self):
        import gen_maps, six_lights as v
        from copy import deepcopy
        self.assertEqual(self.vars["G1639"],v.DESC)
        old=deepcopy(self.room)
        old.pop("#84#")
        for raw in (False,True):
            rooms=deepcopy(old if raw else self.room)
            ch=deepcopy(gen_maps.miyako_chamber()[1].ev if raw else self.ch)
            ms={"M217":{"event":rooms},"M218":{"event":ch}}
            v.stage(ms,{})
            prior=deepcopy(ms)
            v.stage(ms,{})
            self.assertEqual(ms,prior)
            self.assertEqual(rooms["#84#"],self.room["#84#"])
            for i in (3,4,81,82,83):
                self.assertEqual(ch[f"#{i}#"]["page"],self.ch[f"#{i}#"]["page"])
            ch["#81#"]["pos"][0]+=1
            with self.assertRaises(ValueError):v.stage(ms,{})
        with self.assertRaises(ValueError):v.stage({},{"G1639":{"name":"in use"}})


def verify(k):
    s=(OUT/("doors_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[DOOR\] (.+)$",s,re.M)
    shots=re.findall(r"^\[DOOR-CAM\] (\w+) ",s,re.M)
    print(k,*rows,shots,sep="\n",flush=True)
    assert rows and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" E0 " in a for a in re.findall(r"^\[CAMP\] check (.+)$",s,re.M))
    finish=k in ("pair","blade","later","back","follow","inherit")
    if k=="inherit":assert " V6 S1 P0 " in rows[0]
    left=k in ("wall","home","old","winleft","solo","guest","follow","swap","mixed","left","competing")
    right=k in ("wall","home","old","guest","follow","swap","right","competing")
    assert s.count("his little cousins, asleep")==int(left)
    assert s.count("In the door meant for Hiruma Natsuko:")==int(right)
    assert s.count("Squeak and the young nezumi")==int(k=="home")
    assert s.count("I bargain honestly, you know.")==s.count("...Not two women.")==int(finish)
    assert s.count("Six floating doorways")==int(k in ("wall","home","win","solo","guest","left","competing"))
    assert s.count("doors of light still hang open")==int(k in ("old","prior"))
    assert s.count("Bring Rensei to the chamber.")==int(k=="absent")
    if k in ("wall","home","guest","old","swap","right","competing"):assert " V6 S" in rows[-1]
    if k in ("solo","mixed"):assert " V5 S" in rows[-1]
    if k=="left":assert " V3 S" in rows[-1] and "F218 11.600" in rows[-1]
    if k=="competing":assert all(" R8 " in r and "F218 7.400" not in r for r in rows)
    if k in ("broken","notyet","closed"):assert not shots and not any(" D84 " in line for line in rows)
    if k in ("absent","prior"):assert any(" D84 " in line for line in rows)
    if k=="out":assert "M211 " in rows[-1] and " V6 " in rows[-1]
    if k=="again":assert "M217 " in rows[-1] and " V0 " in rows[-1] and " D84 " not in str(rows)
    if k=="back":
        assert "M211 " in rows[0] and " V6 " in rows[0] and " D84 " in str(rows)
        assert s.count("[RT] ARRIVE M217 ")==s.count("[RT] ARRIVE M218 ")==1
        assert "battle1" not in s and "Six floating doorways" not in s
    if finish:
        assert shots[-7:]==["offer1260",("blade919" if k=="blade" else "both751"),"laugh1067",
                            "bird337","bird1210","bird1965","bird2506"]
        assert "M212 " in rows[-1] and " V0 S1 P1 A0 " in rows[-1]
        assert "F212 40.550 8.250" in rows[-1]
        assert s.count("[RT] ARRIVE M210 ")==s.count("[RT] ARRIVE M212 ")==1
        assert s.index("[RT] ARRIVE M210 ")<s.index("[RT] ARRIVE M212 ")
        assert s.count("Confessions. The most compromised Crane general")==1
        assert s.count("tide stakes halfway across the land-bridge.")==1
        assert s.count("Hiruma Natsuko: No.")==int(k!="blade")
        assert s.count("Kakita Rensei: No.")==1


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
