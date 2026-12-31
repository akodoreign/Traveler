"""Exercise M235 first blood through the actual M228 gate with X047 intact."""
from copy import deepcopy
from pathlib import Path
import json
import uuid
from hashlib import sha256
import re
import sys
import unittest

import playbot
from test_garden_night import OUT,PROJ,SAVE

BASE=("G060=12,G300,G301,G303,G310,G312,G313,G320,G321,G338,G339,G341,G343,G344,G345,G346,G347,"
      "G351,G352,G354,G355,G356,G358,G361,G362,G371,G377,G378,G379,G380,G381,G383,G385,"
      "G386,G388,G389,G390,G391,G392,G393,G394,G395,G396,G400,G401,G402,G403,G413,G415,G417,"
      "G418,G419,G420,G422,G423,G424,G425,G426,G428,G437,G440,G1646,G1647,G607,G1227=238")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
HOLD={"heir","field","fall","rivals","late","party"}
GIVEN={"given","prior","hire","single"}
IDLE={"repeat","evening","gate","court"}
LOAD={"heir":"gate","court":"heir"}
SAVE_AT=set(LOAD.values())


def engine(k):
    assert k in HOLD|GIVEN|IDLE
    tag="duel_"+k
    flags=BASE
    loc=("M228",151,18)
    choice="0"
    party=""
    leader="P101"
    level="1" if k in ("fall","prior")else "72"
    args=[tag,"encinc 0","clock 6.0","money 1625"]
    plan=["wait 7880",TRACE]
    if k=="gate"or k in HOLD:args+=["item I147x1"]
    if k in GIVEN:flags+=",G429"
    if k=="rivals":choice="1"
    if k=="single":choice="1"
    if k in ("late","party"):
        party="P132"if k=="late"else"P104,P132"
        flags+=",G608"
    if k=="hire":
        level="58"
        choice="0,0,1"
        loc=("M228",84.,19.1)
        plan+=["face 84 21","wait 805","hold z 66","wait 7870",TRACE,
               "warp M228 96 14","wait 2194","face 96 16","wait 790",TRACE,"hold z 66",
               "wait 7360",TRACE,"warp M228 151 18","wait 1680"]
    if k=="evening":
        flags=flags.replace("G1647,","")
        loc=("M235",56.,12.)
    if k=="repeat":flags+=",G430,G439,G434"
    if k not in LOAD and k!="evening":
        plan+=["hold right 2100","untilmap M235 44100","wait 3614",TRACE]
    file=Path("tmp")/("duel_"+uuid.uuid4().hex+".bin")
    raw=slot=None
    if k in LOAD:
        verify(LOAD[k])
        raw=(OUT/("duel_"+LOAD[k])/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Loading",k,LOAD[k],sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not(folder/f"save{n:03d}.bin").exists())
        args=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        flags="G000"
        loc=("M903",17,11)
        plan=["untilmap "+("M509" if k=="court" else "M235")+" 61100","wait 6390",TRACE]
        if k=="court":plan+=["hold left 511","wait 715",TRACE]
    if k not in ("evening","court","gate"):
        plan+=["hold right 4930","wait 1980",TRACE]
    if k not in IDLE:
        plan+=["untilmap M509 175000","wait 8872",TRACE,"until G1635 43300"]
    plan+=["wait 2650",TRACE,"shot "+tag+"_end"]
    if k in SAVE_AT:
        args+=["wicketsave "+file.as_posix()+" 1"]
        plan+=[SAVE,"wait 902"]
    if slot:
        with slot.open("xb") as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,*loc,plan,vars_=flags,lead=leader,party=party,lv=level,
                hidden=True,laptop=True,quiet=True,fast=True,choice=choice,extra=args,secs=327,mini="lose" if k in ("fall","prior") else None)
        assert not late
        if k in SAVE_AT:
            p=Path(playbot.TOOL)/file
            save=p.read_bytes()
            assert len(save)>1024
            (OUT/tag/"state.bin").write_bytes(save)
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("duel_"+k)/"log.txt").read_text(errors="replace")
    data=re.findall(r"^\[DUEL\] (.+)$",s,re.M)
    print(k,*data,sep="\n",flush=True)
    assert len(data)>=2 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    if k=="court":
        visits=re.findall(r"^\[DUEL-PLACE\] M509 (.+)$",s,re.M)
        assert all(" G10111000 I1 " in row and " U0 D0 E0 " in row for row in data)
        assert all(row.endswith(" K1 A1")for row in visits)and len(visits)>=3
        assert float(visits[0].split()[0])-float(visits[-1].split()[0])>.5,visits
        assert "Join Sanae at the brazier."not in s and "[DUEL-ACT]"not in s
        return
    if k=="gate":
        assert " G10000000 I1 " in data[-1] and " U0 D0 E0 " in data[-1]
    if k=="heir":
        assert s.count("Join Sanae at the brazier.")==1
        assert " G10111000 I1 " in data[-1] and " K1 A1" in s
    if k in IDLE:
        assert "[DUEL-ACT]"not in s and "battle "not in "".join(data)
        assert data[-1].startswith("read M235 ")
        return
    assert s.count("ARRIVE M235 ")==1 and s.count("ARRIVE M509 ")==1
    assert "ARRIVE M509 pos=31.50," in s
    arena,=[x for x in data if x.startswith("battle ")]
    assert (" B0P1011P104 C0 " if k=="party"else " B0P101 C0 ")in arena and " U0 D0 E0 "in arena,arena
    at,=[x for x in data if x.startswith("arrival ")]
    assert " U0 D0 E0 "in at and at.startswith("arrival M509 ")
    if k in ("hire","party","late"):
        assert "P132"not in arena and "P132" in at
    else:assert "P132"not in at
    flags=re.search(r" G(\d+) ",at)[1]
    win=flags[3]=="1"
    prior=k in GIVEN
    assert flags[2]=="1"and (flags[1]=="1")==bool(prior or not win)and flags[7]=="0"
    # Check the two duel frames, then the reception in the released court.
    # Sanae's copy is reserved for the player's later meeting by the screen.
    kept=win and not prior
    last=[x for x in data if x.startswith(("court818 M235 ","court1348 M235 "))]
    assert len(last)==2 and all(" I"+str(int(kept))+" "in x for x in last),last
    award="Got The Empress of Nothing (Lady Sanae's copy)."
    assert not s.count(award) and flags[5]=="0"
    assert s.count("Join Sanae at the brazier.")==1
    assert " K1 A1" in s
    assert " I"+str(int(kept))+" "in at,at
    assert " I"+str(int(kept))+" "in data[-1],data[-1]
    assert re.search(r" G(\d+) ",data[-1])[1][4:6]=="10"
    assert data[-1].startswith("read M509 ") and " U0 D0 E0 "in data[-1]
    assert re.search(r" T(\S+) ",data[0])[1]==re.search(r" T(\S+) ",data[-1])[1]
    for text,yes in [("Your left foot still hesitates.",True),("One cut for first blood",True),
                    ("You gave me the play.",prior),("goes in the brazier tonight",not prior),
                    ("looks at the red line",win),("The foot didn't hesitate",win),
                    ("He sheathes his sword.",win),("The play stays in Rensei's sleeve.",win and not prior),
                    ("a hair from Rensei's throat",not win),("He holds out his hand.",not win and not prior),
                    ("The court goes back inside.",True)]:
        assert s.count(text)==int(yes),text
    shots=re.findall(r"^\[DUEL-ACT\] (\w+) (\w+) C1/0 ",s,re.M)
    wanted=["sand533","advance1255","left352","guards814","court818"]
    wanted+=["red742","sleeve1299","sheathe748"]if win else["throat408","lower755"]
    if not win and not prior:wanted+=["open609","give722","sanae545"]
    for tag in wanted:
        for actor in ("trav_rensei","side_masanori"):
            assert (tag,actor)in shots,(tag,actor,shots)
    if k=="hire":
        assert any(" H19/"in row for row in data)
        assert s.count("[DUEL-YOSAI] D100")==1
        after=s.split("[DUEL-YOSAI] D100",1)[1].split("ARRIVE M235",1)[0]
        assert after.count("[RT] MSG ")==3 and after.count("Togashi Yosai joins")==1,after[:500]
    print("Victory"if win else"First blood to Masanori",flush=True)

