"""The actual Hachiman shrine, M141 #19, including repeat and release."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
from PIL import Image

import hachiman_rites as scene
import human_fit as h
from pack_voices import key
from shrine_lantern_assets import ROLES,SIZE


OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FULL="P101,P102,P103,P104,P105,P107,P100"
CASES={"water":("P100","P104","00"),"named":("P100","P104","1"),"guest":("P104","","1"),
       "heard":("P100","P104","1"),"rear":("P106",FULL,"1"),"leave":("P104","","2"),"cut":("P106","","1")}
EAVES=["eaves691","eaves2057"]
SIT=["meditate545","meditate1744","meditate3526"]
WATER=["cloud296","cloud1398","cloud2946","clear881"]


def room():
    return json.loads((h.PROJECT/"data/map.json").read_bytes())["M141"]


def walk(rows):
    for c in rows:
        yield c
        for leaf in c.get("cmdblocks",[]):yield from walk(leaf)


class HachimanTests(unittest.TestCase):
    def test_projection(self):
        live=room()
        plain=scene.original(live,"M141")
        expected=deepcopy(plain)
        scene.stage({"M141":expected})
        if plain!=live:self.assertEqual(live,expected)
        for raw in (False,True):
            trial=deepcopy(plain)
            _,menu=scene.body(trial)
            if raw:
                menu["text0"]="Pray. (Cleanse Taint)"
                menu["cmdblocks"][0][1]["cmdblocks"][0][0]["text"]="The offering water clouds over, then clears. The Taint is gone."
            for _ in range(2):
                scene.stage({"M141":trial})
                self.assertEqual(trial,expected)
                self.assertEqual(json.dumps(scene.original(trial,"M141")),json.dumps(plain))
                cues=[c for c in walk(scene.body(trial)) if c.get("code","").startswith("::Rokugan.hachimanRites(")]
                self.assertEqual(cues,[scene.cue(k) for k in "eaves end cloud end clear end meditate end".split()])
                menu=scene.body(trial)[-1]
                pray,sit,leave=menu["cmdblocks"]
                self.assertEqual(leave,[])
                cleanse,branch=pray
                self.assertEqual(cleanse["code"],"W = ::Rokugan.cleanseTaint();")
                self.assertEqual(branch["reqs"],[dict(lvar="W",op=">=",rvar=1)])
                self.assertEqual(sit[0],scene.body(plain)[1]["cmdblocks"][1][0])

    def test_recordings(self):
        folder=h.PROJECT/"resource/voice_en"
        index=json.loads((folder/"index.json").read_bytes())["lines"]
        rows=scene.body(scene.original(room(),"M141"))
        links=[key(c["name"],c["text"]) for c in walk(rows) if c["cmd"]=="cmd_showmsg"]
        self.assertEqual(links,["-591154399","1043527515","2126208440","1952346272"])
        for k in links:
            i,pos,n=index[k]
            with (folder/f"voice{i:02d}.pak").open("rb") as fp:
                fp.seek(pos)
                self.assertEqual(fp.read(4),b"OggS")
                self.assertGreaterEqual(fp.seek(0,2),pos+n)

    def test_contact(self):
        terrain=h.Mesh(h.read("resource/native_environment/m141_hida_overland.mdl"))
        tris=terrain.points[np.concatenate(terrain.faces).astype(int).reshape(-1,3)]
        a,b,c=tris.transpose(1,0,2)
        u=b-a
        v=c-a
        det=u[:,0]*v[:,2]-u[:,2]*v[:,0]
        def heights(x,z):
            with np.errstate(invalid="ignore",divide="ignore"):
                dx,dz=x-a[:,0],z-a[:,2]
                s,t=(dx*v[:,2]-dz*v[:,0])/det,(dz*u[:,0]-dx*u[:,2])/det
                y=a[:,1]+s*u[:,1]+t*v[:,1]
                return y[(s>=-.0001)&(t>=-.0001)&(s+t<=1.0001)&(abs(det)>1e-9)]
        for x in [45.332,45.646,45.931,46.225,46.564,46.868,47.193,47.529,47.854]:
            ys=heights(x,14.416)
            self.assertLess(np.min(abs(ys-4.963)),.009)
        for dx in [-.1,0.,.1]:
            for dz in [-.11,0.,.11]:
                self.assertLess(np.min(abs(heights(46.54+dx,13.824+dz)-2.018555)),.0001)
        # The visible stone step is separate from the terrain under the door.
        town=json.loads(h.read("resource/native_environment/index.json"))["M141"]
        door,=[item for item in town["doors"] if item["x"]==46. and item["z"]>14.]
        self.assertEqual(door["stoop"],"town_door_stoop_half")
        step=h.Mesh(h.read("resource/native_environment/town_door_stoop_half.mdl"))
        tris=step.points[np.concatenate(step.faces).astype(int).reshape(-1,3)]
        a,b,c=(tris+[door["x"],door["grade"],door["z"]]).transpose(1,0,2)
        u,v=b-a,c-a
        det=u[:,0]*v[:,2]-u[:,2]*v[:,0]
        for dx in [-.073,0.,.073]:
            for dz in [-.073,0.,.073]:
                self.assertLess(abs(heights(46.54+dx,14.455+dz).max()-2.24815),.0001)
        lift=[-.0031,-.01235,-.0029,-.0025,-.0027,-.0026,-.0079,-.00255]
        for i in range(8):
            b=h.mesh(h.game_person(ROLES[i])[0]["path"])[0]
            weights=b.weights()
            legs=weights[:,[n.startswith(("thigh","shin","pelvis","foot")) for n in b.bones]].sum(axis=1)>.55
            for f in (0,26,56,83,125):
                state=h.frame("native_environment/suitengu_kneel",f+(0 if i==1 else 252 if i==6 else 126))
                vtx=h.skin(b.points[legs],weights[legs],b.bones,state)*SIZE[i]
                u=min(1.,max(0.,(f-26)/45))
                y=-.0029+(lift[i]+.0029)*(3-2*u)*u*u if i in (1,6) else lift[i]
                self.assertLess(abs(vtx[:,1].min()+y),.0012,(i,f))
                self.assertLess(vtx[:,0].max()+13.824,14.337)


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    lead,party,answers=CASES[k]
    tag=f"archery_{label}_{k}"
    flags="G200,G210,G216,G229,G060=12"
    if party==FULL:flags+=",G011,G012"
    steps=["wait 4091",TRACE,f"warp M141 93.85 {23.9 if party==FULL else 26.94}","wait 8719"]
    if party==FULL:steps+=["hold up 473","wait 916"]
    steps+=["face 93 29","wait 801","pos",TRACE,"shot "+tag+"_before"]
    for _ in answers:
        steps+=["hold z 158","wait 1931","untilmap M141 30240","wait 841",TRACE]
    steps+=["shot "+tag+"_end","wait 530"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=lead,party=party,
        vars_=flags,lv="41",hidden=True,laptop=True,quiet=True,fast=k!="heard",
        choice=",".join(answers),extra=[tag,"clock 14","clockspeed 0","encinc 0"]+(["hear"] if k=="heard" else []),secs=102)
    assert not late


def verify(label,k):
    tag=f"archery_{label}_{k}"
    folder=OUT/tag
    lead,party,answers=CASES[k]
    team=[lead]+(party.split(",") if party else [])
    hero="P100" if "P100" in team else lead
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|compile error|cast unavailable",log)
    rows=[s.split()[1:] for s in log.splitlines() if s.startswith("[ARROW-END]")]
    shots=[s.split()[1:] for s in log.splitlines() if s.startswith("[ARROW]")]
    assert all(row[-1]=="C"+",".join(team) for row in rows+shots),(rows,shots)
    assert len(rows)==2+len(answers) and rows[1][1]=="D19",rows
    mp=re.findall(r"^\[ARROW-MP\] (P\d+) (\d+)/(\d+)$",log,re.M)
    assert len(mp)==len(team)*len(rows)
    for j,row in enumerate(rows):
        assert row[0]==("M141" if j else "M903") and row[2:4]==["V1","H0"],row
        assert row[4]=="T"+str(int(k in ("leave","cut") or k=="water" and j<2)),row
        points=mp[j*len(team):(j+1)*len(team)]
        assert [p for p,_,_ in points]==team
        restore=answers=="1" and j>=2
        assert all(int(cur)==(int(cap) if restore else 0) for _,cur,cap in points),points
        if restore:assert any(int(cap)>0 for _,_,cap in points)
    extra=WATER if answers=="00" else [] if answers=="2" else SIT[:2] if k=="cut" else SIT
    assert [s[0] for s in shots]==EAVES+extra,shots
    for name,ms,owned,arrows,basin,who,_ in shots:
        assert (owned,arrows)==("O1","A9"),name
        assert basin==("B11" if name=="cloud1398" else "B10"),name
        assert who==(hero if name in SIT else "none"),name
        assert (folder/f"{tag}_{name}.png").stat().st_size>4096
    # A deliberate interruption checks the forced release immediately,
    # then checks again when the still-waiting end cue returns.
    released=[s for s in log.splitlines() if s.startswith("[ARROW-FREE]")]
    assert len(released)==len(answers)*(1+int(answers!="2"))+int(k=="cut"),released
    assert all(s.startswith("[ARROW-FREE] H0 V1 R") for s in released),released
    intro,menu=scene.body(scene.original(room(),"M141"))
    expected=[intro["text"]]
    if answers=="1":
        expected+=[menu["cmdblocks"][1][1]["text"] if hero=="P100" else scene.GUEST]
        samples=[float(s.split()[3]) for s in log.splitlines() if s.startswith("[KNEEL]")]
        assert len(samples)==len(extra) and samples[0]-samples[-1]>.105,samples
    if k=="water":
        cloud,clear=menu["cmdblocks"][0][1]["cmdblocks"]
        expected+=[cloud[0]["text"],intro["text"],clear[0]["text"]]
        assert re.findall("cleanse: (\\d+) Taint lifted",log)==["1","0"]
        def colour(key):
            with Image.open(folder/f"{tag}_{key}.png") as img:
                return np.array(img.resize((960,540)).convert("RGB"))[206:253,451:507].mean((0,1))
        a,b,c,d=map(colour,WATER)
        assert b[0]-a[0]>60 and b[0]>b[2],(a,b)
        assert np.max(abs(a-c))<25 and np.max(abs(a-d))<25,(a,b,c,d)
    else:assert "cleanse:" not in log
    spoken=re.findall(r"^\[RT\] MSG : (.*)$",log,re.M)
    # In a normal-speed listening run both RPGEventRunner.showMessage
    # and RPGMain.showUI print MSG. Check the single playback separately.
    traces=[line for line in expected for _ in range(2 if k=="heard" else 1)]
    assert spoken==traces,(spoken,traces)
    if k=="heard":
        clips=[key("",line) for line in expected]
        for cue in ("SAY","END","CUT"):
            actual=[m for m in re.findall(r"HEAR "+cue+r" (-?\d+)",log) if m in clips]
            assert actual==([] if cue=="CUT" else clips),(cue,actual)
    print(tag,len(shots),rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
