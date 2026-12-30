"""Cover both commands and the post-victory return, including a mid-push cut."""
import json,re,sys,unittest
from pathlib import Path
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G555,G558,G579,G584,G559,G561,G562,G563,G564,G1227=61"
ROWS={"river":1,"orders":3,"stop":3,"prior":3}


def engine(k):
    tag="spars_"+k
    route=ROWS[k]
    flags=BASE+",G556="+str(route)+(",G565"if k=="prior"else"")
    visit=["warp M276 82 19","until G565 19500","untilmap M276 164111","wait 3128",TRACE]
    steps=["wait 7124",TRACE]+visit+["shot "+tag+"_clear","warp M903 27.5 22.5","wait 3251"]+visit+["wait 682"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P130"if route==3 else"P103",
        party="P102,P107",lv="70",hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 6.0"],secs=263)
    assert not late
    verify(k)


def verify(k):
    tag="spars_"+k
    s=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",s)
    route=ROWS[k];active=k!="prior"
    for line,yes in (("Timbers drift down",active),("push the timbers",active and route!=3),
                     ("into the river with it",active and route==3),("rt_victory.ogg",active)):
        assert s.count(line)==int(yes),line
    rows=re.findall(r"^\[SPARS\] (.+)$",s,re.M)
    fields=[x for x in rows if x.startswith("field ")]
    assert len(fields)==2 and all(" G%d110 Q0 M1 A0 P0 L0 "%route in x for x in fields),fields
    assert all(x.endswith(" CP130P102P107"if route==3 else" CP103P102P107")for x in rows)
    if not active:
        assert rows==fields
        return
    names="blaze1104 float526 float1450 float2502 order817 push434 push1257 push2177 push2661".split()
    if k=="stop":names=names[:7]+["cutpush1257"]
    assert [x.split()[0]for x in rows[:-2]]==names,rows
    for mark,r in zip(names,rows):
        if mark.startswith("cut"):
            assert " Q0 M1 A0 P0 L0 "in r
            continue
        a,p=(2,32+int(not mark.startswith("order")and mark!="push434"))if mark.startswith(("order","push"))else(0,31)
        assert " Q1 M0 A%d P%d L1 "%(a,p)in r,r
        assert (OUT/tag/(tag+"_"+mark+".png")).stat().st_size>4096
        if a:
            z,v=map(float,re.search(r" Z([\d.]+) S([\d.]+)",r).groups())
            if mark=="push2661":assert v-z>.35
            elif mark!="push2177":assert abs(v-z)<.0001
    print(tag,len(names),fields[-1],flush=True)


class Spars(unittest.TestCase):
    def test_cues(self):
        import burning_spars as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M276"]
        clean=a.original(room)
        b=a.body(clean)
        self.assertEqual(b[3]["gid"],73)
        self.assertEqual(b[2]["reqs"][0]["rvar"],3)
        for _ in range(2):a.stage({"M276":clean})
        self.assertEqual(clean,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