class DuelSand(unittest.TestCase):
    def test_authored(self):
        import duel_sand as q
        ev=json.loads((PROJ/"data/map.json").read_bytes())["M235"]["event"]
        raw=q.original(ev)
        self.assertEqual([k for k in raw if raw[k]!=ev[k]],["#8#"])
        prior=q.story(raw)
        self.assertEqual(len(prior),15)
        self.assertEqual(prior[0],q.setv("G430"))
        self.assertEqual(prior[3]["rtfx"],prior[4]["rtfx"])
        self.assertEqual(prior[5]["name"],"Kakita Rensei")
        self.assertEqual(prior[8]["cmdblocks"][0][-1],q.setv("G609"))
        self.assertEqual((prior[9]["gid"],prior[9]["losefunc"]),(47,1))
        self.assertEqual(prior[10]["cmdblocks"][0][-1],q.setv("G609",False))
        self.assertEqual(prior[11],q.setv("G430"))
        self.assertEqual(prior[12]["reqs"],[q.flag("G431")])
        self.assertEqual(prior[-1]["dest"],{"mapid":"M509","pos":[31.5,None,29.,0.]})
        for _ in range(2):
            q.stage({"M235":{"event":raw}})
            self.assertEqual(raw,ev)

    def test_generated(self):
        import gen_maps as g
        import duel_sand as q
        raw=g.dueling_ground()[1].ev
        edit=deepcopy(raw)
        for _ in range(2):
            q.stage({"M235":{"event":edit}})
            self.assertEqual(q.original(edit),raw)

    def test_duel(self):
        import duel_sand as q
        ev=json.loads((PROJ/"data/map.json").read_bytes())["M235"]["event"]
        prior=q.original(ev)
        def trace(data,f):
            out=[]
            def walk(rows):
                for c in rows:
                    if c["cmd"]=="cmd_if":
                        yes=all(f[g["lvar"]]==g["rvar"]for g in c["reqs"])
                        kids=c["cmdblocks"]
                        if yes or len(kids)>1:walk(kids[0 if yes else 1])
                    elif c["cmd"]!="cmd_wait":out.append(c)
            walk(q.story(data))
            return out
        for n in range(8):
            f={"W":bool(n&1),"G609":bool(n&1),"G431":bool(n&2),"G429":bool(n&4)}
            steps=trace(ev,f)
            self.assertEqual([r for r in steps if not r.get("code","").startswith(q.CALL)],trace(prior,f))
            self.assertEqual(sum(r["cmd"]=="cmd_itemop" for r in steps),int(not f["G431"] and not f["G429"]))
            self.assertEqual(sum(r["cmd"]=="cmd_memberop" for r in steps),2*int(f["W"]))
            self.assertEqual(sum(r["cmd"]=="cmd_battle1" for r in steps),1)
            self.assertEqual(sum(r==q.beat("end")[0]for r in steps),2)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
