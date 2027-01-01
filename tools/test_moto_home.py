"""The Moto memorial and first, repeat, and completed rides on M444."""
from copy import deepcopy
import itertools
import json
from pathlib import Path
import re
import sys
import unittest

from test_second_report import OUT, MAP
import moto_home as mh

SCRIPT = "evalf "+str(Path(__file__).with_suffix(".sk").resolve())
OPEN = "watch607 watch1782 reflection833 white1171 pause621 four1033 approach412 approach1503 approach2980 saddle971".split()
WIN = "smoke556 smoke1176 smoke1893 smoke2782 smoke4170 home944 natsuko795 smile412 smile1437 reason795 wipe539 wipe1532 wipe1791 wipe2431 wipe3994".split()
CASES = ("stay","eight","loss","retry","cut","done","absent")


class Plain(unittest.TestCase):
    def test_migrate_twice(self):
        import gen_maps as gm
        live=json.loads(MAP.read_bytes())
        shipped=live["M444"]
        original=mh.original(shipped,"M444")
        here=deepcopy(original)
        data={"M444":here}
        live["M444"]=here
        choice=mh.body(here)[7]
        yes,no=choice["cmdblocks"]
        self.assertEqual(yes.pop(0),dict(cmd="cmd_compute",lvar="G1618",op="=",rvar=True))
        self.assertEqual([c["lvar"] for c in yes[:2]],["G507","G232"])
        self.assertEqual(yes[3]["gid"],171)
        battle,result=deepcopy(yes[3:5])
        for _ in range(2):
            gm.migrate_journal_quest_acceptance(live)
            mh.stage(data)
            self.assertEqual(mh.original(here,"M444"),original)
            self.assertEqual(here,shipped)
            self.assertEqual(str(here).count(mh.PREFIX),19)
            prompt=mh.body(here)[-1]
            ride,leave=prompt["cmdblocks"]
            self.assertEqual(leave,no)
            self.assertEqual([c["lvar"] for c in ride[:3]],["G1618","G507","G232"])
            self.assertEqual(ride[2]["rvar"],10)
            self.assertEqual(ride[5]["code"],mh.PREFIX+'"end");')
            self.assertEqual(ride[6],battle)
            win,loss=ride[7]["cmdblocks"]
            self.assertEqual(win[-2]["lvar"],"G1214")
            self.assertEqual(loss[1],result["cmdblocks"][1][0])

    def test_event_pages(self):
        e=json.loads(MAP.read_bytes())["M444"]["event"]
        for met,joined,accepted,clear in itertools.product((False,True),repeat=4):
            v=dict(G507=met,G1162=joined,G1618=accepted,G1214=clear)
            visible=[n for n in (11,12) if all(v[r["lvar"]]==r["rvar"]
                for r in e[f"#{n}#"]["reqs0"])]
            self.assertEqual(visible,[12] if clear else [11] if met and joined else [])
        self.assertIn("(face bare)",e["#12#"]["msg"])

    def test_reins(self):
        """Measure fingertip contact on the straight portion of each rein."""
        import numpy as np
        import human_fit as fit
        import moto_home_assets as a
        from tempfile import TemporaryDirectory
        parts=fit.motion(a.RIDING)
        # The production rider bank copies the two lower-body cycles.
        with TemporaryDirectory() as temp:
            root=Path(temp)
            a.build(root)
            cord=fit.Mesh((root/"moto_rein.mdl").read_bytes())
            radius=np.linalg.norm(cord.points[:,1:],axis=1).max()/32
        self.assertAlmostEqual(radius,.00545,delta=.00005)
        for name,scale in (("EP122",.01125),("side_benjiro",.01125*1.044)):
            rider=fit.mesh("native_human/"+name)[0]
            weights=rider.weights()
            masks={(s,d):weights[:,[j for j,n in enumerate(rider.bones)
                         if n.startswith(d+s)]].sum(1)>.12
                   for s in "NF" for d in a.FINGERS}
            for i in (0,21,41,59,60,69,77):
                _,bones=a.ride(parts,i)
                base=fit.frame(a.RIDING,i)
                for limb in ("handN","handF","footN","footF"):
                    np.testing.assert_allclose(bones[limb],base[limb],atol=.0003)
                p=fit.skin(rider.points,weights,rider.bones,bones)
                for side,sign in (("N",-1),("F",1)):
                    inv=np.linalg.inv(bones["hand"+side])
                    hand=p@inv[:3,:3]+inv[3,:3]
                    inside=(hand[:,1]>2.3)&(np.abs(hand[:,2])<2.26)
                    for digit in a.FINGERS:
                        skin=hand[inside&masks[side,digit],:2]
                        distance=np.linalg.norm(skin-(sign*1.21,3.74),axis=1).min()*scale
                        self.assertLess(abs(distance-radius),.0006,(i,side,digit,distance))

    def test_seated_hem_and_paint(self):
        import numpy as np
        from tempfile import TemporaryDirectory
        import human_fit as fit
        import moto_home_assets as a
        with TemporaryDirectory() as temp:
            folder=Path(temp)
            a.build(folder)
            base,split=[fit.Mesh((folder/(p+".mdl")).read_bytes()) for p in
                        ("moto_paint","moto_cracked")]
            self.assertEqual(base.bones,fit.mesh(a.FACE)[0].bones)
            self.assertEqual(base.bones,split.bones)
            self.assertLess(len(split.faces[0]),len(base.faces[0]))
            self.assertTrue(set(map(tuple,split.points))<=set(map(tuple,base.points)))
        parts=fit.motion(a.CAMP)
        cloth=fit.mesh(a.COAT)[0]
        face=fit.mesh(a.FACE)[0]
        weights=cloth.weights()
        touch=[]
        cheek=(face.points[:,0]>4.) & (face.points[:,1]>101.4) & (face.points[:,1]<108.4)
        forearm=weights[:,cloth.bones.index("foreF")]>.41
        for f in (0,44,62,79,94,116,146,158,165,171,178,195,218,244):
            _,w=a.kneel(parts,f)
            v=fit.skin(cloth.points,weights,cloth.bones,w)
            self.assertLess(abs(v[:,1].min()*.01125*1.044+.0055),.001)
            if 158<=f<=178:
                p=fit.skin(face.points[cheek],face.weights()[cheek],face.bones,w)
                sleeve=v[forearm & (v[:,1]>51.) & (np.abs(v[:,2])<6.5)]
                touch.append(np.sqrt(((sleeve[:,None,:]-p[None,:,:])**2).sum(2).min())*.01155)
        self.assertLess(min(touch),.003)


