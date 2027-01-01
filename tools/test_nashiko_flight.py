"""Eight witnesses, eight images of Nashiko and the untouched earned roads."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import nashiko_flight as flight
import playbot
import test_last_orbit as orbit
from test_pearl_road import CAMP,FULL,OUT,PROJ,check

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
CASES=("flight","cut","all")
SHOTS="scatter411 scatter938 scatter1764 scatter2447 fork578 fork1501 fork2529 fork3061 halt418 halt1302 halt1878".split()


def launch(tag,case):
    if case=="all":
        orbit.engine("all",(tag,",G286,G1214",TRACE))
        return
    flags=CAMP+",G1178,G1179,G1180,G1181,G1183,G1184,G1187,G1190,G1191,G1192,G1193,G1195,G1196,G1227=179,G1189=8,G286,G1214"
    steps=["wait 5763",TRACE,"wait 1700","untilmap M453 67000","wait 1894",TRACE]
    name="orbit_"+tag
    _,late=playbot._launch(name,"M453",46,13,steps,lead="P100",party=FULL,lv="69",
        vars_=flags,hidden=True,laptop=True,fast=True,quiet=True,extra=[name,"clock 13.0","encinc 0"],secs=125)
    assert not late


def verify(tag,case):
    name="orbit_"+tag
    s=check(name)
    if case=="all":orbit.verify("all",tag)
    else:assert "VICTORY!" not in s
    for _,line in flight.LINES:assert s.count(line)==1,line
    log=re.findall(r"^\[FLEE-PATH\] (\w+)$",s,re.M)
    sequence=["scatter","fork"]+([] if case=="cut" else ["halt"])+["end","scouts","end","riders","end"]
    first=log.index("scatter")
    assert log[first:first+len(sequence)]==sequence,log
    assert "shoulder" not in log and "stones" not in log and "veteran" not in log
    if case=="all":
        live=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        rows=flight.route(live)
        gates={int(i):(g,v=="1")for i,g,v in re.findall(r"^\[FLEE-GATE\] (\d+) (G\d+) (\d)$",s,re.M)}
        assert len(gates)==30,gates
        expected=[]
        for i in range(61,92):
            line=rows[i]
            if i==70:commands=[line]
            else:
                g,chosen=gates[i]
                assert line["reqs"]==[dict(lvar=g,op="==",rvar=True)]
                commands=(line["cmdblocks"]+[[]])[int(not chosen)]
            for cmd in commands:
                if cmd["cmd"]=="cmd_script":expected.append(cmd["code"].split('"')[1])
        visits=log[first+4:log.index("shifting",first)]
        assert visits==expected,(visits,expected)
    expected=SHOTS[:6] if case=="cut" else SHOTS
    rows=re.findall(r"^\[FLEE\] (\w+) M453 E0 G1(\d) N(\d+) T(\d+) A(\d+) P(\d+) L(\d+) U(\d) V(\d) (\S+)$",s,re.M)
    assert [x[0] for x in rows]==expected+["release","return"],rows
    for key,done,n,team,a,p,face,owned,visible,roster in rows:
        assert roster=="P100,"+FULL
        assert done==str(int(case=="all" and key=="return"))
        if key in expected:
            assert owned=="1" and visible=="0" and face=="2"
            if key.startswith("fork"):
                assert (n,team,a)==("8","0","8") and int(p)>=25
            elif key.startswith("halt"):
                assert (n,team,a,p)==("1","0","4","0")
            else:
                assert (n,team,a,p)==("1","8","9","1")
            assert (OUT/name/(name+"_"+key+".png")).stat().st_size>4096
        else:assert (n,team,a,p,face,owned,visible)==("0","0","0","0","0","0","1")
    print(name,len(expected),"shots, scouts and riders only at the first five paths",flush=True)


class Flight(unittest.TestCase):
    def test_positions(self):
        live=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        old=flight.original(live)
        rebuilt=deepcopy(old)
        for _ in range(2):
            flight.stage({"M453":rebuilt})
            self.assertEqual(rebuilt,live)
        rows=flight.route(live)
        self.assertEqual(len(rows),134)
        self.assertEqual(rows[:58],flight.route(old)[:58])
        self.assertEqual(rows[61:],flight.route(old)[61:])
        self.assertEqual([flight.message(row) for row in rows[58:61]],flight.route(old)[58:61])
        self.assertEqual(rows[60]["cmdblocks"][0][-1],flight.cue("end"))

    def test_feet_and_hem(self):
        import numpy as np
        import nashiko_flight_assets as a
        from human_fit import mesh,skin
        gown=mesh("native_tailoring/L_kimono")[0]
        weights=gown.weights()
        for f in range(121):
            _,joints=a.pose(f)
            y=skin(gown.points,weights,gown.bones,joints)[:,1].min()*a.SIZE[1]
            self.assertGreater(y,-.0003,f)
            if f in (0,8,24,36,48,60,72,84,96,120):
                self.assertLess(y,.0015,f)
        for f in (24,48):
            # One complete cycle can repeat without shifting a planted foot.
            _,pose=a.pose(f)
            for leg in ("footN","footF"):
                base=a.pose(24)[1][leg]
                np.testing.assert_allclose(pose[leg],base,atol=.0001)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            assert case in CASES
            tag="flight_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
