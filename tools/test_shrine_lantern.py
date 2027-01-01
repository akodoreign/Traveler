"""M147 #8. Keep the two memorials distinct and test both party readings."""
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
import shrine_lantern as scene
import shrine_lantern_assets as art

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FULL="P101,P102,P103,P104,P105,P107,P100"
CASES={
    "named":("P100","","2"),"guest":("P104","","2"),"rear":("P106",FULL,"2"),
    "prior":("P106","","2"),"cut":("P101","","2"),"sit":("P106",FULL,"1"),
    "med":("P104","","1"),"water":("P101","P103","00"),"leave":("P100","","3")}
STEPS=["steps1408"]
LIGHT="light546 light1301 light1789 light2341 light3073 light3883 light4842 tribute1184 tribute2285".split()
SEAT="sit556 sit1822 sit3312".split()
WATER="cloud312 cloud1421 cloud2901 clear738".split()
GRADE=6.19678


def spoken(cmds):
    for c in cmds:
        if c["cmd"]=="cmd_showmsg":yield c
        for row in c.get("cmdblocks",[]):yield from spoken(row)


class LanternTests(unittest.TestCase):
    def test_rebuild(self):
        live=json.loads((h.PROJECT/"data/map.json").read_bytes())["M147"]
        plain=scene.original(live,"M147")
        intro,menu=scene.body(plain)
        for raw in (True,False):
            room=deepcopy(plain)
            if raw:
                _,a=scene.body(room)
                a["text0"]="Pray. (Cleanse Taint)"
                a["cmdblocks"][0][1]["cmdblocks"][0][0]["text"]="The offering water clouds over, then clears. The Taint is gone."
                del a["cmdblocks"][2][1]["emo"]
            scene.stage({"M147":room})
            scene.stage({"M147":room})
            self.assertEqual(scene.original(room,"M147"),plain)
            self.assertEqual(room,live)
        cues=scene.body(live)
        self.assertEqual(cues[:3],[scene.cue("steps"),intro,scene.cue("end")])
        self.assertEqual(json.dumps(cues).count("::Rokugan.shrineLantern("),11)
        pray,sit,light,leave=cues[-1]["cmdblocks"]
        stock,rest,tribute,_=menu["cmdblocks"]
        self.assertEqual((pray[0],pray[1]["reqs"]),(stock[0],stock[1]["reqs"]))
        for i,k in enumerate(("cloud","clear")):
            self.assertEqual(pray[1]["cmdblocks"][i],[scene.cue(k),*stock[1]["cmdblocks"][i],scene.cue("end")])
        self.assertEqual(sit,[rest[0],scene.cue("sit"),*scene.line(rest[1],scene.SIT),scene.cue("end")])
        self.assertEqual(light,[scene.cue("light"),*scene.line(tribute[0],scene.LIGHT),
                         scene.cue("tribute"),*scene.line(tribute[1],scene.DANCE),scene.cue("end")])
        self.assertEqual(leave,[])
        self.assertEqual([c["text"] for c in spoken(cues) if c["text"].startswith("You ")],
                         [scene.SIT,scene.LIGHT,tribute[1]["text"],scene.DANCE])
        vo=h.PROJECT/"resource/voice_en"
        index=json.loads((vo/"index.json").read_bytes())["lines"]
        clips=list(spoken(scene.body(plain)))
        self.assertEqual(len(clips),6)
        for c in clips:
            part,start,size=index[key(c["name"],c["text"])]
            with (vo/f"voice{part:02d}.pak").open("rb") as f:
                f.seek(start)
                self.assertEqual(f.read(4),b"OggS")
                self.assertGreaterEqual(f.seek(0,2),start+size)

    def test_lantern(self):
        paper=h.mesh("native_environment/shrine_paper")[0].points/32.
        taper=h.mesh("native_environment/shrine_taper")[0].points/32.
        self.assertAlmostEqual(paper[:,1].min(),0.,places=5)
        self.assertAlmostEqual(taper[:,2].max(),.173,delta=.00012)
        for i in range(8):
            lamp,stick=art.path(i,45)
            np.testing.assert_allclose(stick+.173*art.Z,lamp+.245*art.Y,atol=.0001)
            for f in (112,125,155,180,220):
                lamp,_=art.path(i,f)
                np.testing.assert_allclose(lamp,[.452+(.078 if i==6 else 0.),0.,.128],atol=1e-9)
        surface=h.mesh("native_environment/m147_womens_shrine_joinery")[0]
        a,b,c=surface.points[np.concatenate(surface.faces).astype(int).reshape(-1,3)].transpose(1,0,2)
        u,v=b-a,c-a
        det=u[:,0]*v[:,2]-v[:,0]*u[:,2]
        valid=np.abs(det)>.000001
        det[~valid]=1
        for x,z in ((33.52,14.25),(33.10,14.23),(32.648,14.231),(32.012,14.313)):
            for h1,h2 in ((0,0),(.09,.09),(.09,-.09),(-.09,.09),(-.09,-.09)):
                dx,dz=x+h1-a[:,0],z+h2-a[:,2]
                s,t=(dx*v[:,2]-dz*v[:,0])/det,(dz*u[:,0]-dx*u[:,2])/det
                y=a[:,1]+s*u[:,1]+t*v[:,1]
                ok=valid&(s>=-.0001)&(t>=-.0001)&(s+t<=1.0001)&(y<6.89)
                self.assertAlmostEqual(float(max(y[ok])),GRADE,places=4)

    def test_grips(self):
        for i in range(8):
            b=h.mesh(h.game_person(art.ROLES[i])[0]["path"])[0]
            weights=b.weights()
            flags=[[n=="hand"+s or n.startswith(art.FINGERS) and n[-2]==s for n in b.bones] for s in "NF"]
            flags.append([n.startswith(("thigh","shin","pelvis","foot")) for n in b.bones])
            groups=[weights[:,test].sum(axis=1)>.55 for test in flags]
            for f in sorted(set(range(0,art.FRAMES,7))|{43,45,48,112,114,131,155,185,220}):
                w=h.frame(art.BANK,i*art.FRAMES+f)
                lamp,stick=art.path(i,f)
                def posed(mask):
                    return h.skin(b.points[mask],weights[mask],b.bones,w)*art.SIZE[i]+art.Y*art.LIFT[i]
                for j,s in enumerate("NF"):
                    p=w["hand"+s][3,:3]*art.SIZE[i]+art.Y*art.LIFT[i]
                    self.assertLess(np.linalg.norm(p-art.goals(i,f)[j][0]),.00089,(i,f,s))
                    if j and f>112:continue
                    v=posed(groups[j])
                    origin=lamp+art.HANDLE*art.Y if j else stick
                    gap=np.linalg.norm((v-origin)[:,[1,2] if j else [0,1]],axis=1).min()-art.RADIUS
                    self.assertTrue(-.00036<gap<.00091,(i,f,s,gap))
                if f in (0,45,91,112,185):
                    v=posed(groups[2])-lamp
                    gap=np.maximum.reduce([np.linalg.norm(v[:,[0,2]],axis=1)-.081,v[:,1]-.226,-v[:,1]])
                    self.assertGreater(float(gap.min()),.005,(i,f))
                    self.assertLess(abs(float(v[:,1].min()+lamp[1])),.00042,(i,f))


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    lead,party,answers=CASES[k]
    tag=f"lantern_{label}_{k}"
    flags="G216,G210,G229,G060=12"
    if k in ("prior","rear","cut"):flags+=",G1663,G1664"
    if party==FULL:flags+=",G011,G012"
    steps=["wait 4032",TRACE,f"warp M147 63 {21.8 if party==FULL else 24.62}","wait 7646"]
    if party==FULL:steps+=["hold up 487","wait 953"]
    steps+=["face 63 27","wait 788",TRACE,"shot "+tag+"_before"]
    for j in answers:
        steps+=["hold z 168","wait 1934","untilmap M147 30100","wait 777",TRACE]
    steps+=["shot "+tag+"_end","wait 645"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=lead,party=party,
        vars_=flags,lv="41",hidden=True,laptop=True,quiet=True,fast=True,
        choice=",".join(answers),extra=[tag,"clock 14","clockspeed 0","encinc 0"],secs=96)
    assert not late


