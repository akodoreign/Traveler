"""Exercise both Akodo Castle entrances and the unchanged guest loan boundaries."""
from copy import deepcopy
from pathlib import Path
from itertools import product
import json
import re
import sys
import unittest

import lion_gate as gate

ROOT=Path(__file__).resolve().parents[1]
MAP=ROOT/"_tools/rpgcobo-tool/project/data/map.json"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
LION="banners747 banners2538 prince611 invite516 magistrate817 scroll707 scroll1614 scroll2508 scroll2866 scroll3086 scroll3579 scroll4597 scroll5321".split()
PHOENIX="arrival704 arrival2717 quiet621 go518 steps334 steps848 steps1558 steps2169 steps2634 introduction964 reason664 stone716".split()
CASES={"lion":(12,()),"phoenix":(20,()),"mixed":(12,("P104","P100","P101")),
       "again":(20,("P103","P102")),"stop":(12,("P102",)),
       "halt":(20,("P105",)),"board":(12,())}


class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        live=json.loads(MAP.read_bytes())["M242"]
        cls.raw=gate.original(live,"M242")
        work={"M242":deepcopy(cls.raw)}
        gate.stage(work)
        cls.room=work["M242"]
        if gate.PORTAL in str(live):
            assert cls.room==live

    def test_order(self):
        work={"M242":deepcopy(self.room)}
        gate.stage(work)
        self.assertEqual(work["M242"],self.room)
        self.assertEqual(gate.original(self.room,"M242"),self.raw)
        for eid,added,who in ((12,18,"P104"),(20,9,"P103")):
            b=gate.block(self.room,eid)
            self.assertEqual(len(b),len(gate.block(self.raw,eid))+added)
            join=[i for i,c in enumerate(b) if "crossJoin" in c.get("code","")]
            self.assertEqual(len(join),1)
            self.assertEqual(b[join[0]-1]["code"],gate.PORTAL+'"end");')
            self.assertIn(who,b[join[0]]["code"])
        self.assertEqual(self.raw["event"]["#25#"],self.room["event"]["#25#"])

    def test_trigger(self):
        for values in product((False,True),repeat=5):
            flags=dict(zip(("G442","G446","G585","G598","G600"),values))
            for eid,active in ((12,values[0] and not values[1]),
                         (20,values[2] and values[3] and not values[4])):
                p=self.room["event"][f"#{eid}#"]["page"][1]
                self.assertEqual(p["trigger"],6)
                for node in (p,p["cmdblock"][0]):
                    self.assertEqual(all(flags[c["lvar"]]==c["rvar"] for c in node["reqs"]),active)

    def test_steps(self):
        import numpy as np
        from human_fit import mesh,skin,frame
        from lion_gate_assets import SHIZUE
        boots=mesh("native_tailoring/L_shizue")[0]
        sole=boots.points[:,1]<7.
        wt=boots.weights()[sole]
        for f in range(85):
            pose=frame("native_environment/embassy_gate",f)
            p=skin(boots.points[sole],wt,boots.bones,pose,1.045)*SHIZUE/[1.045,1.,1.045]
            # Measured risers of M242's installed town_door_stoop_half.
            floor=np.where(p[:,0]<.13725,.4981,np.where(p[:,0]<.40728,.2482,0.))
            delta=p[:,1]-floor
            self.assertLess(abs(delta.min()),.002,(f,delta.min()))

    def test_bows(self):
        import numpy as np
        from human_fit import mesh,skin,frame,Mesh,read
        from lion_gate_assets import HARUKI
        scroll=Mesh(read("resource/native_environment/embassy_scroll.mdl")).points/32.
        paper=scroll[abs(scroll[:,1]-.11)<.0002]
        radius=np.linalg.norm(paper[:,[0,2]],axis=1).max()
        self.assertAlmostEqual(radius,.0192,delta=.0001)
        body=mesh("native_human/trav_haruki")[0]
        w=body.weights()
        ids=[i for i,n in enumerate(body.bones) if n.startswith(
            ("handN","thumbN","indexN","middleN","littleN","ringN"))]
        use=w[:,ids].sum(1)>.46
        heights=[]
        for f in range(131):
            pose=frame("native_environment/embassy_gate",85+f)
            heights.append(pose["head"][3,1]*HARUKI[1])
            if f<=65:
                p=skin(body.points[use],w[use],body.bones,pose)
                hand=(p-pose["handN"][3,:3])*HARUKI
                gap=np.linalg.norm(hand[:,[0,2]]-[.045,.05],axis=1).min()-radius
                self.assertLess(abs(gap),.0006,(f,gap))
        for peak,rest in ((14,24),(36,47),(59,69),(112,130)):
            self.assertGreater(heights[rest]-heights[peak],.025)


