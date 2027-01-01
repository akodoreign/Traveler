"""Count the parasols, preserve the foreign encounter and check both readings."""
from pathlib import Path
import json
import re
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

BASE="G060=12,G300,G301,G302,G303,G305,G307,G308,G328,G309,G310,G312,G313,G315,G316,G319=3,G320,G321,G334,G2512,G2531"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
ACTIVE={"dance","reserve","rear","stop"}
SHOTS="garden691 garden2247 garden3132 garden4577 blue669 blue2045 blue3462 blue4671".split()


def engine(k):
    tag="paper_"+k
    assert k in ACTIVE|{"later","before"}
    flags=BASE+("" if k=="before" else ",G2532")+(",G2533" if k=="later" else "")
    if k=="reserve":flags+=",G1160=2"
    lead="P104" if k in ("reserve","rear") else "P101"
    visit=["warp M201 86 24","wait 2739"]
    command=["wait 7131",TRACE]+visit
    if k in ACTIVE:command+=["until G2533 113000","wait 1560",TRACE,"warp M202 72 26","wait 2903"]+visit
    command+=["wait 2600",TRACE,"shot "+tag+"_return","wait 1245"]
    _,late=playbot._launch(tag,"M202",72,26,command,vars_=flags,lead=lead,party="P101" if k=="rear" else "",
            lv="63",hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 13.2"],secs=175)
    assert not late
    verify(k)


def verify(k):
    tag="paper_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished" in s
    active=k in ACTIVE
    for text in ("The bandits have opened them.","Ninety-nine umbrellas, folded."):
        assert s.count(text)==int(active),text
    assert s.count("You let him.")==int(k=="reserve")
    assert s.count("Rensei lets him.")==int(active and k!="reserve")
    assert s.count("rt_victory.ogg")==int(active)
    rows=[l.split("[GARDEN-RAIN] ")[1]for l in s.splitlines()if "[GARDEN-RAIN] " in l]
    expected=SHOTS if active else []
    if k=="stop":expected=SHOTS[:6]
    poses=[l for l in rows if not l.startswith(("read ","stop "))]
    assert [x.split()[0] for x in poses]==expected,rows
    actor="trav_haruki" if k=="reserve" else "trav_rensei"
    for i,(label,line)in enumerate(zip(expected,poses)):
        assert line.endswith(" M0 U1 A2 "+("P4 C99 B1 -" if i<4 else "P2 C99 B1 "+actor)+" EP400"),line
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
    assert s.count("[GARDEN-RAIN] stop ")==int(k=="stop")
    checks=[l for l in rows if l.startswith(("read ","stop "))]
    assert sum(l.startswith("read ")for l in checks)==1+int(active)
    assert all(" M1 U0 A0 P0 C0 B0 - -"in l for l in checks),checks
    assert " G"+("001" if k=="before" else "110" if k=="reserve" else "111")+" "in rows[-1]
    grip=re.findall(r"\[PAPER-FIT\] (.+)",s)
    assert len(grip)==len(poses)
    for line in grip:
        label,x,y,z,u,v,w=line.split()
        gap=((float(x[1:])-float(u[1:]))**2+(float(z)-float(w))**2)**.5
        assert .0538<=gap<=.0542 and abs(float(v)-float(y)-.003)<.0002,line
    print(tag,len(poses),"poses",checks[-1],flush=True)


class Umbrellas(unittest.TestCase):
    def test_original(self):
        import paper_rain as e
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        room=maps["M201"]
        import iaijutsu_advice
        from copy import deepcopy
        # Reverse the later duel pass first. Both routes retain the same
        # bandit fight, with the wooden sword choice only for Rensei.
        staged=deepcopy(room)
        rows=e.story(staged)
        lookup,branch=rows[3:5]
        self.assertIn('"P101"',lookup['code'])
        self.assertEqual(branch['reqs'],[dict(lvar='W',op='==',rvar=True)])
        (choice,),(fight,)=branch['cmdblocks']
        normal,bout=choice['cmdblocks']
        self.assertEqual(normal,[fight])
        self.assertEqual([c['gid'] for c in bout if c['cmd']=='cmd_battle1'],[179])
        self.assertEqual(bout[-1]['cmdblocks'][1][-1],dict(cmd='cmd_ret'))
        rows[3:5]=[fight]
        original=e.original(staged)
        loc=original["event"]["#85#"]
        self.assertEqual(loc["pos"][:3],[86,4,24])
        self.assertEqual(loc["reqs0"],[dict(lvar="G2532",op="==",rvar=True),dict(lvar="G2533",op="==",rvar=False)])
        a=e.story(original)
        self.assertEqual((a[1]["mapid"],a[1]["gid"]),("M203",7))
        fight,=[b for b in maps["M203"]["encount"]if b["gid"]==7]
        self.assertEqual((fight["mapid"],[f["id"]for f in fight["enemies"]]),("M822",["E662"]*2))
        self.assertEqual(a[2]["reqs"],[dict(lvar="RESULT",op="==",rvar=1)])
        win,=a[2]["cmdblocks"]
        self.assertIn("Rensei lets him",win[0]["cmdblocks"][0][0]["text"])
        self.assertIn("You let him",win[0]["cmdblocks"][1][0]["text"])
        self.assertEqual(win[-1]["lvar"],"G2533")
        maps["M201"]=original
        for _ in range(2):
            e.stage(maps)
            iaijutsu_advice.stage(maps)
            self.assertEqual(original,room)

    def test_counts(self):
        import garden_parasols as p
        rows=p.rows()
        self.assertEqual(len(rows),98)
        self.assertNotIn(p.BLUE,[c for _,_,c in rows]+[p.WARM[0]])
        self.assertGreater(min((x-u)**2+(z-v)**2 for i,(x,z,_)in enumerate(rows)for u,v,_ in rows[:i]),.67**2)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
