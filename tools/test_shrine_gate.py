"""Live shrine checks at Hiruto, Kamatori and the snowy waystation."""
from copy import deepcopy
from pathlib import Path
import json
import itertools
import re
import sys
import unittest

import shrine_gate as sg
from test_second_report import OUT, MAP

SCRIPT = "evalf " + str(Path(__file__).with_suffix(".sk").resolve())
CASES = {
    "town": ("M241",18,101,"1"),
    "water": ("M241",18,101,"00"),
    "leave": ("M241",18,101,"2"),
    "silent": ("M241",17,98,""),
    "lion": ("M252",12,85,"1"),
    "phoenix": ("M252",24,85,"1"),
    "before": ("M252",23,85,""),
    "living": ("M252",23,85,""),
    "vigil": ("M252",23,85,""),
    "returned": ("M252",24,85,"1"),
    "eight": ("M254",3,99,"1"),
    "cut": ("M254",3,99,"1"),
}
MARKS = dict(bell=[418,791,1785], cloud=[393,1503,2916], clear=[430,1354],
             kneel=[466,1703,3072,3780])


class Shrine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads(MAP.read_bytes())
        cls.rooms = {mid:data[mid] for mid in sg.SHRINES}

    def test_projection(self):
        import gen_maps as gm
        from apply_dialog_fixes import CHOICE_SUBS, STAGED_FIXES, blocks
        rooms = self.rooms
        clean = {mid:sg.original(room,mid) for mid,room in rooms.items()}
        raw = {mid:{"event":gm.make(mid)[1].ev} for mid in rooms}
        for base in (clean,raw):
            work = deepcopy(base)
            for _ in range(2):
                sg.stage(work)
                self.assertEqual(str(work).count(sg.GUARD),2)
                self.assertEqual(str(work).count(sg.RITES),26)
                for mid,room in work.items():
                    self.assertEqual(sg.original(room,mid),base[mid])
            if base is clean:
                self.assertEqual(work,rooms)
        # gen_maps writes the two Taint strings before the normal copy pass.
        subs = {fix[2]:fix[3] for fix in STAGED_FIXES
                if fix[0]=="sub" and fix[2].startswith("The offering water")}
        for mid,ids in sg.SHRINES.items():
            for n in ids + ((23,) if mid=="M252" else ()):
                seq = sg.body(work[mid],n)
                for block in blocks(seq):
                    for c in block:
                        if c["cmd"]=="cmd_showmsg":
                            c["text"] = subs.get(c["text"], c["text"])
                        if c["cmd"]=="cmd_choices":
                            c["text0"] = dict(CHOICE_SUBS).get(c["text0"],c["text0"])
                self.assertEqual(seq,sg.body(rooms[mid],n))

    def test_restore_and_release(self):
        for mid, ids in sg.SHRINES.items():
            base = sg.original(self.rooms[mid],mid)
            for n in ids:
                seq = sg.body(self.rooms[mid],n)
                old = sg.body(base,n)
                if n==18:
                    self.assertEqual(seq[:-1],[sg.cue("bell"),old[0],sg.cue("end")])
                pray,rest,leave = seq[-1]["cmdblocks"]
                before,kneel,nothing = old[-1]["cmdblocks"]
                self.assertEqual(leave,nothing)
                self.assertEqual(pray[0],before[0])
                self.assertEqual(pray[1]["reqs"],[dict(lvar="W",op=">=",rvar=1)])
                for j,k in enumerate(("cloud","clear")):
                    self.assertEqual(pray[1]["cmdblocks"][j],
                        [sg.cue(k),*before[1]["cmdblocks"][j],sg.cue("end")])
                self.assertEqual(rest,[kneel[0],sg.cue("kneel"),kneel[1],sg.cue("end")])
                self.assertEqual(rest[0],dict(charaid="P000",cmd="cmd_hpmp",cmdtgt=11,
                                             hp1=True,op=1,pid="MP",val=100))
        gates = self.rooms["M241"]["event"]["#3#"]["page"]
        self.assertEqual([p.get("reqs") for p in gates[1:]],
            [[dict(lvar=k,op="==",rvar=True)] for k in ("G467","G585")])
        self.assertFalse(sg.GUARD in str(gates[1:]))

    def test_town_and_shrine_requirements(self):
        def selected(mid,n):
            # Match RPGEvent.selectPage: high pages first, a local condition
            # replaces (never extends) the per-index event fallback.
            e = self.rooms[mid]["event"][f"#{n}#"]
            for i in reversed(range(len(e["page"]))):
                reqs = e["page"][i].get("reqs") or e.get(f"reqs{i}") or []
                if all(flags[r["lvar"]]==r["rvar"] for r in reqs):return i
            return None
        for phoenix,bound,morning,vigil in itertools.product((False,True),repeat=4):
            flags = dict(G585=phoenix,G484=bound,G590=morning,G1888=vigil)
            self.assertEqual(selected("M241",18),0 if bound else None)
            self.assertEqual(selected("M241",17),None if bound else 0)
            hits = {n:selected("M252",n) for n in (12,23,24)}
            self.assertEqual({n:i for n,i in hits.items() if i is not None},
                {12:0} if not phoenix else {24:0} if bound else {23:int(not (morning or vigil))})
            self.assertEqual(selected("M254",3),0)
        self.assertNotIn(sg.RITES,str(sg.body(self.rooms["M252"],23)))

    def test_legacy_greeting(self):
        from hoju_study import muster
        old = deepcopy(self.rooms)
        old["M252"]["event"]["#23#"]["page"][1]["reqs"] = [
            dict(lvar=k,op="==",rvar=False) for k in ("G590","G1888")]
        for _ in range(2):
            muster(old)
            self.assertEqual(old,self.rooms)

    def test_foot_contact(self):
        from human_fit import frame, mesh, person, skin
        for role, start in (("trav_shizue",0),("trav_haruki",126)):
            model = mesh(person(role,runtime=True)[1]["path"])[0]
            weights = model.weights()
            for i in (0,13,36,58,75,94,108,125):
                pose = frame("native_environment/pilgrim_rest",start+i)
                points = skin(model.points,weights,model.bones,pose)
                self.assertLess(abs(points[:,1].min()*.01125),.0008,(role,i))


