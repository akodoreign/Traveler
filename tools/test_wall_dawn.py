"""Both forms of Sachiko, the uninterrupted shrine trip and the return save."""
import json
import re
import sys
import unittest
from copy import deepcopy
from pathlib import Path

import numpy as np
import human_fit as h
import wall_dawn as scene
import wall_dawn_assets as a

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
EIGHT="P106,P101,P107,P102,P103,P104,P105,P100"
CASES={"return":"P100","named":"P100","friend":"P100,P120",
       "rear":"P101,P102,P103,P100,P120","again":"P100","resume":"P100,P120",
       "leave":"P100","cancel":"P100,P120","legacy":"P100","eight":EIGHT,"cut":"P100,P120"}


class DawnChecks(unittest.TestCase):
    def test_source(self):
        from pack_voices import key
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M101"]
        plain=scene.original(room,"M101")
        world={"M101":deepcopy(plain)}
        for _ in range(2):
            scene.stage(world)
            self.assertEqual(world["M101"],room)
        self.assertEqual(json.dumps(room).count("::Rokugan.wallDawn("),29)
        for target_id in ("#10#","#505#"):
            def decline(source):
                return source["event"][target_id]["page"][1]["cmdblock"][0]["cmdblocks"][1]
            self.assertEqual(decline(room),[scene.CONSUME])
            self.assertEqual(decline(plain),[])
        voice=h.PROJECT/"resource/voice_en"
        index=json.loads((voice/"index.json").read_bytes())["lines"]
        for (seq,source),(_,target) in zip(scene.source(plain),scene.source(room),strict=True):
            self.assertEqual([c for c in target if "wallDawn(" not in str(c)],source)
            for j,(i,k) in enumerate(seq):
                self.assertEqual(target[i+j],scene.cue(k))
                if k=="end":continue
                line=source[i]
                part,start,size=index[key(line["name"],line["text"])]
                with (voice/f"voice{part:02d}.pak").open("rb") as f:
                    f.seek(start)
                    self.assertEqual(f.read(4),b"OggS")
                    self.assertGreaterEqual(f.seek(0,2),start+size)
        self.assertEqual(target[0],scene.setv("G1665"))
        self.assertEqual(target[-2],scene.setv("G240"))
        self.assertEqual(target[-1]["key"],"menu_save")
        gifts=[(c["itemid"],c["num"]) for c in target if c["cmd"]=="cmd_itemop"]
        self.assertEqual(gifts,[("I130",5)])

    def test_handoff(self):
        # The staff is the existing EP302 weapon. Measure its grip and feet,
        # plus the three palms under the actual pouch throughout the transfer.
        for i,count,base in [(0,264,0),(1,120,264),(2,73,384)]:
            role=a.ROLES[i]
            rig=h.game_person(role)
            body=h.mesh(rig[0]["path"])[0]
            coat=h.mesh(rig[1]["path"])[0]
            sole=coat.points[:,1]<12.
            weights=body.weights()
            shoes=coat.weights()[sole]
            for t in range(count):
                w=h.frame(a.BANK,base+t)
                y=h.skin(coat.points[sole],shoes,coat.bones,w,a.WIDTH[i])[:,1].min()*a.SCALE[i,1]+a.LIFT[i]
                self.assertTrue(-.0004<y<(.025 if i==0 and t<a.RUN else .002),(i,t,y))
                if i==2:continue
                if i==0:
                    axis=np.linalg.inv(h.bind()["weapon"])@w["weapon"]
                    grip=(w["handN"][3,:3]-axis[3,:3])@axis[:3,:3].T
                    ref=h.frame(a.POLE,0)
                    std=np.linalg.inv(h.bind()["weapon"])@ref["weapon"]
                    home=(ref["handN"][3,:3]-std[3,:3])@std[:3,:3].T
                    self.assertLess(np.linalg.norm((grip-home)[[0,2]])*.0117,.0012,(i,t,grip))
                f=t if i else t-144
                if (f<43 if i else f>54):continue
                x,y,_=a.parcel(f)
                for k in ("NF" if i else "F"):
                    mask=weights[:,[n=="hand"+k or n.startswith(a.FINGERS) and n[-2]==k
                                     for n in body.bones]].sum(axis=1)>.55
                    pts=h.skin(body.points[mask],weights[mask],body.bones,w,a.WIDTH[i])*a.SCALE[i]+a.LIFT[i]*a.Y
                    gap=np.maximum.reduce([abs(pts[:,0]-(.413+(x if i else -x)))-.073,
                                           abs(pts[:,2])-.133,y-.010-pts[:,1]]).min()
                    self.assertTrue(-.00039<gap<.0012,(i,t,k,gap))


