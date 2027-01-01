"""Visit, leave and revisit the case board. Run --engine LABEL CASE..."""
import json
from pathlib import Path
import re
import sys
import unittest
from uuid import uuid4

from test_unicorn_road import OUT, PROJECT, execute, unused_slot
TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
BASE="G967,G968,G969,G971,G989,G1227=136"
EARLY=BASE+",G972,G988,G975=1"
TWO=EARLY.replace("=136","=137").replace("G975=1","G975=2")+",G973,G986"
FLAGS={"zero":BASE,"one":EARLY,"two":TWO,"tutor":TWO+",G977",
       "tracked":EARLY+",G1244=249,G1544",
       "legacy":EARLY.replace("G975=1","G975=3")+",G973,G974,G986,G987,G978"}
ENTER=["warp M388 10.1 15","wait 3938","face 8 15","wait 482",TRACE]
READ=["hold z 115","wait 2260","untilmap M388 18600","wait 1242",TRACE]


class CaseBoard(unittest.TestCase):
    def test_reading(self):
        import gen_maps as gm
        live=json.loads((PROJECT/"data/map.json").read_text(encoding="utf8"))
        page=live["M388"]["event"]["#10#"]["page"][0]
        self.assertEqual(page["cmdblock"],gm.make("M388")[1].ev["#10#"]["page"][0]["cmdblock"])
        self.assertEqual(page["trigger"],1)
        lines=[row["text"] for row in gm.CASE_LINES]
        for bits in range(8):
            state={f"G{972+i}":bool(bits&(1<<i)) for i in range(3)}
            state["G975"]=bits.bit_count()
            for repeat in range(2):
                old=dict(state)
                seen=list(execute(page["cmdblock"],state))
                self.assertEqual(state,dict(old,A=True))
                if bits==7:
                    self.assertEqual(seen,["The tribunal has evidence for all three grievances."])
                    continue
                expected=[lines[0]] if not bits and not repeat else []
                expected.extend(lines[i+1] for i in range(3) if not bits&(1<<i))
                self.assertEqual(seen,expected+[lines[4]])


def launch(tag,case):
    import playbot
    opts=dict(hidden=True,quiet=True,laptop=True,fast=True,secs=138)
    if case=="reload":
        packet=OUT/(tag.removesuffix("_reload")+"_one")/"state.bin"
        with unused_slot(Path(playbot.TOOL)/"savedata",packet.read_bytes()) as slot:
            _,late=playbot._launch(tag,"M903",27,22,["untilmap M387 30000","wait 1857",TRACE,
                        *ENTER,*READ,"wait 591"],vars_="G000",extra=[tag,f"loadsave {slot}","encinc 0"],**opts)
            assert not late
        return
    seq=["wait 2793",*ENTER,"shot "+tag+"_start",*READ,"shot "+tag+"_after"]
    extra=[tag,"encinc 0"]
    if case=="one":
        tmp=Path("tmp")/("board_"+uuid4().hex+".bin")
        extra.append("boardcopy "+tmp.as_posix())
        seq+=["warp M388 6 16","wait 2540","hold down 878","untilmap M387 24500","wait 1303",TRACE]
    if case=="zero":seq+=["face 8 15","wait 651",*READ]
    _,late=playbot._launch(tag,"M903",27,22,seq+["wait 539"],vars_=FLAGS[case],
                           lead="P106",party="P140",lv="15",extra=extra,**opts)
    assert not late
    if case=="one":
        packet=Path(playbot.TOOL)/tmp
        data=packet.read_bytes()
        assert len(data)>1024
        (OUT/tag/"state.bin").write_bytes(data)
        packet.unlink()


def verify(tag,case):
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=[s for s in log.splitlines() if s.startswith("[BOARD]")]
    print(tag,*rows,sep="\n",flush=True)
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|NOT set|compile error|STUCK",log)
    assert len(rows)==(3 if case in ("zero","one","reload") else 2)
    assert all(" Z100 V1 TP106,P140" in s for s in rows)
    assert "M388 D10" in rows[int(case=="reload")]
    assert (" A1 " if case=="reload" else " A0 ") in rows[0] and all(" A1 " in s for s in rows[1:])
    if case=="reload":
        saved=(OUT/(tag.removesuffix("_reload")+"_one")/"log.txt").read_text(errors="replace")
        assert [s for s in saved.splitlines() if s.startswith("[BOARD]")][-1]==rows[0]
    count={"zero":0,"two":2,"tutor":2,"legacy":3}.get(case,1)
    assert log.count("Eight grievances;")==int(case=="zero")
    assert log.count("The tribunal has evidence for all three")==int(case=="legacy")
    for i,line in enumerate(("1. Assassins","2. The fields","3. The Temple")):
        assert log.count(line)==int(i>=count)*(1+(case=="zero")),line
    hint={"legacy":"M396","tracked":"M642","two":"M395","tutor":"M393","reload":"M393"}
    assert " M"+hint.get(case,"M388")+" " in rows[0]
    for s in rows[1:]:
        assert " M"+hint.get(case,"M393")+" " in s
    if case=="tracked":assert " SM388 " in rows[0] and " SM393 " in rows[1]
    texts=[s[13:].split(" | ") for s in log.splitlines() if s.startswith("[BOARD-LINE] ")]
    assert len(texts)==len(rows) and all(a==b for a,b in texts)
    for row,(line,_) in zip(rows,texts):
        target=re.search(r" S(M\d+) ",row)[1]
        assert {"M388":"case board","M393":"Motobu","M395":"Miyahana","M396":"Yotomo"}[target] in line


if __name__=="__main__":
    if sys.argv[1:2] not in (["--engine"],["--verify"]):unittest.main()
    for case in sys.argv[3:]:
        tag=f"board_{sys.argv[2]}_{case}"
        if sys.argv[1]=="--engine":launch(tag,case)
        verify(tag,case)
