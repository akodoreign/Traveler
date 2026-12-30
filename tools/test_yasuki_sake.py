"""Goro, Natsuko and the Kuni witnesses at Yasuki Yashiki."""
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
      "G371,G377,G1227=25,G1649")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
OPEN={"cross","natsu","rear","full","nomore","guest","held"}
ASK={"extra","general","belt","pin","fall","wrestle","shake","old","unavailable","natsuko","swap","latejoin"}
LOAD={"general":"cross","again":"general","leave":"cross","come":"leave","belt":"come",
      "extra":"nomore","pin":"natsu","fall":"rear","wrestle":"full","shake":"guest",
      "swap":"natsu","latejoin":"cross","close":"old","check":"held"}
SAVE_AT=set(LOAD.values())
OUTSIDE={"clear","after","early","later","report","prior","tracked","courtyard","town","over",
         "before","again","leave","come","close","check"}


def engine(k):
    assert k in OPEN | ASK | OUTSIDE
    tag="sake_"+k
    file=Path("tmp")/("return_sake_"+uuid.uuid4().hex+".bin")
    args=[tag,"encinc 0","wicketsave "+file.as_posix()+" 1"]
    captain,crew="P101",""
    flags=BASE
    slot=None
    choice=""
    spawn=("M219",10,11)
    plan=["wait 9837",TRACE]
    if k in LOAD:
        verify(LOAD[k])
        parent=OUT/("sake_"+LOAD[k])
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
        plan=["untilmap "+("M213"if k=="come"else"M219")+" 48800","wait 10904",TRACE]
    else:
        args+=["money 470","clock 19.1"]
        if k=="early":flags=flags.replace("G377,","")
        if k in ("natsuko","natsu"):crew="P100"
        if k in ("full","nomore"):crew="P107,P106,P103,P104,P105,P102,"+("P123"if k=="full"else"P132")
        if k in ("rear","courtyard","town"):captain,crew="P104","P101,P123"
        if k in ("unavailable","guest"):captain="P104"
        if k in ("held","tracked"):flags+=",G1244=102,G1256,G1257"
        if k in ("clear","close","over"):
            flags+=",G351"
            if k!="clear":flags+=",G378"
            flags=flags.replace("G1227=25","G1227=28")
        if k in ("after","later","report","over"):flags+=",G352,G379"
        if k in ("prior","natsuko","old","unavailable","tracked","courtyard","town","later","report"):
            flags+=",G378"
        if k=="later":flags+=",G362,G385,G434,G1207"
        if k in ("town","before"):spawn=("M212",31,21)
        if k in ("courtyard","cross","nomore","natsu","rear","full","guest","held"):spawn=("M213",76,29)
        if k in ("full","nomore"):spawn=("M213",73.25,29)
    if k in ("latejoin","swap"):
        args+=["yasukiSwitch "+("take"if k=="latejoin"else"drop")]
        plan+=["wait 813",TRACE]
    if k in ("full","nomore"):plan+=["goto 76 29 4420","wait 720",TRACE]
    if k in OPEN|{"come"}:
        plan+=["face 76 34","hold up 1320","untilmap M219 35000","wait 3429",TRACE]
        if k in OPEN:plan+=["until G378 42300","wait 18857",TRACE]
    if k=="leave":
        plan+=["goto 7.5 12.0 4500","wait 619",TRACE,"face 7.5 9","hold down 646","untilmap M213 31000","wait 2175",TRACE]
    if k in ASK:
        plan+=["goto 17.9 12.1 17300","wait 511","goto 17.9 16.8 6111",
               "face 18 19","wait 718",TRACE,"shot "+tag+"_front","hold z 81",
               "until G351 44000","wait 2290",TRACE,"hold z 72","wait 1710"]
    if k in ("again","check","prior","close","later","report","old","over"):
        plan+=["wait 1317",TRACE]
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
    s=(OUT/("sake_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[YASUKI\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=2 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    assert " E0 M1 U0 "in rows[-1]
    shots=re.findall(r"^\[YASUKI-ACT\] (\w+) (\w+) ",s,re.M)
    def scene(tag,key="trav_rensei"):assert (tag,key)in shots,(tag,key,shots)
    def end(tok):assert tok in rows[-1],(rows[-1],tok)
    intro,close=k in OPEN,k in ASK
    natsu=k in ("natsu","natsuko","pin","latejoin")
    def sample(*tags):
        for tag in tags:assert any(t==tag for t,_ in shots),tag
    for word in ("The Crab hall at Yasuki Yashiki.","A Crab custom:", "Two Hida generals start shoving",
                 "Speak to Hida Masakazu by the sumai ring."):
        assert s.count(word)==int(intro),word
    for word in ("She found maho masks there.", "holds up \"relics\"",
                 "She found in one night", "Objective: back across the land-bridge."):
        assert s.count(word)==int(close),word
    assert s.count("Nobody drinks Crab sake")==int(intro and natsu)
    assert s.count("a troll flinch")==int(intro and not natsu)
    assert s.count("Why are you angry, general?")==int(close and natsu)
    assert s.count("takes the loser's belt")==int(close and not natsu)
    if intro:
        sample("hall471","cup927","wince277","shove1057")
        end("M219 ")
        end(" G110")
        end(" O25 ")
    if close:
        assert any(" D3 "in row for row in rows)
        sample("ring428","admit472","relics1132","envy734")
        sample("pin1185")if natsu else sample("belt531","throw645","rise783")
        end("M219 ")
        end(" G111")
        end(" O28 ")
    scene_rows=re.findall(r"^\[YASUKI-SET\] (.+)$",s,re.M)
    assert scene_rows and all(" Z470 "in r for r in scene_rows)
    if k not in ("before","town","courtyard","leave"):
        finished=close or k in ("clear","again","close","over")
        chuto=" C01 "if finished else " C10 "
        assert chuto in scene_rows[-1],scene_rows[-1]
        if close or k in ("later","report","over","clear","early","after"):
            assert " R0 "in scene_rows[-1]
        elif intro or k in ("prior","come","tracked"):
            assert " R1 "in scene_rows[-1]
    if k in ("full","wrestle"):end("7P123/")
    if k in ("nomore","extra"):
        end("7P132/")
        assert "P123/" not in rows[-1]
    if k in ("cross","natsu","rear","full","nomore","come","prior","courtyard","town"):
        end(" F219 9.00 9.50")
    if k in ("after","later","report","over","clear","early","again"):
        assert " F219 "not in rows[-1]
    if k in ("held","check","tracked"):
        assert scene_rows[-1].split()[0] == "T102", scene_rows[-1]
        end(" F210 28.00 10.00")
    if k in ("rear","cross","natsu","full","nomore"):assert " F219 11.50 5.50" in rows[0],rows[0]
    if k=="leave":end("M213 ")
    if k=="come":assert "ARRIVE M219" in s
    if k=="again":assert "back across" not in s

class Hall(unittest.TestCase):
    def test_full_event(self):
        import yasuki_sake as q
        room=json.loads((PROJ/"data/map.json").read_bytes())["M219"]
        prior=q.original(room)
        e=prior["event"]
        story=e["#7#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(story[0],q.setv("G378"))
        self.assertEqual(story[10],q.setv("G351"))
        self.assertEqual((story[12]["lvar"],story[12]["rvar"]),("G1227",28))
        self.assertEqual(story[3],story[6])
        self.assertEqual([b[0]["name"] for b in story[4]["cmdblocks"]],["Hiruma Natsuko","Hiruma Goro"])
        self.assertIn("takes the loser's belt",story[7]["cmdblocks"][1][0]["text"])
        self.assertEqual(set(k for k,v in room["event"].items() if v!=e[k]),{"#3#","#4#","#7#"})
        for _ in range(2):
            q.stage({"M219":prior})
            self.assertEqual(prior,room)

    def test_raw(self):
        import gen_maps as g
        import yasuki_sake as q
        room={"event":g.yasuki_hall()[1].ev}
        prior=deepcopy(room)
        q.stage({"M219":room})
        q.stage({"M219":room})
        self.assertEqual(q.original(room),prior)

    def test_late(self):
        import yasuki_sake as q
        from itertools import product
        room=json.loads((PROJ/"data/map.json").read_bytes())["M219"]
        e=room["event"]
        door=e["#7#"]["page"][1]
        court=e["#3#"]["page"][1]
        self.assertEqual(door["reqs"],door["cmdblock"][0]["reqs"])
        self.assertEqual(door["trigger"],6)
        self.assertEqual(court["trigger"],1)
        self.assertEqual(court["cmdblock"][0],q.code("::rpgstage.searchpush = 0;"))
        self.assertEqual(e["#4#"]["mdlid"],e["#8#"]["mdlid"])
        for flags in product((False,True),repeat=len(q.LATE)+3):
            state=dict(zip((f"G{n}"for n in (377,378,351)+q.LATE),flags))
            valid=lambda rows:all(state[f["lvar"]]==f["rvar"] and f["op"]=="=="for f in rows)
            active=flags[0] and not any(flags[2:])
            self.assertEqual(valid(door["reqs"]),active and not flags[1])
            self.assertEqual(valid(court["reqs"]),active and flags[1])
            self.assertEqual(sum(valid(e[k]["reqs0"])for k in ("#4#","#8#")),1)

    def test_marker(self):
        import yasuki_sake as q
        base=PROJ/"plugin/rokugan"
        text=(base/"RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertIn('["M219", 9.0, 9.5, [["G351", "==", false], ["G377", "==", true], ["G378", "==", true]',text)
        self.assertIn('["M219", 11.5, 5.5, [["G378", "==", false], ["G377", "==", true]',text)
        script=(base/"RokuganMarker.sk").read_text(encoding="utf8")
        fallback=script.split('return ["M219",11.5,5.5];')[1].split('return ["M219",9.,9.5];')[0]
        prior=script.split('return ["M219",11.5,5.5];')[0].rsplit('    if(!best && !tid',1)[-1]
        for n in q.LATE:self.assertIn('!::rpgvar["G%d"]'%n,prior)
        for mid in ("M212","M213","M219"):
            self.assertIn('cur=="'+mid+'"',prior)
            self.assertIn('cur=="'+mid+'"',fallback)
        self.assertIn('!::rpgvar["G378"]',prior)
        self.assertIn('!best && !tid',fallback)
        self.assertIn('this.journalPartyHas("P101")',fallback)
        for n in q.LATE:self.assertIn('!::rpgvar["G%d"]'%n,fallback)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
