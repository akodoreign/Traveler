"""The second ship, group 37 and an uninterrupted journey to the beach."""
from pathlib import Path
import re
import uuid
from hashlib import sha256
import unittest
import json
import sys
from copy import deepcopy
import playbot
from test_garden_night import SAVE, OUT, PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE=("G060=12,G300,G301,G302,G303,G305,G307,G308,G309,G310,G311,G312,G313,G315,G316,G319=1,"
      "G320,G321,G329,G332,G333,G334,G335,G338,G339,G341,G343,G344,G345,G346,G347,G352,G354,G355,"
      "G356,G357,G358,G361,G362,G371,G377,G378,G379,G380,G381,G383,G384,G385,G386,G388,G389,G390,"
      "G391,G392,G393,G394,G1760,G1761,G1762,G1763,G1399=3,G1227=32")
WAIT=["wait 4485",TRACE]
LOAD={"try":"before","second":"low","return":"won","veteran":"old_storm_before"}
SAVED={"before","low","won"}
FAIL={"fall","second"}
WIN={"won","try","veteran","fleet","crew","rear","western","alone"}
ENTER=WIN|FAIL|{"passed"}


def source(k):
    name=LOAD[k]
    return (OUT/(name if name.startswith("old_storm_")else "squall_"+name)/"state.bin").read_bytes()


def engine(k):
    tag="squall_"+k
    path=Path("tmp")/("ocean_"+uuid.uuid4().hex+".bin")
    args=[tag,"encinc 0","wicketsave "+path.as_posix()+" 1"]
    start=("M491",122,35)
    plan=WAIT.copy()
    flags=BASE
    slot=None
    if k in LOAD:
        raw=source(k)
        print("Loading",k,LOAD[k],sha256(raw).hexdigest(),flush=True)
        assert len(raw)>1024
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not(folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        start=("M903",17,11)
        flags="G000"
        with slot.open("xb")as f:f.write(raw)
        plan=["untilmap "+("M225"if k=="return"else"M491")+" 41100",*WAIT]
    else:
        args+=["item I144x1,A119x1","money 107","clock 16.21"]
        if k=="fleet":flags+=",G387"
        if k=="crew":flags+=",G293=14"
        if k=="western":
            flags=flags.replace(",G392","")
            start=("M490",122,35)
        if k=="passed":flags+=",G413,G395"
        if k=="orphan":
            flags+=",G413"
            start=("M224",56,16)
    if k in ENTER:
        plan+=["face 122 31","hold down 1290"]
        if k in FAIL:plan+=["wait 34600",TRACE]
        else:plan+=["untilmap M225 145000","wait 3160",TRACE]
    plan+=["wait 2300",TRACE,"shot "+tag+"_end"]
    if k in SAVED:plan+=[SAVE,"wait 750"]
    try:
        _,late=playbot._launch(tag,*start,plan,vars_=flags,lead="P104"if k in ("alone","rear")else"P101",party="P101"if k=="rear"else"",lv="1"if k in FAIL|{"low"}else"56",
                   hidden=True,laptop=True,quiet=True,fast=True,choice="0"if k in ENTER else"",
                   extra=args,secs=205)
        assert not late
        if k in SAVED:
            p=Path(playbot.TOOL)/path
            raw_save=p.read_bytes()
            assert len(raw_save)>1024
            (OUT/tag/"state.bin").write_bytes(raw_save)
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("squall_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[OCEAN\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert rows and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert s.count("Night. A storm. Waves over the bow")==int(k in WIN|FAIL)
    assert s.count("No, captain. Usually it's worse.")==int(k in WIN)
    if k in WIN|FAIL:
        assert any("M830 G110"in r for r in rows)
        assert not any("M830 G111"in r for r in rows)
    if k in FAIL:
        assert "DEFEATED"in s and "victory bonus:"not in s and "BOT MAP M000"in s
        assert any("M830 G110"in r and " R-"in r for r in rows)
    elif k in WIN|{"return","passed"}:
        assert any("M225 G111"in r for r in rows)
    elif k=="orphan":
        assert "M224 G110" in rows[-1]
    else:assert "M491 G100"in rows[-1]
    if k in LOAD:assert "LOADSAVE done"in s

    stage=re.findall(r"^\[STORM-ACT\] (\w+) ",s,re.M)
    if k in WIN|FAIL:
        for pose in ('coil','point','wave','eyes','sail','bold'):
            assert any(n.startswith(pose)for n in stage),pose
        assert all(" E0"in r and " I1/0 A1"in r for r in rows if " G1"in r)
        assert any("M224 G110"in r for r in rows) or "BOT MAP M224" in s
        assert any("M830 G110"in r and " Z107"in r for r in rows)
        assert all(" Z107"in r for r in rows if "M830 G110"in r and " R1"not in r)
        assert s.count("victory bonus:")==int(k in WIN)
        assert s.count("BOT MAP M830")==1
        if k in WIN:
            for pose in ('scatter','spent','answer','sand'):
                assert any(n.startswith(pose)for n in stage),pose
            result=next(r for r in rows if "M830 G110"in r and " R1"in r)
            assert int(result.split(" Z")[1].split()[0])>107
            assert any("M225 G111"in r and " H4 O32"in r and r.split(" I")[1]==result.split(" I")[1] for r in rows)
        else:
            assert not any("M225"in r or "G111"in r for r in rows)
            assert not any(n.startswith(("scatter","sand"))for n in stage)
    else:assert not stage and "BOT MAP M830"not in s
    if k=="fleet":assert any("M830 G11010"in r for r in rows)

class RisingSea(unittest.TestCase):
    def test_storm(self):
        import yosuke_storm as q
        rooms=json.loads((PROJ/"data/map.json").read_bytes())
        body=q.speech(rooms)
        old=q.unstaged(rooms["M224"]["event"]["#1#"])
        rebuilt={"M224":{"event":{"#1#":old}}}
        raw=deepcopy(q.speech(rebuilt))
        for _ in range(2):
            q.stage(rebuilt)
            self.assertEqual(body,q.speech(rebuilt))
        self.assertEqual(raw[9]["gid"],37)
        self.assertEqual(raw[9]["losefunc"],0)
        self.assertEqual(raw[-1]["dest"]["mapid"],"M225")
        self.assertEqual(raw[0],q.setv("G413"))
        self.assertEqual(raw[13],q.setv("G395"))
        self.assertEqual([c for c in raw if "text"in c],[c for c in body if "text"in c])
        self.assertLess(body.index(q.script("release")[0]),body.index(raw[9]))
        self.assertLess(body.index(raw[9]),body.index(q.script("scatter")[0]))

    def test_raw(self):
        import yosuke_storm as q
        import gen_maps as g
        rooms={"M224":{"event":deepcopy(g.storm_sea()[1].ev)}}
        old=deepcopy(rooms["M224"]["event"]["#1#"])
        for _ in range(2):
            q.stage(rooms)
            self.assertEqual(q.unstaged(rooms["M224"]["event"]["#1#"]),old)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