def launch(label,case,hall=False):
    import playbot
    eid,party=CASES[case]
    lion=eid==12
    name="gate_"+label+"_"+case
    assert re.fullmatch(r"[a-z0-9]+",label)
    flags="G442,G443" if lion else "G585,G598"
    if case=="again":
        flags+=",G442,G443,G444,G446"
    warp="warp M242 56 "+("10" if lion else "12")
    steps=["wait 3402",TRACE,warp,"until "+("G444" if lion else "G1227")+" 127000",
           "wait "+("12427" if lion else "2366"),TRACE]
    if hall:
        assert lion and case!="board"
        observe="evalf "+str(Path(__file__).resolve().with_name("test_lion_hall.sk"))
        steps.insert(2,observe)
        steps.append(observe)
    if case=="board":
        # M281 immediately runs its garden scene. There is no idle frame for untilmap.
        steps+=["until G1202 72000","wait 981"]
    else:
        steps+=["warp M903 27.5 22.5","wait 1801",warp,"wait 3425",TRACE]
    _,late=playbot._launch(name,"M903",27.5,22.5,steps,lead="P103" if lion else "P104",lv="37",
        party=",".join(party),vars_=flags+",G1162=1",choice="0" if case=="mixed" else "1",
        hidden=True,laptop=True,fast=True,quiet=True,secs=225,
        extra=[name,"clock 13","clockspeed 0","encinc 0"])
    assert not late


def check(label,case):
    eid,party=CASES[case]
    lion=eid==12
    name="gate_"+label+"_"+case
    dest=ROOT/"_art/preview/bot"/name
    log=(dest/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|BOT evalf .* threw|NOT reached|Forest (?:field|cast) unavailable",log)
    expected=LION if lion else PHOENIX
    if case=="stop":expected=expected[:9]
    if case=="halt":expected=expected[:7]
    rows=re.findall(r"^\[GATE\] (\w+) A(\d+) P(\d+) D(\d+) L(\d+) Y(-?[\d.]+)$",log,re.M)
    assert [k for k,*_ in rows]==expected,rows
    for k,a,p,d,l,y in rows:
        scroll=k.startswith("scroll")
        assert int(d)==eid and int(l)==1
        assert int(p)==(1 if scroll else 4)
        assert int(a)==(3 if scroll else 8 if lion else 9),(k,a)
        if scroll and k in ("scroll3579","scroll4597","scroll5321"):
            assert abs(float(y)-2.0202)<.0005,(k,y)
        assert (dest/(name+"_"+k+".png")).stat().st_size>4096
    starter,other=("P103","P104") if lion else ("P104","P103")
    crew=[starter,*party]
    if other not in crew:crew.append(other)
    flags="110" if lion else "111" if case=="again" else "001"
    tail=(" G"+flags+" J"+str(int(other not in party))+" T"+",".join(crew))
    assert log.count("[GATE-END] clear1 objects0 board1 hero1"+tail)==(1 if case=="board" else 2)
    angles=re.findall(r"^\[GATE-DOOR\] (\w+) ([\d.]+) ([\d.]+)$",log,re.M)
    assert len(angles)==(2 if case=="board" else 3),angles
    assert angles[0][0]==("scroll707" if lion else "steps848") and float(angles[0][1])<.002,angles
    for mark,real,expected in angles[1:]:
        assert mark=="release" and abs(float(real)-float(expected))<.002,angles
        assert (float(real)>.7)==(lion or case=="again"),angles
    assert log.count("cross" + "over: "+other+" joins ")==int(other not in party)
    assert log.count("three times, drops a scroll")==int(lion)
    assert log.count("The young tactician steps down from her lord's side.")==int(not lion)
    if not lion and case!="halt":
        assert "[GATE-ANSWER] happy 87.000 90.875" in log
    if case in ("stop","halt"):assert "[GATE-STOP] clear1 hero1" in log
    if case=="board":
        assert log.count("The stones click for a long time.")==1
        # The garden autorun sets G1202 before the entrance is logged.
        assert (log.index("The stones click for a long time.")<
                log.index("[RT] BOT flag G1202 set")<log.index("[RT] ARRIVE M281"))
    if case=="mixed":assert "Rested. HP and MP restored." in log
    print(name,len(rows),crew,flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        hall=sys.argv[-1]=="withhall"
        for case in sys.argv[3:-1] if hall else sys.argv[3:]:
            if sys.argv[1]=="--engine":
                launch(sys.argv[2],case,hall)
            check(sys.argv[2],case)
    else:
        unittest.main()
