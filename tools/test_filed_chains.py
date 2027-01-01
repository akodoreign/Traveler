"""Native proof from the cell threshold through the real troll battle and both choices."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import numpy as np
import filed_chains as story
import filed_chains_assets as art
import human_fit as h

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CREW="P100,P123,P120,P124"
FULL="P106,P101,P107,P102,P103,P104,P105,P100"
BEFORE="rock467 rock1407 rock2585 rock3618 borrowed903 strings968 beauty784 warning1473".split()
AFTER="bind626 bind1301 bind1845 bind2520 bind3912 afraid1650".split()
CHOOSE=["spare728 spare1903 spare2377".split(),"mercy662 mercy1436 mercy2305".split()]
CASES=("spare","eight","cut","late","prior")


class CellChecks(unittest.TestCase):
    def test_reversible_cell(self):
        maps=json.loads((h.PROJECT/"data/map.json").read_bytes())
        room=maps["M150"]
        rows=lambda r:r["event"]["#5#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
        raw=story.original(room,"M150")
        self.assertEqual(str(room).count("::Rokugan.filedChains("),11)
        self.assertNotIn("::Rokugan.filedChains(",str(raw))
        self.assertEqual(raw["event"]["#4#"],room["event"]["#4#"])
        world={"M150":deepcopy(raw)}
        for _ in range(2):
            story.stage(world)
            self.assertEqual(world["M150"],room)
        live=rows(room)
        battle=live.index(rows(raw)[6])
        self.assertEqual(live[battle-1:battle+2],[story.cue("end"),rows(raw)[6],story.cue("bind")])
        self.assertEqual(live[-4:],[story.cue("end"),*rows(raw)[-3:]])
        self.assertEqual(live[0],rows(raw)[0])
        broken=deepcopy(room)
        rows(broken).pop(1)
        with self.assertRaises(ValueError):
            story.original(broken,"M150")

    def test_packed_motion(self):
        for name,make in (("hands",art.hands),("wake",art.wake)):
            self.assertEqual(h.read("resource/native_environment/puppet_"+name+".mot"),make())
        for name in ("iron","pin","straw","cuffs","veil"):
            m=h.mesh("native_environment/puppet_"+name)[0]
            self.assertGreater(len(m.points),30)
        for f in range(0,106,5):
            a=h.frame(art.WAKE,f)
            # Do not fold the creature's negative scale into the rotation.
            for bone in ("root","head"):
                forward=h.frame(art.GIANT,0)[bone][:3,:3]
                self.assertTrue(np.all(np.diag(a[bone][:3,:3]@forward.T)>.58))
            for arm in ("arm1","arm-1","leg1","leg-1"):
                self.assertTrue(np.allclose(a[arm],h.frame(art.WAKE,0)[arm]))

    def test_grips(self):
        for t in range(81):
            pose=h.frame(art.HANDS,t)
            for s,hand in ((-1,"handN"),(1,"handF")):
                pivot=pose[hand][3,:3]*art.WORKER
                center=np.array([.36+.041*art.tilt(t),.58-.018*art.tilt(t),.133*s])
                self.assertLess(np.linalg.norm((center-pivot)-[.066,-.014,0.]),.0006)
        for t in range(46):
            pose=h.frame(art.HANDS,201+t)
            wrist=pose["handN"][3,:3]*art.SCOUT
            cap=np.array([.381,.62+.144*(1.-art.smooth(t,20.,37.)),-.151])
            self.assertLess(np.linalg.norm((cap-wrist)-[.073,-.075,0.]),.0006)


    def test_hand_to_hand(self):
        # Natsuko reaches across the near edge of the straw. Measure
        # fingertip clearance above the other hand's actual triangles.
        worker=h.mesh("native_human/EP429")[0]
        scout=h.mesh("native_human/trav_natsuko")[0]
        wi,si=worker.weights(),scout.weights()
        tri=np.concatenate(worker.faces).astype(int).reshape(-1,3)
        digit=si[:,[n.startswith("indexF") for n in scout.bones]].sum(1)>.6
        for t in (37,43,52,59):
            pose=h.frame(art.HANDS,266+t)
            finger=h.skin(scout.points[digit],si[digit],scout.bones,pose,1.075)
            finger*=art.SCOUT/[1.075,1.,1.075]
            tip=np.column_stack((-finger[:,2],finger[:,1],finger[:,0]))+[.651,-.00298,-.8335]
            pose=h.frame(art.HANDS,81+t)
            body=h.skin(worker.points,wi,worker.bones,pose,1.035)*.013
            p=(body+[0.,.009,0.])[tri]
            p=p[(p[:,:,0].max(1)>.4)&(p[:,:,2].min(1)<-.3)]
            a=p[:,0]
            b,c=p[:,1]-a,p[:,2]-a
            det=b[:,0]*c[:,2]-b[:,2]*c[:,0]
            det[np.abs(det)<1.e-11]=np.nan
            d=tip[:,None]-a
            u=(d[:,:,0]*c[:,2]-d[:,:,2]*c[:,0])/det
            v=(b[:,0]*d[:,:,2]-b[:,2]*d[:,:,0])/det
            height=d[:,:,1]-u*b[:,1]-v*c[:,1]
            gap=height[(u>=0.)&(v>=0.)&(u+v<=1.)].min()
            self.assertTrue(-.0001<gap<.0005,(t,gap))


def launch(tag,k):
    import playbot
    party=(FULL if k=="eight" else CREW).split(",")
    flags="G100,G101,G054,G060=5,G200,G201,G209,G210,G211=1,G229,G230,G224,G225,G226,G1227=231,G293=7,G294=3"
    # Isolate the end of this event from the court's automatic morning.
    # test_puppet_road independently plays the complete morning unguarded.
    flags+=",G216,"+("G1363" if k=="eight" else "G213")
    if k=="prior":flags+=",G227,G214,G215"
    steps=["wait 3772",TRACE,"warp M150 56 12","wait 3872",
           "untilmap "+("M150" if k=="prior" else "M504")+" 232000","wait 1776",
           "vars G214 G215 G216 G227 G060 G293 G294",TRACE,"shot "+tag+"_free"]
    _,late=playbot._launch(tag,"M903",27,22,steps,vars_=flags,lead=party[0],party=",".join(party[1:]),
            choice="1" if k in ("eight","cut") else "0",lv="39",quiet=True,hidden=True,
            fast=True,laptop=True,extra=[tag,"encinc 0"],secs=263)
    assert not late


def verify(tag,k):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        "STUCK|NOT reached|NOT set|AN ERROR|EventRunner ERROR|Exception in thread| threw |compile error|field unavailable|cast unavailable",log)
    end="M150" if k=="prior" else "M504"
    assert f"BOT reached {end}" in log and (folder/f"{tag}_free.png").is_file()
    party=FULL if k=="eight" else CREW
    assert f"[CELL-OUT] {end} F1 T{party}" in log
    spare=k not in ("eight","cut")
    for key,val in {"G214":"true","G215":str(spare).lower(),"G216":"true","G227":"true",
            "G060":5+int(spare and k!="prior"),"G293":7,"G294":3}.items():
        assert f"BOT var {key} = {val}\n" in log,key
    if k=="prior":
        assert "[CELL]" not in log and "VICTORY!!" not in log and "[CELL-END]" not in log
        print(tag,"completed visit",flush=True)
        return
    opening=BEFORE[:2] if k=="cut" else BEFORE
    after=AFTER[:3] if k=="late" else AFTER+CHOOSE[int(not spare)]
    rows=re.findall(r"^\[CELL\] (.+)$",log,re.M)
    expected=[]
    for mark in opening+after:
        # The player can choose while the servant's line is still held.
        # Date the award by choice, independent of the exact frame rate.
        honor=spare and log.index("[CELL] "+mark)>log.index("CHOICE ")
        expected.append(f"{mark} O1 P{3 if mark in opening else 5} G10{int(honor)} H{5+int(honor)} T{party}")
        assert (folder/f"{tag}_{mark}.png").is_file(),mark
    assert rows==expected,rows
    # Native joint translations precede the character's width pass.
    joints={(a,b,c):np.fromstring(p,sep=" ") for a,b,c,p in
            re.findall(r"^\[CELL-JOINT\] (\w+) (\w+) (\w+) (.+)$",log,re.M)}
    props={(a,b):np.fromstring(p,sep=" ") for a,b,p in
           re.findall(r"^\[CELL-PROP\] (\w+) (\w+) (.+)$",log,re.M)}
    for mark in opening:
        for s,hand in ((-1,"handN"),(1,"handF")):
            origin=np.array([26.,0.,13.])
            hand=(joints[mark,"servant",hand]-origin)*[1.035,1.,1.035]
            off=hand-(props[mark,"veil"]-origin)
            assert np.linalg.norm(off-[.133*s,.014,.066])<.001,off
    for mark in after:
        if mark not in ("bind626","bind1301","bind1845"):continue
        off=joints[mark,"scout","handN"]-[28.514,0.,13.515]
        center=props[mark,"pin"]-[28.514,0.,13.515]
        diff=off*[1.075,1.,1.075]-center
        assert np.linalg.norm(diff-[0.,.07202,-.073])<.001,diff
    assert log.count("[CELL-END] M150 F1 T"+party)==2
    assert log.count("CHOICE ")==1
    assert "dmg " in log and "order now:" in log
    marks=["Who's holding your strings?","[CELL-END]", "the troll sits down","VICTORY!!",
           "the troll, sated and confused","I don't remember", "[RT] CHOICE ", "Morning. The audience hall."]
    if k=="cut":
        # Manually dismiss the opening at the second rocking pose. The
        # original dialogue and the battle must continue after cleanup.
        marks[:2]=reversed(marks[:2])
    ids=[log.lower().index(a.lower()) for a in marks]
    assert sorted(ids)==ids
    assert ids[4]<log.rindex("[CELL-END]")<ids[-1]
    print(tag,len(rows),end,party,flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in sys.argv[3:]:
            assert k in CASES
            tag=f"cell_{sys.argv[2]}_{k}"
            if sys.argv[1]=="--engine":launch(tag,k)
            verify(tag,k)
    else:unittest.main()
