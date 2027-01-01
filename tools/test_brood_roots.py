"""Witness the oni and attempt both answers at the root shrine, across saves."""
from pathlib import Path
import json
import re
import sys
import unittest

from test_pearl_road import travel,check,CAMP,FULL,OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
LOAD={"clear":"fight","reopen":"gift","second":"pair","recover":"leave"}
SILK={"fight","miss","pending","departed","divided"}
ROOTS={"gift","pair","recover","reserve","stale"}
CASES="fight clear miss pending departed divided gift reopen pair second leave recover reserve stale empty"

def engine(k):
    assert k in CASES.split()
    prior="silk_"+LOAD[k]if k in LOAD else None
    if prior:verify(LOAD[k])
    flags=CAMP+",G1179,G1180"
    party=FULL
    if k not in ("miss","pending","reserve"):flags+=",G1178"
    if k=="pending":flags+=",G1695"
    if k in ("divided","reserve"):
        flags=flags.replace("G1801,","")+",G1160=240"
        party="P101,P102,P103"
    if k in ("departed","stale"):flags+=",G1184,G1187,G1227=179"
    elif k in ("miss","pending","reserve"):flags+=",G1227=176"
    else:flags+=",G1227=177"
    if k in ("gift","reserve","leave","pending","stale"):flags+=",G1153"
    if k=="empty":flags+=",G1182"
    if k in SILK|{"clear"}:
        pos=("M449",63,22)
        steps=["hold right 1286"]
        if k in SILK:steps+=["until G1181 48000","wait 12986","untilmap M449 222000","wait 3302"]
    else:
        pos=("M449",101,30.91)
        flags+=",G1181"
        steps=["face 101 33","wait 1561",TRACE,"hold z 74"]
        if k in ROOTS:steps+=["until G1182 57000"]
        steps+=["wait 3180"]
    travel("silk_"+k,pos,TRACE,flags,party,steps,save=k in LOAD.values(),prior=prior,
           answer="1" if k=="leave" else "0",level="69",seconds=340)
    verify(k)

def verify(k):
    s=check("silk_"+k)
    readings=re.findall(r"^\[SILK\] reading (.+)$",s,re.M)
    print(k,*readings,sep="\n",flush=True)
    road=k in SILK|{"clear"}
    assert len(readings)==(3 if road else 4)
    assert all(" E0 M1 A0 "in line for line in readings)
    start,end=readings[0],readings[-1]
    assert start.split(" G")[0]==end.split(" G")[0]
    assert start.split(" O")[1].split()[0]==end.split(" O")[1].split()[0]
    old=start.split(" G")[1].split()[0]
    new=end.split(" G")[1].split()[0]
    assert new[:2]==old[:2] and old[4:]==new[4:]
    assert new[2]=="1"
    guide=old.startswith("10")
    assert " V000"+str(int(guide))in end
    if k in LOAD:assert "LOADSAVE done"in s
    wins=re.findall(r"^\[RT\] BOT battle shot \d+ M899: (.*)$",s,re.M)
    assert len(wins)==s.count("VICTORY!!!!!!!!!!!!!!!")==int(k in SILK)
    if road:
        assert old[2]==str(int(k=="clear"))
        if k=="clear":
            assert "[SILK-ACT]"not in s
            return
        assert wins==["Oni Spawn, Kumo Brood, Kumo Brood"]
        assert s.count("a carpet of grey silk")==1
        assert s.count("Her pets. Her pets-pets.")==int(guide)
        assert s.count("[SILK-ACT] pets524 guide ")==int(guide)
        for n in ("oni","low","high"):
            for tag in ("silk466","silk1613","pounce886"):
                assert f"[SILK-ACT] {tag} {n} "in s
        assert "[SILK-PROP] silk1613 web "in s
        return
    assert " D7 "in readings[1]
    def inventory(line):
        return tuple(map(int,re.search(r" T(\d+) P(\d+)$",line).groups()))
    before,after=inventory(start),inventory(end)
    if k not in ROOTS:
        assert new==old and after==before and "[SILK-ACT]"not in s
        if k=="leave":assert "The ground hums."not in s and " K010 "in end
        else:assert "The bowl is empty now"in s and " K101 "in end
        return
    assert old[3]=="0" and new[3]=="1"
    assert " K010 "in start and " K101 "in end
    gift=old[4]=="1"
    assert after==(before[0]+2,before[1]+int(gift))
    assert s.count("Got the Naga Pearl x2.")==1
    assert s.count("Got the Spawn Pearl.")==int(gift)
    assert s.count("[SILK-PROP] coils940 gift ")==int(gift)
    assert s.count("[SILK-ACT] thank561 hunter ")==int(gift)
    if gift:
        import math
        for label in ("receive174","receive396","receive662","receive906","thank561","thank921"):
            frame,px,py,pz=map(float,re.search(r"^\[SILK-PALM\] "+label+r" (.+)$",s,re.M)[1].split())
            x,y,z=map(float,re.search(r"^\[SILK-PROP\] "+label+r" gift (.+)$",s,re.M)[1].split())
            assert 44.<=frame<=136. and .045<y-py<.101,(label,frame,y-py)
            if frame>=91.:
                assert .026<math.hypot(x-px,z-pz)<.042,(label,x-px,z-pz)
        assert " A0 "in end
    for n in range(8):assert f"[SILK-PROP] tremor1282 root{n} "in s
    assert "[SILK-PROP] tremor2217 root"not in s
    for n in ("pearl","twin"):
        assert f"[SILK-PROP] coils940 {n} "in s and f"[SILK-PROP] take923 {n} "in s

