"""Native controls and exact event inverses for both White Squid tide-pool views."""
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import unittest

import human_fit as h
import numpy as np
from PIL import Image
import squid_pool as scene
import squid_pool_assets as art

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=12,G300,G301,G321,G345,G347,G369,G371,G386,G388,G394,G395,G396,G1227=33"
CASES=("first","save","edge","cut","late")
OPEN="work490 work1567 drift355 drift1187 drift2036 drift2655".split()
GLOW="glow311 glow936 glow1417 glow1992 glow2509 glow3163".split()


class SquidPool(unittest.TestCase):
    def test_projection(self):
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M226"]
        original=scene.original(room,"M226")
        new={"M226":deepcopy(original)}
        scene.stage(new)
        snapshot=deepcopy(new)
        scene.stage(new)
        self.assertEqual(snapshot,new)
        self.assertEqual(scene.original(new["M226"],"M226"),original)
        self.assertIn(room,(original,new["M226"]))
        after=new["M226"]
        self.assertEqual({k for k,v in original["event"].items() if v!=after["event"][k]}, {"#3#","#4#"})
        for n,p,flag,keys,_ in scene.VISITS:
            old=scene.body(original,n,p,flag)
            staged=scene.body(after,n,p,flag)
            self.assertEqual(staged,[old[0],*(scene.cue(k) for k in keys),old[1],scene.cue("end"),*old[2:]])
        gate=scene.body(after,3,1,"G399")[-1]
        self.assertEqual(gate["cmdblocks"][0][-1]["key"],"menu_save")
        self.assertEqual(gate["cmdblocks"][1],[])
        self.assertEqual(gate["text1"],"Not yet.")
        scene.body(after,4,0,"G409").pop(1)
        with self.assertRaises(ValueError):scene.stage(new)

    def test_original_surfaces(self):
        env=h.table("native_environment/index.json")["M226"]
        self.assertIn(["iuchi_notes_table",25.75,1.5,11.75,.95,0.],env["placements"])
        surface=h.mesh("native_environment/iuchi_notes_table")[0].points[120:144]
        bench=h.mesh("native_environment/squid_kit")[0].points/32.
        self.assertTrue(np.all(bench[:,0]>-.353) and np.all(bench[:,0]<.196))
        self.assertTrue(np.all(bench[:,2]>-.2) and np.all(bench[:,2]<.16))
        gap=1.8661+bench[:,1].min()*.95-(1.5+surface[:,1].max()*.95)
        self.assertTrue(.0<gap<.002,gap)
        sea=h.mesh("native_environment/"+env["water"])[0].points
        edge=sea[sea[:,2]<13.]
        light=h.mesh("native_environment/squid_veil")[0].points/32.+[39.5,1.082,8.75]
        self.assertEqual(len(light),44)
        np.testing.assert_allclose(light[:,::2],edge[:,::2])
        self.assertTrue(np.all((light[:,1]-edge[:,1]>.002)&(light[:,1]-edge[:,1]<.003)))
        self.assertEqual(env["waterSequence"]["frames"],32)
        for u in np.linspace(0.,1.,113):
            x=41.163+u*.88
            z=10.254+.038*np.sin(u*np.pi)
            self.assertTrue(40.<x-1.085 and x+1.085<43.5)
            self.assertTrue(9.5<z-.699 and z+.699<11.)

    def test_light_stays_inside_both_banks(self):
        alpha=np.asarray(Image.open(io.BytesIO(art.field("veil"))))[:,:,3]
        def at(x,z):
            return alpha[round((z-6.)/5.5*(alpha.shape[0]-1)),
                         round((x-35.5)/8.*(alpha.shape[1]-1))]
        # Disconnected pocket, two inside corners, a rim and a shared seam.
        for x,z in ((38.75,6.75),(37.49,7.0),(37.,7.5),(35.56,7.75)):
            self.assertEqual(at(x,z),0)
        self.assertTrue(0<at(35.83,7.4)<at(36.43,7.4))
        self.assertGreater(at(36.43,7.5),145)
        self.assertGreater(at(41.68,10.28),145)

    def test_live_resources(self):
        for key,data in art.assets():
            current=h.read("resource/native_environment/"+key)
            self.assertEqual(hashlib.sha256(current).digest(),hashlib.sha256(data).digest(),key)


