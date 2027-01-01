"""The kata has one instructor, one pupil and one G1224 transition."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np

import dojo_lesson as scene
import dojo_lesson_assets as art
import human_fit as h

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
PROBE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
MARKS={"lesson":[641,2314,2963,3912,4641,6119,6951,7590,8392],"mountain":[611,1876],"gate":[772,1890,2487]}
EIGHT="P106,P101,P107,P102,P103,P104,P105,P100"
CREW={"named":"P100","eight":EIGHT,"known":"P100","before":"P100","goro":"P100,P123",
      "cut":"P100","late":EIGHT,"away":"P104"}


def launch(tag,case):
    import playbot
    crew=CREW[case].split(",")
    flags=["G100","G101"]
    if case!="before":flags.append("G216")
    if case=="known":flags.append("G1224")
    if len(crew)==8:flags.append("G1363")
    steps=["wait 2166",PROBE,"warp M164 19 17","wait 6941","face 19 19","wait 1176",
           "pos","hold z 182","wait 15772" if case in ("named","eight","late") else "wait 4123",
           "untilmap M164 54000","wait 992",PROBE,"shot "+tag+"_settled"]
    if case=="named":
        steps+=["wait 1087","face 19 19","wait 906","pos","hold z 123","wait 1938",
                "untilmap M164 42000","wait 1139",PROBE]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=crew[0],party=",".join(crew[1:]),lv="28",
            choice="0",vars_=",".join(flags),laptop=True,fast=True,hidden=True,quiet=True,
            secs=113,extra=[tag,"clock 14","encinc 0"])
    assert not late


class EarthChecks(unittest.TestCase):
    def test_reversible(self):
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M164"]
        original=scene.original(room,"M164")
        self.assertEqual(scene.original(original,"M164"),original)
        self.assertNotIn("::Rokugan.dojoLesson(",str(original))
        maps={"M164":deepcopy(original)}
        for _ in range(2):
            scene.stage(maps)
            self.assertEqual(maps["M164"],room)
        pages=room["event"]["#2#"]["page"]
        self.assertEqual([p["reqs"] for p in pages],[[scene.flag("G1343",False)],
            [scene.flag("G216"),scene.flag("G1343",False)],[scene.flag("G1224"),scene.flag("G1343",False)]])
        self.assertEqual([i for i,c in enumerate(pages[1]["cmdblock"]) if c in list(map(scene.cue,scene.KEYS))],[0,2,5,7])
        self.assertEqual(pages[1]["cmdblock"][3],{"cmd":"cmd_compute","lvar":"G1224","op":"=","rvar":True})
        self.assertEqual(str(room).count("::Rokugan.dojoLesson("),4)

    def test_export(self):
        self.assertEqual(art.render(),h.read(f"resource/{art.FILE}.mot"))

    def test_soles(self):
        for i,name in enumerate(art.NAMES):
            cloth=h.mesh(h.game_person(name)[1]["path"])[0]
            sole=cloth.points[:,1]<3.
            w=cloth.weights()[sole]
            for f in range(art.COUNT):
                t=h.frame(art.FILE,art.COUNT*i+f)
                y=h.skin(cloth.points[sole],w,cloth.bones,t)[:,1]*art.SIZE[i][1]
                grounded=0
                for s,n in ((1,"F"),(-1,"N")):
                    target=art.step(i,f,s)
                    floor=y[cloth.points[sole,2]*s>0].min()
                    self.assertTrue(0.<=floor-target[1]<.0013,(name,n,f,floor))
                    grounded+=int(floor<.0013)
                    actual=t["foot"+n][3,:3]*art.SIZE[i]
                    self.assertLess(np.linalg.norm((actual-target)[::2]),.00045)
                self.assertGreaterEqual(grounded,1,(name,f))

    def test_strike_and_settle(self):
        for i,beats in enumerate(art.BEATS):
            def loc(name,f):
                return h.frame(art.FILE,i*art.COUNT+f)[name][3,:3]*art.SIZE[i]
            for a in beats:
                self.assertGreater(loc("handN",a)[0]-loc("handN",a-10)[0],.26)
                self.assertGreater(loc("handN",a)[0]-loc("handF",a)[0],.19)
                self.assertGreater(loc("footF",a)[2]-loc("footN",a)[2],.59)
                self.assertLess(loc("pelvis",a)[1]+.072,loc("pelvis",407)[1])
            self.assertGreater(loc("handF",259)[1]-loc("handF",327)[1],.221)
            self.assertLess(loc("footF",407)[2]-loc("footN",407)[2],.185)
            for f in range(art.COUNT):
                self.assertGreater(np.linalg.norm(loc("handN",f)-loc("handF",f)),.22)


def marks(folder,log,keys):
    points={(key,role,bone):np.array(pos.split(),dtype=float) for key,role,bone,pos in
            re.findall(r"^\[DOJO-POINT\] (\w+) (\w+) (\w+) (.+)$",log,re.M)}
    largest=0.
    for name,frame,_ in keys:
        assert (folder/(folder.name+"_"+name+".png")).is_file()
        for i,(role,x,z,angle) in enumerate((("teacher",8.839,11.65,2.878),("scout",10.214,11.42,3.406))):
            # Scene joints precede the width pass on the traveler's model.
            size=art.SIZE[i]/([1.075,1.,1.075] if i else [1.,1.,1.])
            f=float(frame)+i*art.COUNT
            a=h.frame(art.FILE,int(f))
            b=h.frame(art.FILE,int(f)+1)
            for bone in ("handN","handF","footN","footF","pelvis","head"):
                p=(a[bone][3,:3]*(1-f%1)+b[bone][3,:3]*(f%1))*size
                expected=[x+p[0]*np.sin(angle)-p[2]*np.cos(angle),1.01489+p[1],
                          z+p[2]*np.sin(angle)+p[0]*np.cos(angle)]
                err=np.linalg.norm(points[name,role,bone]-expected)
                largest=max(largest,err)
                assert err<.002,(name,role,bone,err,points[name,role,bone],expected)
    return largest


def verify(tag,case):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search("STUCK|NOT reached|NOT set|AN ERROR|Exception in thread| threw |compile error|field unavailable|cast unavailable",log)
    assert (folder/f"{tag}_settled.png").is_file()
    crew=CREW[case]
    states=re.findall(r"^\[DOJO-OUT\] (.+)$",log,re.M)
    keys=re.findall(r"^\[DOJO\] (\w+) ([\d.]+) (.+)$",log,re.M)
    ready,learned,teacher=int(case!="before"),int(case=="known"),int(case=="goro")
    lesson=case not in ("known","before","goro")
    body=lesson and case!="away"
    assert states[0]==f"M903 G{ready}{learned}{teacher} D0 H1 O0 T{crew}",states
    target=f"M164 G{ready}{int(lesson or learned)}{teacher} D{1-teacher} H1 O0 T{crew}"
    assert states[1:]==[target]*(2 if case=="named" else 1),states
    for line in ("The court let you go?","Natsuko learns the Crab kata Striking as Earth.","Now go home. Back to the Wall"):
        assert log.count(line)==int(lesson),line
    assert log.count("The Hida dojo. Come back")==int(case=="before")
    assert log.count("Practising? Good.")==int(case in ("named","known"))
    if case=="named":assert log.index(target)<log.index(": hold,z,123")<log.index("Practising? Good.")
    assert log.count("[DOJO-FREE] V0 P0 H1 O0 T"+crew)==int(body)
    assert log.count("[DOJO-FREE]")==int(body)
    names=[key+str(n) for key,steps in MARKS.items() for n in steps] if body else []
    if case=="cut":names=names[:5]
    if case=="late":names=names[:12]
    assert [(k,info) for k,f,info in keys]==[(n,f"G{int(not n.startswith('lesson'))} O1 T{crew}") for n in names],keys
    error=marks(folder,log,keys)
    print(tag,len(keys),states[-1],round(error*1000.,3),"mm peak joint deviation",flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="dojo_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
