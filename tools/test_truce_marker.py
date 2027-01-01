"""J41 follows the truce after Hojiki, including a sixth clue and either lead."""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"_tools/rpgcobo-tool/project"
OUT=ROOT/"_art/preview/bot"
SCRIPT="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


class TruceVisit(unittest.TestCase):
    def test_same_meeting_as_journal(self):
        maps=json.loads((GAME/"data/map.json").read_bytes())
        event=maps["M253"]["event"]["#10#"]
        page=event["page"][1]
        self.assertEqual((page["trigger"],event["pos"]),(6,[16,2,13,2]))
        self.assertEqual(page["reqs"],[dict(lvar="G479",op="==",rvar=False),dict(lvar="G467",op="==",rvar=True)])
        self.assertEqual(page["cmdblock"][0]["reqs"],page["reqs"])
        script=(GAME/"plugin/rokugan/RokuganMarker.sk").read_text(encoding="utf8")
        ride=script.index('::rpgvar["G1227"] == 41')
        self.assertLess(script.index('::rpgvar["G1227"] == 37'),ride)
        self.assertLess(script.index('::rpgvar["G1244"]'),ride)
        self.assertEqual(" ".join(script[ride:].split(";")[0].split()),
                         '::rpgvar["G1227"] == 41 && ::rpgvar["G467"] && '
                         '!::rpgvar["G479"] && ("M253" in road.dist)) return ["M253", 8.0, 6.5]')
        self.assertTrue(any(r["lvar"]=="G452" and not r["rvar"]
                            for r in maps["M246"]["event"]["#3#"]["page"][1]["reqs"]))


def launch(label,case):
    import playbot
    phoenix=case=="phoenix"
    flags=["G441","G442","G443","G444","G446","G447","G448","G449","G450","G451",
           "G454","G455","G456","G457","G462","G463","G464","G467","G468","G453=5","G1227=41","G1162=1"]
    if phoenix:flags.extend(["G585","G586","G590","G591","G1661","G598","G601","G602","G603","G469"])
    name=f"truce_{label}_{case}"
    steps=["wait 3300","warp M246 9.24 17.84","wait 3870","face 12 18","wait 825",SCRIPT]
    if not phoenix:
        steps += ["hold z 119","until G452 47000","untilmap M246 51000","wait 3244",SCRIPT]
    steps += ["warp M253 16 13","until G470 92000","untilmap M253 47000","wait 2869",SCRIPT]
    _,late=playbot._launch(name,"M903",27,22,steps,lead="P104" if phoenix else "P103",
        party="P103" if phoenix else "",lv="48",vars_=",".join(flags),choice="1",
        hidden=True,laptop=True,fast=True,quiet=True,secs=180,extra=[name,"clock 17","clockspeed 0","encinc 0"])
    assert not late


def verify(label,case):
    name=f"truce_{label}_{case}"
    log=(OUT/name/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Script Compile Error",log)
    road=dict(re.findall(r"^\[TRUCE-ROAD\] (\w+) (.*)$",log,re.M))
    target="M253 8.0 6.5"
    assert road["travel"]==road["story"]==target,road
    assert road["barracks"]=="M245 5.0 8.5" and road["job"]=="M101 18.0 12.0",road
    assert target not in (road["early"],road["met"]),road
    assert "[TRUCE-GUIDE] Shiro no Kamatori" in log
    rows=re.findall(r"^\[TRUCE-PLAYER\] (M\d+) (\w+) D(-?\d+) J(\d+) N(\d+) G(\d+) I(\d+)$",log,re.M)
    phoenix=case=="phoenix"
    lead="P104" if phoenix else "P103"
    assert len(rows)==(2 if phoenix else 3) and all(r[1]==lead for r in rows),rows
    assert rows[0][3:]==("41","5","0100","0"),rows
    if not phoenix:
        assert rows[0][2]=="3" and rows[1][3:]==("41","6","1100","0") and road["sixth"]==target,rows
    assert rows[-1][0]=="M253" and rows[-1][4:]==(("5","0111","1") if phoenix else ("6","1111","1")),rows
    assert log.count("This was my teacher's home.")==int(phoenix)
    assert log.count("A nervous young Isawa acolyte meets them")==int(not phoenix)
    assert log.count("Got the Jade Chains.")==1
    if phoenix:
        assert "[CHAIN-PHOENIX] 0" in log
    else:
        expected=["M251 54.5 12.0","M251 29.5 12.0","M250 34.5 12.5","M242 20.5 15.0"]
        assert [road["west"+str(i)] for i in range(4)]==expected,road
        assert road["westJob"]==road["job"] and road["westStory"]==expected[-1],road
        guides=re.findall(r"^\[CHAIN-GUIDE\] \d (.*)$",log,re.M)
        assert len(guides)==4 and all(hint in line for hint,line in zip(
            ("first damaged shrine","next shrine","Magonojo","west tower"),guides)),guides
        assert "[CHAIN-DONE] 0" in log
    print(name,road,rows,flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        label=sys.argv[2]
        assert re.fullmatch(r"[a-z0-9]+",label)
        for case in sys.argv[3:]:
            assert case in ("lion","phoenix")
            if sys.argv[1]=="--engine":launch(label,case)
            verify(label,case)
    else:unittest.main()
