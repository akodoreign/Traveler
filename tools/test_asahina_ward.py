"""Examine a false charm and take the chart to the south isles."""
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


TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE=("G060=12,G300,G301,G302,G303,G305,G307,G308,G309,G310,G311,G312,G313,G315,G316,G319=1,"
      "G320,G321,G329,G332,G333,G334,G335,G338,G339,G341,G343,G344,G345,G346,G347,G352,G354,G355,"
      "G356,G357,G358,G361,G362,G371,G377,G378,G379,G380,G381,G383,G384,G385,G386,G388,G389,G390,"
      "G391,G392,G1760,G1761,G1762,G1763,G1764,G1765,G1399=3,G1227=31")

PRIEST={"gift","front","rear","visit","ally","vacant","warded","copied","whole","packed","noletter","original"}
CHART={"path","chart","master","crew","shore","outside","legacy","tracked"}
CHECK={"advice","again","early","defer","before","after","past","wrong","stale","later","future","isolated"}
BOARD={"aboard","return","east","deny"}
LOAD={"front":"saved","path":"gift","advice":"gift","aboard":"path","again":"path",
      "defer":"advice","master":"defer","deny":"path","crew":"rear","east":"crew","visit":"dock","return":"master"}
SAVE_AT=set(LOAD.values())


