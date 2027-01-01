"""Checks for the peasant, the crevice and the original one-time bow."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np

import human_fit as fit
import plain_ashes as story
import plain_ashes_assets as art

ROOT=Path(__file__).resolve().parents[1]
PLUGIN=fit.PROJECT/"plugin/rokugan/RokuganPlainAshes.sk"
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CASES=("village","stop","eight","solo","prior","cut")
VILLAGE="well754 well1809 sift833 sift1115 sift1574 sift2134 sift2521 sift2944 hope1203".split()
YUMI="split978 drop347 drop1170 drop2364 drop3418 drop4207 wedge770 wedge1561 take410 take1536 held556".split()
NAMES=("natsuko","rensei","gendo","shizue","haruki","mitsue","tamotsu","sayo")


def walk(seq):
    for c in seq:
        yield c
        for branch in c.get("cmdblocks",()):
            yield from walk(branch)


class Plain(unittest.TestCase):
    def test_every_original_command(self):
        live=json.loads((fit.PROJECT/"data/map.json").read_bytes())["M444"]
        base=story.original(live,"M444")
        rooms={"M444":deepcopy(base)}
        story.stage(rooms)
        projection=deepcopy(rooms)
        story.stage(rooms)
        self.assertEqual(rooms,projection)
        r=rooms["M444"]
        self.assertEqual(base,story.original(r,"M444"))
        self.assertIn(live,(r,base))
        self.assertEqual(r["event"]["#4#"]["mdlid"],"EP1160")
        self.assertEqual(r["event"]["#9#"]["page"][1]["reqs"],[dict(lvar="G1171",op="==",rvar=True)])
        for n,p in story.PAGES:
            hooks=[c["code"] for c in walk(story.body(r,n,p)) if c.get("code","").startswith(story.PREFIX)]
            self.assertEqual(len(hooks),4 if n==4 else 2 if p else 7)
        yes,no=story.body(r,9,0)[2]["cmdblocks"]
        self.assertEqual(no,[story.cue("end")])
        self.assertEqual(yes[2:6:2],[story.cue("wedge"),story.cue("take")])
        self.assertEqual(yes[5],story.cue("held"))
        self.assertEqual((yes[6]["itemid"],yes[6]["num"],yes[-1]["lvar"]),("W153",1,"G1171"))
        self.assertEqual(yes[-2],story.cue("end"))
        self.assertNotIn("G1172",str(story.body(r,4,0)))
        yes.pop(4)
        with self.assertRaises(ValueError):story.stage(rooms)

    def test_active_assets(self):
        for key,data in art.assets():
            got=fit.read("resource/native_environment/"+key)
            self.assertEqual(hashlib.sha256(got).digest(),hashlib.sha256(data).digest(),key)
        self.assertTrue(fit.exists("resource/native_weapons/W153.mdl"))

    def test_lower_nock(self):
        floor=fit.mesh("native_environment/plain_cleft")[0].points/32.
        seat=floor[(abs(floor[:,0]-.266)<.085)&(abs(floor[:,2]+.317)<.08)&(floor[:,1]<.237)]
        tip=fit.mesh("native_weapons/W153")[0].points*.01125+[.217875,.567,-.317]
        self.assertTrue(.0002<tip[:,1].min()-seat[:,1].max()<.0007)

    def test_hearth(self):
        earth=fit.mesh("native_environment/m444_thunder_exterior")[0].points
        road=earth[(abs(earth[:,0]-38)<1.6)&(abs(earth[:,2]-11.5)<.55)]
        self.assertGreater(len(road),60)
        np.testing.assert_allclose(road[:,1],art.FLOOR)
        cat=fit.mesh("native_environment/plain_kitten")[0].points/32.
        self.assertLess(cat[:,1].max()+.002,.3175)
        self.assertGreater(cat[:,1].min()+.002,-.0001)
        body=fit.mesh("native_human/side_shrinepeasant")[0]
        gear=fit.mesh("native_tailoring/L_farmer")[0]
        for f in (0,*range(34,59),77,112,127):
            pose=fit.frame("native_environment/plain_sift",f)
            pts=np.vstack([fit.skin(o.points,o.weights(),o.bones,pose)*art.PEASANT for o in (body,gear)])
            pts[:,1]+=.00511
            self.assertTrue(.0<pts[:,1].min()<.001)
            if 34<=f<=58:
                patch=pts[(pts[:,0]>.326)&(pts[:,2]<-.036)]
                top=.037+.036*np.sqrt(np.maximum(0.,1.-((patch[:,0]-.407)/.219)**2-((patch[:,2]+.126)/.348)**2))
                self.assertTrue(.0<np.min(patch[:,1]-top)<.002)

    def test_all_eight_in_the_cleft(self):
        text=PLUGIN.read_text()
        for i,key in enumerate(NAMES):
            left,right,offset=map(float,re.search(
                rf"P10{i}=\[{i},([-0-9.]+),([-0-9.]+),([-0-9.]+)\]",text).groups())
            self.assertAlmostEqual(offset+art.PIVOT*art.SCALE[1+i,1],.36,places=5)
            # Sweep X for every skinned vertex using the same rigid and
            # clothing bone widths as the player's native actor.
            bound=extents(i,key)
            self.assertTrue(np.all((bound[:,0]-left>0.)&(bound[:,0]-left<.001)),key)
            self.assertTrue(np.all((right-bound[:,1]>0.)&(right-bound[:,1]<.0013)),key)
            for f in (127,143,162,168):
                m=fit.frame("native_environment/plain_climb",i*art.SPAN+f)
                goal=art.wrist(f)+[-4.31*art.body_size(i)[0],0.,-1.86*art.body_size(i)[2]-art.GRIP[i]]
                hand=(m["handN"][3,:3]-[0,art.PIVOT,0])*art.body_size(i)
                self.assertLess(np.linalg.norm(goal-hand),.0014,(key,f))


def extents(i,key):
    from scipy.sparse import csr_matrix
    base=fit.bind()
    parts=[]
    for part in fit.game_person("trav_"+key):
        obj=fit.mesh(part["path"])[0]
        w=obj.weights()
        rows,j=np.nonzero(w)
        v=np.zeros((len(rows),4))
        pts=np.column_stack([obj.points,np.ones(len(w))])
        for b,n in enumerate(obj.bones):
            if n in base:
                use=j==b
                v[use]=pts[rows[use]]@np.linalg.inv(base[n])
        weighted=csr_matrix(((v*w[rows,j,None]).ravel(),
            (np.repeat(rows,4),(j[:,None]*4+np.arange(4)).ravel())),shape=(len(w),len(obj.bones)*4))
        def column(f):
            pose=fit.frame("native_environment/plain_climb",art.SPAN*i+f)
            cols=[]
            for n in obj.bones:
                c=pose.get(n,base.get(n,np.eye(4)))[:,0].copy()
                if n in fit.STRETCH:c[:3]*=art.WIDTH[1+i]
                c[3]*=art.WIDTH[1+i]
                cols.append(c)
            return np.concatenate(cols)*art.SCALE[1+i,0]
        data=weighted@np.column_stack([column(f) for f in range(art.SPAN)])
        parts.append(np.column_stack((data.min(0),data.max(0))))
        del data
    return np.column_stack((np.min(np.array(parts)[:,:,0],axis=0),np.max(np.array(parts)[:,:,1],axis=0)))


def run(label,case):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label) and case in CASES
    village=case in ("village","stop")
    tag=f"ashes_{label}_{case}"
    flags="G1162=1,G1160=0"+(",G1171" if case=="prior" else "")
    x,z=(76,23) if village else (140,24)
    tap=[f"face {x} {z}","wait 812","hold z 112"]
    steps=["wait 3736",TRACE,f"warp M444 {x} {z-1.91:.2f}","wait 6200",TRACE]
    if village:
        steps+=tap+["wait 9964","untilmap M444 17500","wait 531",TRACE]
    else:
        if case=="eight":
            steps+=tap+["wait 4338","untilmap M444 17400","wait 633",TRACE]
        if case!="prior":
            steps+=tap+["until G1171 34211","wait 1037",TRACE]
        steps+=tap+["wait 3743","untilmap M444 17500","wait 626",TRACE]
    _,late=playbot._launch(tag,"M903",27,22,steps,vars_=flags,lead="P100" if case!="cut" else "P103",
        lv="63",hidden=True,laptop=True,quiet=True,fast=True,choice="1,0" if case=="eight" else "0",
        extra=[tag,"clock 14","clockspeed 0","encinc 0"],secs=115)
    assert not late


def verify(label,case):
    tag=f"ashes_{label}_{case}"
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and "NOT reached" not in log and "EventRunner ERROR" not in log
    states=[s.split()[1:] for s in log.splitlines() if s.startswith("[PLAIN-STATE] ")]
    marks=[s.split()[1:] for s in log.splitlines() if s.startswith("[PLAIN] ")]
    village=case in ("village","stop")
    take=not village and case!="prior"
    assert len(states)==(4 if case=="eight" else 3 if take else 2),states
    team=states[0][-1]
    assert len(team.split(","))==(8 if case in ("village","eight") else 1)
    assert all(s[-1]==team and s[2]=="P1" and s[4]=="L0" for s in states),states
    assert all(o=="O1" and t==team for k,o,g,i,a,b,v,name,t in marks)
    assert ("[PLAIN-CUT] P1 O0 B0" in log)==(case in ("cut","stop"))
    assert log.count("Got the Moonlit Yumi.")==int(take)
    if village:
        assert states[0]==states[1] and states[1][3]=="V1"
        assert log.count("The monks have jade, and walls")==1
        assert all(a=="A1" and v=="V0" and n=="side_shrinepeasant" for k,o,g,i,a,b,v,n,t in marks)
        samples=VILLAGE[:3] if case=="stop" else VILLAGE
        if case=="village":
            # Sweep toward screen right, cup the ashes, lift, let them fall.
            poses={s.split()[1]:s.split()[2:] for s in log.splitlines() if s.startswith("[PLAIN-FIT] ")}
            def sample(k,i):
                return np.fromstring(poses["sift"+str(k)][i][1:],sep=",")
            assert sample(2134,1)[0]-sample(1115,1)[0]>.078
            for k in (2134,2521):
                np.testing.assert_allclose(sample(k,2)-sample(k,1),[-.006,.009,-.054],atol=.001)
            assert sample(2521,2)[1]>sample(2134,2)[1]+.052
            assert sample(2944,2)[2]<sample(2944,1)[2]-.067
    else:
        if case=="eight":assert states[0]==states[1]
        assert log.count("The split rock. Empty now.")==1
        assert log.count("A boulder the lightning split")==int(take)+int(case=="eight")
        assert states[-1][0]=="G1" and int(states[-1][1][1:])==int(states[0][1][1:])+int(take)
        if take:assert states[-1]==states[-2]
        samples=(YUMI[:3] if case=="cut" else YUMI if take else [])+["empty842"]
        for k,o,g,i,a,b,v,n,t in marks:
            assert (b,g)==(("B0","G1") if k.startswith("empty") else ("B1","G0"))
            assert (a=="A1")==not_intro(k)
            if case=="eight":assert n=="trav_tamotsu"
            assert i==(states[-1] if k.startswith(("empty","held")) else states[0])[1]
    assert [x[0] for x in marks]==samples,marks
    if take and case!="cut":
        # sceneJoint reports the unscaled bone center. Field widening
        # applies to its X/Z translation before the hand wraps the grip.
        poses={s.split()[1]:s.split()[2:] for s in log.splitlines() if s.startswith("[PLAIN-FIT] ")}
        i=NAMES.index(marks[0][-2].removeprefix("trav_"))
        anchor=np.array([70.,22.,12.])
        scale=art.body_size(i)
        offset=np.array([-.016875-4.31*scale[0],0.,-1.86*scale[2]-art.GRIP[i]])
        for k in ("wedge1561","take410","take1536","held556"):
            frame,h,p=poses[k]
            hand=np.fromstring(h[1:],sep=",")-anchor
            hand[::2]*=art.WIDTH[i+1]
            bow=np.fromstring(p[1:],sep=",")-anchor
            assert np.linalg.norm(hand-bow-offset)<.0015,(k,hand,bow,offset)
        assert float(poses["held556"][0][1:])==art.SPAN*(i+1)-1
    for k in samples:assert (folder/f"{tag}_{k}.png").stat().st_size>4096
    print(tag,len(marks),states,flush=True)


def not_intro(k):
    return not k.startswith(("split","empty"))


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for c in sys.argv[3:]:
            if sys.argv[1]=="--engine":run(sys.argv[2],c)
            verify(sys.argv[2],c)
    else:unittest.main()
