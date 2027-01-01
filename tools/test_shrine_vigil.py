"""Kage, both sandals, all three verdicts, both answers and the gate return."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import human_fit as h
import shrine_vigil as scene
import shrine_vigil_assets as art

OUT=Path(__file__).resolve().parents[1]/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
EIGHT="P106,P101,P107,P102,P103,P104,P105,P100"
CASES={"named":(1,0,"P100"),"eight":(2,1,EIGHT),"mercy":(3,0,"P100,P120"),
       "cut":(1,1,"P100,P126"),"done":(3,0,"P100"),"early":(1,0,"P100")}


class VigilChecks(unittest.TestCase):
    def test_source(self):
        from pack_voices import key
        room=json.loads((h.PROJECT/"data/map.json").read_bytes())["M147"]
        plain=scene.original(room,"M147")
        group={"M147":deepcopy(plain)}
        for _ in range(2):
            scene.stage(group)
            self.assertEqual(group["M147"],room)
        self.assertEqual(json.dumps(room).count("::Rokugan.shrineVigil("),39)
        def block(r):
            return r["event"]["#84#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        base=block(plain)
        self.assertEqual(base[0],scene.setv("G1664"))
        self.assertEqual(base[26],scene.setv("G1664"))
        self.assertEqual(base[31]["dest"]["mapid"],"M101")
        self.assertEqual(base[25]["text1"],"Go after him.")
        self.assertEqual(base[8]["reqs"],[{"lvar":"G211","op":"==","rvar":1}])
        self.assertEqual(base[8]["cmdblocks"][1][0]["reqs"],[{"lvar":"G211","op":"==","rvar":2}])
        voice=h.PROJECT/"resource/voice_en"
        index=json.loads((voice/"index.json").read_bytes())["lines"]
        def lines(group):
            for row in group:
                if row["cmd"]=="cmd_showmsg":yield row
                for sub in row.get("cmdblocks",[]):yield from lines(sub)
        self.assertEqual(list(lines(base)),list(lines(block(room))))
        self.assertEqual(len(list(lines(base))),38)
        for line in lines(base):
            part,start,size=index[key(line["name"],line["text"])]
            with (voice/f"voice{part:02d}.pak").open("rb") as f:
                f.seek(start)
                self.assertEqual(f.read(4),b"OggS")
                self.assertGreaterEqual(f.seek(0,2),start+size)

    def test_footing(self):
        cloth=h.mesh(h.game_person(art.KAGE)[1]["path"])[0]
        mask=cloth.points[:,1]<44
        w=cloth.weights()[mask]
        for t in range(508):
            pose=h.frame(art.BANK,t)
            if 126<=t<=306:
                step=t-126
                root=np.array([4.70,-2.09488,0.])*(step/180.)
                for s,joint in ((-1,"footN"),(1,"footF")):
                    ankle=pose[joint][3,:3]*art.SIZE+root
                    target=art.foot(step/art.STEPS,s)+art.SIZE*art.Y*(6.001-.018*s)
                    self.assertLess(np.linalg.norm(ankle-target),.002,(t,joint,ankle,target))
            else:
                pts=h.skin(cloth.points[mask],w,cloth.bones,pose)*art.SIZE+art.Y*.00512
                low=pts[:,1].min()
                self.assertTrue(-.001<low<.002,(t,low))
                # The low arc of the robe must miss the .153 m paper lantern
                # through the entire kneel, including the reverse rise.
                hem=pts[pts[:,1]<.32]
                distance=np.linalg.norm(hem[:,[0,2]]-[32.648-31.985,14.231-14.35],axis=1)
                self.assertGreater(distance.min(),.0765,(t,distance.min()))


def launch(tag,case):
    import playbot
    verdict,choice,team=CASES[case]
    flags=f"G054,G100,G200,G210,G216,G229,G211={verdict}"
    if case not in ("early","named"):flags+=",G1663"
    if case=="done":flags+=",G1664,G1665,G240"
    party=team.split(",")
    active=case not in ("early","done")
    # Named plays the actual approach to Sachiko before the uninterrupted
    # M101 -> M147 -> M101 visit. The other routes start from the checkpoint.
    route=["warp M147 66 10","wait 3761"]
    if case=="named":
        route=["warp M101 43.8 44","wait 7530","face 46 44","wait 712","hold z 115","wait 5416"]
    steps=["wait 2557",TRACE,*route,
           "untilmap "+("M101" if active else "M147")+" 195000","wait 981",TRACE,"shot "+tag+"_settled"]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead=party[0],party=",".join(party[1:]),
        lv="28",choice="0,0" if case=="named" else str(choice),vars_=flags,quiet=True,hidden=True,fast=True,laptop=True,
        secs=240,extra=[tag,"clock 6.0","encinc 0"])
    assert not late


def verify(tag,case):
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search("Exception in thread|NOT reached|NOT set|BOT evalf .* threw|STUCK|AN ERROR|compile error|field unavailable|cast unavailable",s)
    verdict,choice,team=CASES[case]
    flags="0000" if case in ("early","named") else "1111" if case=="done" else "1000"
    live=case not in ("early","done")
    states=re.findall(r"^\[VIGIL-OUT\] (.+)$",s,re.M)
    before=f"G{flags} A{verdict} J0 T{team} O0"
    assert states==["M903 "+before,f"M101 G1111 A{verdict} J5 T{team} O0" if live else "M147 "+before],states
    assert "[VIGIL-CAMERA]" not in s or "held=0" not in s
    if case=="named":
        assert len(re.findall(r"^\[VIGIL-CAMERA\] \w+ held=1$",s,re.M))==6
    assert s.count("MSG : Got Jade Pouch x5.")==int(live)
    assert s.count("skip menu_save (test player)")==int(live)
    assert s.count("CHOICE 0: Talk to Sachiko.")==int(case=="named")
    assert (folder/f"{tag}_settled.png").is_file()
    marks=re.findall(r"^\[VIGIL\] (\w+) (.+)$",s,re.M)
    release=re.findall(r"^\[VIGIL-FREE\] (.+)$",s,re.M)
    halls=re.findall(r"^\[VIGIL-HALL\] (.+)$",s,re.M)
    assert release==["V0 P0 H1 O0"]*int(live) and halls==["16.730"]*int(live),(release,halls)
    if not live:
        assert not marks and "CHOICE " not in s
        print(tag,"ineligible, same map and party",flush=True)
        return
    response="Kneel by the sandals." if choice==0 else "Go after him."
    assert s.count(f"CHOICE {choice}: {response}")==1
    times={"beads":[350,568,1220,1986],"rise":[503,1323,1664,2544],
           "depart":[398,1167,1921,2542,3024,3928,4942,5556],"kneel":[376,1588,2591]}
    expected=scene.OPEN+scene.PLEAS[verdict-1]+scene.WATCH+scene.ENDING[choice]
    if case=="cut":
        expected=expected[:expected.index("rise")+1]
        times["rise"]=[503,1323]
    seq=[re.sub(r"\d+$","",key) for key,_ in marks]
    assert seq==[k for k in expected for _ in times.get(k,[0])],seq
    for k,ticks in times.items():
        if k not in seq:continue
        assert [name for name,_ in marks if name.startswith(k) and name[len(k):].isdigit()]==[k+str(t) for t in ticks]
    for key,row in marks:
        k=re.sub(r"\d+$","",key)
        present=int(k not in scene.ENDING[choice])
        wick=int(key!="beads568")
        assert row==f"O1 D{present} S1 W0 C1 L1 F{wick} P1 G10 T{team}",(key,row)
        assert (folder/f"{tag}_{key}.png").is_file(),key
    steps=np.array([line.split() for line in re.findall(r"^\[VIGIL-STEP\] \w+ (.+)$",s,re.M)],dtype=float)
    if case=="cut":
        assert not steps.size and s.index("[VIGIL-FREE]")<s.index("CHOICE ")
    else:
        assert steps.shape==(8,6)
        assert np.max(abs(steps[:,[0,3]]-[31.913,32.057]))<.018,steps
        assert np.all(np.diff(steps[:,[2,5]].mean(axis=1))<0),steps
        assert np.all(steps[0,[1,4]]>6.25) and np.all(steps[-1,[1,4]]<4.72),steps
        assert np.all(steps[-1,[2,5]]<10.25),steps
    print(tag,len(marks),"frames, controlled release, party intact and one gate reward",flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="vigil_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
