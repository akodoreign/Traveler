"""Hear Stich’Kik, walk up to the stake, release him and double back."""
from copy import deepcopy
from pathlib import Path
import json
import uuid
from hashlib import sha256
import re
import sys
import unittest

import playbot
from test_garden_night import OUT,PROJ,SAVE

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
LOAD={"cut":"request","again":"cut","reenter":"request","after":"reenter","wall":"agree",
      "early":"old","saved":"early","free":"veteran","next":"past","finish":"glade"}
SHOW={"request","agree","early","legacy","glade","veteran","past","oldfriend"}
CHECK={"cut","wall","saved","free","next","finish","after","held"}
FAMILY={"request","cut","again","reenter","after","veteran","free","oldfriend","active","held"}
PASSIVE={"old","again","active","reenter","gone","cleared","done"}
CASES=sorted(SHOW|CHECK|PASSIVE)


def engine(k):
    assert k in CASES
    tag="cave_"+k
    flags="G060=12,G1800,G1801,G1363,G1162,G1172,G1170,G434,G1153,G1227=176"
    lead="P100"
    party="P101,P102,P103,P104,P105,P106,P107"
    if k in FAMILY:flags+=",G051"
    if k in ("veteran","free","gone","cleared"):flags+=",G1184,G1187,G1190,G1227=179"
    if k in ("past","next"):flags+=",G1184,G1227=178"
    if k in ("gone","cleared"):flags+=",G1178"
    if k=="cleared":flags+=",G1197,G1207"
    if k=="legacy":
        flags=flags.replace("G1801,","")+",G1160=240"
        party="P101,P102,P103"
    if k in ("active","oldfriend","held"):party="P101,P102,P122"
    if k in ("active","held"):flags+=",G1695"
    if k=="done":flags+=",G1178,G1227=177"
    slot=None
    file=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".bin")
    loc=("M446",57,19)
    if k in ("agree","glade"):loc=("M446",77,19)
    if k in ("done","active","held","gone","cleared"):loc=("M446",73.33,18.72)
    paths=["wait 8720"]
    args=[tag,"encinc 0","clock 6.05"]
    if k in LOAD:
        verify(LOAD[k])
        raw=(OUT/("cave_"+LOAD[k])/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Loading",k,LOAD[k],sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        loc=("M903",17,11)
        args=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        flags="G000"
        party=""
        paths=["untilmap M446 53100","wait 7831"]
    paths+=[TRACE,"shot "+tag+"_entry"]
    if k in SHOW:
        paths+=["hold left 1180" if k in ("agree","glade") else "hold right 1180",
                "until G1695 67880","wait 3364",TRACE]
    elif k in CHECK:
        if k!="held":
            paths+=["goto 73.5 19.4","goto 73.5 18.88"]
        paths+=["face 73.28 16.5","wait 1051",TRACE,"hold z 75","until G1178 46088","wait 13300",TRACE]
    elif k=="reenter":
        paths+=["goto 89 19","goto 100 22.8","hold right 3270","untilmap M447 48000","wait 8120",TRACE,
                "hold left 3885","untilmap M446 45300","wait 9254",TRACE]
    elif k in ("again","done","gone","cleared"):
        paths+=["goto 68 19","goto 64 19","wait 1262",TRACE]
    elif k=="active":
        paths+=["face 73.28 16.5","wait 895",TRACE]
    paths+=["wait 914",TRACE,"shot "+tag+"_end"]
    if k in LOAD.values():
        args+=["wicketsave "+file.as_posix()+" 1"]
        paths+=[SAVE,"wait 913"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,*loc,paths,vars_=flags,lead=lead,party=party,lv="63",
                hidden=True,laptop=True,quiet=True,fast=True,choice="1"if k in ("agree","oldfriend")else"0",extra=args,secs=154)
        assert not late
        if k in LOAD.values():
            p=Path(playbot.TOOL)/file
            save=p.read_bytes()
            assert len(save)>1024
            (OUT/tag/"state.bin").write_bytes(save)
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("cave_"+k)/"log.txt").read_text(errors="replace")
    data=re.findall(r"^\[CAVE\] read (.+)$",s,re.M)
    print(k,*data,sep="\n",flush=True)
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR|Shinomen stage unavailable|dressing unavailable",s)
    assert "BOT finished"in s and len(data)>=2
    assert all(" E0 M1 U0 A0 "in row for row in data),data
    if k in LOAD:
        assert "LOADSAVE done" in s
        prior=(OUT/("cave_"+LOAD[k])/"log.txt").read_text(errors="replace")
        before=re.findall(r"^\[CAVE\] read (.+)$",prior,re.M)[-1]
        assert before.split(" B")[1].split(" E")[0]==data[0].split(" B")[1].split(" E")[0]
    first,last=data[0],data[-1]
    assert last.startswith("M446 ")
    def actor(tag,n):
        assert "[CAVE-ACT] "+tag+" "+n+" "in s,(tag,n)
    if k in SHOW:
        assert " G00"in first and " G10"in last
        assert s.count("Cut the rope at the stake beside Stich'Kik.")==1 and "Natsuko cuts the rope."not in s
        assert s.count("Scout-who-fights-at-night bring eggs.")==int(k in FAMILY)
        assert s.count("I'm not doing it.")==int(k in ("agree","oldfriend"))
        actor("bound844","guide")
        actor("why422","scout")
        if k in FAMILY:actor("eggs407","squeak")
        if k not in ("veteran","past","legacy"):
            assert "F446 33.00 9.50"in first and "F446 36.64 8.25"in last
    elif k in CHECK:
        assert " G10"in first and " G01"in last and " D3 "in data[-3]
        assert s.count("Natsuko cuts the rope.")==1 and s.count("Glade is there.")==1
        assert s.count("Good-good guide!")==0
        assert s.count("Stich'Kik will go home")==int(k in FAMILY)
        assert s.count("...Dry. Dry cave.")==int(k not in FAMILY)
        late=k in ("next","free")
        goal=178 if k=="next"else 179 if k=="free"else 177
        assert " O"+str(goal)+" "in last and s.count("Objective: through the Shinomen Mori")==int(not late)
        actor("cut318","scout")
        actor("cut903","guide")
        actor("forest822","guide")
        assert "[CAVE-PROP] cut318 knot "in s and "[CAVE-PROP] cut903 loose "in s
        assert "[CAVE-PROP] cut903 knot "not in s
        assert " V00"+str(int(k!="free"))+" "in last
    else:
        assert "[CAVE-ACT]"not in s and "Natsuko cuts the rope."not in s
        assert first.split(" B")[1].split(" E")[0]==last.split(" B")[1].split(" E")[0]
        if k=="reenter":assert "ARRIVE M447"in s and s.count("ARRIVE M446")>=2 and " G10"in last
        if k=="active":assert " D3 "in last and " V100 "in last
        if k in ("gone","cleared"):assert " V000 "in last and "F446 "not in last
        if k=="old":assert " G00"in last