def engine(tag, case):
    import playbot
    mid, n, x, answers = CASES[case]
    phoenix = n in (23,24)
    flags = ["G585","G586"] if phoenix else ["G441","G442","G444","G446"]
    if case in ("before","phoenix"):flags += ["G588","G590"]
    if case=="vigil":flags += ["G588","G1888"]
    if n not in (17,23):
        flags.append("G484")
    z = 25 if n==17 else 24
    seq = ["wait 2841",SCRIPT,f"warp {mid} {x} {z-2.44:.2f}","wait 5187",
           f"face {x} {z}","wait 833",SCRIPT]
    for _ in range(len(answers) or 1):
        seq += ["hold z 234","wait 1775",f"untilmap {mid} 21881","wait 1042",SCRIPT]
    _,late = playbot._launch(tag,"M903",27,22,seq,lead="P104" if phoenix else "P103",
        party="" if phoenix else "P104",lv="42",vars_=",".join(flags),
        choice=",".join(answers),hidden=True,laptop=True,fast=True,quiet=True,secs=116,
        extra=[tag,"clock 11","clockspeed 0","encinc 0"])
    assert not late


def check(tag, case):
    mid, n, _, answers = CASES[case]
    path = OUT/tag
    s = (path/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT set|NOT reached|field unavailable|cast unavailable",s)
    rows = re.findall(r"^\[RITE-FIELD\] (\w+) D(-?\d+) F1 A0 T(\d) M(\d+)/(\d+) G(\d\d) P(\S+)$",s,re.M)
    assert len(rows)==2+(len(answers) or 1) and rows[1][0:2]==(mid,str(n)), rows
    team = rows[1][-1]
    if case=="eight":
        assert sorted(team.split(","))==[f"P{j}" for j in range(100,108)]
    else:
        assert team==("P104" if n in (23,24) else "P103,P104")
    cap = rows[1][4]
    assert int(cap)>0
    for i,row in enumerate(rows):
        assert row[0]==(mid if i else "M903") and row[-1]==team,rows
        assert row[2]==str(int(case=="water" and i<2)), rows
        assert row[3]==(cap if answers=="1" and i>1 else "0") and row[4]==cap,rows
        assert row[5]=={17:"00",23:"01",24:"11"}.get(n,"10"),rows
    acts = ["bell"] if n==18 else []
    if answers=="1": acts.append("kneel")
    if case=="water":
        acts += ["cloud","clear"]
        assert "cleanse: 1 Taint lifted" in s and "cleanse: 0 Taint lifted" in s
        assert s.count("offering water clouds over")==s.count("nothing in you for it to take")==1
    if n==18: assert s.count("a bell rings by itself")==len(answers)
    if n==17: assert s.count("It offers no rites.")==1 and "CHOICE" not in s
    if n==23:
        assert s.count("Since Hoju died")==int(case!="living") and "CHOICE" not in s
        assert s.count("Kamatori's shrine.")==1 and "[RITE] " not in s
    if answers=="1": assert s.count(("Haruki" if n==24 else "Shizue")+" kneels")==1
    shots = re.findall(r"^\[RITE\] (\w+) D(\d+) O1 K(\d) B(\d) C(\d) W(-?\d+) M(\d+) T(\d) P(\S+)$",s,re.M)
    expected = [k+str(t) for k in acts for t in MARKS[k] if case!="cut" or t<=1703]
    assert [r[0] for r in shots]==expected,shots
    for key,owner,k,b,c,w,mp,dirty,party in shots:
        water = key.startswith(("cloud","clear"))
        assert owner==str(n) and party==team
        assert int(k)==key.startswith("kneel") and int(b)==(not key.startswith("bell"))
        assert int(c)==(key=="cloud1503")
        assert int(w)==(int(key.startswith("cloud")) if water else -1)
        assert mp==(cap if k=="1" else "0")
        assert int(dirty)==(case=="water" and key.startswith("bell"))
        file = path/(tag+"_"+key+".png")
        assert file.stat().st_size>4096,key
        if water:
            # The water itself must be visible on the clean return too.
            from PIL import Image,ImageStat
            with Image.open(file) as image:
                x,y = image.size
                center = image.crop((int(x*.44),int(y*.36),int(x*.56),int(y*.51)))
                red,green,blue = ImageStat.Stat(center).mean[:3]
                if key=="cloud1503":
                    assert red>blue+22 and green>blue+17,key
                else:
                    assert blue>red+33 and green>red+33,key
    print(tag,len(shots),rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag = "rites_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":engine(tag,case)
            check(tag,case)
    else:
        unittest.main()
