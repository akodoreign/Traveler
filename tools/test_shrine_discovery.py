"""Check the real discovery and the transfer before the Champion's hearing."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import human_fit as h
import shrine_discovery as scene
import shrine_discovery_assets as art

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
EIGHT="P106,P101,P107,P102,P103,P104,P105,P100"
CASES={"named":"P100,P120,P123","eight":EIGHT,"full":"P100,P132,P123,P120",
       "present":"P100,P124","cut":"P100","desk":"P100,P124","done":"P100","early":"P100"}
TIMES=((442,1427,2621,3388,4083,5197),(981,),(682,1566,2488),(1251,),(1342,),(1366,),(1177,),(1332,),(901,),
       (1358,),(1158,),(419,1593,2147,3108,3354,3668,4373),(1328,),(1032,),(806,1964),(1302,))


class DiscoveryChecks(unittest.TestCase):
    def test_source(self):
        from pack_voices import key
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M147"]
        base=scene.original(room,"M147")
        world={"M147":deepcopy(base)}
        for _ in range(2):
            scene.stage(world)
            self.assertEqual(world["M147"],room)
        def block(r):return r["event"]["#7#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        plain=block(base)
        active=block(room)
        self.assertEqual(len(active)-len(plain),17)
        self.assertEqual([c for c in active if "shrineDiscovery(" not in str(c)],plain)
        self.assertEqual(active[0],scene.setv("G229"))
        self.assertEqual(active[33],scene.cue("end"))
        self.assertEqual(active[34:],plain[17:])
        from gen_maps import michio_relief
        self.assertEqual(plain[17:19],michio_relief())
        self.assertIn("partyCap()",plain[19]["code"])
        self.assertEqual(plain[21],scene.setv("G210"))
        self.assertEqual(plain[23]["dest"]["mapid"],"M504")
        voice=h.PROJECT/"resource/voice_en"
        index=json.loads((voice/"index.json").read_bytes())["lines"]
        for j,k in enumerate(scene.SHOTS[:-1],1):
            self.assertEqual(active[2*j-1],scene.cue(k))
            line=active[2*j]
            part,start,size=index[key(line["name"],line["text"])]
            with (voice/f"voice{part:02d}.pak").open("rb") as f:
                f.seek(start)
                self.assertEqual(f.read(4),b"OggS")
                self.assertGreaterEqual(f.seek(0,2),start+size)

    def test_treads(self):
        # Measure both actors' soles against the same stone on every key.
        for hero,name in ((True,"trav_natsuko"),(False,art.vigil.KAGE)):
            cloth=h.mesh(h.game_person(name)[1]["path"])[0]
            foot=cloth.points[:,1]<16.
            weights=cloth.weights()[foot]
            for t in range(157 if hero else 181):
                bank=art.BANK if hero else art.vigil.BANK
                pose=h.frame(bank,t if hero else t+126)
                p=h.skin(cloth.points[foot],weights,cloth.bones,pose,1.075 if hero else 1.)
                if hero:
                    p*=art.SCOUT/[1.075,1.,1.075]
                    root=np.array([4.7,art.vigil.HEIGHT-art.Y0,0.])*(t/156.)
                    p+=root
                    y=p[:,1]+art.Y0
                    z=p[:,0]+9.65
                    x=31.85-.12*art.smooth(t/156.,.85,1.)-p[:,2]
                    for s,j in ((-1,"footN"),(1,"footF")):
                        ankle=pose[j][3,:3]*art.SCOUT+root
                        target=art.foot(t/art.FRAMES,s)+art.Y*art.SCOUT*5.852
                        self.assertLess(np.linalg.norm(ankle-target),.002,(t,s))
                else:
                    p*=art.vigil.SIZE
                    p+=np.array([4.70,-2.09488,0.])*(t/180.)
                    y=p[:,1]+art.vigil.HEIGHT+.00512
                    z=14.35-p[:,0]
                    x=31.985+p[:,2]
                for front,back,high in art.TREADS:
                    gap=y[(z>=front)&(z<back)].min(initial=99.)-high
                    self.assertGreater(gap,-.0005,(name,t,gap))
                # The two heels land on opposite sides on the descent.
                for a,b,lo,hi,face in ((13.044,13.099,31.993,32.128,5.799),
                                      (13.285,13.340,31.855,32.020,5.886)):
                    edge=(z>=a)&(z<b)&((x<lo)|(x>hi))
                    self.assertGreater(y[edge].min(initial=99.)-face,-.0005,(name,t,face))

    def test_brush(self):
        body,coat=[h.mesh(t['path'])[0] for t in h.game_person('side_michio')[:2]]
        cloth=h.skin(coat.points,coat.weights(),coat.bones,h.frame(art.vigil.BANK,374))*art.MIC
        surface=art.cloth_front(coat,cloth)
        weights=body.weights()
        for side in ("N","F"):
            active=weights[:,[n.startswith(("middle","index","little","ring","hand","thumb")) and side in n
                              for n in body.bones]].sum(axis=1)>.5
            for f in range(26,40):
                pose=h.frame(art.BANK,157+f)
                pts=h.skin(body.points[active],weights[active],body.bones,pose)*art.MIC
                pts=pts[pts[:,1]<.481]
                gap=min(x-surface(y,z) for x,y,z in pts if x<pts[:,0].min()+.017)
                self.assertTrue(-.0001<gap<.0014,(side,f,gap))


def launch(tag,case):
    import playbot
    # Isolate this handoff from the independent hearing trigger with its
    # completion flag. test_court_duel covers the uninterrupted continuation.
    flags="G054,G100,G101,G200,G201,G202,G230"
    if case!="early":flags+=",G209"
    if case=="done":flags+=",G229,G210"
    if case=="eight":flags+=",G1363"
    if "P132" in CASES[case]:flags+=",G607,G608"
    team=CASES[case].split(",")
    dest="M147" if case in ("done","early") else "M504"
    steps=["wait 2457",TRACE,"warp M147 65 10","wait 4551","untilmap "+dest+" 125000",
           "wait 1624",TRACE,"shot "+tag+"_settled"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=team[0],party=",".join(team[1:]),
        lv="39",choice="0",vars_=flags,quiet=True,hidden=True,laptop=True,fast=True,
        secs=168,extra=[tag,"clock 6.0","encinc 0"])
    assert not late


def verify(tag,case):
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search("Exception in thread|NOT reached|NOT set|BOT evalf .* threw|STUCK|AN ERROR|compile error|field unavailable|cast unavailable",s)
    team=CASES[case]
    hire=case in ("named","cut","full")
    after=team.replace("P132","P124") if case=="full" else team+(",P124" if hire else "")
    assert s.count("Company! Then I'll wait at the next inn")==int(case=="full")
    active=case not in ("early","done")
    state="0001" if case=="early" else "1111" if case=="done" else "1001"
    entry=f"G{state} T{team} O0"
    endpoints=re.findall(r"^\[DISCOVERY-OUT\] (.+)$",s,re.M)
    assert endpoints==["M903 "+entry,f"M504 G1111 T{after} O0" if active else "M147 "+entry],endpoints
    assert s.count("[RT] MSG : Isawa Michio joins the party.")==int(hire)
    assert s.count("[RT] join Isawa Michio LV39 ")==int(hire)
    assert (folder/f"{tag}_settled.png").is_file()
    release=re.findall(r"^\[DISCOVERY-FREE\] (.+)$",s,re.M)
    assert s.count("[DISCOVERY-OUTSIDE] 1")==int(active)
    assert release==[f"V0 P0 H1 O0 Z16.730 T{team}"]*int(active),release
    marks=re.findall(r"^\[DISCOVERY\] (\w+) (.+)$",s,re.M)
    if not active:
        assert not marks and not release
        print(tag,"inactive",flush=True)
        return
    seq=[(str(k)+str(t),i) for i,(k,ticks) in enumerate(zip(scene.SHOTS[:-1],TIMES,strict=True)) for t in ticks]
    if case=="desk":seq=seq[:1+seq.index(("scrolls1366",5))]
    if case=="cut":seq=seq[:1+seq.index(("brush3354",11))]
    for (key,row),(name,i) in zip(marks,seq,strict=True):
        assert key==name,(key,name)
        count=0 if i==5 else 8 if i>=9 else 6
        assert row==f"O1 A{count} B{int(i==5)} W{int(i!=5)} P1 G10 T{team}",(key,row)
        assert (folder/f"{tag}_{key}.png").is_file(),key
    loc={(k,n):np.array(p.split(),dtype=float) for k,n,p in
         re.findall(r"^\[DISCOVERY-MARK\] (\w+) (\w+) (.+)$",s,re.M)}
    assert len(loc)==5*sum(i in (0,11) for _,i in seq)
    climb=[loc[f"ring{t}","footN"] for t in TIMES[0]]
    assert climb[0][1]<4.35 and climb[-1][1]>6.25 and climb[-1][2]-climb[0][2]>4.2,climb
    if case!="desk":
        # Native wrists pause against both sides of his robe here.
        at=h.frame(art.BANK,157+39)
        for n in ("handN","handF"):
            anchor=np.array([34.064,art.vigil.HEIGHT+.005,14.35])+at[n][3,:3]*art.MIC*[-1,1,-1]
            assert np.linalg.norm(loc["brush3354",n]-anchor)<.001,(n,anchor,loc["brush3354",n])
    print(tag,len(seq),"captures, clear release, roster",after,flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="discovery_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