def grips(t,shots,i):
    marks={k:np.fromstring(v,sep=" ").reshape(5,3)
           for k,v in re.findall(r"^\[LAMP-GRIP\] (\w+) (.+)$",t,re.M)}
    assert len(marks)==sum(s[0] in LIGHT for s in shots),marks.keys()
    root=np.array([33.972+(.078 if i==6 else 0.),GRADE,14.378])
    for k,ms,own,water,memorial,props,hero,party in shots:
        if k not in LIGHT:continue
        f=(155.+65.*np.clip((float(ms)-47.)/2224.,0.,1.) if k.startswith("tribute")
           else 155.*np.clip((float(ms)-181.)/4881.,0.,1.))
        f=int(f+.5)
        assert props=="L1"+str(int(f>=46))+"1"+str(int(f<62)),(k,props)
        lamp,wand,tip,n,b=marks[k]
        targets=art.path(i,f)
        for got,wanted in zip((lamp,wand),targets):
            np.testing.assert_allclose((got-root)*[-1.,1.,-1.],wanted,atol=.00013,err_msg=k)
        for got,wanted in zip((n,b),art.goals(i,f)):
            offset=(got-root)*[-art.WIDTH[i],1.,-art.WIDTH[i]]
            np.testing.assert_allclose(offset,wanted[0],atol=.00135,err_msg=k)
        np.testing.assert_allclose(tip-wand,[0.,0.,-.173],atol=.0001)
        if 43<=f<=54:np.testing.assert_allclose(tip,lamp+[0.,.245,0.],atol=.0002)


