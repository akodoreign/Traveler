"""First storm at the helm, both charts, stay aboard, and berth transfers."""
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
      "G356,G357,G358,G361,G362,G371,G377,G378,G379,G380,G381,G383,G384,G385,G386,G388,G389,G1399=1,G1227=30")
STAY={"waiting","second","pass"}
SQUALL={"helm","guest","rear","ally","new"}
SURVEY={"charted","cleared","pass"}
SEEN={"again","cleared","repeat","port","ashore","return"}
ALL=STAY|SQUALL|SURVEY|SEEN|{"second","inland","cove","shrine","isle","remote"}
LOAD={"helm":"waiting","second":"waiting","port":"helm","ashore":"port","return":"ashore"}
SAVE_AT=set(LOAD.values())


def engine(k):
    assert k in ALL
    tag="swell_"+k
    file=Path("tmp")/("swell_"+uuid.uuid4().hex+".bin")
    args=[tag,"encinc 0","wicketsave "+file.as_posix()+" 1"]
    captain,crew="P101",""
    flags=BASE
    slot=None
    choice=""
    spawn=("M221",60.,16.)
    plan=["wait 7640",TRACE]
    if k in LOAD:
        verify(LOAD[k])
        parent=OUT/("swell_"+LOAD[k])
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

        plan=["untilmap "+{"port":"M490","ashore":"M220"}.get(k,"M221")+" 51500","wait 8450",TRACE]

    else:
        args+=["money 350","clock 9.50"]
        if k in ("guest","rear"):captain="P104"
        if k=="rear":crew="P101"
        if k=="ally":flags+=",G387"
        if k in SURVEY:flags+=",G392"
        if k in SEEN:flags=flags.replace("G1227=30","G1760,G1227=241")
        if k in ("inland","cove","shrine","isle","remote"):
            home={"inland":0,"cove":2,"shrine":3,"isle":4,"remote":5}[k]
            flags=flags.replace("G1399=1","G1760,G1399="+str(home))
    if k=="port":
        choice="0"
        plan+=["hold up 975","untilmap M220 39000","wait 5120",TRACE]
    elif k=="ashore":
        choice="0"
        plan+=["goto 37 16.5 5400","face 37 14","wait 1633",TRACE,"hold z 76",
               "untilmap M221 39000","wait 5380",TRACE]
    else:
        if k=="return":plan+=["goto 60 16 6535","wait 730"]
        choice="1"if k in STAY else"0"
        plan+=["face 60 18","wait 1107",TRACE,"hold z 74"]
        if k not in STAY:plan+=["untilmap "+("M491" if k in SURVEY else"M494" if k=="remote"else"M490")+" 48100"]
        plan+=["wait 6200",TRACE]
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
    s=(OUT/("swell_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[SWELL\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=2 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    assert " E0 M1 U0 " in rows[-1],rows[-1]
    def end(part):assert part in rows[-1],(part,rows[-1])
    inventory=re.findall(r'^\[SWELL-SET\] T(\d+) Z(\d+) H(\d+) N(\d+)$',s,re.M)
    assert len(rows)==len(inventory)
    assert all(a=="0"and b=="350"and d=="0"for a,b,c,d in inventory),inventory
    assert len({a.split(" B")[0].split(" ")[4]for a in rows})==1
    if k in LOAD:
        save=(OUT/("swell_"+LOAD[k])/"log.txt").read_text(errors="replace")
        assert re.findall(r'^\[SWELL-SET\] (.+)$',s,re.M)[0]==re.findall(r'^\[SWELL-SET\] (.+)$',save,re.M)[-1]
        assert rows[0].split(" G")[1].split(" E")[0]==re.findall(r"^\[SWELL\] (.+)$",save,re.M)[-1].split(" G")[1].split(" E")[0]
    assert all(" E0 M1 U0 "in a for a in rows)
    berth=k in {"port","ashore"}
    if not berth:
        assert " D3 "in rows[1],rows
    else:
        assert ("Landfall: the Crane port."in s)==(k=="port")
    assert s.count("The helm. The ship's master")==int(not berth)
    first=k in SQUALL
    for cue in ("Beyond the shoals, the first swell","The hull has split a seam.","to the Cove Fort shipwright."):
        assert s.count(cue)==int(first),cue
    stages=dict(re.findall(r'^\[SWELL-STAGE\] (\w+) (.+)$',s,re.M))
    if first:
        for tag,bits in (("helm1105","W0 S0 J0"),("wave1206","W1 S0 J0"),("seam919","W0 S1 J1"),
                        ("shallows431","W0 S1 J1")):
            assert stages.get(tag)=="P1 M1 H1 "+bits,(tag,stages)
            shot=OUT/("swell_"+k)/("swell_"+k+"_"+tag+".png")
            assert shot.is_file() and shot.stat().st_size>5000
            actors=re.findall(r'^\[SWELL-ACT\] '+tag+r' (\S+)',s,re.M)
            assert len(actors)==2 and len(set(actors))==2,actors
    else:assert not stages,stages
    active=k in SEEN|SQUALL|{"inland","cove","shrine","isle","remote"}
    end(" G111"+str(int(k in SURVEY))+str(int(active))+str(int(k!="guest"))+" ")
    end(" O241 "if k in SEEN|SQUALL else" O30 ")
    if k in STAY|{"ashore"}:
        end("M221 ")
    elif k=="port":end("M220 ")
    else:end("M491 "if k in SURVEY else"M494 "if k=="remote"else"M490 ")
    if k=="guest":assert "P101/" not in rows[-1]
    if k=="rear":end("1P101/")


class Shoals(unittest.TestCase):
    def test_helm(self):
        import first_swell as q
        room=json.loads((PROJ/"data/map.json").read_bytes())["M221"]["event"]
        before=q.original(room)
        restored=deepcopy(before)
        choice=room["#3#"]["page"][0]["cmdblock"][1]
        self.assertEqual((choice["text0"],choice["text1"]),("Take the helm.","Stay aboard."))
        self.assertEqual(q.take(room),[q.launch()]+q.take(before))
        self.assertEqual(q.launch()["reqs"],[q.flag("G392",False),q.flag("G1760",False)])
        self.assertEqual(q.launch()["cmdblocks"][1],[])
        for _ in range(2):
            q.stage({"M221":{"event":restored}})
            self.assertEqual(restored,room)

    def test_berths(self):
        import first_swell as q
        room=json.loads((PROJ/"data/map.json").read_bytes())["M221"]["event"]
        def visit(row,values):
            return all(values[r["lvar"]]==r["rvar"] if r["op"]=="==" else values[r["lvar"]]<=r["rvar"] for r in row["reqs"])
        for chart in (True,False):
            for seen in (True,False):
                for h in range(6):
                    values={"G392":chart,"G1760":seen,"G1399":h}
                    for participate in (True,False):
                        selected=q.take(room)if participate else[]
                        self.assertEqual(sum(visit(row,values)for row in selected if row==q.launch()),
                                         int(participate and not chart and not seen))
                        if not participate:continue
                        branch=selected[-1]["cmdblocks"][int(not chart)]
                        land=[row["cmdblocks"][0][0]["dest"]["mapid"]for row in branch[-5:]if visit(row,values)]
                        self.assertEqual(land,["M494"if h==5 else"M491"if chart else"M490"])


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
