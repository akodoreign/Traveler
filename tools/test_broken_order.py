"""The brazier, both deliveries and saves taken inside the existing prompt."""
from pathlib import Path
from hashlib import sha256
import json
import sys
import re
import unittest
import uuid
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G501,G502,G503,G504,G506,G507,G510,G511,G515,G516,G517,G518,G519,G521,G522,G523,G546,G1227=56"
RESUME={"passload":"pass","askload":"ask"}
PARTY={"pass":"P102,P105,P101","ask":"P100,P107","all":"P101,P102,P104,P105,P106,P107,P100"}


def engine(k):
    tag="order_"+k
    source=RESUME.get(k,k)
    party=PARTY.get(source,"")
    flags=BASE
    args=[tag,"encinc 0","clock 19.5"]
    steps=["wait 8730",TRACE,"face 53 21","wait 773","hold z 72"]
    save=k in RESUME.values()
    pause=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".pause")
    if save:args.append("savepass "+pause.as_posix())
    slot=None
    if k in RESUME:
        verify(source)
        raw=(OUT/("order_"+source)/"pause.bin").read_bytes()
        print("Loading",tag,sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        args=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        flags="G000"
        party=""
        steps=["untilmap M268 64872","wait 16187"]
    elif k!="decline":steps+=["until G525 125160"]
    steps+=["wait 10700",TRACE,"shot "+tag+"_done","wait 568"]
    decisions={"decline":"1","pass":"0,0,0","ask":"0,1,0","all":"0,0,1","stop":"0,1,1","alone":"0,0,1"}
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,"M268",53,19.2,steps,
            vars_=flags,lead="P103",party=party,lv="47",choice=decisions.get(k,""),hidden=True,
            laptop=True,quiet=True,fast=True,extra=args,secs=216)
        assert not late
        if save:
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
    tag="order_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    rows=re.findall(r"^\[ORDER\] (.+)$",s,re.M)
    fields=[x for x in rows if x.startswith("field ")]
    final=fields[-1]
    assert (" K0 Y0.000 A"in final and " Q0 M1 "in final and " W0 "in final),final
    assert (d/(tag+"_done.png")).stat().st_size>4096
    if k=="decline":
        assert " G00 T56 "in final and "The lacquer tube"not in s and len(fields)==len(rows)==2
        return
    source=RESUME.get(k,k)
    ask=source in ("ask","stop")
    assert (" G12 T58 "if ask else " G11 T57 ")in final,final
    assert s.count("Objective: back to Shiro Akodo"if ask else "Objective: the pass, then Kaze-no-Tani")==1
    if k in RESUME:
        assert "Kill these messengers."not in s and rows==fields
        return
    assert len(fields)==2
    assert s.count("Kill these messengers.")==s.count("lifts her mask and kneels.")==1
    assert len(set(x.split(" C")[1].split()[0]for x in rows))==1
    crew=fields[0].split(" C")[1].split()[0]
    speakers=[]
    for who,phrase in zip(["P102","P105","P101","P100","P107"],
            ["Evidence is testimony.","Nobody ever checks rivers","That's the point.","Welcome to my whole life.","rude in letters"]):
        assert s.count(phrase)==int(who in crew),(who,crew)
        if who in crew:speakers.append(who+"575")
    names="seal813 seal1432 seal2421 seal3416 cracked646 read587 read1019 read1626 read2496 order796".split()
    names+=speakers+" path400 path2417 path4926 shrine411 shrine1174 shrine1863 shrine2490".split()
    if k=="stop":names+=["cut"]
    else:names+="shrine3347 shrine4624 hilt831 answer596".split()
    if k in RESUME.values():names.append("saving")
    assert [x.split()[0]for x in rows[1:-1]]==names,rows
    for x in rows[1:-1]:
        key=x.split()[0]
        if key in ("cut","saving"):
            assert " Q0 M1 "in x and " K0 Y0.000 A"in x
            if key=="saving":assert " W2268 "in x
            continue
        assert " Q1 M0 "in x and (d/(tag+"_"+key+".png")).stat().st_size>4096
        if key.startswith(("shrine","hilt","answer","path")):
            assert (" K5 "if key.startswith("path")else" K1 ")in x and x.endswith("Areaderijako")
            if key in ("shrine2490","shrine4624","hilt831"):assert " Y6.720 "in x,x
        else:
            assert " K5 "in x and x.endswith("Areader"+(key[:-3]if key in speakers else"")),x
    road=re.findall(r"^\[ORDER-PATH\] path\d+ X([\d.]+) Z([\d.]+)",s,re.M)
    assert len(road)==3 and float(road[0][0])<27.35 and 30.7<float(road[1][0])<31.5
    assert [float(v)for v in road[2]]==[35.696,9.719]
    print(tag,len(rows),crew,final,flush=True)


class Waystation(unittest.TestCase):
    def test_untouched_prompt(self):
        import broken_order as m
        room=json.loads((PROJ/"data/map.json").read_bytes())["M268"]
        before=m.original(room)
        self.assertEqual(room["event"]["#5#"],before["event"]["#5#"])
        self.assertEqual(m.body(room)[-6:],m.body(before)[-6:])
        self.assertEqual(m.body(before)[25]["code"],'::rpgvar["G1398"] = 2268;')
        m.stage({"M268":before})
        m.stage({"M268":before})
        self.assertEqual(before,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
