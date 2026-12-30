"""The dispatch is handed over once, before either answer at the original save point."""
from pathlib import Path
from hashlib import sha256
import sys,json,re,unittest,uuid
import playbot
from test_garden_night import PROJ,OUT

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G501,G502,G503,G504,G506,G507,G510"


def engine(k):
    tag="tube_"+k
    flags=BASE
    at=["warp M514 37 32","wait 2048"]
    slot=None
    pause=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".pause")
    extra=[tag,"encinc 0","clock 11.6"]
    if k=="prior":flags+=",G542,G519,G1227=53"
    if k=="save":extra+=["savepass "+pause.as_posix()]
    steps=["wait 7782",TRACE]+at
    if k=="load":
        verify("save")
        raw=(OUT/("tube_"+"save")/"pause.bin").read_bytes()
        print("Loading",tag,sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        slot=next(folder/f"save{n:03d}.bin"for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        flags="G000"
        extra=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        steps=["untilmap M514 62834","wait 10355"]
    elif k!="prior":steps+=["until G519 116789"]
    steps+=["wait 12479",TRACE,"shot "+tag+"_release","warp M903 27.5 22.5","wait 2611"]+at+["wait 3942",TRACE,"wait 412"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",
            party="",lv="34",hidden=True,laptop=True,quiet=True,fast=True,
            choice="0"if k=="save"else"1",extra=extra,secs=219)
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
    tag="tube_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",s)
    active=k not in ("prior","load")
    for phrase in ("The screen slides shut.","A Rank 1 messenger.","Got the Lacquered Tube."):
        assert s.count(phrase)==int(active),phrase
    assert s.count("Objective: Kaze-no-Tani")==int(k!="prior")
    rows=re.findall(r"^\[TUBE\] (.+)$",s,re.M)
    fields=[x for x in rows if x.startswith("field ")]
    assert len(fields)==2 and all(" G11 W0 O53 Q0 M1 A0 P0 I%d "%int(k!="prior")in x for x in fields),fields
    if not active:
        assert rows==fields
        return
    names="offer235 offer2991 chief596 take736 take1426 accept1156 close345 close831 close1484 seal1297 look717 why849".split()
    if k=="stop":names[8:]=["cut"]
    if k=="save":names+=["saving"]
    assert [x.split()[0]for x in rows[:-2]]==names,rows
    for mark,line in zip(names,rows):
        if mark=="cut":
            assert " Q0 M1 A0 P0 I0 "in line
        elif mark=="saving":
            assert " G11 W1053 O188 Q0 M1 A0 P0 I1 "in line
        else:
            assert " G10 W0 O188 Q1 M0 A%d P3 I0 "%(1 if mark.startswith(("seal","look","why"))else 2)in line,line
            assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    assert float(rows[0].split(" C")[1])-float(rows[1].split(" C")[1])>.34
    rows=[x.split(" C")[0]for x in rows]
    assert float(rows[1].split(" X")[1].split()[0])>float(rows[0].split(" X")[1].split()[0])+.07
    assert float(rows[7].split(" D")[1])<float(rows[6].split(" D")[1])-.14
    if k!="stop":assert abs(float(rows[8].split(" D")[1])-.9136)<.001
    print(tag,len(names),fields[-1],flush=True)


class Audience(unittest.TestCase):
    def test_save(self):
        import sealed_audience as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M514"]
        fresh=a.original(room)
        self.assertEqual(a.body(fresh)[16:19],a.body(room)[25:28])
        a.stage({"M514":fresh})
        a.stage({"M514":fresh})
        self.assertEqual(fresh,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
