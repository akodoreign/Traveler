"""Continuity checks for story cameras outside ForestRoad.

Use --engine LABEL escort academy quarry scholar on a prepared game with
playbot. --verify rechecks existing logs. --inspect also accepts pre-fix
camera traces, including arrivals without an active scene key.
"""
from pathlib import Path
import re
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
ROUTES={
    "scholar":("P104","G585,G604,G615,G616,G617,G618,G619,G620,G1227=73,"
                "G586,G590,G591,G1661,G597,G598,G600,G602,G603,G610,G611,G612,G613,G614,G645",
                "M285",57,18.22,"G621 G1398 G1227"),
    "academy":("P101","G060=3,G300","M200",58,10,"G332 G1638"),
    "escort":("P101","G300,G301,G1321","M201",6,19,"G333 G1637"),
    "quarry":("P100","G100,G010,G011,G012,G013","M104",63,5,"G014 G1823 G1227")
}


PLUGINS=ROOT/"_tools/rpgcobo-tool/project/plugin/rokugan"
COURT=("GardenNight","ArchiveNight","Consumer","IceDuel","LanternMemorial",
       "RidgeTorches","SameDojo","Scholar","ToriiCrowd","TreatyRites")


def source(name):
    return (PLUGINS/f"Rokugan{name}.sk").read_text(encoding="utf8")


class CourtCameras(unittest.TestCase):
    def test_every_shot_is_paired_with_its_own_release(self):
        load=(PLUGINS/"plugin.sk").read_text(encoding="utf8")
        for name in COURT:
            with self.subTest(scene=name):
                self.assertLessEqual(load.index("RokuganGardenNight.sk"),load.index("Rokugan"+name+".sk"))
                s=source(name)
                for method in ("courtLens","courtFocus","courtRelease"):
                    self.assertEqual(s.count("::Rokugan."+method+"("),1)
                self.assertNotIn("camwork.toloc(",s)
                if name!="GardenNight":
                    self.assertNotIn("setCamerawork(",s)
        self.assertIn("courtFocus(this,q,q.focus)",source("TreatyRites"))  # the procession pans

    def test_other_cameras_are_never_retargeted(self):
        s=source("GardenNight")
        focus=s.split("courtFocus <-",1)[1].split("courtLens <-",1)[0]
        guard=focus.partition("return;")[0]
        for condition in ("st!=::rpgstage","st.battle","st.mainevent!=q.heldRunner","st.camwork!=cam"):
            self.assertIn(condition,guard)
        self.assertLess(focus.index("return;"),focus.index("cam.poffs("))
        self.assertLess(focus.index("cam.poffs("),focus.index("cam.toloc("))
        shot=s.split("courtLens <-",1)[1].split("courtRelease <-",1)[0]
        for condition in ("st.camwork==q.heldCamera","st.mainevent==q.heldRunner","last[i]!=v"):
            self.assertIn(condition,shot)
        self.assertIn('st.map.camwork["yoffs"]',shot)
        self.assertIn("rtSceneShot=true",shot)
        self.assertIn("q.heldCamera<-st.camwork",shot)
        self.assertIn("this.courtFocus(st,q)",shot)

    def test_shared_cast_keeps_ordinary_map_reset(self):
        # Each borrowed cast has two stop callbacks. Only one may reset the camera.
        s=source("GardenNight")
        self.assertIn("q.team.ownsCourtLens<-true",s)
        self.assertIn('if(!q["ownsCourtLens"])st.resetCamerawork({fade=410,easing=2});',source("History"))
        release=s.split("courtRelease <-",1)[1].split("};",1)[0]
        for attr in ("heldRunner","heldCamera","heldPoint"):
            self.assertIn("q."+attr+"<-null",release)
        self.assertIn("!st.battle && st.camwork==cam",release)
        self.assertEqual(release.count("resetCamerawork"),1)

    def test_arrival_wait_stays_inside_gather(self):
        script=source("Quarry").split("quarryBeat <-",1)[1].split("s.beat=key;",1)[0]
        wait=script.split('if(key=="gather"){',1)[1]
        self.assertEqual(script.count("sleep("),1)
        self.assertIn("st.mainevent!=runner",wait)
        self.assertIn("st.rtQuarry && actor(st,9) && actor(st,10)",wait)
        self.assertIn("i<120",wait)  # absent actors can never hold up an old save


