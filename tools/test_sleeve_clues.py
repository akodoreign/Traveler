"""Clue ownership, frozen left-arm contact and native repeat checks."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import second_report
import sleeve_clues as clues

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
SCRIPT="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
WOUND="scratch372 scratch1781 bind530 bind1517 practice839".split()
INK="observe701 sleeve366 sleeve1791 spatter825 ink616 ink1852".split()


class SleeveTests(unittest.TestCase):
    def test_replies_before_and_after_dialogue_pass(self):
        # The room actions separate each reply from its original anchor.
        # Both the raw map and a later dialogue rebuild must play it once.
        import apply_dialog_fixes as dialogue
        import gen_maps
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        events=gen_maps.make("M245")[1].ev
        room={"event":{key:deepcopy(events[key]) for key in ("#5#","#7#")}}
        maps={"M245":room}
        clues.stage(maps)
        tags=[]
        for seq,*_ in clues.blocks(room,"M245"):
            reply,=[cmd for cmd in seq if "rtfx" in cmd]
            self.assertEqual(reply["name"],"Akodo Shizue")
            tags.append(reply["rtfx"])
        self.assertEqual(len(set(tags)),3)
        with TemporaryDirectory() as tmp, patch.object(dialogue,"DATA",tmp), \
                patch.object(dialogue,"print",create=True),patch.object(sys,"stdout"):
            target=Path(tmp)/"map.json"
            target.write_text(json.dumps(maps),encoding="utf8")
            dialogue.main()
            rebuilt=json.loads(target.read_bytes())
        actual=[cmd["rtfx"] for seq,*_ in clues.blocks(rebuilt["M245"],"M245")
                for cmd in seq if "rtfx" in cmd]
        self.assertEqual(actual,tags)
        check=deepcopy(rebuilt)
        clues.stage(check)
        self.assertEqual(check,rebuilt)

    def test_composition(self):
        full=json.loads((ROOT/"_tools/rpgcobo-tool/project/data/map.json").read_bytes())
        live={mid:full[mid] for mid in clues.SITES}
        prior={mid:clues.original(a,mid) for mid,a in live.items()}
        first=deepcopy(prior)
        second_report.stage(first)
        clues.stage(first)
        # Repeating the earlier report generator on later rooms must not
        # detach the new room timings, even in Ozaki's nested dinner arm.
        again=deepcopy(first)
        second_report.stage(again)
        self.assertEqual(first,again)
        clues.stage(again)
        self.assertEqual(again,first)
        stripped={mid:clues.original(room,mid) for mid,room in first.items()}
        self.assertEqual(stripped,prior)
        reverse={mid:second_report.original(room,mid) for mid,room in prior.items()}
        clues.stage(reverse)
        second_report.stage(reverse)
        self.assertEqual(first,reverse)
        if clues.CUFF in str(live["M245"]):self.assertEqual(live,first)

    def test_owner(self):
        full=json.loads((ROOT/"_tools/rpgcobo-tool/project/data/map.json").read_bytes())
        clues.stage(full)
        commands=[]
        for mid in clues.SITES:
            for row,hook,_,_,flag in clues.blocks(full[mid],mid):
                names=[c["code"] for c in row if c.get("code","").startswith(hook)]
                self.assertEqual(names[-1],hook+'"end");')
                idx=row.index(next(c for c in row if c.get("code")==names[-1]))
                self.assertEqual(row[idx+1]["reqs"],[{"lvar":flag,"op":"==","rvar":False}])
                writes=row[idx+1]["cmdblocks"][0]
                self.assertEqual([(c["lvar"],c["op"],c["rvar"]) for c in writes[:2]],
                                 [(flag,"=",True),("G453","+=",1)])
                commands.extend(names)
        self.assertEqual(sum(c.startswith(clues.CUFF) for c in commands),9)
        self.assertEqual(sum(c.startswith(clues.ROOM) for c in commands),7)
        duel=full["M245"]["event"]["#7#"]["page"][0]["cmdblock"][1]["cmdblocks"][0]
        self.assertNotIn(clues.ROOM,str(duel[:-1]))
        self.assertNotIn(clues.ROOM,str(duel[-1]["cmdblocks"][1:]))

    def test_contact(self):
        import numpy as np
        import sleeve_clue_assets as art
        parts=art.motion("native_chara/town")
        for lady in (False,True):
            initial=art.pose(parts,0,lady)[1]
            for i in range(1,128):
                pose=art.pose(parts,i,lady)[1]
                for joint in ("upperF","foreF","handF"):
                    np.testing.assert_allclose(pose[joint],initial[joint],atol=1.e-7)
            if lady:
                g=art.stain(initial)
                self.assertGreater(len(g.parts["ink"][0]),30)
                continue
            origin,axes=art.frame_of_wrap(initial)
            _,skin,weight=art.fitted("native_human/side_ryuzoji",initial,False)
            wrist=(skin[weight>.55]-origin)@axes.T
            _,cloth,weight=art.fitted("native_tailoring/L_kamishimo",initial,False)
            sleeve=(cloth[weight>.55]-origin)@axes.T
            inner=wrist[(wrist[:,0]>.009)&(wrist[:,0]<.025)]
            self.assertGreater(len(inner),100)
            self.assertLess(np.linalg.norm(inner[:,1:],axis=1).max(),.016)
            self.assertTrue(.018<sleeve[:,0].min()<.034)

CASES={"wound","report","eight","stop","watch","cut","earlier","legacy"}


def phase(case):
    assert case in CASES
    if case in ("watch","cut"):
        # Three prior clues open the courtier. Here the barracks wound was
        # fourth, leaving the courier rather than Ozaki as the fifth.
        return 4,["G447","G448","G449","G451","G454","G455","G457","G462"]
    if case=="legacy":return 1,["G447","G448","G449"]
    if case=="report":return 1,["G450"]
    return 0,[]


def launch(label,case):
    import playbot
    assert re.fullmatch(r"[a-z0-9]+",label)
    tag=f"cloth_{label}_{case}"
    n,previous=phase(case)
    ink=case in ("watch","cut","earlier","legacy")
    flag="G452" if ink else "G451"
    mid="M246" if ink else "M245"
    flags=["G442","G443","G444","G446","G1162=1",*previous,f"G453={n}"]
    if case in ("watch","cut","legacy","eight"):flags+=["G464","G456","G232=8"]
    pos="9.24 17.84" if ink else "17 12.3" if case=="eight" else "17 15.7"
    warp=f"warp {mid} {pos}"
    face="face 12 18" if ink else "face 17 18"
    # On a direct north-facing warp, the full formation can put a follower
    # between the leader and the man at the bed. Walk up the clear aisle.
    approach=["goto 17 16.2 4884"] if case=="eight" else []
    follow=[*approach,face,"wait 692",SCRIPT,"hold z 119"]
    steps=["wait 3381",SCRIPT,warp,"wait 3755",*follow]
    if case!="earlier":steps += [f"until {flag} 47000",f"untilmap {mid} 51000"]
    steps += ["wait 3398",SCRIPT,"warp M903 27 22","wait 1947",warp,"wait 3334",*follow,
              "wait 3106",SCRIPT]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead="P103",lv="37",
        party="P104" if case in ("watch","legacy","report") else "",vars_=",".join(flags),
        hidden=True,laptop=True,fast=True,quiet=True,secs=201,
        extra=[tag,"clock 13","clockspeed 0","encinc 0"])
    assert not late


def check(label,case):
    tag=f"cloth_{label}_{case}"
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",log)
    team=re.search(r"^\[CLOTH-START\] T(\S+)",log,re.M)[1]
    if case=="eight":assert len(set(team.split(",")))==8
    n,_=phase(case)
    ink=case in ("watch","cut","earlier","legacy")
    eid="3" if ink else "5"
    old="10" if n==4 else "00"
    new=("11" if n==4 else "01") if ink else "10"
    if case=="earlier":new=old
    before="110" if n==4 else "000"
    after={0:"000",1:"100",4:"111"}[n]
    states=re.findall(r"^\[CLOTH\] M24[56] D(-?\d+) G(\d+) N(\d+) F(\d+) O(-?\d+) V(\d) E(\d) T(\S+)$",log,re.M)
    assert len(states)==4 and all(s[-3:]==("1","1",team) for s in states),states
    assert states[0][:4]==(eid,old,str(n),before),states
    assert states[2][0]==eid,states
    expect=(new,str(n+int(case!="earlier")),after,"37" if n==4 else states[0][4])
    assert all(s[1:5]==expect for s in states[1:]),states
    assert log.count("Scouts ride in through the gate.")==int(n==1)
    assert log.count("Five clues. Objective:")==int(n==4)
    if case=="earlier":
        assert log.count("Akodo-san. I only observe.")==2 and "[CLOTH-SHOT]" not in log
        return
    assert log.count("[CLOTH-END] V0 C1 T"+team)==1
    assert log.count("A clue:")==1
    assert log.count("Diligent, aren't you?" if ink else "Don't tell my brother.")==1
    expected=INK[:4] if case=="cut" else INK if ink else WOUND[:3] if case=="stop" else WOUND
    if case in ("cut","stop"):assert "[CLOTH-CUT] V1 O0" in log
    rows=re.findall(r"^\[CLOTH-SHOT\] (\w+) D(\d) A(\d) P(\d) H(\d) L(\d) C(\d) G(\d+) N(\d)",log,re.M)
    assert [s[0] for s in rows]==expected,rows
    j=int(ink or case=="eight")
    size=2+j+int("P104" in team)
    for s in rows:
        assert s[1:]==(eid,str(size),"1",str(int(not ink)),"1",str(j),old,str(n)),s
        assert (folder/(tag+"_"+s[0]+".png")).stat().st_size>4096
    print(tag,len(rows),states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            check(sys.argv[2],case)
    else:
        unittest.main()
