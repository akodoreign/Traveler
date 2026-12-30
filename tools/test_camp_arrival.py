"""The observer arrives once. The party can still save before dusk."""
from pathlib import Path
from hashlib import sha256
import sys,json,re,unittest,uuid
import playbot
from test_garden_night import PROJ,OUT

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G501,G502,G503,G504,G506,G507,G510"


def engine(k):
    tag="camp_"+k
    flags=BASE+",G542,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G1227=55,G1228=41"
    flags+=",G527=2,G528,G544,G535,G536"if k=="ask"else",G527=1,G531,G532,G545"
    at=["warp M273 76 20","wait 2048"]
    slot=None
    pause=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".pause")
    extra=[tag,"encinc 0","clock 15.6"]
    if k=="prior":flags+=",G547,G580,G581,G551,G548,G1227=60"
    if k=="save":extra+=["savepass "+pause.as_posix()]
    steps=["wait 7782",TRACE]+at
    if k=="load":
        verify("save")
        raw=(OUT/("camp_"+"save")/"pause.bin").read_bytes()
        print("Loading",tag,sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        slot=next(folder/f"save{n:03d}.bin"for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        flags="G000"
        extra=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        steps=["untilmap M273 62841","wait 10355"]
    if k!="prior":steps+=["untilmap M274 176789","until G551 49827"]
    steps+=["wait 12479",TRACE,"shot "+tag+"_release","warp M903 27.5 22.5","wait 2611"]+at+["wait 3942",TRACE,"wait 412"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",
            party="",lv="41",hidden=True,laptop=True,quiet=True,fast=True,
            choice="0"if k=="save"else"1",extra=extra,secs=265)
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
    tag="camp_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",s)
    active=k not in ("prior","load")
    for phrase in ("A Lion camp on the east bank.", "An "+chr(34)+"Imperial observer"):
        assert s.count(phrase)==int(active),phrase
    assert s.count("Think the other thing, girl.")==int(active and k!="ask")
    assert s.count("Dusk falls over the camp.")==int(k!="prior")
    rows=re.findall(r"^\[CAMP\] (.+)$",s,re.M)
    fields=[x for x in rows if x.startswith("field ")]
    assert len(fields)==2 and all(" G11%d11 W0 O60 Q0 M1 A0 P0 "%int(k!="ask") in x for x in fields),fields
    if not active:
        assert rows==fields
        return
    names="river1256 bank743 pace649 pace2528 edge479 edge1661 edge3103 calm619 banner867 memory736".split()
    if k!="ask":names+=["counsel674","think498"]
    names+="sit387 sit1414 sit2882 peace791 letters733 smile891".split()
    if k=="stop":names=names[:6]+["cut"]
    if k=="save":names+=["saving"]
    assert [x.split()[0]for x in rows[:-2]]==names,rows
    for mark,line in zip(names,rows):
        if mark=="cut":
            assert " Q0 M1 A0 P0 "in line
        elif mark=="saving":
            assert " G11100 W15 O189 Q0 M1 A0 P0 "in line
        else:
            props=4 if mark.startswith("river")else 0 if mark.startswith("pace")else 2 if mark.startswith("edge")else 1
            cast=0 if props==4 else 1 if props!=1 else 3 if mark.startswith(("sit","peace","letters","smile","counsel","think"))else 2
            assert " W0 O189 Q1 M0 A%d P%d "%(cast,props)in line,line
            assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    print(tag,len(names),fields[-1],flush=True)


class Arrival(unittest.TestCase):
    def test_save(self):
        import camp_arrival as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M273"]
        fresh=a.original(room)
        self.assertEqual(a.body(fresh)[14:],a.body(room)[26:])
        a.stage({"M273":fresh})
        a.stage({"M273":fresh})
        self.assertEqual(fresh,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