def verify(label,k):
    tag=f"lantern_{label}_{k}"
    folder=OUT/tag
    t=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in t and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|field unavailable|cast unavailable",t)
    rows=[s.split()[1:] for s in t.splitlines() if s.startswith("[LAMP-END]")]
    shots=[s.split()[1:] for s in t.splitlines() if s.startswith("[LAMP]")]
    lead,others,answers=CASES[k]
    prior=k in ("prior","rear","cut")
    team=[lead]+(others.split(",") if others else [])
    who="P100" if "P100" in team else lead
    assert all(row[-1]=="C"+",".join(team) for row in rows+shots),(rows,shots)
    assert len(rows)==2+len(answers) and rows[1][1]=="D8",rows
    mp=re.findall(r"^\[LAMP-MP\] (P\d+) (\d+)/(\d+)$",t,re.M)
    assert len(mp)==len(team)*len(rows)
    for j,row in enumerate(rows):
        assert row[2:4]==["V1","H0"],row
        assert row[4]=="T"+str(int(k=="leave" or k=="water" and j<2)),row
        if j:
            assert row[0]=="M147" and row[5]==("G111" if prior else "G100"),row
            assert row[6]==rows[1][6],row
        points=mp[j*len(team):(j+1)*len(team)]
        assert [p for p,_,_ in points]==team
        restore=answers=="1" and j>=2
        assert all(int(cur)==(int(cap) if restore else 0) for _,cur,cap in points),points
        if restore:assert any(int(cap)>0 for _,_,cap in points)
    assert t.count("MSG : The women's shrine. Someone has swept")==len(answers)
    expected=STEPS
    if answers=="2":expected=STEPS+(LIGHT[:3] if k=="cut" else LIGHT)
    if answers=="1":expected=STEPS+SEAT
    if answers=="00":expected=STEPS+WATER
    assert [s[0] for s in shots]==expected,shots
    tread=[s.split()[1:] for s in t.splitlines() if s.startswith("[TREAD]")]
    free=[s for s in tread if s[0]=="free"]
    release=[s for s in tread if s[0] in ("cut","released")]
    assert any(s[0]=="released" for s in release),tread
    assert sum(s[0]=="cut" for s in release)==int(k=="cut")
    acting=[s for s in tread if s[0] not in ("free","cut","released")]
    assert len(free)==len(rows)-1 and [s[0] for s in acting]==expected,tread
    for v in free+release+acting:
        z=16.73 if v not in acting else 17.27
        np.testing.assert_allclose(np.array(v[1:4],float),[32.83,6.045,z],atol=.00009)
        assert v[-1]==("D11" if prior and v not in acting else "D00"),v
    for name,ms,own,water,memorial,props,hero,_ in shots:
        assert own=="O1",name
        assert water==("W11" if name=="cloud1421" else "W10"),name
        assert memorial==("K111" if prior else "K000"),name
        assert hero==(who if name in SEAT+LIGHT else "none"),name
        if name not in LIGHT:assert props=="L0000",name
        assert (folder/f"{tag}_{name}.png").stat().st_size>4096
    grips(t,shots,int(who[1:])-100)
    for answer,line,second in (("1","MSG : Natsuko sits",scene.SIT),("2","MSG : Natsuko lights",scene.LIGHT),
                              ("2","You danced. Nobody else in that castle had the nerve.",scene.DANCE)):
        assert t.count(line)==int(answer==answers and who=="P100"),line
        assert t.count("MSG : "+second)==int(answer==answers and who!="P100"),second
    if k=="water":
        assert t.count("cleanse: 1 Taint lifted")==t.count("cleanse: 0 Taint lifted")==1
        assert t.count("offering water clouds over")==t.count("nothing in you for it to take")==1
        def colour(key):
            with Image.open(folder/f"{tag}_{key}.png") as img:
                return np.array(img.resize((960,540)).convert("RGB"))[206:253,451:507].mean((0,1))
        a,b,c,d=map(colour,WATER)
        assert b[0]-a[0]>65 and b[0]>b[2],(a,b)
        assert np.max(abs(a-c))<25 and np.max(abs(a-d))<25,(a,b,c,d)
    else:assert "cleanse:" not in t
    print(tag,len(shots),rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
