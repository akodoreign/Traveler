"""Photos and joint positions on either side of the actual first battle."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np

import human_fit as h
import wall_watch as story
import wall_watch_assets as art

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FULL="P106,P101,P107,P102,P103,P104,P105,P100"
BEFORE="drum803 wall1058 night878 spear1343 friends823 count588 thirteen994 hat583 straw845 fashion1112 hooks623 hooks1540 hooks2455 hooks3198 left706 guard941 safe1103".split()
AFTER="fall358 fall971 fall1401 fall2163 fall2877 laugh897 answer503 wound452 wound972 started638 bind521 bind1213 bind1838 bind2513 bind3191 case903 oiled644 worse633 map1174 years1183 minutes1079 eases784 sleep911 watch819 someone812 dawn2180".split()
CASES=("named","eight","cut","late","prior")
CAMERAS="drum wall spear thirteen hooks fall laugh wound case map eases".split()


class WallChecks(unittest.TestCase):
    def test_original_and_late_insertion(self):
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M100"]
        raw=story.original(room,"M100")
        self.assertNotIn(story.PREFIX,str(raw))
        self.assertEqual(str(room).count(story.PREFIX),33)
        maps={"M100":deepcopy(raw)}
        for _ in range(2):
            story.stage(maps)
            self.assertEqual(maps["M100"],room)
        before=story.rows(raw)
        self.assertEqual([r for r in story.rows(room) if not r.get("code","").startswith(story.PREFIX)],before)
        self.assertEqual([(r["playerid"],r["slot"]) for r in before if r["cmd"]=="cmd_memberop"],
                         [("P120",-1),("P121",-1),("P120",None),("P121",None)])
        live=story.rows(room)
        start=live.index(story.cue("end"))
        self.assertEqual(live[start+1:start+6],before[15:20])
        self.assertEqual(live[start+6],story.cue("fall"))
        self.assertEqual(live[-2:],[story.cue("end"),before[-1]])
        # Both map passes are valid. An initial build can add the line
        # between stages and still retain the same pair of camera angles.
        maps["M100"]=deepcopy(raw)
        extra=story.rows(maps["M100"]).pop(31)
        self.assertTrue(extra["text"].startswith("The map shows one road"))
        story.stage(maps)
        arm=story.rows(maps["M100"])
        arm.insert(arm.index(before[32]),extra)
        story.stage(maps)
        self.assertEqual(maps["M100"],room)
        arm.remove(story.cue("bind"))
        with self.assertRaises(ValueError):story.original(maps["M100"],"M100")

    def test_packed(self):
        self.assertEqual(art.people(),h.read("resource/"+art.SENTRY+".mot"))
        self.assertEqual(art.attack(),h.read("resource/"+art.CLIMB+".mot"))
        for name in art.PIECES:
            data=h.mesh("native_environment/wallwatch_"+name)[0]
            self.assertGreater(len(data.points),20)

    def test_climbing_lines_cannot_replace_linen(self):
        # "line" also prefixes "linen". Test the production selector and
        # verify the packed models as well as the live check in the observer.
        code=(h.PROJECT/"plugin/rokugan/RokuganWallWatch.sk").read_text(encoding="utf8")
        prefix=re.search(r'mesh=@\(k\)k\.startsWith\("([^"]+)"\)\?"hooks":k',code)[1]
        label=re.search(r'd\.props\.append\("([^"]+)"\.\.i\)',code)[1]
        self.assertRegex(code,r'local line=\[([^,]+,){12}[^,]+\];')
        names=[f"{label}{i}" for i in range(13)]
        self.assertTrue(all(k.startswith(prefix) for k in names))
        for k in art.PIECES:
            self.assertFalse(k.startswith(prefix),k)
        def span(k):
            return np.ptp(h.mesh("native_environment/wallwatch_"+k)[0].points,axis=0)/32.
        self.assertTrue(.105<span("linen").max()<.115)
        self.assertGreater(span("hooks")[1],7.)

    def test_grip_and_support(self):
        for f,i in ((0,0),(35,0),(80,0),(160,0),(240,0),(311,0),(368,1),(441,2),(537,2)):
            p=h.frame(art.SENTRY,f)
            body,cloth=(h.mesh(a["path"])[0] for a in h.game_person(art.NAMES[i])[:2])
            width=1. if i else 1.075
            def cloud(m,sel):
                return (h.skin(m.points[sel],m.weights()[sel],m.bones,p,width)*art.SIZE[i]/
                        [width,1.,width]+art.Y*art.BASE[i])
            sole=cloud(cloth,cloth.points[:,1]<3.)
            self.assertTrue(0.<sole[:,1].min()<.002,(f,sole[:,1].min()))
            hands=cloud(body,body.weights()[:,[n.startswith(("hand",)+art.FINGERS) for n in body.bones]].sum(1)>.66)
            if f<=160:
                delta=hands[:,::2]-[.298,-.151]
                gap=np.linalg.norm(delta,axis=1).min()-.0123
                self.assertTrue(-.0002<gap<.001,(f,gap))
            if f==311:
                for sign in (-1,1):
                    palm=hands[hands[:,2]*sign>0]
                    self.assertTrue(.0<.965-palm[:,1].max()<.001,(f,palm[:,1].max()))
                    # Both supporting fingertips must land under the paper.
                    tip=palm[palm[:,1].argmax()]
                    self.assertLess(abs(tip[0]-.344),.68*.1375)
                    self.assertLess(abs(tip[2]),.225)
            if f==537:
                # The same upper and lower fingers bracket the linen at
                # its tightest turn. Test each palm's actual geometry.
                top=np.array([.35285,1.009,-.20988])
                u=np.array([.1744,1.0261,-.2248])-top
                u/=np.linalg.norm(u)
                for sign in (-1,1):
                    palm=hands[(hands[:,1]-1.012)*sign>0]
                    q=np.array([art.GAP,0.,0.])+palm*[-1,1,-1]
                    t=(q-top)@u
                    radial=np.linalg.norm(q-top-np.outer(t,u),axis=1)
                    gap=radial-(.035+.0023*np.clip(np.floor((t-.021)/.022),0,4))
                    touch=np.maximum(gap,np.maximum(.021-t,t-.131)).min()
                    self.assertTrue(-.0002<touch<.0013,(f,sign,touch))


def launch(tag,k):
    import playbot
    party=(FULL if k=="eight" else "P100").split(",")
    flags="G100,G101,G054,G011"
    if k=="eight":flags+=",G1363"
    if k=="prior":flags+=",G010"
    steps=["wait 3445",TRACE,"warp M100 66 16","wait 3963",
           "untilmap "+("M100" if k=="prior" else "M110")+" 232000","wait 1704",
           "vars G010 G011 G1340 G1341",TRACE,"shot "+tag+"_free"]
    _,late=playbot._launch(tag,"M903",27,22,steps,vars_=flags,lead=party[0],party=",".join(party[1:]),
            choice="0",lv="11",quiet=True,hidden=True,fast=True,laptop=True,
            extra=[tag,"encinc 0"],secs=268)
    assert not late


def verify(tag,k):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        "STUCK|NOT reached|NOT set|AN ERROR|EventRunner ERROR|Exception in thread| threw |compile error|field unavailable|cast unavailable",log)
    assert (folder/f"{tag}_free.png").is_file()
    rows=re.findall(r"^\[ALARM\] (.+)$",log,re.M)
    party=FULL if k=="eight" else "P100"
    end="M100" if k=="prior" else "M110"
    assert f"[ALARM-OUT] {end} F1 G1 T{party}" in log
    assert f"BOT reached {end}" in log
    if k=="prior":
        assert not rows and "[ALARM-END]" not in log and "VICTORY!!" not in log and "[ALARM-CAMERA]" not in log
        return
    assert log.count(f"[ALARM-END] M100 F1 T{party}")==2
    assert log.count("VICTORY!!")==1 and "M810" in log
    assert log.index("[ALARM-END]")<log.index("VICTORY!!")<log.index("The last goblin")<log.rindex("[ALARM-END]")
    assert log.count("Natsuko leans on her yari")==1 and log.count("The map shows one road")==1
    assert "M810: Goblin, Goblin, Goblin in a Hat, Goblin" in log
    if k=="eight":
        for guest in ("P120","P121"):
            assert log.count("party full (8): "+guest+" can't join")==1
    else:
        assert re.search(r"party followers: P100=[^\n]+,P120=[^\n]+,P121=",log)
    assert "[RT] hour: the story says 6.0" in log
    assert ("[RT] hour: M100 at 6.00" in log)==(k!="late")
    cameras=re.findall(r"^\[ALARM-CAMERA\] (\w+) R(\d)",log,re.M)
    expected=CAMERAS[:8] if k=="late" else CAMERAS
    assert cameras==[(key,"0") for key in expected],cameras
    timing=re.findall(r"^\[ALARM-TIME\] (\w+) F(\d+) S(\d+)",log,re.M)
    assert timing and all(int(frames)>0 for key,frames,slow in timing),timing
    shots=story.BEFORE[:11] if k=="cut" else story.BEFORE
    follow=story.AFTER[:6] if k=="late" else story.AFTER
    samples=re.findall(r"^\[ALARM-DRIFT\] (\w+) N(\d+) D([\d.]+)",log,re.M)
    assert [key for key,n,delta in samples]==list(shots+follow),samples
    assert all(int(n)>1 and float(delta)<.0001 for _,n,delta in samples),samples
    # Record discontinuities separately from normal within-line frame gaps.
    steps=re.findall(r"^\[ALARM-STEP\] (\w+)->(\w+) ([\d.]+)ms C(\d)",log,re.M)
    assert [(a,b,c) for a,b,t,c in steps]==[(a,b,str(int(b in CAMERAS)))
        for seq in (shots,follow) for a,b in zip(seq,seq[1:])],steps
    opening=BEFORE[:12] if k=="cut" else BEFORE
    after=AFTER[:14] if k=="late" else AFTER
    assert [row.split()[0] for row in rows]==opening+after,rows
    for row in rows:
        name,ok,human,mob,hour,roster=row.split()
        assert (folder/f"{tag}_{name}.png").is_file()
        assert ok=="O1" and roster=="T"+party,row
        if name.startswith("dawn"):assert hour.startswith("H6.")
        if name.startswith(("fall","bind","map","dawn")):continue
        assert human in ("C2","C3"),row
    points={(name,role,bone):np.fromstring(raw,sep=" ") for name,role,bone,raw in
        re.findall(r"^\[ALARM-JOINT\] (\w+) (\w+) (\w+) (.+)$",log,re.M)}
    props={(name,role):np.fromstring(raw,sep=" ") for name,role,raw in
        re.findall(r"^\[ALARM-PROP\] (\w+) (\w+) (.+)$",log,re.M)}
    for name in ("wall1058","night878"):
        assert sum((name,f"rope{i}") in props for i in range(13))==13
    for name in ("night878","thirteen994","straw845"):
        assert (name,"hat") in props
        assert np.linalg.norm(points[name,"climber0","head"]-props[name,"hat"]-[0.,-.1925,.121])<.002
    for name in ("spear1343","count588","fashion1112"):
        origin=np.array([34.018,0.,10.286])
        hand=(points[name,"scout","handN"]-origin)*[1.075,1.,1.075]+origin
        delta=hand-props[name,"yari"]
        assert np.linalg.norm(delta[::2]-[.039,-.0465])<.001
    assert (props["fall358","hat"][1]>props["fall2163","hat"][1]>props["fall2877","hat"][1])
    assert ("wound452","wound") in props and ("bind2513","linen") in props
    if k!="late":assert ("years1183","map") in props
    print(tag,len(rows),"captures",sum(int(n) for _,n,delta in samples),"lens samples",
          "peak drift",max(float(delta) for _,n,delta in samples),"gaps >60ms",sum(int(t[2]) for t in timing),
          "camera setups",len(cameras),"max transition ms",max(float(t[2]) for t in steps),flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            assert case in CASES
            tag="alarm_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
