"""Kyuden Hida. Verify the evidence, guest exits and actor-local restoration."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
from PIL import Image
import human_fit as h
from pack_voices import key
import winter_verdict as scene
import winter_verdict_assets as art

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FULL="P106,P101,P107,P102,P103,P104,P105"
CASES={"company":"P123,P120,P124","eight":FULL,"split":"P132,P120","cut":"P132,P124",
       "prior":"P132","guard":"P123,P132","early":"P132"}
INTRO="read1201 read2813 bow413 bow1433 bow2438 bow4127 window1232 strings923 know656 why623 truth936 look750 look1881 tears719 tears2694 tears3642 tears4659".split()
SEND=["depart1206","depart3235","depart5414"]


def room():
    return json.loads((h.PROJECT/"data/map.json").read_bytes())["M504"]


class VerdictTests(unittest.TestCase):
    def test_story(self):
        live=room()
        plain=scene.original(live,"M504")
        rows=scene.body(plain)
        self.assertEqual(len(rows),20)
        for objective in (True,False):
            for ladder in (True,False):
                test=deepcopy(plain)
                seq=scene.body(test)
                if not ladder:seq.pop()
                if not objective:del seq[13]
                before=json.dumps(test)
                for _ in range(2):
                    scene.stage({"M504":test})
                    self.assertEqual(json.dumps(scene.original(test,"M504")),before)
                    self.assertEqual(sum(c.get("code","").startswith(scene.PREFIX) for c in seq),12)
                if objective and ladder:self.assertEqual(live,test)
                if objective:
                    self.assertEqual(seq[seq.index(rows[12])+1],rows[13])
                self.assertEqual(seq[seq.index(rows[14])+1],scene.cue("end"))
                self.assertEqual([c["playerid"] for c in seq if c["cmd"]=="cmd_memberop"],list(scene.GUESTS))
                seq.remove(scene.cue("why"))
                with self.assertRaises(ValueError):scene.stage({"M504":test})

    def test_recordings(self):
        voice=h.PROJECT/"resource/voice_en"
        lines=json.loads((voice/"index.json").read_bytes())["lines"]
        raw=scene.body(scene.original(room(),"M504"))
        for i in [*range(1,12),14]:
            part,start,size=lines[key(raw[i]["name"],raw[i]["text"])]
            with (voice/f"voice{part:02d}.pak").open("rb") as src:
                src.seek(start)
                self.assertEqual(src.read(4),b"OggS")
                self.assertGreaterEqual(src.seek(0,2),start+size)

    def test_irises(self):
        _,mats=h.mesh("native_human/side_kuhime_modelled_portrait_face")[:2]
        fn="resource/native_environment/tex/verdict_eyes.png"
        atlas=np.array(Image.open(art.BytesIO(h.read(fn))).convert("RGB"),int)
        base=np.array(Image.open(art.BytesIO(h.read(mats[2]["texture"]))).convert("RGB"),int)
        v,u=np.mgrid[:1024,:1024]
        changed=(atlas!=base).any(axis=2)
        blue=(atlas[:,:,2]-atlas[:,:,0]>60)
        valid=np.zeros(changed.shape,bool)
        for x in (415.5,652.5):
            area=((u-x)/39.8)**2+((v-911.)/62.)**2<1.
            valid|=area
            self.assertGreater((blue&changed&area).sum(),3200)
        self.assertFalse((changed&~valid).any())

    def test_contact(self):
        def body(who,i):
            return h.mesh(h.game_person("side_"+who)[i]["path"])[0]
        def pose(m,who,k,t,mask=slice(None)):
            state=h.frame(art.BANK,art.INDEX[k]+t)
            points=h.skin(m.points[mask],m.weights()[mask],m.bones,state)
            return points*art.SCALE[who]+art.LIFT[who]*art.Y
        def hand(m,side):
            bones=[b=="hand"+side or b.startswith(art.FINGERS) and b[-2]==side for b in m.bones]
            return m.weights()[:,bones].sum(1)>.44
        robe=body("kage",1)
        mesh=body("kuhime",0)
        palm=hand(mesh,"N")
        for frame in (0,41,63,85):
            verts=pose(robe,"kage","grief",frame)
            tris=verts[np.concatenate(robe.faces).astype(int).reshape(-1,3)]
            p,b,c=tris[(tris[:,:,2].max(1)>.07)&(tris[:,:,1].max(1)>1.02)].transpose(1,0,2)
            b=b-p
            c=c-p
            det=b[:,0]*c[:,2]-b[:,2]*c[:,0]
            gap=np.inf
            with np.errstate(invalid="ignore",divide="ignore"):
                for x,y,z in pose(mesh,"kuhime","comfort",frame,palm)+art.CLOSE:
                    u=((x-p[:,0])*c[:,2]-(z-p[:,2])*c[:,0])/det
                    v=((z-p[:,2])*b[:,0]-(x-p[:,0])*b[:,2])/det
                    top=(p[:,1]+u*b[:,1]+v*c[:,1])[(u>=0)&(v>=0)&(u+v<=1)]
                    if len(top):gap=min(gap,y-top.max())
            if frame==0:self.assertGreater(gap,.1)
            else:self.assertLess(abs(gap),.0007)
        # Kage brings his fingers almost to his face, without clipping.
        mesh=body("kage",0)
        face=body("kage",2)
        near=hand(mesh,"N")
        skin=(face.points[:,0]>2.)&(face.points[:,1]>102.)&(face.points[:,1]<111.)
        for t in (39,50,66,83):
            pupil=pose(face,"kage","grief",t,skin)
            fingers=pose(mesh,"kage","grief",t,near)
            selected=pupil[(pupil[:,0]>.1)&(pupil[:,2]<0.)&(pupil[:,2]>-.09)]
            nearest=min(np.linalg.norm(selected-v,axis=1).min() for v in fingers)
            self.assertGreater(nearest,.002)
            self.assertLess(nearest,.013)
        mesh=body("michio",0)
        for side,s in (("F",1),("N",-1)):
            handmask=hand(mesh,side)
            for t in range(0,73,4):
                p=pose(mesh,"michio","names",t,handmask)-art.GRIP-art.WIDTH*s*art.Z
                self.assertLess(abs(np.hypot(p[:,0],p[:,2]).min()-.01628),.00071)


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    tag=f"verdict_{label}_{k}"
    flags="G100,G101,G054,G200,G201,G210,G230,G211=1,G608,G607,G293=7,G294=3,G224,G225,G226,G1227=231"
    if k!="early":flags+=",G214"
    if k=="prior":flags+=",G216,G1227=14"
    steps=["wait 4307",TRACE,"warp M504 63 58","wait 5216","untilmap M504 137000","wait 1183",
           "vars G214 G216 G1227",TRACE,"pos","shot "+tag+"_end"]
    if k=="company":
        steps+=["warp M903 27 22","wait 1971","warp M504 63 58","wait 4987","untilmap M504 18393","wait 714",TRACE]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead="P100",party=CASES[k],vars_=flags,lv="39",
        choice="0",fast=True,hidden=True,laptop=True,quiet=True,
        extra=[tag,"clock 18","clockspeed 0","encinc 0"],secs=181)
    assert not late


def verify(label,k):
    tag=f"verdict_{label}_{k}"
    folder=OUT/tag
    t=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in t and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|compile error|cast unavailable",t)
    team="P100,"+CASES[k]
    active=k not in ("early","prior")
    left=",".join(n for n in team.split(",") if n not in scene.GUESTS)
    stops=[s.split()[1:] for s in t.splitlines() if s.startswith("[VERDICT]")]
    assert stops==[["M903","V1","C"+team]]+[["M504","V1","C"+left]]*(1+int(k=="company")),stops
    marks=[s.split()[1:] for s in t.splitlines() if s.startswith("[VERDICT-VIEW]")]
    guests=[int(n in team) for n in scene.GUESTS]
    expected=INTRO+SEND[:sum(guests)] if active else []
    assert [row[0] for row in marks]==expected,marks
    for name,ms,ok,flags,props,cloth,eyes,actors,members in marks:
        assert (ok,flags,members)==("O1","G11","C"+team),(name,ok,flags,members)
        send=name.startswith("depart")
        late=name.startswith("tears")
        reading=name.startswith("read")
        below=reading or name.startswith("bow")
        assert props=="M%d%d%d%d"%(reading,not send and not below,late,send and guests[2]),(name,props)
        assert cloth=="D%d%d%d"%(not send,not send,late),(name,cloth)
        assert actors==("A%d%d%d"%tuple(guests) if send else "A000"),(name,actors)
        if name=="tears4659":assert eyes=="E812",eyes
        assert (folder/f"{tag}_{name}.png").stat().st_size>4096
    assert t.count("[VERDICT-END] B0 V1")==int(active)+int(active and any(guests))
    samples=[s.split()[1:] for s in t.splitlines() if s.startswith("[VERDICT-HAND]")]
    assert len(samples)==(4+sum(guests)*guests[2] if active else 0),samples
    for name,*coords in samples:
        center,near,far=np.array(coords,float).reshape(3,3)
        if name.startswith("depart"):
            for side,p in ((-1,near),(1,far)):
                np.testing.assert_allclose(p-center,[side*.139,0.,.0465],atol=.0016)
        elif name!="tears719":
            np.testing.assert_allclose(near-center,[.020,1.08672,-.180],atol=.002)
    if active:
        with Image.open(folder/f"{tag}_tears4659.png") as image:
            red,green,blue=np.asarray(image.convert("RGB").resize((960,540)),int).transpose(2,0,1)
        iris=(blue-red>43)&(blue-green>19)&(blue>60)
        for x in (445,515):assert iris[145:185,x-17:x+17].sum()>40
    for var,val in (("G214","true" if k!="early" else "false"),("G216","true" if k!="early" else "false"),
                    ("G1227",14 if k!="early" else 231)):
        assert f"BOT var {var} = {val}\n" in t,(var,val)
    stock=scene.body(scene.original(room(),"M504"))
    expected=[c["name"]+": "+c["text"] for c in stock if c["cmd"]=="cmd_showmsg"] if active else []
    spoken=re.findall(r"^\[RT\] MSG (.*)$",t,re.M)
    assert spoken==expected,(spoken,expected)
    print(tag,len(marks),stops[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
