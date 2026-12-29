"""Walk to the audience, hear Depura and go to the guest mat."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE


BASE=("G060=12,G300,G301,G302,G303,G305,G307,G308,G309,G310,G311,G312,G313,G315,"
      "G332,G333,G334,G335,G338,G339,G341,G607,G1855,G232=5,G1227=21")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
LOAD={"mat":"gate","return":"mat","resume":"saved","after":"early"}
EXTERIOR={"gate","ordinary","rear","off","reserve","before"}
VISIT={"gate","ordinary","rear"}
VOICES=VISIT|{"resume","early","both"}
TEA={"mat","after","both"}


def engine(k):
    name="corridor_"+k
    who,members,flags,answer="P101","",BASE,""
    mid,x,z="M903",17,11
    slot=None
    path=Path("tmp")/("hall_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0","wicketsave "+path.as_posix()+" 1"]
    if k in LOAD:
        raw=(OUT/("corridor_"+LOAD[k])/"state.bin").read_bytes()
        from hashlib import sha256
        verify(LOAD[k])
        print("Restoring",LOAD[k],sha256(raw).hexdigest(),"before",k,flush=True)
        assert len(raw)>1024
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not(folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        mid,x,z,flags="M903",17,11,"G000"
        with slot.open("xb")as f:f.write(raw)
        where="M206" if k=="resume" else "M207"
        command=["untilmap "+where+" 42200","wait 4070",TRACE,"shot @name_loaded"]
    else:
        if k in ("off","reserve","stranger","rear"):
            who="P104"
            if k=="rear": members="P101"
            if k=="reserve": flags+=",G1160=2"
        args+=["clock 13.3","money 98"]
        if k=="before":flags=flags.replace(",G313","")
        if k not in EXTERIOR:flags+=",G343"
        if k=="inconsistent":flags+=",G316,G1227=22"
        if k=="both":flags+=",G342=0"
        if k=="clear":flags+=",G344,G316,G1227=22"
        command=["wait 1690",TRACE]
        if k in ("gate","off"):
            command+=["warp M205 135 30","untilmap M205 28000","wait 6670",TRACE,"shot @name_ramp",
                      "hold right 1690","pos","wait 1430"]
        elif k in EXTERIOR:
            command+=["warp M206 23 11"]
        elif k=="saved":
            command+=["warp M206 36 15.65","wait 5980",TRACE]
        else:
            command+=["warp M207 22.85 11.1"]
        if k not in VOICES:command+=["wait 5550",TRACE]
    if k=="resume":
        command+=["goto 40 16 5520","wait 520","face 40 20","hold up 1470","untilmap M207 36000",
                  "wait 2290","goto 22.84 11.45 30000"]
    if k in VOICES:
        command+=["until G316 82000","wait 4090",TRACE,"shot @name_corridor"]
    if k in TEA:
        answer="1"
        command+=["goto 40 10.2 8270","wait 476","goto 40 11.3 4800","wait 436",
                  "face 40 14","wait 865",TRACE,"shot @name_mat","hold z 74","wait 4250",TRACE]
    command+=["wait 1370",TRACE,"shot @name_end",SAVE,"wait 910"]

    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name)for s in command],
                vars_=flags,choice=answer,lead=who,party=members,lv="65",
                hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=196)
        assert not late
        p=Path(playbot.TOOL)/path
        assert p.is_file()
        b=p.read_bytes()
        assert len(b)>1024
        (OUT/name/"state.bin").write_bytes(b)
        p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("corridor_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[HALL\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>1 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" E0 M1 U0"in r for r in rows)
    def end(*fields):
        for f in fields:assert f in rows[-1],(f,rows[-1])
    if k in LOAD:assert "LOADSAVE done" in s
    assert s.count("Lord Akodo Goroso's castle stands")==int(k in VISIT)
    assert s.count("The Crane send their Keeper of Honor")==int(k in VISIT)*2
    assert s.count("Sanae is dismissed.")==int(k in VISIT)
    assert s.count("In the corridor: two voices")==int(k in VOICES)
    assert s.count("Depura passes Kakita Rensei")==int(k in VOICES)
    assert s.count("It's useful to be empty.")==int(k in VOICES)
    assert s.count("Objective: the guest room, at the end")==int(k in VOICES)
    if k in VISIT:
        assert "ARRIVE M206"in s and "ARRIVE M207"in s
        for t in ("kneel537","kneel1247","decree257","petition291","refuse267","dismiss579","dismiss1642"):
            assert s.count("[HALL-ACT] "+t+" trav_rensei ")==1,t
    if k in VOICES:
        assert "[HALL-CLOAK] corner525 1 1" in s
        assert "[HALL-CLOAK] pass2208 1 1" in s
        assert "[HALL-CLOAK] ignored291 1 0" in s
        for t in ("corner525","merchant287","sergeant257","poems264","pass430","pass1101",
                  "pass1872","pass2208","pass2847","ignored291","empty267"):
            assert s.count("[HALL-ACT] "+t+" trav_rensei ")==1,t
    if k in VOICES|TEA|{"return","clear"}:
        end("M207 "," G1111 O22 "," Y0 ")
    if k=="rear": end(" C0P1041P101 ")
    if k in ("off","reserve"):
        end("M206 "," G1000 O21 "," C0P104 ")
        if k=="reserve":end(" L2 ")
    if k=="before":end("M206 "," G0000 O21 ")
    if k=="stranger":end("M207 "," G1100 O21 "," C0P104 ")
    if k=="inconsistent":end("M207 "," G1101 O22 ")
    if k=="saved":end("M206 "," G1100 O21 ")
    if k in TEA:
        assert any(" D9 "in x for x in rows)
        assert re.findall(r"^\[RT\] CHOICE (\d+)",s,re.M)==["1"]
        if k=="both":end(" R0 Y0 ")


class Audience(unittest.TestCase):
    def test_rebuild(self):
        import goroso_hall as h
        from hashlib import sha256
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        original=h.before_meeting(maps)
        for mid, key, before in (
                ("M206","#7#","662459dc4228d533cf3ea4503f1809651e63621061ddf5d7a50ca3af6cac406c"),
                ("M207","#5#","9ca4b9b661509f88981f9bb1b7aab031398ef31d751ea35af2d38c9656268683")):
            e=original[mid]["event"][key]
            self.assertEqual(sha256(json.dumps(e,sort_keys=True).encode()).hexdigest(),before)
            p=maps[mid]["event"][key]["page"][1]
            self.assertEqual(p["reqs"],e["page"][1]["reqs"]+[h.flag("G1321"),h.flag("G316",False)])
        h.stage(original)
        h.stage(original)
        for mid, room in original.items():
            self.assertEqual(room,maps[mid])


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