class HearingTheGuide(unittest.TestCase):
    def test_room(self):
        import dry_cave as c
        room=json.loads((PROJ/"data/map.json").read_bytes())["M446"]
        events=room["event"]
        before=c.original(room)
        self.assertEqual([k for k,v in before["event"].items() if v!=events[k]],["#3#","#5#"])
        self.assertEqual(before["event"]["#3#"]["pos"],[74,4,17,1])
        self.assertEqual(events["#3#"]["pos"],[73.28,4,16.5,0])
        self.assertEqual(events["#3#"]["page"][-1]["trigger"],1)
        self.assertEqual(c.intro(events)["reqs"],c.OFFER)
        self.assertEqual(events["#3#"]["page"][-1]["reqs"],c.READY)
        for _ in range(2):
            c.stage({"M446":before})
            self.assertEqual(room,before)

    def test_priorities(self):
        import dry_cave as c
        from itertools import product
        gvar=json.loads((PROJ/"data/gvar.json").read_bytes())
        self.assertIs(gvar[c.PENDING]["defval"],False)
        self.assertEqual(gvar[c.PENDING]["type"],1)
        for mask in product((False,True),repeat=6):
            flags=dict(zip(("G1184","G1187","G1190","G1197",c.PENDING,"G1178"),mask))
            for obj in (0,175,176,177,178,179,200):
                flags["G1227"]=obj
                self.assertEqual(all((flags[x["lvar"]]==x["rvar"]if x["op"]=="=="else flags[x["lvar"]]<=x["rvar"])for x in c.ROAD),
                                 not any(mask[:4]) and obj<=176)
                self.assertEqual(sum(all(flags[x["lvar"]]==x["rvar"]for x in arm)for arm in (c.OFFER,c.READY)),int(not mask[-1]))


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