def engine(k):
    assert k in {"dock","saved"}|PRIEST|CHART|CHECK|BOARD
    tag="ward_"+k
    file=Path("tmp")/("ward_"+uuid.uuid4().hex+".bin")
    args=[tag,"encinc 0","wicketsave "+file.as_posix()+" 1"]
    captain,crew="P101",""
    flags=BASE
    slot=None
    choice=""
    spawn=("M223",61.,20.65)
    plan=["wait 7640",TRACE]
    if k in LOAD:
        verify(LOAD[k])
        parent=OUT/("ward_"+LOAD[k])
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

        plan=["untilmap M223 51500","wait 8450",TRACE]
    else:
        args+=["money 470","clock 10.5"]
        items=[]if k=="noletter"else["I144x1"]
        items+=["I272x2"]
        if k in ("warded","packed"):items+=["A119x1"]
        args+=["item "+",".join(items)]
        if k in ("rear","vacant","whole","outside"):captain="P104"
        if k=="rear":crew="P101"
        if k=="whole":
            crew="P107,P106,P103,P105,P102,P132,P101"
            spawn=("M223",64.,21.25)
        if k=="ally":flags+=",G387"
        if k in ("early","before","wrong"):flags=flags.replace(",G391","")
        if k=="legacy":flags=flags.replace(",G392","")
        if k=="original":flags=flags.replace("G1760,G1761,G1762,G1763,G1764,G1765,","")
        if k=="copied":flags+=",G394"
        if k in (CHART | {"after","past","wrong","later","future","stale","isolated"}):flags+=",G393"
        if k in ("after","past"):flags+=",G394"
        if k in ("stale","past"):flags+=",G395"
        if k=="later":flags+=",G401,G402,G403,G417"
        if k=="future":flags+=",G434,G1207"
        if k=="isolated":flags+=",G396"
        if k=="tracked":flags+=",G1244=102,G1256,G1257"
        if k in CHART|{"before","wrong","past","later","future","stale","isolated"}:
            spawn=("M223",31.,18.3)
        if k=="dock":
            spawn=("M491",135,70)
            choice="0"
            plan+=["face 135 62","hold down 1290","untilmap M223 40600","wait 4270",TRACE]
    if k=="whole":plan+=["face 61 21.25","goto 61 21.25 4800","wait 1314",TRACE]
    if k=="visit":plan+=["goto 50 18.5 16500","goto 50 21.5 4300","goto 61 21.5 11500","wait 1150",TRACE]
    if k in PRIEST|{"advice","again","early","after"}:
        if k=="again":plan+=["wait 4560","goto 50 18.5 11100","wait 504",TRACE,"goto 50 21.5 4300","goto 61 21.5 11500","wait 1014",TRACE]
        plan+=["face 61 23","wait 1345",TRACE,"hold z 74"]
        if k in PRIEST:plan+=["until G393 31000"]
        plan+=["wait 4090",TRACE]
    if k in {"path","defer","crew"}:
        plan+=["face 31 20.55","goto 31 20.55 21500","wait 513",TRACE,
               "goto 31 18.2 4750","wait 712",TRACE]
    if k in CHART|BOARD|{"before","wrong","past","later","future","stale","isolated"}:
        plan+=["face 31 16","wait 1365",TRACE,"hold z 75"]
        if k in CHART:plan+=["until G394 24000"]
        elif k in BOARD-{"deny"}:
            choice="0"
            plan+=["untilmap M221 35900"]
        else:choice="1"
        plan+=["wait 3750",TRACE]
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
    s=(OUT/("ward_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[WARD\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=2 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    assert " E0 M1 U0 " in rows[-1],rows[-1]
    def end(part):assert part in rows[-1],(part,rows[-1])
    held=re.findall(r"^\[WARD-SET\] (.+)$",s,re.M)
    assert len(held)==len(rows) and all(h.endswith(" N0") and " Z470 "in h for h in held),held
    counts=[re.search(r" A(\d+) I(\d+) P(\d+) ",h).groups() for h in held]
    assert all(c[1:]==counts[0][1:]for c in counts) and counts[0][1:]==("0"if k=="noletter"else"1","2")
    assert int(counts[-1][0])-int(counts[0][0])==int(k in PRIEST)
    if k in LOAD:
        saved=(OUT/("ward_"+LOAD[k])/"log.txt").read_text(errors="replace")
        stats=re.findall(r"^\[WARD-SET\] (.+)$",saved,re.M)
        assert stats[-1]==held[0],(stats[-1],held[0])
    assert len({r.split(" B")[0].split(" ")[4]for r in rows})==1
    for phrase in ("shugenja-priest examines","false. But it works.","Asahina Yajinden","darkest blood sorcerer",
                   "stayed in the family.", "Lady Sanae would understand","Got the Asahina Ward-paper.",
                   "the false charms on his enemies"):
        assert s.count(phrase)==int(k in PRIEST),phrase
    assert s.count("master has the chart.")==int(k in PRIEST-{"copied"})
    assert s.count("marks the chart: the south isles")==int(k in CHART)
    assert s.count("Objective: the south isles")==int(k in CHART)
    assert s.count("Bloodspeaker ink Taints")==int(k in {"advice","after","again"})
    assert s.count("The sun is generous")==int(k=="early")
    assert s.count("Back aboard?")==int(k in BOARD|{"before","wrong","past","later","future","stale","isolated"})
    scenes=dict(re.findall(r"^\[WARD-SCENE\] (\w+) (.+)$",s,re.M))
    if k in PRIEST:
        for t in ["ash401","turn625","mark560","craft501","family433","lady370","fold771","award691","award1072"]:
            clean=t.startswith(("fold","award"))
            assert scenes.get(t)=="L0 B%d W%d M0 C0"%(int(not clean),int(clean)),(t,scenes)
            assert f"[WARD-ACT] {t} trav_rensei "in s
        assert any(" D2 " in row for row in rows)
        if k!="copied":
            end(" O31 ")
            end(" G1110")
        if k in ("front","gift","ally","visit","original"):
            assert " F223 30.50 11.50" in rows[-4],rows
            end(" F223 15.50 8.00")
    if k in CHART:
        assert any(" D1 "in row for row in rows)
        for t in ("coast433","course418","course1021"):
            assert scenes.get(t)=="L0 B0 W0 M1 C"+str(int(t=="course1021")),(t,scenes)
        end(" O32 ")
        if k!="legacy":end(" G1111")
        if k=="legacy":end(" G1011")
        if k in ("path","master","chart","shore"):
            assert " F223 15.50 8.00"in rows[0],rows
            end(" F224 ")
        if k=="tracked":
            assert all(h.startswith("T102 ")for h in held)
            end(" F210 ")
    if k in BOARD-{"deny"}:
        end(" M1 U0 ")
        end("M221 ")
    else:end("M223 ")
    if k in {"vacant","outside"}:assert "P101/"not in rows[-1]
    if k in {"rear","crew","east"}:end("1P101/")
    if k=="whole":end("7P101/")
    if k in CHECK|{"deny","saved"}:
        assert not scenes
        assert rows[-1].split(" G")[1].split(" E")[0]==rows[0].split(" G")[1].split(" E")[0]

class Ward(unittest.TestCase):
    def test_original(self):
        import asahina_ward as q
        ev=json.loads((PROJ/"data/map.json").read_bytes())["M223"]["event"]
        raw=q.original(ev)
        self.assertEqual([k for k in ev if raw[k]!=ev[k]],["#1#","#2#"])
        post=q.scene(raw)
        self.assertEqual(post[6]["itemid"],"A119")
        self.assertEqual(post[6]["num"],1)
        self.assertEqual(post[9:11],[q.setv("G393"),q.setv("G394")])
        self.assertEqual(post[-1]["rvar"],32)
        for _ in range(2):
            q.stage({"M223":{"event":raw}})
            self.assertEqual(raw,ev)

    def test_before_editor(self):
        import gen_maps as g
        import asahina_ward as q
        raw=g.temples_of_sun()[1].ev
        copy=deepcopy(raw)
        for _ in range(2):
            q.stage({"M223":{"event":copy}})
            self.assertEqual(q.original(copy),raw)

    def test_split(self):
        import asahina_ward as q
        ev=json.loads((PROJ/"data/map.json").read_bytes())["M223"]["event"]
        before=q.scene(ev)
        after=ev["#1#"]["page"][1]["cmdblock"]
        self.assertEqual(before[0],after[0])
        self.assertEqual(before[-1]["cmdblocks"][0],[q.msg(q.GUIDE)])
        self.assertEqual([s["itemid"] for s in before+after if s["cmd"]=="cmd_itemop"],["A119"])
        self.assertEqual([s["lvar"] for s in before if "lvar" in s],["G393"])
        self.assertEqual([s["lvar"] for s in after if "lvar" in s],["G394","G1227"])
        self.assertEqual([s["text"] for s in after if "text" in s],[q.scene(q.original(ev))[-2]["text"]])

    def test_histories(self):
        ev=json.loads((PROJ/"data/map.json").read_bytes())["M223"]["event"]
        guard=ev["#1#"]["page"][1]["reqs"]
        offer=ev["#2#"]["page"][1]
        self.assertEqual(guard,offer["cmdblock"][-1]["reqs"])
        keys=[391,392,393,394,395,396,401,402,403,417,434,1207]
        for i in range(1<<len(keys)):
            g={"G"+str(n):bool(i & (1<<j))for j,n in enumerate(keys)}
            yes=lambda rows:all(r["op"]=="==" and g[r["lvar"]]==r["rvar"] for r in rows)
            self.assertEqual(yes(guard),g["G391"] and g["G393"] and not any(g["G"+str(n)] for n in keys[3:]))
            self.assertEqual(yes(offer["reqs"]),g["G391"] and not g["G393"])

    def test_directions(self):
        import asahina_ward as q
        data=(PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        reqs=json.dumps([[i["lvar"],"==",i["rvar"]]for i in q.PENDING])
        self.assertIn('["M223", 15.5, 8.0, '+reqs+']',data)
        self.assertIn('["M223", 30.5, 11.5, [["G393", "==", false], ["G391", "==", true]], "opener"]',data)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