def launch(tag,case):
    import playbot
    party=CASES[case].split(",")
    flags="G054,G100,G200,G216"+(",G1340" if "P120" in party else "")
    p2=case in ("again","resume")
    back=case in ("return","cut","legacy")
    if back or p2:flags+=",G1663"
    if back:flags+=",G1664"
    if case=="legacy":flags+=",G1665"
    steps=["wait 2438",TRACE,"warp M101 43 45" if back else "warp M101 43.8 44"]
    if not back:steps+=["wait 7530","face 46 44","wait 712",TRACE,"shot "+tag+"_before","hold z 115"]
    # Wait for control on M101. The move to M147 is uninterrupted until
    # the gate scene returns. A missed Check is a failure on the same map.
    steps+=["wait 5416","untilmap M101 175000","wait 928",TRACE,"shot "+tag+"_settled"]
    _,late=playbot._launch(tag,"M903",27,22,steps,
           lead=party[0],party=",".join(party[1:]),choice="1" if case in ("leave","cancel") else "0,1" if case in ("friend","eight") else "0,0",
           lv="28",vars_=flags,quiet=True,hidden=True,laptop=True,fast=True,
           extra=[tag,"clock 6.0","encinc 0"],secs=227)
    assert not late


def verify(tag,case):
    s=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search("Exception in thread|NOT reached|NOT set|BOT evalf .* threw|STUCK|AN ERROR",s)
    assert not re.search(r"compile error|BOT leg aborted|field unavailable|cast unavailable|FATAL",s)
    team=CASES[case]
    p120="P120" in team
    guard=str(int(p120))
    talk="505" if p120 else "10"
    decline=case in ("leave","cancel")
    active=not decline and case!="legacy"
    assert "Welcome, welcome!" not in s and "Come again!" not in s
    if decline:assert s.count("[RT] CHOICE ")==1 and "[RT] MSG " not in s
    return_only=case in ("return","legacy","cut")
    prior=case in ("again","resume")
    free=re.findall(r"^\[SUN-SITE\] free (M\d+) D(-?\d+) G(\d{5}) J(\d+) T(\S+) O(\d)$",s,re.M)
    assert len(free)==(2 if return_only else 3),free
    assert all(row[4:]==(team,"0") for row in free),free
    assert free[0][0]=="M903" and free[-1][0]=="M101"
    assert free[0][3]=="0"
    if not return_only:
        assert free[1][1]==talk,free
        if prior:
            assert "Talk to Sachiko." not in s
        else:
            assert ("CHOICE 1: Not yet." if decline else "CHOICE 0: Talk to Sachiko.") in s
    assert free[-1][2:4]==(("0000" if decline else "1111")+guard,"5" if active else "0"),free
    assert s.count("skip menu_save (test player)")==int(active)
    assert s.count("MSG : Got Jade Pouch x5.")==int(active)
    if active:
        if not return_only:
            assert "CHOICE 1: Go after him." in s if case in ("friend","eight") else "CHOICE 0: Kneel by the sandals." in s
            assert s.index("MSG : The women's shrine, in the grey hour")<s.index("MSG : The Wall gate, in the first grey")
        assert s.index("Got Jade Pouch x5.")<s.index("[SUN-SITE] finger")<s.index("skip menu_save")
        assert "G1110"+guard+" J5 T"+team+" O1" in s
        if case!="cut":assert "G1110"+guard+" J0 T"+team+" O1" in s
    elif case=="legacy":assert s.count("Restored the tunnel gate after the dawn handoff")==1
    intro=["again896"] if prior else ["dawn643","dawn1720","name708","night1029","kage651","priests1144"]
    if not active or return_only:intro=[]
    early=["steps608","steps1512","alone964","sentries882"]
    follow=["arrive342","arrive714","arrive1249","arrive1925","line951","back765",
            "volunteer719","order799","jade414","jade982","jade1297"]
    if case!="cut":follow+=["jade1886","jade2381","jade2951","go634"]
    follow.append("finger1533")
    wanted=intro+(early+follow if active else [])
    marks=re.findall(r"^\[SUN\] (\w+) (.+)$",s,re.M)
    assert [n for n,_ in marks]==wanted,marks
    for n,row in marks:
        id=talk if n in intro else "502"
        match="A3 P1 W1" if n in follow else "A2 P0 W0"
        assert row==f"E{id} O1 {match} C"+("P120" if p120 else "EP303")+" T"+team,(n,row)
        assert (OUT/tag/f"{tag}_{n}.png").stat().st_size>4096,n
    assert s.count("[SUN-FREE] V0 P0 H1 O0")==int(bool(intro))+2*int(active)
    fits=re.findall(r"^\[SUN-FIT\] (jade\d+) (\w+) (.+)$",s,re.M)
    assert len(fits)==(6 if case=="cut" else 12) if active else not fits
    for name,role,line in fits:
        p,n,f=np.array(list(map(float,line.split()))).reshape(3,3)
        if role=="donor":
            if name=="jade1297":
                assert np.linalg.norm(f-p-[.119,-.0395,0.])<.0013,(f,p)
        elif name in ("jade1297","jade1886","jade2381","jade2951"):
            for side,v in ((-1,n),(1,f)):
                v+=(v-[19.68,0.,21.62])*[.075,0.,.075]
                assert np.linalg.norm(v-p-[-.119,-.0423,.074*side])<.0013,(name,v,p)
    print(tag,len(marks),"shots",s.count("[SUN-FREE]"),"releases",free[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="gatefall_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