def launch(tag,case):
    import playbot
    assert case in CASES
    flags = ["G1162","G1363","G1801","G1374=2"]
    if case!="absent":flags.append("G507")
    if case=="done":flags.append("G1214")
    if case=="retry":flags.extend(("G1618","G232=10"))
    else:flags.append("G232=8")
    visit=["warp M444 94 17.6","wait 4670","face 94 20","wait 728",SCRIPT]
    seq=["wait 2940",SCRIPT,*visit]
    choice="1"
    if case in ("stay","cut","done"):
        seq+=["hold z 168","wait 2126","untilmap M444 94000","wait 1171",SCRIPT]
    elif case in ("eight","retry","loss"):
        seq+=["hold z 168","until G1618 94000"]
        if case!="loss":seq+=["until G1214 326000"]
        else:seq+=["wait 5735"]
        seq+=["untilmap M444 143000","wait 2432",SCRIPT,"warp M903 27 22","wait 2138",*visit,
              "hold z 168","wait 2184","untilmap M444 90000","wait 1274",SCRIPT]
        choice="0,1"
    _,late=playbot._launch(tag,"M903",27,22,seq,lead="P100",lv={"loss":"1","eight":"48"}.get(case,"65"),
         party="P101,P102,P103" if case=="retry" else "",vars_=",".join(flags),
         choice=choice,hidden=True,laptop=True,fast=True,quiet=True,secs=410,
         extra=[tag,"clock 11","clockspeed 0","encinc 0"])
    assert not late


def verify(tag,case):
    root=OUT/tag
    s=(root/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",s)
    rows = re.findall(r"^\[MOTO-FIELD\] (\w+) D(-?\d+) F1 B(\d) M0 G(\d+) C(\d+) U(\d+) V(\d+) R(\d+) T(\S+)$",s,re.M)
    result = case in ("eight","retry")
    battle = result or case=="loss"
    assert len(rows)==(5 if battle else 2 if case=="absent" else 3),rows
    team=rows[1][-1]
    if case=="eight":
        assert sorted(team.split(","))==[f"P{n}" for n in range(100,108)]
    else:
        assert team==("P100,P101,P102,P103" if case=="retry" else "P100"),team
    if case=="absent":assert rows[1][1] not in ("11","12")
    else:assert rows[1][1]==("12" if case=="done" else "11"),rows
    if battle:assert rows[3][1]==("12" if result else "11"),rows
    for i,(mid,dst,bare,flags,guest,uses,spent,left,party) in enumerate(rows):
        accepted=case=="retry" or (battle and i>=2)
        done=case=="done" or (result and i>=2)
        assert mid==("M444" if i else "M903") and party==team
        assert flags==f"{int(case!='absent')}1{int(accepted)}{int(done)}",rows
        assert int(bare)==int(done and i>0) and int(guest)==(10 if accepted else 8),rows
        assert int(uses)==(3 if done else 2) and (int(spent),int(left))==(2,int(uses)*3-2),rows
    fights=re.findall(r"^\[MOTO-X\] (.+)$",s,re.M)
    assert fights==(["G1110 C10 U2 V2 R4 T"+team] if battle else []),fights
    assert s.count("answers the Guest call.)")==int(battle)
    assert s.count("He always was the better rider.")==int(case=="loss")
    assert s.count("It's a good place to bring people home from.")==int(result or case=="done")
    assert s.count("3 uses a battle now.")==int(result)
    assert s.count("He's not going anywhere.")==int(case in ("loss","stay","cut"))
    poses=re.findall(r"^\[MOTO-SHOT\] (\w+) O1 A(\d+) P(\d) L(\d) G(\d+) C(\d+) T(\S+)$",s,re.M)
    expected = [] if case in ("done","absent") else OPEN[:8] if case=="cut" else OPEN.copy()
    if battle:expected+=["ride812"]+(WIN if result else ["again746"])
    assert [row[0] for row in poses]==expected,(expected,poses)
    for key,a,paint,saddle,f,g,party in poses:
        assert (root/(tag+"_"+key+".png")).stat().st_size>4096
        assert party==team and f[:2]=="11" and f[-1]=="0"
        actors={"smoke1176":0,"smoke1893":1,"smoke2782":1,"smoke4170":1}
        assert int(a)==actors.get(key,2),(key,a)
        if key.startswith(("approach","saddle")) or key in ("smoke556","smoke1176"):
            assert paint=="0"
        elif key in ("smile1437","reason795","wipe539","wipe1532"):
            assert paint=="2"
        elif key in ("wipe1791","wipe2431","wipe3994"):assert paint=="0",key
        else:assert paint=="1",key
        assert (saddle=="1")==bool(key in WIN[1:])
    outs=re.findall(r"^\[MOTO-OUT\] (.+)$",s,re.M)
    assert outs==["V0 P0 W0 T"+team]*(4 if case=="loss" else 3 if result else 1 if expected else 0),outs
    print(tag,len(poses),rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="moto_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
