"""A loan that survives to the ford, a messenger who already left and a full crew."""
import json,re,sys,unittest
from pathlib import Path
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=12,G441,G500,G510,G537,G580,G547,G551,G555,G548,G559,G579,G561,G562,G563,G564,G565,G566,G567,G1227=64"
CREW={"loan":"P100,P102,P132","full":"P100,P101,P102,P105,P106,P107,P132","permanent":"P101,P104","away":"P132","stop":"P101,P104"}


def engine(k):
    tag="truce_"+k
    steps=["wait 7510",TRACE]
    flags=BASE
    if k=="loan":
        steps+=["warp M275 54 21","until G558 131099","wait 4385",TRACE]
        flags+=",G1235,G505=1"
    else:
        flags+=",G558,G584"+(",G1235,G556=1"if k=="away"else",G556=2,G505=1,G1363")
    if k!="away":flags+=",G571,G1238"
    steps+=["warp M276 103 19","until G568 228047","until G573 102557","untilmap M273 49002",
            "wait 5122",TRACE,"shot "+tag+"_finish"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",party=CREW[k],
        lv="74",choice="1,0"if k=="loan"else"1"if k=="away"else"0",hidden=True,laptop=True,quiet=True,fast=True,
        extra=[tag,"encinc 0","clock 6.3"],secs=467)
    assert not late
    verify(k)


def verify(k):
    tag="truce_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",s)
    proof=k not in ("full","away")
    home=k in ("away","loan")
    for line,yes in (("Matsu Rokuro wades",True),("rt_victory.ogg",True),("the real letters",True),
                     ("a charred crate lid",k!="away"),("the Phoenix have been supplying",proof),
                     ("Kakita Rensei bows to the Lion",home),("crossover: P101 leaves",k=="loan"),
                     ("crossover: P104 leaves",k=="loan"),("Shizue's report to Toturi",True),
                     ("This won't be the last time, Akodo",True)):
        assert s.count(line)==int(yes),line
    rows=re.findall(r"^\[TREATY\] (.+)$",s,re.M)
    orig="P103"+CREW[k].replace(",","")
    assert rows[-1]=="field M273 G111%d%d X00 Q0 M1 A0 P0 O223 C%s"%(k!="away",proof,orig),rows[-1]
    assert any("field M275"in x and " X10 "in x and x.endswith(orig+"P101")for x in rows)==(k=="loan")
    marks="letters584 letters2489 crane774 lord933".split()
    if k!="away":marks+="lid593 lid2134 lid3538".split()
    if proof:marks+="evidence742 phoenix835 peace971".split()
    if home:marks+="farewell727 farewell2629".split()
    marks+="dispatch721 dispatch2258 recall474 recall2376 recall3552 smile845 part862".split()
    if k=="stop":marks=marks[:2]+["cutletters2489"]+marks[4:-2]+["cutrecall3552"]
    shots=[x for x in rows if not x.startswith("field ")]
    assert [x.split()[0]for x in shots]==marks,shots
    for key,x in zip(marks,shots):
        if key.startswith("cut"):
            assert " Q0 M1 A0 P0 "in x
            continue
        a,p=(6,3)if key.startswith("letters")else(2,3)if key.startswith(("crane","lord"))else(3,4)if key.startswith(("lid","evidence","phoenix","peace"))else(2,0)if key.startswith(("farewell","dispatch"))else(2,1)
        assert " Q1 M0 A%d P%d "%(a,p)in x,x
        assert (d/(tag+"_"+key+".png")).stat().st_size>4096
    print(tag,len(marks),rows[-1],flush=True)


class Treaty(unittest.TestCase):
    def test_restore(self):
        import river_table as a,hunger_breaks as b
        room=json.loads((PROJ/"data/map.json").read_bytes())["M276"]
        clean=a.original(room)
        src=b.body(b.original(clean))
        self.assertEqual(src[11]["name"],"")
        self.assertEqual(src[14]["reqs"][1]["lvar"],"G571")
        self.assertEqual(src[17]["cmd"],"cmd_script")
        self.assertEqual(src[21]["cmd"],"cmd_choices")
        self.assertEqual(src[25]["lvar"],"G568")
        for _ in range(2):a.stage({"M276":clean})
        self.assertEqual(clean,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
