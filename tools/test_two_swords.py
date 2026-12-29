"""The letter, the cedar and the swords at the second forest crossing."""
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


BASE="G060=12,G300,G301,G302,G303,G305,G309,G310,G311,G332,G333,G334,G335,G338,G1227=19"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FIRST={"gate","opening","prior","rear","unavailable","reserve","old","dark"}
AFTER={"untie","sign","guest","full","fresh","walk","both","release"}
LOAD={"opening":"gate","untie":"opening","again":"untie","exit":"opening","back":"exit","sign":"back",
      "walk":"prior","guest":"unavailable","full":"rear","release":"dark","cross":"untie","west":"cross"}
SAVE_AT={"gate","opening","prior","rear","unavailable","dark","untie","exit","back","cross"}
LATE={"closed","inconsistent","again","west","cross"}


def engine(k):
    assert k in FIRST|AFTER|LATE|{"inactive","exit","back","shrine","notyet","barrier"}
    tag="swords_"+k
    file=Path("tmp")/("return_swords_"+uuid.uuid4().hex+".bin")
    args=[tag,"encinc 0","wicketsave "+file.as_posix()+" 1"]
    captain,crew="P101",""
    flags=BASE
    slot=None
    choice=""
    spawn=("M204",66,18)
    plan=["wait 5290",TRACE]
    if k in LOAD:
        verify(LOAD[k])
        parent=OUT/("swords_"+LOAD[k])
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
        plan=["untilmap "+("M203"if k=="back"else"M205"if k=="west"else"M204")+" 44500","wait 14070"if k=="full"else"wait 4070",TRACE]
    else:
        args+=["money 470","clock 22.4"]
        if k=="gate":
            spawn=("M203",127.5,20)
        if k=="dark":
            flags=flags.replace("G311,","G336,")
        if k in ("reserve","rear","unavailable","both"):
            captain="P104"
            if k=="rear":crew="P100,P106,P107,P105,P103,P102,P101"
            if k=="reserve":flags+=",G1160=2"
            if k=="both":crew="P101"
        if k=="inactive":flags=flags.replace("G310,G311,","")
        if k in ("prior","shrine","fresh","both","barrier","closed"):
            flags+=",G339"
        if k in ("inconsistent","closed"):
            flags=flags.replace("G1227=19","G1227=20")+",G312"
        if k=="shrine":spawn=("M204",59.5,20.5)
        if k=="barrier":spawn=("M204",130,20)
        if k=="old":spawn=("M204",62,17.75)
    if k=="gate":
        plan+=["face 131 20","hold right 1907","untilmap M204 28500","wait 3060",TRACE]
    if k=="shrine":
        choice="1"
        plan+=["face 60 23","wait 834",TRACE,"hold z 71","wait 3913",TRACE]
    if k=="barrier":plan+=["face 133 20","wait 901",TRACE,"hold z 75","wait 2830",TRACE]
    if k in ("exit","cross","west"):
        if k=="exit":mid,point,to,way,face="M204","6 30","M203","left","1 30"
        if k=="cross":mid,point,to,way,face="M204","135 30","M205","right","140 30"
        if k=="west":mid,point,to,way,face="M205","6 30","M204","left","1 30"
        plan+=["warp "+mid+" "+point,"wait 2248","face "+face,TRACE,"hold "+way+" 1616",
               "untilmap "+to+" 32500","wait 3230",TRACE]
    if k=="back":
        plan+=["warp M203 127.5 20","wait 1877","face 132 20","hold right 1837","untilmap M204 28500","wait 2964",TRACE]
    if k in {"opening","sign","prior"}:
        plan+=["warp M204 66 18","wait 2112",TRACE]
    if k in (FIRST-{"gate"})|{"inactive","closed","inconsistent","notyet","walk","both","fresh","sign"}:
        if k=="prior":plan+=["wait 421"]
        else:
            plan+=["goto 66 25.5 44700","wait 16135",TRACE]
    if k=="full":plan+=["face 69.4 26.1","hold right 539","wait 732",TRACE]
    if k in AFTER|{"again"}:
        plan+=["goto 69 29.6 7410","face 69 32","wait 943",TRACE,"hold z 71"]
        if k in AFTER:plan+=["until G312 25600"]
        plan+=["wait 2860",TRACE,"hold z 71","wait 2650",TRACE]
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
    s=(OUT/("swords_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[SWORDS\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=2 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    assert " E0 M1 U0 "in rows[-1]
    shots=re.findall(r"^\[SWORDS-ACT\] (\w+) (\w+) ",s,re.M)
    def scene(tag,key="trav_rensei"):assert (tag,key)in shots,(tag,key,shots)
    def end(tok):assert tok in rows[-1],(rows[-1],tok)
    intro=k in (FIRST-{"gate","prior"})|{"notyet"}
    done=k in AFTER
    for book in ("Two Crane samurai stripped","A clearing.","It invites him","Untie Kakita Yasurugi by the cedar"):
        assert s.count(book)==int(intro),book
    for book in ("They are Kakita.","Yasurugi takes his sword","Objective: the bandits' trail"):
        assert s.count(book)==int(done),book
    if intro:
        scene("cedar711","side_yasurugi")
        scene("adoru502","side_adoru")
        scene("seal1396","side_seigen")
        scene("eyes1391")
        scene("order582","side_sanae")
    if done:
        assert any(" D5 " in r for r in rows)
        for i in ("loosen414","loosen1457","return908","depart447"):scene(i)
        scene("depart2172","side_yasurugi")
    flags="10" if k in ("dark","release") else "00" if k=="inactive" else "11"
    r="0" if k in ("reserve","guest","unavailable") else "1"
    present=done or k in LATE
    latch=k not in ("gate","inactive","inconsistent")
    end(" G"+flags+str(int(latch))+str(int(present))+"00"+r+" O"+("20"if present else"19")+" ")
    end("M203 " if k=="exit" else "M205 " if k=="cross" else "M204 ")
    inventories=re.findall(r"^\[SWORDS-SET\] (.+)$",s,re.M)
    assert inventories and all(g.startswith("470 ") for g in inventories)
    if done or k in LATE or k=="inactive":assert inventories[-1]=="470 0 0 0 0"
    if k in {"opening","prior","old","rear","unavailable","dark","reserve","notyet"}:
        assert inventories[-1]=="470 1 1 1 1"
        if k not in ("rear","unavailable","reserve"):end("F204 34.50 16.00")
    if k=="shrine": assert s.count("Someone left it a rice ball")==1
    if k=="barrier":assert " D127 " in rows[-1]
    if k in {"unavailable","guest","reserve","rear","full","both"}:end("0P104/")
    if k in {"rear","full"}:end("7P101/")
    if k=="full":assert s.index("LOADSAVE done on M204") < s.index("[RT] BOT step 4: hold,right,539")
    if k in {"guest","unavailable","reserve"}:assert "P101/" not in rows[-1]

class Clearing(unittest.TestCase):
    def test_roundtrip(self):
        import two_swords as q
        room=json.loads((PROJ/"data/map.json").read_bytes())["M204"]
        before=q.original(room)
        story=q.opening(before["event"])["cmdblocks"][0]
        self.assertEqual(story[0],q.setv("G339"))
        self.assertEqual(story[-1],q.setv("G312"))
        self.assertEqual(story[-2]["rvar"],20)
        self.assertEqual([row.get("name") for row in story].count("Kakita Yasurugi"),0)
        self.assertEqual(story[11]["name"],"Kakita Rensei")
        self.assertEqual(story[12]["name"],"Doji Sanae")
        self.assertEqual(len(story),17)
        self.assertEqual([n for n,e in room["event"].items() if e!=before["event"][n]],["#5#","#6#"])
        for _ in range(2):
            q.stage({"M204":before})
            self.assertEqual(room,before)

    def test_raw(self):
        import gen_maps as g
        import two_swords as q
        raw={"event":g.mountains_cloak_2()[1].ev}
        copy=deepcopy(raw)
        for _ in range(2):
            q.stage({"M204":copy})
            self.assertEqual(q.original(copy),raw)

    def test_gate(self):
        from itertools import product
        import two_swords as q
        rooms=json.loads((PROJ/"data/map.json").read_bytes())
        events=rooms["M204"]["event"]
        self.assertEqual(events["#5#"]["page"][1]["trigger"],1)
        first=q.opening(events)
        last=events["#5#"]["page"][1]
        self.assertEqual(first["cmdblocks"][0][-1],q.msg(q.PROMPT))
        self.assertEqual(last["cmdblock"][0]["code"],"::rpgstage.searchpush = 0;")
        self.assertEqual(events["#126#"]["reqs0"],[q.flag("G312")])
        self.assertEqual(events["#127#"]["reqs0"],[q.flag("G312",False)])
        for bandits,letter,untied in product((False,True),repeat=3):
            v={"G310":bandits,"G339":letter,"G312":untied}
            ok=lambda p: all(row["op"]=="==" and v[row["lvar"]]==row["rvar"] for row in p["reqs"])
            self.assertEqual(ok(first),bandits and not letter and not untied)
            self.assertEqual(ok(last),bandits and letter and not untied)

    def test_markers(self):
        text=(PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertIn('["M204", 34.5, 16.0, [["G312", "==", false], ["G310", "==", true], ["G339", "==", true]]]',text)
        self.assertIn('["M204", 33.0, 13.0, [["G339", "==", false], ["G310", "==", true], ["G312", "==", false]]]',text)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
