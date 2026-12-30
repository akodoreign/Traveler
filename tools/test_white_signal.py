"""Three confirmations behind the real archer fight and a no-replay check."""
import json,re,sys,unittest
from pathlib import Path
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G555,G558,G579,G584,G559,G561,G562,G563,G1227=61"
ROWS={"bows":1,"heard":2,"fan":3,"stop":3,"prior":3}


def engine(k):
    tag="falconry_"+k
    route=ROWS[k]
    flags=BASE+",G556="+str(route)+(",G564"if k=="prior"else"")
    flags+=(",G1235"if route==1 else",G505=1"if route==2 else"")
    visit=["warp M276 70 19","until G564 19500","untilmap M276 164111","wait 3128",TRACE]
    steps=["wait 7124",TRACE]+visit+["shot "+tag+"_clear","warp M903 27.5 22.5","wait 3251"]+visit+["wait 682"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P130"if route==3 else"P103",
        party="P102,P107",lv="70",hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 6.0"],secs=263)
    assert not late
    verify(k)


def verify(k):
    tag="falconry_"+k
    s=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",s)
    route=ROWS[k];active=k!="prior"
    for line,yes in (("Arrows out of the mist",active),("Formation! Shields high!",active and route!=3),
                     ("bowing to every spear",active and route==1),("three notes.",active and route==2),
                     ("a white fan is raised",active and route==3),("rt_victory.ogg",active)):
        assert s.count(line)==int(yes),line
    rows=re.findall(r"^\[MIST\] (.+)$",s,re.M)
    fields=[x for x in rows if x.startswith("field ")]
    assert len(fields)==2 and all(" G%d110 Q0 M1 A0 P0 F0 "%route in line for line in fields),fields
    assert all(line.endswith(" CP130P102P107"if route==3 else" CP103P102P107")for line in rows)
    if not active:
        assert rows==fields
        return
    names="loose651 loose1023 rain999 rain1676 rain2195 high744".split()
    if route==1:names+="spears615 spears1527 spears3211 spears4003 spears6414".split()
    elif route==2:names+=["whistle1488"]
    else:names+=["fan723","fan1432","fan2813"]
    if k=="stop":names=names[:3]+["cutrain999","fan723","fan1432","cutfan1432"]
    assert [x.split()[0]for x in rows[:-2]]==names,rows
    for mark,r in zip(names,rows):
        if mark.startswith("cut"):
            assert " Q0 M1 A0 P0 F0 "in r
            continue
        a,p=(3,20)if mark.startswith("loose")else(4,20)if mark.startswith("spears")else(0,21)if mark.startswith("whistle")else(1,21)if mark.startswith("fan")else(1,24)
        assert " Q1 M0 A%d P%d F%d "%(a,p,mark.startswith("fan"))in r,r
        assert (OUT/tag/(tag+"_"+mark+".png")).stat().st_size>4096
        if mark in ("spears1527","spears4003","spears6414"):assert " Rrt_magonojo"in r,r
        if mark=="fan2813":assert " Y3.41700 "in r,r
        if mark=="rain2195":assert " X35.59800 "in r,r
    print(tag,len(names),fields[-1],flush=True)


class Signals(unittest.TestCase):
    def test_cues(self):
        import white_signal as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M276"]
        clean=a.original(room)
        b=a.body(clean)
        self.assertEqual(b[3]["gid"],72)
        self.assertEqual([u["reqs"][0]["rvar"]for u in b[4:]],[1,2,3])
        self.assertEqual(b[5]["cmdblocks"][0][0]["name"],"")
        for _ in range(2):a.stage({"M276":clean})
        self.assertEqual(clean,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
