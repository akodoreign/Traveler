"""In-place actions at both M102 Checks. Real encounters, rewards and revisits."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

import numpy as np
import playbot
from test_garden_night import OUT,PROJ
import wall_shore as scene

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
CREW="P106,P101,P107,P102,P103,P104,P105,P100"
BOW={"eight":CREW,"leave":"P103","visitor":"P106","cut":"P100","used":"P104"}
HUNT={"hunt":CREW,"ignore":"P105","guest":"P101","loss":"P100","over":"P107"}
CASES={**BOW,**HUNT}


class CoastChecks(unittest.TestCase):
    def test_story(self):
        from pack_voices import key
        room=json.loads((PROJ/"data/map.json").read_bytes())["M102"]
        raw=scene.original(room,"M102")
        visit=deepcopy(raw)
        for _ in range(2):
            scene.stage({"M102":visit})
            self.assertEqual(visit,room)
        self.assertEqual(json.dumps(room).count("Rokugan.wallShore("),17)
        voice=PROJ/"resource/voice_en"
        lines=json.loads((voice/"index.json").read_bytes())["lines"]

        def spoken(block):
            for row in block:
                if row["cmd"]=="cmd_showmsg":yield row
                for arm in row.get("cmdblocks",[]):yield from spoken(arm)
        n=0
        for k in ("#7#","#8#"):
            base,last=scene.sections(raw,k)
            act,again=scene.sections(room,k)
            self.assertEqual(act[1],base[0])
            self.assertEqual(again[1],last[0])
            self.assertEqual(act[3]["cmdblocks"][1],[])
            self.assertEqual(base[1]["cmdblocks"][1],[])
            orig=base[1]["cmdblocks"][0]
            take=act[3]["cmdblocks"][0]
            self.assertEqual(take[1],scene.CHECK)
            self.assertEqual(take[2],scene.traveler(orig[0])[1])
            self.assertEqual(take[2]["cmdblocks"][0],[orig[0]])
            self.assertNotIn(key("",take[2]["cmdblocks"][1][0]["text"]),lines)
            if k=="#7#":
                self.assertEqual(take[3:],[scene.cue("bow"),scene.cue("end")]+orig[1:])
            else:
                self.assertEqual(take[3:5],[scene.cue("end"),orig[1]])
                yes,no=take[5]["cmdblocks"]
                before,loss=orig[2]["cmdblocks"]
                self.assertEqual(take[5]["reqs"],orig[2]["reqs"])
                self.assertEqual(yes,[scene.cue("pack"),before[0],scene.cue("end"),*before[1:]])
                self.assertEqual(no,[scene.cue("withdraw"),*scene.traveler(loss[0]),scene.cue("end")])
            for row in spoken(base+last):
                if row["text"].startswith("Got "):continue
                part,start,size=lines[key(row["name"],row["text"])]
                with (voice/f"voice{part:02d}.pak").open("rb") as h:
                    h.seek(start)
                    self.assertEqual(h.read(4),b"OggS")
                    self.assertGreaterEqual(h.seek(0,2),start+size)
                n+=1
        self.assertEqual(n,8)

    def test_fit(self):
        import human_fit as h
        import wall_shore_assets as art
        from island_find_assets import TRAVELERS,SCALE,WIDTH
        with tempfile.TemporaryDirectory() as d:
            art.build(Path(d))
            files=list(Path(d).iterdir())
            self.assertEqual(len(files),13)
            for f in files:
                self.assertTrue(f.read_bytes()==h.read("resource/native_environment/"+f.name),f.name)
        for i,name in enumerate(TRAVELERS):
            coat=h.mesh(h.person("trav_"+name,runtime=True)[1]["path"])[0]
            weights=coat.weights()
            labels=np.array(coat.bones)[weights.argmax(axis=1)]
            for f in (0,24,36,51,61,72,83,104,119,127):
                w=h.frame("native_environment/shore_drop",art.FRAMES*i+f)
                for side,j in (("N",-1),("F",1)):
                    use=labels=="foot"+side
                    pts=h.skin(coat.points[use],weights[use],coat.bones,w,WIDTH[i])*SCALE[i]
                    self.assertAlmostEqual(pts[:,1].min(),art.foot(f,j)[1],delta=.002,msg=(name,f,side))
                    if j==-1 and 50<=f<=84:
                        self.assertGreaterEqual(min(pts[:,0]),-.036)
                        self.assertLessEqual(max(pts[:,0]),.324)
                        self.assertLessEqual(abs(-pts[:,2]-.172).max(),.12)


def launch(tag,case):
    ledge=case in BOW
    party=CASES[case].split(",")
    leave=case in ("leave","ignore")
    done=case in ("used","over")
    take=not (leave or done)
    gate="G296" if ledge else "G295"
    x,z=(48,16) if ledge else (138,27)
    steps=["wait 7036",f"face {x} {z}","wait 821",TRACE,"shot "+tag+"_start","hold z 114"]
    if take and case!="loss":
        steps+=["until "+gate+" 102000","wait 919"]
    elif case=="loss":steps+=["wait 35114"]
    else:steps+=["wait 3610"]
    steps+=["untilmap M102 29000","wait 733",TRACE]
    if take and case!="loss":
        steps+=["hold z 121","wait 1644","untilmap M102 28000","wait 624",TRACE]
    steps+=["shot "+tag+"_after"]
    _,late=playbot._launch(tag,"M102",x,z+2.63 if ledge else z-2.37,steps,
         lead=party[0],party=",".join(party[1:]),choice="1" if leave else "0",
         lv="1" if case=="loss" else "25" if case=="guest" else "9",vars_=gate if done else "G000",
         hidden=True,quiet=True,laptop=True,fast=True,extra=[tag,"clock 13.5","encinc 0"],secs=168)
    assert not late


def verify(tag,case):
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|BOT STUCK|NOT reached|field unavailable|cast unavailable",s)
    ledge=case in BOW
    team=CASES[case]
    names=team.split(",")
    actor="P100" if "P100" in names else names[0]
    leave=case in ("leave","ignore")
    prior=case in ("used","over")
    take=not (leave or prior)
    win=take and case!="loss"
    battle=take and not ledge
    live=re.findall(r'^\[SHORE-SITE\] (\w+) D(-?\d+) G(\d\d) B(\d+) S(\d+) Z(\d+) T(\S+) O(\d)$',s,re.M)
    free=[row for row in live if row[0]=="free"]
    assert len(free)==2+int(win),live
    assert all(b[1]==("7" if ledge else "8") and b[-2:]==(team,"0") for b in free),free
    complete="10" if ledge else "01"
    assert free[0][2]==(complete if prior else "00")
    assert free[-1][2]==(complete if prior or win else "00")
    if not win:
        assert free[0][2:]==free[1][2:]
    else:
        assert free[1]==free[2]
        if case=="cut":before=free[0]
        else:
            before,=(b for b in live if b[0]=="before")
            assert before[2]=="00" and before[-2:]==(team,"1")
        delta=np.subtract(list(map(int,free[-1][3:6])),list(map(int,before[3:6])))
        assert tuple(delta)==((1,0,0) if ledge else (0,2,150)),delta
    if not prior:assert "CHOICE "+str(int(leave))+": " in s
    else:assert "[RT] CHOICE" not in s
    fights=re.findall(r'^\[SHORE-X\] (.+)$',s,re.M)
    assert fights==(["M811 T"+team+" EE109,E109 O0"] if battle else []),fights
    if battle:
        assert "dmg " in s
        assert ("DEFEATED..." if case=="loss" else "VICTORY!!") in s
    expect=[]
    def add(k,t,a,p):
        for time in t:expect.append((k+str(time),"1",str(a),str(p),actor,team))
    if not prior:
        if ledge:add("ledge",[637,1712],0,3)
        else:add("tracks",[712,1650],0,1)
    if take:
        if ledge:
            times=[492,1067,1635,2146,2534,3062,3628,4130]
            add("descent",times[:4] if case=="cut" else times,1,3)
            if case!="cut":add("bow",[960,2536,2903,3535],1,3)
        else:
            add("trail",[659,2014,3046],3,1)
            if win:add("pack",[1022,2550,3110,3520],1,3)
            else:add("withdraw",[520,1921],3,1)
        raw=scene.original(json.loads((PROJ/"data/map.json").read_bytes())["M102"],"M102")
        first=scene.sections(raw,"#7#" if ledge else "#8#")[0][1]["cmdblocks"][0]
        lines=[first[0]]
        if case=="loss":lines.append(first[2]["cmdblocks"][1][0])
        for item in lines:
            text=scene.traveler(item)[1]["cmdblocks"][int(actor!="P100")][0]["text"]
            assert s.count("MSG : "+text)==1,text
    if prior or win:
        if ledge:add("bare",[955],0,2)
        else:add("quiet",[914],0,1)
    rows=re.findall(r'^\[SHORE\] (\w+) O(\d) A(\d) P(\d) C(\w+) T(\S+)$',s,re.M)
    assert rows==expect,rows
    for name,*_ in expect:
        assert (folder/f"{tag}_{name}.png").stat().st_size>4096,name
    releases=1+int(take)+int(battle)+int(win)
    assert s.count("[SHORE-FREE] V0 P0 H1 O0")==releases,releases
    if win and case!="cut":
        from island_find_assets import WIDTH,PALM
        marks=re.findall(r'^\[SHORE-PALMS\] (\w+) (.+)$',s,re.M)
        assert len(marks)==4
        i=int(actor[-1])
        for name,row in marks[2:]:
            target,n,b=np.array(list(map(float,row.split()))).reshape(3,3)
            pivot=np.array([target[0],0,(6.59 if ledge else 14.389)-.456-(.116 if i==6 else 0.)])
            for sign,hand in ((1,n),(-1,b)):
                point=pivot+(hand-pivot)*[WIDTH[i],1,WIDTH[i]]
                want=target+[sign*.102,-PALM[i],-.084]
                assert np.linalg.norm(point-want)<.0014,(name,want,point)
    print(tag,actor,len(rows),"shots",releases,"releases",free[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="shore_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
