"""Return to Sanae and split up or enter the border camp together."""
from copy import deepcopy
from pathlib import Path
from hashlib import sha256
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE


BASE=("G060=12,G300,G301,G302,G303,G305,G310,G312,G313,G315,G316,G319=3,G320,G321,"
      "G322,G329,G332,G333,G334,G335,G338,G339,G341,G343,G344,G345,G346,G347,G348,"
      "G371,G377,G378,G351,G1227=28,G1649")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
TRAVEL={"gate","friend","rear","large","fetched"}
REPORT={"part","pair","north","rivals","full","captain","direct","found"}
LOAD={"part":"gate","pair":"gate","north":"friend","rivals":"friend","full":"large",
      "captain":"rear","found":"fetched","split":"part","together":"pair","reenter":"north",
      "west":"rivals","back":"west","early":"fetch","backagain":"together"}
SAVE_AT=set(LOAD.values())
AFTER={"split","together","reenter","west","back","backagain"}
EXTRA={"fetch","early","alone","absent","reserve","past","spent","high","manual","suppressed","escort",
       "stranger","blocked","before","gather","post","shore","city","tide","checked","hall","garden","link","route","bench","distant","closedlink","afterlink"}


def engine(k):
    assert k in TRAVEL | REPORT | AFTER | EXTRA
    tag="report_"+k
    file=Path("tmp")/("return_report_"+uuid.uuid4().hex+".bin")
    args=[tag,"encinc 0","wicketsave "+file.as_posix()+" 1"]
    captain,crew="P101","P123"
    flags=BASE
    slot=None
    choice=""
    spawn=("M211",61,32)
    plan=["wait 9837",TRACE]
    if k in LOAD:
        verify(LOAD[k])
        parent=OUT/("report_"+LOAD[k])
        raw=(parent/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Loading",k,LOAD[k],sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not(folder/f"save{n:03d}.bin").exists())
        with slot.open("xb")as f:f.write(raw)
        args.append("loadsave "+slot.stem[4:7])
        spawn=("M903",17,11)
        flags="G000"
        mid="M217"if k=="early"else"M210"if k=="back"else"M214"if k in AFTER else"M211"
        plan=["untilmap "+mid+" 51500","wait 9130",TRACE]
    else:
        args+=["money 470","clock 19.1"]
        if k in ("rear","absent","alone","reserve","high","stranger","manual","blocked","spent",
                 "suppressed","escort","post","shore","city","tide","checked","hall","garden",
                 "link","route","bench","distant","closedlink","afterlink"):
            captain="P104"
        if k in ("absent","reserve","stranger","bench","distant"):crew=""
        if k in ("friend","direct"):crew="P100"
        if k in ("large",):crew="P107,P106,P103,P104,P105,P102,P132"
        if captain=="P104" and crew:crew="P101,P123"
        if k in ("reserve","bench"):flags+=",G1160=2"
        if k in ("manual","checked","route"):flags+=",G1244=102,G1256,G1257"
        if k in ("past","post","closedlink"):flags+=",G379,G352,G353=2,G380"
        if k in ("spent","afterlink"):flags+=",G352"
        if k=="blocked":flags+=",G358,G361,G362,G385,G434,G1207"
        if k=="suppressed":flags+=",G379"
        if k in ("fetch","gather","before"):flags=flags.replace("G351,","").replace("G1227=28","G1227=25")
        if k=="fetched":flags=flags.replace(",G1649","")
        if k in ("absent","reserve","past","fetch","gather","before"):
            spawn=("M217",19,12.5)
        if k in ("hall","checked","stranger"):spawn=("M219",10,11)
        if k=="shore":spawn=("M213",76,29)
        if k in ("city","high"):spawn=("M212",31,21)
        if k in ("link","route","bench","distant","closedlink","afterlink"):spawn=("M210",155,20)
        if k=="tide":spawn=("M236",23,12)
    if k in {"fetch","early"}:
        plan+=["goto 19 14 7400","face 19 16","wait 778",TRACE,"hold z 78","wait 6201",TRACE]
    if k in REPORT:
        choice="1"if k in ("pair","rivals","found")else"0"
        if k=="direct":plan+=["warp M217 19 12"]
        else:plan+=["face 61 37","hold up 1714"]
        plan+=["untilmap M214 72700","wait 9581",TRACE]
    if k=="west":
        plan+=["warp M214 4.7 20","wait 1650","hold left 805","untilmap M210 31000","wait 3602",TRACE]
    if k in ("reenter","back","backagain"):
        plan+=["warp M211 61 32","wait 3510",TRACE,"face 61 37","hold up 1670",
               "untilmap M217 27700","wait 9110",TRACE,"goto 15.4 16.7 12400","goto 15.4 13.1 5400",
               "goto 19 13.8 4840","face 19 16",
               "wait 811",TRACE,"hold z 72","untilmap M214 33000","wait 6170",TRACE]
    plan+=["wait 1760",TRACE,"shot "+tag+"_end"]
    if k in SAVE_AT:plan+=[SAVE,"wait 838"]
    try:
        _,late=playbot._launch(tag,*spawn,plan,vars_=flags,lead=captain,party=crew,lv="48",
                   hidden=True,laptop=True,quiet=True,fast=True,choice=choice,extra=args,secs=221)
        assert not late
        if k in SAVE_AT:
            p=Path(playbot.TOOL)/file
            data=p.read_bytes()
            assert len(data)>1024
            (OUT/tag/"state.bin").write_bytes(data)
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("report_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[REPORT\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=2 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    assert " E0 M1 U0 " in rows[-1],rows[-1]
    def end(part):assert part in rows[-1],(part,rows[-1])
    if k in REPORT:
        split=k not in ("pair","rivals","found")
        natsu=k in ("north","rivals","direct")
        name="Natsuko" if natsu else "Goro"
        assert s.count("rooms in the castle.")==1
        assert s.count("Hiruma "+name+", still smelling of scalding sake.")==1
        assert s.count("I need you to listen, my lady.")==1
        assert s.count("The Crane generals hang on Miyako.")==1
        assert s.count("Shadows move between the tents")==1
        assert s.count("will take the Crab camp alone")==int(split)
        assert s.count("peels away toward the Crab lines")==int(split)
        assert s.count("Objective: the border conference.")==1
        end("M214 ")
        end(" G111101 O27 ")
        if k=="full":assert "P123/" not in rows[0]
        if k=="captain":assert "0P104/" in rows[-1]
        assert (" A"+("1" if split else "2")+" ") in s
        for tag in ("room441","listen521","cup649","witness412","parallel711","recognize518","camps951",
                    "part1030"if split else "pair951"):
            cast=re.findall(r"^\[REPORT-ACT\] "+tag+r" (\S+)",s,re.M)
            assert len(cast)==3 and len(set(cast))==3 and "trav_rensei" in cast,(tag,cast)
            assert " L0 " in next(line for line in s.splitlines() if line.startswith("[REPORT-SCENE] "+tag+" "))
    else:
        assert "I need you to listen, my lady." not in s
        assert "Shadows move between the tents" not in s
        assert "Objective: the border conference." not in s
    assert s.count("You need me after all") == int(k in REPORT-{"found"} or k=="fetch")
    if k in AFTER:
        end(" O27 ")
        if k in ("reenter","back","backagain"):
            assert s.count("[REPORT-ROOM]")==1
            assert rows[-3].startswith("M217 ") and " D6 " in rows[-3],rows[-3]
            assert s.count("The conference is tonight. Go.")==1
            end("M214 ")
    if k in ("absent","reserve","stranger","spent","suppressed","blocked","post","bench","distant","closedlink","afterlink"):
        assert " F217 " not in rows[-1],rows[-1]
    if k in ("manual","checked","route"):end(" F210 28.00 10.00")
    if k in {"rear","city","hall","shore","garden","escort","high","tide","link"}:end(" F217 9.50 6.00")
    if k in ("fetch","early"):end(" O25 ")
    if k=="early":assert s.count("Say nothing yet")==1

class Report(unittest.TestCase):
    def test_choice(self):
        import border_report as q
        room=json.loads((PROJ/"data/map.json").read_bytes())["M217"]
        source=q.original(room["event"])
        story=q.scene(source)
        self.assertNotIn("#3#",source)
        self.assertEqual(story[0],q.setv("G379"))
        self.assertEqual(story[3]["reqs"],[q.flag("G1649")])
        self.assertEqual(story[4],dict(q.setv("G1649",False),rtfx="c19cd11a2bf6"))
        self.assertEqual(story[5]["name"],"Kakita Rensei")
        self.assertEqual(story[13]["cmd"],"cmd_choices")
        self.assertEqual([rows[0]for rows in story[13]["cmdblocks"]],[q.setv("G353",1),q.setv("G353",2)])
        self.assertEqual(story[14],q.setv("G352"))
        self.assertEqual((story[16]["lvar"],story[16]["rvar"]),("G1227",27))
        self.assertEqual(story[-1]["dest"]["mapid"],"M214")
        ref={"M217":{"event":source}}
        for i in range(2):
            q.stage(ref)
            self.assertEqual(ref["M217"]["event"],room["event"])

    def test_report_route(self):
        text=(PROJ/"plugin/rokugan/RokuganMarker.sk").read_text(encoding="utf8")
        fallback=text.split("// Return to Sanae with the report")[1].split("return [")[0]
        self.assertEqual(re.findall(r'cur=="(M\d+)"',fallback),["M219","M213","M212","M236","M210","M211"])
        for token in ('!best && !tid', '::rpgvar["G1227"]==28', '::rpgvar["G351"]', '::rpgvar["G1321"]',
                      'this.journalPartyHas("P101")','("M217" in road.dist)'):
            self.assertIn(token,fallback)
        for blocked in (352,379,358,361,362,385,434,1207):
            self.assertIn(f'!::rpgvar["G{blocked}"]',fallback)

    def test_raw(self):
        import gen_maps as g
        import border_report as q
        source=g.sanae_rooms()[1].ev
        before=deepcopy(source)
        for i in range(2):
            q.stage({"M217":{"event":source}})
            self.assertEqual(q.original(source),before)


if __name__=="__main__":
    if "--engine"in sys.argv:
        for case in sys.argv[2:]:engine(case)
    else:
        unittest.main()
