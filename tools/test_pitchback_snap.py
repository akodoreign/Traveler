"""Real M495 tar, with prewon pickup, interrupted bite and exhausted pot controls."""
from pathlib import Path
import json
import re
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ
BASE=("G060=12,G300,G301,G302,G303,G309,G310,G312,G313,G321,G329,G332,G333,G334,G335,G338,G339,G341,"
      "G343,G344,G345,G346,G347,G351,G352,G354,G355,G357,G358,G361,G362,G369,G371,G377,G378,G379,"
      "G380,G381,G383,G384,G385,G386,G388,G389,G1242,G1660,G1760,G1227=241")

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
SHOTS="rise622 rise1570 rise1931 rise2160 rise2449 rise3288 rise4679".split()


def engine(k):
    tag="snap_"+k
    assert k in ("bite","stop","old","gone")
    flags=BASE+",G1761"+(",G1766"if k in ("old","gone")else "")+(",G1764"if k=="gone"else "")
    steps=["wait 7418","face 90 48","wait 909",TRACE]
    if k!="gone":steps+=["hold z 69","until G1764 115000","wait 2036",TRACE,"face 90 48","wait 733"]
    steps+=["hold z 64","wait 2774",TRACE,"shot "+tag+"_end","wait 805"]
    _,late=playbot._launch(tag,"M495",90,46,steps,vars_=flags,lead="P101",party="P100",lv="66",
            hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 16.0"],secs=187)
    assert not late
    verify(k)


def verify(k):
    tag="snap_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished" in s
    combat=k in ("bite","stop")
    assert s.count("Two huge jaws close over the tar pot.")==s.count("rt_victory.ogg")==int(combat)
    assert s.count("Dark tar has collected in the pot")==s.count("Got Tree tar.")==int(k!="gone")
    rows=[l.split("[PITCH] ")[1]for l in s.splitlines()if "[PITCH] "in l]
    poses=[l for l in rows if l.startswith("rise")]
    expected=SHOTS if k=="bite"else SHOTS[:3] if k=="stop"else []
    assert [x.split()[0] for x in poses]==expected,rows
    for label,line in zip(expected,poses):
        assert line.endswith(" G100 M0 U1 V0 B1 J1 I0"),line
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
    checks=[l for l in rows if l.startswith("read ")]
    assert len(checks)==2+int(k!="gone")
    assert checks[0].endswith(("V1"if combat else "V0")+" B0 J-1 I0"),checks
    assert all(l.endswith(" G111 M1 U0 V0 B0 "+("J0"if combat else "J-1")+" I"+str(int(k!="gone")))for l in checks[1:]),checks
    clean=[l for l in rows if l.startswith(("stop ","released "))]
    assert len(clean)==int(combat)+int(k=="stop")
    assert all(l.endswith(" G100 M1 U0 V1 B0 J0 I0")for l in clean),clean
    fit=re.findall(r"\[PITCH-FIT\] (.+)",s)
    assert len(fit)==len(poses)
    for data in fit:
        label,f,x,y,z,tx,ty,tz,e=data.split()
        assert e=="E1" and abs(float(x[1:])-46.405)<.001 and abs(float(y)-2.01172)<.001 and abs(float(z)-24.)<.001,data
        assert abs(float(tx[1:])-45.)<.053 and abs(float(tz)-24.)<.01 and float(ty)>2.489,data
        if label=="rise2449":assert abs(float(f)-55.)<.01,data
    print(tag,len(poses),"poses",checks[-1],flush=True)


class Pitchwood(unittest.TestCase):
    def test_pot(self):
        import pitchback_snap as e
        room=json.loads((PROJ/"data/map.json").read_bytes())["M495"]
        before=e.original(room)
        old,fight=before["event"]["#4#"]["page"]
        self.assertEqual(fight["cmdblock"][3:],old["cmdblock"])
        self.assertEqual([g["lvar"]for g in old["reqs"]],["G1761","G1764"])
        self.assertEqual(fight["reqs"][-1],dict(lvar="G1766",op="==",rvar=False))
        self.assertEqual(old["cmdblock"][1]["itemid"],"I577")
        self.assertEqual(before["event"]["#6#"]["mdlid"],"EP2690")
        for _ in range(2):
            e.stage({"M495":before})
            self.assertEqual(room,before)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
