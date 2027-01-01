"""The two allied riders leave after X048, before the encounter at the shrine."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key
import river_charge as raid

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
MARKS="""warehouses815 lattice2388 lattice3596 shizue917 gusai789 lift370 lift1461 links3200
    nick4141 pebble5501 pebble6660 wrap8393 luck1160 notice490 shizueWatching1197 bow2931 mist5678""".split()
VISITS={"rest":1,"later":4,"eight":8,"stop":3}


class ShrineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps=json.loads((PROJECT/"data/map.json").read_bytes())
        raw=raid.original(maps["M240"],"M240")
        cls.before=raid.block(raw)
        rooms={"M240":deepcopy(raw)}
        raid.stage(rooms)
        cls.after=raid.block(rooms["M240"])

    def test_lines_and_direction(self):
        messages=self.after[28:39:2]
        self.assertEqual(messages,self.before[18:24])
        self.assertEqual([key(c["name"],c["text"]) for c in messages],[
            "-1480571128","-534674061","-1224625450","1116214995","-959049676","874359051"])
        self.assertEqual([messages[1][k] for k in ("name","act","emo","zoom")],
                         ["Akodo Shizue","point","angry",True])
        self.assertEqual([c["code"] for c in self.after[27:40:2]],
            [raid.SHRINE+'"'+k+'");' for k in ("warehouses","shizue","gusai","lift","luck","notice","end")])

    def test_ally_cleanup_and_decision(self):
        self.assertEqual(self.after[24]["gid"],48)
        self.assertEqual([(c["playerid"],c["op"]) for c in self.after[25:27]],
                         [("P127",0),("P128",0)])
        self.assertEqual(self.after[40:],self.before[24:])
        end=self.after[40:]
        self.assertEqual([c["lvar"] for c in end[:2]],["G443","G442"])
        self.assertEqual([end[3]["text0"],end[3]["text1"]],["Rest and save.","Not yet."])
        self.assertEqual(end[3]["cmdblocks"][0][-1]["key"],"menu_save")
        self.assertEqual(end[3]["cmdblocks"][1],[])
        self.assertEqual(end[-1]["dest"]["mapid"],"M242")
        self.assertIn("G1398",end[2]["code"])
        self.assertIn("G1398",end[4]["code"])

    def test_lacquer_grip_and_boot_support(self):
        import numpy as np
        import human_fit as fit
        import broken_shrine_assets as assets
        path="native_environment/relic_hands"
        self.assertTrue(all(len(p["keys"])==410 for p in fit.motion(path)))
        for name,start,frames in (("side_hojiki",0,333),("side_lionrider",333,77)):
            size=.01125*np.array(fit.table("native_chara/roster.json")[name]["proportions"])
            kit=fit.person(name,runtime=True)
            body=fit.mesh("native_human/"+name)[0]
            coat=fit.mesh(kit[1]["path"])[0]
            feet=coat.points[:,1]<29.
            foot_weights=coat.weights()[feet]
            chunks=[]
            for side in ("N","F"):
                names=tuple(k+side for k in ("hand",)+assets.FINGERS)
                ix=[j for j,b in enumerate(body.bones) if b.startswith(names)]
                w=body.weights()
                use=w[:,ix].sum(1)>.65
                chunks.append((body.points[use],w[use]))
            for f in range(frames):
                pose=fit.frame(path,start+f)
                ps=fit.skin(coat.points[feet],foot_weights,coat.bones,pose)*size
                self.assertTrue(0.<=ps[:,1].min()<.001,(name,f,ps[:,1].min()))
                if start or f>85:
                    continue
                dx,h=assets.case_position(f)
                for s,(v,w) in zip((-1,1),chunks):
                    p=fit.skin(v,w,body.bones,pose)*size
                    d=np.maximum(abs(p[:,0]-.342)-.043,0.)
                    gap=np.sqrt((p[:,2]-s*(.184+dx))**2+(p[:,1]-.708-h)**2+d*d).min()-.009
                    self.assertLess(abs(gap),.001,(f,s,gap))


def check(tag,case):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|BOT evalf .* threw|NOT reached|Forest (?:field|cast) unavailable",log)
    rows=re.findall(r"^\[RELIC\] (\w+) C(\d+) P(\d+) T(\d+) A(\w+) G10$",log,re.M)
    assert [k for k,*_ in rows]==(MARKS[:10] if case=="stop" else MARKS),rows
    for k,n,p,t,a in rows:
        assert (folder/f"{tag}_{k}.png").stat().st_size>4096,k
        assert int(p)>=1 and (int(n)>=1 or k=="warehouses815"),k
        if k=="shizue917":
            assert a=="point_hold",a
        if k=="wrap8393":
            assert t=="3"
    teams=re.findall(r"^\[RELIC-TEAM\] (\w+) (P[\d,P]+) G(\d\d)$",log,re.M)
    assert [k for k,p,g in teams]==["enter","fight","aftermath","after"],teams
    assert [g for k,p,g in teams]==["00","10","10","11"],teams
    enter,battle,returned,end=[p.split(",") for k,p,g in teams]
    assert len(enter)==VISITS[case] and enter[0]=="P103"
    assert battle==enter+["P127","P128"][:max(0,4-len(enter))] and returned==enter,teams
    # M242 can immediately seat Haruki in an unoccupied slot in the
    # castle reception. The two temporary riders are already gone.
    guest=["P104"] if "[RT] crossover: P104 joins P103 " in log else []
    assert end==enter+guest,teams
    assert log.count("[RT] CLOSEUP Akodo Shizue act=point zoom=true found=0")==1
    assert "[RT] BUST shizue/angry.png" in log
    assert "[RELIC-CLEAR] visible0 party0 leader1 mist1 lamp0" in log
    assert "[RELIC-END] M242 7 22.00 W0" in log
    assert log.count("A week later.")==1 and log.count("Then it shouldn't stand next to one!")==1
    rest=case=="rest"
    assert ("CHOICE 0: Rest and save." if rest else "CHOICE 1: Not yet.") in log
    assert log.count("[RT] skip menu_save (test player)")==int(rest)
    assert log.count("Rested. HP and MP restored.")==int(rest)
    print(tag,len(rows),teams,flush=True)


def visit(label,case,recheck):
    assert re.fullmatch(r"[a-z0-9]+",label)
    tag=f"relic_{label}_{case}"
    if not recheck:
        import playbot
        steps=["wait 3508",TRACE,"warp M240 70 10","untilmap M242 175000","wait 1300",TRACE]
        party=",".join(["P100","P101","P102"][:VISITS[case]-1])
        _,late=playbot._launch(tag,"M903",27.5,22.5,steps,lead="P103",lv="70",party=party,
            vars_="G441,G1162=1",choice="0,1" if case=="rest" else "1,1",
            hidden=True,laptop=True,fast=True,quiet=True,secs=230,
            extra=[tag,"clock 22","clockspeed 0","encinc 0"])
        assert not late
    check(tag,case)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:] or VISITS:
            visit(sys.argv[2],case,sys.argv[1]=="--verify")
    else:
        unittest.main()