class Brood(unittest.TestCase):
    def test_preserve(self):
        import brood_roots as w
        room=json.loads((PROJ/"data/map.json").read_bytes())["M449"]
        prior=w.original(room)
        assert {i for i,e in room["event"].items()if prior["event"][i]!=e}=={"#6#","#7#"}
        line=w.route(prior,"#6#")
        self.assertEqual([line[0]["lvar"],line[-1]["gid"]],["G1181",164])
        self.assertEqual([b["lvar"]for b in line[2]["reqs"]],["G1178","G1187"])
        stages={"M449":prior}
        for _ in range(2):
            w.stage(stages)
            self.assertEqual(stages["M449"],room)

    def test_fitted(self):
        import sayo_pearl as pearl,numpy as np
        from foe_fidgets import motion_bytes
        parts,rows,center,fit=pearl.build_track()
        self.assertEqual(len(center),137)
        np.testing.assert_allclose(center[:44],np.repeat(pearl.ORIGIN[None,:],44,axis=0),atol=1e-5)
        self.assertGreater(np.min(fit[:,1]),.012)
        self.assertLess(np.max(np.abs(fit[44:,2])),.00001)
        self.assertLess(np.max(fit[:,3]),.0007)
        # The pearl solver authors the neutral track. The grip pass then
        # fits the elbow while keeping the palm on the same contact path.
        import scene_arms as arms
        from tempfile import TemporaryDirectory
        name="brood_sayo"
        hashes=json.loads(arms.CATALOG.read_text())[name]
        source=motion_bytes(parts,rows)
        self.assertEqual(arms.digest(source),hashes["source"])
        with TemporaryDirectory() as folder:
            path=Path(folder)/(name+".mot")
            path.write_bytes(source)
            rig=arms.load(path)["parts"]
            before=arms.world(rig)
            report={}
            result=arms.correct(name,rig,before,report)
            self.assertIsNotNone(result)
            path.write_bytes(result)
            arms.validate(name,arms.load(path)["parts"],before,report)
        self.assertEqual(arms.digest(result),hashes["result"])
        self.assertEqual(pearl.h.read(arms.PREFIX+name+".mot"),result)
        self.assertIn(pearl.table(center),(PROJ/"plugin/rokugan/RokuganBroodRoots.sk").read_text())
    def test_prizes(self):
        import brood_roots as w
        r=json.loads((PROJ/"data/map.json").read_bytes())["M449"]
        a=w.original(r)["event"]["#7#"]["page"][0]["cmdblock"][1]["cmdblocks"]
        self.assertFalse(a[1])
        self.assertEqual((a[0][2]["itemid"],a[0][2]["num"]),("A165",2))
        self.assertEqual(a[0][4]["reqs"][0]["lvar"],"G1153")
        self.assertEqual(a[0][4]["cmdblocks"][0][1]["itemid"],"I444")
        self.assertEqual(a[0][5]["lvar"],"G1182")

if __name__=="__main__":
    for case in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(case)
