"""Both real capture branches, old interrupted fights, and the original M220 approach."""
from pathlib import Path
from hashlib import sha256
import json
import re
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

BASE="G060=12,G300,G301,G321,G345,G347,G369,G371,G387,G388,G394,G395,G1227=33"
PINS={"return":"166834db7f60e9154bd017f11d3f660ab45b47faf6975cda8afef58650413497",
      "refusal":"fcbf163f51530c7285db63a00d780089ab289304668bd2e5a8178e772b1ed961"}
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
SHOTS=("ink448 ink1241 ink2547 ink3126 ink3934 taken363 taken721 taken1253 taken2238 "
       "taken2824 taken3581 taken3967 taken4820 taken5502 taken6341 taken7143 taken8587").split()


def engine(k):
    assert k in ("pact","brothers","stop","pledge","refusal","brush")
    win=k in ("pact","brothers","stop")
    tag="binding_"+k
    slot=None
    args=[tag,"encinc 0"]
    if win:
        src="refusal" if k=="brothers" else "return"
        origin=OUT/("squid_"+src)/"state.bin"
        body=origin.read_bytes()
        assert sha256(body).hexdigest()==PINS[src]
        folder=Path(playbot.TOOL)/"savedata"
        slot=next(folder/f"save{n:03d}.bin"for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        mid,x,z,flags="M903",17.,11.,"G000"
        args.append("loadsave "+slot.stem[4:7])
        steps=["untilmap M227 35000","wait 8500","wait 7770",TRACE]
        if src=="return":steps+=["goto 67 24 5600"]
        steps+=[TRACE,"hold right 1980","untilmap M220 167000","wait 21600",TRACE,
                "goto 86 20.3 4560","wait 400","goto 39 20.3 39900","wait 410",
                "goto 39 21.7 5600","wait 900","face 39 24","wait 928",TRACE,
                "hold z 76","until G403 49810","wait 3880"]
        with slot.open("xb") as f:f.write(body)
    else:
        mid,x,z="M227",67.,24.
        flags=BASE+(",G396"if k=="refusal"else ",G396,G397,G398")
        args+=["clock 12.","leave_shrine"]
        steps=["wait 7770",TRACE,"hold right 1980","wait 34920"]
    try:
        steps+=["wait 1234",TRACE,"shot "+tag+"_end","wait 851"]
        _,late=playbot._launch(tag,mid,x,z,steps,vars_=flags,lead="P101",lv="82",hidden=True,
            laptop=True,quiet=True,fast=True,extra=args,secs=420)
        assert not late
    finally:
        if slot:
            assert slot.read_bytes()==origin.read_bytes()==body
            slot.unlink()
    verify(k)


def verify(k):
    tag="binding_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished" in s
    won=k in ("pact","brothers","stop")
    truce=k not in ("brothers","refusal")
    rows=re.findall(r"^\[SQUID\] (M\d+) ([\d.]+) ([\d.]+) (\d+) (\w+) (\d+) O(\d+)$",s,re.M)
    first,last=rows[0],rows[-1]
    assert all(row[4]=="0P101"for row in rows)
    assert first[5]==("10" if truce else "11")
    assert s.count("stat Katsuo the White Brother LV")>=1
    assert ("stat Ryohei the Eldest LV"in s)==(not truce)
    assert s.count("An albino in white robes")==1
    assert s.count("The order was the captain's head")==int(won)
    if won:
        assert "LOADSAVE done" in s and s.count("Back at port.")==1
        for row in rows[-3:-1]:assert (row[0],row[3][3:],row[6])==("M220","110011","34"),row
        assert abs(float(rows[-2][1])-19.5)<.4 and len(rows)>=5
        assert (last[0],last[3][3:],last[6])==("M220","111011","219"),last
        assert ("And the brothers?"in s)==truce
    else:
        assert "[SQUID-INTERRUPT] Flee locked"in s and "FORCE END................ 0"in s
        assert last[0]=="M227" and last[5]==first[5] and last[3][3:]=="000000"
        assert 32<float(last[1])<34.60 and abs(float(last[2])-12)<.5
    traces=[l.split("[SASH] ")[1]for l in s.splitlines()if "[SASH] "in l]
    frames=[l for l in traces if l.split()[0] in SHOTS]
    need=3 if k=="brush"else 15 if k=="stop"else 17 if won else 5
    assert [l.split()[0]for l in frames]==SHOTS[:need],traces
    for i,line in enumerate(frames):
        label=line.split()[0]
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
        assert (" M0 G00 V0"+str(int(not truce))+" U1 A1 " if i<5 else " M0 G10 V00 U1 A2 ") in line,line
        if i>=13:assert " T3 B3 "in line,line
        if i in (2,3,4):assert int(line.split(" I")[1])>=25
    ends=[l for l in traces if l.startswith(("end ","stop "))]
    assert len(ends)==1+int(won)+int(k in ("stop","brush"))
    assert all(" M1 "in l and l.endswith(" U0 A0 P0 T0 B0 I0") for l in ends),ends
    print(tag,need,"poses",last,flush=True)


class Capture(unittest.TestCase):
    def test_guards(self):
        import white_sash as b
        room=json.loads((PROJ/"data/map.json").read_bytes())["M227"]
        old=b.original(room)
        a=b.branch(old)
        self.assertEqual([x[0]["gid"]for x in a[8]["cmdblocks"]],[38,39])
        self.assertEqual([a[i]["lvar"]for i in (0,9,11)],["G414","G400","G401"])
        self.assertEqual(a[-1]["dest"]["mapid"],"M220")
        for _ in range(2):
            b.stage({"M227":old})
            self.assertEqual(old,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
