"""Cove Fort. The ordinary Check, repeat, visitor, interruption, and fit to the playable terrain."""
from copy import deepcopy
from pathlib import Path
import io
import json
import re
import sys
import unittest
import numpy as np
from PIL import Image

import cove_tracks as scene
import cove_tracks_assets as art
import human_fit as h

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CASES={"solo":("P101",""),"guest":("P104",""),"eight":("P103",""),
       "repeat":("P101","P104"),"cut":("P106",""),"post":("P104","P101"),"walk":("P101","")}


class CoveTracks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M222"]
        cls.old=scene.original(cls.room,"M222")

    def test_inverse_and_no_other_change(self):
        old=self.old
        m={"M222":deepcopy(old)}
        for _ in range(2):
            scene.stage(m)
            self.assertEqual(m["M222"],self.room)
            self.assertEqual(scene.original(m["M222"],"M222"),old)
        line,=scene.body(old)
        self.assertEqual(line["text"],scene.NARRATION)
        self.assertEqual(line["name"],"")
        self.assertEqual(line["uiclose"],2)
        expected=deepcopy(old)
        scene.body(expected)[:]=[scene.cue("sand"),line,scene.cue("end")]
        self.assertEqual(expected,self.room)
        self.assertEqual(self.room["event"]["#6#"]["pos"],[34,4,20,2])
        scene.body(m["M222"]).pop(0)
        with self.assertRaises(ValueError):scene.stage(m)

    def test_contact(self):
        obj=h.mesh("native_environment/cove_tracks")[0]
        native=art.grade()
        self.assertEqual(native.shape,(130,3,3))
        placed=obj.points[obj.faces[0]]/32.
        np.testing.assert_array_equal(placed,native)
        self.assertEqual(len(np.unique(native[:,:,1])),3)
        np.testing.assert_allclose(obj.stream[4],(obj.points/32.)[:,::2]/art.SPAN+.5,atol=.001)
        # A single unbroken strip, even across the two changes in slope.
        a,b,c=placed[:,:,(0,2)].transpose(1,0,2)
        area=np.abs(np.linalg.det(np.stack((b-a,c-a),axis=1))).sum()*.5
        self.assertAlmostEqual(area,np.prod(art.SPAN))

    def test_shipped_texture(self):
        for name,blob in art.assets():
            self.assertTrue(blob==h.read("resource/native_environment/"+name),name)
        pixels=np.asarray(Image.open(io.BytesIO(h.read("resource/native_environment/tex/cove_tracks.png"))))
        alpha=pixels[:,:,3]
        self.assertFalse(alpha[[0,-1],:].any() or alpha[:,[0,-1]].any())
        self.assertGreater(((pixels[:,:,2]>195)&(alpha>144)).sum(),500)
        for x,z,heading,_,_ in art.STEPS:
            angle=np.deg2rad(heading)
            direction=np.array([np.cos(angle),np.sin(angle)])
            for offset in (-.087,.045):
                mark=np.array([x,z])+offset*direction-art.CENTER[::2]
                u,v=np.rint((mark/art.SPAN+.5)*art.SIZE).astype(int)
                self.assertGreater(alpha[v,u],95,(u,v))


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    tag=f"tracks_{label}_{k}"
    leader,extra=CASES[k]
    flags="G060=12,G300,G301,G321,G345,G347,G369,G371,G386,G388,G389,G1242,G1660,G1760,G1227=241,G1761,G1762,G1763,G1764"
    if k=="post":flags+=",G390,G391,G392,G1765"
    # The stationary formation after a warp puts followers directly in
    # front of the Check ray. Step in from the quay to turn them aside.
    approach=["warp M222 34 17.72","wait 7490"]
    if k=="eight" or extra:
        approach=["warp M222 29.4 18.12","wait 7531","goto 33.98 18.86 7200","wait 712"]
    steps=["wait 3454",TRACE,*approach,"face 34 20","wait 793",
           TRACE,"shot "+tag+"_quay","wait 368"]
    for _ in range(1+int(k=="repeat")):
        steps+=["hold z 220","wait 1893","untilmap M222 21670","wait 992",TRACE]
    if k=="walk":
        steps+=["goto 42.27 17.52 8690","goto 43.9 14.97 8400","wait 491",TRACE]
    steps+=["shot "+tag+"_end","wait 492"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=leader,party=extra,vars_=flags,
        lv="41",hidden=True,laptop=True,quiet=True,fast=True,
        extra=[tag,"clock 13.4","clockspeed 0","encinc 0"],secs=102)
    assert not late


def verify(label,k):
    tag=f"tracks_{label}_{k}"
    folder=OUT/tag
    text=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in text and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|field unavailable|cast unavailable",text)
    rows=[s.split()[1:] for s in text.splitlines() if s.startswith("[TRACK-END]")]
    shots=[s.split()[1:] for s in text.splitlines() if s.startswith("[TRACK]")]
    lead,party=CASES[k]
    assert len(rows)==3+int(k in ("repeat","walk")) and rows[1][1]=="D6",rows
    if k=="walk":
        fields=re.findall(r"^\[TRACK-FIELD\] ([\d.]+) ([\d.]+) ([\d.]+)",text,re.M)
        x,y,z=map(float,fields[-1])
        assert 21.5<x<22.4 and 7.25<z<7.8,fields
    team=rows[0][-1][1:].split(",")
    if k=="eight":
        assert sorted(team)==[f"P{i}" for i in range(100,108)] and team[0]==lead
    else:assert team==([lead,party] if party else [lead])
    assert all(row[-1]==rows[0][-1] for row in rows+shots)
    for i,row in enumerate(rows):
        assert row[2:4]==["V1","A1" if i else "A0"],rows
        if i:
            assert row[0]=="M222" and row[4]==("G1111" if k=="post" else "G0000"),row
    assert text.count("Bootprints in the sand")==text.count("(Danger 30-33)")==1+int(k=="repeat")
    marks=(449,1128) if k=="cut" else (449,1128,1519,2074,2834,3638)
    assert [s[0] for s in shots]==["sand"+str(t) for t in marks],shots
    for key,owner,active,visible,_ in shots:
        assert [owner,active,visible]==["O1","A1","V1"],shots
        assert (folder/f"{tag}_{key}.png").stat().st_size>4096
    # Confirm the marks rendered into the world in both views. Exclude the
    # message region and, for the wider shot, the dock, lantern and seawall.
    def sample(mark):
        with Image.open(folder/f"{tag}_sand{mark}.png") as frame:
            return np.asarray(frame.convert("RGB").resize((960,540)))
    close=sample(1128)[113:370,290:907]
    soles=(close[:,:,0]<156)&(close[:,:,1]<125)&(close[:,:,2]<94)
    assert 6200<soles.sum()<23500 and close[:,:,0].mean()>174,tag
    if k!="cut":
        wide=sample(3638)
        x,y=np.meshgrid(np.arange(960),np.arange(540))
        strip=wide[(x>273)&(x<553)&(np.abs((x-405)*.605+y-295)<41)]
        paint=(strip[:,2]>171)&(strip[:,1]>201)&(strip[:,0]>224)
        groove=(strip[:,1]<107)&(strip[:,2]<85)
        assert paint.sum()>36 and groove.sum()>2100,(tag,paint.sum(),groove.sum())
    print(tag,len(shots),rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for k in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],k)
            verify(sys.argv[2],k)
    else:unittest.main()
