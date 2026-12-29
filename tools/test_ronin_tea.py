"""Imuro's gate and the invitation to tea in the Green Ronin village."""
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


BASE="G060=12,G300,G301,G302,G303,G305,G309,G310,G311,G312,G332,G333,G334,G335,G338,G339,G1227=20"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
LOAD={"arrive":"first","mat":"arrive","repeat":"mat","out":"arrive","back":"out","home":"back",
      "fall":"failseed","raise":"battle","retry":"lone","warn":"retry","ask":"legacy","trade":"both",
      "voyage":"full","family":"visitor","paddy":"mat","door":"mat","retried":"returned"}
ENTRY={"arrive","battle","fall","retry","legacy","both","visitor","full","reserve","prior","returned"}
TEA={"mat","raise","home","warn","ask","trade","voyage","family","early","later","retried"}
OLD={"repeat","door","paddy","done","late"}
FIGHT={"battle","fall","retry"}
DARK=FIGHT|{"raise","warn","failseed","later","prior","lone","returned","retried"}
SAVE_AT=set(LOAD.values())


def engine(k):
    assert k in ENTRY|TEA|OLD|{"first","out","back","barrier","depart","failseed","lone","absent","clear"}
    tag="ronin_"+k
    file=Path("tmp")/("gate_tea_"+uuid.uuid4().hex+".bin")
    args=[tag,"encinc 0","wicketsave "+file.as_posix()+" 1"]
    captain,crew="P101",""
    flags=BASE
    slot=None
    choice=""
    spawn=("M205",26,20)
    plan=["wait 5790",TRACE]
    if k in LOAD:
        verify(LOAD[k])
        parent=OUT/("ronin_"+LOAD[k])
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
        start="M204" if k in ("arrive","back","retry") else "M205"
        plan=["untilmap "+start+" 44500","wait 9610",TRACE]
    else:
        args+=["money 470","clock 13.9"]
        if k in ("first","lone"):spawn=("M204",135,30)
        if k in DARK:flags=flags.replace("G311,","G336,")
        if k in ("prior","later","returned","both"):flags+=",G314"
        if k in ("early","later","lone","done","absent"):flags+=",G341"
        if k in ("early","later","done","late","depart"):spawn=("M205",43,20)
        if k in ("done","late"):
            flags=flags.replace("G1227=20","G1227=21")+",G313"
        if k in ("barrier","absent"):flags=flags.replace("G312,","")
        if k in ("full","visitor","both","reserve"):
            captain="P104"
            if k=="full":crew="P100,P106,P107,P105,P103,P102,P101"
            if k=="both":crew="P101"
            if k=="reserve":flags+=",G1160=2"
    if k=="retried":
        # The loaded thumbnail capture takes the first free ticks on this large town map.
        plan.insert(-1,"wait 11415")
    if k in ("arrive","back","retry"):
        if k=="back":plan+=["warp M204 135 30","wait 2490",TRACE]
        plan+=["face 140 30","hold right 1616","untilmap M205 33500","wait 4547",TRACE,
               "warp M205 26 20","wait 3358",TRACE]
    if k=="out":
        plan+=["warp M205 6 30","wait 2681",TRACE,"face 1 30","hold left 1771","untilmap M204 32000",
               "wait 2350",TRACE]
    if k in ENTRY|{"absent","barrier"}:
        if k=="full":plan+=["wait 9300",TRACE]
        plan+=["face 34 20","wait 615",TRACE,"hold right 855"if k=="full"else"hold right 615"]
        if k=="fall":plan+=["wait 58300",TRACE]
        elif k in ENTRY:
            plan+=["until G341 123000","wait 17800",TRACE,"shot "+tag+"_granted"]
        else:
            plan+=["wait 4250",TRACE]
    if k in TEA|{"repeat","back","done","late","depart","barrier","absent"}:
        plan+=["goto 47.5 20.3 14400"]
        if k in ("retried","family","voyage"):
            plan+=["face 47.5 22","hold up 118","wait 2612"]
        if k=="late":
            plan+=["goto 50 18.6 7200","wait 760","face 50 21","wait 862",TRACE,"shot "+tag+"_seat"]
        else:plan+=["face 47.5 22","wait 960",TRACE,"shot "+tag+"_seat"]
    if k in TEA|{"repeat","done","late","barrier","absent"}:
        plan+=["hold z 74"]
        if k in TEA:plan+=["until G313 67600","wait 2750","goto 49.9 18.7 6550",
                           "face 50 21","wait 867",TRACE,"hold z 72"]
        plan+=["wait 2830",TRACE]
    if k=="paddy":plan+=["warp M205 88 23","wait 4156",TRACE]
    if k=="door":plan+=["warp M205 135 30","wait 4080",TRACE,"face 140 30","hold right 1570",
                        "untilmap M207 66000","wait 4150",TRACE]
    plan+=["wait 1760",TRACE,"shot "+tag+"_end"]
    if k in SAVE_AT:plan+=[SAVE,"wait 838"]
    try:
        _,late=playbot._launch(tag,*spawn,plan,vars_=flags,lead=captain,party=crew,lv="1" if k=="failseed" else "54",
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
    s=(OUT/("ronin_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[TEA\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=2 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    assert (" E0 M0 U0 " if k=="fall" else " E0 M1 U0 ")in rows[-1]
    shots=re.findall(r"^\[TEA-ACT\] (\w+) (\w+) ",s,re.M)
    def scene(tag,key="trav_rensei"):assert (tag,key)in shots,(tag,key,shots)
    def end(tok):assert tok in rows[-1],(rows[-1],tok)
    assert s.count("Not a bandit camp:")==int(k in ENTRY)
    assert s.count("Spears level at the gate.")==int(k in FIGHT)
    assert s.count("victory bonus:")==int(k in FIGHT-{"fall"})
    assert s.count("cut the ropes instead of throats")==int(k in ENTRY-DARK)
    assert s.count("gate guards throw down their spears")==int(k in FIGHT-{"fall"})
    for line in ("through: Imuro","tea an option?","Join Imuro and Sariko"):
        assert s.count(line)==int(k in ENTRY-{"fall"}),line
    for line in ("A tea mat.","I am the Green Ronin!","Kakita Morishu.","A runner bursts in",
                 "Sergeant Akodo Tama caught Morishu","Tomorrow at dawn.","cup falls and breaks",
                 "Objective: Lord Akodo Goroso"):
        assert s.count(line)==int(k in TEA),line
    if k in ENTRY:
        scene("gate665")
        if k in FIGHT:scene("spears729")
        if k in FIGHT-{"fall"}:scene("lower895")
        if k not in DARK:scene("recognized504")
        if k!="fall":
            scene("imuro1365","side_imuro")
            scene("question348")
            scene("invite538","side_imuro")
    if k in TEA:
        assert any(" D4 "in r for r in rows)
        assert " D5 " in rows[-3],rows[-3]
        after=s.split("Objective: Lord Akodo Goroso",1)[1]
        assert after.count("[RT] MSG ")==1 and ("Tea\x27s still hot" in after or "Tea’s still hot" in after),after[:450]
        scene("tea1261","side_sariko")
        scene("boast297"if ("boast297","side_imuro")in shots else"boast578","side_imuro")
        scene("understand505")
        scene("news418","side_youth")
        scene("break333","side_sariko")
        scene("break729","side_sariko")
    if k in ("late","repeat"):
        assert " D5 " in rows[-3],rows[-3]
        messages=re.findall(r"^\[RT\] MSG (.*)$",s,re.M)
        assert len(messages)==1 and "still hot, Crane" in messages[0],messages
    if k=="fall":
        assert "DEFEATED" in s and "M000" in rows[-1] and " G000000 O0 " in rows[-1]
        return
    if k=="door":
        end("M207 ")
        end(" G110111 O22 ")
        assert "ARRIVE M206" in s and "ARRIVE M207" in s
        assert s.count("The lord\x27s already decided.")==1 and s.count("Objective: the guest room,")==1
        return
    grant=k in TEA|OLD
    cleared=k not in ("absent","barrier")
    win=k in DARK-{"lone","failseed","fall"} or k in ("both","trade")
    latch=k not in ("late","depart","barrier","first","failseed","clear")
    lead=k not in ("visitor","family","reserve")
    flags=map(int,(cleared,k not in DARK,win,latch,grant,lead))
    end(" G"+"".join(map(str,flags))+" O"+("21" if grant else "20")+" ")
    end("M204 " if k in ("first","out","lone") else "M205 ")
    if k in TEA|OLD:
        assert re.findall(r"^\[TEA-SET\] (\d+ \d+ \d+ \d+ \d+)",s,re.M)[-1].endswith(" 0 0 0 0")
    if k in {"arrive","battle","retry","back","legacy","returned"}:
        end("F205 23.75 11.00")
    if k in {"arrive","retry","back"}:assert "ARRIVE M205" in s
    if k=="depart":assert not any(" D4 "in row for row in rows) and " F205 17.00 10.00" in rows[-1]
    if k=="out":assert "ARRIVE M204" in s
    if k=="retry":
        assert " G100001 O20 " in rows[1]
    if k in ("early","later"):
        assert " G"+("110101" if k=="early"else"101101")+" O20 " in rows[0]
    if k in ("battle","raise","retry","warn"):
        assert " G101" in rows[-1]

class RoninTea(unittest.TestCase):
    def setUp(self):
        self.room=json.loads((PROJ/"data/map.json").read_bytes())["M205"]

    def test_restore_household(self):
        import ronin_tea as q
        original=q.original(self.room)
        self.assertEqual(len(original["event"]),len(self.room["event"])-1)
        changes={k for k,v in original["event"].items() if v!=self.room["event"][k]}
        self.assertEqual(changes,{"#4#"})
        original_greeting=original["event"]["#4#"]["page"][0]["cmdblock"][0]
        story=original_greeting["cmdblocks"][0]
        self.assertEqual(story[0],q.setv("G341"))
        self.assertEqual(story[-3],q.setv("G313"))
        self.assertEqual(story[-1]["rvar"],21)
        self.assertEqual(story[2]["cmdblocks"][1][1]["gid"],30)
        for _ in range(2):
            q.stage({"M205":original})
            self.assertEqual(self.room,original)

    def test_raw(self):
        import gen_maps as g
        import ronin_tea as q
        raw={"event":g.green_ronin_village()[1].ev}
        copy=deepcopy(raw)
        for _ in range(2):
            q.stage({"M205":copy})
            self.assertEqual(q.original(copy),raw)

    def test_visitor_and_runner(self):
        import ronin_tea as q
        e=self.room["event"]
        active,partial=e["#4#"]["page"]
        self.assertEqual(active["trigger"],1)
        self.assertEqual(partial["trigger"],0)
        self.assertEqual(active["cmdblock"][0]["reqs"],[])
        body=active["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(body[0],q.code("::rpgstage.searchpush = 0;"))
        words=[i for i,v in enumerate(body)if v.get("name")=="Runner"]
        self.assertEqual(len(words),2)
        self.assertEqual(words[1],words[0]+1)
        self.assertEqual(e["#124#"]["reqs0"],[q.flag("G313")])
        self.assertEqual(e["#130#"]["reqs0"],[q.flag("G313",False)])

    def test_history(self):
        from itertools import product
        import ronin_tea as q
        room=self.room["event"]
        gate,recover=room["#131#"]["page"]
        self.assertEqual(recover["trigger"],6)
        op=gate["cmdblock"][0]
        arr=op["cmdblocks"][0]
        attack=arr[3]["cmdblocks"][1][0]["cmdblocks"][0]
        self.assertEqual(attack[4]["gid"],30)
        self.assertEqual(attack[5]["reqs"],[q.flag("RESULT",1)])
        self.assertEqual(attack[5]["cmdblocks"][0][0],q.setv("G314"))
        self.assertEqual(arr[4],q.setv("G341","G311"))
        self.assertEqual(arr[5]["cmdblocks"][0][0],q.setv("G341"))
        self.assertEqual(arr[6]["cmdblocks"][1][0]["dest"],{"mapid":"M205","evid":1})
        for route,latch,mercy,won,done in product((False,True),repeat=5):
            state={"G312":route,"G341":latch,"G311":mercy,"G314":won,"G313":done}
            allow=lambda p: all(row["op"]=="==" and state[row["lvar"]]==row["rvar"] for row in p["reqs"])
            self.assertEqual(allow(op),route and not latch and not done)
            self.assertEqual(allow(recover),route and latch and not done and not(mercy or won))
            tea=next((p for p in reversed(room["#4#"]["page"])if allow(p)),None)
            self.assertEqual(bool(tea and tea["trigger"]),route and latch and not done and (mercy or won))

    def test_marker(self):
        text=(PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertIn('["M205", 23.75, 11.0, [["G313", "==", false], ["G341", "==", true], ["G312", "==", true]]]',text)
        self.assertIn('["M205", 17.0, 10.0, [["G341", "==", false], ["G312", "==", true], ["G313", "==", false]]]',text)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
