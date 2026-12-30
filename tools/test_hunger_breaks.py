"""The last battle in the river and both answers to the messenger."""
import re,json,sys,unittest
from pathlib import Path
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=12,G441,G500,G510,G537,G580,G547,G551,G555,G556=2,G558,G548,G559,G579,G584,G561,G562,G563,G564,G565,G566,G567,G1227=64"


def engine(k):
    tag="ravine_"+k
    assert k in ("plain","stop","past")
    steps=["wait 7454",TRACE,"warp M276 103 19","until G568 171000"]
    if k!="past":steps+=["until G573 79000","untilmap M273 35740"]
    steps+=["wait 5107",TRACE,"shot "+tag+"_finish"]
    flags=BASE+(",G582,G568,G573"if k=="past"else"")
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",party="P100,P102",
        lv="74",choice="1"if k=="stop"else"0",hidden=True,laptop=True,quiet=True,fast=True,
        extra=[tag,"encinc 0","clock 6.3"],secs=318)
    assert not late
    verify(k)


def verify(k):
    tag="ravine_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",s)
    for line in ("Matsu Rokuro wades","four hundred years this river","Sorry, Rokuro-san.",
                 "rt_victory.ogg","The possession breaks.","I was so frightened, and","Shizue's report to Toturi"):
        assert s.lower().count(line.lower())==int(k!="past"),line
    rows=re.findall(r"^\[HUNGER\] (.+)$",s,re.M)
    assert rows[-1].startswith("end "+("M276"if k=="past"else"M273")+" G111%d Q0 M1 "%(k=="plain")),rows
    assert rows[-1].endswith(" CP103P100P102")
    marks="alone542 alone3059 roar1365 knees1741 eyes918 first1008 firm836 sorry686 fall705 fall1889 tears977 shore1248".split()
    if k=="stop":marks=marks[:5]+["cuteyes918"]+marks[8:10]+["cutfall1889"]
    if k=="past":marks=[]
    assert [x.split()[0]for x in rows[:-1]]==marks,rows
    for mark,line in zip(marks,rows):
        if mark.startswith("cut"):
            assert " Q0 M1 A0 P0 E0 "in line,line
        else:
            soldiers=5 if mark.startswith("knees")else 2 if mark.startswith(("firm","sorry","shore"))else 1
            dark=not mark.startswith(("fall","tears","shore"))
            assert " Q1 M0 A%d P%d E%d V0 "%(soldiers,21 if mark.startswith("alone")else int(not mark.startswith("shore")),dark)in line,line
            assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    print(tag,len(marks),rows[-1],flush=True)


class Hunger(unittest.TestCase):
    def test_rokuro(self):
        import hunger_breaks as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M276"]
        other=a.body(room)
        if any("riverTable" in c.get("code","")for c in other):
            import river_table
            room=river_table.original(room)
        clean=a.original(room)
        b=a.body(clean)
        self.assertEqual(b[7]["gid"],75)
        self.assertEqual(b[3]["name"],"The Demon")
        self.assertEqual(b[9]["name"],"Matsu Rokuro")
        for _ in range(2):a.stage({"M276":clean})
        self.assertEqual(clean,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
