"""Two saved M218 arrivals, a forced interruption, and the earlier heard report."""
from hashlib import sha256
from pathlib import Path
import json
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
PARENTS={
    "shore":"1aae12f7005faeda0b72bfc4393d4566a99d430c8f3800a3cdd5589214f9696c",
    "loan":"99a5ef35ce877629338cf823e8b66e153dac8ce256002056384a57b21dea229d",
    "cup":"666fb22f3793464c33218773ed3a07671c80b89b2c8d381c03acdbb6dc9ced0e",
}
POSES="witness319 witness1536 witness2646 witness4310 read828 read1986 castle342 castle1453 incomplete971".split()


def engine(k):
    tag="salt_"+k
    src="shore" if k=="stop" else k
    packet=OUT/("shore_old"+src)/"state.bin"
    b=packet.read_bytes()
    assert sha256(b).hexdigest()==PARENTS[src]
    folder=Path(playbot.TOOL)/"savedata"
    slot=next(folder/f"save{n:03d}.bin" for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
    steps=["untilmap M210 35000","wait 8500","wait 7740",TRACE]
    if k=="cup":
        steps+=["goto 124 20 4500","wait 5750"]
    else:
        steps+=["warp M210 125.4 20.4","wait 2460","untilmap M212 100000","wait 1546"]
    steps+=[TRACE,"shot "+tag+"_end","wait 744"]
    with slot.open("xb") as f:f.write(b)
    try:
        _,late=playbot._launch(tag,"M903",17,11,steps,vars_="G000",lead="P101",lv="82",
            hidden=True,laptop=True,quiet=True,fast=True,
            extra=[tag,"encinc 0","loadsave "+slot.stem[4:7]],secs=196)
        assert not late
    finally:
        assert slot.read_bytes()==b==packet.read_bytes()
        slot.unlink()
    verify(k)


def verify(k):
    tag="salt_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished"in s
    rows=[l.split("[SALT] ")[1]for l in s.splitlines()if "[SALT] "in l]
    checks=[l for l in rows if l.startswith("check ")]
    assert len(checks)==2 and all(l.endswith(" E0")for l in rows),rows
    fresh=k!="cup"
    for line in ("Confessions. The most compromised","A Scorpion provocateur","At Goroso's castle. Bayushi Depura.",
                 "Then my report is accurate. Merely incomplete."):
        assert s.count(line)==int(fresh),line
    if not fresh:
        assert rows==checks and all(" M210 G11 "in l for l in rows),rows
        return
    expected=POSES[:5] if k=="stop" else POSES
    shots=[l for l in rows if l.split()[0]in POSES]
    assert [l.split()[0]for l in shots]==expected,rows
    for i,(label,row) in enumerate(zip(expected,shots)):
        assert " M210 G10 "in row and " M0 Q1 "in row,row
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
        if i<2:assert " A1 general "in row and "dawn"in row and "mat"in row,row
        elif i<4:assert " A1 wrestler waste "in row,row
        else:assert " A2 "in row and "heir"in row and "sanae"in row and " signed "in row,row
    released=[l for l in rows if l.startswith(("released ","stopped "))]
    assert len(released)==1+int(k=="stop") and all(" A0 "in l and " M1 Q0 "in l for l in released),released
    assert " M212 G11 T"+str(2 if k=="loan"else 1)+" "in checks[-1],checks
    assert s.count("Meet Goro by the tide stakes")==int(k=="loan")
    assert s.count("Walk with Natsuko to the tide stakes")==int(k!="loan")
    print(tag,len(shots),"poses",checks[-1],flush=True)


class Report(unittest.TestCase):
    def test_exact(self):
        import salt_confession as t
        room=json.loads((PROJ/"data/map.json").read_bytes())["M210"]
        old=t.original(room)
        start=t.branch(old)
        self.assertEqual([c.get("name") for c in start[:4]],["","Doji Sanae","Kakita Rensei","Doji Sanae"])
        self.assertEqual((start[2]["act"],start[2]["emo"]),("think","surprised"))
        self.assertEqual(start[4]["lvar"],"G384")
        self.assertIn("P100",start[5]["code"])
        t.stage({"M210":old})
        self.assertEqual(old,room)
        t.stage({"M210":old})
        self.assertEqual(old,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