def probe(label,case):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    hero,flags,mid,x,z,check=ROUTES[case]
    steps=["wait 3900",TRACE,f"warp {mid} {x} {z}","wait 3214",f"untilmap {mid} 153000",
           "wait 1350","vars "+check,TRACE,"pos"]
    if case=="scholar":
        steps[3:4]=["wait 8560","goto 56 23.5 11000","face 56 26","wait 690","hold z 185",
                    "until G621 23000","wait 1762"]
    if case=="academy":steps.insert(4,"until G1638 151000")
    _,late=playbot._launch("still_"+label+"_"+case,"M903",27,22,steps,lead=hero,lv="21",vars_=flags,
        extra=["hear","clockspeed 0","clock 13","encinc 0"],choice="1" if case=="scholar" else "0",hidden=True,laptop=True,
        quiet=True,fast=False,secs=200)
    assert not late


def examine(label,case,strict=True):
    path=OUT/f"still_{label}_{case}"/"log.txt"
    text=path.read_text(errors="replace")
    assert "BOT finished" in text and not re.search(
        r"NOT reached|NOT set|AN ERROR|ERROR EventRunner|EventRunner ERROR|BOT evalf .* threw|compile error|Exception in thread",text)
    assert f"[EARLY-END] {ROUTES[case][2]} E0 Z0 V1 " in text
    start=re.search(r"^\[EARLY-START\] (\S+)",text,re.M)
    epoch=float(start[1]) if start else 0.
    shots={}
    for s in text.splitlines():
        if not s.startswith("[EARLY-CAM] "):continue
        parts=s.split()
        if len(parts)==13:parts.insert(3,"field")  # pre-fix empty action
        _,time,mid,key,ms,obj,fade,*lens,zoom=parts
        if key=="field" and case!="quarry":continue
        shots.setdefault(key,[]).append((float(time),float(ms),int(obj),int(fade),list(map(float,lens)),int(zoom)))
    assert shots
    for key,rows in shots.items():
        times=[b[0]-a[0] for a,b in zip(rows,rows[1:])]
        still=[a[4] for a in rows if not a[3] and a[1]>(1800 if key=="stiff" else 560)]
        delta=[round(max(v)-min(v),6) for v in zip(*still)]
        changes=[(a[0],a[2],a[4][3],a[5]) for i,a in enumerate(rows) if not i or a[2]!=rows[i-1][2]]
        gaps=[(rows[i+1][0]+epoch,v) for i,v in enumerate(times) if v>60]
        print(label,key,len(rows),changes,"max ms",max(times,default=0),"over60",len(gaps),
              "end-time/delay",gaps[:8],"ranges",delta,flush=True)
        if strict and case in ("escort","academy","scholar"):
            assert len(changes)==1 and not any(a[5] for a in rows)
            assert delta and max(delta)<.0005
    if case=="escort":
        assert all(k in shots for k in ("stiff","screen","keeper","errand"))
        assert "BOT var G333 = true" in text and "BOT var G1637 = 1" in text
    if case=="scholar":
        assert list(shots)==["label","match"]
        assert "BOT var G621 = true" in text and "BOT var G1227 = 72" in text
        assert "BOT var G1398 = 0" in text and "[EARLY-CLEAN] 1 1 1" in text
        assert "[EARLY-END] M285 E0 Z0 V1 15.00000" in text
        assert text.count("HEAR SAY 1443477785 ")==1
        assert "[EARLY-LOST]" not in text
        if strict:
            for key,lens in (("label",[27.91,2.71,13.41,2.73]),("match",[27.65,2.845,13.42,1.78])):
                assert all(abs(x-y)<.0005 for row in shots[key] if row[1]>560 and not row[3]
                           for x,y in zip(lens,row[4]))
    if case=="academy":
        assert text.count('["Kakita Rensei","Yes, Father."]')==2
        assert {"begin","rise","teacher","fall","porch","leave"}<=shots.keys()
        assert "BOT var G332 = true" in text and "BOT var G1638 = 1" in text
    if case=="quarry":
        if strict:
            assert "gather" in shots
            for actor,x,z in [(9,29.88,4.57),(10,32.54,4.62)]:
                assert any(int(i)==actor and float(t)>=1200 and abs(float(a)-x)<.03 and abs(float(b)-z)<.03
                           for t,i,a,b in re.findall(r"\[EARLY-RIDGE\] gather (\d+) (\d+) (\S+) (\S+)",text))
        assert "BOT var G014 = true" in text
        assert "BOT var G1823 = true" in text and "BOT var G1227 = 317" in text


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"],["--inspect"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":probe(sys.argv[2],case)
            examine(sys.argv[2],case,sys.argv[1]!="--inspect")
    else:unittest.main()
