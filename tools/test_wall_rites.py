"""Blueprint trade, shrine visit and interruption checks at the Kaiu Wall."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
from PIL import Image

import human_fit as h
from island_return_assets import WIDTH,parcel,wrist
from pack_voices import key
import wall_rites as scene
import wall_rites_assets as art

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FULL="P101,P102,P103,P104,P105,P107,P100"
CASES={
    "trade":("P100","","0"),"keep":("P104","","1"),"stop":("P102","P103","0"),
    "none":("P103","",""),"forge":("P106",FULL,"0"),
    "crab":("P100","P104","1"),"rear":("P106",FULL,"1"),"guest":("P104","","1"),
    "water":("P101","P103","00"),"leave":("P103","P101","2"),"cut":("P104","","1")}
SMITH={"trade","keep","stop","none","forge"}
PLAN=("plan517","plan1238","plan1654","plan2877")
WORK=("work488","work829","work1592","work1687","work1815","work3104","work4055",
      "work5422","work5688","work6696","work7210")


class WallTests(unittest.TestCase):
    def test_source(self):
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M101"]
        baseline=scene.original(room,"M101")
        for live in (True,False):
            sample=deepcopy(baseline)
            if not live:
                sample["event"]["#12#"]["pos"]=[49,3,43,2]
                menu=scene.bodies(sample)[1][1]
                menu["text0"]="Pray. (Cleanse Taint)"
                menu["cmdblocks"][0][1]["cmdblocks"][0][0]["text"]="The offering water clouds over, then clears. The Taint is gone."
            scene.stage({"M101":sample})
            scene.stage({"M101":sample})
            self.assertEqual(sample,room)
        trade,shrine=scene.bodies(room)
        payment,before=scene.bodies(baseline)
        self.assertEqual(trade,[scene.cue("plan"),scene.cue("work"),*payment[:2],scene.cue("end"),*payment[2:]])
        self.assertEqual(shrine[:3],[scene.cue("bowl"),before[0],scene.cue("end")])
        pray,meditate,leave=shrine[-1]["cmdblocks"]
        old_pray,old_meditate,_=before[-1]["cmdblocks"]
        self.assertFalse(leave)
        self.assertEqual(pray[0],old_pray[0])
        self.assertEqual(meditate[0],old_meditate[0])
        self.assertEqual(meditate[1],scene.CHECK)
        self.assertEqual(meditate[2]["cmdblocks"][0][1],old_meditate[1])
        self.assertEqual(meditate[2]["cmdblocks"][1][1]["text"],scene.GUEST)
        self.assertEqual(json.dumps(room).count("wallRites("),13)
        voice=h.PROJECT/"resource/voice_en"
        index=json.loads((voice/"index.json").read_bytes())["lines"]
        smith=baseline["event"]["#12#"]["page"]
        clips=[p["cmdblock"][0] for p in smith]+[payment[1],before[0],old_meditate[1]]
        clips.extend(b[0] for b in old_pray[1]["cmdblocks"])
        for line in clips:
            part,start,size=index[key(line["name"],line["text"])]
            with (voice/f"voice{part:02d}.pak").open("rb") as f:
                f.seek(start)
                self.assertEqual(f.read(4),b"OggS")
                self.assertGreaterEqual(f.seek(0,2),start+size)

    def test_grips(self):
        body=h.mesh(h.game_person(art.ROLE)[0]["path"])[0]
        weights=body.weights()
        for i,k in enumerate("NF"):
            mask=weights[:,[n=="hand"+k or n.startswith(art.FINGERS) and n[-2]==k for n in body.bones]].sum(axis=1)>.55
            for f in range(167):
                w=h.frame(art.BANK,f)
                p=w["hand"+k][3,:3]*art.SCALE+art.OFFSET*art.Y
                self.assertLess(np.linalg.norm(p-art.targets(f)[i][0]),.00067,(f,k))
                if f<43:continue
                v=h.skin(body.points[mask],weights[mask],body.bones,w)*art.SCALE+art.Y*art.OFFSET
                if f<120:
                    dx,y,_=parcel(f)
                    gap=np.maximum.reduce([abs(v[:,0]-(.413-dx))-.146,abs(v[:,2])-.076,y-.01-v[:,1]]).min()
                else:
                    grip,angle,_=art.swing(f-120)
                    rel=(v-[.333,.881,.235])[:,:2] if i else ((v-grip)@art.matrix(art.Z,-angle))[:,[1,2]]
                    gap=np.linalg.norm(rel,axis=1).min()-art.RAD
                self.assertTrue(-.00025<gap<.0013,(k,f,gap))

    def test_stone(self):
        env=h.table("native_environment/index.json")["M101"]
        step,=[d for d in env["doors"] if d["x"]==43.5]
        obj=h.mesh("native_environment/"+step["stoop"])[0].points
        lip=obj[obj[:,1]>.49]+[step["x"],step["grade"],step["z"]]
        base=h.mesh("native_environment/rites_jade")[0].points/32.+[44.,1.99867,7.209]
        self.assertTrue(np.all((base[:,[0,2]]>lip[:,[0,2]].min(0))&(base[:,[0,2]]<lip[:,[0,2]].max(0))))
        self.assertTrue(0.<base[:,1].min()-lip[:,1].max()<.001)

    def test_transfer_support(self):
        # The same palm-sized backing supports the light drawing and
        # the much longer cypress rest. Check the loaded part of both
        # transfers against the skinned hands of each possible leader.
        import island_return_assets as a
        from test_island_return import supporting_heights
        np.testing.assert_allclose(supporting_heights("M101",[9.45,1.51904,6.936]),1.51904,atol=.00001)
        for name in ("plan","rest"):
            v=h.mesh("native_environment/rites_"+name)[0].points/32.
            base=v[abs(v[:,1]+.01)<.00014]
            self.assertTrue(np.all(base[:,[0,2]].min(0)<[-.146,-.076]))
            self.assertTrue(np.all(base[:,[0,2]].max(0)>[.146,.076]))
        for i,role in enumerate(a.ROLES[:8]):
            b=h.mesh(h.game_person(role)[0]["path"])[0]
            weights=b.weights()
            for k in "NF":
                sel=weights[:,[n=="hand"+k or n.startswith(art.FINGERS) and n[-2]==k for n in b.bones]].sum(axis=1)>.55
                for f in (0,16,25,33,43,44,50,54):
                    pose=h.frame(a.BANK,120*i+f)
                    v=h.skin(b.points[sel],weights[sel],b.bones,pose,WIDTH[i])*a.SCALE[i]+a.Y*a.LIFT[i]
                    x,y,_=parcel(f)
                    gap=np.maximum.reduce([abs(v[:,0]-(.413+x))-.146,abs(v[:,2])-.076,y-.01-v[:,1]]).min()
                    self.assertTrue(-.0001<gap<.0008,(i,f,k,gap))

    def test_iron(self):
        def points(k):return h.mesh("native_environment/rites_"+k)[0].points/32.
        iron=points("billet")
        top=iron[abs(iron[:,0]-.513)<.039]
        hammer=points("hammer")
        self.assertLess(abs(hammer[:,1].min()+art.IMPACT-top[:,1].max()),.00022)
        b=points("rest")
        club=h.mesh("native_weapons/W120")[0].points*.01125@art.matrix(art.X,np.pi/2)+[0.,.074,-.435]
        for z in (-.495,.31):
            base=b[(abs(abs(b[:,0])-.066)<.0005)&(abs(b[:,2]-z)<.033)]
            hold=club[abs(club[:,2]-z)<.032]
            self.assertTrue(-.0002<hold[:,1].min()-base[:,1].max()<.0005)


def launch(label,k):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    leader,party,answers=CASES[k]
    tag=f"rites_{label}_{k}"
    x,z=(19,14) if k in SMITH else (89,14)
    extra=[tag,"clock 12","clockspeed 0","encinc 0"]
    if k in SMITH and k!="none":extra.append("item I124x1")
    # Approach from west of the map board after the supply cart leaves.
    start=x-1.12 if k=="rear" else x
    steps=["wait 4130",TRACE,f"warp M101 {start} {z-(5.25 if party==FULL else 2.42)}","wait 8927"]
    if party==FULL:steps+=["hold up 477","wait 998"]
    steps+=[f"face {x} {z}","wait 766",TRACE,"shot "+tag+"_before"]
    for j in range(2 if k in ("trade","water") else 1):
        steps+=["hold z 164","wait 1840","untilmap M101 31000","wait 951",TRACE]
    steps+=["shot "+tag+"_end","wait 472"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=leader,party=party,
        vars_="G100,G216,G060=12"+(",G011,G012" if party==FULL else ""),lv="41",hidden=True,laptop=True,quiet=True,fast=True,
        choice=",".join(answers) or "0",extra=extra,secs=105)
    assert not late


def verify_grips(t,shots,lead):
    # Native joint() is before the separate field skin width pass.
    for name,ms,*_ in shots:
        if not name.startswith(("plan","work")):continue
        ms=float(ms)
        people=re.findall(fr"^\[RITES-JOINT\] {name} (\w+) (\w+) (.+)$",t,re.M)
        props={a:np.fromstring(b,sep=" ") for a,b in re.findall(fr"^\[RITES-PROP\] {name} (\w+) (.+)$",t,re.M)}
        grade=1.51904
        if name.startswith("work") and ms<3600:
            f=int((ms%900.)*46./900.+.5)
            pt,angle,_=art.swing(f)
            grip=props["hammer"]
            np.testing.assert_allclose(grip[:3],pt+[9.164,grade,6.85],atol=.00009)
            np.testing.assert_allclose(grip[3:],art.X@art.matrix(art.Z,angle)/32.,atol=.00003)
            assert len(people)==1 and people[0][1]==art.ROLE
            for got,wanted in zip(np.fromstring(people[0][2],sep=" ").reshape(2,3),art.targets(120+f)):
                np.testing.assert_allclose(got,wanted[0]+[9.164,grade,6.85],atol=.0016,err_msg=name)
            continue
        assert len(people)==2
        if name.startswith("plan"):
            f=119.*np.clip((ms-78.)/3127.,0.,1.)
            item=props["plan"]
        else:
            f=119.*(1.-np.clip((ms-3796.)/3294.,0.,1.))
            item=props["rest"]
            np.testing.assert_allclose(props["club"][:3],item[:3]+[0.,.074,-.435],atol=.00007)
            np.testing.assert_allclose(props["club"][3:],[0.,0.,.01125],atol=.00002)
        np.testing.assert_allclose(item[:3],parcel(f)+[9.45,grade,6.936],atol=.00008)
        for role,model,raw in people:
            i=int(lead[1:])-100
            for j,(sign,pos) in enumerate(zip((-1,1),np.fromstring(raw,sep=" ").reshape(2,3))):
                if role=="hero":
                    local=(pos-[9.037,grade,6.936])*[WIDTH[i],1.,WIDTH[i]]
                    expected=wrist(i,f,sign)[0]
                else:
                    assert model==art.ROLE
                    local=(pos-[9.863,grade,6.936])*[-1,1,-1]
                    expected=art.targets(f)[j][0]
                np.testing.assert_allclose(local,expected,atol=.00132,err_msg=name)


def verify(label,k):
    tag=f"rites_{label}_{k}"
    folder=OUT/tag
    t=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in t and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|field unavailable|cast unavailable",t)
    rows=[s.split()[1:] for s in t.splitlines() if s.startswith("[RITES-END]")]
    shots=[s.split()[1:] for s in t.splitlines() if s.startswith("[RITES]")]
    lead,others,answers=CASES[k]
    team=[lead]+(others.split(",") if others else [])
    assert all(row[-1]=="C"+",".join(team) for row in rows+shots),(rows,shots)
    assert len(rows)==3+int(k in ("trade","water")),rows
    assert rows[1][1]==("D12" if k in SMITH else "D28"),rows
    mp=re.findall(r"^\[RITES-MP\] (P\d+) (\d+)/(\d+)$",t,re.M)
    assert len(mp)==len(team)*len(rows)
    accept=k in ("trade","forge","stop")
    blueprint=k in SMITH and k!="none"
    for j,row in enumerate(rows):
        assert row[2:4]==["V1","H0"],row
        assert row[4]=="I"+str(int(blueprint and not (accept and j>=2))),row
        assert int(row[5][1:])==int(rows[0][5][1:])+int(accept and j>=2),row
        assert row[6]=="T"+str(int(k=="leave" or (k=="water" and j<2))),row
        if j:
            assert row[0]=="M101" and row[8]=="G1"
            if k in SMITH:assert row[7]=="E1",row
        points=mp[j*len(team):(j+1)*len(team)]
        assert [p for p,_,_ in points]==team
        restore=answers=="1" and k not in SMITH and j>=2
        assert all(int(cur)==(int(cap) if restore else 0) for _,cur,cap in points),points
        if restore:assert any(int(cap)>0 for _,_,cap in points)
    if k in SMITH:
        wanted=list(PLAN+WORK) if accept else []
        if k=="stop":wanted=wanted[:9]
        assert t.count("MSG Kaiu smith: Bring me a Kaiu blueprint")==int(k in ("trade","none"))
        assert t.count("MSG Kaiu smith: That's my great-uncle's hand")==int(blueprint)
        assert t.count("MSG : An hour of hammering.")==int(accept)
        assert t.count("MSG : Got a Kaiu Tetsubo.")==int(accept)
        if k=="keep":assert "CHOICE 1: Keep it." in t
        if accept:
            assert t.index("[RITES] plan2877")<t.index("MSG : An hour of hammering.")<t.index("[RITES] work488")
        verify_grips(t,shots,lead)
    else:
        wanted=["bowl986"]
        assert t.count("MSG : The Wall shrine")==1+int(k=="water")
        if answers=="1":
            key="crab" if "P100" in team else "guest"
            assert t.count("MSG : Natsuko kneels")==int(key=="crab")
            assert t.count("MSG : "+scene.GUEST)==int(key=="guest")
            wanted+=[key+str(ms) for ms in ([394,1627] if k=="cut" else [394,1627,2674,3312])]
        if k=="water":
            wanted+=["cloud312","cloud1421","cloud2901","clear738"]
            assert t.count("cleanse: 1 Taint lifted")==t.count("cleanse: 0 Taint lifted")==1
            assert t.count("offering water clouds over")==t.count("nothing in you for it to take")==1
        if k=="leave":assert "cleanse:" not in t and "MP restored." not in t
    assert [s[0] for s in shots]==wanted,shots
    for key,ms,own,bowl,bits,who,item,weapon,taint,_ in shots:
        assert own=="O1",key
        assert (folder/f"{tag}_{key}.png").stat().st_size>4096
        if k in SMITH:
            plan=key.startswith("plan")
            striking=not plan and float(ms)<3600.
            assert bits==("A100" if plan else "A010" if striking else "A001"),key
            assert (item,weapon)==("I1" if plan else "I0",rows[0][5]),key
            assert who==("none" if striking else lead),key
        else:
            assert bowl==("B11" if key=="cloud1421" else "B10"),key
            assert who==("P100" if key.startswith("crab") else lead if key.startswith("guest") else "none"),key
    if k=="water":
        def colour(key):
            with Image.open(folder/f"{tag}_{key}.png") as img:
                return np.array(img.resize((960,540)).convert("RGB"))[206:253,451:507].mean((0,1))
        a,b,c,d=map(colour,wanted[1:])
        assert b[0]-a[0]>65 and b[0]>b[2],(a,b)
        assert np.max(abs(a-c))<25 and np.max(abs(a-d))<25,(a,b,c,d)
    print(tag,len(shots),rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
