"""Run in memory by default. --engine road rapid retry for the short native checks."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import hiruma_home as scene

ROOT=Path(__file__).resolve().parents[1]
PROJ=ROOT/"_tools/rpgcobo-tool/project"
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
ROAD="gate711 open754 open1689 open2713 open3862 years691 bones374 bones1690 right1248 finish939".split()
KEEP="scattered690 names614 names1737 names3480 names5194 names6920 bow803 warm1228".split()
HALL="dais815 sweet641 still778 champion1193 stand566".split()
WIN=("ash480 ash1510 ash2928 guard845 turn407 turn1823 turn2650 turn3718 file848 kept236 "
     "draw611 draw2822 draw4001 draw5186 draw6350 draw7218 draw7727 father1393 home990").split()
CHECK=["wait 3120","face 48 32","wait 855","hold z 105"]
MID=["wait 2260",TRACE]
FULL=("eight","gather","rematch","return")


def engine(k):
    import playbot
    assert k in ("road","stop","prior","hall","loss","retry","rapid","ashstop",*FULL)
    tag="heir_"+k
    flags="G060=12,G1207,G1801,G1215"
    if k in FULL:flags+=",G1162=1"
    steps=["wait 6314",TRACE]
    if k in ("road","stop","prior","gather"):
        if k=="prior":flags+=",G1216,G1219"
        steps+=["warp M461 10 24","wait 3022","until G1216 22800","untilmap M461 40220",*MID,
                "warp M462 48 30.8",*CHECK,"wait 1704","until G1219 31500","untilmap M462 30550",*MID]
        if k=="road":
            steps+=["warp M461 10 24","wait 3819",TRACE,"warp M462 48 30.8",*CHECK,"wait 2651",TRACE]
    else:
        flags+=",G1216,G1219"
        if k in ("retry","rematch"):
            flags+=",G1217"
            steps+=["warp M463 40 28","wait 3317","face 40 29","wait 914","hold z 112"]
        else:
            steps+=["warp M463 38 11","until G1217 20700"]
        # untilmap requires no active event, so observe M808 via ARRIVE.
        # The outer M463 event stays live until its own result line finishes.
        steps+=["wait 4248"]
        if k not in ("loss","eight"):steps+=["until G1218 369000"]
        steps+=["untilmap M463 402000",*MID]
    steps+=["shot "+tag+"_return","wait 620"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P100",
            party="" if k=="loss" or k in FULL else "P107,P102",lv="75" if k in FULL else "1" if k=="loss" else "99",
            quiet=True,fast=True,hidden=True,laptop=True,secs=562,
            extra=[tag,"clock 11.5","encinc 0"]+(["tank"] if k=="hall" else []))
    assert not late
    verify(k)


def verify(k):
    tag="heir_"+k
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"EventRunner ERROR|Exception in thread|AN ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",log)
    rows=re.findall(r"^\[HEIR\] (.+)$",log,re.M)
    assert rows,tag
    fields=[x for x in rows if x.startswith("field ")]
    released=[x for x in rows if x.startswith("released ")]
    assert all(" A0 P0 Q0 M1 " in x for x in fields+released)
    party="P100P101P102P103P104P105P106P107" if k in FULL else "P100" if k=="loss" else "P100P107P102"
    assert all(x.endswith(" C"+party) for x in rows)
    if k in FULL:
        assert "party A P100,P101,P102,P103,P104,P105,P106,P107 | B " in log
        assert not any("tank" in x for x in log.splitlines() if "[RT] arg " in x)
        shot={"gather":"gate711","rematch":"again712"}.get(k,"dais815")
        assert any(x.startswith(shot+" ") and (" A8 " if k=="gather" else " A9 ") in x for x in rows),rows[0]
    assert log.count("[HEIR-PROBE]")==int(k in ("rapid","retry","ashstop","rematch"))
    if k in ("road","stop","prior","gather"):
        assert len(fields)==(4 if k=="road" else 2)
        assert all((" K1 " in x)==(" M462 " in x) for x in fields)
        assert log.count("Thirty years of work.")==int(k!="prior")
        assert log.count("It takes a long time.")==int(k!="prior")
        assert log.count("The Hiruma tablets stand in their rows again.")==int(k in ("road","prior"))
        expected=[] if k=="prior" else ROAD[:3]+KEEP[:4] if k=="stop" else ROAD+KEEP
        assert "G1100" in fields[-1]
    else:
        assert len(fields)==1
        assert log.count("[RT] ARRIVE M808")==int(k in ("hall","eight","loss","return"))
        if k=="return":assert log.count("[RT] reunion M808 X172 E606")==1
        assert log.count("Got the Hare Sword.")==int(k!="loss")
        assert log.count("You brought a map.")==int(k not in ("retry","rematch"))
        assert log.count("It leads home.")==int(k!="loss")
        assert ("G1110" if k=="loss" else "G1111") in fields[-1]
        expected=(["again712"] if k in ("retry","rematch") else HALL)+(
            ["laugh861"] if k=="loss" else WIN[:2] if k=="ashstop" else WIN)
    assert len(released)==(2 if k=="stop" else int(k=="ashstop"))
    actual=[x.split()[0] for x in rows if x not in fields+released]
    assert expected==actual,(expected,actual)
    for name in actual:
        assert (folder/(tag+"_"+name+".png")).stat().st_size>4096,name
    print(tag,len(actual),fields[-1],flush=True)


class Home(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        world=json.loads((PROJ/"data/map.json").read_bytes())
        cls.old={k:scene.original(world[k],k) for k in scene.ROOMS}
        cls.new=deepcopy(cls.old)
        scene.stage(cls.new)
        for k in scene.ROOMS:
            assert world[k] in (cls.old[k],cls.new[k]),k

    def test_recovery(self):
        room=deepcopy(self.new)
        scene.stage(room)
        self.assertEqual(room,self.new)
        for k in room:
            self.assertEqual(scene.original(room[k],k),self.old[k])

    def test_gate(self):
        for k,flag in zip(("M461","M462"),("G1216","G1219")):
            page=self.new[k]["event"]["#2#"]["page"][int(k=="M461")]
            b=page["cmdblock"]
            if k=="M461":b=b[0]["cmdblocks"][0]
            self.assertEqual([c["lvar"] for c in b if "lvar" in c],[flag])
            self.assertEqual(b[-1],scene.cue("end"))

    def test_battle(self):
        e=self.new["M463"]["event"]
        first=e["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        again=e["#4#"]["page"][0]["cmdblock"]
        self.assertEqual(first[-3:],again[-3:])
        self.assertEqual(first[-3],scene.cue("end"))
        self.assertEqual((first[-2]["gid"],first[-2]["losefunc"]),(172,1))
        win,loss=first[-1]["cmdblocks"]
        self.assertEqual([c["itemid"] for c in win if "itemid" in c],["W157"])
        self.assertEqual(loss[0],scene.cue("laugh"))
        self.assertEqual(loss[-1],scene.cue("end"))
        self.assertEqual(win[-3]["lvar"],"G1218")
        self.assertEqual(win[-2],scene.cue("end"))
        self.assertEqual(win[-1]["cmdblocks"][0][-1]["dest"]["mapid"],"M453")


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for name in sys.argv[2:]:
            (engine if sys.argv[1]=="--engine" else verify)(name)
    else:unittest.main()
