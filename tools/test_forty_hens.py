"""Preserve the two residents' pages, the actual quarry battle and sole reward.
Run --engine LABEL offer journey eight return decline prior done pending cut loss cold visitor.
--verify reads existing captures; --offline FOLDER compares a proposed overlay.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

import numpy as np
import human_fit as h
import forty_hens as scene
import forty_hens_assets as art
import motfile

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
OVERLAY=None
FULL="P106,P101,P107,P102,P103,P104,P105,P100"
CASES=("offer","journey","eight","return","decline","prior","done","cut","loss","cold","pending","visitor")
OFFER="coop579 coop2111 ask847 ask2418".split()
FIGHT="saddle447 saddle1766 saddle2228 saddle3683 saddle4436".split()
MARCH="pair438 pair1890 pair3549 pair4910".split()
PAY="count581 count1480 count2682 count3831 count5124".split()


def asset(name):
    if OVERLAY:return (OVERLAY/name).read_bytes()
    return h.read("resource/native_environment/"+name)


class FortyHens(unittest.TestCase):
    def test_reversal(self):
        data=json.loads((h.PROJECT/"data/map.json").read_bytes())
        maps={m:data[m] for m in scene.HOOKS}
        base={m:scene.original(r,m) for m,r in maps.items()}
        made=deepcopy(base)
        for _ in range(2):
            scene.stage(made)
            for mid in maps:
                self.assertEqual(list(made[mid]["event"]),list(base[mid]["event"]))
                self.assertEqual(json.dumps(scene.original(made[mid],mid)),json.dumps(base[mid]))
                if not OVERLAY:self.assertEqual(made[mid],maps[mid])
        self.assertEqual(str(made).count(scene.PREFIX),9)
        for mid,key in zip(("M103","M104"),("#5#","#94#")):
            for k,event in base[mid]["event"].items():
                if k!=key:self.assertEqual(made[mid]["event"][k],event)
        g=made["M103"]["event"]["#5#"]
        old=base["M103"]["event"]["#5#"]
        for i in (0,2,4):self.assertEqual(g["page"][i],old["page"][i])
        choice=g["page"][1]["cmdblock"][-1]
        self.assertEqual(choice,old["page"][1]["cmdblock"][-1])
        self.assertEqual(choice["cmdblocks"][1],[])
        rows=g["page"][3]["cmdblock"]
        self.assertEqual(rows[3:],old["page"][3]["cmdblock"][1:])
        self.assertEqual([(r["itemid"],r["num"]) for r in rows if "itemid" in r],[("N000",300),("I001",2)])
        c=made["M104"]["event"]["#94#"]["page"][0]["cmdblock"]
        self.assertEqual([c[3][k] for k in ("cmd","mapid","gid","losefunc")],["cmd_battle1","M102",6,0])
        self.assertEqual(c[4]["reqs"],[scene.flag("RESULT",1)])
        win,=c[4]["cmdblocks"]
        self.assertEqual(win[4],{"cmd":"cmd_compute","lvar":"G2521","op":"=","rvar":True})
        self.assertEqual(win[1],scene.CHECK)
        self.assertEqual(win[2]["reqs"],[scene.flag("W")])
        named,guest=win[2]["cmdblocks"]
        self.assertIn("behind Natsuko",named[0]["text"])
        self.assertEqual(guest,[scene.msg(scene.VISITOR)])
        self.assertEqual(c[2]["code"],scene.PREFIX+'"end");')
        win.pop(2)
        with self.assertRaises(ValueError):scene.stage(made)

    def test_raw_people(self):
        import gen_maps as gm
        import people_quests as pq
        road=pq.ROADS[0]
        quest=road["quests"][0]
        page=[{},*pq.bare(pq.quest_pages(gm,0,road,0,quest))]
        fight=[gm.narrate(quest["find"]),gm.battle(*quest["fight"]),
               gm.if_([pq.req("RESULT",1)],[pq.line_for_party(gm,quest,"found"),gm.setf("G2521")])]
        trigger=pq.event(gm,"#94#","CE000",list(quest["hunt"][1]),"people",
                         pq.bare(fight),[pq.req("G2520"),pq.req("G2521",False)])
        trigger["page"][0]["trigger"]=5
        maps={"M103":{"event":{"#5#":{"mdlid":"EP329","page":page}}},
              "M104":{"event":{"#94#":trigger}}}
        trial=deepcopy(maps)
        scene.stage(trial)
        scene.stage(trial)
        for mid in maps:
            self.assertEqual(json.dumps(scene.original(trial[mid],mid)),json.dumps(maps[mid]))

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            art.build(folder)
            self.assertEqual(len(list(folder.iterdir())),24)
            for f in folder.iterdir():self.assertTrue(f.read_bytes()==asset(f.name),f.name)
        one=art.body(0,True).count()+art.wing(0,True).count()+art.head(0,True).count()
        self.assertEqual(art.watchers().count(),13*(one+2*art.foot().count()))
        self.assertEqual(art.file_of_six().count(),6*one)
        self.assertEqual(art.file_of_six(True).count(),6*art.foot().count())
        for k in ("file","row","body","foot"):
            pts=h.Mesh(asset("hens_"+k+".mdl")).points/32.
            if k in ("file","body"):self.assertLess(np.ptp(pts[:,0]),art.STEPS*(3 if k=="file" else 1))
            else:self.assertTrue(0<=pts[:,1].min()<.0015)

    def test_pose_contact(self):
        def frames(key):
            with tempfile.TemporaryDirectory() as t:
                path=Path(t)/"special.mot"
                path.write_bytes(asset("hens_"+key+".mot"))
                parts=motfile.load(path)["parts"]
            for i in range(len(parts[0]["keys"])):
                w={}
                for p in parts:
                    w[p["id"]]=w[p["name"]]=h.matrix(p["keys"][i])@w.get(p["parent"],np.eye(4))
                yield w
        box=h.Mesh(asset("hens_coop.mdl")).points/32.
        suit=h.mesh(h.person("side_gonbei",runtime=True)[1]["path"])[0]
        points=suit.points
        weights=suit.weights()
        for i,w in enumerate(frames("owner")):
            if i not in (0,62,119,184,214,260,348):continue
            coat=h.skin(points,weights,suit.bones,w)*art.GONBEI
            for xx in (coat[:,0]<0.,coat[:,0]>.19):
                gap=coat[xx,1].min()+.391-box[:,1].max()
                self.assertTrue(0<=gap<.0018,(i,gap))
            self.assertLess(np.max(abs(coat[:,2]+.129)),.55)
        bind=next(b["bind"] for b in h.motion("native_foe/EP106") if b["name"]=="arm-1")
        for i,w in enumerate(frames("grip")):
            pt=(np.r_[art.HAND,1.]@np.linalg.inv(bind)@w["arm-1"])[:3]*.016
            pt+=(-art.SPAN,art.HEEL,0.)
            self.assertLess(np.linalg.norm(pt-[-.21,.718-.198*i/60.,.38]),.0005)

def roster(k):
    if k=="visitor":return "P103,P104"
    return FULL if k=="eight" else "P103,P100" if k=="return" else "P100"


def launch(tag,k):
    import playbot
    party=roster(k).split(",")
    flags="G010,G011,G012,G013,G019=3,G100,G101"
    if k!="cold":flags+=",G014,G015,G016,G021,G1823,G293=7,G294=3"
    if k!="prior":flags+=",G054"
    if k in ("eight","return","done","cut","loss","pending","visitor"):flags+=",G2520"
    if k in ("return","done"):flags+=",G2521"
    if k=="done":flags+=",G2522"
    if k=="return":flags+=",G063"
    if k=="eight":flags+=",G1363"
    start=("M903",27,22)
    steps=["wait 3918",TRACE]
    # A very short straight walk, facing the coop, keeps us east of #109.
    # General pathfinding can detour into the shop when a child crosses.
    approach=["hold up 305","wait 577","face 81 34","wait 715","pos",TRACE,"hold z 149"]
    market=["warp M103 81.8 30.3","untilmap M103 19000","wait 7053",*approach]
    if k in ("offer","journey","decline","prior","done","pending"):
        start=("M103",81.8,30.3)
        steps=["wait 8215",TRACE,*approach,"wait 1903","untilmap M103 29000","wait 688",TRACE]
    if k in ("journey","eight","cut","loss","cold","visitor"):
        steps+=["warp M104 66 14","wait 2653"]
        if k=="loss":steps+=["wait 46628"]
        else:
            if k!="cold":steps+=["until G2521 77000"]
            else:steps+=["until G1823 35000"]
            steps+=["untilmap M104 32000","wait 1210",TRACE]
    if k in ("journey","eight","return"):
        steps+=market+["until G2522 22000","untilmap M103 32000","wait 1870",TRACE,
                       "hold z 117","wait 1904","untilmap M103 13000","wait 918",TRACE]
    if k!="loss":steps+=["shot "+tag+"_settled"]
    _,late=playbot._launch(tag,*start,steps,lead=party[0],party=",".join(party[1:]),
        vars_=flags,choice="1" if k=="decline" else "0",lv="1" if k=="loss" else "12",
        quiet=True,hidden=True,laptop=True,fast=True,extra=[tag,"clock 13","encinc 0"],secs=234)
    assert not late


def verify(tag,k):
    folder=OUT/tag
    text=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in text and not re.search(
        "STUCK|NOT reached|NOT set|AN ERROR|EventRunner ERROR|Exception in thread| threw |compile error|field unavailable|cast unavailable",text)
    accept=k in ("offer","journey","decline")
    fight=k in ("journey","eight","cut","loss","visitor")
    win=fight and k!="loss"
    paid=k in ("journey","eight","return")
    marks=(OFFER if accept else [])+(FIGHT[:2] if k=="cut" else FIGHT if fight else [])
    marks+=(MARCH if win else [])+(PAY if paid else [])
    party=roster(k)
    states=re.findall(r"^\[HEN-STATE\] (\w+) D(-?\d+) G(\d+) Z(\d+) H(\d+) A(\d+) S(\d+) T(.*)$",text,re.M)
    assert states and all(s[-1]==party for s in states),states
    luck=re.findall(r"^\[HEN-LUCK\] (.*)$",text,re.M)
    if k=="return":assert luck==["1 1"]*len(states)
    if k!="loss":
        assert (folder/f"{tag}_settled.png").stat().st_size>4096
        end=states[-1]
        flags="111" if paid or k=="done" else "110" if win else "100" if k in ("pending","offer") else "000"
        assert end[2]==flags and end[6]=="1",end
    shots=re.findall(r"^\[HEN\] (\w+) O(\d) C(\d+) B(\d+) F(\d) E(\d) T(.*)$",text,re.M)
    assert [a[0] for a in shots]==marks,shots
    for name,ok,cast,birds,feather,egg,group in shots:
        assert (folder/f"{tag}_{name}.png").stat().st_size>4096
        assert ok=="1" and group==party and int(cast)==(2 if name in FIGHT else 1),name
        assert int(birds)==(0 if name in OFFER else 2 if name in PAY else 40),name
        assert int(feather)==int(name in OFFER) and int(egg)==int(name in PAY[1:]),name
    releases=re.findall(r"^\[HEN-END\] (\w+) V0 L1 P1 (\d+) ([.\d]+)$",text,re.M)
    kinds=(["hensMarket"] if accept else [])+(["hensSaddle"] if fight else [])
    kinds+=(["hensRoad"+("P103" if k=="visitor" else "P100")] if win else [])+(["hensMarket"] if paid else [])
    assert [q[0] for q in releases]==kinds,releases
    assert text.count("[HEN-END]")==len(kinds)
    assert all(int(n)>4 and float(d)<.0001 for slot,n,d in releases)
    if fight:
        assert text.index("[HEN-END] hensSaddle")<text.index("[HEN-BATTLE]")
        grips=re.findall(r"^\[HEN-GRIP\] (\w+) thief(\d) (.*)$",text,re.M)
        assert len(grips)==2*sum(t in marks for t in FIGHT)
        for shot,i,xyz in grips:
            x,y,z=np.fromstring(xyz,sep=" ")
            side=1 if i=="0" else -1
            assert np.linalg.norm([x+.21*side,y-.18,z-.38*side])<.002,(shot,i,x,y,z)
        assert text.count(f"[HEN-BATTLE] M811 O0 G100 T{party}")==1
        assert text.count("VICTORY!!")==int(win)
        if win:
            assert text.index("VICTORY!!")<text.index("[HEN] pair438")<text.index("BOT flag G2521 set")
            assert text.count("The hens fall in behind Natsuko")==int(k!="visitor")
            assert text.count("The hens fall in behind you")==int(k=="visitor")
        else:
            assert text.index("[HEN-FALL] G100")<text.index("DEFEATED...")<text.index("ARRIVE M000")
            assert "The hens fall in behind" not in text
    else:assert "[HEN-BATTLE]" not in text
    if paid:
        assert text.count("Got 300 zeni.")==1 and text.count("Got Healing Herb x2.")==1
        assert text.count("Forty hens, all home.")==1
        start=states[-3]
        assert start[0]=="M103" and start[1]=="5" and start[2]=="110"
        for s in states[-2:]:
            assert s[2]=="111" and int(s[3])-int(start[3])==300 and int(s[4])-int(start[4])==2
    if accept:
        assert states[1][0:3]==("M103","5","000")
        assert text.count("Help for Gonbei: Forty Hens")==1
        pick='CHOICE 1: "Not yet."' if k=="decline" else 'CHOICE 0: "I\'ll go."'
        assert text.count(pick)==1 and text.index("[HEN-END] hensMarket")<text.index(pick)
        assert states[2][2]==("000" if k=="decline" else "100") and states[2][6]=="1"
    if not paid:
        assert "Got 300 zeni." not in text and "Got Healing Herb x2." not in text
    if k=="cold":
        assert "BOT flag G1823 set" in text and states[0][5]=="0" and states[-1][5]=="1"
        assert text.count("Ragged tents. Thin ronin around a thin fire.")==1
    if k=="done":assert "Forty hens, all home." in text
    if k=="prior":assert "Ruined! Forty hens" in text
    if k=="pending":assert "Listen for the clucking" in text
    print(tag,len(marks),releases,states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2]==["--offline"]:
        OVERLAY=Path(sys.argv[2])
        unittest.main(argv=[sys.argv[0]])
    elif sys.argv[1:2] in (["--engine"],["--verify"]):
        label=sys.argv[2]
        for k in sys.argv[3:]:
            assert k in CASES
            tag=f"hens_{label}_{k}"
            if sys.argv[1]=="--engine":launch(tag,k)
            verify(tag,k)
    else:unittest.main()