def run(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label) and k in CASES
    tag=f"pearl_{label}_{k}"
    flags=BASE
    if k in ("edge","cut","late"):flags+=",G399"
    if k in ("save","edge"):flags+=",G387"
    if k=="late":flags+=",G409,G400,G410,G411"
    where="35 26" if k in ("first","save") else "71.2 19.7"
    steps=["wait 4220",TRACE,"warp M226 "+where,"wait 10920","untilmap M226 28200","wait 611",TRACE]
    if k in ("edge","cut","late"):
        for _ in range(2):
            steps+=["goto 76 19.7 4168","wait 5786","untilmap M226 14386","wait 719",TRACE,
                    "goto 71.2 19.7 4314","wait 611"]
    steps+=["shot "+tag+"_end","wait 619"]
    _,late=playbot._launch(tag,"M903",17,11,steps,vars_=flags,lead="P101",
        party="P100,P102,P103" if k in ("save","edge") else "",lv="34",hidden=True,laptop=True,
        quiet=True,fast=True,choice="0" if k=="save" else "1",extra=[tag,"encinc 0"],secs=134)
    assert not late


def verify(label,k):
    tag=f"pearl_{label}_{k}"
    folder=OUT/tag
    text=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in text and "NOT reached" not in text and "EventRunner ERROR" not in text
    assert "BOT battle" not in text
    intro=k in ("first","save")
    shots=[s.split()[1:] for s in text.splitlines() if s.startswith("[TIDE]")]
    reads=[s.split()[1:] for s in text.splitlines() if s.startswith("[TIDE-END]")]
    wanted=OPEN if intro else [] if k=="late" else GLOW[:3] if k=="cut" else GLOW
    assert [s[0] for s in shots]==wanted,shots
    assert len(reads)==(1 if intro else 3),reads
    assert all(s[:2]==["L0","V1"] and s[3]=="O33" for s in reads),reads
    roster="TP101,P100,P102,P103" if k in ("save","edge") else "TP101"
    assert all(s[-1]==roster for s in reads+shots),reads+shots
    assert text.count("A sea-cave shrine.")==int(intro)
    assert text.count("The shrine's outer gate.")==int(intro)
    assert text.count("At the tide-pool's edge")==int(k in ("edge","cut"))
    assert text.count("CHOICE 0: Rest and save.")==int(k=="save")
    assert text.count("CHOICE 1: Not yet.")==int(k=="first")
    assert text.count("(Rested. HP and MP restored.)")==int(k=="save")
    assert text.count("skip menu_save (test player)")==int(k=="save")
    expected="G100000" if k=="first" else "G101000" if k=="save" else "G111000" if k=="edge" else "G110000" if k=="cut" else "G110111"
    assert reads[-1][2]==expected,reads
    if not intro:
        initial={"edge":"G101000","cut":"G100000","late":"G110111"}
        assert reads[0][2]==initial[k],reads
        assert reads[1]==reads[2]
    if k=="save":assert reads[-1][4]=="H4"
    if k=="cut":assert "[TIDE-CUT] Q0 H000 P1" in text
    for name,event,props,flags,x,v,team in shots:
        assert event=="E10" and flags==("G10" if intro else "G11")
        assert props==("H100" if name.startswith("work") else "H011" if intro else "H010")
        assert (folder/f"{tag}_{name}.png").stat().st_size>4096
    def frame(name):
        with Image.open(folder/f"{tag}_{name}.png") as img:
            return np.asarray(img.convert("RGB").resize((960,540)),dtype=float)
    if intro:
        # Detect the visible pale shape separately from the scene object's anchor.
        centers=[]
        for name in ("drift1187","drift2036","drift2655"):
            pale=frame(name)[150:343,130:795,0]>160
            assert pale.sum()>6200,(tag,name,pale.sum())
            centers.append(np.where(pale)[1].mean())
        assert centers[1]-centers[0]>38 and abs(centers[2]-centers[1])<7,centers
        x=[float(s[4][1:]) for s in shots[2:]]
        assert x[2]-x[0]>.8 and x[2]==x[3]
    if k=="edge":
        def lum(name):
            return frame(name)[170:270,320:410].mean()
        assert lum("glow1417")>lum("glow311")+20
        assert lum("glow3163")<lum("glow1417")-45
        peak=frame("glow1417")
        for region in (peak[398:448,789:881],peak[319:360,231:265]):
            assert (region.min(axis=2)>170).sum()<8,(tag,"light outside bank")
    print(tag,len(shots),reads,flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in sys.argv[3:]:
            if sys.argv[1]=="--engine":run(sys.argv[2],k)
            verify(sys.argv[2],k)
    else:unittest.main()
