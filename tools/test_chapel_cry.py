"""The third clue, a single prayer strand and the empty chapel after the report."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import chapel_cry as cry
from test_second_report import SITES, OUT, MAP
import second_report
import sleeve_clues

SCRIPT="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
PULSE="evalf "+str(Path(__file__).with_name("test_togawa_check.sk").resolve())
SHOTS="found422 found1013 found1239 found1685 found2372 found3155".split()
EXAM="examine417 examine1661 examine2296 examine2511 examine3001".split()
STILL="beads726 beads1435".split()


class ChapelTests(unittest.TestCase):
    def test_composition(self):
        live=json.loads(MAP.read_bytes())
        old={k:cry.original(live[k],k) for k in cry.SITES}
        work=deepcopy(old)
        cry.stage(work)
        rebuilt=deepcopy(work)
        second_report.stage(rebuilt)
        sleeve_clues.stage(rebuilt)
        cry.stage(rebuilt)
        self.assertEqual(work,rebuilt)
        if cry.VISIT in str(live["M245"]):
            self.assertEqual(work,{k:live[k] for k in work})
        counts=[]
        for mid,room in work.items():
            self.assertEqual(cry.original(room,mid),old[mid])
            for c in cry.conditions(room,mid):
                b=c["cmdblocks"][0]
                self.assertEqual(len(b),6)
                self.assertEqual(b[0],dict(cmd="cmd_compute",lvar="G455",op="=",rvar=True))
                self.assertEqual([k["code"] for k in b[1::2]],
                    [cry.VISIT+f'"{key}");' for key in ("found","examine","end")])
                self.assertEqual(b[4]["name"],"Akodo Ijako")
                counts.append(mid)
        self.assertEqual(counts,["M242"]*2+["M243"]+["M245"]*3+["M246"])
        altar=work["M243"]["event"]
        self.assertEqual(altar["#7#"]["page"][1]["reqs"],[dict(lvar="G455",op="==",rvar=True)])
        self.assertEqual(altar["#4#"]["reqs0"],[dict(lvar="G455",op="==",rvar=False)])

    def test_shared_template(self):
        live=json.loads(MAP.read_bytes())
        rooms={k:cry.original(live[k],k) for k in cry.SITES}
        sites=[c for mid,room in rooms.items() for c in cry.conditions(room,mid)]
        template=sites[0]["cmdblocks"][0]
        for c in sites:c["cmdblocks"]=[template]
        cry.stage(rooms)
        self.assertEqual(len(template),3)
        self.assertEqual(len(set(id(c["cmdblocks"][0]) for c in sites)),7)
        for site in sites:
            for k in range(6):
                for heard in (True,False):
                    state={"G453":k+1,"G455":heard}
                    play=all(state[v["lvar"]]==v["rvar"] for v in site["reqs"])
                    self.assertEqual(play,k==2 and not heard)

    def test_floor(self):
        import numpy as np
        import chapel_cry_assets as art
        parts=art.motion("native_chara/town")
        sources=[art.mesh(p)[0] for p in ("native_human/side_togawa","native_tailoring/L_ward",
                                        "native_human/side_togawa_modelled_portrait_face")]
        for f in (0,18,24,43,57,67,71,75,79,83):
            _,world=art.prayer(parts,f)
            lows=[]
            for a in sources:
                pts=art.skin(a.points,a.weights(),a.bones,world)*art.PRIEST
                lows.append(pts[:,1].min())
            self.assertGreater(min(lows),-.0015,(f,lows))
            self.assertLess(min(lows),.002)
        self.assertLess(lows[-1],.003)
        hand=world["handN"][3,:3]*art.PRIEST
        np.testing.assert_allclose(hand,[.39973,.03261,-.29375],atol=.0005)

LABELS=["bath","well","altar","wound","duel","dinner","legacy","cut","prior","quiet"]


def setup(case):
    assert case in LABELS
    site={"cut":"bath","prior":"wound","quiet":"altar"}.get(case,case)
    room,eid,x,z,tx,tz,clue,_=SITES[site]
    flags=["G442","G443","G444","G446","G1162=1"]
    if case!="quiet":
        flags+=["G454","G453=2"]
        if case=="prior":flags+=["G455"]
        keys={"bath":(447,451),"well":(447,451),"altar":(449,451),
              "wound":(449,450),"duel":(449,451),"dinner":(449,451),
              "legacy":(447,448,449)}
        flags+=["G"+str(k) for k in keys[site]]
        if site!="wound":flags+=["G456","G464","G232=8"]
        if site=="well":flags+=["G458"]
    else:
        flags+=["G456","G464","G232=8"]
    party="P104" if case in ("altar","wound","legacy","cut") else ""
    return room,eid,x,z,tx,tz,clue,flags,party


def launch(label,case):
    import playbot
    assert re.fullmatch(r"[a-z0-9]+",label)
    tag=f"beads_{label}_{case}"
    mid,eid,x,z,tx,tz,clue,flags,party=setup(case)
    route=["wait 3381",SCRIPT,PULSE]
    if case!="quiet":
        route += [f"warp {mid} {x} {z}","wait 3755",f"face {tx} {tz}","wait 692",SCRIPT,
                  "hold z 119",f"until G{clue} 98000",f"untilmap {mid} 59000","wait 2770",SCRIPT,
                  "warp M903 27 22","wait 1947"]
    visit=["face 20 17","wait 744",SCRIPT,"hold z 112","wait 3157",SCRIPT]
    route += ["warp M243 20 15","wait 3541",*visit,*visit]
    _,late=playbot._launch(tag,"M903",27,22,route,lead="P103",party=party,
        lv="70" if case=="duel" else "37",vars_=",".join(flags),
        choice="1" if case=="dinner" else "0",hidden=True,laptop=True,fast=True,
        quiet=True,secs=256,extra=[tag,"clock "+("2" if case=="well" else "13"),
                                    "clockspeed 0","encinc 0"])
    assert not late


def check(label,case):
    tag=f"beads_{label}_{case}"
    mid,eid,x,z,tx,tz,clue,flags,party=setup(case)
    prior=case=="prior"
    quiet=case=="quiet"
    arrived=not quiet and not prior
    team="P103,P104" if party else "P103"
    out=OUT/tag
    log=(out/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",log)
    states=re.findall(r"^\[BEADS\] (M\d+) D(-?\d+) G(\d+) N(\d+) I(\d+) C(\d) E(\d) T(\S+)$",log,re.M)
    assert len(states)==(5 if quiet else 7) and all(s[5]=="1" and s[-1]==team for s in states),states
    mask="1" if "G456" in flags else "0"
    if not quiet:
        assert states[1][:5]==(mid,str(eid),"1"+str(int(prior))+mask+"0","2","0"),states
        assert states[2][2:5]==("11"+mask+"0","3",str(int(eid==13))),states
    # A wound discovered before visiting the chapel leaves G456 off.
    # Entering the room plays Ijako's own welcome before the first Check.
    assert log.count("Ijako? You're home.")==int("G464" not in flags)
    for state in states[-4:]:
        expected=("0010","0","0") if quiet else ("1110","3",str(int(eid==13)))
        assert state[2:5]==expected,state
    assert all(s[0]=="M243" and s[6]==str(int(quiet)) for s in states[-4:]),states
    assert states[-4][1]==states[-2][1]=="7",states
    assert log.count("A cry from the chapel.")==int(arrived)
    assert log.count("Not a hand. Something inside him.")==int(arrived)
    if quiet:
        assert log.count("The ancestors won't answer me.")==2 and "[BEAD-SHOT]" not in log
        return
    assert log.count("Where Kitsu Togawa knelt, only his prayer beads.")==2
    assert log.count("[BEAD-CACHE] F1 R0")==log.count("[BEAD-CACHE] F0 R1")==1
    assert log.count("[BEAD-RELEASE] V0 P0 T"+team)==2+int(arrived)
    if case=="cut":assert "[BEAD-CUT] P0 H1" in log
    report=SHOTS+(EXAM[:4] if case=="cut" else EXAM)
    shots=re.findall(r"^\[BEAD-SHOT\] (\w+) (M\d+) D(\d+) P(\d) J(\d) R(\d) B(\d) H(\d) G(\d) N(\d+) X([.\d]+) Y([.\d]+) Z([.\d]+)$",log,re.M)
    assert [s[0] for s in shots]==((report if arrived else [])+STILL),shots
    for s in shots:
        key=s[0]
        kind=("M243","7","0","0") if key in STILL else (mid,str(eid),"1",str(int(key in EXAM)))
        assert s[1:5]==kind and s[5:10]==("1","1","1","1","3"),s
        assert float(s[11])>=19.0065
        if key in EXAM or key in STILL:
            assert s[10:]==("9.6350","19.0067","9.6250") or (
                s[10]=="9.6350" and abs(float(s[11])-19.00665)<.0001 and s[12]=="9.6250"),s
        assert (out/(tag+"_"+key+".png")).stat().st_size>4096
    print(tag,len(shots),states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            check(sys.argv[2],case)
    else:
        unittest.main()
