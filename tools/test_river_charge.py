"""Check X048 with two, one or no free ally slots and the unchanged W2 seam."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import river_charge as raid

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
TEAM={"solo":1,"pair":2,"third":3,"full":4,"stop":3,"eight":8,"resume":1}
SHOTS="bank661 torch520 torch1890 burn718 scout607 grin517 warn344 horses714 rush757 rush1612 rush2622 rush3198".split()


class Raid(unittest.TestCase):
    def setUp(self):
        maps=json.loads((ROOT/"_tools/rpgcobo-tool/project/data/map.json").read_bytes())
        loaded=maps["M240"]
        before=raid.original(loaded,"M240")
        room={"M240":deepcopy(before)}
        raid.stage(room)
        once=deepcopy(room["M240"])
        raid.stage(room)
        self.assertEqual(once,room["M240"])
        self.assertEqual(raid.original(once,"M240"),before)
        if raid.CHARGE in str(loaded):
            self.assertEqual(once,loaded)
        self.old,self.new=map(raid.block,(before,once))

    def test_chronology(self):
        self.assertEqual(len(self.new),len(self.old)+16)
        self.assertEqual(self.new[18:27],self.old[9:18])
        self.assertEqual(self.new[-12:],self.old[24:])
        self.assertEqual([i for i,c in enumerate(self.new) if c.get("gid")==48],[24])
        self.assertEqual(self.new[17]["code"],raid.CHARGE+'"end");')
        self.assertEqual(self.new[-13]["code"],raid.SHRINE+'"end");')
        self.assertEqual([c["code"] for c in self.new if c.get("code","").startswith(raid.CHARGE)],
                         [raid.CHARGE+'"'+k+'");' for _,k in raid.RIDERS])

    def test_trigger_and_slots(self):
        for cap in (4,8):
            for n in range(1,cap+1):
                for guests in ((),("P127",),("P128",),("P127","P128")):
                    if len(guests)>=n:
                        continue
                    ids=["P103"]+[f"traveler{i}" for i in range(n-1-len(guests))]+list(guests)
                    both=[]
                    for block in [self.old,self.new]:
                        members=ids.copy()
                        for i,c in enumerate(block):
                            if c.get("cmd")=="cmd_if" and "partyCap" in block[i-1].get("code",""):
                                p=c["cmdblocks"][0][0]["playerid"]
                                if p not in members and len(members)<cap:
                                    members.append(p)
                            elif c.get("gid")==48:
                                both.append(tuple(members))
                            elif c.get("cmd")=="cmd_memberop" and c["playerid"] in members:
                                members.remove(c["playerid"])
                        self.assertEqual(members,[p for p in ids if p not in guests])
                    self.assertEqual(both[0],both[1])
                    self.assertLessEqual(len(both[0]),cap)
                    self.assertEqual(len(set(both[0])),len(both[0]))

    def test_torch_in_hand(self):
        import numpy as np
        from human_fit import Mesh,frame,mesh,read,skin
        from river_charge_assets import RIDER
        torch=Mesh(read("resource/native_environment/raid_torch.mdl")).points/32.
        shaft=torch[abs(torch[:,1]-.196)<.0003]
        radius=np.linalg.norm(shaft[:,[0,2]],axis=1).mean()
        self.assertAlmostEqual(radius,.017,delta=.0001)
        body=mesh("native_human/side_gusai")[0]
        w=body.weights()
        joints=("handN","littleN","indexN","middleN","thumbN","ringN")
        ids=[i for i,b in enumerate(body.bones) if b.startswith(joints)]
        ix=w[:,ids].sum(1)>.4
        for f in (0,11,22,35,46,66,74,75,82,87,92):
            a=frame("native_environment/raid_captain",f)
            grip=(skin(body.points[ix],w[ix],body.bones,a)-a["handN"][3,:3])*RIDER
            gap=np.linalg.norm(grip[:,[0,2]]-[.046,.052],axis=1)-radius
            self.assertLess(abs(gap.min()),.0005,(f,gap.min()))


def check(tag,case):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|BOT evalf .* threw|NOT reached|Forest (?:field|cast) unavailable",log)
    assert "[RAID-END] M242 190.0000 7 22.0000 G11 W0" in log
    assert log.count("A week later.")==1
    if case=="resume":
        assert "[RAID]" not in log and "victory bonus:" not in log
        return
    rows=re.findall(r"^\[RAID\] (\w+) A(\d+) C(\d) T1 G10$",log,re.M)
    assert [k for k,a,c in rows]==(SHOTS[:10] if case=="stop" else SHOTS),rows
    for k,a,c in rows:
        assert int(c)==(3 if k.startswith("rush") else 0) and int(a)==7+int(c),(k,a,c)
        assert (folder/(tag+"_"+k+".png")).stat().st_size>4096
    def team(mark):
        rows=re.findall(r"^\[RIDERS-"+mark+r"\] (P\d+(?:,P\d+)*) G\d\d$",log,re.M)
        assert len(rows)==1,(mark,rows)
        return rows[0].split(",")
    before=team("ENTER")
    assert len(before)==TEAM[case] and before[0]=="P103"
    added=["P127","P128"][:max(0,4-len(before))]
    assert team("X048")==before+added and team("RETURN")==before
    assert "[RIDERS-RELEASE] clear1 objects0 lamp0" in log
    if case=="stop":
        assert "[RIDERS-STOP] free1 hero1" in log
    assert "victory bonus:" in log and log.count("The warehouses burn.")==1
    print(tag,len(rows),before,added,flush=True)


def launch(label,case):
    import playbot
    n=TEAM[case]
    party=",".join(["P100","P101","P102"][:n-1])
    tag="charge_"+label+"_"+case
    assert re.fullmatch(r"[a-z0-9]+",label)
    steps=["wait 3508",TRACE,"warp M240 70 10","untilmap M242 175000","wait 1300",TRACE]
    flags="G441,G1162=1"
    start=("M903",27.5,22.5)
    if case=="resume":
        flags+=",G442,G443,G1398=2"
        # A saved W2 resumes from the map owning the original command block.
        start=("M240",70.,10.)
        steps=steps[3:]
    _,late=playbot._launch(tag,*start,steps,lead="P103",lv="70",party=party,
        vars_=flags,choice="1",hidden=True,laptop=True,fast=True,quiet=True,secs=230,
        extra=[tag,"clock 22","clockspeed 0","encinc 0"])
    assert not late


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":
                launch(sys.argv[2],case)
            check("charge_"+sys.argv[2]+"_"+case,case)
    else:
        unittest.main()
