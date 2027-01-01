"""M404 march and Naohida's optional cook-fire. Run --engine LABEL CASE..."""
from pathlib import Path
import json
import re
import sys
import unittest

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
POINT=["face 96 23","wait 417",TRACE]
CHECK=["hold z 116","wait 1682","untilmap M408 35000","wait 835",TRACE]
EARLY="G967,G968,G975=3,G982,G994"
MET=EARLY+",G1010,G1022,G1036,G232=13,G1227=145"


class Campfire(unittest.TestCase):
    def test_native_fallback(self):
        import gen_maps as gm
        path=Path(__file__).resolve().parents[1]/"_tools/rpgcobo-tool/project/data/map.json"
        live=json.loads(path.read_text(encoding="utf8"))["M408"]["event"]["#9#"]
        for e in (live,gm.make("M408")[1].ev["#9#"]):
            self.assertEqual(e["reqs0"],[gm.flag("G1022")])
            self.assertEqual(e["page"][1]["reqs"],[gm.flag("G1022"),gm.flag("G1673",False)])
            for siege,spent,expected in ((0,0,None),(0,1,None),(1,0,1),(1,1,0)):
                flags={"G1022":bool(siege),"G1673":bool(spent)}
                # RPGEvent uses intrinsic page reqs in preference to reqsN.
                page=next((i for i in (1,0) if all(
                    flags[r["lvar"]]==r["rvar"] for r in e["page"][i]["reqs"] or e[f"reqs{i}"])),None)
                self.assertEqual(page,expected)


def launch(tag,case):
    import playbot
    seq=["wait 2793"]
    choice="1"
    if case=="march":
        flags=EARLY+",G1010"
        choice="1,0,1"
        seq+=["warp M404 84 17","wait 3847","face 84 19","wait 513",TRACE,
              "hold z 125","wait 2261","untilmap M404 17000","wait 1012",TRACE,
              "hold z 125","until G1022 39500","untilmap M408 39000","wait 1312",TRACE,
              "goto 96 19 22500","goto 96 21.1 5500","wait 497"]
    else:
        flags={"before":EARLY,"spent":MET+",G1673","arrived":MET}[case]
        seq+=["warp M408 96 20.95","wait 3746"]
    seq+=POINT+["shot "+tag+"_approach"]+CHECK
    if case in ("march","arrived"):
        seq+=POINT+CHECK+["warp M404 81 17","wait 2489","warp M408 96 20.95","wait 3035"]+POINT+CHECK
    seq+=["shot "+tag+"_finish","wait 430"]
    _,late=playbot._launch(tag,"M903",27,22,seq,vars_=flags,choice=choice,hidden=True,
                           quiet=True,laptop=True,fast=True,secs=156,lead="P106",
                           party="P140",lv="34",extra=[tag,"encinc 0","clock 17"])
    assert not late


def verify(tag,case):
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=[s for s in log.splitlines() if s.startswith("[SIEGE]")]
    print(tag,*rows,sep="\n",flush=True)
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|NOT set|compile error|STUCK",log)
    assert rows and all(" V1 " in s and s.endswith(" TP106,P140") for s in rows)
    assert log.count("CHAPTER 4 - Regret.")==int(case=="march")
    if case=="march":
        assert len(rows)==9 and "CHOICE 1: Not yet." in log and "CHOICE 0: March with them." in log
        assert all("M404" in s and " D10 " in s and " G100 " in s for s in rows[:2])
        assert " G110 " in rows[2] and "BOT at M408" in log
        rows=rows[3:]
    if case=="before":
        assert len(rows)==2 and all(" P0 A0 G000 " in s and " D9 " not in s for s in rows)
    else:
        assert all(" M408 " in s and " P1 A1 " in s and " O145 N13 " in s for s in rows)
        assert all(" D9 " in s for s in rows[::2])
        assert len(rows)==(2 if case=="spent" else 6)
        assert " G111 " in rows[0] if case=="spent" else " G110 " in rows[0]
        assert all(" G111 " in s for s in rows[1:])
    assert log.count("Night in the siege camp.")==int(case in ("march","arrived"))
    assert log.count("My father taught himself to hate")=={"before":0,"spent":1,"arrived":2,"march":2}[case]


if __name__=="__main__":
    if sys.argv[1:2] not in (["--engine"],["--verify"]):
        unittest.main()
    for case in sys.argv[3:]:
        tag=f"siege_{sys.argv[2]}_{case}"
        if sys.argv[1]=="--engine":launch(tag,case)
        verify(tag,case)
