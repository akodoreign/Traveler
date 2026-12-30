"""After the fifth engagement, restore the messenger before opening the original save."""
from pathlib import Path
from hashlib import sha256
import re,json,sys,uuid,unittest
import playbot
from test_garden_night import OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G552,G553,G555,G558,G579,G584,G559,G561,G562,G563,G564,G565,G1228=41,G499"


def engine(k):
    tag="chill_"+k
    route=1 if k=="order"else 3
    flags=BASE+",G556="+str(route)+(",G566,G567,G1227=64"if k=="prior"else",G1227=61")
    if k in ("save","order"):flags+=",G532"
    if k=="order":flags+=",G548"
    extra=[tag,"encinc 0","clock 6.0"]
    steps=["wait 7104",TRACE,"warp M276 94 19","untilmap M276 19461"]
    slot=None
    pause=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".pause")
    if k=="save":extra+=["savepass "+pause.as_posix()]
    if k=="load":
        raw=(OUT/("chill_"+"save")/"pause.bin").read_bytes()
        print("Loading",tag,sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        slot=next(folder/f"save{n:03d}.bin"for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        flags="G000"
        extra=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        steps=[TRACE]
    steps+=["until G567 176340","untilmap M276 83221","wait 4533",TRACE,
            "shot "+tag+"_release","wait 416"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103"if k in ("order","prior","load")else"P130",
            hidden=True,laptop=True,quiet=True,fast=True,choice="0"if k=="save"else"1",extra=extra,secs=268)
        assert not late
        if k=="save":
            src=Path(playbot.TOOL)/pause
            raw=src.read_bytes()
            assert len(raw)>1024
            with (OUT/tag/"pause.bin").open("xb")as f:f.write(raw)
            src.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    tag="chill_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",s)
    active=k not in ("prior","load")
    returning=active and k!="order"
    route=1 if k=="order"else 3
    for line,yes in (("A cold comes off",active),("It's only fear",returning),
                     ("Fear is a rumour",k=="order"),("the mist lifts.",active),
                     ("answer in her sleeve",returning),("rt_victory.ogg",active),
                     ("Objective: Rokuro, in the middle",k!="prior"),("Resume scene 1064 on M276 after save",k=="load")):
        assert s.count(line)==int(yes),line
    rows=re.findall(r"^\[CHILL\] (.+)$",s,re.M)
    assert "field M276 G%d110%d W0 O64 A0 P0 Q0 M1 CP103"%(route,k in ("save","load","order"))==rows[-1],rows
    assert sum(x.startswith("saving ")for x in rows)==int(k=="save")
    if k=="save":assert "saving M276 G31101 W1064 O61 A0 P0 Q0 M1 CP103"in rows
    shots=[x for x in rows if not x.startswith(("saving ","field "))]
    expect="dread507 dread1584 dread3328 hold687 lift731 lift2279".split()if active else[]
    if returning:
        expect+=["answer634","answer2306"]
        expect+=["cut"]if k=="stop"else["answer4148","answer5516","answer6352"]
    assert [x.split()[0]for x in shots]==expect,shots
    for key,line in zip(expect,shots):
        assert line.endswith(" CP130"if returning else" CP103")
        if key=="cut":assert " A0 P0 Q0 M1 "in line
        else:
            a,p=(3,20)if key.startswith("dread")else(1,20)if key.startswith("hold")else(0,20)if key.startswith("lift")else(1,22)
            assert " A%d P%d Q1 M0 "%(a,p)in line,line
            assert (d/(tag+"_"+key+".png")).stat().st_size>4096
    print(tag,len(shots),rows[-1],flush=True)


class Fifth(unittest.TestCase):
    def test_fifth(self):
        import fifth_wave as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M276"]
        clean=a.original(room)
        b=a.body(clean)
        self.assertEqual(b[3]["gid"],74)
        self.assertEqual([b[i]["cmd"]for i in range(7,10)],["cmd_script","cmd_choices","cmd_script"])
        self.assertIn("1064",b[7]["code"])
        for _ in range(2):a.stage({"M276":clean})
        self.assertEqual(clean,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
