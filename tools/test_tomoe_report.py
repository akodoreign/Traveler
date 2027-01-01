"""Tomoe's report, Natsuko's injury and the Coast Road dispatch."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import human_fit as h
from pack_voices import key
import tomoe_report as scene
import tomoe_report_assets as art


ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
MARKS=("report520 report1955 months760 answer637 ribs499 ribs1490 half939 leave632 rather752 "
       "stubborn994 coast1128 rest724 refuse766 guard911 cart734 good972 try873 "
       "go343 go821 go1436 go2804").split()
CASES={"named":"","heard":"","cut":"P132","before":"","after":"",
       "eight":"P106,P107,P104,P105,P103,P102,P101"}


def room():
    return json.loads((h.PROJECT/"data/map.json").read_bytes())["M110"]


def original():
    return scene.body(scene.original(room(),"M110"))


def verify(label,k):
    tag=f"briefing_{label}_{k}"
    d=OUT/tag
    t=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished" in t and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|NOT set|compile error|cast unavailable",t)
    team="CP100"+(","+CASES[k] if CASES[k] else "")
    active=k not in ("after","before")
    lines=[s.split()[1:] for s in t.splitlines() if s.startswith("[REPORT-OUT]")]
    end=["M110","V1","B0","T1",team]
    assert lines==[["M903","V1","B0","T0",team]]+[end]*(1+int(k=="named")),lines
    marks=[s.split()[1:] for s in t.splitlines() if s.startswith("[REPORT]")]
    expected=MARKS[:6] if k=="cut" else MARKS if active else []
    assert [m[0] for m in marks]==expected,marks
    cameras=re.findall(r"^\[REPORT-CAM\] (\S+)$",t,re.M)
    assert cameras==(["report","ribs"] if active else []),cameras
    widths=re.findall(r"^\[REPORT-WIDTH\] (\w+) ([0-9.]+)$",t,re.M)
    assert widths==[(m,"1.07500") for m in expected],widths
    assert "[REPORT-DRIFT]" not in t
    aim=[s.split()[1:] for s in t.splitlines() if s.startswith("[REPORT-LENS]")]
    assert [m[0] for m in aim]==expected
    for i,(mark,x,y,z,zoom) in enumerate(aim):
        target=[10.54,2.114,12.334,.856] if i<4 else [10.54,1.837,11.266,2.24]
        if mark in ("go1436","go2804"):
            # The follow moves only along the path to the door.
            assert 9.009<float(z)<target[2]
            target[2]=float(z)
        np.testing.assert_allclose(np.array([x,y,z,zoom],float),target,atol=.0005)
    xyz={}
    for line in t.splitlines():
        if not line.startswith("[REPORT-XYZ]"):continue
        _,name,id,*values=line.split()
        xyz.setdefault(name,{})[id]=np.array(values,float)
    for mark,ms,active_event,flags,actors,order in marks:
        assert (active_event,flags,actors,order)==("O1","F11","A11100",team),(mark,actors,order)
        assert (d/f"{tag}_{mark}.png").stat().st_size>4096
        p=xyz[mark]
        np.testing.assert_allclose(p["chief"],[10.54,1.014893+.00442*1.18,12.65],atol=.0002)
        assert p["base"][2]<=10.051 and abs(p["base"][1]-1.012353)<.0002
        np.testing.assert_allclose(p["paper"],[10.54,1.014893+.893*1.18,12.65-.359*1.18],atol=.0004)
        for id,s in (("near",-1),("far",1)):
            np.testing.assert_allclose(p[id]-p["paper"],np.array([.158*s,0.,.0465])*1.18,atol=.001)
        distance=np.linalg.norm(p["head"]-p["paper"])
        assert .330*1.18<distance<.37*1.18,(mark,distance)
        if mark in ("ribs1490","half939"):
            np.testing.assert_allclose(p["ribs"]-[10.54,1.014893,10.05],[.154,.992,.11882],atol=.0024)
    if "go2804" in xyz:assert xyz["go2804"]["base"][2]<8.49
    if k in ("named","eight"):
        # The map, brush strokes and back wall are stationary across the
        # whole exchange. Leave faces, gestures, the HUD and the pan out.
        from PIL import Image
        def desk(mark):
            with Image.open(d/f"{tag}_{mark}.png") as im:
                w,h=im.size
                return np.asarray(im.convert("RGB").crop((
                    round(w*295/960),round(h*70/540),round(w*611/960),round(h*352/540))),float)
        still=desk(MARKS[4])
        assert still.std()>20.
        for mark in MARKS[5:-2]:
            changed=np.mean(np.abs(desk(mark)-still)>9.)
            assert changed<.01,(mark,changed)
    limit=k!="before"
    for var,val in (("G010",limit),("G011",limit),("G012",False),("G1227",8 if limit else 0)):
        assert f"BOT var {var} = {str(val).lower()}\n" in t,(var,val)
    msgs=original()[1:18] if active else []
    if k in ("before","after","named"):
        msgs+=room()["event"]["#2#"]["page"][int(limit)]["cmdblock"]
    expected=[c["name"]+": "+c["text"] for c in msgs]
    spoken=re.findall(r"^\[RT\] MSG (.*)$",t,re.M)
    if k=="heard":
        # Real-time playback logs both the event and its dialogue widget.
        expected=[s for m in expected for s in (m,m)]
        clips=[key(c["name"],c["text"]) for c in msgs[:16]]
        for kind in ("SAY","END","CUT"):
            got=[i for i in re.findall(r"HEAR "+kind+r" (-?\d+)",t) if i in clips]
            assert got==([] if kind=="CUT" else clips),(kind,got)
    assert spoken==expected,(spoken,expected)
    print(tag,len(marks),lines[-1],flush=True)


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    tag=f"briefing_{label}_{k}"
    flags="G100,G010=false,G011=false,G012=false,G1227=0" if k=="before" else "G100,G010,G011=false,G012=false,G1227=0"
    if k=="after":flags="G100,G010,G011,G012=false,G1227=8"
    steps=["wait 4106",TRACE,"warp M110 15 12","wait 4903","untilmap M110 155000","wait 979",
           "vars G010 G011 G012 G1227",TRACE,"pos","shot "+tag+"_end"]
    if k=="named":
        steps+=["warp M903 27 22","wait 2492","warp M110 15 12","wait 4451","untilmap M110 21100",TRACE]
    if k in ("before","after","named"):steps+=["talkto 21 19","wait 4267","pos"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead="P100",party=CASES[k],vars_=flags,lv="5",
        choice="0",fast=k!="heard",hidden=True,laptop=True,quiet=True,
        extra=[tag,"clock 6","clockspeed 0","encinc 0"]+(["hear"] if k=="heard" else []),secs=212)
    assert not late


class ReportTests(unittest.TestCase):
    def test_exact(self):
        import gen_maps
        live=room()
        plain=scene.original(live,"M110")
        for first in (plain,{"event":gen_maps.make("M110")[1].ev}):
            r=deepcopy(first)
            for _ in range(2):
                scene.stage({"M110":r})
                self.assertEqual(json.dumps(scene.original(r,"M110")),json.dumps(first))
                seq=scene.body(r)
                self.assertEqual([s for s in seq if s.get("code","").startswith(scene.PREFIX)],
                                 [scene.cue(k) for k in scene.KEYS+["end"]])
                idx=seq.index(scene.cue("end"))
                self.assertTrue(seq[idx+1]["text"].startswith("Objective:"))
                if len(seq)>idx+2:self.assertEqual(seq[idx+2]["lvar"],"G1227")
            if first is plain and live!=plain:self.assertEqual(live,r)
            seq.remove(scene.cue("half"))
            with self.assertRaises(ValueError):scene.stage({"M110":r})

    def test_recordings(self):
        voice=h.PROJECT/"resource/voice_en"
        lines=json.loads((voice/"index.json").read_bytes())["lines"]
        for c in original()[1:17]:
            i,start,size=lines[key(c["name"],c["text"])]
            with (voice/f"voice{i:02d}.pak").open("rb") as src:
                src.seek(start)
                self.assertEqual(src.read(4),b"OggS")
                self.assertGreaterEqual(src.seek(0,2),start+size)

    def test_read(self):
        m=h.mesh(h.game_person("side_tomoe")[0]["path"])[0]
        w=m.weights()
        for side,s in (("N",-1),("F",1)):
            keep=w[:,[n=="hand"+side or n.startswith(art.FINGERS) and n[-2]==side for n in m.bones]].sum(1)>.50
            for i in range(0,98,7):
                f=h.frame(art.BANK,i)
                points=h.skin(m.points[keep],w[keep],m.bones,f)*art.SCALE[0]+art.Y*art.LIFT[0]
                delta=points-art.CENTER-art.WIDTH*s*art.Z
                self.assertLess(abs(np.hypot(delta[:,0],delta[:,2]).min()-.016),.0003)
                # The head remains above and behind the document.
                head=f["head"][3,:3]*art.SCALE[0]+art.Y*art.LIFT[0]
                self.assertGreater(art.CENTER[0]-head[0],.326)
                self.assertGreater(head[1]-art.CENTER[1],.085)

    def test_facing_across_the_desk(self):
        office=h.Mesh(h.read("resource/native_environment/m110_tomoe_garrison_office.mdl"))
        faces=np.concatenate(office.faces).astype(int).reshape(-1,3)
        tri=office.points[faces]
        def height(x,z):
            a,b,c=tri.transpose(1,0,2)
            b=b-a
            c=c-a
            with np.errstate(invalid="ignore",divide="ignore"):
                d=b[:,0]*c[:,2]-b[:,2]*c[:,0]
                u=((x-a[:,0])*c[:,2]-(z-a[:,2])*c[:,0])/d
                v=((z-a[:,2])*b[:,0]-(x-a[:,0])*b[:,2])/d
                return (a[:,1]+b[:,1]*u+c[:,1]*v)[(u>=0)&(v>=0)&(u+v<=1)].max()
        # Actual floor and map surface, excluding the stacked sheets and cup.
        self.assertAlmostEqual(height(10.54,11.25),1.965088,places=5)
        heights=[]
        for i,(key,frame,z,width,scale) in enumerate((
                ("side_tomoe",43,12.65,1.,1.18),
                ("trav_natsuko",98,10.05,1.075,1.))):
            pose=h.frame(art.BANK,frame)
            points=[]
            for piece in h.game_person(key):
                b=h.mesh(piece["path"])[0]
                m=h.skin(b.points,b.weights(),b.bones,pose,width,piece["role"]=="face")
                points.append((m*(art.SCALE[i]/[width,1.,width])+art.LIFT[i]*art.Y)*scale)
            actor=np.vstack(points)
            self.assertAlmostEqual(height(10.54,z),1.014893,places=5)
            self.assertLess(abs(actor[:,1].min()),.0002)
            if not i:self.assertGreater(z-actor[:,0].max(),12.009)
            else:self.assertLess(z+actor[:,0].max(),10.559)
            heights.append(actor[:,1].max())
        self.assertLess(abs(heights[0]-heights[1]),.06)

    def test_ribs(self):
        m,c=[h.mesh(part["path"])[0] for part in h.game_person("trav_natsuko")[:2]]
        f=h.frame(art.BANK,art.INDEX["steady"]-1)
        def skin(b):
            native=art.SCALE[1]/[1.075,1.,1.075]
            return h.skin(b.points,b.weights(),b.bones,f,1.075)*native+art.Y*art.LIFT[1]
        hands=[k=="handN" or k.startswith(art.FINGERS) and k[-2]=="N" for k in m.bones]
        fingers=skin(m)[m.weights()[:,hands].sum(1)>.50]
        ix=np.concatenate(c.faces).astype(int).reshape(-1,3)
        chest=c.weights()[:,[k in ("chest","spine","pelvis") for k in c.bones]].sum(1)>.55
        tri=skin(c)[ix[chest[ix].all(1)]]
        a,b,d=tri[(tri[:,:,0].max(1)>.068)&(tri[:,:,1].max(1)>.937)&(tri[:,:,1].min(1)<1.091)].transpose(1,0,2)
        b=b-a
        d=d-a
        det=b[:,1]*d[:,2]-b[:,2]*d[:,1]
        gap=np.inf
        with np.errstate(invalid="ignore",divide="ignore"):
            for x,y,z in fingers:
                u=((y-a[:,1])*d[:,2]-(z-a[:,2])*d[:,1])/det
                v=((z-a[:,2])*b[:,1]-(y-a[:,1])*b[:,2])/det
                top=(a[:,0]+u*b[:,0]+v*d[:,0])[(u>=0)&(v>=0)&(u+v<=1)]
                if len(top):gap=min(gap,x-top.max())
        self.assertTrue(-.0003<gap<.0025,gap)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
