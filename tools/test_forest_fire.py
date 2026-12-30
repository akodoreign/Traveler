"""Exercise the tea, fight and returned M451 on corresponding fresh and inherited fields."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT,PROJ,SAVE

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
HOT={"tea","single","quiet","alone","late","pending"}
ASH={"rude","left","later","split"}
LOAD={"warm":"campstock_tea","cold":"campstock_rude","repeat":"firewood_tea","gone":"firewood_rude",
      "home":"firewood_single","back":"firewood_left"}
OLD={"ember","coal"}
CASES=sorted(HOT|ASH|set(LOAD)|OLD)

def engine(k):
    assert k in CASES
    flags="G060=12,G1800,G1801,G1363,G1162,G1172,G1170,G434,G1153,G1178,G1179,G1180,G1181,G1183,G1227=177"
    tag="firewood_"+k
    file=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".bin")
    slot=None
    lead="P100"
    party="P101,P102,P103,P104,P105,P106,P107"
    if k in ("single","split"):
        flags=flags.replace("G1801,","")+",G1160=240"
        party="P101,P102,P103"
    if k in ("alone","left","pending"):
        flags=flags.replace("G1178,","").replace("G1227=177","G1227=176")
    if k=="pending":flags+=",G1695"
    if k=="quiet":flags=flags.replace("G434,","")
    if k in ("late","later"):flags+=",G1187,G1227=179"
    args=[tag,"encinc 0","clock 19.55"]
    pos=("M451",48,19)
    bot=["wait 7240"]
    if k in OLD:
        flags+=",G1184,G1227=178,"+("G1185"if k=="ember"else"G1186")
        pos=("M451",58,18)
    if k in LOAD:
        raw=(OUT/LOAD[k]/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Loading",k,LOAD[k],sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        pos=("M903",17,11)
        flags="G000"
        party=""
        args=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        bot=["untilmap M451 54000","wait 7490"]
    bot+=[TRACE,"shot "+tag+"_entry"]
    if k in HOT|ASH:
        bot+=["hold right 1170","until G"+("1185"if k in HOT else"1186")+" 220000","wait 8338"]
    if k=="repeat":
        bot+=["goto 59 19","goto 59 16.8","face 59 14","wait 1112",TRACE,"hold z 71","wait 3310"]
    if k in ("home","back"):
        bot+=["goto 71 19","goto 95 19","hold right 3702","untilmap M452 57000","wait 13440",
              "hold left 3282","untilmap M451 55200","wait 8352"]
    bot+=[TRACE,"shot "+tag+"_state","wait 1220",TRACE,"shot "+tag+"_end"]
    if tag in LOAD.values():
        args+=["wicketsave "+file.as_posix()+" 1"]
        bot+=[SAVE,"wait 917"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,*pos,bot,vars_=flags,lead=lead,party=party,lv="64",hidden=True,laptop=True,
                quiet=True,fast=True,choice="1"if k in ASH else"0",extra=args,secs=280)
        assert not late
        if tag in LOAD.values():
            path=Path(playbot.TOOL)/file
            save=path.read_bytes()
            assert len(save)>1024
            (OUT/tag/"state.bin").write_bytes(save)
            path.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)

def verify(k):
    s=(OUT/("firewood_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r'^\[MAMORU\] (.+)$',s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert "BOT finished"in s and len(rows)==(4 if k=="repeat" else 3)
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR|unavailable",s)
    assert all(" E0 M1 "in row for row in rows)
    assert s.count("[MAMORU-RESET] Q0 A0 ")==len(rows)
    if k in LOAD:assert "LOADSAVE done" in s
    if k in ("home","back"):assert "ARRIVE M452"in s and s.count("ARRIVE M451")>=2
    if k=="repeat":assert " D10 "in rows[1] and "[RT] MSG Mamoru:"in s
    hot=k in HOT|{"warm","repeat","home","ember"}
    guided=k not in ("alone","left","pending","back")
    late=k in ("late","later")
    for row in rows[-2:]:
        assert (" A0 R1 V1 C3 L1 S1 " if hot else " A0 R0 V0 C0 L0 S0 ")in row
        assert (" G"+("110"if hot else"101")+str(int(guided))+" ")in row
        assert (" O179 "if late or k in ("home","back")else" O178 ")in row
    if k in HOT|ASH:
        assert " G000"in rows[0] and " A1 R0 V1 C3 L1 S1 "in rows[0]
        assert s.count("Sit, or don't.")==1
        assert s.count("...Kumo. Old-old Kumo.")==int(guided and not late)
        assert s.count("[FIRE-ACT] witness425 guide ")==int(guided and not late)
        assert s.count("Objective: the glade.")==int(guided and not late)
        assert "Continue to the glade."in s if not guided and not late else "Continue to the glade." not in s
        assert "[FIRE-ACT] branches1040 host "in s
        assert "[FIRE-PROP] branches1040 shade "in s
        if hot:
            assert "Jasmine. From the Unicorn trade."in s and "BOT battle shot"not in s
            assert s.count("Two truths at once.")==int(k!="quiet")
            assert "[FIRE-PROP] pour1152 pot "in s and "[FIRE-PROP] pour1152 cup "in s
            assert "[FIRE-PROP] lean798 eyes "in s
        else:
            assert "Kumo, Kumo, Kumo"in s and s.count("the fire is out and the hermit is gone.")==1
            assert s.count("[FIRE-SPIDER] brood791 ")==3
            assert "[FIRE-OUT] ash704 C0 S0 L0"in s
    else:
        assert "[FIRE-ACT]"not in s and "Sit, or don't."not in s

class TeaAndEmbers(unittest.TestCase):
    def test_room(self):
        import forest_fire as model
        room=json.loads((PROJ/"data/map.json").read_bytes())["M451"]
        before=model.original(room)
        self.assertEqual({k for k,v in before["event"].items() if v!=room["event"][k]},{"#3#","#4#","#5#","#9#"})
        self.assertEqual(room["event"]["#5#"]["reqs0"],model.IDLE)
        for n in ("#3#","#4#"):self.assertEqual(room["event"][n]["reqs0"],model.FIRE)
        for _ in range(2):
            model.stage({"M451":before})
            self.assertEqual(room,before)

if __name__=="__main__":
    for name in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(name)
