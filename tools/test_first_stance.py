"""Visit the dojo before and after being taught the first stance."""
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

BASE="G060=12,G300,G301,G302,G303,G305,G332,G333,G338,G1227=18"
LEARN={"legacy","dawn","unfold","rear","company","first","returned"}
OLD={"again","againrear","over","absentlate","completed"}
VISIT={"alone","reserve"}
LOAD={"unfold":"before","again":"unfold","againrear":"rear"}
SAVE_AT=set(LOAD.values())


def engine(k):
    assert k in {"before","locked"}|LEARN|OLD|VISIT
    tag="stance_"+k
    file=Path("tmp")/("stance_"+uuid.uuid4().hex+".bin")
    args=[tag,"encinc 0","wicketsave "+file.as_posix()+" 1"]
    captain,crew="P101",""
    flags=BASE
    slot=None
    choice=""
    spawn=("M200",58.,28.55)
    plan=["wait 7640",TRACE]
    if k in LOAD:
        verify(LOAD[k])
        parent=OUT/("stance_"+LOAD[k])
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

        plan=["untilmap M200 51500","wait 8450",TRACE]

    else:
        args+=["money 172","clock 10.5"]
        if k in ("rear","company","absentlate","alone","reserve"):
            captain="P104"
        if k in ("dawn","first"):flags="G060=12,G300"
        if k=="first":flags+=",G332,G1638=1"
        if k=="legacy":flags="G060=12,G332"
        if k in ("returned","completed"):flags+=",G1235,G1207,G1197,G431,G1227=46"
        if k=="rear":crew="P101"
        if k=="company":crew="P107,P106,P105,P102,P103,P100,P101"
        if k=="reserve":flags+=",G1160=2"
        if k in OLD:flags+=",G1225"
    plan+=["face 58 31","wait 833",TRACE]
    if k not in ("before","locked"):
        plan+=["hold z 76"]
        if k in LEARN:plan+=["until G1225 48200"]
        plan+=["wait 5120",TRACE]
        if k in LEARN:plan+=["face 58 31","wait 712","hold z 67","wait 3280",TRACE]
    plan+=["wait 1760",TRACE,"shot "+tag+"_end"]
    if k in SAVE_AT:plan+=[SAVE,"wait 838"]
    if k in ("again","unfold","locked"):
        # Keep the M200 save as it was. Observe the first real battle on
        # a later map, using a separate recorded field warp in each run.
        plan+=["warp M203 109.5 18.5","untilmap M203 51200","wait 7863","face 110 21",
               "wait 899","hold z 71","until G310 126000","untilmap M203 45600","wait 2634",
               "shot "+tag+"_battle_end"]
        choice="0"
    try:
        _,late=playbot._launch(tag,*spawn,plan,vars_=flags,lead=captain,party=crew,lv="48",
                   hidden=True,laptop=True,quiet=True,fast=True,choice=choice,extra=args,secs=293)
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
    s=(OUT/("stance_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[STANCE\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=2 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    assert " E0 M1 U0 " in rows[-1],rows[-1]
    def end(part):assert part in rows[-1],(part,rows[-1])
    checks=re.findall(r"^\[STANCE-SET\] A0 N0 T0 S([01]) Z(\d+)$",s,re.M)
    assert len(rows)==len(checks) and len({z for r,z in checks})==1,checks
    assert all(" E0 M1 U0 " in row for row in rows)
    assert " D11 " in rows[1],rows
    active=k in LEARN
    taught=k in OLD
    # G1225 carries across saves. hasSkill() is the cached battle list.
    known=[re.search(r" G(\d+) O",r)[1][4] for r in rows]
    assert known[:2]==[str(int(taught))]*2 and known[-1]==str(int(taught or active)),known
    assert known==sorted(known)
    for flag,(cached,_)in zip(known,checks):
        if flag=="0":assert cached=="0"
    if k in ("again","unfold","locked"):
        expected=int(k!="locked")
        assert f"[STANCE-COMBAT] M822 P101 G{expected} S{expected}" in s
        assert re.findall(r"^\[STANCE-SCHOOL\] M822 P101 G(\d) School(\d+)",s,re.M)==[(str(expected),str(expected))]
        assert s.count("ARRIVE M822 ")==1
    def lineup(r):
        return r.split(" D",1)[1].split(" ",1)[1].split(" G",1)[0]
    assert len({lineup(r) for r in rows})==1
    if k=="reserve":assert " B2 " in rows[-1]
    if k in ("rear","againrear"):assert "1P101/" in rows[-1]
    if k=="company":assert "7P101/" in rows[-1]
    assert s.count("on the graduates' board:")==int(k not in ("before","locked"))+int(active)
    assert s.count("Bring Rensei to the dojo for a lesson")==int(k in VISIT)
    assert s.count("An old sensei is sweeping")==int(active)
    assert s.count("Rensei learns the Kakita kata")==int(active)
    shots=re.findall(r"^\[STANCE-ART\] (\w+) B1 T1 A([01])",s,re.M)
    if active:
        assert len(shots)>0
        for key in ("board487","sweep1002","draw467","again1277","hold361"):
            assert dict(shots).get(key)==str(int(k=="legacy")),(k,key,shots)
            assert f"[STANCE-ACT] {key} side_kakita_sensei "in s
            assert f"[STANCE-FIELD] {key} duplicate0"in s
            assert f"[STANCE-ACT] {key} trav_rensei " in s
            assert s.count("[STANCE-ACT] "+key+" ")==2
    else:assert not shots

class Stance(unittest.TestCase):
    def test_roll(self):
        import first_stance as q
        import gen_maps as g
        ev=json.loads((PROJ/"data/map.json").read_bytes())["M200"]["event"]
        old=q.authored(ev["#11#"])
        self.assertEqual(old["page"],g.kakita_academy()[1].ev["#11#"]["page"])
        self.assertEqual(old["page"][1:],ev["#11#"]["page"][1:])
        self.assertEqual(old["page"][0]["cmdblock"][3],g.setf("G1225"))
        self.assertEqual(old["page"][0]["cmdblock"][2],g.script("::rpgstage.searchpush = 0;"))
        expect=deepcopy(ev)
        ev["#11#"]=old
        for _ in range(2):
            q.stage({"M200":{"event":ev}})
            self.assertEqual(ev,expect)

    def test_board(self):
        import first_stance as q
        e=json.loads((PROJ/"data/map.json").read_bytes())["M200"]["event"]["#11#"]
        rows=e["page"][0]["cmdblock"]
        self.assertEqual([r["code"] for r in rows if r.get("code","").startswith(q.CALL)],
                         [q.beat(k)[0]["code"]for k in ["board","sweep","stand","draw","again","hold","end"]])
        self.assertEqual([r for r in rows if r.get("lvar")],[q.setv("G1225")])
        self.assertEqual(e["pos"][:3],[58,3,31])


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
