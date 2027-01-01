"""Akodo family council, before Haruki joins. Native tests accept a shared gate visit."""
from pathlib import Path
import json
import re
import sys
import unittest

import lion_gate as gate

ROOT=Path(__file__).resolve().parents[1]
MAP=ROOT/"_tools/rpgcobo-tool/project/data/map.json"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
SAMPLES="family392 family1765 casework932 refusal978 interrupt392 interrupt1158 truth863 uncle1170 war871 rare869".split()


class HallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room=json.loads(MAP.read_bytes())["M242"]

    def test_council_order_and_voice(self):
        from copy import deepcopy
        from pack_voices import key
        source=gate.original(self.room,"M242")
        project={"M242":deepcopy(source)}
        gate.stage(project)
        staged=deepcopy(project)
        gate.stage(project)
        self.assertEqual(staged,project)
        self.assertEqual(gate.original(staged["M242"],"M242"),source)
        commands=gate.block(staged["M242"],12)
        raw=gate.block(source,12)
        self.assertEqual(len(raw),20)
        self.assertEqual([raw[n]["lvar"] for n in (0,15)],["G446","G444"])
        start=next(i for i,c in enumerate(commands) if c.get("code","").startswith(gate.COUNCIL))
        self.assertEqual(commands[start-1]["code"],gate.PORTAL+'"end");')
        for i,cue in enumerate(gate.HALL):
            self.assertEqual(commands[start+2*i]["code"],gate.COUNCIL+f'"{cue}");')
            self.assertEqual(commands[start+2*i+1],raw[7+i])
        self.assertEqual([key(c["name"],c["text"]) for c in raw[7:15]],
            ["-2016985799","1234455530","397012253","709795838",
             "1161424910","1078377173","-454794701","1554176020"])
        self.assertTrue(raw[12]["zoom"])
        self.assertEqual(raw[12]["emo"],"worried")
        self.assertEqual(raw[17]["code"],'::Rokugan.crossJoin( "P104");')
        self.assertNotIn(gate.COUNCIL,str(gate.block(staged["M242"],20)))

    def test_packed_poses(self):
        import numpy as np
        import human_fit as fit
        from lion_hall_assets import ROLES,CUTS,gesture
        motion="native_environment/lion_hall"
        n=CUTS[-1]+1
        self.assertEqual(n,355)
        self.assertTrue(all(len(p["keys"])==4*n for p in fit.motion(motion)))
        for i,role in enumerate(ROLES):
            size=.01125*np.array(fit.table("native_chara/roster.json")[role]["proportions"])
            shoes=fit.mesh(fit.person(role,runtime=True)[1]["path"])[0]
            sole=shoes.points[:,1]<9.
            weights=shoes.weights()[sole]
            for f in range(n):
                world=fit.frame(motion,n*i+f)
                for side,c in (("F",1),("N",-1)):
                    displacement=(world["hand"+side][3,:3]-gesture(i,c,f)[0])*size
                    self.assertLess(np.linalg.norm(displacement),.0006,(role,f))
                if f in CUTS or f%13==0:
                    ps=fit.skin(shoes.points[sole],weights,shoes.bones,world)*size
                    ground=1.512 if i==0 else 1.
                    low=ps[:,1].min()+(1.5171,1.0051,1.0055,1.0004)[i]-ground
                    self.assertTrue(0.<=low<.001,(role,f,low))


def run(label,case):
    import playbot
    assert re.fullmatch(r"[a-z0-9]+",label)
    assert case in ("cut","eight","solo")
    tag="hall_"+label+"_"+case
    steps=["wait 3402",TRACE,"warp M242 56 10","until G444 127000","wait 12427",TRACE]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,lead="P103",lv="37",
        party="P100,P102" if case=="cut" else "",vars_="G442,G443,G1162=1",choice="1",
        hidden=True,laptop=True,fast=True,quiet=True,secs=196,
        extra=[tag,"clock 13","clockspeed 0","encinc 0"])
    assert not late
    return tag


def verify(tag):
    dest=ROOT/"_art/preview/bot"/tag
    log=(dest/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|BOT evalf .* threw|NOT reached|Forest (?:field|cast) unavailable",log)
    cut=tag.endswith("_cut")
    crew=re.findall(r"^\[FAMILY-ENTER\] (\S+)$",log,re.M)
    assert len(crew)==1,crew
    team=crew[0].split(",")
    if tag.endswith("_eight"):
        assert len(team)==8 and sorted(team)==["P10"+str(i) for i in range(8)],team
    else:
        assert team==(["P103","P100","P102"] if cut else ["P103"]),team
    samples=SAMPLES[:5] if cut else SAMPLES
    rows=re.findall(r"^\[FAMILY\] (\w+) (.*)$",log,re.M)
    assert [key for key,detail in rows]==samples,rows
    for key,detail in rows:
        props=10 if key in ("uncle1170","refusal978") else 8
        assert detail==f"C4 H{props} G10 B1 side_hiruto side_hojato side_gusai trav_shizue T"+crew[0],detail
        assert (dest/(tag+"_hall_"+key+".png")).stat().st_size>4096
    assert ("[FAMILY-CUT] V0 B1" in log)==cut
    assert "[FAMILY-EXIT] O0 V0 T"+crew[0]+"\n" in log
    if "P104" not in team:team.append("P104")
    assert "[FAMILY-END] M242 free1 board1 hero1 G11 T"+",".join(team)+"\n" in log
    assert log.count("CHOICE 1: Not yet.")==1
    print(tag,len(samples),"group",crew[0],"->",",".join(team))


if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in sys.argv[3:]:verify(run(sys.argv[2],case))
    elif sys.argv[1:2]==["--verify"]:
        for tag in sys.argv[2:]:verify(tag)
    else:unittest.main()
