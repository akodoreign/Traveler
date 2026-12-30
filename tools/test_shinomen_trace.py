"""The empty tent, the prior-finished visit, and release controls."""
from pathlib import Path
import re,json,sys,unittest
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=12,G500,G510,G537,G580,G547,G551,G555,G548,G556=1,G558,G559,G579,G584,G561,G562,G563,G564,G565,G566,G567,G582,G1227=64"


def engine(k):
    tag="scratch_"+k
    flags=BASE+(",G568"if k!="early"else"")+(",G573,G583"if k=="prior"else"")
    controls=k in ("prior","early")
    steps=["wait 7426",TRACE,"warp M277 22 18"]
    if not controls:steps+=["until G573 86443","untilmap M273 39511","wait 5489",TRACE,"warp M277 22 18"]
    steps+=["wait 3899",TRACE,"shot "+tag+"_returned","wait 419"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",
        party="P100,P102",lv="74",hidden=True,laptop=True,quiet=True,fast=True,
        extra=[tag,"encinc 0","clock 6.3"],secs=192)
    assert not late
    verify(k)


def verify(k):
    tag="scratch_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",s)
    controls=k in ("prior","early")
    for line in ("A tent at the edge of the Crane lines","A pot of white hair-dye","Scratched into the back","One is enough today.","Sorrow's Path"+'" - complete.'):
        assert s.count(line)==int(not controls),line
    rows=re.findall(r"^\[TENT\] (.+)$",s,re.M)
    assert all(x.endswith(" CP103P100P102")for x in rows)
    fields=[x for x in rows if x.startswith("field ")]
    assert fields[-1]=="field M277 G%s O%d A0 P0 Q0 M1 CP103P100P102"%("0001"if k=="early"else"1111"if k=="prior"else"1110",64 if controls else 223),fields
    if not controls:assert fields[0]=="field M273 G1110 O223 A0 P0 Q0 M1 CP103P100P102"
    names=[]if controls else"tent791 grey1491 cut677 cut2199 north1142 river1863 niece774 enough1283".split()
    if k=="stop":names=names[:3]+["cutaway"]
    shots=[x for x in rows if not x.startswith("field ")]
    assert [x.split()[0]for x in shots]==names,shots
    for i,(key,line)in enumerate(zip(names,shots)):
        if key=="cutaway":assert " A0 P0 Q0 M1 "in line
        else:
            assert " A%d P4 Q1 M0 "%(1 if i<5 else 2)in line,line
            assert (d/(tag+"_"+key+".png")).stat().st_size>4096
    print(tag,len(names),fields[-1],flush=True)


class Tent(unittest.TestCase):
    def test_location(self):
        import shinomen_trace as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M277"]
        clean=a.original(room)
        b=a.body(clean)
        self.assertEqual([b[i]["lvar"]for i in (0,11,12,14)],["G583","G1227","G573","G548"])
        self.assertEqual(b[11]["rvar"],223)
        for _ in range(2):a.stage({"M277":clean})
        self.assertEqual(clean,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
