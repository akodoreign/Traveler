"""The letter, two bows, the shrine and a real return on either side of the promise."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE


BASE = ("G060=12,G300,G301,G302,G303,G305,G307,G308,G309,G310,G311,G312,G313,G315,"
        "G316,G329,G332,G333,G334,G335,G338,G339,G341,G343,G344,G345,G320,G1227=213")
TRACE = "evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CUES = {"burial":1, "plank":2, "swept":3, "name":4, "rear":4}
WALK = {"with": "pause", "return": "with", "back": "pause3", "after": "back"}
FIRST = set(CUES)|{"with","back"}


def engine(k):
    name="cedar_"+k
    who,members,flags,answer="P101","",BASE,""
    x,z=89.5,22
    slot=None
    path=Path("tmp")/("letter_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0","wicketsave "+path.as_posix()+" 1"]
    if k in WALK:
        raw=(OUT/("cedar_"+WALK[k])/"state.bin").read_bytes()
        assert len(raw)>1024
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not(folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        mid,x,z,flags="M903",17,11,"G000"
        with slot.open("xb")as f:f.write(raw)
        command=["untilmap M205 35000","wait 5100"]
    else:
        if k in ("guest","late"):
            who="P104"
            flags+=",G1160=2"
        elif k in ("rear","shrine"):
            who,members="P104","P101"
        mid="M205"
        if k in ("shrine","alone"):
            x,z,answer=88,21,"1"
        args+=["clock 22.5","money 70"]
        if k!="early":flags+=",G321,G1242"
        if k in ("late","old"):flags+=",G1670"
        flags+=",G319="+str(CUES.get(k,3 if k=="pause3"else 4))
        command=["wait 7220"]
    command+=["face 88 23","wait 993",TRACE,"shot @name_visit"]
    if k not in ("pause","pause3"):
        command+=["hold z 96","wait "+("18300" if k in FIRST else"3980"),TRACE]
        if k in FIRST:
            command+=["face 88 23","wait 633","hold z 145","wait 3450",TRACE]
    command+=["wait 1500",TRACE,"shot @name_end",SAVE,"wait 830"]
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name)for s in command],
                vars_=flags,choice=answer,lead=who,party=members,lv="65",
                hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=124)
        assert not late
        p=Path(playbot.TOOL)/path
        assert p.is_file()
        b=p.read_bytes()
        assert len(b)>1024
        (OUT/name/"state.bin").write_bytes(b)
        p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("cedar_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[CEDAR\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>1 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    r=CUES.get(k,3 if k in ("pause3","back","after")else 4)
    shape=("0000000000" if k=="early"else {1:"111000",2:"111000",3:"110100",4:"110011"}[r]+"0000")
    assert all(" G%d V%s "%(r,shape)in row and " M1 E0 U0 Z70"in row for row in rows)
    assert ("LOADSAVE done"in s)==(k in WALK)
    for cue in ["Inside the inro, folded small","He spelled my school wrong","I noticed, Sariko-san."]:
        assert s.count(cue)==int(k in FIRST)
    assert s.count("He buried the name.")==int(k in FIRST and r==4)
    assert s.count("Sariko has swept a place for one")==int(k in FIRST and r==3)
    assert s.count("Not Kakita. Just Morishu.")==int(k in FIRST and r<3)
    if k in FIRST:
        assert " D128 F101 "in rows[0]
        assert " F111 "in rows[-1]
        assert s.count("Come back in the rice season, Kakita-san.")==1
        for cue in ("cedar741","lacquer1120","unfold811","writing555","bow409","bow1419"):
            assert s.count("[CEDAR-ACT] "+cue+" trav_rensei ")==1,cue
        assert s.count("[CEDAR-ACT] paddy602 side_morishu ")==int(r==4)
    elif k in ("guest","late"):
        assert " C0P104 B2 "in rows[-1]
        assert s.count("If you see young Kakita Rensei")==int(k=="guest")
        assert s.count("Come back in the rice season. The cedar")==int(k=="late")
        assert (" F110 " in rows[-1])==(k=="late")
    elif k in ("return","after","old"):
        assert " F111 "in rows[-1] and s.count("Come back in the rice season, Kakita-san.")==1
    elif k in ("shrine","alone"):
        assert " D15 " in rows[0] and " F101 " in rows[-1]
        assert s.count("Somewhere a child is laughing")==1
    elif k=="early":
        assert all(" F001 "in row for row in rows)
        assert " D128 " not in s
    else:
        assert k in ("pause","pause3") and " D128 F101 "in rows[-1]

class Cedar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events=json.loads((PROJ/"data/map.json").read_bytes())["M205"]["event"]
        cls.cedar=cls.events["#128#"]
        cls.candle=cls.events["#129#"]

    def test_three_memories(self):
        import sariko_cedar as cedar
        story=self.cedar["page"][0]["cmdblock"]
        old=cedar.authored(story)
        self.assertEqual(cedar.decorate(old),story)
        self.assertEqual(story[-1]["lvar"],"G1670")
        self.assertEqual(story[-2]["code"],"::rpgstage.searchpush = 0;")
        self.assertEqual(story[-4]["act"],"rei_full")
        self.assertEqual(story[-4]["emo"],"worried")
        self.assertTrue(story[-4]["zoom"])
        self.assertEqual(story[2]["cmdblocks"][1][0]["cmdblocks"][1][3:5],cedar.beat("paddy",1430))
        self.assertEqual(str(story).count('sarikoBeat("paddy")'),1)
        self.assertNotIn("cmd_itemop",str(story))
        broken=deepcopy(story)
        broken[1]["time"]=0
        self.assertRaises(ValueError,cedar.authored,broken)

    def test_retained(self):
        for event,id,x,z in ((self.cedar,"EP466",88,23),(self.candle,"EP220",90,25)):
            self.assertEqual(event["mdlid"],id)
            self.assertEqual(event["pos"][:3],[x,4,z])
            self.assertEqual(event["reqs0"],[dict(lvar="G321",op="==",rvar=True)])
        self.assertEqual(self.candle["page"][0]["cmdblock"],[])
        self.assertEqual(self.events["#15#"]["page"][0]["cmdblock"][-1]["code"],"::rpgstage.searchpush = 0;")
        self.assertNotIn("sarikoBeat",str(self.cedar["page"][1:]))
        self.assertEqual(self.cedar["page"][2]["reqs"][0],dict(lvar="G1321",op="==",rvar=False))

if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
